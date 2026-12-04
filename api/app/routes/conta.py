"""Trocar a própria senha, com o login feito (docs/48 §4).

Até 04/12/2026 ninguém da coordenação trocava a própria senha: ela só mudava
pelo administrador ("Nova senha") ou pelo script no servidor, e quem a recebia
ficava com a senha que outra pessoa escolheu.

⚠️ **Fora de `/auth/` de propósito.** O front trata 401 de `/auth/` como "senha
errada" e não desloga (`web/src/servicos/http.ts::seNaoAutorizado`). Esta rota é
de quem JÁ está logado: um 401 aqui é sessão encerrada, e o front precisa
levar a pessoa ao login. Pelo mesmo motivo, senha atual errada é **400**, não
401.

**Quem troca o quê** (docs/48 §2): a sessão da coordenação do Ari de Sá troca a
senha dela; a da coordenação SAS também, menos a conta LIGADA (o Leonardo),
cuja senha é a da conta do Ari de Sá — `senha_da_conta.conta_da_sessao` acha a
conta certa, e a tela avisa que a senha vale para os dois lados.

**Quem trocou continua dentro.** A troca sorteia uma geração de sessão nova, o
que derruba todo token da geração anterior (`app/sessoes_validas.py`) —
inclusive o de quem trocou. Por isso a resposta traz um token NOVO, com os
mesmos claims, a geração nova e o mesmo `exp`: a sessão não ganha horas por ter
trocado a senha.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request
from pydantic import BaseModel

from .. import nova_senha, senha_da_conta, senha_definida, sessoes_validas
from ..auditoria import registrar as auditar
from ..auth import criar_token, get_current_user, verificar_senha
from ..config import get_settings
from ..lembretes import email as email_ses
from ..supabase_client import get_supabase
from .oauth_mcp import TetoPorIp

log = logging.getLogger("sas.conta")

router = APIRouter(prefix="/conta", tags=["conta"])

#: Os tipos de sessão que têm senha no SAS. A cantina também tem, mas ficou de
#: fora por decisão de 04/12/2026 (docs/48 §1).
TIPOS_COM_SENHA = frozenset({"coordenador", "coordenador_sas"})

#: O mesmo limite do login (5 a cada 15 min), chaveado pela CONTA: a rota diz se
#: uma senha é a atual, e sem limite uma sessão roubada viraria um jeito de
#: adivinhar a senha — que abriria as outras portas depois que a sessão vencer.
TETO_DA_TROCA = TetoPorIp(15 * 60)
TENTATIVAS_DA_TROCA = 5

_SENHA_ATUAL_ERRADA = "A senha atual não confere."


class TrocaDeSenhaBody(BaseModel):
    senha_atual: str
    senha_nova: str


async def _sessao_com_senha(user: dict = Depends(get_current_user)) -> dict:
    if user.get("tipo") not in TIPOS_COM_SENHA:
        raise HTTPException(status_code=403, detail="Esta conta não tem senha no SAS.")
    return user


def _ip(request: Request) -> str | None:
    return request.client.host if request.client else None


def _conta_ou_401(cliente, user: dict) -> senha_da_conta.ContaDaSenha:
    conta = senha_da_conta.conta_da_sessao(cliente, user)
    if conta is None or not conta.ativo:
        # A sessão passou pelo guard, mas a conta da senha (a do Ari de Sá, na
        # ligada) sumiu ou foi desativada: não há senha para trocar.
        raise HTTPException(status_code=401, detail="Sua sessão foi encerrada. Entre de novo.")
    return conta


@router.get("/senha")
async def ler_conta_da_senha(user: dict = Depends(_sessao_com_senha)) -> dict:
    """O e-mail da conta (para o gerenciador de senhas guardar a nova no lugar
    certo) e se a senha é a do Ari de Sá numa sessão SAS ligada."""
    conta = _conta_ou_401(get_supabase(), user)
    return {"email": conta.email, "senhaDoAriDeSa": conta.do_ari_por_ligacao}


def enviar_aviso_de_senha_trocada(email: str, quando: datetime, *, com_conexoes_de_ia: bool) -> None:
    """O e-mail "sua senha foi trocada", depois da resposta. Falha fica no log:
    a troca já aconteceu e não volta atrás por causa do e-mail."""
    assunto, corpo = nova_senha.mensagem_de_senha_trocada(
        quando, get_settings().url_do_site, com_conexoes_de_ia=com_conexoes_de_ia
    )
    if not email_ses.email_configurado():
        log.warning("SES não configurado: o aviso de senha trocada para %s não saiu",
                    nova_senha.mascarar_email(email))
        return
    try:
        email_ses.enviar_email(destinatario=email, assunto=assunto, corpo=corpo)
    except Exception as erro:
        # Só o tipo do erro: a mensagem do botocore carrega o endereço inteiro
        # (o mesmo cuidado de routes/oauth_mcp.py::_enviar_codigo).
        log.error("o SES recusou o aviso de senha trocada para %s (%s)",
                  nova_senha.mascarar_email(email), type(erro).__name__)


def _token_reemitido(user: dict, geracao: str) -> str:
    """A mesma sessão, na geração nova e com o `exp` que ela já tinha."""
    claims = {k: v for k, v in user.items() if k not in ("exp", sessoes_validas.CLAIM)}
    claims[sessoes_validas.CLAIM] = geracao
    agora = datetime.now(UTC)
    exp = user.get("exp")
    restante = (
        datetime.fromtimestamp(exp, UTC) - agora if isinstance(exp, int | float) else None
    )
    if restante is None or restante <= timedelta(0):
        restante = None  # cai no padrão de criar_token; só um token sem exp chegaria aqui
    return criar_token(claims, expires_delta=restante)


@router.post("/senha")
async def trocar_senha(
    body: TrocaDeSenhaBody,
    request: Request,
    tarefas: BackgroundTasks,
    user: dict = Depends(_sessao_com_senha),
) -> dict:
    cliente = get_supabase()
    conta = _conta_ou_401(cliente, user)
    ip = _ip(request)

    if not TETO_DA_TROCA.admitir(f"{conta.tabela}:{conta.id}", TENTATIVAS_DA_TROCA):
        raise HTTPException(
            status_code=429, detail="Muitas tentativas. Aguarde alguns minutos e tente de novo."
        )

    if not verificar_senha(body.senha_atual, conta.senha_hash):
        auditar(cliente, "troca_de_senha_recusada", canal="acesso",
                ator_tipo=user.get("tipo"), ator_id=user.get("sub"),
                recurso=f"{conta.tipo}/{conta.id}", ip=ip,
                detalhe={"motivo": "senha_atual_errada"})
        raise HTTPException(status_code=400, detail=_SENHA_ATUAL_ERRADA)

    senha = senha_definida.validar(body.senha_nova, email=conta.email)
    if verificar_senha(senha, conta.senha_hash):
        raise HTTPException(status_code=422, detail="A senha nova é igual à atual.")

    geracao = senha_da_conta.gravar_senha_nova(cliente, conta.tabela, conta.id, senha)
    if geracao is None:
        raise HTTPException(status_code=401, detail="Sua sessão foi encerrada. Entre de novo.")

    auditar(cliente, "senha_trocada", canal="acesso",
            ator_tipo=user.get("tipo"), ator_id=user.get("sub"),
            recurso=f"{conta.tipo}/{conta.id}", ip=ip,
            detalhe={"ligada": True} if conta.do_ari_por_ligacao else None)
    tarefas.add_task(
        enviar_aviso_de_senha_trocada, conta.email, datetime.now(UTC),
        com_conexoes_de_ia=conta.tabela == senha_da_conta.TABELA_DO_ARI,
    )
    return {"access_token": _token_reemitido(user, geracao), "token_type": "bearer"}
