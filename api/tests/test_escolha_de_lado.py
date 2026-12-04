"""A porta da coordenação SAS e a escolha de lado de quem é dos dois (docs/47 §10).

O que estes testes guardam:

  * a coordenação SAS entra como a do Ari de Sá: e-mail e senha, pela mesma
    `/auth/login`, que procura em `usuario_coordenacao_sas` o e-mail que não é
    de `usuario_coordenacao` (0085);
  * quem só é do Ari de Sá recebe a sessão de sempre, com a mesma forma;
  * quem tem conta SAS ligada recebe a FICHA, e não sessão — e a ficha não abre
    rota nenhuma;
  * `POST /auth/escolher` só troca a ficha por um dos lados dela, e relê a
    conta: desativada entre a senha e o clique, não entra;
  * o Canvas não abre a coordenação de lado nenhum (docs/35 §11.6);
  * base sem as migrations do SAS não derruba o login de ninguém.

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

from app import sessoes_validas
from app.auth import ALGORITHM, criar_token, get_current_user, hash_senha, verificar_senha
from app.routes import auth as rotas_auth
from app.routes.auth_canvas import _lados_do_canvas
from app.sessoes import TIPO_DA_FICHA, escolher, ficha_de_escolha, lado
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


def _banco(*, sas_do_leo_ativa: bool = True, ju_ativa: bool = True) -> FakeCliente:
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
            # Leo: a mesma pessoa da conta do Ari de Sá, sem e-mail nem senha.
            "s-leo": {"id": "s-leo", "nome": "Leo", "ativo": sas_do_leo_ativa,
                      "usuario_coordenacao_id": "c-leo", "email": None, "senha_hash": None,
                      "foto_perfil_storage": None},
            # Ju: só da coordenação SAS, com e-mail e senha próprios.
            "s-ju": {"id": "s-ju", "nome": "Ju", "ativo": ju_ativa,
                     "usuario_coordenacao_id": None, "email": "ju@escola",
                     "senha_hash": hash_senha("senha-da-ju"), "foto_perfil_storage": "f.jpg"},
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


def _eventos(banco: FakeCliente, acao: str) -> list[dict]:
    return [e for e in banco.db["evento_auditoria"].values() if e["acao"] == acao]


# ─── A porta da senha: Ari de Sá ────────────────────────────────────────────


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


# ─── A porta da senha: coordenação SAS ──────────────────────────────────────


def test_coordenacao_sas_entra_com_email_e_senha(monkeypatch):
    banco = _banco()
    resposta = _login(banco, " Ju@Escola ", "senha-da-ju", monkeypatch)
    assert set(resposta) == {"access_token", "token_type", "tipo", "papel", "aluno_id", "nome", "temFoto"}
    assert (resposta["tipo"], resposta["papel"], resposta["temFoto"]) == ("coordenador_sas", None, True)
    conteudo = _conteudo(resposta["access_token"])
    assert (conteudo["tipo"], conteudo["sub"]) == ("coordenador_sas", "s-ju")
    assert banco.db["usuario_coordenacao_sas"]["s-ju"].get("ultimo_login_em")
    (evento,) = _eventos(banco, "login_ok")
    assert (evento["ator_tipo"], evento["ator_id"], evento["detalhe"]["via"]) == (
        "coordenador_sas", "s-ju", "senha")


def test_senha_errada_da_coordenacao_sas_e_recusada_e_auditada(monkeypatch):
    banco = _banco()
    with pytest.raises(HTTPException) as erro:
        _login(banco, "ju@escola", "senha-certa", monkeypatch)
    assert erro.value.status_code == 401
    (evento,) = _eventos(banco, "login_falhou")
    assert (evento["ator_tipo"], evento["detalhe"]["motivo"]) == ("coordenador_sas", "senha_incorreta")


def test_coordenacao_sas_desativada_nao_entra(monkeypatch):
    with pytest.raises(HTTPException) as erro:
        _login(_banco(ju_ativa=False), "ju@escola", "senha-da-ju", monkeypatch)
    assert erro.value.status_code == 401


def test_email_desconhecido_e_recusado_com_a_mesma_mensagem(monkeypatch):
    with pytest.raises(HTTPException) as erro:
        _login(_banco(), "ninguem@lugar", "qualquer", monkeypatch)
    assert (erro.value.status_code, erro.value.detail) == (401, "Credenciais inválidas")


def test_conta_do_ari_com_o_mesmo_email_decide_sozinha(monkeypatch):
    """O login procura no Ari de Sá primeiro: a conta SAS com o mesmo e-mail
    nunca é achada — por isso os dois scripts recusam criá-la."""
    banco = _banco()
    banco.db["usuario_coordenacao_sas"]["s-eva"] = {
        "id": "s-eva", "nome": "Eva", "ativo": True, "usuario_coordenacao_id": None,
        "email": "eva@colegio", "senha_hash": hash_senha("senha-certa"), "foto_perfil_storage": None}
    assert _login(banco, "eva@colegio", "senha-certa", monkeypatch)["tipo"] == "coordenador"


def test_conta_do_ari_desativada_nao_vira_tentativa_no_sas(monkeypatch):
    banco = _banco()
    banco.db["usuario_coordenacao"]["c-eva"]["ativo"] = False
    banco.db["usuario_coordenacao_sas"]["s-eva"] = {
        "id": "s-eva", "nome": "Eva", "ativo": True, "usuario_coordenacao_id": None,
        "email": "eva@colegio", "senha_hash": hash_senha("senha-certa"), "foto_perfil_storage": None}
    with pytest.raises(HTTPException):
        _login(banco, "eva@colegio", "senha-certa", monkeypatch)


class _SemTabelaSas(FakeCliente):
    def table(self, nome):
        if nome == "usuario_coordenacao_sas":
            raise APIError({"code": "42703", "message": "column email does not exist"})
        return super().table(nome)


def test_base_sem_as_migrations_do_sas_nao_derruba_o_login_do_ari(monkeypatch):
    resposta = _login(_SemTabelaSas(_banco().db), "leo@colegio", "senha-certa", monkeypatch)
    assert resposta["tipo"] == "coordenador"


def test_base_sem_as_migrations_do_sas_responde_401_e_nao_500(monkeypatch):
    with pytest.raises(HTTPException) as erro:
        _login(_SemTabelaSas(_banco().db), "ju@escola", "senha-da-ju", monkeypatch)
    assert erro.value.status_code == 401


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
    (evento,) = _eventos(banco, "login_ok")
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


def test_a_escolha_de_aluno_vale_a_populacao_de_agora():
    """Nenhuma porta oferece hoje o lado do aluno numa ficha, mas `escolher` é
    a mesma regra de sessão para todo lado, e não pode abrir o tipo errado."""
    banco = _banco()
    ficha = ficha_de_escolha(
        [lado("aluno", banco.db["aluno"]["a-duplo"]), lado("coordenador_sas", banco.db["usuario_coordenacao_sas"]["s-ju"])],
        via="senha", nome="Duplo",
    )["escolha"]
    banco.db["aluno"]["a-duplo"]["populacao"] = "sas"
    sessao = escolher(banco, ficha, "aluno", ip=None)
    assert (sessao["tipo"], sessao["aluno_id"]) == ("aluno_sas", "a-duplo")


def test_escolher_pela_camada_http(monkeypatch):
    from fastapi.testclient import TestClient

    from app.main import create_app

    # O `_login` já apontou `rotas_auth.get_supabase` para o banco de teste; a
    # conferência da sessão (docs/48 §3) precisa do mesmo.
    banco, ficha = _ficha_do_leo(monkeypatch)
    monkeypatch.setattr(sessoes_validas, "get_supabase", lambda: banco)
    cliente = TestClient(create_app())
    resposta = cliente.post("/auth/escolher", json={"escolha": ficha, "tipo": "coordenador_sas"})
    assert resposta.status_code == 200, resposta.text
    assert resposta.json()["tipo"] == "coordenador_sas"
    assert cliente.post("/auth/escolher", json={"escolha": "x", "tipo": "coordenador"}).status_code == 401


# ─── A porta do Canvas: só o aluno ──────────────────────────────────────────


def test_canvas_abre_so_o_aluno():
    assert [l["tipo"] for l in _lados_do_canvas(_banco(), "900")] == ["aluno_sas"]
    assert [l["tipo"] for l in _lados_do_canvas(_banco(), "902")] == ["aluno"]


def test_canvas_nunca_abre_a_coordenacao():
    """O Leo tem conta do Ari de Sá com `canvas_user_id` 289 (a coluna antiga) e
    conta SAS ligada a ela. Pelo Canvas 289 não abre NADA: a coordenação, dos
    dois lados, é só pela senha."""
    assert _lados_do_canvas(_banco(), "289") == []


# ─── scripts/criar_coordenador_sas.py ───────────────────────────────────────


def _banco_do_script() -> FakeCliente:
    return FakeCliente({
        "usuario_coordenacao": {
            "c-leo": {"id": "c-leo", "email": "leo@colegio", "nome": "Leo", "ativo": True},
        },
        "usuario_coordenacao_sas": {},
    })


@pytest.fixture
def script(monkeypatch, tmp_path):
    from scripts import criar_coordenador_sas

    # A senha sorteada vai para um arquivo; aqui, para a pasta do teste.
    monkeypatch.setenv("SAS_SAIDA_SENHA", str(tmp_path))
    return criar_coordenador_sas


def test_script_cria_conta_com_email_e_a_senha_dada(script):
    banco = _banco_do_script()
    assert script.gravar_por_email(banco, email=" Ju@Escola ", nome="Ju", senha="senha-da-ju-12") == 0
    (conta,) = banco.db["usuario_coordenacao_sas"].values()
    assert (conta["nome"], conta["email"], conta["ativo"]) == ("Ju", "ju@escola", True)
    assert verificar_senha("senha-da-ju-12", conta["senha_hash"])
    assert "usuario_coordenacao_id" not in conta


def test_script_sorteia_a_senha_e_grava_no_arquivo(script, tmp_path):
    banco = _banco_do_script()
    assert script.gravar_por_email(banco, email="ju@escola", nome="Ju", senha=None) == 0
    (conta,) = banco.db["usuario_coordenacao_sas"].values()
    email, senha = (tmp_path / "senha-coord-sas-ju.txt").read_text().strip().split("\t")
    assert email == "ju@escola" and verificar_senha(senha, conta["senha_hash"])


def test_script_rodado_de_novo_troca_a_senha_da_mesma_conta(script):
    banco = _banco_do_script()
    script.gravar_por_email(banco, email="ju@escola", nome="Ju", senha="senha-antiga-12")
    (id_antes,) = banco.db["usuario_coordenacao_sas"]
    assert script.gravar_por_email(banco, email="ju@escola", nome=None, senha="senha-nova-1234") == 0
    ((id_depois, conta),) = banco.db["usuario_coordenacao_sas"].items()
    assert id_depois == id_antes and conta["nome"] == "Ju"
    assert verificar_senha("senha-nova-1234", conta["senha_hash"])


def test_script_liga_a_conta_do_ari_com_o_nome_de_la(script):
    banco = _banco_do_script()
    assert script.gravar_ligada(banco, ligar_a="LEO@colegio ", nome=None) == 0
    (conta,) = banco.db["usuario_coordenacao_sas"].values()
    assert (conta["nome"], conta["usuario_coordenacao_id"]) == ("Leo", "c-leo")
    assert "senha_hash" not in conta and "email" not in conta


@pytest.mark.parametrize(
    ("kw", "motivo"),
    [
        ({"email": "leo@colegio", "nome": "Leo", "senha": "senha-boa-1234"}, "e-mail do Ari de Sá"),
        ({"email": "ju@escola", "nome": None, "senha": "senha-boa-1234"}, "conta nova sem nome"),
        ({"email": "ju@escola", "nome": "Ju", "senha": "curta"}, "senha curta"),
        ({"email": "sem-arroba", "nome": "Ju", "senha": "senha-boa-1234"}, "não é e-mail"),
    ],
)
def test_script_recusa(script, kw, motivo):
    banco = _banco_do_script()
    assert script.gravar_por_email(banco, **kw) == 1, motivo
    assert banco.db["usuario_coordenacao_sas"] == {}


def test_script_recusa_ligar_a_quem_nao_e_do_ari(script):
    banco = _banco_do_script()
    assert script.gravar_ligada(banco, ligar_a="ninguem@lugar", nome=None) == 1
    assert banco.db["usuario_coordenacao_sas"] == {}


def test_script_desativa(script):
    banco = _banco_do_script()
    script.gravar_por_email(banco, email="ju@escola", nome="Ju", senha="senha-da-ju-12")
    assert script.gravar_por_email(banco, email="ju@escola", nome=None, senha=None, desativar=True) == 0
    (conta,) = banco.db["usuario_coordenacao_sas"].values()
    assert conta["ativo"] is False


def test_script_do_ari_recusa_email_da_coordenacao_sas(monkeypatch, tmp_path):
    """O login acha o Ari de Sá primeiro: a conta nova tomaria a porta da SAS."""
    from scripts import criar_coordenador

    monkeypatch.setenv("SAS_SAIDA_SENHA", str(tmp_path))
    banco = _banco_do_script()
    banco.db["usuario_coordenacao_sas"]["s-ju"] = {"id": "s-ju", "email": "ju@escola"}
    assert criar_coordenador._gravar(banco, "ju@escola", "Ju", "senha-boa-1234", False, None) == 1
    assert len(banco.db["usuario_coordenacao"]) == 1
