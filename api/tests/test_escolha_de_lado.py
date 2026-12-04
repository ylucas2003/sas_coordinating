"""Coordenação SAS pelo Canvas, e a escolha de lado de quem é dos dois (docs/47 §10).

O que estes testes guardam:

  * a porta da senha continua sendo só da coordenação do Ari de Sá: quem não tem
    conta SAS ligada recebe a sessão de sempre, com a mesma forma;
  * quem tem conta SAS ligada recebe a FICHA, e não sessão — e a ficha não abre
    rota nenhuma;
  * `POST /auth/escolher` só troca a ficha por um dos lados dela, e relê a
    conta: desativada entre a senha e o clique, não entra;
  * a porta do Canvas abre a coordenação SAS pelo `canvas_user_id`, e NUNCA a
    do Ari de Sá, nem para quem tem as duas contas (docs/35 §11.6);
  * base sem a 0084 não derruba o login de ninguém.

Nenhum dado real: nomes e ids inventados.
"""

from __future__ import annotations

import asyncio
from datetime import timedelta

import pytest
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from jose import jwt
from postgrest.exceptions import APIError

from app.auth import ALGORITHM, criar_token, get_current_user, hash_senha
from app.routes import auth as rotas_auth
from app.routes.auth_canvas import _lados_do_canvas
from app.sessoes import TIPO_DA_FICHA, abrir_sessao, escolher
from tests.fake_postgrest import FakeCliente

SEGREDO = "segredo-de-teste-da-escolha-de-lado-com-tamanho-suficiente"


@pytest.fixture(autouse=True)
def _config(monkeypatch):
    from app.config import get_settings

    get_settings.cache_clear()
    monkeypatch.setenv("APP_ENV", "dev")
    monkeypatch.setenv("JWT_SECRET_KEY", SEGREDO)
    yield
    get_settings.cache_clear()


def _banco(*, sas_do_leo_ativa: bool = True) -> FakeCliente:
    def ari(id_, email, nome, papel="coordenador"):
        return {"id": id_, "email": email, "nome": nome, "ativo": True, "papel": papel,
                "senha_hash": hash_senha("senha-certa"), "foto_perfil_storage": None,
                # A coluna antiga do SSO da coordenação: existe, e não vale para login.
                "canvas_user_id": "289" if id_ == "c-leo" else None}

    return FakeCliente({
        "usuario_coordenacao": {
            "c-eva": ari("c-eva", "eva@colegio", "Eva"),
            "c-leo": ari("c-leo", "leo@colegio", "Leo", papel="administrador"),
        },
        "usuario_coordenacao_sas": {
            # Leo: a mesma pessoa da conta do Ari de Sá, sem Canvas.
            "s-leo": {"id": "s-leo", "nome": "Leo", "ativo": sas_do_leo_ativa,
                      "usuario_coordenacao_id": "c-leo", "canvas_user_id": None,
                      "foto_perfil_storage": None},
            # Juliana: só pelo Canvas.
            "s-ju": {"id": "s-ju", "nome": "Ju", "ativo": True,
                     "usuario_coordenacao_id": None, "canvas_user_id": "6145",
                     "foto_perfil_storage": "f.jpg"},
            # Alguém que é coordenação SAS e também aluno pelo mesmo Canvas.
            "s-duplo": {"id": "s-duplo", "nome": "Duplo", "ativo": True,
                        "usuario_coordenacao_id": None, "canvas_user_id": "902",
                        "foto_perfil_storage": None},
        },
        "aluno": {
            "a-bia": {"id": "a-bia", "nome": "Bia", "ativo": True, "canvas_user_id": "900",
                      "populacao": "sas", "foto_perfil_storage": None},
            "a-duplo": {"id": "a-duplo", "nome": "Duplo", "ativo": True, "canvas_user_id": "902",
                        "populacao": "ari_de_sa", "foto_perfil_storage": None},
        },
        "evento_auditoria": {},
    })


def _login(banco: FakeCliente, usuario: str, senha: str, monkeypatch) -> dict:
    from starlette.requests import Request

    monkeypatch.setattr(rotas_auth, "get_supabase", lambda: banco)
    rotas_auth._tentativas_por_chave.clear()
    corpo = rotas_auth.LoginBody(tipo="coordenador", usuario=usuario, senha=senha)
    pedido = Request({"type": "http", "client": ("127.0.0.1", 1), "headers": []})
    return asyncio.run(rotas_auth.login(corpo, pedido))


