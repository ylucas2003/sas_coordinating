"""O observador SAS — o ponto focal da escola parceira (docs/47 §15).

O que se tranca aqui é o que vazaria calado:

* o observador ver aluno que não é das linhas DELE na planilha — o colega da
  mesma escola que tem outro observador, o aluno inativo, o do Ari de Sá;
* a escola de outro observador responder diferente da que não existe;
* a referência do programa levar nome ou id de aluno de fora: é só número;
* a sessão do observador abrir QUALQUER rota fora das que foram decididas
  (Painel, Alunos, Aulas, Provas, a foto e a senha). É a lição de docs/38 §1.1:
  um tipo de sessão novo quebra onde o código decide por "não é aluno, então é
  coordenação". O teste da varredura passa por TODAS as rotas da API;
* o primeiro acesso: nome obrigatório, validado, e a sessão reemitida com ele;
* a entrada pela mesma porta da coordenação, auditada, e a senha e o "esqueci"
  valendo para a conta dele.

Dados inventados — nenhum nome, e-mail ou id daqui existe.

Rodar:  cd api && APP_ENV=dev ./.venv/bin/python -m pytest tests/test_observador_sas.py -q
"""

from __future__ import annotations

import json
import sys
from typing import Any

import pytest
from fastapi.testclient import TestClient
from jose import jwt

from app import sessoes_validas
from app.auth import ALGORITHM, criar_token, hash_senha
from app.coordenacao_sas import frequencia_da_turma
from app.routes import conta, esqueci_senha
from tests.fake_postgrest import FakeCliente

SEGREDO = "o" * 40
SENHA_DA_OLGA = "senha-da-olga-2026"
NOVA = "Uma senha nova e boa 2026"

E1 = "11111111-1111-1111-1111-111111111111"
E2 = "22222222-2222-2222-2222-222222222222"
E3 = "33333333-3333-3333-3333-333333333333"


def _observador(id_: str, email: str, *, ativo: bool = True, nome: str | None = None) -> dict:
    return {"id": id_, "email": email, "nome": nome, "ativo": ativo,
            "senha_hash": hash_senha(SENHA_DA_OLGA if id_ == "o-olga" else "outra-senha-boa-1"),
            "foto_perfil_storage": None, "geracao_da_sessao": None, "ultimo_login_em": None}


def _aluno(id_: str, nome: str, turma: int | None, escola: str | None, *,
           populacao: str = "sas", ativo: bool = True) -> dict:
    return {"id": id_, "nome": nome, "populacao": populacao, "turma_sas": turma,
            "escola_sas_id": escola, "ativo": ativo, "foto_perfil_storage": None}


def _aula(id_: str, dia: str) -> dict[str, Any]:
    return {"id": id_, "titulo": f"Aula {id_}", "materia": "Física", "tipo": "aula",
            "iniciada_em": f"{dia}T20:00:00+00:00", "encerrada_em": f"{dia}T21:30:00+00:00"}


def _presenca(aluno: str, turma: int, entrou: list[str], nao: list[str]) -> dict[str, Any]:
    return {"aluno_id": aluno, "turma_sas": turma, "entrou_em": entrou, "nao_entrou_em": nao}


def _resultado(simulado: str, aluno: str, nota: float | None) -> dict[str, Any]:
    return {"simulado_id": simulado, "aluno_id": aluno,
            "situacao": "fez" if nota is not None else "faltou", "nota": nota}


