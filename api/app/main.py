"""Aplicação FastAPI. Ponto de entrada do backend.

Rodar localmente:
    uvicorn app.main:app --reload --port 8000

OpenAPI: http://localhost:8000/docs
"""

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .canvas_sync import estado as estado_do_sync
from .canvas_sync import rotas as canvas_sync_rotas
from .chat import rotas as chat_rotas
from .config import get_settings
from .gravacoes_aula import consulta as gravacoes_consulta
from .gravacoes_aula import rotas as gravacoes_rotas
from .mcp.configuracao import get_configuracao_mcp
from .mcp.configuracao import registrar_no_log as registrar_configuracao_do_mcp
from .observabilidade import (
    configurar_logging,
    handler_erro_nao_tratado,
    middleware_request_id,
)
from .push.chaves import ChaveVapidInvalida
from .push.chaves import ler_chave as ler_chave_vapid
from .routes import (
    administracao,
    alertas,
    alunos,
    arquivos,
    auditoria,
    aulas_ao_vivo,
    auth,
    auth_canvas,
    banco,
    cadastro_canvas,
    cantina,
    captacao,
    ciclos,
    conta,
    coordenacao_sas,
    criterios,
    dimensoes,
    disparos,
    email_eventos,
    esqueci_senha,
    foto_perfil,
    horario_estudos,
    mcp_emails_ia,
    mcp_tokens,
    me,
    missao,
    notas,
    notas_sas,
    oauth_mcp,
    observador_sas,
    push,
    push_eventos,
    simulados,
    simulados_produzidos,
    uploads,
    visualizacao,
)
from .supabase_client import get_supabase
from .visualizacao import middleware_visualizacao_so_leitura


def _validar_configuracao(settings) -> None:
    """Recusa subir com configuração insegura. Ver docs/14 §4.1.

    Roda SEMPRE. Os defaults de desenvolvimento só passam quando APP_ENV é
    explicitamente "dev" ou "test" — e como o default de `app_env` agora é
    "production" (config.py), esquecer a variável falha fechado.

    Compara contra vazio além do valor-sentinela: `COORDENADOR_SENHA=` (declarada
    sem valor) é o erro mais comum de painel de plataforma, e passava na
    comparação por igualdade — autenticando com senha vazia.

    POSTGREST_TOKEN de propósito NÃO é exigido: nesta topologia o PostgREST não
    tem porta publicada e só a API o alcança (infra/vps/docker-compose.yml).
    Quem contém o acesso é a rede, não um token.
    """
    if settings.app_env in ("dev", "test"):
        return

    problemas: list[str] = []

    if not settings.jwt_secret_key or settings.jwt_secret_key == "dev-secret-change-in-production":
        problemas.append("JWT_SECRET_KEY vazia ou no default de dev (valor público no repositório)")
    elif len(settings.jwt_secret_key) < 32:
        problemas.append("JWT_SECRET_KEY curta demais — use ao menos 32 caracteres")

    if not settings.coordenador_senha or settings.coordenador_senha == "tioleo123":
        problemas.append("COORDENADOR_SENHA vazia ou no default demo")

    if not settings.scheduler_secret:
        problemas.append("SCHEDULER_SECRET vazia — os 4 jobs agendados devolveriam 503 em silêncio")

    # `segredo_lembrete` (config.py) cai na JWT_SECRET_KEY quando esta está
    # vazia. O token do link de descadastro é HMAC(segredo, e-mail) truncado em
    # 64 bits, e vai por e-mail em claro para centenas de alunos — ou seja, o
    # segredo de SESSÃO viraria um oráculo distribuído por e-mail. Só é exigido
    # com o lembrete ligado, que é quando esses links passam a existir.
    if settings.lembrete_aluno_ativo and not settings.lembrete_token_secret:
        problemas.append(
            "LEMBRETE_TOKEN_SECRET vazia com LEMBRETE_ALUNO_ATIVO=true — o link de "
            "descadastro seria assinado com a JWT_SECRET_KEY e enviado por e-mail"
        )

    if settings.email_destinatario_teste:
        problemas.append(
            "EMAIL_DESTINATARIO_TESTE preenchida — TODO e-mail de aluno seria "
            "redirecionado para um endereço só"
        )

    if settings.storage_dir and "localhost" in settings.api_base_url:
        problemas.append(
            "API_BASE_URL aponta para localhost — o link de download do aluno "
            "apontaria para a máquina dele"
        )

    if any("localhost" in origem for origem in settings.cors_origins_list):
        problemas.append("CORS_ALLOW_ORIGINS contém localhost")

    # O botão do "esqueci minha senha" aponta para cá (docs/48 §5.5). Com o
    # default de dev, o e-mail mandaria a coordenação para a máquina dela.
    if not settings.url_do_site.startswith("https://") or "localhost" in settings.url_do_site:
        problemas.append(
            "URL_DO_SITE precisa ser https e não localhost — é o link do e-mail de "
            "senha nova (ex.: https://portalsas.online)"
        )

    # Vazia é "push desligado", e passa. Preenchida e ilegível é erro de deploy:
    # subir com ela faria o botão "Ativar avisos" aparecer e falhar para todo
    # mundo (docs/45 §5.1).
    if settings.push_vapid_chave_privada:
        try:
            ler_chave_vapid(settings.push_vapid_chave_privada)
        except ChaveVapidInvalida as erro:
            problemas.append(f"PUSH_VAPID_CHAVE_PRIVADA preenchida e inválida ({erro})")
        if not settings.push_vapid_contato.startswith(("https://", "mailto:")):
            problemas.append("PUSH_VAPID_CONTATO precisa começar com https:// ou mailto: (RFC 8292)")
        elif "localhost" in settings.push_vapid_contato:
            problemas.append("PUSH_VAPID_CONTATO aponta para localhost — a Apple recusa o envio")

    if problemas:
        raise RuntimeError(
            f"Configuração insegura para APP_ENV={settings.app_env}:\n  - "
            + "\n  - ".join(problemas)
            + "\n\nCorrija as variáveis, ou declare APP_ENV=dev se for ambiente local."
        )


