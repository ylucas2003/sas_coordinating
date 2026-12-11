"""A geração da sessão: o que encerra as sessões da coordenação (docs/48 §3).

A sessão é um JWT de 8 h sem estado (`app/auth.py::criar_token`), e até a 0086
as 39 rotas da coordenação decidiam só por ele. Duas consequências que este
módulo fecha:

  * **trocar a senha não tirava ninguém de dentro**: quem estava logado — o
    intruso, inclusive — continuava por até 8 h;
  * **desativar a conta também não**: a conta desativada seguia usando a
    sessão até o `exp`.

O conserto é o do Django (`get_session_auth_hash`) adaptado a um token sem
estado: a conta guarda uma **geração** (`geracao_da_sessao`), sorteada de novo
a cada troca de senha; o token leva a geração em que nasceu (claim `ger`); e só
vale o token da geração de AGORA. Quem troca a senha recebe um token novo, já
da geração nova, na mesma resposta (`routes/conta.py`), então só as OUTRAS
sessões caem. O OWASP ASVS 4.0.3, item 3.3.3, pede o mesmo (docs/48 §3.1).

**Por que geração, e não horário.** A primeira versão era um carimbo de horário
comparado com o `iat` do token. A stack de verdade mostrou o defeito: o `iat` é
inteiro, e um token emitido no mesmo segundo da troca empatava com o carimbo e
sobrevivia a ela — inclusive a ficha de escolha de lado, que vale 10 minutos
(docs/48 §3.3). Igualdade de geração não tem empate nem relógio.

⚠️ **Só a coordenação e o observador SAS passam por aqui** (`TABELA_DO_TIPO`). Aluno entra pelo
Canvas e não tem senha no SAS; a cantina ficou de fora por decisão de
04/12/2026 (docs/48 §1). Acrescentar um tipo é acrescentar a coluna na tabela
dele antes — sem ela, a leitura falha e o guard devolve 503 para todo mundo
daquele tipo.

**A exceção é a visualização do aluno** (docs/49): um token de ALUNO aberto pela
coordenação, com quem está olhando na reivindicação `visualizacao`. Ele passaria
direto pelo tipo, mas quem responde por ele é a coordenação que o abriu — então
ela é conferida no lugar dele, com a geração que a visualização leva. Trocar a
senha ou desativar a conta encerra também a visualização aberta.

⚠️ **Toda sessão de coordenação nasce com o `ger` da conta**
(`app/sessoes.py::abrir_sessao`, a única fábrica). Uma porta nova que montasse
o token por fora, sem o claim, emitiria sessão que cai na primeira requisição
de quem já trocou a senha alguma vez.

⚠️ **Erro de leitura é 503, nunca 401.** O front trata 401 como "sessão
encerrada" e manda para o login (`web/src/servicos/http.ts::seNaoAutorizado`):
um soluço do PostgREST deslogaria a coordenação inteira.

**Cache de 60 s, em memória.** Sem ele, cada requisição da coordenação seria
uma leitura a mais no banco. Vale porque a API é um processo só
(`UVICORN_WORKERS=1`, CLAUDE.md armadilha 5); com dois, o outro processo
atrasaria até 60 s — enfraquece, mas não quebra. Quem troca a geração ou
desativa uma conta esvazia o cache na hora (`esquecer_tudo`), e por isso o
efeito é imediato neste processo.
"""

from __future__ import annotations

import logging
import secrets
import threading
import time
from dataclasses import dataclass
from typing import Any

from fastapi import HTTPException, status

from .supabase_client import get_supabase

log = logging.getLogger("sas.sessoes_validas")

#: Os tipos de sessão que têm geração, e a tabela da conta de cada um.
TABELA_DO_TIPO: dict[str, str] = {
    "coordenador": "usuario_coordenacao",
    "coordenador_sas": "usuario_coordenacao_sas",
    # O observador SAS tem senha, troca e "esqueci" como a coordenação (docs/47
    # §15.5), e por isso a mesma geração (0090).
    "observador_sas": "usuario_observador_sas",
}

#: Quem pode estar por trás de uma visualização do aluno (docs/49): só as duas
#: coordenações. Não é `TABELA_DO_TIPO`: o observador tem geração e NÃO entra
#: como aluno, e uma reivindicação com o tipo dele é token que ninguém emitiu.
TIPOS_QUE_VISUALIZAM = frozenset({"coordenador", "coordenador_sas"})

#: O claim do token com a geração em que a sessão nasceu.
CLAIM = "ger"

#: A reivindicação do token da visualização do aluno (docs/49): `{tipo, id,
#: nome, ger}` da coordenação que está olhando. Mora aqui, e não só em
#: `app/visualizacao.py`, porque é este módulo que a confere — e aquele importa
#: `auth`, que importa este.
REIVINDICACAO_DA_VISUALIZACAO = "visualizacao"

VALIDADE_DO_CACHE_S = 60.0

