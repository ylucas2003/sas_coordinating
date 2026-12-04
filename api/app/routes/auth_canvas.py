"""Login pelo Canvas — OAuth2 por redirect (docs/18 §4.2, docs/35 §11.5).

Por que o Canvas é o provedor de identidade: 876 de 876 alunos ativos já
têm `canvas_user_id`, e só 1 tinha senha no SAS (22/08/2026). A escola já
provisionou e verificou essas contas; pedir CPF + nome + RA para "ver se o
cara está falando a verdade" (coordenação, 21/08 19h15) seria refazer o que
o Canvas fez.

Desde 04/09 este é o **único** caminho de entrada do aluno, e é só do aluno.

O fluxo, em três passos, nenhum deles com JS de terceiro no front:

  GET /auth/canvas/iniciar   → 302 para {canvas}/login/oauth2/auth com um
                               `state` assinado (CSRF).
  GET /auth/canvas/callback  → troca o `code` por token servidor-a-servidor,
                               pergunta "quem é você?" ao Canvas, acha o
                               aluno no banco e devolve o JWT do SAS num
                               redirect para o front.
  "já logado entra direto"   → é o próprio redirect: o browser leva a
                               sessão do Canvas e volta sem tela nenhuma.

O que este módulo NÃO faz, de propósito:
  * não cria aluno: identidade que o Canvas atesta mas não existe em
    `aluno` é recusada. O Canvas diz QUEM é; o SAS decide quem ENTRA
    (e é o painel de administrador que gerencia isso — docs/18 §4.6).
  * não guarda o access_token do Canvas: é usado uma vez e descartado. O
    SAS continua agindo no Canvas com o token de Admin, como sempre.
  * **não serve a coordenação do Ari de Sá.** Saiu em 04/09 (docs/35 §11.6):
    ela entra por e-mail + senha, e só por isso. A coluna
    `usuario_coordenacao.canvas_user_id` FICA — apagar perde dado —, mas
    deixou de valer para login, e o vínculo automático por e-mail no primeiro
    acesso saiu junto.

**A coordenação SAS entra por aqui desde 04/12/2026** (docs/47 §10), pelo
`usuario_coordenacao_sas.canvas_user_id` (0084), a pedido do usuário: "o login
pelo Canvas, igual é o [aluno] SAS". O mesmo Canvas pode abrir dois lados
(aluno e coordenação SAS); aí a pessoa escolhe na tela (`app/sessoes.py`).
Canvas fora do ar também tranca a coordenação SAS, que não tem segunda porta,
salvo quem é dos dois lados e entra pela senha do Ari de Sá.

⚠️ **O SSO foi testado em produção em 04/09 e funciona.** Este aviso substitui
   o anterior, escrito antes de existir a Developer Key, que dizia que o fluxo
   "só pode ser verificado quando CANVAS_CLIENT_ID/SECRET existirem" e que a
   senha era o fallback quando o Canvas caísse. As duas coisas deixaram de ser
   verdade: a chave existe, e a senha do aluno não existe mais.

⚠️ **A consequência nova, e ela é permanente:** Canvas fora do ar = NENHUM
   aluno entra. Não há segunda porta. Para a coordenação continua havendo, e é
   por isso que ela ficou do lado da senha.
"""

from __future__ import annotations

import contextlib
import logging
import secrets
import time
from urllib.parse import quote, urlencode

import httpx
from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import RedirectResponse
from jose import JWTError, jwt
from postgrest.exceptions import APIError

from ..auditoria import registrar as auditar
from ..auth import ALGORITHM
from ..config import get_settings
from ..sessoes import abrir_sessao, conta_sas_do_canvas, ficha_de_escolha, lado
from ..stats.aluno_jornada import series_atuais_do_aluno
from ..supabase_client import get_supabase

log = logging.getLogger("sas.auth.canvas")

router = APIRouter(prefix="/auth/canvas", tags=["auth"])

# O `state` vive só o tempo de ir ao Canvas e voltar.
_STATE_VALIDADE_SEGUNDOS = 10 * 60


