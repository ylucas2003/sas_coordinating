"""O pedido de senha nova por e-mail: ficha, código, hashes e mensagens (docs/48 §5).

Parte PURA — sem I/O, testável sem banco —, no molde de `app/mcp/emails_ia.py`
(o código de 6 dígitos das conexões de IA, revisado em 26/10). As rotas estão
em `routes/esqueci_senha.py`.

**Duas chaves no mesmo e-mail** (decisão de 04/12/2026): um botão com link e um
código de 6 dígitos. O link resolve quem abre o e-mail no mesmo computador; o
código resolve quem lê o e-mail no celular e está com o SAS aberto no
computador. Usar uma gasta o pedido, e a outra deixa de valer.

As duas têm forças diferentes, e por isso guardas diferentes:

  * a **ficha do link** tem 32 bytes de `secrets` — ninguém a adivinha, então
    não precisa de limite de tentativas, e sha256 sem chave basta para
    guardá-la;
  * o **código** tem só um milhão de valores — 5 tentativas por pedido, tetos
    por e-mail, e HMAC com chave que mora no ambiente da API, não no banco.
"""

from __future__ import annotations

import hashlib
import hmac
import html
import secrets
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

# Reusa a forma do código e do e-mail das conexões de IA: mesmo alfabeto, mesma
# tolerância a "123 456", mesma máscara. Duas réguas para a mesma coisa seriam
# duas réguas que um dia discordam.
from .mcp.emails_ia import (  # noqa: F401 — reexportados para as rotas
    codigo_no_formato,
    email_valido,
    gerar_codigo,
    mascarar_email,
    normalizar_email,
)

#: Um prazo só para o link e o código: uma frase no e-mail, uma regra na cabeça.
#: Mais que os 10 min do código das conexões de IA porque aqui não há pedido do
#: outro lado esperando — e menos que os 30–60 min comuns em link, porque o
#: código divide o prazo com ele.
VALIDADE_DO_PEDIDO = timedelta(minutes=15)
#: O mesmo número do CHECK `pedido_nova_senha_tentativas` da 0086.
TENTATIVAS_POR_CODIGO = 5
#: Pedido mais velho que isto sai da tabela; o histórico fica na auditoria.
DIAS_DE_GUARDA = 7

#: Separa esta chave de todo outro uso da JWT_SECRET_KEY (o "v1" deixa trocar o
#: esquema sem confundir linha velha com nova). Ver `emails_ia.chave_dos_hashes`.
_RAIZ_DA_CHAVE = b"sas/senha/codigo-por-email/v1"

#: O fuso de quem lê o aviso de "senha trocada": o colégio é de Fortaleza.
_FUSO = ZoneInfo("America/Fortaleza")


def gerar_ficha() -> str:
    """A chave do link: 32 bytes aleatórios, ~43 caracteres seguros para URL."""
    return secrets.token_urlsafe(32)


def hash_da_ficha(ficha: str) -> str:
    return hashlib.sha256(ficha.encode()).hexdigest()


def chave_dos_codigos(segredo: str) -> bytes:
    return hmac.new(segredo.encode(), _RAIZ_DA_CHAVE, hashlib.sha256).digest()


def hash_do_codigo(chave: bytes, pedido_id: str, codigo: str) -> str:
    """O código preso ao pedido: o mesmo código noutro pedido dá outro hash."""
    return hmac.new(chave, f"codigo\x00{pedido_id}\x00{codigo}".encode(), hashlib.sha256).hexdigest()


def link_do_pedido(url_do_site: str, ficha: str) -> str:
    """O endereço do botão. A ficha vai DEPOIS do `#`: o browser não manda o
    fragmento ao servidor, então ela não entra no log do nginx nem no Referer —
    e o antivírus de e-mail que abre o link para inspecionar nem chega a
    apresentá-la (docs/48 §5.5)."""
    return f"{url_do_site.rstrip('/')}/login/redefinir#ficha={ficha}"


def _codigo_legivel(codigo: str) -> str:
    """"123456" → "123 456": dá para ler de uma vez e digitar sem errar."""
    return f"{codigo[:3]} {codigo[3:]}"


