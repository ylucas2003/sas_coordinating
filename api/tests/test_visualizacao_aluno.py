"""Entrar como um aluno (docs/49).

O que estes testes guardam:

  * cada coordenação só entra como aluno da PRÓPRIA população — a do Ari de Sá
    não vê aluno SAS, a SAS não vê aluno do Ari de Sá —, e o aluno da outra
    responde o mesmo 404 de quem não existe;
  * a sessão é o token de aluno de sempre, com quem olha na reivindicação
    `visualizacao`, e vale 1 h;
  * a auditoria registra `visualizacao_aluno` com quem OLHA como ator — e nunca
    um `login_ok` do aluno, que faria a coluna "Último login" mentir;
  * a sessão é só leitura em TODA rota (o middleware, pelo método), e não abre
    as conversas do Tio Léo;
  * conta da coordenação desativada não entra como ninguém, e a série ainda
    fechada para o aluno também não abre.

Nenhum dado real: nomes e ids inventados.
"""

from __future__ import annotations

import asyncio
import time
from uuid import UUID

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from jose import jwt
from starlette.requests import Request

from app.auth import ALGORITHM, TIPOS_DE_SESSAO, criar_token
from app.chat.ferramentas import SessaoRecusada, sessao_do_token
from app.routes import visualizacao as rotas
from app.visualizacao import (
    MENSAGEM_SO_LEITURA,
    VALIDADE_DA_VISUALIZACAO,
    middleware_visualizacao_so_leitura,
    recusa_da_visualizacao,
)
from tests.fake_postgrest import FakeCliente

SEGREDO = "segredo-de-teste-da-visualizacao-do-aluno-com-tamanho-suficiente"

ARI_BIA = "00000000-0000-4000-8000-0000000000b1"
ARI_CAIO = "00000000-0000-4000-8000-0000000000c1"
ARI_SAIU = "00000000-0000-4000-8000-0000000000d1"
ARI_1O_ANO = "00000000-0000-4000-8000-0000000000e1"
SAS_DUDA = "00000000-0000-4000-8000-0000000000f1"
SAS_SEM_TURMA = "00000000-0000-4000-8000-0000000000f2"

COORD_ARI = {"sub": "c-eva", "tipo": "coordenador", "papel": "coordenador", "nome": "Eva"}
COORD_SAS = {"sub": "s-ju", "tipo": "coordenador_sas", "nome": "Ju"}


@pytest.fixture(autouse=True)
def _config(monkeypatch):
    from app.config import get_settings

    get_settings.cache_clear()
    monkeypatch.setenv("APP_ENV", "dev")
    monkeypatch.setenv("JWT_SECRET_KEY", SEGREDO)
    # A trava de série do login lê matrícula e ano letivo; aqui ela é decidida
    # pela lista abaixo, e o teste da série fechada a troca.
    monkeypatch.setattr(rotas, "_acesso_liberado", lambda _c, aluno_id: aluno_id != ARI_1O_ANO)
    yield
    get_settings.cache_clear()


def _banco(*, eva_ativa: bool = True) -> FakeCliente:
    def aluno(id_, nome, *, populacao="ari_de_sa", ativo=True, turma_sas=None, foto=None):
        return {"id": id_, "nome": nome, "matricula": f"m-{nome.lower()}", "ativo": ativo,
                "populacao": populacao, "turma_sas": turma_sas, "foto_perfil_storage": foto}

    return FakeCliente({
        "usuario_coordenacao": {
            "c-eva": {"id": "c-eva", "nome": "Eva", "ativo": eva_ativa},
        },
        "usuario_coordenacao_sas": {
            "s-ju": {"id": "s-ju", "nome": "Ju", "ativo": True},
        },
        "aluno": {
            ARI_BIA: aluno(ARI_BIA, "Bia", foto="b.jpg"),
            ARI_CAIO: aluno(ARI_CAIO, "Caio"),
            ARI_SAIU: aluno(ARI_SAIU, "Saiu", ativo=False),
            ARI_1O_ANO: aluno(ARI_1O_ANO, "Primeiro"),
            SAS_DUDA: aluno(SAS_DUDA, "Duda", populacao="sas", turma_sas=2),
            SAS_SEM_TURMA: aluno(SAS_SEM_TURMA, "Solto", populacao="sas"),
        },
        "turma": {
            "t-3": {"id": "t-3", "serie_do_curso": 3, "section_original": "3o ITA AD"},
            "t-1": {"id": "t-1", "serie_do_curso": 1, "section_original": "1o ano A"},
        },
        "matricula_turma": {
            "m1": {"aluno_id": ARI_BIA, "turma_id": "t-3", "ativo_desde": "2026-02-01", "ativo_ate": None},
            "m2": {"aluno_id": ARI_CAIO, "turma_id": "t-3", "ativo_desde": "2026-02-01", "ativo_ate": None},
            "m3": {"aluno_id": ARI_1O_ANO, "turma_id": "t-1", "ativo_desde": "2026-02-01", "ativo_ate": None},
        },
        "evento_auditoria": {
            "e1": {"id": "e1", "acao": "login_ok", "ator_tipo": "aluno", "ator_id": ARI_BIA,
                   "ocorrido_em": "2026-12-01T10:00:00Z"},
            "e2": {"id": "e2", "acao": "login_ok", "ator_tipo": "aluno_sas", "ator_id": SAS_DUDA,
                   "ocorrido_em": "2026-12-02T10:00:00Z"},
        },
    })


