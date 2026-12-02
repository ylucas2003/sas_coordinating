"""Alunos SAS e coordenação SAS — os dois tipos de sessão novos (docs/47).

Três metades, na ordem do risco:

**O que o SAS NÃO alcança.** `aluno_sas` e `coordenador_sas` são TIPOS de
sessão, e não papéis, para toda rota existente os recusar por construção. Os
testes daqui trancam os guards e os lugares que tinham `else` — foto de perfil,
dono da lista de questões, chat, push —, que são a forma do bug que a cantina
quase trouxe (`test_cantina.py`) e o token de download trouxe (PR #7).

**O que o SAS alcança.** A aba Estudar (banco, progresso, listas, horário) para
o aluno; a lista de alunos por turma para a coordenação. E só isso.

**O que o Ari de Sá deixa de ver.** O aluno SAS mora em `aluno`, e toda leitura
que lista aluno sem passar por matrícula enxergaria as duas populações
(`app/populacao.py`).

Rodar:  cd api && ./.venv/bin/python -m pytest tests/test_alunos_sas.py -q
"""

from __future__ import annotations

import asyncio

import pytest
from fastapi import HTTPException
from jose import jwt
from postgrest.exceptions import APIError

from app.auth import (
    ALGORITHM,
    TIPOS_DE_SESSAO,
    get_current_administrador,
    get_current_aluno,
    get_current_cantina,
    get_current_coordenador,
    get_current_coordenador_sas,
    hash_senha,
    papel_da_sessao,
)
from app.capacidades import exigir_capacidade
from tests.fake_postgrest import FakeCliente

ESTUDAR = exigir_capacidade("aluno.estudar")

SEGREDO = "segredo-de-teste-dos-alunos-sas-com-tamanho-suficiente"

ALUNO_SAS = {"tipo": "aluno_sas", "sub": "a-sas", "aluno_id": "a-sas", "nome": "Bia"}
ALUNO_ARI = {"tipo": "aluno", "sub": "a-ari", "aluno_id": "a-ari", "nome": "Caio"}
COORD_SAS = {"tipo": "coordenador_sas", "sub": "c-sas", "nome": "Dora"}
COORD_ARI = {"tipo": "coordenador", "sub": "c-ari", "papel": "administrador", "nome": "Eva"}


def _chamar(guard, usuario):
    """`asyncio.run`, e não `pytest.mark.asyncio`: sem o plugin instalado, um
    `async def test_` é PULADO em silêncio (ver `test_cantina.py::_chamar`)."""
    return asyncio.run(guard(usuario))


def _recusa(guard, usuario) -> None:
    with pytest.raises(HTTPException) as erro:
        _chamar(guard, usuario)
    assert erro.value.status_code == 403


@pytest.fixture(autouse=True)
def _config(monkeypatch):
    from app.config import get_settings

    get_settings.cache_clear()
    monkeypatch.setenv("APP_ENV", "dev")
    monkeypatch.setenv("JWT_SECRET_KEY", SEGREDO)
    yield
    get_settings.cache_clear()


# ─── O que o SAS não alcança ─────────────────────────────────────────────


def test_os_dois_tipos_sas_sao_tipos_de_sessao():
    """Fora daqui, `get_current_user` recusaria o token e ninguém do SAS entraria."""
    assert {"aluno_sas", "coordenador_sas"} <= TIPOS_DE_SESSAO


@pytest.mark.parametrize(
    "guard",
    [get_current_aluno, get_current_coordenador, get_current_administrador, get_current_cantina],
)
def test_aluno_sas_nao_passa_pelos_guards_do_ari_de_sa(guard):
    """`get_current_aluno` é o guard de simulados, jornada, Tio Léo e cantina —
    tudo o que o aluno SAS não tem (docs/47 §5)."""
    _recusa(guard, ALUNO_SAS)