def _conteudo(token: str) -> dict:
    return jwt.decode(token, SEGREDO, algorithms=[ALGORITHM])


# ─── A porta da senha ───────────────────────────────────────────────────────


def test_quem_so_e_do_ari_entra_direto_como_sempre(monkeypatch):
    resposta = _login(_banco(), "eva@colegio", "senha-certa", monkeypatch)
    assert set(resposta) == {"access_token", "token_type", "tipo", "papel", "aluno_id", "nome", "temFoto"}
    assert (resposta["tipo"], resposta["papel"]) == ("coordenador", "coordenador")
    assert _conteudo(resposta["access_token"])["sub"] == "c-eva"


def test_quem_e_dos_dois_lados_recebe_a_ficha_e_nao_sessao(monkeypatch):
    resposta = _login(_banco(), "Leo@Colegio", "senha-certa", monkeypatch)
    assert "access_token" not in resposta
    assert resposta["lados"] == ["coordenador", "coordenador_sas"]
    assert resposta["nome"] == "Leo"
    ficha = _conteudo(resposta["escolha"])
    assert ficha["tipo"] == TIPO_DA_FICHA
    assert ficha["via"] == "senha"


def test_a_ficha_nao_abre_rota_nenhuma(monkeypatch):
    resposta = _login(_banco(), "leo@colegio", "senha-certa", monkeypatch)
    credencial = HTTPAuthorizationCredentials(scheme="Bearer", credentials=resposta["escolha"])
    with pytest.raises(HTTPException) as erro:
        asyncio.run(get_current_user(credencial))
    assert erro.value.status_code == 401


def test_senha_errada_nao_chega_a_escolha(monkeypatch):
    with pytest.raises(HTTPException) as erro:
        _login(_banco(), "leo@colegio", "senha-errada", monkeypatch)
    assert erro.value.status_code == 401


def test_conta_sas_desativada_deixa_o_leo_entrar_direto_no_ari(monkeypatch):
    resposta = _login(_banco(sas_do_leo_ativa=False), "leo@colegio", "senha-certa", monkeypatch)
    assert (resposta["tipo"], resposta["papel"]) == ("coordenador", "administrador")


def test_email_que_nao_e_do_ari_e_recusado(monkeypatch):
    """A porta da senha deixou de procurar conta SAS por e-mail (04/12)."""
    with pytest.raises(HTTPException) as erro:
        _login(_banco(), "ju@escola", "senha-certa", monkeypatch)
    assert erro.value.status_code == 401


class _SemA0084(FakeCliente):
    def table(self, nome):
        if nome == "usuario_coordenacao_sas":
            raise APIError({"code": "42703", "message": "column usuario_coordenacao_id does not exist"})
        return super().table(nome)


def test_base_sem_a_0084_nao_derruba_o_login_do_ari(monkeypatch):
    resposta = _login(_SemA0084(_banco().db), "leo@colegio", "senha-certa", monkeypatch)
    assert resposta["tipo"] == "coordenador"


def test_base_sem_a_0084_nao_derruba_o_login_do_aluno():
    assert [l["tipo"] for l in _lados_do_canvas(_SemA0084(_banco().db), "900")] == ["aluno_sas"]


# ─── A escolha ──────────────────────────────────────────────────────────────


def _ficha_do_leo(monkeypatch, banco: FakeCliente | None = None) -> tuple[FakeCliente, str]:
    banco = banco or _banco()
    return banco, _login(banco, "leo@colegio", "senha-certa", monkeypatch)["escolha"]


def test_escolher_o_sas_abre_a_sessao_da_conta_sas(monkeypatch):
    banco, ficha = _ficha_do_leo(monkeypatch)
    sessao = escolher(banco, ficha, "coordenador_sas", ip=None)
    assert (sessao["tipo"], sessao["papel"]) == ("coordenador_sas", None)
    conteudo = _conteudo(sessao["access_token"])
    assert (conteudo["tipo"], conteudo["sub"]) == ("coordenador_sas", "s-leo")
    assert banco.db["usuario_coordenacao_sas"]["s-leo"].get("ultimo_login_em")