def _banco() -> FakeCliente:
    alunos = {
        # Da Olga na Escola Um: um de cada turma.
        "s1": _aluno("s1", "Zeca", 1, E1),
        "s2": _aluno("s2", "Ana", 2, E1),
        # Mesma Escola Um, mas da linha de OUTRO observador: a Olga não vê.
        "s3": _aluno("s3", "Caio Vizinho", 1, E1),
        # Da Olga na Escola Dois.
        "s4": _aluno("s4", "Duda", 2, E2),
        # Da Olga, mas saiu do programa.
        "s5": _aluno("s5", "Edu Inativo", 2, E2, ativo=False),
        # De outro observador, noutra escola.
        "s6": _aluno("s6", "Fabi Longe", 1, E3),
        # Do Ari de Sá, ligado à Olga por engano: a população é a segunda camada.
        "x1": _aluno("x1", "Do Ari", None, None, populacao="ari_de_sa"),
    }
    vinculos = [("o-olga", "s1"), ("o-olga", "s2"), ("o-olga", "s4"), ("o-olga", "s5"),
                ("o-olga", "x1"), ("o-beto", "s3"), ("o-beto", "s6")]
    return FakeCliente({
        "usuario_observador_sas": {
            "o-olga": _observador("o-olga", "olga@escola-um.com"),
            "o-beto": _observador("o-beto", "beto@escola-tres.com", nome="Beto"),
            "o-off": _observador("o-off", "off@escola.com", ativo=False),
        },
        "usuario_coordenacao": {},
        "usuario_coordenacao_sas": {
            "c-sas": {"id": "c-sas", "nome": "Ju", "ativo": True, "email": "ju@sas.com",
                      "usuario_coordenacao_id": None, "senha_hash": hash_senha("senha-da-ju-boa"),
                      "foto_perfil_storage": None, "geracao_da_sessao": None},
        },
        "escola_sas": {
            E1: {"id": E1, "nome": "Escola Um"},
            E2: {"id": E2, "nome": "Escola Dois"},
            E3: {"id": E3, "nome": "Escola Três"},
        },
        "aluno": alunos,
        "observador_sas_aluno": {f"{o}-{a}": {"observador_id": o, "aluno_id": a} for o, a in vinculos},
        "aula_ao_vivo_sas": {a["id"]: a for a in (_aula("au1", "2026-08-04"), _aula("au2", "2026-08-05"))},
        "v_presenca_aula_ao_vivo_sas_por_aluno": {
            "s1": _presenca("s1", 1, ["au1"], ["au2"]),
            "s2": _presenca("s2", 2, ["au1", "au2"], []),
            "s3": _presenca("s3", 1, [], ["au1", "au2"]),
            "s4": _presenca("s4", 2, [], ["au1"]),
            "s5": _presenca("s5", 2, ["au1", "au2"], []),
            "s6": _presenca("s6", 1, ["au2"], ["au1"]),
        },
        "simulado_sas": {"m1": {"id": "m1", "ano": 2026, "numero": 1, "aplicado_de": "2026-04-02",
                                "aplicado_ate": "2026-04-04", "questoes": 48}},
        "resultado_simulado_sas": {
            f"m1-{a}": _resultado("m1", a, n)
            for a, n in (("s1", 6.0), ("s2", None), ("s3", 9.0), ("s4", 3.0), ("s5", 10.0), ("s6", 7.0))
        },
        "resultado_materia_simulado_sas": {},
        "pedido_nova_senha": {},
        "evento_auditoria": {},
    })


@pytest.fixture(autouse=True)
def _config(monkeypatch):
    from app.config import get_settings

    get_settings.cache_clear()
    monkeypatch.setenv("APP_ENV", "dev")
    monkeypatch.setenv("JWT_SECRET_KEY", SEGREDO)
    monkeypatch.setenv("URL_DO_SITE", "https://portalsas.online")
    for teto in (conta.TETO_DA_TROCA, esqueci_senha.TETO_DE_PEDIDOS_POR_IP,
                 esqueci_senha.TETO_DE_PEDIDOS_POR_EMAIL, esqueci_senha.TETO_DAS_CONFERENCIAS_POR_IP):
        teto.limpar()
    sessoes_validas.esquecer_tudo()
    yield
    sessoes_validas.esquecer_tudo()
    get_settings.cache_clear()


class Remetente:
    def __init__(self) -> None:
        self.enviados: list[dict] = []

    def email_configurado(self) -> bool:
        return True

    def enviar_email(self, **kw) -> None:
        self.enviados.append(kw)


@pytest.fixture
def banco(monkeypatch) -> FakeCliente:
    """O banco falso em TODO módulo do app que lê o PostgREST — a varredura passa
    por rotas de todos eles."""
    b = _banco()
    for nome, modulo in list(sys.modules.items()):
        if nome.startswith("app.") and hasattr(modulo, "get_supabase"):
            monkeypatch.setattr(modulo, "get_supabase", lambda: b)
        if nome.startswith("app.") and hasattr(modulo, "criar_cliente_supabase"):
            monkeypatch.setattr(modulo, "criar_cliente_supabase", lambda: b)
    return b