@pytest.mark.parametrize(
    "guard",
    [
        get_current_coordenador,
        get_current_administrador,
        get_current_aluno,
        ESTUDAR,
        get_current_cantina,
    ],
)
def test_coordenador_sas_nao_passa_pelos_guards_do_ari_de_sa(guard):
    """O motivo de ser TIPO e não papel: `get_current_coordenador` aceita todo
    papel, e abriria as 39 rotas que leem os ~900 alunos do Ari de Sá."""
    _recusa(guard, COORD_SAS)


def test_papel_da_sessao_ignora_o_coordenador_sas():
    """O fallback tolerante ("sem papel vale coordenador") é de sessão de
    coordenação do Ari de Sá. Aplicado ao SAS, daria a ele o papel base de lá."""
    assert papel_da_sessao(COORD_SAS) is None


@pytest.mark.parametrize("sessao", [COORD_ARI, ALUNO_ARI, ALUNO_SAS])
def test_so_o_coordenador_sas_passa_pelo_guard_dele(sessao):
    _recusa(get_current_coordenador_sas, sessao)


def test_guard_do_coordenador_sas_exige_identidade():
    _recusa(get_current_coordenador_sas, {"tipo": "coordenador_sas"})


def test_chat_recusa_os_dois_tipos_sas():
    """O aluno SAS não tem o Tio Léo (docs/47 §5.2), e o assistente do coordenador
    SAS ainda não foi decidido (§6.13). O chat é fail-closed: isto tranca."""
    from app.chat.rotas import _usuario_do_token

    for sessao in (ALUNO_SAS, COORD_SAS):
        with pytest.raises(HTTPException) as erro:
            _usuario_do_token(sessao)
        assert erro.value.status_code == 403


def test_push_recusa_os_dois_tipos_sas():
    """Sem inscrição, a missão do dia das 15h20 não chega ao aluno SAS (§5.3)."""
    from app.routes.push import _dono_da_sessao, configuracao

    for sessao in (ALUNO_SAS, COORD_SAS):
        with pytest.raises(HTTPException) as erro:
            _dono_da_sessao(sessao)
        assert erro.value.status_code == 403
        assert configuracao(sessao)["ativo"] is False


def test_foto_de_perfil_tem_um_ramo_por_tipo():
    """⚠️ O `else` que já foi bug: cada tipo vai à SUA tabela, e o coordenador SAS
    nunca escreve em `usuario_coordenacao`."""
    from app.routes.foto_perfil import _entidade_do_usuario

    assert _entidade_do_usuario(ALUNO_SAS) == ("aluno", "aluno", "a-sas")
    assert _entidade_do_usuario(COORD_SAS) == (
        "coordenador_sas", "usuario_coordenacao_sas", "c-sas",
    )
    assert _entidade_do_usuario(COORD_ARI)[1] == "usuario_coordenacao"


def test_dono_da_lista_de_questoes_e_fail_closed():
    """Era `aluno if tipo == "aluno" else coordenacao`: o aluno SAS cairia no lado
    da coordenação. A cantina, que não monta lista, passa a ser recusada."""
    from app.routes.banco import _dono

    assert _dono(ALUNO_SAS) == ("aluno", "a-sas")
    assert _dono(COORD_SAS) == ("coordenacao", "c-sas")
    assert _dono(ALUNO_ARI) == ("aluno", "a-ari")
    with pytest.raises(HTTPException) as erro:
        _dono({"tipo": "cantina", "sub": "k1", "cantina_id": "x"})
    assert erro.value.status_code == 403


# ─── O que o SAS alcança ─────────────────────────────────────────────────


def test_aluno_sas_passa_pelo_guard_da_aba_estudar():
    assert _chamar(ESTUDAR, ALUNO_SAS) is ALUNO_SAS
    assert _chamar(ESTUDAR, ALUNO_ARI) is ALUNO_ARI


def test_guard_da_aba_estudar_exige_o_aluno_id():
    """Toda rota com este guard filtra por `aluno_id`: sem ele, não filtraria nada."""
    _recusa(ESTUDAR, {"tipo": "aluno_sas", "sub": "x"})