def _configurado() -> bool:
    s = get_settings()
    return bool(s.canvas_base_url and s.canvas_client_id and s.canvas_client_secret)


@router.get("/disponivel")
async def sso_disponivel() -> dict:
    """A tela de login pergunta antes de mostrar o botão."""
    return {"disponivel": _configurado()}


def _assinar_state(proximo: str) -> str:
    """CSRF: o `state` é um JWT curto com um nonce e o destino pós-login.
    Assinado com o mesmo segredo da sessão — se ele vazar, o SSO é o menor
    dos problemas."""
    s = get_settings()
    return jwt.encode(
        {"n": secrets.token_urlsafe(16), "p": proximo, "exp": int(time.time()) + _STATE_VALIDADE_SEGUNDOS},
        s.jwt_secret_key, algorithm=ALGORITHM,
    )


def _verificar_state(state: str) -> str:
    """Devolve o destino pós-login; levanta se o state for inválido/vencido."""
    s = get_settings()
    try:
        payload = jwt.decode(state, s.jwt_secret_key, algorithms=[ALGORITHM])
    except JWTError:
        raise HTTPException(status_code=400, detail="state inválido ou expirado") from None
    proximo = str(payload.get("p") or "/")
    # Só caminho relativo: um `state` com URL absoluta viraria open redirect.
    return proximo if proximo.startswith("/") and not proximo.startswith("//") else "/"


@router.get("/iniciar")
async def iniciar(proximo: str = Query("/", description="para onde voltar depois do login")) -> RedirectResponse:
    if not _configurado():
        raise HTTPException(status_code=503, detail="Login pelo Canvas não está configurado.")
    s = get_settings()
    params = {
        "client_id": s.canvas_client_id,
        "response_type": "code",
        "redirect_uri": s.canvas_oauth_redirect_uri,
        "state": _assinar_state(proximo),
        # Só identidade. Sem escopo, o Canvas entrega o que o usuário já vê —
        # e o SAS não precisa de mais nada dele nesta credencial.
        "scope": "url:GET|/api/v1/users/:id",
    }
    return RedirectResponse(f"{s.canvas_base_url.rstrip('/')}/login/oauth2/auth?{urlencode(params)}")