@pytest.fixture
def remetente(monkeypatch) -> Remetente:
    r = Remetente()
    monkeypatch.setattr(conta, "email_ses", r)
    monkeypatch.setattr(esqueci_senha, "email_ses", r)
    return r


@pytest.fixture
def api(banco, remetente) -> TestClient:
    from app.main import create_app

    return TestClient(create_app())


def _token(sub: str = "o-olga", tipo: str = "observador_sas", nome: str | None = None) -> str:
    return criar_token({"sub": sub, "tipo": tipo, "nome": nome})


def _bearer(token: str | None = None) -> dict:
    return {"Authorization": f"Bearer {token or _token()}"}


def _eventos(banco: FakeCliente, acao: str) -> list[dict]:
    return [e for e in banco.db["evento_auditoria"].values() if e["acao"] == acao]


def _login(api: TestClient, email: str, senha: str):
    from app.routes import auth as rotas_auth

    rotas_auth._tentativas_por_chave.clear()
    return api.post("/auth/login", json={"tipo": "coordenador", "usuario": email, "senha": senha})


# ─── A entrada ──────────────────────────────────────────────────────────────


def test_observador_entra_pela_porta_da_coordenacao_e_a_entrada_fica_auditada(api, banco):
    resposta = _login(api, "OLGA@escola-um.com", SENHA_DA_OLGA)
    assert resposta.status_code == 200, resposta.text
    corpo = resposta.json()
    assert corpo["tipo"] == "observador_sas"
    # Sem nome: é o primeiro acesso, e o casco pergunta.
    assert not corpo["nome"]
    conteudo = jwt.decode(corpo["access_token"], SEGREDO, algorithms=[ALGORITHM])
    assert (conteudo["sub"], conteudo["tipo"]) == ("o-olga", "observador_sas")
    assert banco.db["usuario_observador_sas"]["o-olga"]["ultimo_login_em"]
    entrada = _eventos(banco, "login_ok")
    assert [(e["ator_tipo"], e["ator_id"]) for e in entrada] == [("observador_sas", "o-olga")]


def test_senha_errada_e_conta_desligada_nao_entram(api, banco):
    assert _login(api, "olga@escola-um.com", "senha-errada-qualquer").status_code == 401
    assert _login(api, "off@escola.com", "outra-senha-boa-1").status_code == 401
    assert _eventos(banco, "login_ok") == []
    assert len(_eventos(banco, "login_falhou")) == 2


def test_sessao_de_conta_desligada_cai(api, banco):
    banco.db["usuario_observador_sas"]["o-olga"]["ativo"] = False
    sessoes_validas.esquecer_tudo()
    assert api.get("/observador-sas/escolas", headers=_bearer()).status_code == 401


# ─── O recorte ──────────────────────────────────────────────────────────────


def test_escolas_sao_so_as_dos_alunos_dele_com_quantos_em_cada(api):
    resposta = api.get("/observador-sas/escolas", headers=_bearer())
    assert resposta.status_code == 200
    # Escola Um: s1 e s2 (o s3 é de outro observador). Escola Dois: s4 (o s5 saiu).
    assert resposta.json() == [
        {"id": E2, "nome": "Escola Dois", "alunos": 1},
        {"id": E1, "nome": "Escola Um", "alunos": 2},
    ]


def test_frequencia_traz_so_os_alunos_dele_naquela_escola_com_a_turma(api):
    resposta = api.get(f"/observador-sas/frequencia?escola={E1}", headers=_bearer())
    assert resposta.status_code == 200
    corpo = resposta.json()
    assert [(a["nome"], a["turma"], a["presencas"]) for a in corpo["alunos"]] == [
        ("Ana", 2, "11"),
        ("Zeca", 1, "10"),
    ]


def test_referencia_do_programa_e_so_numero_de_todos_os_ativos(api):
    """au1: chamados s1 s2 s3 s4 s6 (o s5 é inativo) = 5, entraram s1 s2 = 2.
    au2: chamados s1 s2 s3 s6 = 4, entraram s2 s6 = 2."""
    corpo = api.get(f"/observador-sas/frequencia?escola={E1}", headers=_bearer()).json()
    assert [a["programa"] for a in corpo["aulas"]] == [
        {"chamados": 5, "entraram": 2, "gravacao": 0},
        {"chamados": 4, "entraram": 2, "gravacao": 0},
    ]
    texto = json.dumps(corpo, ensure_ascii=False)
    for de_fora in ("Caio Vizinho", "Fabi Longe", "Edu Inativo", "s3", "s5", "s6", "Escola Três"):
        assert de_fora not in texto