def _pedido() -> Request:
    return Request({"type": "http", "client": ("127.0.0.1", 1), "headers": []})


def _entrar(banco: FakeCliente, coordenacao: dict, aluno_id: str, monkeypatch) -> dict:
    monkeypatch.setattr(rotas, "get_supabase", lambda: banco)
    return asyncio.run(rotas.entrar_como_aluno(UUID(aluno_id), _pedido(), coordenacao))


def _listar(banco: FakeCliente, coordenacao: dict, monkeypatch) -> list:
    monkeypatch.setattr(rotas, "get_supabase", lambda: banco)
    return asyncio.run(rotas.alunos_para_visualizar(coordenacao))


def _conteudo(token: str) -> dict:
    return jwt.decode(token, SEGREDO, algorithms=[ALGORITHM])


def _eventos(banco: FakeCliente, acao: str) -> list[dict]:
    return [e for e in banco.db["evento_auditoria"].values() if e["acao"] == acao]


# ─── Quem entra como quem ───────────────────────────────────────────────────


def test_coordenacao_do_ari_entra_como_aluno_do_ari(monkeypatch):
    banco = _banco()
    resposta = _entrar(banco, COORD_ARI, ARI_BIA, monkeypatch)
    assert (resposta["tipo"], resposta["aluno_id"], resposta["nome"]) == ("aluno", ARI_BIA, "Bia")
    assert resposta["temFoto"] is True
    assert resposta["visualizacao"] is True
    token = _conteudo(resposta["access_token"])
    assert (token["tipo"], token["sub"], token["aluno_id"]) == ("aluno", ARI_BIA, ARI_BIA)
    assert token["visualizacao"] == {"tipo": "coordenador", "id": "c-eva", "nome": "Eva"}


def test_coordenacao_sas_entra_como_aluno_sas(monkeypatch):
    resposta = _entrar(_banco(), COORD_SAS, SAS_DUDA, monkeypatch)
    assert resposta["tipo"] == "aluno_sas"
    token = _conteudo(resposta["access_token"])
    assert token["tipo"] == "aluno_sas"
    assert token["visualizacao"]["tipo"] == "coordenador_sas"


@pytest.mark.parametrize(
    ("coordenacao", "aluno_id"),
    [(COORD_ARI, SAS_DUDA), (COORD_SAS, ARI_BIA), (COORD_ARI, ARI_SAIU),
     (COORD_ARI, "00000000-0000-4000-8000-000000000999")],
    ids=["ari-ve-sas", "sas-ve-ari", "aluno-que-saiu", "id-que-nao-existe"],
)
def test_aluno_de_outra_populacao_responde_como_inexistente(coordenacao, aluno_id, monkeypatch):
    banco = _banco()
    with pytest.raises(HTTPException) as erro:
        _entrar(banco, coordenacao, aluno_id, monkeypatch)
    assert erro.value.status_code == 404
    assert erro.value.detail == "Aluno não encontrado."
    assert not _eventos(banco, "visualizacao_aluno")


