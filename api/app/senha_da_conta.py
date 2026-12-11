"""De quem é a senha, e como gravar uma nova (docs/48 §2 e §3).

Três caminhos trocam a senha de uma conta da coordenação, e os três passam
por `gravar_senha_nova`:

  * a própria pessoa, logada (`routes/conta.py`);
  * o "esqueci minha senha" (`routes/esqueci_senha.py`);
  * o administrador, pelo "Nova senha" (`routes/administracao.py`), e os
    scripts de conta no servidor.

Um lugar só porque a troca não é só o hash: é também a geração nova que
encerra as outras sessões (`app/sessoes_validas.py`), a da conta SAS LIGADA, e o
cache esvaziado. Se cada caminho fizesse a sua cópia, o que esquecesse a
geração deixaria o intruso dentro depois da troca — exatamente o que a 0086
veio fechar.

⚠️ **A conta SAS ligada não tem senha própria** (`usuario_coordenacao_id`,
docs/47 §10). A senha do Leonardo no lado SAS é a da conta dele do Ari de Sá,
então `conta_da_sessao` devolve a conta do Ari para essa sessão, e trocar a
senha do Ari troca também a geração de toda conta SAS ligada a ela — senão a
sessão SAS dele sobreviveria à troca.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

from postgrest.exceptions import APIError

from . import sessoes_validas
from .auth import hash_senha

log = logging.getLogger("sas.senha_da_conta")

TABELA_DO_ARI = "usuario_coordenacao"
TABELA_DO_SAS = "usuario_coordenacao_sas"
#: O observador SAS (docs/47 §15): senha própria, troca e "esqueci" como a
#: coordenação (decisão de 11/12/2026). Nunca é conta ligada.
TABELA_DO_OBSERVADOR = "usuario_observador_sas"

#: A coluna de `pedido_nova_senha` (0086) que aponta para cada tabela.
COLUNA_DO_PEDIDO = {
    TABELA_DO_ARI: "usuario_coordenacao_id",
    TABELA_DO_SAS: "usuario_coordenacao_sas_id",
    TABELA_DO_OBSERVADOR: "usuario_observador_sas_id",
}

#: O `tipo` de sessão de quem é dono de cada tabela — para a auditoria.
TIPO_DA_TABELA = {
    TABELA_DO_ARI: "coordenador",
    TABELA_DO_SAS: "coordenador_sas",
    TABELA_DO_OBSERVADOR: "observador_sas",
}


@dataclass(frozen=True)
class ContaDaSenha:
    """A conta que GUARDA a senha: nem sempre a da sessão (conta SAS ligada)."""

    tabela: str
    id: str
    email: str
    senha_hash: str | None
    ativo: bool
    #: A sessão é de uma conta SAS ligada, e esta é a conta do Ari de Sá dela.
    do_ari_por_ligacao: bool = False

    @property
    def tipo(self) -> str:
        return TIPO_DA_TABELA[self.tabela]


def _conta(linha: dict[str, Any], tabela: str, *, ligada: bool = False) -> ContaDaSenha:
    return ContaDaSenha(
        tabela=tabela,
        id=str(linha["id"]),
        email=str(linha.get("email") or ""),
        senha_hash=linha.get("senha_hash"),
        ativo=linha.get("ativo") is True,
        do_ari_por_ligacao=ligada,
    )


def _ler(cliente, tabela: str, coluna: str, valor: str, colunas: str) -> dict[str, Any] | None:
    linhas = cliente.table(tabela).select(colunas).eq(coluna, valor).limit(1).execute().data
    return linhas[0] if linhas else None


def conta_por_id(cliente, tabela: str, conta_id: str) -> ContaDaSenha | None:
    linha = _ler(cliente, tabela, "id", conta_id, "id, email, senha_hash, ativo")
    return _conta(linha, tabela) if linha else None


def conta_da_sessao(cliente, sessao: dict[str, Any]) -> ContaDaSenha | None:
    """A conta cuja senha esta sessão troca, ou None (tipo sem senha, conta sumida)."""
    tipo, conta_id = sessao.get("tipo"), sessao.get("sub")
    if not conta_id:
        return None
    if tipo == "coordenador":
        return conta_por_id(cliente, TABELA_DO_ARI, str(conta_id))
    if tipo == "observador_sas":
        return conta_por_id(cliente, TABELA_DO_OBSERVADOR, str(conta_id))
    if tipo != "coordenador_sas":
        return None
    linha = _ler(cliente, TABELA_DO_SAS, "id", str(conta_id),
                 "id, email, senha_hash, ativo, usuario_coordenacao_id")
    if not linha:
        return None
    ligada_a = linha.get("usuario_coordenacao_id")
    if not ligada_a:
        return _conta(linha, TABELA_DO_SAS)
    do_ari = _ler(cliente, TABELA_DO_ARI, "id", str(ligada_a), "id, email, senha_hash, ativo")
    return _conta(do_ari, TABELA_DO_ARI, ligada=True) if do_ari else None


def conta_por_email(cliente, email: str) -> ContaDaSenha | None:
    """A conta que ENTRA com este e-mail, na MESMA ordem de `/auth/login`.

    `usuario_coordenacao` primeiro; só o e-mail que não está lá é procurado em
    `usuario_coordenacao_sas`, e só o que não está em nenhuma das duas, em
    `usuario_observador_sas` (routes/auth.py, docs/47 §15). Ordem diferente daqui faria o
    esqueci redefinir uma conta e o login abrir a outra (docs/48 §2). Pelo
    mesmo motivo, conta do Ari de Sá DESATIVADA não vira busca no lado SAS: o
    login também não a deixa cair para lá.

    Só devolve conta que pode entrar: ativa e com senha.
    """
    do_ari = _ler(cliente, TABELA_DO_ARI, "email", email, "id, email, senha_hash, ativo")
    if do_ari is not None:
        conta = _conta(do_ari, TABELA_DO_ARI)
    else:
        try:
            do_sas = _ler(cliente, TABELA_DO_SAS, "email", email, "id, email, senha_hash, ativo")
        except APIError:
            # Base sem a 0085 (sem a coluna `email`): não há conta SAS com senha.
            log.warning("usuario_coordenacao_sas.email indisponivel", exc_info=True)
            return None
        if do_sas is not None:
            conta = _conta(do_sas, TABELA_DO_SAS)
        else:
            try:
                do_observador = _ler(cliente, TABELA_DO_OBSERVADOR, "email", email,
                                     "id, email, senha_hash, ativo")
            except APIError:
                # Base sem a 0090: não há observador.
                log.warning("usuario_observador_sas indisponivel", exc_info=True)
                return None
            if do_observador is None:
                return None
            conta = _conta(do_observador, TABELA_DO_OBSERVADOR)
    return conta if conta.ativo and conta.senha_hash else None


def trocar_geracao(cliente, tabela: str, conta_id: str,
                   campos: dict[str, Any] | None = None) -> str | None:
    """Grava `campos` e uma geração de sessão nova na conta, e a MESMA geração
    nas contas SAS ligadas a ela. Devolve a geração nova, ou None se a conta não
    existe.

    A geração vai no MESMO UPDATE da senha: as duas coisas nunca ficam pela
    metade uma sem a outra. A das contas ligadas é um segundo UPDATE; se ele
    falhar, a senha já mudou, e o erro sobe para quem chamou — a sessão SAS do
    Leonardo sobreviveria à troca, o que não pode passar calado. A mesma
    geração nos dois lados é o que deixa o token reemitido para a sessão SAS
    dele (routes/conta.py) nascer certo sem reler nada.
    """
    geracao = sessoes_validas.nova_geracao()
    atualizadas = (
        cliente.table(tabela)
        .update({**(campos or {}), "geracao_da_sessao": geracao}, returning="representation")
        .eq("id", conta_id)
        .execute()
        .data
    ) or []
    if atualizadas and tabela == TABELA_DO_ARI:
        cliente.table(TABELA_DO_SAS).update({"geracao_da_sessao": geracao}).eq(
            "usuario_coordenacao_id", conta_id
        ).execute()
    sessoes_validas.esquecer_tudo()
    return geracao if atualizadas else None


def gravar_senha_nova(cliente, tabela: str, conta_id: str, senha: str) -> str | None:
    """Troca a senha e encerra as sessões da geração anterior. Devolve a
    geração nova (para reemitir a sessão de quem trocou), ou None se a conta
    sumiu."""
    return trocar_geracao(cliente, tabela, conta_id, {"senha_hash": hash_senha(senha)})