def test_gravacao_conta_na_referencia_do_programa_e_na_marca_do_aluno(api, banco):
    """docs/50: o s3 (de outro observador) e o s1 viram a gravação da au1.
    O programa conta os dois, só em número; a marca "g" é só do s1, que é dele."""
    vista = banco.db["v_presenca_aula_ao_vivo_sas_por_aluno"]
    vista["s3"]["gravacao_em"] = {"au1": "2026-12-15T10:00:00+00:00"}
    vista["s1"] = {**vista["s1"], "entrou_em": [], "nao_entrou_em": ["au1", "au2"],
                   "gravacao_em": {"au1": "2026-12-16T10:00:00+00:00"}}

    corpo = api.get(f"/observador-sas/frequencia?escola={E1}", headers=_bearer()).json()

    assert corpo["aulas"][0]["programa"] == {"chamados": 5, "entraram": 1, "gravacao": 2}
    zeca = next(a for a in corpo["alunos"] if a["id"] == "s1")
    assert zeca["presencas"] == "g0"
    assert zeca["gravacoes"] == {"0": "2026-12-16T10:00:00+00:00"}
    assert "2026-12-15T10:00:00" not in json.dumps(corpo)


def test_simulados_trazem_so_os_alunos_dele_e_a_media_do_programa(api):
    corpo = api.get(f"/observador-sas/simulados?escola={E1}", headers=_bearer()).json()
    assert sorted(a["id"] for a in corpo["alunos"]) == ["s1", "s2"]
    # A média de todos os ativos que fizeram: 6, 9, 3 e 7 (o s5 é inativo e o s2 faltou).
    assert corpo["simulados"][0]["mediaDasDuasTurmas"] == pytest.approx(6.25)
    texto = json.dumps(corpo, ensure_ascii=False)
    for de_fora in ("Caio Vizinho", "Fabi Longe", "Edu Inativo", "Escola Três"):
        assert de_fora not in texto


@pytest.mark.parametrize("rota", ["frequencia", "simulados"])
def test_escola_de_outro_e_escola_que_nao_existe_dao_o_mesmo_404(api, rota):
    de_outro = api.get(f"/observador-sas/{rota}?escola={E3}", headers=_bearer())
    inexistente = api.get(
        f"/observador-sas/{rota}?escola=99999999-9999-9999-9999-999999999999", headers=_bearer()
    )
    assert de_outro.status_code == inexistente.status_code == 404
    assert de_outro.json() == inexistente.json()


def test_aluno_que_saiu_do_programa_some_e_escola_sem_ativo_nao_abre(api, banco):
    """Na Escola Dois a Olga tem o s4 e o s5, que saiu: só o s4 aparece. Sem o
    s4, a escola some do seletor e a rota responde como a de outro."""
    resposta = api.get(f"/observador-sas/frequencia?escola={E2}", headers=_bearer())
    assert [a["nome"] for a in resposta.json()["alunos"]] == ["Duda"]
    banco.db["aluno"]["s4"]["ativo"] = False
    assert E2 not in [e["id"] for e in api.get("/observador-sas/escolas", headers=_bearer()).json()]
    assert api.get(f"/observador-sas/frequencia?escola={E2}", headers=_bearer()).status_code == 404


def test_a_coordenacao_ve_a_escola_de_cada_aluno(banco):
    """O filtro por escola da coordenação (docs/47 §15.6)."""
    alunos = frequencia_da_turma(banco, 1)["alunos"]
    assert {a["nome"]: a["escola"] for a in alunos} == {
        "Caio Vizinho": "Escola Um", "Fabi Longe": "Escola Três", "Zeca": "Escola Um",
    }


# ─── O primeiro acesso ──────────────────────────────────────────────────────


def test_perfil_sem_nome_e_o_primeiro_acesso(api):
    assert api.get("/observador-sas/perfil", headers=_bearer()).json() == {
        "nome": None, "email": "olga@escola-um.com", "temFoto": False,
    }