#: Uma mensagem para as recusas que o dono da conta pode ler. Conta desativada
#: leva a mesma, de propósito — dizer "sua conta foi desativada" a uma sessão
#: que pode ser de um intruso não ajuda ninguém.
MENSAGEM_SESSAO_ENCERRADA = "Sua sessão foi encerrada. Entre de novo."

MENSAGEM_FALHA_DE_LEITURA = (
    "Não consegui conferir a sua sessão agora. Tente de novo em instantes."
)


@dataclass(frozen=True)
class EstadoDaConta:
    ativo: bool
    geracao: str | None


_cache: dict[tuple[str, str], tuple[float, EstadoDaConta | None]] = {}
_trava = threading.Lock()


def nova_geracao() -> str:
    """Uma geração nova: 64 bits de `secrets`. Não precisa ser segredo — vai
    dentro do token assinado —, só nunca repetir a anterior."""
    return secrets.token_hex(8)


def _ler(tipo: str, conta_id: str, cliente: Any = None) -> EstadoDaConta | None:
    """A conta no banco. Erro SOBE: quem chama decide o que ele vira."""
    linhas = (
        (cliente or get_supabase())
        .table(TABELA_DO_TIPO[tipo])
        .select("ativo, geracao_da_sessao")
        .eq("id", conta_id)
        .limit(1)
        .execute()
        .data
    ) or []
    if not linhas:
        return None
    return EstadoDaConta(
        ativo=linhas[0].get("ativo") is True,
        geracao=linhas[0].get("geracao_da_sessao") or None,
    )


def _estado(tipo: str, conta_id: str, cliente: Any = None) -> EstadoDaConta | None:
    agora = time.monotonic()
    with _trava:
        guardado = _cache.get((tipo, conta_id))
        if guardado and agora - guardado[0] < VALIDADE_DO_CACHE_S:
            return guardado[1]
    estado = _ler(tipo, conta_id, cliente)
    with _trava:
        _cache[(tipo, conta_id)] = (agora, estado)
    return estado


def esquecer_tudo() -> None:
    """Esvazia o cache: a próxima requisição de cada sessão relê a conta.

    Tudo, e não só a conta mexida: trocar a senha do Ari de Sá troca também a
    geração da conta SAS ligada a ela, cujo id quem troca nem sempre tem à mão.
    Com uma dezena de contas, reler todas uma vez custa menos do que acertar a
    lista.
    """
    with _trava:
        _cache.clear()


def geracao_atual(cliente: Any, tipo: str, conta_id: str) -> str | None:
    """A geração de agora, lida no banco (sem cache), para o token que nasce.

    Sem cache de propósito: quem pergunta é o login, logo depois de conferir a
    senha. Uma geração velha guardada faria a sessão recém-aberta cair na
    primeira requisição.
    """
    if tipo not in TABELA_DO_TIPO:
        return None
    estado = _ler(tipo, conta_id, cliente)
    return estado.geracao if estado else None


def conferir(payload: dict[str, Any], cliente: Any = None) -> None:
    """Recusa a sessão de coordenação cuja conta sumiu, foi desativada, ou
    trocou de geração (trocou a senha) depois que o token nasceu. Outros tipos
    passam direto.

    Token sem `ger` vale só enquanto a conta não tiver geração: é o token
    emitido antes do deploy da 0086, e cai na primeira troca de senha.

    `cliente` é o de quem chama, quando já tem um (a escolha de lado,
    app/sessoes.py); sem ele, o cacheado.

    Token de visualização (docs/49) confere a coordenação que o abriu: é a
    conta dela que a troca de senha e a desativação encerram.
    """
    quem_ve = payload.get(REIVINDICACAO_DA_VISUALIZACAO)
    if quem_ve:
        _conferir_quem_ve(quem_ve, cliente)
    tipo = payload.get("tipo")
    if tipo not in TABELA_DO_TIPO:
        return
    conta_id = payload.get("sub")
    if not conta_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=MENSAGEM_SESSAO_ENCERRADA)
    try:
        estado = _estado(tipo, str(conta_id), cliente)
    except Exception:
        log.warning("nao consegui conferir a sessao de %s", tipo, exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=MENSAGEM_FALHA_DE_LEITURA
        ) from None
    if estado is None or not estado.ativo or (payload.get(CLAIM) or None) != estado.geracao:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=MENSAGEM_SESSAO_ENCERRADA)


def _conferir_quem_ve(quem_ve: Any, cliente: Any = None) -> None:
    """A coordenação por trás de uma visualização, como se o token fosse dela.

    Reivindicação sem um tipo de coordenação é recusada, e não ignorada: só a
    porta da visualização (`sessoes.abrir_visualizacao`) a escreve, e um formato
    que ela não escreveu é token que ninguém sabe de onde veio.
    """
    if not isinstance(quem_ve, dict) or quem_ve.get("tipo") not in TIPOS_QUE_VISUALIZAM:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=MENSAGEM_SESSAO_ENCERRADA)
    conferir({"tipo": quem_ve["tipo"], "sub": quem_ve.get("id"), CLAIM: quem_ve.get(CLAIM)}, cliente)
