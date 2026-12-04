"""Senha da coordenação: a geração da sessão, a troca logada e o esqueci (docs/48).

Pela camada HTTP (TestClient) com o FakeCliente, porque o que mais importa aqui
mora ENTRE as peças: o token que a troca devolve tem que passar pelo guard que
a mesma troca acabou de apertar; o link do e-mail tem que abrir a ficha que a
tarefa de fundo gravou. Testar cada função por dentro passaria por cima disso.
"""

from __future__ import annotations

import re
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from jose import jwt

from app import nova_senha, sessoes_validas
from app.auth import ALGORITHM, criar_token, hash_senha, verificar_senha
from app.routes import administracao, conta, esqueci_senha
from tests.fake_postgrest import FakeCliente

SEGREDO = "s" * 40
SENHA_DA_EVA = "senha-antiga-da-eva"
SENHA_DO_LEO = "senha-antiga-do-leo"
SENHA_DA_JU = "senha-antiga-da-ju"
NOVA = "Uma senha nova e boa 2026"


class Remetente:
    """O SES falso: guarda o que sairia."""

    def __init__(self) -> None:
        self.enviados: list[dict] = []

    def email_configurado(self) -> bool:
        return True

    def enviar_email(self, **kw) -> None:
        self.enviados.append(kw)

    def para(self, destinatario: str) -> list[dict]:
        return [e for e in self.enviados if e["destinatario"] == destinatario]


def _ari(id_, email, nome, senha, papel="coordenador", ativo=True):
    return {"id": id_, "email": email, "nome": nome, "ativo": ativo, "papel": papel,
            "senha_hash": hash_senha(senha), "foto_perfil_storage": None,
            "geracao_da_sessao": None}