def test_definir_o_nome_reemite_a_sessao_com_o_mesmo_prazo(api, banco):
    token = _token()
    antes = jwt.decode(token, SEGREDO, algorithms=[ALGORITHM])
    resposta = api.put("/observador-sas/perfil", json={"nome": "  Olga \t Maria  "}, headers=_bearer(token))
    assert resposta.status_code == 200, resposta.text
    assert resposta.json()["nome"] == "Olga Maria"
    depois = jwt.decode(resposta.json()["access_token"], SEGREDO, algorithms=[ALGORITHM])
    assert (depois["nome"], depois["sub"], depois["tipo"]) == ("Olga Maria", "o-olga", "observador_sas")
    assert depois["exp"] == antes["exp"]
    assert banco.db["usuario_observador_sas"]["o-olga"]["nome"] == "Olga Maria"
    assert _eventos(banco, "nome_definido")[0]["detalhe"] == {"primeiro_acesso": True}


@pytest.mark.parametrize("nome", ["", " ", "a", "12345", "x" * 121])
def test_nome_invalido_e_recusado(api, banco, nome):
    resposta = api.put("/observador-sas/perfil", json={"nome": nome}, headers=_bearer())
    assert resposta.status_code == 422
    assert banco.db["usuario_observador_sas"]["o-olga"]["nome"] is None


def test_foto_do_observador_vai_para_a_tabela_dele():
    from app.routes.foto_perfil import _entidade_do_usuario

    assert _entidade_do_usuario({"tipo": "observador_sas", "sub": "o-olga"}) == (
        "observador_sas", "usuario_observador_sas", "o-olga",
    )


# ─── A senha ────────────────────────────────────────────────────────────────


def test_observador_troca_a_propria_senha_e_a_sessao_antiga_cai(api, banco):
    token = _token()
    resposta = api.post("/conta/senha", json={"senha_atual": SENHA_DA_OLGA, "senha_nova": NOVA}, headers=_bearer(token))
    assert resposta.status_code == 200, resposta.text
    novo = resposta.json()["access_token"]
    assert api.get("/observador-sas/escolas", headers=_bearer(novo)).status_code == 200
    sessoes_validas.esquecer_tudo()
    assert api.get("/observador-sas/escolas", headers=_bearer(token)).status_code == 401
    assert _login(api, "olga@escola-um.com", NOVA).status_code == 200


def test_esqueci_minha_senha_vale_para_o_observador(api, banco, remetente):
    resposta = api.post("/auth/esqueci", json={"email": "olga@escola-um.com"})
    assert resposta.status_code == 202
    pedidos = list(banco.db["pedido_nova_senha"].values())
    assert [p.get("usuario_observador_sas_id") for p in pedidos] == ["o-olga"]
    assert [e["destinatario"] for e in remetente.enviados] == ["olga@escola-um.com"]


# ─── O que o observador NÃO alcança ─────────────────────────────────────────


#: Tudo o que a sessão do observador abre, além do que é público. Uma rota nova
#: que ele alcance e não esteja aqui reprova a varredura — de propósito.
ALCANCE_DO_OBSERVADOR = {
    ("GET", "/observador-sas/escolas"),
    ("GET", "/observador-sas/frequencia"),
    ("GET", "/observador-sas/simulados"),
    ("GET", "/observador-sas/perfil"),
    ("PUT", "/observador-sas/perfil"),
    ("GET", "/me/foto"),
    ("PUT", "/me/foto"),
    ("DELETE", "/me/foto"),
    ("GET", "/conta/senha"),
    ("POST", "/conta/senha"),
    # Responde "desligado" a quem não recebe aviso no aparelho, como aos dois
    # tipos SAS (test_alunos_sas.py::test_push_recusa_os_dois_tipos_sas).
    ("GET", "/push/configuracao"),
}

#: As que recusam DENTRO da rota, depois de validar o corpo: a varredura, que
#: manda corpo vazio, recebe 422 delas e não chega à recusa. Cada uma é provada
#: com corpo válido em `test_as_que_recusam_dentro_da_rota_recusam_o_observador`.
RECUSA_DEPOIS_DO_CORPO = {
    ("POST", "/chat/threads/{thread_id}/mensagens"),
    ("POST", "/push/inscricoes"),
    ("POST", "/push/inscricoes/confirmar"),
    ("POST", "/push/inscricoes/remover"),
}

