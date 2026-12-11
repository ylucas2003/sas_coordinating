"""Abrir sessão, e escolher o lado quando há mais de um (docs/47 §10).

Três caminhos abrem sessão desde 04/12/2026: a senha (`routes/auth.py`), o
Canvas (`routes/auth_canvas.py`) e a escolha (`POST /auth/escolher`). Cada LADO
— aluno, aluno SAS, coordenação do Ari de Sá, coordenação SAS — vira sessão de
um jeito só, e esse jeito mora aqui: se cada porta montasse o próprio token, a
terceira porta seria a terceira cópia de `papel`, `temFoto` e auditoria, e uma
delas envelheceria sem ninguém notar.

**Quem tem mais de um lado escolhe.** O Leonardo Bruno é coordenador do Ari de
Sá e do SAS (04/12/2026), e o pedido é que, ao entrar, ele escolha para onde vai.
A porta que acha mais de um lado não devolve sessão: devolve uma **ficha de
escolha**, um JWT com `tipo: "escolha"`, a lista de lados e validade de 10 min.

⚠️ A ficha NÃO é sessão, e isso não depende de ninguém lembrar:
`get_current_user` recusa todo `tipo` fora de `TIPOS_DE_SESSAO` (app/auth.py),
então nenhuma rota, de hoje ou futura, a aceita. Quem a troca por sessão é só
`POST /auth/escolher`, que relê a conta escolhida no banco: uma conta desativada
nos 10 minutos entre a senha e o clique não entra.

Os lados que cada porta oferece:

  * **senha** → a coordenação do Ari de Sá, e a conta SAS ligada a ela
    (`usuario_coordenacao_sas.usuario_coordenacao_id`, 0084); ou, para e-mail
    que não é do Ari de Sá, a coordenação SAS com e-mail e senha próprios (0085);
  * **Canvas** → só o aluno (do Ari de Sá ou SAS). A coordenação, dos dois
    lados, entra por senha (docs/35 §11.6 e docs/47 §10).

Hoje só a porta da senha emite ficha. `escolher` continua sabendo abrir o lado
do aluno porque é a mesma regra de sessão; não há porta que o ofereça.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime, timedelta
from typing import Any

from fastapi import HTTPException, status
from jose import JWTError
from postgrest.exceptions import APIError

from . import sessoes_validas
from .auditoria import registrar as auditar
from .auth import PAPEIS_DE_COORDENACAO, _decodificar, criar_token
from .visualizacao import REIVINDICACAO, VALIDADE_DA_VISUALIZACAO

log = logging.getLogger("sas.sessoes")

TIPO_DA_FICHA = "escolha"
VALIDADE_DA_FICHA = timedelta(minutes=10)

#: As colunas de cada conta que a sessão precisa, por lado.
_TABELA_E_COLUNAS: dict[str, tuple[str, str]] = {
    "coordenador": ("usuario_coordenacao", "id, nome, ativo, papel, foto_perfil_storage"),
    "coordenador_sas": ("usuario_coordenacao_sas", "id, nome, ativo, foto_perfil_storage"),
    "aluno": ("aluno", "id, nome, ativo, populacao, foto_perfil_storage"),
}
_TABELA_E_COLUNAS["aluno_sas"] = _TABELA_E_COLUNAS["aluno"]
# O observador SAS (docs/47 §15) só entra pela senha, e não tem segundo lado: a
# carga recusa e-mail de coordenação. Está aqui porque `abrir_sessao` é a única
# fábrica de sessão, e não porque alguma ficha o ofereça.
_TABELA_E_COLUNAS["observador_sas"] = ("usuario_observador_sas", "id, nome, ativo, foto_perfil_storage")


def lado(tipo: str, conta: dict[str, Any]) -> dict[str, Any]:
    return {"tipo": tipo, "conta": conta}


def abrir_sessao(cliente, lado_: dict[str, Any], *, ip: str | None, via: str,
                 detalhe: dict[str, Any] | None = None) -> dict[str, Any]:
    """O token e a resposta de login de UM lado, com a auditoria e o último login.

    A resposta tem UMA forma para todo lado (`access_token`, `tipo`, `papel`,
    `aluno_id`, `nome`, `temFoto`): o front grava a sessão por um caminho só.
    """
    tipo, conta = lado_["tipo"], lado_["conta"]
    nome = conta.get("nome") or ""
    tem_foto = conta.get("foto_perfil_storage") is not None
    extra = {"via": via, **(detalhe or {})}

    if tipo in ("aluno", "aluno_sas"):
        # Sem nome na auditoria do aluno, como sempre foi: o detalhe do login de
        # ~900 menores não precisa dele, e o id já cruza com `aluno`.
        auditar(cliente, "login_ok", ator_tipo=tipo, ator_id=conta["id"], ip=ip, detalhe=extra)
        token = criar_token(_reivindicacoes_do_aluno(tipo, conta))
        return _resposta(token, tipo, None, conta["id"], nome, tem_foto)

    if tipo == "coordenador":
        # Fail-closed: papel desconhecido vale como coordenador, o papel MENOS
        # poderoso. Os dois casos chegam aqui: a linha veio sem a chave `papel`
        # (base sem a 0045) ou com um valor que o guard não reconhece.
        papel = conta.get("papel")
        if papel not in PAPEIS_DE_COORDENACAO:
            papel = "coordenador"
        _registrar_ultimo_login(cliente, "usuario_coordenacao", conta["id"])
        auditar(cliente, "login_ok", ator_tipo="coordenador", ator_id=conta["id"], ip=ip,
                detalhe={"nome": nome, "papel": papel, **extra})
        # `tipo` continua "coordenador" para os dois papéis: é o tipo da SESSÃO,
        # e é o que o chat, a foto de perfil e o casco do front leem.
        token = criar_token({"sub": conta["id"], "tipo": "coordenador", "papel": papel, "nome": nome,
                             **_geracao(cliente, "coordenador", conta)})
        return _resposta(token, "coordenador", papel, None, nome, tem_foto)

    if tipo == "coordenador_sas":
        _registrar_ultimo_login(cliente, "usuario_coordenacao_sas", conta["id"])
        auditar(cliente, "login_ok", ator_tipo="coordenador_sas", ator_id=conta["id"], ip=ip,
                detalhe={"nome": nome, **extra})
        # Sem papel: o administrador é da coordenação do Ari de Sá, e a
        # Administração do SAS está vazia (docs/47 §5.4).
        token = criar_token({"sub": conta["id"], "tipo": "coordenador_sas", "nome": nome,
                             **_geracao(cliente, "coordenador_sas", conta)})
        return _resposta(token, "coordenador_sas", None, None, nome, tem_foto)

    if tipo == "observador_sas":
        _registrar_ultimo_login(cliente, "usuario_observador_sas", conta["id"])
        # Toda entrada do observador vai para a auditoria (decisão de 11/12/2026,
        # docs/47 §15.5): é gente de fora vendo dado de menor. O detalhe não leva
        # o nome — ele pode ainda não existir (primeiro acesso) —, e o id cruza
        # com a conta.
        auditar(cliente, "login_ok", ator_tipo="observador_sas", ator_id=conta["id"], ip=ip,
                detalhe=extra)
        # `nome` vazio é o primeiro acesso: o casco do observador pergunta o nome
        # antes de qualquer tela (docs/47 §15.5).
        token = criar_token(_reivindicacoes_do_observador(cliente, conta))
        return _resposta(token, "observador_sas", None, None, nome, tem_foto)

    raise ValueError(f"lado desconhecido: {tipo}")


def _geracao(cliente, tipo: str, conta: dict[str, Any]) -> dict[str, str]:
    """O claim `ger` da sessão que nasce: a geração de AGORA da conta (docs/48 §3).

    Sem ele, a sessão de quem já trocou a senha alguma vez cairia na primeira
    requisição (`sessoes_validas.conferir`). Conta que nunca trocou não tem
    geração, e o token sai sem o claim, como antes da 0086.
    """
    geracao = sessoes_validas.geracao_atual(cliente, tipo, str(conta["id"]))
    return {sessoes_validas.CLAIM: geracao} if geracao else {}


def _resposta(token: str, tipo: str, papel: str | None, aluno_id: str | None,
              nome: str, tem_foto: bool) -> dict[str, Any]:
    return {
        "access_token": token,
        "token_type": "bearer",
        "tipo": tipo,
        "papel": papel,
        "aluno_id": aluno_id,
        "nome": nome,
        "temFoto": tem_foto,
    }


def _reivindicacoes_do_aluno(tipo: str, conta: dict[str, Any]) -> dict[str, Any]:
    """O conteúdo do token de aluno. Um lugar só, para o login e a visualização:
    se a visualização montasse o próprio, a primeira reivindicação nova do aluno
    faltaria nela, e a coordenação veria uma tela que o aluno não vê."""
    return {
        "sub": conta["id"], "tipo": tipo, "nome": conta.get("nome") or "",
        "aluno_id": conta["id"], "temFoto": conta.get("foto_perfil_storage") is not None,
    }


def _reivindicacoes_do_observador(cliente, conta: dict[str, Any]) -> dict[str, Any]:
    """O conteúdo do token do observador SAS, para o login e para a coordenação
    que entra como ele (docs/47 §15.11). Um lugar só, pela razão de
    `_reivindicacoes_do_aluno`.

    Leva a geração da conta DELE: `sessoes_validas.conferir` confere o
    observador também na visualização, e a troca de senha dele a encerra.
    """
    return {"sub": conta["id"], "tipo": "observador_sas", "nome": conta.get("nome") or "",
            **_geracao(cliente, "observador_sas", conta)}


def _quem_ve(cliente, por: dict[str, Any]) -> dict[str, Any]:
    """A reivindicação `visualizacao`: quem olha, com a geração da conta dele
    (docs/48 §3), que `sessoes_validas.conferir` confere a cada requisição."""
    return {"tipo": por["tipo"], "id": por["id"], "nome": por.get("nome") or "",
            **_geracao(cliente, por["tipo"], {"id": por["id"]})}


def abrir_visualizacao(cliente, aluno: dict[str, Any], *, por: dict[str, Any],
                       ip: str | None) -> dict[str, Any]:
    """A sessão de ALUNO aberta pela coordenação, só para leitura (docs/49).

    É o token de aluno de sempre, com a reivindicação `visualizacao`, que a trava
    de `app/visualizacao.py` lê. `por` é quem olha: `{"tipo", "id", "nome"}` da
    sessão da coordenação.

    A reivindicação leva também a geração da conta de quem olha (docs/48 §3):
    `sessoes_validas.conferir` confere a coordenação por trás de cada requisição
    da visualização, e trocar a senha ou desativar a conta a encerra junto.

    ⚠️ **Não é login do aluno**, e a auditoria não pode dizer que é: nada de
    `login_ok` com o aluno como ator, nem `ultimo_login_em`. A coluna "Último
    login" da administração e o filtro "já entrou" desta mesma tela leem
    `login_ok` — uma olhada da coordenação faria o aluno parecer ativo. O
    evento é `visualizacao_aluno`, e o ator é QUEM OLHA.
    """
    tipo = "aluno_sas" if aluno.get("populacao") == "sas" else "aluno"
    auditar(
        cliente, "visualizacao_aluno", ator_tipo=por["tipo"], ator_id=por["id"],
        recurso=f"aluno/{aluno['id']}", ip=ip,
        # O nome de quem olha, como no login da coordenação; o do aluno, não,
        # pela regra do login do aluno: o id já cruza com `aluno`.
        detalhe={"nome": por.get("nome") or "", "aluno_tipo": tipo},
    )
    reivindicacoes = {**_reivindicacoes_do_aluno(tipo, aluno), REIVINDICACAO: _quem_ve(cliente, por)}
    token = criar_token(reivindicacoes, expires_delta=VALIDADE_DA_VISUALIZACAO)
    resposta = _resposta(token, tipo, None, aluno["id"], reivindicacoes["nome"],
                         reivindicacoes["temFoto"])
    resposta["visualizacao"] = True
    return resposta


def abrir_visualizacao_do_observador(cliente, observador: dict[str, Any], *, por: dict[str, Any],
                                     ip: str | None) -> dict[str, Any]:
    """A sessão do OBSERVADOR SAS aberta pela coordenação SAS, só para leitura
    (docs/47 §15.11). O mesmo desenho de `abrir_visualizacao`:

    * o token é o do observador de sempre, com a reivindicação `visualizacao`,
      e cada rota responde o que responderia a ele; a trava de só leitura
      (`app/visualizacao.py`) vale pelo método;
    * uma hora;
    * ⚠️ não é login dele: nada de `login_ok` com o observador como ator, nem
      `ultimo_login_em`. O "já entrou" da lista lê justamente esse campo, e
      uma olhada da coordenação faria a conta parecer usada. O evento é
      `visualizacao_observador`, e o ator é QUEM OLHA.
    """
    auditar(
        cliente, "visualizacao_observador", ator_tipo=por["tipo"], ator_id=por["id"],
        recurso=f"observador_sas/{observador['id']}", ip=ip,
        detalhe={"nome": por.get("nome") or ""},
    )
    reivindicacoes = {**_reivindicacoes_do_observador(cliente, observador),
                      REIVINDICACAO: _quem_ve(cliente, por)}
    token = criar_token(reivindicacoes, expires_delta=VALIDADE_DA_VISUALIZACAO)
    resposta = _resposta(token, "observador_sas", None, None, reivindicacoes["nome"],
                         observador.get("foto_perfil_storage") is not None)
    resposta["visualizacao"] = True
    return resposta


def reemitir_token(user: dict[str, Any], mudancas: dict[str, Any]) -> str:
    """A MESMA sessão com alguns claims trocados, e com o `exp` que ela já tinha.

    Dois usos: a troca da própria senha (a geração nova, `routes/conta.py`) e o
    nome que o observador preenche no primeiro acesso (`routes/observador_sas.py`).
    A sessão não ganha horas por isso.
    """
    claims = {k: v for k, v in user.items() if k != "exp"}
    claims.update(mudancas)
    exp = user.get("exp")
    restante = (
        datetime.fromtimestamp(exp, UTC) - datetime.now(UTC) if isinstance(exp, int | float) else None
    )
    if restante is not None and restante <= timedelta(0):
        restante = None  # cai no padrão de criar_token; só um token sem exp chegaria aqui
    return criar_token(claims, expires_delta=restante)


def _registrar_ultimo_login(cliente, tabela: str, conta_id: str) -> None:
    # Melhor esforço: falhar aqui não pode impedir alguém de entrar.
    try:
        cliente.table(tabela).update(
            {"ultimo_login_em": datetime.now(UTC).isoformat()}
        ).eq("id", conta_id).execute()
    except Exception:
        log.warning("nao consegui registrar ultimo_login_em em %s", tabela, exc_info=True)


# ─── As contas SAS de cada porta ────────────────────────────────────────────


def _conta_sas_ativa(cliente, coluna: str, valor: str) -> dict[str, Any] | None:
    """A conta da coordenação SAS por uma das portas, se ativa.

    Base sem a 0084 (coluna ausente) ou sem a 0083 (tabela ausente) volta como
    erro do PostgREST. Aqui isso é "não há conta SAS", nunca erro de quem entra:
    esta função roda no login de toda a coordenação do Ari de Sá, que não pode
    cair por causa do lado SAS.
    """
    try:
        linhas = (
            cliente.table("usuario_coordenacao_sas")
            .select(_TABELA_E_COLUNAS["coordenador_sas"][1])
            .eq(coluna, valor)
            .eq("ativo", True)
            .limit(1)
            .execute()
            .data
        )
    except APIError:
        log.warning("usuario_coordenacao_sas.%s indisponivel (a 0084 nao esta aplicada?)", coluna,
                    exc_info=True)
        return None
    return linhas[0] if linhas else None


def conta_sas_ligada(cliente, usuario_coordenacao_id: str) -> dict[str, Any] | None:
    """A conta SAS da MESMA pessoa de uma conta do Ari de Sá (porta da senha)."""
    return _conta_sas_ativa(cliente, "usuario_coordenacao_id", usuario_coordenacao_id)


# ─── A ficha de escolha ─────────────────────────────────────────────────────


def ficha_de_escolha(lados: list[dict[str, Any]], *, via: str, nome: str,
                     cliente: Any = None) -> dict[str, Any]:
    """A resposta de quem tem mais de um lado: a ficha, os lados e o nome.

    A ficha leva o id de cada conta, para a escolha reler exatamente aquela; a
    resposta leva só os TIPOS, que é o que a tela precisa para desenhar os
    botões.

    Com `cliente`, cada lado da coordenação leva também a geração da conta
    (docs/48 §3): se a senha mudar nos 10 minutos entre a senha digitada e o
    clique, a ficha deixa de valer — senão quem tinha a senha VELHA ganharia uma
    sessão da geração NOVA trocando a ficha depois da troca.
    """
    if len(lados) < 2:
        raise ValueError("ficha de escolha é para quem tem mais de um lado")

    def _lado_na_ficha(l: dict[str, Any]) -> dict[str, Any]:
        item = {"tipo": l["tipo"], "id": str(l["conta"]["id"])}
        if cliente is not None:
            item.update(_geracao(cliente, l["tipo"], l["conta"]))
        return item

    token = criar_token(
        {
            "tipo": TIPO_DA_FICHA,
            "lados": [_lado_na_ficha(l) for l in lados],
            "via": via,
            "nome": nome,
        },
        expires_delta=VALIDADE_DA_FICHA,
    )
    return {"escolha": token, "lados": [l["tipo"] for l in lados], "nome": nome}


def _recusa() -> HTTPException:
    # Uma mensagem só para ficha vencida, adulterada e lado fora dela: o detalhe
    # é para o log, e a tela tem uma saída só, que é entrar de novo.
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="A escolha expirou. Entre de novo.",
    )


def escolher(cliente, ficha: str, tipo: str, *, ip: str | None) -> dict[str, Any]:
    """Troca a ficha pela sessão do lado escolhido, relendo a conta no banco."""
    try:
        conteudo = _decodificar(ficha)
    except JWTError:
        raise _recusa() from None
    if conteudo.get("tipo") != TIPO_DA_FICHA:
        raise _recusa()
    escolhido = next((l for l in conteudo.get("lados") or [] if l.get("tipo") == tipo), None)
    if escolhido is None or tipo not in _TABELA_E_COLUNAS:
        raise _recusa()

    tabela, colunas = _TABELA_E_COLUNAS[tipo]
    linhas = (
        cliente.table(tabela).select(colunas).eq("id", escolhido["id"]).limit(1).execute().data
    )
    conta = linhas[0] if linhas else None
    if not conta or not conta.get("ativo"):
        auditar(cliente, "login_falhou", ator_tipo=tipo, ator_id=escolhido["id"], ip=ip,
                detalhe={"motivo": "inativo_na_escolha", "via": conteudo.get("via")})
        raise _recusa()
    if tipo in sessoes_validas.TABELA_DO_TIPO:
        # A senha pode ter mudado nos 10 minutos entre ela e o clique: a ficha
        # da geração velha vale o que vale uma sessão da geração velha, nada
        # (docs/48 §3.2). O 503 de leitura sobe como está.
        try:
            sessoes_validas.conferir(
                {"tipo": tipo, "sub": str(escolhido["id"]),
                 sessoes_validas.CLAIM: escolhido.get(sessoes_validas.CLAIM)}, cliente
            )
        except HTTPException as recusa:
            if recusa.status_code != status.HTTP_401_UNAUTHORIZED:
                raise
            auditar(cliente, "login_falhou", ator_tipo=tipo, ator_id=escolhido["id"], ip=ip,
                    detalhe={"motivo": "senha_trocada_na_escolha", "via": conteudo.get("via")})
            raise _recusa() from None
    if tipo in ("aluno", "aluno_sas"):
        # A população pode ter mudado entre a ficha e o clique: vale a de agora.
        tipo = "aluno_sas" if conta.get("populacao") == "sas" else "aluno"
    return abrir_sessao(cliente, lado(tipo, conta), ip=ip, via=str(conteudo.get("via") or "?"),
                        detalhe={"escolheu": True})
