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
  * **não serve a coordenação.** Saiu em 04/09 (docs/35 §11.6): a coordenação
    entra por e-mail + senha, e só por isso. A coluna
    `usuario_coordenacao.canvas_user_id` FICA — apagar perde dado —, mas
    deixou de valer para login, e o vínculo automático por e-mail no primeiro
    acesso saiu junto.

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
from ..auth import ALGORITHM, criar_token
from ..config import get_settings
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
    # Não há mais nada a tentar quando o id não é de aluno nenhum. O vínculo
    # automático por e-mail que ficava aqui existia só para a coordenação —
    # ele ligava a conta ao Canvas no primeiro login — e saiu com o SSO da
    # coordenação (docs/35 §11.6). Aluno já vem ligado pelo sync, então para
    # ele o vínculo nunca foi necessário.
    cliente = get_supabase()
    token, tipo, ator_id = _sessao_para(cliente, canvas_user_id)
    if token is None:
        auditar(cliente, "login_falhou", canal="acesso", ator_tipo="canvas",
                ator_id=canvas_user_id, ip=ip, detalhe={"motivo": "sem_conta_no_sas"})
        return RedirectResponse("/login?canvas=sem-conta")
    if tipo == "aluno" and not _acesso_liberado(cliente, str(ator_id)):
        auditar(cliente, "login_falhou", canal="acesso", ator_tipo="aluno",
                ator_id=ator_id, ip=ip, detalhe={"motivo": "serie_sem_acesso"})
        return RedirectResponse("/login?canvas=em-breve")

    # ⚠️ `ator_id` é o id do aluno NO SAS, nunca o número do Canvas. A trilha é
    # cruzada por esse id em dois lugares — a coluna "Último login" da tela de
    # administração (`administracao.py::_ultimo_login_por_aluno`) e o avatar da
    # tela de auditoria —, e os dois casam com `aluno.id`. Gravar o número do
    # Canvas aqui fazia a coluna dizer "nunca" para TODO aluno, para sempre:
    # enquanto existiu login por matrícula era ele que gravava o id certo, e
    # esse ramo saiu em 04/09 (docs/35 §11.5). O número do Canvas continua na
    # trilha, mas como detalhe — que é o papel dele.
    auditar(cliente, "login_ok", canal="acesso", ator_tipo=tipo, ator_id=ator_id,
            ip=ip, detalhe={"via": "canvas", "canvas_user_id": canvas_user_id})
    # O front lê o token do fragmento (#), que não vai ao servidor nem fica
    # em log de acesso, grava na sessão e limpa a URL.
    return RedirectResponse(f"/login/canvas#token={token}&tipo={tipo}&proximo={proximo}")


def _acesso_liberado(cliente, aluno_id: str) -> bool:
    """O aluno é de uma série que já entra? (`SERIES_COM_ACESSO_DO_ALUNO`, docs/44 §4)

    O sync traz o 1º e o 2º ano antes de o acesso abrir: a coordenação confere os
    números primeiro. Sem matrícula ativa, decide como sempre decidiu (entra), e o
    3º está sempre liberado: esta trava não tira o acesso de ninguém que já tinha.
    """
    series = series_atuais_do_aluno(cliente, aluno_id)
    return not series or bool(series & get_settings().series_com_acesso)


def _sessao_para(
    cliente, canvas_user_id: str
) -> tuple[str | None, str | None, str | None]:
    """JWT do SAS para o ALUNO dono desse canvas_user_id, com o id dele.

    Devolve TRÊS coisas, e a terceira é o id do aluno no SAS — não o do Canvas.
    Quem chama precisa dele para a auditoria; ver o ⚠️ no `callback`.

    O ramo do coordenador saiu em 04/09 (docs/35 §11.6). Ele vinha ANTES do
    aluno de propósito, porque um coordenador também matriculado em curso
    entraria como aluno — hoje esse caso deixou de existir pelo outro lado:
    quem é da coordenação simplesmente não entra por aqui, e se a conta dela
    também for aluno no Canvas, entra como aluno mesmo. Quem precisa do painel
    usa e-mail + senha.
    """
    aluno = _aluno_do_canvas(cliente, canvas_user_id)
    if aluno and aluno.get("ativo"):
        # A população decide o tipo da sessão, e o tipo decide tudo o que o
        # aluno vê: o aluno SAS tem só a aba Estudar (docs/47 §5). Valor que
        # esta versão não conhece fica com o Ari de Sá, que é o que a coluna
        # diz por padrão — não existe terceira área para onde mandá-lo.
        tipo = "aluno_sas" if aluno.get("populacao") == "sas" else "aluno"
        token = criar_token({
            "sub": aluno["id"], "tipo": tipo, "nome": aluno["nome"], "aluno_id": aluno["id"],
            "temFoto": aluno.get("foto_perfil_storage") is not None,
        })
        return token, tipo, aluno["id"]
    return None, None, None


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