#: Respostas de quem barrou a sessão. 404 de rota com o `{id}` falso não conta:
#: quer dizer que a rota olhou o banco, e então passou do guard.
RECUSAS = {401, 403}

_UUID_FALSO = "00000000-0000-0000-0000-000000000000"


def _rotas(app) -> list[tuple[str, str]]:
    from fastapi.routing import APIRoute

    rotas = []
    for rota in app.routes:
        if isinstance(rota, APIRoute):
            for metodo in sorted(rota.methods - {"HEAD", "OPTIONS"}):
                rotas.append((metodo, rota.path))
    return rotas


def _chamar(api: TestClient, metodo: str, caminho: str, headers: dict) -> int:
    import re

    url = re.sub(r"\{[^}]+\}", _UUID_FALSO, caminho)
    return api.request(metodo, url, headers=headers, json={}).status_code


def test_varredura_o_observador_so_alcanca_o_que_foi_decidido(banco, remetente):
    """Passa por TODAS as rotas da API com a sessão do observador. O que não
    responde 401/403 com ela, e responde sem sessão nenhuma, é rota pública e
    sai da conta; o resto tem de ser exatamente `ALCANCE_DO_OBSERVADOR`."""
    from app.main import create_app

    app = create_app()
    api = TestClient(app, raise_server_exceptions=False)
    observador = _bearer()
    alcancadas = set()
    for metodo, caminho in _rotas(app):
        if _chamar(api, metodo, caminho, observador) in RECUSAS:
            continue
        sessoes_validas.esquecer_tudo()
        if _chamar(api, metodo, caminho, {}) not in RECUSAS:
            continue  # pública: qualquer um chega, o observador também
        alcancadas.add((metodo, caminho))
    assert alcancadas - RECUSA_DEPOIS_DO_CORPO == ALCANCE_DO_OBSERVADOR


def test_as_que_recusam_dentro_da_rota_recusam_o_observador(api):
    chaves = {"p256dh": "a" * 20, "auth": "b" * 20}
    inscricao = {"endpoint": "https://fcm.googleapis.com/fcm/send/x", "chaves": chaves,
                 "plataforma": "android"}
    corpos = {
        "/chat/threads/{thread_id}/mensagens": {"conteudo": "oi"},
        "/push/inscricoes": inscricao,
        "/push/inscricoes/confirmar": inscricao,
        "/push/inscricoes/remover": {"endpoint": inscricao["endpoint"]},
    }
    assert set(corpos) == {caminho for _, caminho in RECUSA_DEPOIS_DO_CORPO}
    for caminho, corpo in corpos.items():
        url = caminho.replace("{thread_id}", _UUID_FALSO)
        resposta = api.post(url, json=corpo, headers=_bearer())
        assert resposta.status_code == 403, (caminho, resposta.text)


def test_banco_e_missao_do_dia_recusam_o_observador(api):
    """São as rotas que aceitam qualquer sessão de propósito: a recusa é
    `auth.recusar_observador_sas`, e não o menu."""
    for url in ("/banco/questoes", "/banco/taxonomia", "/missao/hoje"):
        assert api.get(url, headers=_bearer()).status_code == 403, url


def test_a_coordenacao_nao_abre_as_rotas_do_observador(api):
    coordenacao = _bearer(_token("c-sas", "coordenador_sas", "Ju"))
    assert api.get("/observador-sas/escolas", headers=coordenacao).status_code == 403
    assert api.get(f"/observador-sas/frequencia?escola={E1}", headers=coordenacao).status_code == 403


def test_observador_nao_e_quem_visualiza(api, banco):
    """`ver_como` com um observador por trás é token que ninguém emitiu: a porta da
    visualização (docs/49) só a escreve para a coordenação."""
    forjado = criar_token({
        "sub": "s1", "tipo": "aluno_sas", "nome": "Zeca",
        sessoes_validas.REIVINDICACAO_DA_VISUALIZACAO: {"tipo": "observador_sas", "sub": "o-olga"},
    })
    assert api.get("/me/aulas", headers=_bearer(forjado)).status_code == 401


# ─── A coordenação SAS vendo como o observador (docs/47 §15.11) ────────────

#: O id da Olga com forma de uuid: a porta tem `{observador_id}` tipado, como a
#: do aluno, e o resto do arquivo usa ids curtos.
OLGA_UUID = "0a0a0a0a-0000-4000-8000-00000000000a"