def test_serie_ainda_fechada_para_o_aluno_nao_abre(monkeypatch):
    with pytest.raises(HTTPException) as erro:
        _entrar(_banco(), COORD_ARI, ARI_1O_ANO, monkeypatch)
    assert erro.value.status_code == 409


def test_conta_da_coordenacao_desativada_nao_entra_como_ninguem(monkeypatch):
    with pytest.raises(HTTPException) as erro:
        _entrar(_banco(eva_ativa=False), COORD_ARI, ARI_BIA, monkeypatch)
    assert erro.value.status_code == 403


@pytest.mark.parametrize(
    "sessao",
    [
        {"sub": ARI_BIA, "tipo": "aluno", "aluno_id": ARI_BIA},
        {"sub": "x", "tipo": "cantina"},
        # O próprio token de visualização: não abre outra.
        {"sub": ARI_BIA, "tipo": "coordenador", "visualizacao": {"tipo": "coordenador", "id": "c-eva"}},
        {"tipo": "coordenador"},
    ],
    ids=["aluno", "cantina", "visualizacao", "sem-sub"],
)
def test_so_a_coordenacao_passa_pela_porta(sessao):
    with pytest.raises(HTTPException) as erro:
        asyncio.run(rotas.get_coordenacao_que_visualiza(sessao))
    assert erro.value.status_code == 403


def test_os_dois_papeis_do_ari_e_a_sas_passam_pela_porta():
    for sessao in (COORD_ARI, {**COORD_ARI, "papel": "administrador"}, COORD_SAS):
        assert asyncio.run(rotas.get_coordenacao_que_visualiza(sessao)) is sessao


def test_quem_abre_a_porta_e_o_catalogo(monkeypatch):
    """Tirar o SAS da linha do catálogo (docs/47 §9.5) fecha a porta para ele —
    e só para ele. É o que garante que a porta não tem uma lista própria."""
    from app import capacidades

    monkeypatch.setitem(
        capacidades.CAPACIDADES, rotas.CAPACIDADE, frozenset({capacidades.POPULACAO_ARI_DE_SA})
    )
    with pytest.raises(HTTPException) as erro:
        asyncio.run(rotas.get_coordenacao_que_visualiza(COORD_SAS))
    assert erro.value.status_code == 403
    assert asyncio.run(rotas.get_coordenacao_que_visualiza(COORD_ARI)) is COORD_ARI


# ─── A sessão ───────────────────────────────────────────────────────────────


def test_a_visualizacao_vale_uma_hora(monkeypatch):
    resposta = _entrar(_banco(), COORD_ARI, ARI_BIA, monkeypatch)
    restante = _conteudo(resposta["access_token"])["exp"] - time.time()
    assert VALIDADE_DA_VISUALIZACAO.total_seconds() - 60 < restante <= VALIDADE_DA_VISUALIZACAO.total_seconds()


def test_o_token_e_um_tipo_de_sessao_conhecido(monkeypatch):
    """O guard central recusa tipo desconhecido: a visualização tem de ser o tipo
    de aluno de sempre, ou nenhuma tela do aluno abriria."""
    for coordenacao, aluno_id in ((COORD_ARI, ARI_BIA), (COORD_SAS, SAS_DUDA)):
        resposta = _entrar(_banco(), coordenacao, aluno_id, monkeypatch)
        assert _conteudo(resposta["access_token"])["tipo"] in TIPOS_DE_SESSAO


def test_auditoria_registra_quem_olha_e_nao_um_login_do_aluno(monkeypatch):
    banco = _banco()
    logins_antes = len(_eventos(banco, "login_ok"))
    _entrar(banco, COORD_ARI, ARI_BIA, monkeypatch)

    (evento,) = _eventos(banco, "visualizacao_aluno")
    assert (evento["ator_tipo"], evento["ator_id"]) == ("coordenador", "c-eva")
    assert evento["recurso"] == f"aluno/{ARI_BIA}"
    assert evento["canal"] == "acesso"
    # Sem o nome do aluno, pela regra do login do aluno: o id já cruza.
    assert "Bia" not in str(evento["detalhe"])
    assert len(_eventos(banco, "login_ok")) == logins_antes


# ─── A lista ────────────────────────────────────────────────────────────────