def mensagem_do_pedido(email: str, link: str, codigo: str) -> tuple[str, str, str]:
    """(assunto, texto, html) do e-mail com o botão e o código.

    O código vai no CORPO, não no assunto: o assunto aparece na tela bloqueada
    do celular. O HTML não carrega nada de fora — sem imagem, sem fonte, estilo
    só inline — pela regra de LGPD do projeto (CLAUDE.md, armadilha 7). O
    endereço vai escrito por extenso abaixo do botão, para o leitor de e-mail
    que bloqueia botão.
    """
    minutos = int(VALIDADE_DO_PEDIDO.total_seconds() // 60)
    legivel = _codigo_legivel(codigo)
    assunto = "Redefinir a senha do SAS"
    texto = (
        f"Recebemos um pedido para redefinir a senha da conta {email} no SAS.\n\n"
        "Para criar uma senha nova, abra este endereço:\n\n"
        f"    {link}\n\n"
        "Ou digite este código na tela em que você pediu:\n\n"
        f"    {legivel}\n\n"
        f"Vale por {minutos} minutos. Usar o link ou o código cancela o outro.\n\n"
        "Nunca repasse este código: o SAS nunca pede que você o diga a ninguém.\n\n"
        "Se não foi você, ignore este e-mail. Sua senha atual continua valendo.\n"
    )
    e_email, e_link = html.escape(email), html.escape(link, quote=True)
    corpo_html = f"""<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8"><title>{html.escape(assunto)}</title></head>
<body style="margin:0;padding:24px;background:#f6f6f4;font-family:Helvetica,Arial,sans-serif;color:#1d1d1b;">
<div style="max-width:480px;margin:0 auto;background:#ffffff;border:1px solid #deddd8;border-radius:8px;padding:28px;">
<p style="margin:0 0 16px;font-size:16px;line-height:1.5;">Recebemos um pedido para redefinir a senha da conta <strong>{e_email}</strong> no SAS.</p>
<p style="margin:0 0 24px;">
<a href="{e_link}" style="display:inline-block;background:#1d2a44;color:#ffffff;text-decoration:none;font-weight:bold;font-size:16px;padding:12px 20px;border-radius:6px;">Criar senha nova</a>
</p>
<p style="margin:0 0 8px;font-size:15px;line-height:1.5;">Ou digite este código na tela em que você pediu:</p>
<p style="margin:0 0 24px;font-size:28px;font-weight:bold;letter-spacing:4px;font-family:Menlo,Consolas,monospace;">{legivel}</p>
<p style="margin:0 0 12px;font-size:14px;line-height:1.5;">Vale por {minutos} minutos. Usar o botão ou o código cancela o outro.</p>
<p style="margin:0 0 12px;font-size:14px;line-height:1.5;">Nunca repasse este código: o SAS nunca pede que você o diga a ninguém.</p>
<p style="margin:0 0 20px;font-size:14px;line-height:1.5;">Se não foi você, ignore este e-mail. Sua senha atual continua valendo.</p>
<p style="margin:0;font-size:12px;line-height:1.5;color:#5c5b57;word-break:break-all;">Se o botão não abrir, copie este endereço no navegador:<br>{e_link}</p>
</div>
</body></html>
"""
    return assunto, texto, corpo_html


def mensagem_de_senha_trocada(
    quando: datetime, url_do_site: str, *, com_conexoes_de_ia: bool
) -> tuple[str, str]:
    """(assunto, texto) do aviso de que a senha mudou — sem link nem código.

    Vai depois de TODA troca, pela própria pessoa ou pelo esqueci: se não foi
    ela, este é o único jeito de saber. As conexões de IA entram no texto porque
    são a única coisa que a troca NÃO derruba (docs/48 §7) — só para conta do
    Ari de Sá, que é quem tem a tela delas; a coordenação SAS não tem.
    """
    local = quando.astimezone(_FUSO)
    momento = f"{local:%d/%m/%Y} às {local:%H}h{local:%M}"
    entrada = f"{url_do_site.rstrip('/')}/login"
    assunto = "A senha da sua conta no SAS foi trocada"
    texto = (
        f"A senha da sua conta no SAS foi trocada em {momento} (horário de Fortaleza). "
        "As sessões abertas em outros aparelhos foram encerradas.\n\n"
        "Se foi você, não precisa fazer nada.\n\n"
        f"Se não foi, use \"Esqueci minha senha\" em {entrada} e avise o administrador do SAS.\n"
    )
    if com_conexoes_de_ia:
        texto += (
            "\nAs conexões de IA da sua conta continuam ativas. Se desconfiar de algo, revise-as "
            "em Administração › Conexões de IA.\n"
        )
    return assunto, texto