@router.get("/callback")
async def callback(
    request: Request,
    code: str | None = Query(None),
    state: str | None = Query(None),
    error: str | None = Query(None),
    error_description: str | None = Query(None),
) -> RedirectResponse:
    if not _configurado():
        raise HTTPException(status_code=503, detail="Login pelo Canvas não está configurado.")
    if error or not code or not state:
        # `access_denied` é o usuário recusando na tela do Canvas — volta sem
        # drama. Qualquer outro `error` é configuração (chave desligada, URI
        # errada, escopo não permitido) e precisa aparecer: foi engolir isso
        # como "cancelado" que fez um `unauthorized_client` parecer que "nada
        # acontece" ao clicar.
        if error and error != "access_denied":
            log.warning("canvas recusou o login: %s — %s", error, error_description)
            return RedirectResponse(f"/login?canvas=recusado&motivo={quote(error)}")
        return RedirectResponse("/login?canvas=cancelado")
    proximo = _verificar_state(state)
    s = get_settings()
    ip = request.client.host if request.client else None

    # 1. code → token, servidor a servidor. O secret nunca vai ao browser.
    async with httpx.AsyncClient(timeout=15) as http:
        try:
            r = await http.post(
                f"{s.canvas_base_url.rstrip('/')}/login/oauth2/token",
                data={
                    "grant_type": "authorization_code",
                    "client_id": s.canvas_client_id,
                    "client_secret": s.canvas_client_secret,
                    "redirect_uri": s.canvas_oauth_redirect_uri,
                    "code": code,
                },
            )
            if r.status_code >= 400:
                # O corpo diz POR QUE (invalid_grant, invalid_client, redirect
                # errada…) — sem ele o erro é só "400" e não se diagnostica.
                log.warning("canvas recusou o code: HTTP %s — %s", r.status_code, r.text[:300])
                return RedirectResponse("/login?canvas=falhou")
        except (httpx.HTTPError, httpx.TimeoutException) as exc:
            log.warning("canvas fora de alcance na troca do code: %s", exc)
            return RedirectResponse("/login?canvas=falhou")
        dados = r.json()
        access_token = dados.get("access_token")
        usuario = dados.get("user") or {}
        canvas_user_id = str(usuario.get("id") or "")
        log.info("canvas entregou token: user=%s campos=%s", canvas_user_id or "?", sorted(dados))

        # 2. Quem é? A resposta do /token já traz {id, name}; confirma no
        #    /users/self para não depender desse campo opcional.
        if not canvas_user_id and access_token:
            try:
                me = await http.get(
                    f"{s.canvas_base_url.rstrip('/')}/api/v1/users/self",
                    headers={"Authorization": f"Bearer {access_token}"},
                )
                if me.status_code >= 400:
                    log.warning("canvas recusou /users/self: HTTP %s — %s", me.status_code, me.text[:300])
                    return RedirectResponse("/login?canvas=falhou")
                canvas_user_id = str(me.json().get("id") or "")
            except (httpx.HTTPError, httpx.TimeoutException) as exc:
                log.warning("canvas fora de alcance em /users/self: %s", exc)
                return RedirectResponse("/login?canvas=falhou")

        # 3. O token do usuário não serve para mais nada: revoga.
        if access_token:
            # Melhor-esforço: o token expira sozinho em 1 h de qualquer jeito.
            with contextlib.suppress(httpx.HTTPError, httpx.TimeoutException):
                await http.delete(
                    f"{s.canvas_base_url.rstrip('/')}/login/oauth2/token",
                    headers={"Authorization": f"Bearer {access_token}"},
                )

    if not canvas_user_id:
        log.warning("canvas não disse quem é o usuário (sem id no token nem em /users/self)")
        return RedirectResponse("/login?canvas=falhou")

    # 4. Quem entra? O Canvas disse quem é; o banco diz se entra.
    #
    # Não há mais nada a tentar quando o id não é de ninguém. O vínculo
    # automático por e-mail que ficava aqui existia só para a coordenação do Ari
    # de Sá — ele ligava a conta ao Canvas no primeiro login — e saiu com o SSO
    # dela (docs/35 §11.6). A coordenação SAS, que entra por aqui desde 04/12
    # (docs/47 §10), já nasce ligada: `criar_coordenador_sas.py --canvas-user-id`.
    cliente = get_supabase()
    lados = _lados_do_canvas(cliente, canvas_user_id)
    if not lados:
        auditar(cliente, "login_falhou", canal="acesso", ator_tipo="canvas",
                ator_id=canvas_user_id, ip=ip, detalhe={"motivo": "sem_conta_no_sas"})
        return RedirectResponse("/login?canvas=sem-conta")

    # A trava de série (docs/44 §4) é só do aluno do Ari de Sá. Ela tira o lado,
    # não a pessoa: quem também é da coordenação SAS continua entrando nela.
    liberados = [
        l for l in lados
        if l["tipo"] != "aluno" or _acesso_liberado(cliente, str(l["conta"]["id"]))
    ]
    if not liberados:
        aluno_id = lados[0]["conta"]["id"]
        auditar(cliente, "login_falhou", canal="acesso", ator_tipo="aluno",
                ator_id=aluno_id, ip=ip, detalhe={"motivo": "serie_sem_acesso"})
        return RedirectResponse("/login?canvas=em-breve")

    # O front lê tudo do fragmento (#), que não vai ao servidor nem fica em log
    # de acesso, grava e limpa a URL.
    if len(liberados) > 1:
        ficha = ficha_de_escolha(liberados, via="canvas", nome=liberados[0]["conta"].get("nome") or "")
        fragmento = urlencode({
            "escolha": ficha["escolha"], "lados": ",".join(ficha["lados"]),
            "nome": ficha["nome"], "proximo": proximo,
        })
        return RedirectResponse(f"/login/canvas#{fragmento}")

    # ⚠️ O `ator_id` da auditoria é o id NO SAS, nunca o número do Canvas. A
    # trilha é cruzada por esse id em dois lugares — a coluna "Último login" da
    # tela de administração (`administracao.py::_ultimo_login_por_aluno`) e o
    # avatar da tela de auditoria —, e os dois casam com o id da conta. Gravar o
    # número do Canvas fazia a coluna dizer "nunca" para TODO aluno (docs/35
    # §11.5). O número do Canvas continua na trilha, como detalhe.
    sessao = abrir_sessao(cliente, liberados[0], ip=ip, via="canvas",
                          detalhe={"canvas_user_id": canvas_user_id})
    return RedirectResponse(
        f"/login/canvas#token={sessao['access_token']}&tipo={sessao['tipo']}&proximo={proximo}"
    )