def test_escolher_o_ari_mantem_o_papel(monkeypatch):
    banco, ficha = _ficha_do_leo(monkeypatch)
    sessao = escolher(banco, ficha, "coordenador", ip=None)
    assert (sessao["tipo"], sessao["papel"]) == ("coordenador", "administrador")
    assert _conteudo(sessao["access_token"])["sub"] == "c-leo"


def test_a_auditoria_diz_por_onde_entrou(monkeypatch):
    banco, ficha = _ficha_do_leo(monkeypatch)
    escolher(banco, ficha, "coordenador_sas", ip="203.0.113.7")
    (evento,) = [e for e in banco.db["evento_auditoria"].values() if e["acao"] == "login_ok"]
    assert (evento["ator_tipo"], evento["ator_id"]) == ("coordenador_sas", "s-leo")
    assert evento["detalhe"]["via"] == "senha" and evento["detalhe"]["escolheu"] is True


@pytest.mark.parametrize("tipo", ["aluno", "aluno_sas", "cantina", "administrador"])
def test_lado_fora_da_ficha_e_recusado(monkeypatch, tipo):
    banco, ficha = _ficha_do_leo(monkeypatch)
    with pytest.raises(HTTPException) as erro:
        escolher(banco, ficha, tipo, ip=None)
    assert erro.value.status_code == 401


def test_conta_desativada_depois_da_senha_nao_entra(monkeypatch):
    banco, ficha = _ficha_do_leo(monkeypatch)
    banco.db["usuario_coordenacao_sas"]["s-leo"]["ativo"] = False
    with pytest.raises(HTTPException):
        escolher(banco, ficha, "coordenador_sas", ip=None)
    motivos = [e["detalhe"].get("motivo") for e in banco.db["evento_auditoria"].values()]
    assert "inativo_na_escolha" in motivos


def test_ficha_adulterada_vencida_ou_sessao_no_lugar_sao_recusadas(monkeypatch):
    banco, ficha = _ficha_do_leo(monkeypatch)
    conteudo = _conteudo(ficha)
    vencida = criar_token({k: v for k, v in conteudo.items() if k != "exp"},
                          expires_delta=timedelta(seconds=-1))
    sessao = criar_token({"sub": "c-leo", "tipo": "coordenador", "papel": "administrador",
                          "lados": conteudo["lados"]})
    for falsa in (ficha[:-4] + "xxxx", vencida, sessao):
        with pytest.raises(HTTPException) as erro:
            escolher(banco, falsa, "coordenador_sas", ip=None)
        assert erro.value.status_code == 401


def test_escolher_pela_camada_http(monkeypatch):
    from fastapi.testclient import TestClient

    from app.main import create_app

    # O `_login` já apontou `rotas_auth.get_supabase` para o banco de teste.
    _, ficha = _ficha_do_leo(monkeypatch)
    cliente = TestClient(create_app())
    resposta = cliente.post("/auth/escolher", json={"escolha": ficha, "tipo": "coordenador_sas"})
    assert resposta.status_code == 200, resposta.text
    assert resposta.json()["tipo"] == "coordenador_sas"
    assert cliente.post("/auth/escolher", json={"escolha": "x", "tipo": "coordenador"}).status_code == 401


# ─── A porta do Canvas ──────────────────────────────────────────────────────


def test_canvas_abre_a_coordenacao_sas_pelo_canvas_user_id():
    banco = _banco()
    (lado,) = _lados_do_canvas(banco, "6145")
    sessao = abrir_sessao(banco, lado, ip=None, via="canvas")
    assert (sessao["tipo"], sessao["temFoto"]) == ("coordenador_sas", True)
    assert _conteudo(sessao["access_token"])["sub"] == "s-ju"


def test_canvas_nunca_abre_a_coordenacao_do_ari_nem_para_quem_tem_as_duas():
    """O Leo tem conta do Ari de Sá com `canvas_user_id` 289 (a coluna antiga) e
    conta SAS ligada a ela. Pelo Canvas 289 não abre NADA: o lado do Ari de Sá
    é só pela senha, e a conta SAS dele não tem Canvas."""
    assert _lados_do_canvas(_banco(), "289") == []