def _olga_com_uuid(banco: FakeCliente) -> None:
    contas = banco.db["usuario_observador_sas"]
    contas[OLGA_UUID] = {**contas.pop("o-olga"), "id": OLGA_UUID}
    for vinculo in banco.db["observador_sas_aluno"].values():
        if vinculo["observador_id"] == "o-olga":
            vinculo["observador_id"] = OLGA_UUID


def _coordenacao_sas() -> dict:
    return _bearer(_token("c-sas", "coordenador_sas", "Ju"))


def _ver_como_olga(api: TestClient, banco: FakeCliente) -> dict:
    _olga_com_uuid(banco)
    resposta = api.post(f"/visualizacao/observadores/{OLGA_UUID}", headers=_coordenacao_sas())
    assert resposta.status_code == 200, resposta.text
    return resposta.json()


def test_a_coordenacao_sas_lista_os_observadores_ativos_com_escolas_e_alunos(api):
    resposta = api.get("/visualizacao/observadores", headers=_coordenacao_sas())
    assert resposta.status_code == 200, resposta.text
    lista = resposta.json()
    # O desligado não aparece; a ordem é a do que a tela mostra ("Beto" antes de
    # "olga@…", que ainda não deu nome).
    assert [o["email"] for o in lista] == ["beto@escola-tres.com", "olga@escola-um.com"]
    olga = lista[1]
    # Só os alunos ATIVOS e SAS dela: s1 e s2 (Escola Um) e s4 (Escola Dois). O
    # s5 saiu do programa, e o x1 é do Ari de Sá.
    assert olga == {"id": "o-olga", "nome": None, "email": "olga@escola-um.com",
                    "escolas": ["Escola Dois", "Escola Um"], "alunos": 3, "jaEntrou": False}
    assert lista[0]["escolas"] == ["Escola Três", "Escola Um"]


@pytest.mark.parametrize(("sub", "tipo"), [
    ("c-ari", "coordenador"), ("o-olga", "observador_sas"), ("s1", "aluno_sas"),
])
def test_so_a_coordenacao_sas_entra_como_observador(api, banco, sub, tipo):
    banco.db["usuario_coordenacao"]["c-ari"] = {"id": "c-ari", "nome": "Leo", "ativo": True,
                                                "geracao_da_sessao": None}
    cabecalho = _bearer(_token(sub, tipo, "Alguém"))
    assert api.get("/visualizacao/observadores", headers=cabecalho).status_code == 403
    assert api.post(f"/visualizacao/observadores/{OLGA_UUID}", headers=cabecalho).status_code == 403


def test_entrar_como_observador_abre_a_sessao_dele_so_para_leitura(api, banco):
    from datetime import UTC, datetime

    from app.visualizacao import MENSAGEM_SO_LEITURA_DO_OBSERVADOR

    corpo = _ver_como_olga(api, banco)
    assert corpo["tipo"] == "observador_sas"
    assert corpo["visualizacao"] is True
    # Sem nome ainda, e a visualização não inventa um: o casco mostra o e-mail.
    assert corpo["nome"] == ""
    claims = jwt.get_unverified_claims(corpo["access_token"])
    assert claims["sub"] == OLGA_UUID
    quem_ve = claims[sessoes_validas.REIVINDICACAO_DA_VISUALIZACAO]
    assert (quem_ve["tipo"], quem_ve["id"], quem_ve["nome"]) == ("coordenador_sas", "c-sas", "Ju")
    assert 3500 < claims["exp"] - datetime.now(UTC).timestamp() <= 3600

    visao = _bearer(corpo["access_token"])
    escolas = api.get("/observador-sas/escolas", headers=visao)
    assert escolas.status_code == 200, escolas.text
    assert {e["nome"] for e in escolas.json()} == {"Escola Um", "Escola Dois"}
    for metodo, url, envio in (
        ("PUT", "/observador-sas/perfil", {"nome": "Olga Teste"}),
        ("POST", "/conta/senha", {"senha_atual": SENHA_DA_OLGA, "senha_nova": NOVA}),
        ("DELETE", "/me/foto", None),
    ):
        resposta = api.request(metodo, url, headers=visao, json=envio)
        assert resposta.status_code == 403, (url, resposta.text)
        assert resposta.json()["detail"] == MENSAGEM_SO_LEITURA_DO_OBSERVADOR
    assert banco.db["usuario_observador_sas"][OLGA_UUID]["nome"] is None