def _banco() -> FakeCliente:
    return FakeCliente({
        "usuario_coordenacao": {
            "c-eva": _ari("c-eva", "eva@colegio.com", "Eva", SENHA_DA_EVA),
            "c-leo": _ari("c-leo", "leo@colegio.com", "Leo", SENHA_DO_LEO, papel="administrador"),
            "c-off": _ari("c-off", "off@colegio.com", "Off", "senha-de-quem-saiu", ativo=False),
        },
        "usuario_coordenacao_sas": {
            "s-leo": {"id": "s-leo", "nome": "Leo", "ativo": True, "usuario_coordenacao_id": "c-leo",
                      "email": None, "senha_hash": None, "foto_perfil_storage": None,
                      "geracao_da_sessao": None},
            "s-ju": {"id": "s-ju", "nome": "Ju", "ativo": True, "usuario_coordenacao_id": None,
                     "email": "ju@icloud.com", "senha_hash": hash_senha(SENHA_DA_JU),
                     "foto_perfil_storage": None, "geracao_da_sessao": None},
            # Mesmo e-mail de uma conta do Ari de Sá DESATIVADA: o login não cai
            # para cá, e o esqueci também não pode cair (docs/48 §2).
            "s-off": {"id": "s-off", "nome": "Off SAS", "ativo": True, "usuario_coordenacao_id": None,
                      "email": "off@colegio.com", "senha_hash": hash_senha("outra-senha-qualquer"),
                      "foto_perfil_storage": None, "geracao_da_sessao": None},
        },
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
    yield
    get_settings.cache_clear()


@pytest.fixture
def banco(monkeypatch) -> FakeCliente:
    b = _banco()
    for modulo in (sessoes_validas, conta, esqueci_senha, administracao):
        monkeypatch.setattr(modulo, "get_supabase", lambda: b)
    monkeypatch.setattr(esqueci_senha, "criar_cliente_supabase", lambda: b)
    from app import auth

    monkeypatch.setattr(auth, "get_supabase", lambda: b)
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


def _sessao(tipo: str, sub: str, *, papel: str | None = None, geracao: str | None = None) -> str:
    claims = {"sub": sub, "tipo": tipo, "nome": sub}
    if papel:
        claims["papel"] = papel
    if geracao:
        claims[sessoes_validas.CLAIM] = geracao
    return criar_token(claims)


def _bearer(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _geracao(banco: FakeCliente, tabela: str, conta_id: str, valor: str | None) -> None:
    banco.db[tabela][conta_id]["geracao_da_sessao"] = valor
    sessoes_validas.esquecer_tudo()


def _eventos(banco: FakeCliente, acao: str) -> list[dict]:
    return [e for e in banco.db["evento_auditoria"].values() if e["acao"] == acao]


#: Uma rota qualquer da coordenação do Ari de Sá e uma da SAS, para provar o guard.
ROTA_DO_ARI = "/conta/senha"
ROTA_DO_SAS = "/conta/senha"


# ─── Fase 0 · a geração da sessão──────────────────────────────────────────────


def test_conta_sem_geracao_aceita_o_token_como_antes(api):
    assert api.get(ROTA_DO_ARI, headers=_bearer(_sessao("coordenador", "c-eva"))).status_code == 200


def test_token_de_geracao_velha_cai(api, banco):
    _geracao(banco, "usuario_coordenacao", "c-eva", "g2")
    resposta = api.get(ROTA_DO_ARI, headers=_bearer(_sessao("coordenador", "c-eva", geracao="g1")))
    assert resposta.status_code == 401
    assert resposta.json()["detail"] == sessoes_validas.MENSAGEM_SESSAO_ENCERRADA


def test_token_da_geracao_atual_vale(api, banco):
    _geracao(banco, "usuario_coordenacao", "c-eva", "g2")
    assert api.get(ROTA_DO_ARI, headers=_bearer(_sessao("coordenador", "c-eva", geracao="g2"))).status_code == 200


def test_token_sem_geracao_cai_quando_a_conta_passa_a_ter_uma(api, banco):
    # O token de antes do deploy da 0086 vale até a primeira troca de senha.
    sem_ger = _sessao("coordenador", "c-eva")
    assert api.get(ROTA_DO_ARI, headers=_bearer(sem_ger)).status_code == 200
    _geracao(banco, "usuario_coordenacao", "c-eva", "g1")
    assert api.get(ROTA_DO_ARI, headers=_bearer(sem_ger)).status_code == 401


def test_login_logo_depois_da_troca_nasce_na_geracao_nova(api, banco, monkeypatch):
    # O caso que a stack de verdade pegou na primeira versão (horário): tudo no
    # mesmo segundo — entrar, trocar, entrar de novo. Com geração não há empate.
    from app.routes import auth as rotas_auth

    monkeypatch.setattr(rotas_auth, "get_supabase", lambda: banco)
    rotas_auth._tentativas_por_chave.clear()

    def entrar(senha):
        return api.post("/auth/login", json={"tipo": "coordenador", "usuario": "eva@colegio.com",
                                             "senha": senha})

    outro_aparelho = entrar(SENHA_DA_EVA).json()["access_token"]
    este = entrar(SENHA_DA_EVA).json()["access_token"]
    r = api.post("/conta/senha", json={"senha_atual": SENHA_DA_EVA, "senha_nova": NOVA},
                 headers=_bearer(este))
    assert r.status_code == 200, r.text
    depois = entrar(NOVA).json()["access_token"]
    assert api.get(ROTA_DO_ARI, headers=_bearer(outro_aparelho)).status_code == 401
    assert api.get(ROTA_DO_ARI, headers=_bearer(r.json()["access_token"])).status_code == 200
    assert api.get(ROTA_DO_ARI, headers=_bearer(depois)).status_code == 200


def test_conta_desativada_cai_na_hora(api, banco):
    token = _sessao("coordenador", "c-eva")
    assert api.get(ROTA_DO_ARI, headers=_bearer(token)).status_code == 200
    banco.db["usuario_coordenacao"]["c-eva"]["ativo"] = False
    # Ainda no cache: a desativação pela tela o esvazia; aqui é à mão.
    sessoes_validas.esquecer_tudo()
    assert api.get(ROTA_DO_ARI, headers=_bearer(token)).status_code == 401


def test_desativar_pela_administracao_derruba_a_sessao(api, banco):
    token_da_eva = _sessao("coordenador", "c-eva")
    assert api.get(ROTA_DO_ARI, headers=_bearer(token_da_eva)).status_code == 200
    admin = _sessao("coordenador", "c-leo", papel="administrador")
    r = api.patch("/administracao/coordenadores/c-eva", json={"ativo": False}, headers=_bearer(admin))
    assert r.status_code == 200, r.text
    assert api.get(ROTA_DO_ARI, headers=_bearer(token_da_eva)).status_code == 401


def test_conta_que_sumiu_cai(api):
    assert api.get(ROTA_DO_ARI, headers=_bearer(_sessao("coordenador", "c-nao-existe"))).status_code == 401


def test_erro_de_leitura_e_503_e_nao_desloga(api, monkeypatch):
    class Explode:
        def table(self, _nome):
            raise RuntimeError("PostgREST fora")

    monkeypatch.setattr(sessoes_validas, "get_supabase", lambda: Explode())
    resposta = api.get(ROTA_DO_ARI, headers=_bearer(_sessao("coordenador", "c-eva")))
    assert resposta.status_code == 503


def test_o_cache_poupa_o_banco_ate_ser_esvaziado(api, banco, monkeypatch):
    leituras = []
    original = sessoes_validas._ler
    monkeypatch.setattr(sessoes_validas, "_ler", lambda *a: leituras.append(a) or original(*a))
    token = _sessao("coordenador", "c-eva")
    for _ in range(3):
        api.get(ROTA_DO_ARI, headers=_bearer(token))
    assert len(leituras) == 1
    sessoes_validas.esquecer_tudo()
    api.get(ROTA_DO_ARI, headers=_bearer(token))
    assert len(leituras) == 2


def test_sessao_de_aluno_nao_passa_pela_conferencia(monkeypatch):
    def nao_pode(*_a):
        raise AssertionError("aluno e cantina não têm geração")

    monkeypatch.setattr(sessoes_validas, "_ler", nao_pode)
    sessoes_validas.conferir({"tipo": "aluno", "sub": "a-1", "ger": "x"})
    sessoes_validas.conferir({"tipo": "cantina", "sub": "k-1", "ger": "x"})


def test_ficha_de_escolha_da_geracao_velha_nao_abre_sessao(banco):
    from fastapi import HTTPException

    from app.sessoes import escolher, ficha_de_escolha, lado

    ficha = ficha_de_escolha(
        [lado("coordenador", banco.db["usuario_coordenacao"]["c-leo"]),
         lado("coordenador_sas", banco.db["usuario_coordenacao_sas"]["s-leo"])],
        via="senha", nome="Leo", cliente=banco,
    )["escolha"]
    # A senha mudou nos 10 minutos entre a ficha e o clique.
    _geracao(banco, "usuario_coordenacao", "c-leo", "nova")
    _geracao(banco, "usuario_coordenacao_sas", "s-leo", "nova")
    for tipo in ("coordenador", "coordenador_sas"):
        with pytest.raises(HTTPException) as recusa:
            escolher(banco, ficha, tipo, ip=None)
        assert recusa.value.status_code == 401
    assert _eventos(banco, "login_falhou")[-1]["detalhe"]["motivo"] == "senha_trocada_na_escolha"


def test_ficha_de_escolha_da_geracao_atual_abre_sessao_na_mesma_geracao(banco):
    from app.sessoes import escolher, ficha_de_escolha, lado

    _geracao(banco, "usuario_coordenacao", "c-leo", "g7")
    _geracao(banco, "usuario_coordenacao_sas", "s-leo", "g7")
    ficha = ficha_de_escolha(
        [lado("coordenador", banco.db["usuario_coordenacao"]["c-leo"]),
         lado("coordenador_sas", banco.db["usuario_coordenacao_sas"]["s-leo"])],
        via="senha", nome="Leo", cliente=banco,
    )["escolha"]
    sessao = escolher(banco, ficha, "coordenador_sas", ip=None)
    conteudo = jwt.decode(sessao["access_token"], SEGREDO, algorithms=[ALGORITHM])
    assert conteudo[sessoes_validas.CLAIM] == "g7"


def test_nova_senha_do_administrador_desloga_a_pessoa_e_a_conta_sas_ligada(api, banco):
    do_leo_no_ari = _sessao("coordenador", "c-leo", papel="administrador")
    do_leo_no_sas = _sessao("coordenador_sas", "s-leo")
    da_eva = _sessao("coordenador", "c-eva")
    r = api.post("/administracao/coordenadores/c-leo/redefinir-senha",
                 json={"senha": NOVA}, headers=_bearer(da_eva))
    assert r.status_code == 403  # a Eva não é administradora
    outro_admin = _sessao("coordenador", "c-leo", papel="administrador")
    r = api.post("/administracao/coordenadores/c-leo/redefinir-senha",
                 json={"senha": NOVA}, headers=_bearer(outro_admin))
    assert r.status_code == 200, r.text
    assert api.get(ROTA_DO_ARI, headers=_bearer(do_leo_no_ari)).status_code == 401
    assert api.get(ROTA_DO_SAS, headers=_bearer(do_leo_no_sas)).status_code == 401
    assert banco.db["usuario_coordenacao_sas"]["s-leo"]["geracao_da_sessao"] == (
        banco.db["usuario_coordenacao"]["c-leo"]["geracao_da_sessao"])


# ─── Fase 1 · trocar a própria senha ────────────────────────────────────────


def test_ler_a_conta_da_senha(api):
    r = api.get("/conta/senha", headers=_bearer(_sessao("coordenador", "c-eva")))
    assert r.json() == {"email": "eva@colegio.com", "senhaDoAriDeSa": False}
    r = api.get("/conta/senha", headers=_bearer(_sessao("coordenador_sas", "s-ju")))
    assert r.json() == {"email": "ju@icloud.com", "senhaDoAriDeSa": False}
    # O Leonardo no lado SAS: a senha dele é a da conta do Ari de Sá.
    r = api.get("/conta/senha", headers=_bearer(_sessao("coordenador_sas", "s-leo")))
    assert r.json() == {"email": "leo@colegio.com", "senhaDoAriDeSa": True}


@pytest.mark.parametrize("tipo, sub", [("aluno", "a-1"), ("aluno_sas", "a-2"), ("cantina", "k-1")])
def test_quem_nao_tem_senha_de_coordenacao_leva_403(api, tipo, sub):
    claims = {"sub": sub, "tipo": tipo, "nome": "x", "aluno_id": sub, "cantina_id": "k"}
    r = api.post("/conta/senha", json={"senha_atual": "a", "senha_nova": NOVA},
                 headers=_bearer(criar_token(claims)))
    assert r.status_code == 403


def test_trocar_a_senha_mantem_quem_trocou_e_derruba_as_outras_sessoes(api, banco, remetente):
    neste_aparelho = _sessao("coordenador", "c-eva")
    no_outro = _sessao("coordenador", "c-eva")
    r = api.post("/conta/senha", json={"senha_atual": SENHA_DA_EVA, "senha_nova": NOVA},
                 headers=_bearer(neste_aparelho))
    assert r.status_code == 200, r.text
    novo = r.json()["access_token"]

    assert verificar_senha(NOVA, banco.db["usuario_coordenacao"]["c-eva"]["senha_hash"])
    assert api.get(ROTA_DO_ARI, headers=_bearer(novo)).status_code == 200
    assert api.get(ROTA_DO_ARI, headers=_bearer(no_outro)).status_code == 401

    # O token novo é a MESMA sessão: mesmos claims, mesmo exp (não ganha horas),
    # e a geração nova da conta.
    antes = jwt.decode(neste_aparelho, SEGREDO, algorithms=[ALGORITHM])
    depois = jwt.decode(novo, SEGREDO, algorithms=[ALGORITHM])
    ger = sessoes_validas.CLAIM
    assert {k: v for k, v in depois.items() if k != ger} == antes
    assert depois[ger] == banco.db["usuario_coordenacao"]["c-eva"]["geracao_da_sessao"]

    [aviso] = remetente.para("eva@colegio.com")
    assert "foi trocada" in aviso["assunto"]
    assert "Conexões de IA" in aviso["corpo"]
    assert _eventos(banco, "senha_trocada")


def test_o_leonardo_no_lado_sas_troca_a_senha_do_ari(api, banco, remetente):
    no_sas = _sessao("coordenador_sas", "s-leo")
    no_ari = _sessao("coordenador", "c-leo", papel="administrador")
    r = api.post("/conta/senha", json={"senha_atual": SENHA_DO_LEO, "senha_nova": NOVA},
                 headers=_bearer(no_sas))
    assert r.status_code == 200, r.text
    assert verificar_senha(NOVA, banco.db["usuario_coordenacao"]["c-leo"]["senha_hash"])
    # A sessão do Ari de Sá dele, em outro lugar, cai; a SAS que trocou continua.
    assert api.get(ROTA_DO_ARI, headers=_bearer(no_ari)).status_code == 401
    assert api.get(ROTA_DO_SAS, headers=_bearer(r.json()["access_token"])).status_code == 200
    assert remetente.para("leo@colegio.com")


def test_a_ju_troca_a_propria_senha_sem_mencao_a_ia(api, banco, remetente):
    r = api.post("/conta/senha", json={"senha_atual": SENHA_DA_JU, "senha_nova": NOVA},
                 headers=_bearer(_sessao("coordenador_sas", "s-ju")))
    assert r.status_code == 200, r.text
    assert verificar_senha(NOVA, banco.db["usuario_coordenacao_sas"]["s-ju"]["senha_hash"])
    [aviso] = remetente.para("ju@icloud.com")
    assert "Conexões de IA" not in aviso["corpo"]


def test_senha_atual_errada_e_400_e_nao_401(api, banco):
    r = api.post("/conta/senha", json={"senha_atual": "errada", "senha_nova": NOVA},
                 headers=_bearer(_sessao("coordenador", "c-eva")))
    assert r.status_code == 400
    assert r.json()["detail"] == "A senha atual não confere."
    assert _eventos(banco, "troca_de_senha_recusada")


@pytest.mark.parametrize("fraca, trecho", [
    ("curta", "12 caracteres"),
    ("aaaaaaaaaaaaab", "poucos caracteres"),
])
def test_senha_nova_fraca_diz_qual_regra_falhou(api, fraca, trecho):
    r = api.post("/conta/senha", json={"senha_atual": SENHA_DA_EVA, "senha_nova": fraca},
                 headers=_bearer(_sessao("coordenador", "c-eva")))
    assert r.status_code == 422
    assert trecho in r.json()["detail"]


def test_senha_nova_igual_a_atual_e_recusada(api):
    r = api.post("/conta/senha", json={"senha_atual": SENHA_DA_EVA, "senha_nova": SENHA_DA_EVA},
                 headers=_bearer(_sessao("coordenador", "c-eva")))
    assert r.status_code == 422


def test_a_troca_tem_o_limite_do_login(api):
    token = _sessao("coordenador", "c-eva")
    for _ in range(conta.TENTATIVAS_DA_TROCA):
        r = api.post("/conta/senha", json={"senha_atual": "chute", "senha_nova": NOVA},
                     headers=_bearer(token))
        assert r.status_code == 400
    r = api.post("/conta/senha", json={"senha_atual": SENHA_DA_EVA, "senha_nova": NOVA},
                 headers=_bearer(token))
    assert r.status_code == 429


# ─── Fase 2 · esqueci minha senha ───────────────────────────────────────────


def _link_e_codigo(email_enviado: dict) -> tuple[str, str]:
    ficha = re.search(r"/login/redefinir#ficha=([A-Za-z0-9_-]+)", email_enviado["corpo"]).group(1)
    codigo = re.search(r"\b(\d{3}) (\d{3})\b", email_enviado["corpo"])
    return ficha, codigo.group(1) + codigo.group(2)


def _pedir(api, email: str):
    return api.post("/auth/esqueci", json={"email": email})


def test_pedir_para_conta_que_existe_e_que_nao_existe_responde_igual(api, banco, remetente):
    existe, nao_existe = _pedir(api, "eva@colegio.com"), _pedir(api, "ninguem@colegio.com")
    assert existe.status_code == nao_existe.status_code == 202
    assert existe.json() == nao_existe.json() == {"enviado": True}
    assert len(remetente.enviados) == 1
    pedidos = _eventos(banco, "nova_senha_pedida")
    assert [p["detalhe"]["conta"] for p in pedidos] == [True, False]
    # O e-mail digitado não vai inteiro para a trilha.
    assert pedidos[1]["detalhe"]["email"] == "n***@colegio.com"


def test_o_email_tem_link_codigo_e_nada_de_fora(api, remetente):
    _pedir(api, "Eva@Colegio.com ")
    [enviado] = remetente.para("eva@colegio.com")
    ficha, codigo = _link_e_codigo(enviado)
    assert codigo not in enviado["assunto"]
    assert f"https://portalsas.online/login/redefinir#ficha={ficha}" in enviado["corpo_html"]
    # LGPD (CLAUDE.md, armadilha 7): nada que o leitor de e-mail busque fora.
    assert "<img" not in enviado["corpo_html"] and "src=" not in enviado["corpo_html"]
    assert "@import" not in enviado["corpo_html"] and "<link" not in enviado["corpo_html"]


def test_conta_desativada_nao_recebe_e_nao_cai_para_o_lado_sas(api, remetente):
    _pedir(api, "off@colegio.com")
    assert remetente.enviados == []


def test_pela_ficha_do_link(api, banco, remetente):
    _pedir(api, "eva@colegio.com")
    ficha, _ = _link_e_codigo(remetente.enviados[0])
    antes = _sessao("coordenador", "c-eva")

    # Conferir (o que a tela faz ao abrir, e o antivírus também) não gasta nada.
    for _ in range(3):
        r = api.post("/auth/esqueci/situacao", json={"ficha": ficha})
        assert r.json() == {"valida": True, "email": "eva@colegio.com"}

    r = api.post("/auth/redefinir", json={"ficha": ficha, "senha_nova": NOVA})
    assert r.status_code == 200, r.text
    assert verificar_senha(NOVA, banco.db["usuario_coordenacao"]["c-eva"]["senha_hash"])
    assert api.get(ROTA_DO_ARI, headers=_bearer(antes)).status_code == 401
    assert _eventos(banco, "senha_redefinida_por_email")[0]["detalhe"] == {"via": "link"}
    assert any("foi trocada" in e["assunto"] for e in remetente.para("eva@colegio.com"))

    # Uso único.
    assert api.post("/auth/esqueci/situacao", json={"ficha": ficha}).json()["valida"] is False
    r = api.post("/auth/redefinir", json={"ficha": ficha, "senha_nova": NOVA + "!"})
    assert r.status_code == 400


def test_senha_fraca_nao_gasta_o_link(api, remetente):
    _pedir(api, "eva@colegio.com")
    ficha, _ = _link_e_codigo(remetente.enviados[0])
    assert api.post("/auth/redefinir", json={"ficha": ficha, "senha_nova": "curta"}).status_code == 422
    assert api.post("/auth/redefinir", json={"ficha": ficha, "senha_nova": NOVA}).status_code == 200


def test_pelo_codigo_e_usar_um_cancela_o_outro(api, banco, remetente):
    _pedir(api, "ju@icloud.com")
    ficha, codigo = _link_e_codigo(remetente.enviados[0])
    r = api.post("/auth/redefinir", json={"email": "ju@icloud.com",
                                          "codigo": f"{codigo[:3]}-{codigo[3:]}", "senha_nova": NOVA})
    assert r.status_code == 200, r.text
    assert verificar_senha(NOVA, banco.db["usuario_coordenacao_sas"]["s-ju"]["senha_hash"])
    assert api.post("/auth/esqueci/situacao", json={"ficha": ficha}).json()["valida"] is False


def test_o_leonardo_pede_pelo_email_do_ari_e_derruba_os_dois_lados(api, banco, remetente):
    no_sas = _sessao("coordenador_sas", "s-leo")
    _pedir(api, "leo@colegio.com")
    _, codigo = _link_e_codigo(remetente.enviados[0])
    r = api.post("/auth/redefinir", json={"email": "leo@colegio.com", "codigo": codigo, "senha_nova": NOVA})
    assert r.status_code == 200, r.text
    assert verificar_senha(NOVA, banco.db["usuario_coordenacao"]["c-leo"]["senha_hash"])
    assert api.get(ROTA_DO_SAS, headers=_bearer(no_sas)).status_code == 401


def test_cinco_codigos_errados_matam_o_codigo_mas_nao_o_link(api, banco, remetente):
    _pedir(api, "eva@colegio.com")
    ficha, codigo = _link_e_codigo(remetente.enviados[0])
    errado = "000000" if codigo != "000000" else "111111"
    for _ in range(nova_senha.TENTATIVAS_POR_CODIGO):
        r = api.post("/auth/redefinir", json={"email": "eva@colegio.com", "codigo": errado, "senha_nova": NOVA})
        assert r.status_code == 400
    r = api.post("/auth/redefinir", json={"email": "eva@colegio.com", "codigo": codigo, "senha_nova": NOVA})
    assert r.status_code == 400
    assert len(_eventos(banco, "nova_senha_recusada")) == nova_senha.TENTATIVAS_POR_CODIGO + 1
    # Quem chuta o código não tira o link de quem tem a caixa.
    assert api.post("/auth/redefinir", json={"ficha": ficha, "senha_nova": NOVA}).status_code == 200


def test_senha_fraca_nao_gasta_tentativa_de_codigo(api, banco, remetente):
    _pedir(api, "eva@colegio.com")
    _, codigo = _link_e_codigo(remetente.enviados[0])
    for _ in range(nova_senha.TENTATIVAS_POR_CODIGO + 2):
        r = api.post("/auth/redefinir", json={"email": "eva@colegio.com", "codigo": codigo, "senha_nova": "curta"})
        assert r.status_code == 422
    r = api.post("/auth/redefinir", json={"email": "eva@colegio.com", "codigo": codigo, "senha_nova": NOVA})
    assert r.status_code == 200, r.text


def test_pedido_novo_cancela_o_anterior(api, remetente):
    _pedir(api, "eva@colegio.com")
    ficha_velha, codigo_velho = _link_e_codigo(remetente.enviados[0])
    _pedir(api, "eva@colegio.com")
    ficha_nova, codigo_novo = _link_e_codigo(remetente.enviados[1])
    assert api.post("/auth/esqueci/situacao", json={"ficha": ficha_velha}).json()["valida"] is False
    assert api.post("/auth/esqueci/situacao", json={"ficha": ficha_nova}).json()["valida"] is True
    if codigo_velho != codigo_novo:  # só bateria se o sorteio repetisse o código
        r = api.post("/auth/redefinir",
                     json={"email": "eva@colegio.com", "codigo": codigo_velho, "senha_nova": NOVA})
        assert r.status_code == 400


def test_pedido_vencido_nao_vale(api, banco, remetente):
    _pedir(api, "eva@colegio.com")
    ficha, codigo = _link_e_codigo(remetente.enviados[0])
    for pedido in banco.db["pedido_nova_senha"].values():
        pedido["expira_em"] = (datetime.now(UTC) - timedelta(seconds=1)).isoformat()
    assert api.post("/auth/esqueci/situacao", json={"ficha": ficha}).json()["valida"] is False
    assert api.post("/auth/redefinir", json={"ficha": ficha, "senha_nova": NOVA}).status_code == 400
    r = api.post("/auth/redefinir", json={"email": "eva@colegio.com", "codigo": codigo, "senha_nova": NOVA})
    assert r.status_code == 400


def test_ficha_inventada_e_codigo_de_outra_conta_nao_valem(api, remetente):
    assert api.post("/auth/esqueci/situacao", json={"ficha": "inventada"}).json() == {
        "valida": False, "email": None}
    _pedir(api, "eva@colegio.com")
    _, codigo_da_eva = _link_e_codigo(remetente.enviados[0])
    _pedir(api, "ju@icloud.com")
    r = api.post("/auth/redefinir", json={"email": "ju@icloud.com", "codigo": codigo_da_eva, "senha_nova": NOVA})
    # Só passa se, por acaso, os dois códigos sorteados forem iguais.
    _, codigo_da_ju = _link_e_codigo(remetente.enviados[1])
    assert r.status_code == (200 if codigo_da_ju == codigo_da_eva else 400)


def test_teto_por_email_responde_429_para_qualquer_email(api):
    for _ in range(esqueci_senha.PEDIDOS_POR_EMAIL_POR_DIA):
        assert _pedir(api, "ninguem@colegio.com").status_code == 202
    assert _pedir(api, "ninguem@colegio.com").status_code == 429


def test_o_pedido_nao_guarda_o_codigo_nem_a_ficha_em_claro(api, banco, remetente):
    _pedir(api, "eva@colegio.com")
    ficha, codigo = _link_e_codigo(remetente.enviados[0])
    [pedido] = banco.db["pedido_nova_senha"].values()
    assert ficha not in str(pedido) and codigo not in str(pedido)
    assert pedido["usuario_coordenacao_id"] == "c-eva" and pedido.get("usuario_coordenacao_sas_id") is None


def test_pedidos_velhos_saem_a_cada_pedido_novo(api, banco, remetente):
    velho = (datetime.now(UTC) - timedelta(days=nova_senha.DIAS_DE_GUARDA + 1)).isoformat()
    banco.db["pedido_nova_senha"]["antigo"] = {
        "id": "antigo", "usuario_coordenacao_id": "c-eva", "usuario_coordenacao_sas_id": None,
        "hash_ficha": "x", "hash_codigo": "y", "tentativas": 0, "criado_em": velho,
        "expira_em": velho, "usado_em": velho, "cancelado_em": None,
    }
    _pedir(api, "eva@colegio.com")
    assert "antigo" not in banco.db["pedido_nova_senha"]


# ─── As peças puras ─────────────────────────────────────────────────────────


def test_o_link_leva_a_ficha_depois_do_fragmento():
    assert nova_senha.link_do_pedido("https://portalsas.online/", "abc") == (
        "https://portalsas.online/login/redefinir#ficha=abc"
    )


def test_o_hash_do_codigo_prende_o_pedido():
    chave = nova_senha.chave_dos_codigos(SEGREDO)
    assert nova_senha.hash_do_codigo(chave, "p1", "123456") != nova_senha.hash_do_codigo(chave, "p2", "123456")


def test_o_aviso_diz_o_horario_de_fortaleza():
    quando = datetime(2026, 12, 4, 18, 32, tzinfo=UTC)
    _, corpo = nova_senha.mensagem_de_senha_trocada(quando, "https://portalsas.online",
                                                    com_conexoes_de_ia=False)
    assert "04/12/2026 às 15h32" in corpo


def test_producao_exige_url_do_site_https():
    from app.config import Settings
    from app.main import _validar_configuracao

    base = dict(app_env="production", jwt_secret_key="x" * 40, coordenador_senha="forte-o-bastante",
                scheduler_secret="s", cors_allow_origins="https://portalsas.online")
    _validar_configuracao(Settings(**base, url_do_site="https://portalsas.online"))
    for torta in ("http://portalsas.online", "https://localhost:8080"):
        with pytest.raises(RuntimeError, match="URL_DO_SITE"):
            _validar_configuracao(Settings(**base, url_do_site=torta))