def test_canvas_de_aluno_e_coordenacao_sas_oferece_os_dois():
    lados = _lados_do_canvas(_banco(), "902")
    assert [l["tipo"] for l in lados] == ["aluno", "coordenador_sas"]


def test_ficha_do_canvas_troca_pelo_aluno_com_a_populacao_de_agora():
    from app.sessoes import ficha_de_escolha

    banco = _banco()
    ficha = ficha_de_escolha(_lados_do_canvas(banco, "902"), via="canvas", nome="Duplo")["escolha"]
    banco.db["aluno"]["a-duplo"]["populacao"] = "sas"
    sessao = escolher(banco, ficha, "aluno", ip=None)
    assert (sessao["tipo"], sessao["aluno_id"]) == ("aluno_sas", "a-duplo")


# ─── scripts/criar_coordenador_sas.py ───────────────────────────────────────


def _banco_do_script() -> FakeCliente:
    return FakeCliente({
        "usuario_coordenacao": {
            "c-leo": {"id": "c-leo", "email": "leo@colegio", "nome": "Leo", "ativo": True},
        },
        "usuario_coordenacao_sas": {},
    })


def test_script_cria_conta_pelo_canvas():
    from scripts import criar_coordenador_sas as script

    banco = _banco_do_script()
    assert script.gravar(banco, nome="Ju", canvas_user_id="6145", ligar_a=None) == 0
    (conta,) = banco.db["usuario_coordenacao_sas"].values()
    assert (conta["nome"], conta["canvas_user_id"], conta["ativo"]) == ("Ju", "6145", True)
    assert "usuario_coordenacao_id" not in conta
    # A conta nasce sem senha e sem e-mail: a 0084 os tirou.
    assert "senha_hash" not in conta and "email" not in conta


def test_script_liga_a_conta_do_ari_com_o_nome_de_la():
    from scripts import criar_coordenador_sas as script

    banco = _banco_do_script()
    assert script.gravar(banco, nome=None, canvas_user_id=None, ligar_a="LEO@colegio ") == 0
    (conta,) = banco.db["usuario_coordenacao_sas"].values()
    assert (conta["nome"], conta["usuario_coordenacao_id"]) == ("Leo", "c-leo")


def test_script_rodado_de_novo_atualiza_a_mesma_conta():
    from scripts import criar_coordenador_sas as script

    banco = _banco_do_script()
    script.gravar(banco, nome=None, canvas_user_id=None, ligar_a="leo@colegio")
    script.gravar(banco, nome=None, canvas_user_id="289", ligar_a="leo@colegio")
    (conta,) = banco.db["usuario_coordenacao_sas"].values()
    assert (conta["canvas_user_id"], conta["usuario_coordenacao_id"]) == ("289", "c-leo")


@pytest.mark.parametrize(
    ("kw", "motivo"),
    [
        ({"nome": "X", "canvas_user_id": None, "ligar_a": None}, "sem porta"),
        ({"nome": "X", "canvas_user_id": "abc", "ligar_a": None}, "canvas não numérico"),
        ({"nome": None, "canvas_user_id": None, "ligar_a": "ninguem@lugar"}, "não é do Ari"),
        ({"nome": None, "canvas_user_id": "6145", "ligar_a": None}, "conta nova sem nome"),
    ],
)
def test_script_recusa(kw, motivo):
    from scripts import criar_coordenador_sas as script

    banco = _banco_do_script()
    assert script.gravar(banco, **kw) == 1, motivo
    assert banco.db["usuario_coordenacao_sas"] == {}


def test_script_nao_junta_duas_contas():
    from scripts import criar_coordenador_sas as script

    banco = _banco_do_script()
    script.gravar(banco, nome="Ju", canvas_user_id="6145", ligar_a=None)
    script.gravar(banco, nome=None, canvas_user_id=None, ligar_a="leo@colegio")
    assert script.gravar(banco, nome=None, canvas_user_id="6145", ligar_a="leo@colegio") == 1


def test_script_desativa():
    from scripts import criar_coordenador_sas as script

    banco = _banco_do_script()
    script.gravar(banco, nome="Ju", canvas_user_id="6145", ligar_a=None)
    assert script.gravar(banco, nome=None, canvas_user_id="6145", ligar_a=None, desativar=True) == 0
    (conta,) = banco.db["usuario_coordenacao_sas"].values()
    assert conta["ativo"] is False