def test_lista_do_ari_so_tem_aluno_do_ari_ativo_com_turma_aberta(monkeypatch):
    alunos = _listar(_banco(), COORD_ARI, monkeypatch)
    assert [(a.nome, a.turma, a.jaEntrou, a.temFoto) for a in alunos] == [
        ("Bia", "3o ITA AD", True, True),
        ("Caio", "3o ITA AD", False, False),
    ]


def test_lista_da_sas_so_tem_aluno_sas_com_turma(monkeypatch):
    alunos = _listar(_banco(), COORD_SAS, monkeypatch)
    assert [(a.nome, a.turma, a.jaEntrou) for a in alunos] == [("Duda", "Turma 2", True)]


# ─── Só leitura, em toda rota ───────────────────────────────────────────────


@pytest.mark.parametrize("metodo", ["GET", "HEAD", "OPTIONS", "get"])
def test_leitura_passa(metodo):
    assert recusa_da_visualizacao(metodo, {"tipo": "aluno", "visualizacao": {"id": "c"}}) is None


@pytest.mark.parametrize("metodo", ["POST", "PUT", "PATCH", "DELETE"])
def test_escrita_e_recusada_so_na_visualizacao(metodo):
    assert recusa_da_visualizacao(metodo, {"tipo": "aluno", "visualizacao": {"id": "c"}}) == MENSAGEM_SO_LEITURA
    assert recusa_da_visualizacao(metodo, {"tipo": "aluno"}) is None
    assert recusa_da_visualizacao(metodo, None) is None


def _app_com_a_trava():
    from fastapi import FastAPI

    app = FastAPI()
    app.middleware("http")(middleware_visualizacao_so_leitura)
    gravou: list[str] = []

    @app.post("/grava")
    async def grava() -> dict:
        gravou.append("sim")
        return {"ok": True}

    @app.get("/le")
    async def le() -> dict:
        return {"ok": True}

    return app, gravou


def _cabecalho(dados: dict) -> dict:
    return {"Authorization": f"Bearer {criar_token(dados)}"}


def test_middleware_recusa_antes_de_a_rota_rodar():
    app, gravou = _app_com_a_trava()
    cliente = TestClient(app)
    visualizacao = _cabecalho({"sub": ARI_BIA, "tipo": "aluno", "aluno_id": ARI_BIA,
                               "visualizacao": {"tipo": "coordenador", "id": "c-eva"}})

    resposta = cliente.post("/grava", headers=visualizacao)
    assert resposta.status_code == 403
    assert resposta.json()["detail"] == MENSAGEM_SO_LEITURA
    assert gravou == []
    assert cliente.get("/le", headers=visualizacao).status_code == 200


def test_middleware_nao_toca_em_quem_nao_e_visualizacao():
    app, gravou = _app_com_a_trava()
    cliente = TestClient(app)
    assert cliente.post("/grava", headers=_cabecalho({"sub": ARI_BIA, "tipo": "aluno"})).status_code == 200
    # Token inválido ou ausente segue para a rota, que é quem recusa com 401.
    assert cliente.post("/grava", headers={"Authorization": "Bearer lixo"}).status_code == 200
    assert cliente.post("/grava").status_code == 200
    assert gravou == ["sim", "sim", "sim"]


def test_a_aplicacao_de_verdade_tem_a_trava():
    """Sem este teste, tirar a linha do `create_app` desligaria a trava inteira
    em silêncio: a regra pura continuaria passando nos testes acima."""
    from app.main import create_app

    cliente = TestClient(create_app())
    visualizacao = _cabecalho({"sub": ARI_BIA, "tipo": "aluno", "aluno_id": ARI_BIA, "nome": "Bia",
                               "visualizacao": {"tipo": "coordenador", "id": "c-eva"}})
    resposta = cliente.put("/me/cantina/pedidos/qualquer", headers=visualizacao, json={})
    assert resposta.status_code == 403
    assert resposta.json()["detail"] == MENSAGEM_SO_LEITURA


# ─── O Tio Léo ──────────────────────────────────────────────────────────────


def test_visualizacao_nao_abre_o_tio_leo():
    with pytest.raises(SessaoRecusada):
        sessao_do_token({"tipo": "aluno", "aluno_id": ARI_BIA, "visualizacao": {"id": "c-eva"}})
    # O aluno de verdade continua entrando.
    assert sessao_do_token({"tipo": "aluno", "aluno_id": ARI_BIA}).aluno_id == ARI_BIA