def test_rotas_da_aba_estudar_aceitam_o_aluno_sas():
    """Banco (estudo, progresso) e horário de estudos: as rotas que a aba Estudar
    chama (docs/47 §5.1). Se alguém trocar o guard de volta, o aluno SAS perde a
    aba sem erro na tela do Ari de Sá — este teste é quem avisa."""
    from app.main import create_app

    app = create_app()
    guardas: dict[str, set] = {}
    for rota in app.routes:
        caminho = getattr(rota, "path", "")
        dependant = getattr(rota, "dependant", None)
        if dependant is None:
            continue
        chamadas = set()
        pilha = list(dependant.dependencies)
        while pilha:
            dep = pilha.pop()
            chamadas.add(dep.call)
            pilha.extend(dep.dependencies)
        guardas.setdefault(caminho, set()).update(chamadas)

    for caminho in ("/banco/estudo", "/banco/progresso", "/banco/estudo/{questao_id}", "/me/horario-estudos"):
        assert ESTUDAR in guardas[caminho], caminho
        assert get_current_aluno not in guardas[caminho], caminho

    # O resto da área do aluno continua só do Ari de Sá.
    for caminho in ("/me", "/me/simulados", "/me/jogo", "/me/insight"):
        assert get_current_aluno in guardas[caminho], caminho

    # A coordenação SAS tem um router só, e o guard dele vale para todas as rotas.
    for caminho in ("/coordenacao-sas/turmas", "/coordenacao-sas/alunos"):
        assert get_current_coordenador_sas in guardas[caminho], caminho


def test_estudo_do_aluno_sas_vem_anexado_as_questoes(monkeypatch):
    """`_com_estudo_do_aluno` olhava `tipo == "aluno"`: o aluno SAS veria o banco
    sem as marcas de resolvida — o "Meu progresso" diria uma coisa e o cartão outra."""
    from app.banco import consultas
    from app.routes import banco

    chamado: dict = {}

    def anexar(cliente, questoes, aluno_id):
        chamado["aluno_id"] = aluno_id
        return list(questoes)

    monkeypatch.setattr(consultas, "anexar_estudo_do_aluno", anexar)
    banco._com_estudo_do_aluno(None, ALUNO_SAS, [object()])
    assert chamado["aluno_id"] == "a-sas"

    chamado.clear()
    banco._com_estudo_do_aluno(None, COORD_SAS, [object()])
    assert chamado == {}


# ─── Login: o Canvas decide pela população, a senha procura dos dois lados ──


def _banco_com_alunos() -> FakeCliente:
    return FakeCliente({
        "aluno": {
            "a-sas": {"id": "a-sas", "nome": "Bia", "ativo": True, "canvas_user_id": "900",
                      "populacao": "sas", "turma_sas": 1, "foto_perfil_storage": None},
            "a-ari": {"id": "a-ari", "nome": "Caio", "ativo": True, "canvas_user_id": "901",
                      "populacao": "ari_de_sa", "turma_sas": None, "foto_perfil_storage": "f.jpg"},
        },
    })


def _tipo_do_token(token: str) -> str:
    return jwt.decode(token, SEGREDO, algorithms=[ALGORITHM])["tipo"]


def test_canvas_da_ao_aluno_sas_a_sessao_dele():
    from app.routes.auth_canvas import _sessao_para

    token, tipo, aluno_id = _sessao_para(_banco_com_alunos(), "900")
    assert (tipo, aluno_id) == ("aluno_sas", "a-sas")
    assert _tipo_do_token(token) == "aluno_sas"

    token, tipo, _ = _sessao_para(_banco_com_alunos(), "901")
    assert tipo == "aluno"
    assert _tipo_do_token(token) == "aluno"


