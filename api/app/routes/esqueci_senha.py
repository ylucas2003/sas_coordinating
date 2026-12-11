"""Esqueci minha senha: pedir por e-mail, conferir o link e redefinir (docs/48 §5).

Três rotas públicas, em `/auth/` porque não há sessão:

  POST /auth/esqueci            pede: 202 sempre, e o e-mail sai depois da resposta
  POST /auth/esqueci/situacao   o link ainda vale? (não gasta nada)
  POST /auth/redefinir          a senha nova, pela ficha do link OU pelo e-mail + código

**A resposta do pedido não conta quem tem conta.** É a mesma, e sai no mesmo
tempo, exista a conta ou não: o trabalho que depende do e-mail roda em
`BackgroundTasks`, depois da resposta — o molde do código das conexões de IA
(routes/oauth_mcp.py::pedir_codigo). Os tetos contam qualquer e-mail digitado
pelo mesmo motivo: um 429 só para e-mail cadastrado diria quais são.

**Abrir o link não gasta o pedido.** Antivírus de e-mail corporativo abrem os
links da mensagem para inspecionar; se abrir gastasse, o link chegaria morto à
pessoa. Quem gasta é o POST de `/auth/redefinir`. A `situacao` só responde se
a ficha ainda vale.

**O link não faz login.** Redefiniu, volta para a tela de login: quem é dos
dois lados (o Leonardo) ainda escolhe o lado, e um link que abrisse sessão
seria mais uma porta a proteger (docs/48 §5.1).

⚠️ A busca por e-mail segue a ORDEM do login — Ari de Sá, depois SAS —
(`senha_da_conta.conta_por_email`). Ordem diferente redefiniria uma conta e o
login abriria a outra.
"""

from __future__ import annotations

import hashlib
import hmac
import logging
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from fastapi import APIRouter, BackgroundTasks, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from .. import nova_senha, senha_da_conta, senha_definida
from ..auditoria import registrar as auditar
from ..config import get_settings
from ..lembretes import email as email_ses
from ..mcp.dados import cliente_novo
from ..supabase_client import criar_cliente_supabase, get_supabase
from .conta import enviar_aviso_de_senha_trocada
from .oauth_mcp import TetoPorIp

log = logging.getLogger("sas.esqueci_senha")

router = APIRouter(prefix="/auth", tags=["auth"])

TABELA = "pedido_nova_senha"

# Os tetos, em memória (UVICORN_WORKERS=1, CLAUDE.md armadilha 5). Por e-mail,
# chaveado pelo sha256 do que foi digitado, para o teto não guardar o endereço.
TETO_DE_PEDIDOS_POR_IP = TetoPorIp(3600.0)
PEDIDOS_POR_IP_POR_HORA = 10
TETO_DE_PEDIDOS_POR_EMAIL = TetoPorIp(86400.0)
PEDIDOS_POR_EMAIL_POR_DIA = 5
#: A situação e a redefinição: o caminho do código já tem 5 tentativas por
#: pedido, e a ficha não se adivinha; o teto por IP é para quem varre.
TETO_DAS_CONFERENCIAS_POR_IP = TetoPorIp(3600.0)
CONFERENCIAS_POR_IP_POR_HORA = 60

_LINK_SEM_VALOR = 'Este link não vale mais. Peça outro em "Esqueci minha senha".'
_CODIGO_RECUSADO = "Código incorreto ou vencido. Confira o e-mail ou peça outro."
_DEMAIS = "Pedidos demais. Espere um pouco e tente de novo."


class PedidoBody(BaseModel):
    email: str


class SituacaoBody(BaseModel):
    ficha: str


class RedefinicaoBody(BaseModel):
    senha_nova: str
    ficha: str | None = None
    email: str | None = None
    codigo: str | None = None


def _ip(request: Request) -> str:
    return (request.client.host if request.client else None) or "-"


def _agora() -> datetime:
    return datetime.now(UTC)


def _instante(momento: datetime) -> str:
    return momento.isoformat()


def _vencido(valor: Any, agora: datetime) -> bool:
    if not valor:
        return True
    momento = datetime.fromisoformat(str(valor).replace("Z", "+00:00"))
    if momento.tzinfo is None:
        momento = momento.replace(tzinfo=UTC)
    return momento <= agora