def test_a_auditoria_registra_quem_olha_e_nao_um_login_do_observador(api, banco):
    _ver_como_olga(api, banco)
    [evento] = _eventos(banco, "visualizacao_observador")
    assert (evento["ator_tipo"], evento["ator_id"]) == ("coordenador_sas", "c-sas")
    assert evento["recurso"] == f"observador_sas/{OLGA_UUID}"
    assert evento["detalhe"] == {"nome": "Ju"}
    # Não é login dela: o "já entrou" da lista e a coluna de último login leem isto.
    assert not [e for e in _eventos(banco, "login_ok") if e["ator_id"] == OLGA_UUID]
    assert banco.db["usuario_observador_sas"][OLGA_UUID]["ultimo_login_em"] is None


def test_observador_desligado_ou_que_nao_existe_responde_o_mesmo_404(api, banco):
    _olga_com_uuid(banco)
    banco.db["usuario_observador_sas"][OLGA_UUID]["ativo"] = False
    for alvo in (OLGA_UUID, _UUID_FALSO):
        resposta = api.post(f"/visualizacao/observadores/{alvo}", headers=_coordenacao_sas())
        assert resposta.status_code == 404, resposta.text
    assert not _eventos(banco, "visualizacao_observador")


def test_conta_da_coordenacao_desativada_nao_entra_como_observador(api, banco):
    _olga_com_uuid(banco)
    banco.db["usuario_coordenacao_sas"]["c-sas"]["ativo"] = False
    resposta = api.post(f"/visualizacao/observadores/{OLGA_UUID}", headers=_coordenacao_sas())
    assert resposta.status_code in (401, 403), resposta.text
    assert not _eventos(banco, "visualizacao_observador")


def test_quem_ve_como_o_observador_nao_abre_outra_visualizacao(api, banco):
    visao = _bearer(_ver_como_olga(api, banco)["access_token"])
    assert api.get("/visualizacao/observadores", headers=visao).status_code == 403
    assert api.post(f"/visualizacao/observadores/{OLGA_UUID}", headers=visao).status_code == 403
    assert api.get("/visualizacao/alunos", headers=visao).status_code == 403


def test_trocar_a_senha_de_quem_olha_encerra_a_visualizacao(api, banco):
    visao = _bearer(_ver_como_olga(api, banco)["access_token"])
    assert api.get("/observador-sas/escolas", headers=visao).status_code == 200
    banco.db["usuario_coordenacao_sas"]["c-sas"]["geracao_da_sessao"] = "outra-geracao"
    sessoes_validas.esquecer_tudo()
    assert api.get("/observador-sas/escolas", headers=visao).status_code == 401


def test_trocar_a_senha_do_observador_tambem_encerra_a_visualizacao(api, banco):
    """O token é o dele, com a geração DELE: o mesmo que derruba a sessão dele
    derruba quem está olhando por ela."""
    visao = _bearer(_ver_como_olga(api, banco)["access_token"])
    banco.db["usuario_observador_sas"][OLGA_UUID]["geracao_da_sessao"] = "outra-geracao"
    sessoes_validas.esquecer_tudo()
    assert api.get("/observador-sas/escolas", headers=visao).status_code == 401


def test_varredura_vendo_como_o_observador_so_le(banco, remetente):
    """Toda rota da API com a visualização: ela alcança exatamente as LEITURAS
    do alcance do observador. Escrita leva o 403 da trava antes da rota, e por
    isso nem as que recusam depois do corpo aparecem aqui."""
    from app.main import create_app

    app = create_app()
    api = TestClient(app, raise_server_exceptions=False)
    visao = _bearer(_ver_como_olga(api, banco)["access_token"])
    alcancadas = set()
    for metodo, caminho in _rotas(app):
        if _chamar(api, metodo, caminho, visao) in RECUSAS:
            continue
        sessoes_validas.esquecer_tudo()
        if _chamar(api, metodo, caminho, {}) not in RECUSAS:
            continue
        alcancadas.add((metodo, caminho))
    assert alcancadas == {rota for rota in ALCANCE_DO_OBSERVADOR if rota[0] == "GET"}