class _BancoSemA0083(FakeCliente):
    """O PostgREST de uma base sem a 0083: pedir `populacao` dá 42703."""

    def table(self, nome):
        tabela = super().table(nome)
        original = tabela.select

        def select(*cols, **kw):
            if any("populacao" in c for c in cols):
                raise APIError({"code": "42703", "message": "column aluno.populacao does not exist"})
            return original(*cols, **kw)

        tabela.select = select
        return tabela


def test_canvas_sem_a_0083_continua_deixando_o_aluno_entrar():
    """A ÚNICA porta do aluno não pode depender da ordem do deploy: sem a coluna,
    todo aluno é do Ari de Sá, que é o padrão dela."""
    from app.routes.auth_canvas import _sessao_para

    # Sem a 0083 a coluna não existe: o fake devolve a linha inteira, então ela
    # sai da fixture também.
    db = _banco_com_alunos().db
    for linha in db["aluno"].values():
        linha.pop("populacao")
        linha.pop("turma_sas")
    banco = _BancoSemA0083(db)
    _, tipo, aluno_id = _sessao_para(banco, "900")
    assert (tipo, aluno_id) == ("aluno", "a-sas")


def _banco_de_contas(*, sas_ativo: bool = True) -> FakeCliente:
    return FakeCliente({
        "usuario_coordenacao": {
            "c-ari": {"id": "c-ari", "email": "eva@colegio", "nome": "Eva", "ativo": True,
                      "senha_hash": hash_senha("senha-ari"), "papel": "coordenador",
                      "foto_perfil_storage": None},
        },
        "usuario_coordenacao_sas": {
            "c-sas": {"id": "c-sas", "email": "dora@sas", "nome": "Dora", "ativo": sas_ativo,
                      "senha_hash": hash_senha("senha-sas"), "foto_perfil_storage": None},
        },
        "evento_auditoria": {},
    })


def _login(banco: FakeCliente, usuario: str, senha: str, monkeypatch) -> dict:
    from starlette.requests import Request

    from app.routes import auth as rotas_auth

    monkeypatch.setattr(rotas_auth, "get_supabase", lambda: banco)
    rotas_auth._tentativas_por_chave.clear()
    corpo = rotas_auth.LoginBody(tipo="coordenador", usuario=usuario, senha=senha)
    pedido = Request({"type": "http", "client": ("127.0.0.1", 1), "headers": []})
    return asyncio.run(rotas_auth.login(corpo, pedido))


def test_login_da_coordenacao_sas_pela_mesma_porta(monkeypatch):
    resposta = _login(_banco_de_contas(), "Dora@SAS", "senha-sas", monkeypatch)
    assert resposta["tipo"] == "coordenador_sas"
    assert resposta["papel"] is None
    assert _tipo_do_token(resposta["access_token"]) == "coordenador_sas"


def test_login_do_ari_de_sa_nao_muda(monkeypatch):
    resposta = _login(_banco_de_contas(), "eva@colegio", "senha-ari", monkeypatch)
    assert resposta["tipo"] == "coordenador"
    assert _tipo_do_token(resposta["access_token"]) == "coordenador"


@pytest.mark.parametrize(
    ("usuario", "senha", "sas_ativo"),
    [
        ("dora@sas", "errada", True),
        ("dora@sas", "senha-sas", False),
        ("ninguem@lugar", "x", True),
        # A senha do SAS não abre a conta do Ari de Sá com o mesmo e-mail.
        ("eva@colegio", "senha-sas", True),
    ],
)
def test_login_recusado(usuario, senha, sas_ativo, monkeypatch):
    with pytest.raises(HTTPException) as erro:
        _login(_banco_de_contas(sas_ativo=sas_ativo), usuario, senha, monkeypatch)
    assert erro.value.status_code == 401