def _chave() -> bytes:
    return nova_senha.chave_dos_codigos(get_settings().jwt_secret_key)


def _demais() -> HTTPException:
    return HTTPException(status_code=429, detail=_DEMAIS)


# ─── Pedir ──────────────────────────────────────────────────────────────────


def _enviar_pedido(email: str, ficha: str, codigo: str) -> None:
    link = nova_senha.link_do_pedido(get_settings().url_do_site, ficha)
    assunto, texto, corpo_html = nova_senha.mensagem_do_pedido(email, link, codigo)
    if email_ses.email_configurado():
        try:
            email_ses.enviar_email(destinatario=email, assunto=assunto, corpo=texto,
                                   corpo_html=corpo_html)
        except Exception as erro:
            # Só o tipo: a mensagem do botocore carrega o endereço inteiro.
            log.error("[AÇÃO NECESSÁRIA] o SES recusou o e-mail de senha nova para %s (%s)",
                      nova_senha.mascarar_email(email), type(erro).__name__)
        return
    if get_settings().app_env == "dev":
        # SÓ em dev e sem SES: é como se testa o fluxo na máquina. Em qualquer
        # outro ambiente o código e o link NUNCA vão ao log — quem lesse o log
        # trocaria a senha de qualquer coordenador.
        log.warning("[DEV] SES não configurado — senha nova para %s: código %s, link %s",
                    nova_senha.mascarar_email(email), codigo, link)
        return
    log.error("[AÇÃO NECESSÁRIA] SES não configurado (AWS_SES_* e EMAIL_REMETENTE): o e-mail "
              "de senha nova não foi enviado")


def _apagar_pedidos_velhos(db) -> None:
    limite = _agora() - timedelta(days=nova_senha.DIAS_DE_GUARDA)
    db.table(TABELA).delete().lt("criado_em", _instante(limite)).execute()


def _cancelar_abertos(db, conta: senha_da_conta.ContaDaSenha, agora: datetime) -> None:
    (
        db.table(TABELA)
        .update({"cancelado_em": _instante(agora)})
        .eq(senha_da_conta.COLUNA_DO_PEDIDO[conta.tabela], conta.id)
        .is_("usado_em", "null")
        .is_("cancelado_em", "null")
        .execute()
    )


def _preparar_pedido(email: str, ip: str) -> None:
    """A metade do pedido que depende do e-mail, DEPOIS da resposta.

    Tarefa de fundo, com cliente PostgREST próprio (supabase_client.py: o
    cacheado divide a conexão HTTP/2 com as requisições). Falha aqui não volta
    a ninguém — a resposta já saiu —: vai ao log, e quem esperava pede de novo.
    """
    try:
        with cliente_novo(criar_cliente_supabase) as db:
            conta = (
                senha_da_conta.conta_por_email(db, email)
                if nova_senha.email_valido(email) else None
            )
            # Uma linha por pedido, com o e-mail MASCARADO: uma sequência de
            # pedidos para e-mails sem conta é o rastro de alguém testando quem
            # tem conta, e quem administra precisa conseguir vê-la.
            auditar(db, "nova_senha_pedida", canal="acesso",
                    ator_tipo=conta.tipo if conta else None,
                    ator_id=conta.id if conta else None,
                    ip=ip, detalhe={"email": nova_senha.mascarar_email(email),
                                    "conta": conta is not None})
            if conta is None:
                return
            agora = _agora()
            _apagar_pedidos_velhos(db)
            _cancelar_abertos(db, conta, agora)
            ficha, codigo = nova_senha.gerar_ficha(), nova_senha.gerar_codigo()
            # O id nasce aqui, e não no banco: o HMAC do código prende o id do
            # pedido, e assim a linha já entra completa, num INSERT só.
            pedido_id = str(uuid.uuid4())
            db.table(TABELA).insert({
                "id": pedido_id,
                senha_da_conta.COLUNA_DO_PEDIDO[conta.tabela]: conta.id,
                "hash_ficha": nova_senha.hash_da_ficha(ficha),
                "hash_codigo": nova_senha.hash_do_codigo(_chave(), pedido_id, codigo),
                "criado_em": _instante(agora),
                "expira_em": _instante(agora + nova_senha.VALIDADE_DO_PEDIDO),
                "tentativas": 0,
            }).execute()
            _enviar_pedido(conta.email, ficha, codigo)
    except Exception:  # tarefa de fundo: a resposta já saiu, e o erro não pode sumir
        log.exception("[AÇÃO NECESSÁRIA] não consegui preparar o pedido de senha nova")


