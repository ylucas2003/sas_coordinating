"""Entrar como um aluno: a sessão de VISUALIZAÇÃO e a trava de só leitura (docs/49).

Vale também para a coordenação SAS entrando como um observador (docs/47 §15.11):
o token é o do observador, com a mesma reivindicação, e esta trava não precisa
saber de quem é — é pelo método.

A coordenação abre a plataforma como um aluno a enxerga, para conferir o que ele
vê. O token é o de aluno de sempre — mesmo `tipo`, mesmo `aluno_id` —, para que
cada tela e cada rota respondam exatamente o que responderiam a ele. A diferença
é a reivindicação `visualizacao`, com quem está olhando, e é ela que esta trava
lê.

**Só leitura, e a garantia não depende de ninguém lembrar.** A coordenação vê o
que o aluno vê; não responde questão, não pede almoço, não ativa aviso, não
escolhe vestibular em nome dele. Uma resposta dada pela coordenação entraria na
estatística do aluno como se fosse dele, e um pedido de cantina viraria comida
de verdade. Por isso a trava é um middleware: vale para toda rota que grava, de
hoje ou futura, sem que a rota saiba que a visualização existe.

A regra é pelo MÉTODO, e não por uma lista de rotas: uma lista de "rotas que
gravam" envelhece no primeiro endpoint novo, e o erro seria gravar em silêncio.
O inverso — leitura que grava — foi levantado rota por rota em 04/12/2026, e
são duas (docs/49 §3):

  * `GET /me/insight` gera o texto do LLM e guarda no cache. Fica aberta: é o
    texto que o aluno leria, e o cache é dele de qualquer jeito;
  * o Tio Léo (`/chat`) lê as conversas do aluno. Fica FECHADO, e não por gravar:
    a conversa de um menor com o assistente não é tela da plataforma, é dele.
    A recusa mora em `chat/ferramentas.py::sessao_do_token`, que é por onde
    toda rota do chat passa — não aqui, por caminho, porque o caminho que chega
    ao middleware muda com o `--root-path` (`observabilidade.py`).
"""

from __future__ import annotations

import logging
from datetime import timedelta
from typing import Any

from fastapi import Request, status
from fastapi.responses import JSONResponse
from jose import JWTError

from .auth import _decodificar
from .sessoes_validas import REIVINDICACAO_DA_VISUALIZACAO

log = logging.getLogger("sas.visualizacao")

#: Quanto dura a visualização. Uma hora, e não as 8 h da sessão: é uma olhada,
#: não um expediente, e quem esquece a aba aberta não deixa a conta do aluno
#: aberta até o fim do dia. Ao vencer, o front volta para a coordenação.
VALIDADE_DA_VISUALIZACAO = timedelta(hours=1)

#: A reivindicação do token que marca a visualização. A fonte é
#: `sessoes_validas`, que a confere a cada requisição (a conta de quem olha).
REIVINDICACAO = REIVINDICACAO_DA_VISUALIZACAO

#: Os métodos que não gravam. OPTIONS é o preflight do CORS, que não traz token.
METODOS_DE_LEITURA = frozenset({"GET", "HEAD", "OPTIONS"})

MENSAGEM_SO_LEITURA = (
    "Você está vendo a plataforma como o aluno, só para leitura. "
    "Para fazer alguma coisa, saia da visualização."
)

#: A mesma trava na coordenação SAS vendo como um observador (docs/47 §15.11):
#: o token é o do observador, e a frase diz de quem é a tela.
MENSAGEM_SO_LEITURA_DO_OBSERVADOR = (
    "Você está vendo a plataforma como o observador, só para leitura. "
    "Para fazer alguma coisa, saia da visualização."
)


def eh_visualizacao(payload: dict[str, Any]) -> bool:
    return bool(payload.get(REIVINDICACAO))


def recusa_da_visualizacao(metodo: str, payload: dict[str, Any] | None) -> str | None:
    """A mensagem de recusa, ou `None` se a requisição pode seguir.

    Função pura para o teste não precisar de servidor: o middleware só a aplica.
    """
    if not payload or not eh_visualizacao(payload):
        return None
    if metodo.upper() in METODOS_DE_LEITURA:
        return None
    if payload.get("tipo") == "observador_sas":
        return MENSAGEM_SO_LEITURA_DO_OBSERVADOR
    return MENSAGEM_SO_LEITURA


def _payload_do_cabecalho(request: Request) -> dict[str, Any] | None:
    """O conteúdo do Bearer, se ele existir e for válido.

    Token ausente ou inválido segue em frente: quem recusa é a rota, com o 401 de
    sempre. Esta trava só existe para o token VÁLIDO de visualização.
    """
    cabecalho = request.headers.get("authorization") or ""
    esquema, _, token = cabecalho.partition(" ")
    if esquema.lower() != "bearer" or not token:
        return None
    try:
        return _decodificar(token.strip())
    except JWTError:
        return None


async def middleware_visualizacao_so_leitura(request: Request, call_next):
    recusa = recusa_da_visualizacao(request.method, _payload_do_cabecalho(request))
    if recusa is None:
        return await call_next(request)
    log.info("visualizacao: %s %s recusado (so leitura)", request.method, request.url.path)
    return JSONResponse(status_code=status.HTTP_403_FORBIDDEN, content={"detail": recusa})