def _acesso_liberado(cliente, aluno_id: str) -> bool:
    """O aluno é de uma série que já entra? (`SERIES_COM_ACESSO_DO_ALUNO`, docs/44 §4)

    O sync traz o 1º e o 2º ano antes de o acesso abrir: a coordenação confere os
    números primeiro. Sem matrícula ativa, decide como sempre decidiu (entra), e o
    3º está sempre liberado: esta trava não tira o acesso de ninguém que já tinha.
    """
    series = series_atuais_do_aluno(cliente, aluno_id)
    return not series or bool(series & get_settings().series_com_acesso)


def _lados_do_canvas(cliente, canvas_user_id: str) -> list[dict]:
    """Os lados que esse Canvas abre: o aluno e a coordenação SAS, se ativos.

    O aluno vem primeiro, e é quase sempre o único. A coordenação SAS entra aqui
    desde 04/12 (docs/47 §10). Quem tem os dois escolhe na tela, e quem tem um
    só entra direto, como sempre.

    A coordenação do Ari de Sá NÃO está aqui, nem quando a mesma pessoa tem conta
    SAS: ela entra só por e-mail e senha (docs/35 §11.6), e
    `usuario_coordenacao.canvas_user_id` deixou de valer para login em 04/09.
    """
    lados: list[dict] = []
    aluno = _aluno_do_canvas(cliente, canvas_user_id)
    if aluno and aluno.get("ativo"):
        # A população decide o tipo da sessão, e o tipo decide tudo o que o
        # aluno vê: o aluno SAS tem só a aba Estudar (docs/47 §5). Valor que
        # esta versão não conhece fica com o Ari de Sá, que é o que a coluna
        # diz por padrão — não existe terceira área para onde mandá-lo.
        lados.append(lado("aluno_sas" if aluno.get("populacao") == "sas" else "aluno", aluno))
    coordenacao_sas = conta_sas_do_canvas(cliente, canvas_user_id)
    if coordenacao_sas:
        lados.append(lado("coordenador_sas", coordenacao_sas))
    return lados


_COLUNAS_DO_ALUNO = "id, nome, ativo, foto_perfil_storage"

# `undefined_column` (42703): a coluna `populacao` é da 0083.
_ERRO_COLUNA_INEXISTENTE = "42703"


def _aluno_do_canvas(cliente, canvas_user_id: str) -> dict | None:
    """O aluno dono desse canvas_user_id, com a população quando a coluna existe.

    O segundo SELECT é pelo motivo de `routes/auth.py::_buscar_conta`: numa base
    sem a 0083 o PostgREST recusa o select INTEIRO com 42703, e esta é a ÚNICA
    porta do aluno — sem o retry, nenhum aluno entraria até o `migrate up`.
    Sem a coluna, todo aluno é do Ari de Sá, que é o padrão dela.
    """
    try:
        linhas = (
            cliente.table("aluno")
            .select(f"{_COLUNAS_DO_ALUNO}, populacao")
            .eq("canvas_user_id", canvas_user_id)
            .limit(1)
            .execute()
            .data
        )
    except APIError as erro:
        if erro.code != _ERRO_COLUNA_INEXISTENTE:
            raise
        log.warning("aluno.populacao nao existe nesta base (a 0083 nao esta aplicada)")
        linhas = (
            cliente.table("aluno")
            .select(_COLUNAS_DO_ALUNO)
            .eq("canvas_user_id", canvas_user_id)
            .limit(1)
            .execute()
            .data
        )
    return linhas[0] if linhas else None