def test_login_sem_a_tabela_sas_e_credencial_invalida(monkeypatch):
    """Base sem a 0083: e-mail que não é do Ari de Sá dá 401, não 500."""

    class SemTabela(FakeCliente):
        def table(self, nome):
            if nome == "usuario_coordenacao_sas":
                raise APIError({"code": "PGRST205", "message": "relation does not exist"})
            return super().table(nome)

    banco = SemTabela(_banco_de_contas().db)
    with pytest.raises(HTTPException) as erro:
        _login(banco, "dora@sas", "senha-sas", monkeypatch)
    assert erro.value.status_code == 401


# ─── A coordenação SAS vê os seus, e só os seus ──────────────────────────


def _banco_de_turmas() -> FakeCliente:
    def aluno(id_, nome, populacao, turma, ativo=True):
        return {"id": id_, "nome": nome, "populacao": populacao, "turma_sas": turma,
                "ativo": ativo, "foto_perfil_storage": None}

    return FakeCliente({
        "aluno": {
            "1": aluno("1", "Zeca", "sas", 1),
            "2": aluno("2", "Ana", "sas", 1),
            "3": aluno("3", "Bruno", "sas", 2),
            "4": aluno("4", "Inativo", "sas", 1, ativo=False),
            "5": aluno("5", "Sem turma", "sas", None),
            # Linha que a 0083 recusa — o filtro de população é a segunda camada.
            "6": aluno("6", "Do Ari", "ari_de_sa", 1),
        },
    })


def test_lista_da_turma_so_traz_aluno_sas_ativo_da_turma(monkeypatch):
    from app.routes import coordenacao_sas

    monkeypatch.setattr(coordenacao_sas, "get_supabase", _banco_de_turmas)
    lista = asyncio.run(coordenacao_sas.listar_alunos(turma=1))
    assert [a.nome for a in lista] == ["Ana", "Zeca"]

    lista = asyncio.run(coordenacao_sas.listar_alunos(turma=2))
    assert [a.nome for a in lista] == ["Bruno"]


def test_contagem_das_turmas(monkeypatch):
    from app.routes import coordenacao_sas

    monkeypatch.setattr(coordenacao_sas, "get_supabase", _banco_de_turmas)
    turmas = asyncio.run(coordenacao_sas.listar_turmas())
    assert [(t.turma, t.alunos) for t in turmas] == [(1, 2), (2, 1)]


# ─── O que o Ari de Sá deixa de ver ──────────────────────────────────────


def test_assistente_da_coordenacao_nao_acha_aluno_sas_pelo_nome():
    """A busca por nome é a porta do assistente — e do MCP — para qualquer aluno."""
    from app.chat.tools.lookup import buscar_aluno_por_nome

    banco = FakeCliente({
        "aluno": {
            "1": {"id": "1", "nome": "Bia Sas", "matricula": "1", "ativo": True, "populacao": "sas"},
            "2": {"id": "2", "nome": "Bia Ari", "matricula": "2", "ativo": True, "populacao": "ari_de_sa"},
        },
    })
    resultado = buscar_aluno_por_nome(banco, nome="Bia")
    nomes = [a["nome"] for a in resultado["alunos"]]
    assert nomes == ["Bia Ari"]


def test_lista_da_turma_pela_camada_http(monkeypatch):
    """A query chega como texto: `?turma=1` é "1". Com `Literal[1, 2]` a rota
    respondia 422 para toda turma, e o teste que chama a função direto não via."""
    from fastapi.testclient import TestClient

    from app.main import create_app
    from app.routes import coordenacao_sas

    monkeypatch.setattr(coordenacao_sas, "get_supabase", _banco_de_turmas)
    app = create_app()
    app.dependency_overrides[get_current_coordenador_sas] = lambda: COORD_SAS
    cliente = TestClient(app)

    resposta = cliente.get("/coordenacao-sas/alunos?turma=1")
    assert resposta.status_code == 200, resposta.text
    assert [a["nome"] for a in resposta.json()] == ["Ana", "Zeca"]
    assert cliente.get("/coordenacao-sas/alunos?turma=3").status_code == 422