@router.post("/esqueci", status_code=202)
async def pedir_senha_nova(body: PedidoBody, request: Request, tarefas: BackgroundTasks) -> JSONResponse:
    email = nova_senha.normalizar_email(body.email)
    ip = _ip(request)
    if not TETO_DE_PEDIDOS_POR_IP.admitir(ip, PEDIDOS_POR_IP_POR_HORA):
        raise _demais()
    chave_do_email = hashlib.sha256(email.encode()).hexdigest()
    if not TETO_DE_PEDIDOS_POR_EMAIL.admitir(chave_do_email, PEDIDOS_POR_EMAIL_POR_DIA):
        raise _demais()
    tarefas.add_task(_preparar_pedido, email, ip)
    return JSONResponse({"enviado": True}, status_code=202, headers={"Cache-Control": "no-store"})


# ─── Conferir e redefinir ───────────────────────────────────────────────────


def _aberto(pedido: dict | None, agora: datetime) -> bool:
    return bool(
        pedido
        and pedido.get("usado_em") is None
        and pedido.get("cancelado_em") is None
        and not _vencido(pedido.get("expira_em"), agora)
    )


_COLUNAS_DO_PEDIDO = (
    "id, usuario_coordenacao_id, usuario_coordenacao_sas_id, usuario_observador_sas_id, "
    "hash_codigo, tentativas, "
    "expira_em, usado_em, cancelado_em"
)


def _pedido_pela_ficha(db, ficha: str) -> dict | None:
    if not ficha:
        return None
    linhas = (
        db.table(TABELA).select(_COLUNAS_DO_PEDIDO)
        .eq("hash_ficha", nova_senha.hash_da_ficha(ficha)).limit(1).execute().data
    )
    return linhas[0] if linhas else None


def _conta_do_pedido(db, pedido: dict) -> senha_da_conta.ContaDaSenha | None:
    # A conta do pedido é a única coluna preenchida das três (CHECK da 0090).
    tabela, conta_id = next(
        ((t, pedido.get(c)) for t, c in senha_da_conta.COLUNA_DO_PEDIDO.items() if pedido.get(c)),
        (None, None),
    )
    if not tabela or not conta_id:
        return None
    conta = senha_da_conta.conta_por_id(db, tabela, str(conta_id))
    return conta if conta and conta.ativo else None


@router.post("/esqueci/situacao")
async def situacao_do_link(body: SituacaoBody, request: Request) -> JSONResponse:
    """Se a ficha do link ainda vale, e para qual e-mail — sem gastar nada.

    Devolve o e-mail INTEIRO: quem tem a ficha recebeu o e-mail naquela caixa,
    e o gerenciador de senhas precisa dele para guardar a nova na conta certa.
    """
    if not TETO_DAS_CONFERENCIAS_POR_IP.admitir(_ip(request), CONFERENCIAS_POR_IP_POR_HORA):
        raise _demais()
    db = get_supabase()
    pedido = _pedido_pela_ficha(db, body.ficha.strip())
    conta = _conta_do_pedido(db, pedido) if _aberto(pedido, _agora()) else None
    corpo = {"valida": conta is not None, "email": conta.email if conta else None}
    return JSONResponse(corpo, headers={"Cache-Control": "no-store"})