def create_app() -> FastAPI:
    settings = get_settings()
    _validar_configuracao(settings)
    configurar_logging()
    # A tela de Conexões de IA e o OAuth leem MCP_* do ambiente DESTE
    # processo, e o MCP do dele: o valor que valeu vai ao log, para comparar
    # com a linha que o MCP escreve ao subir (app/mcp/configuracao.py). MCP_*
    # torto não derruba a API — a cantina e o resto não dependem dele (o
    # mesmo raciocínio de `configuracao.problemas_do_oauth`); as rotas do MCP
    # é que falham, como antes.
    try:
        registrar_configuracao_do_mcp(get_configuracao_mcp(), "api")
    except Exception as erro:
        logging.getLogger("sas.mcp.configuracao").error(
            "[AÇÃO NECESSÁRIA] configuração MCP_* inválida no ambiente da API (%s)", type(erro).__name__
        )
    # Fora de dev, a superfície da API não é publicada: /docs e /openapi.json
    # entregam as ~50 rotas e os schemas de corpo a qualquer visitante
    # (docs/14 §5). O nginx de produção também bloqueia esses caminhos — as
    # duas camadas são de propósito: a do nginx protege mesmo com a API
    # exposta por engano, esta protege mesmo sem o nginx na frente.
    _dev = settings.app_env in ("dev", "test")
    app = FastAPI(
        title="SAS · API",
        description="Backend da interface de coordenação ITA/IME do Colégio Ari de Sá.",
        version="0.0.1",
        docs_url="/docs" if _dev else None,
        redoc_url="/redoc" if _dev else None,
        openapi_url="/openapi.json" if _dev else None,
    )

    # A trava de só leitura de quem vê como um aluno (docs/49). Registrada ANTES
    # do request id porque o último registrado é o de FORA: assim ela roda
    # dentro dele, e o 403 dela sai com o `X-Request-Id` e a linha de log.
    app.middleware("http")(middleware_visualizacao_so_leitura)
    app.middleware("http")(middleware_request_id)
    app.add_exception_handler(Exception, handler_erro_nao_tratado)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH"],
        allow_headers=["*"],
    )

    app.include_router(auth.router)
    app.include_router(esqueci_senha.router)
    app.include_router(conta.router)
    app.include_router(auth_canvas.router)
    app.include_router(me.router)
    app.include_router(foto_perfil.router)
    # Avisos no aparelho (docs/45): aluno e coordenação, mesma rota, como a foto.
    app.include_router(push.router)
    # Os eventos que o cron dispara (X-Scheduler-Secret), em router à parte.
    app.include_router(push_eventos.router)
    app.include_router(horario_estudos.router)
    # A aba Aulas do aluno SAS (docs/47 §12): só leitura, pela capacidade `aluno.aulas`.
    app.include_router(aulas_ao_vivo.router)
    # A aba Notas do aluno SAS (docs/47 §13): só leitura, pela capacidade `aluno.notas`.
    app.include_router(notas_sas.router)
    app.include_router(alertas.router)
    app.include_router(alunos.router)
    app.include_router(simulados.router)
    app.include_router(notas.router)
    app.include_router(ciclos.router)
    app.include_router(criterios.router)
    app.include_router(auditoria.router)
    app.include_router(banco.router)
    app.include_router(missao.router)
    app.include_router(administracao.router)
    # A coordenação SAS (docs/47 §5.4): só a lista de alunos por turma, e só
    # para o tipo de sessão `coordenador_sas`, no router inteiro.
    app.include_router(coordenacao_sas.router)
    # O observador SAS (docs/47 §15): as quatro telas dele, com os alunos tirados
    # do token, e só para o tipo de sessão `observador_sas`, no router inteiro.
    app.include_router(observador_sas.router)
    # Entrar como um aluno (docs/49): as duas coordenações, cada uma na própria
    # população. A trava de só leitura é o middleware lá em cima.
    app.include_router(visualizacao.router)
    # Criar aluno no Canvas e matricular, um por vez ou por SIS Import —
    # só administrador, no router inteiro (docs/46).
    app.include_router(cadastro_canvas.router)
    # Conexões de IA: emitir e revogar o token do MCP da coordenação. O MCP
    # em si é outro processo (`python -m app.mcp`, docs/43 §5.1).
    app.include_router(mcp_tokens.router)
    # Os e-mails das contas de IA (decisão de 26/10): quem os cadastra é o
    # coordenador logado; é por eles que a conexão OAuth é aprovada.
    app.include_router(mcp_emails_ia.router)
    # O OAuth dos conectores do claude.ai e do ChatGPT (docs/43 §5.3, Fase 3):
    # as portas do protocolo são públicas, como o RFC manda, e o consentimento
    # também, desde 26/10 — aprovar pede o código enviado ao e-mail da conta
    # de IA, não a sessão do SAS. Sem MCP_EMISSOR_OAUTH, tudo dá 404.
    app.include_router(oauth_mcp.router)
    app.include_router(oauth_mcp.router_consentimento)
    # Três routers num módulo só: a cantina, o aluno e a coordenação têm guards
    # diferentes, e cada um carrega o seu no piso (docs/38 §3).
    app.include_router(cantina.router)
    app.include_router(cantina.router_aluno)
    app.include_router(cantina.router_admin)
    app.include_router(captacao.router)
    # Os simulados que a coordenação produz (docs/51): só leitura, para a
    # coordenação do Ari de Sá. O que entra, entra pela carga.
    app.include_router(simulados_produzidos.router)
    app.include_router(dimensoes.router)
    app.include_router(uploads.router)
    if settings.storage_dir:
        # Só faz sentido com o Storage local; no modo Supabase o download vai
        # direto pro bucket. Ver app/routes/arquivos.py.
        app.include_router(arquivos.router)
    app.include_router(chat_rotas.router)
    app.include_router(canvas_sync_rotas.router)
    app.include_router(disparos.router)
    app.include_router(gravacoes_rotas.router)
    # Leitura do painel: JWT de coordenador, não X-Scheduler-Secret.
    app.include_router(gravacoes_consulta.router)
    # O webhook do SNS é o único endpoint público que não dá para proteger por
    # header custom nem por VPN — quem chama é a AWS. A verificação de
    # assinatura ainda não existe e o handler faz GET cego na SubscribeURL
    # (docs/14 §4.2). Enquanto o envio de e-mail está desligado (decisão de
    # 21/08, docs/15 §2), o router não é registrado: o SSRF deixa de ter
    # superfície em vez de ser remendado. Ligar o e-mail = preencher
    # SES_WEBHOOK_TOKEN, e aí a verificação de assinatura vira pré-requisito.
    if settings.ses_webhook_token:
        app.include_router(email_eventos.router)

    @app.get("/health", tags=["meta"])
    async def health() -> dict[str, str]:
        # LIVENESS: "o processo está de pé?". É o que o healthcheck do Docker
        # consulta, então NÃO pode depender do banco nem do agendador — senão
        # um cron parado faria o container reiniciar em loop, o que não
        # conserta nada.
        #
        # Sem `env`: o campo era sondável sem autenticação e dizia a qualquer
        # visitante se o guard de configuração estava ativo (docs/14 §4.1).
        return {"status": "ok"}

    @app.get("/health/ready", tags=["meta"])
    async def health_ready():
        """READINESS: "o sistema está fazendo o trabalho dele?".

        Existe por causa do modo de falha mais provável de toda a migração: o
        agendador parar de disparar. Nesse cenário a API responde 200 em tudo,
        o /health diz ok, e os dados simplesmente congelam — o coordenador só
        percebe dias depois, ao notar que as notas do último simulado não
        apareceram (docs/14 §5, ops).

        Duas checagens: o PostgREST responde, e existe sincronização com
        sucesso na janela esperada. Devolve 503 quando algo está degradado,
        para que um monitor externo consiga alertar.
        """
        problemas: list[str] = []
        detalhe: dict = {}

        try:
            cliente = get_supabase()
            cliente.table("materia").select("id").limit(1).execute()
            detalhe["banco"] = "ok"
        except Exception as exc:
            detalhe["banco"] = "falhou"
            problemas.append(f"banco inacessível: {type(exc).__name__}")

        # A regra do "sync atrasado" e o SYNC_ALERTA_MINUTOS moram em
        # canvas_sync/estado.py, que a tool do assistente também lê (docs/43
        # §4.3). O limite é lido aqui, fora do `try`, no ponto em que sempre
        # foi: variável inválida é erro de configuração e derruba a rota, em vez
        # de virar "não consegui ler o histórico".
        limite_min = estado_do_sync.limite_em_minutos()
        if "banco" in detalhe and detalhe["banco"] == "ok":
            try:
                sync = estado_do_sync.ultimo_sync(cliente, limite_minutos=limite_min)
            except Exception as exc:
                problemas.append(f"não consegui ler o histórico de sync: {type(exc).__name__}")
            else:
                detalhe["ultimo_sync"] = sync["ultimoSync"]
                if sync["ultimoSync"] is None:
                    problemas.append("nenhuma sincronização com sucesso registrada")
                else:
                    detalhe["ha_minutos"] = sync["haMinutos"]
                    if sync["atrasado"]:
                        problemas.append(
                            f"sem sync bem-sucedido há {sync['haMinutos']} min "
                            f"(limite {limite_min})"
                        )

        if problemas:
            return JSONResponse(
                status_code=503,
                content={"status": "degradado", "problemas": problemas, **detalhe},
            )
        return {"status": "ok", **detalhe}

    return app


app = create_app()