def _api_com_threads(monkeypatch) -> tuple[TestClient, FakeCliente]:
    """O app de verdade sobre o banco de mentira: a thread do aluno existe (é
    ela que não pode voltar), e a conferência da sessão lê a conta de quem
    olha no mesmo banco."""
    from app import sessoes_validas
    from app.chat import rotas as rotas_chat
    from app.main import create_app

    banco = _banco()
    banco.db["chat_thread"] = {"t1": {"id": "t1", "usuario_id": f"aluno:{ARI_BIA}",
                                      "titulo": "conversa", "arquivada": False}}
    # A rota abre o cliente antes de ler a sessão.
    monkeypatch.setattr(rotas_chat, "get_supabase", lambda: banco)
    monkeypatch.setattr(sessoes_validas, "get_supabase", lambda: banco)
    return TestClient(create_app()), banco


def _visualizacao_da_eva(geracao: str | None = None) -> dict:
    quem_ve = {"tipo": "coordenador", "id": "c-eva", **({"ger": geracao} if geracao else {})}
    return _cabecalho({"sub": ARI_BIA, "tipo": "aluno", "aluno_id": ARI_BIA, "nome": "Bia",
                       "visualizacao": quem_ve})


def test_visualizacao_nao_le_as_conversas_pela_rota(monkeypatch):
    cliente, _ = _api_com_threads(monkeypatch)
    assert cliente.get("/chat/threads", headers=_visualizacao_da_eva()).status_code == 403


# ─── A geração de quem olha (docs/48 §3) ────────────────────────────────────
# O token da visualização é de ALUNO, que a conferência da geração deixaria
# passar. Quem responde por ele é a coordenação que o abriu: trocar a senha dela
# ou desativá-la encerra também a visualização aberta.


def test_a_visualizacao_leva_a_geracao_de_quem_olha(monkeypatch):
    banco = _banco()
    banco.db["usuario_coordenacao"]["c-eva"]["geracao_da_sessao"] = "g1"
    resposta = _entrar(banco, COORD_ARI, ARI_BIA, monkeypatch)
    assert _conteudo(resposta["access_token"])["visualizacao"]["ger"] == "g1"


def test_trocar_a_senha_de_quem_olha_encerra_a_visualizacao(monkeypatch):
    from app import sessoes_validas

    cliente, banco = _api_com_threads(monkeypatch)
    banco.db["usuario_coordenacao"]["c-eva"]["geracao_da_sessao"] = "g1"
    # Na geração de agora, a sessão vale — e a rota recusa pelo Tio Léo (403).
    assert cliente.get("/chat/threads", headers=_visualizacao_da_eva("g1")).status_code == 403
    # A Eva trocou a senha: a mesma visualização agora é sessão encerrada (401).
    banco.db["usuario_coordenacao"]["c-eva"]["geracao_da_sessao"] = "g2"
    sessoes_validas.esquecer_tudo()
    assert cliente.get("/chat/threads", headers=_visualizacao_da_eva("g1")).status_code == 401


def test_desativar_quem_olha_encerra_a_visualizacao(monkeypatch):
    from app import sessoes_validas

    cliente, banco = _api_com_threads(monkeypatch)
    banco.db["usuario_coordenacao"]["c-eva"]["ativo"] = False
    sessoes_validas.esquecer_tudo()
    assert cliente.get("/chat/threads", headers=_visualizacao_da_eva()).status_code == 401


@pytest.mark.parametrize(
    "quem_ve",
    [{"tipo": "aluno", "id": ARI_CAIO}, {"tipo": "cantina", "id": "x"}, "c-eva", ["c-eva"]],
    ids=["aluno", "cantina", "texto", "lista"],
)
def test_reivindicacao_que_a_porta_nao_escreve_e_recusada(quem_ve):
    """Só `abrir_visualizacao` escreve a reivindicação; outro formato não é
    ignorado — é token que ninguém sabe de onde veio."""
    from app import sessoes_validas

    with pytest.raises(HTTPException) as erro:
        sessoes_validas.conferir({"tipo": "aluno", "sub": ARI_BIA, "visualizacao": quem_ve})
    assert erro.value.status_code == 401