def _gastar_tentativa(db, pedido: dict, codigo: str) -> bool:
    """Gasta UMA tentativa antes de comparar, num UPDATE condicional na
    contagem lida: dez chutes ao mesmo tempo não viram dez comparações — só o
    que ganha a vez compara (o molde de oauth_mcp._conferir_codigo)."""
    tentativas = int(pedido.get("tentativas") or 0)
    if tentativas >= nova_senha.TENTATIVAS_POR_CODIGO:
        return False
    gasta = (
        db.table(TABELA).update({"tentativas": tentativas + 1})
        .eq("id", str(pedido["id"])).eq("tentativas", tentativas)
        .is_("usado_em", "null").is_("cancelado_em", "null")
        .execute().data
    )
    esperado = nova_senha.hash_do_codigo(_chave(), str(pedido["id"]), codigo)
    return bool(gasta) and hmac.compare_digest(esperado, str(pedido.get("hash_codigo") or ""))


def _pedido_mais_recente(db, conta: senha_da_conta.ContaDaSenha) -> dict | None:
    linhas = (
        db.table(TABELA).select(_COLUNAS_DO_PEDIDO)
        .eq(senha_da_conta.COLUNA_DO_PEDIDO[conta.tabela], conta.id)
        .order("criado_em", desc=True).limit(1).execute().data
    )
    return linhas[0] if linhas else None


@router.post("/redefinir")
async def redefinir_senha(body: RedefinicaoBody, request: Request, tarefas: BackgroundTasks) -> dict:
    ip = _ip(request)
    if not TETO_DAS_CONFERENCIAS_POR_IP.admitir(ip, CONFERENCIAS_POR_IP_POR_HORA):
        raise _demais()
    db = get_supabase()
    agora = _agora()

    if body.ficha:
        via = "link"
        pedido = _pedido_pela_ficha(db, body.ficha.strip())
        conta = _conta_do_pedido(db, pedido) if _aberto(pedido, agora) else None
        if pedido is None or conta is None:
            raise HTTPException(status_code=400, detail=_LINK_SEM_VALOR)
        # A senha antes de gastar o pedido: senha fraca não pode custar o link.
        senha = senha_definida.validar(body.senha_nova, email=conta.email)
    elif body.email and body.codigo:
        via = "codigo"
        codigo = nova_senha.codigo_no_formato(body.codigo)
        conta = senha_da_conta.conta_por_email(db, nova_senha.normalizar_email(body.email))
        if codigo is None or conta is None:
            raise HTTPException(status_code=400, detail=_CODIGO_RECUSADO)
        # Antes da tentativa, pelo mesmo motivo: a regra da senha não gasta código.
        senha = senha_definida.validar(body.senha_nova, email=conta.email)
        pedido = _pedido_mais_recente(db, conta)
        if not _aberto(pedido, agora) or not _gastar_tentativa(db, pedido, codigo):
            # Na trilha, para uma série de códigos errados contra a mesma conta
            # aparecer a quem administra.
            auditar(db, "nova_senha_recusada", canal="acesso", ator_tipo=conta.tipo,
                    ator_id=conta.id, ip=ip, detalhe={"via": "codigo"})
            raise HTTPException(status_code=400, detail=_CODIGO_RECUSADO)
    else:
        raise HTTPException(status_code=422, detail="Mande a ficha do link, ou o e-mail e o código.")

    # O uso único: um UPDATE condicional, para dois cliques ao mesmo tempo (o
    # botão e o código, ou o botão duas vezes) não redefinirem duas vezes.
    usado = (
        db.table(TABELA).update({"usado_em": _instante(agora)})
        .eq("id", str(pedido["id"])).is_("usado_em", "null").is_("cancelado_em", "null")
        .execute().data
    )
    if not usado:
        raise HTTPException(status_code=400, detail=_LINK_SEM_VALOR if via == "link" else _CODIGO_RECUSADO)

    if not senha_da_conta.gravar_senha_nova(db, conta.tabela, conta.id, senha):
        raise HTTPException(status_code=400, detail=_LINK_SEM_VALOR)
    _cancelar_abertos(db, conta, agora)

    auditar(db, "senha_redefinida_por_email", canal="acesso",
            ator_tipo=conta.tipo, ator_id=conta.id, recurso=f"{conta.tipo}/{conta.id}",
            ip=ip, detalhe={"via": via})
    tarefas.add_task(
        enviar_aviso_de_senha_trocada, conta.email, agora,
        com_conexoes_de_ia=conta.tabela == senha_da_conta.TABELA_DO_ARI,
    )
    return {"ok": True}
