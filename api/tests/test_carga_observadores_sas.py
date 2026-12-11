"""Carga das escolas e dos observadores SAS (docs/47 §15).

O que estes testes guardam:

  * o que vai para o servidor (`--reduzir`) não leva nome de aluno;
  * as correções da planilha são REGRAS: a linha sem e-mail herda o da escola
    quando ela tem um só, `.comm` vira `.com`, dois e-mails numa célula são
    dois observadores, e `--adiar-escola` tira os observadores sem tirar a
    escola dos alunos;
  * linha que não casa com aluno é erro, com a posição e sem o nome;
  * `canvas_user_id` que não é de aluno SAS, ou e-mail que é da coordenação,
    PARA a carga inteira, sem escrita;
  * o observador que já existe mantém id e senha; o que sai é desligado e perde
    os vínculos; rodar duas vezes não muda nada na segunda;
  * a senha sorteada vai para o arquivo, nunca para o stdout.

Nenhum dado real: nomes, escolas, e-mails e ids inventados.
"""

from __future__ import annotations

import copy
import json

import pytest

from scripts import carregar_observadores_sas as carga
from tests.fake_postgrest import FakeCliente

CABECALHO = ("Estudante", "Escola", "Email")

LISTA = {"alunos": [
    {"canvas_user_id": "101", "nome": "Ana Teste", "turma": "Turma 1"},
    {"canvas_user_id": "102", "nome": "Bruno Teste", "turma": "Turma 2"},
    {"canvas_user_id": "103", "nome": "Célia Teste", "turma": "Turma 1"},
    {"canvas_user_id": "104", "nome": "Davi Teste", "turma": "Turma 2"},
    {"canvas_user_id": "105", "nome": "Eva Teste", "turma": "Turma 1"},
]}


def _planilha(*linhas: tuple) -> list[tuple]:
    return [CABECALHO, *linhas]


PLANILHA = _planilha(
    ("ANA TESTE", "Colégio Alfa", "foco@alfa.com"),
    ("Bruno  Teste", "Colégio Alfa", None),               # herda o único e-mail da Alfa
    ("Celia Teste", "Colégio Beta", "um@beta.com; dois@beta.com"),
    ("Davi Teste", "Colégio Gama", "gama@gama.comm"),     # o .comm de digitação
    ("Eva Teste", "Colégio Delta", "delta@delta.com"),
)


# ─── --reduzir ──────────────────────────────────────────────────────────────


def test_reduzir_casa_por_nome_e_aplica_as_regras():
    saida, contagens = carga.reduzir(PLANILHA, LISTA)
    assert saida["escolas"] == [
        {"nome": "Colégio Alfa", "alunos": ["101", "102"]},
        {"nome": "Colégio Beta", "alunos": ["103"]},
        {"nome": "Colégio Delta", "alunos": ["105"]},
        {"nome": "Colégio Gama", "alunos": ["104"]},
    ]
    assert saida["observadores"] == [
        {"email": "delta@delta.com", "alunos": ["105"]},
        {"email": "dois@beta.com", "alunos": ["103"]},
        {"email": "foco@alfa.com", "alunos": ["101", "102"]},
        {"email": "gama@gama.com", "alunos": ["104"]},
        {"email": "um@beta.com", "alunos": ["103"]},
    ]
    assert contagens["alunos_sem_observador"] == 0


def test_reduzir_nao_leva_nome_de_aluno():
    saida, _ = carga.reduzir(PLANILHA, LISTA)
    texto = json.dumps(saida, ensure_ascii=False).upper()
    for nome in ("ANA", "BRUNO", "CELIA", "CÉLIA", "DAVI", "EVA TESTE"):
        assert nome not in texto


def test_linha_vazia_em_escola_de_dois_emails_fica_sem_observador():
    planilha = _planilha(
        ("Ana Teste", "Colégio Beta", "um@beta.com"),
        ("Bruno Teste", "Colégio Beta", "dois@beta.com"),
        ("Celia Teste", "Colégio Beta", ""),
    )
    saida, contagens = carga.reduzir(planilha, LISTA)
    assert contagens["alunos_sem_observador"] == 1
    assert all("103" not in o["alunos"] for o in saida["observadores"])
    assert saida["escolas"] == [{"nome": "Colégio Beta", "alunos": ["101", "102", "103"]}]


def test_adiar_escola_tira_os_observadores_e_mantem_a_escola():
    saida, contagens = carga.reduzir(PLANILHA, LISTA, adiar=["colegio beta"])
    assert {o["email"] for o in saida["observadores"]} == {
        "foco@alfa.com", "gama@gama.com", "delta@delta.com",
    }
    assert {"nome": "Colégio Beta", "alunos": ["103"]} in saida["escolas"]
    assert contagens["alunos_de_escola_adiada"] == 1


def test_adiar_escola_que_nao_existe_e_erro():
    with pytest.raises(ValueError, match="não estão na planilha"):
        carga.reduzir(PLANILHA, LISTA, adiar=["Colégio Inexistente"])


def test_linha_sem_aluno_na_lista_e_erro_com_a_posicao_e_sem_o_nome():
    planilha = _planilha(("Ana Teste", "Colégio Alfa", "a@alfa.com"),
                         ("Zuleica Fora", "Colégio Alfa", "a@alfa.com"))
    with pytest.raises(ValueError) as erro:
        carga.reduzir(planilha, LISTA)
    assert "linha 3" in str(erro.value)
    assert "Zuleica" not in str(erro.value)


def test_aluno_em_duas_linhas_e_email_invalido_sao_erro():
    with pytest.raises(ValueError, match="mais de uma linha"):
        carga.reduzir(_planilha(("Ana Teste", "A", "a@a.com"), ("ana teste", "B", "b@b.com")), LISTA)
    with pytest.raises(ValueError, match="e-mail inválido"):
        carga.reduzir(_planilha(("Ana Teste", "A", "nao-e-email"),), LISTA)


def test_cabecalho_e_lido_pelo_nome_e_nao_pela_posicao():
    planilha = [("Email", "Estudante", "Obs", "Escola"), ("a@alfa.com", "Ana Teste", "x", "Colégio Alfa")]
    saida, _ = carga.reduzir(planilha, LISTA)
    assert saida["escolas"] == [{"nome": "Colégio Alfa", "alunos": ["101"]}]
    with pytest.raises(ValueError, match="cabeçalho"):
        carga.reduzir([("Nome", "Escola", "Email"), ("Ana Teste", "A", "a@a.com")], LISTA)


# ─── --entrada ──────────────────────────────────────────────────────────────


def _entrada() -> dict:
    return carga.reduzir(PLANILHA, LISTA)[0]


def test_entrada_vazia_e_recusada():
    for ruim in ({}, {"escolas": [], "observadores": []},
                 {"escolas": [{"nome": "A", "alunos": ["1"]}], "observadores": []}):
        with pytest.raises(ValueError):
            carga.ler_entrada(ruim)


def test_aluno_em_duas_escolas_e_observador_de_aluno_sem_escola_sao_recusados():
    with pytest.raises(ValueError, match="outra escola"):
        carga.ler_entrada({"escolas": [{"nome": "A", "alunos": ["1"]}, {"nome": "B", "alunos": ["1"]}],
                           "observadores": [{"email": "a@a.com", "alunos": ["1"]}]})
    with pytest.raises(ValueError, match="escola nenhuma"):
        carga.ler_entrada({"escolas": [{"nome": "A", "alunos": ["1"]}],
                           "observadores": [{"email": "a@a.com", "alunos": ["2"]}]})


def _aluno(canvas: str, *, populacao: str = "sas") -> dict:
    return {"id": f"a-{canvas}", "canvas_user_id": canvas, "populacao": populacao,
            "escola_sas_id": None, "ativo": True}


def _banco() -> FakeCliente:
    alunos = {f"a-{c}": _aluno(c) for c in ("101", "102", "103", "104", "105", "199")}
    return FakeCliente({
        "aluno": alunos,
        "escola_sas": {},
        "usuario_observador_sas": {},
        "observador_sas_aluno": {},
        "usuario_coordenacao": {"c1": {"id": "c1", "email": "coord@colegio.com"}},
        "usuario_coordenacao_sas": {"s1": {"id": "s1", "email": None}},
    })


@pytest.fixture
def senhas(tmp_path):
    return tmp_path / "senhas.csv"


def test_carga_grava_escolas_alunos_observadores_e_vinculos(senhas, capsys):
    banco = _banco()
    assert carga.carregar(banco, _entrada(), aplicar=True, destino_das_senhas=senhas) == 0

    escolas = {e["nome"]: e["id"] for e in banco.db["escola_sas"].values()}
    assert set(escolas) == {"Colégio Alfa", "Colégio Beta", "Colégio Delta", "Colégio Gama"}
    alunos = banco.db["aluno"]
    assert alunos["a-101"]["escola_sas_id"] == alunos["a-102"]["escola_sas_id"] == escolas["Colégio Alfa"]
    # Aluno SAS fora da planilha: sem escola.
    assert alunos["a-199"]["escola_sas_id"] is None

    observadores = {o["email"]: o for o in banco.db["usuario_observador_sas"].values()}
    assert len(observadores) == 5
    assert all(o["ativo"] and o["senha_hash"].startswith("pbkdf2") for o in observadores.values())
    vinculos = {(v["observador_id"], v["aluno_id"]) for v in banco.db["observador_sas_aluno"].values()}
    assert (observadores["foco@alfa.com"]["id"], "a-102") in vinculos
    assert (observadores["um@beta.com"]["id"], "a-103") in vinculos
    assert (observadores["dois@beta.com"]["id"], "a-103") in vinculos
    assert len(vinculos) == 6

    linhas = senhas.read_text(encoding="utf-8").splitlines()
    assert linhas[0] == "email;senha;escolas"
    assert len(linhas) == 6
    _email, senha, escolas_dele = linhas[1].split(";")
    assert len(senha) >= 16 and escolas_dele
    # A senha não sai no stdout, nem o e-mail.
    saida = capsys.readouterr().out
    assert senha not in saida and "@" not in saida


def test_rodar_duas_vezes_nao_muda_nada_na_segunda(senhas, tmp_path):
    banco = _banco()
    carga.carregar(banco, _entrada(), aplicar=True, destino_das_senhas=senhas)
    antes = copy.deepcopy(banco.db)
    segundo = tmp_path / "segundo.csv"
    plano = carga.planejar(carga.ler_entrada(_entrada()), carga.ler_banco(banco, carga.ler_entrada(_entrada())))
    assert not (plano.escolas_novas or plano.escola_dos_alunos or plano.observadores_novos
                or plano.reativar or plano.desativar or plano.vinculos_novos or plano.vinculos_removidos)
    carga.carregar(banco, _entrada(), aplicar=True, destino_das_senhas=segundo)
    assert banco.db["usuario_observador_sas"] == antes["usuario_observador_sas"]
    assert banco.db["observador_sas_aluno"] == antes["observador_sas_aluno"]
    assert not segundo.exists()


def test_observador_que_sai_e_desligado_e_perde_os_vinculos_e_quem_fica_mantem_id_e_senha(senhas):
    banco = _banco()
    carga.carregar(banco, _entrada(), aplicar=True, destino_das_senhas=senhas)
    foco = next(o for o in banco.db["usuario_observador_sas"].values() if o["email"] == "foco@alfa.com")
    delta = next(o for o in banco.db["usuario_observador_sas"].values() if o["email"] == "delta@delta.com")
    id_do_foco, senha_do_foco = foco["id"], foco["senha_hash"]

    entrada = _entrada()
    entrada["observadores"] = [o for o in entrada["observadores"] if o["email"] != "delta@delta.com"]
    carga.carregar(banco, entrada, aplicar=True, destino_das_senhas=senhas)

    assert banco.db["usuario_observador_sas"][delta["id"]]["ativo"] is False
    assert all(v["observador_id"] != delta["id"] for v in banco.db["observador_sas_aluno"].values())
    assert banco.db["usuario_observador_sas"][id_do_foco]["senha_hash"] == senha_do_foco

    # E volta: reativado, com o mesmo id, sem senha nova.
    carga.carregar(banco, _entrada(), aplicar=True, destino_das_senhas=senhas)
    assert banco.db["usuario_observador_sas"][delta["id"]]["ativo"] is True


def test_canvas_que_nao_e_aluno_sas_para_tudo_sem_escrita(senhas, capsys):
    banco = _banco()
    banco.db["aluno"]["a-104"]["populacao"] = "ari_de_sa"
    antes = copy.deepcopy(banco.db)
    assert carga.carregar(banco, _entrada(), aplicar=True, destino_das_senhas=senhas) == 2
    assert banco.db == antes
    assert "104" in capsys.readouterr().err


def test_email_da_coordenacao_para_tudo_sem_escrita(senhas, capsys):
    banco = _banco()
    entrada = _entrada()
    entrada["observadores"].append({"email": "COORD@colegio.com", "alunos": ["101"]})
    antes = copy.deepcopy(banco.db)
    assert carga.carregar(banco, entrada, aplicar=True, destino_das_senhas=senhas) == 2
    assert banco.db == antes
    erro = capsys.readouterr().err
    assert "coord@colegio.com" not in erro and "co***@colegio.com" in erro


def test_ensaio_nao_grava(senhas):
    banco = _banco()
    antes = copy.deepcopy(banco.db)
    assert carga.carregar(banco, _entrada(), aplicar=False, destino_das_senhas=senhas) == 0
    assert banco.db == antes
    assert not senhas.exists()


def test_escola_com_outra_caixa_e_a_mesma_e_aluno_que_muda_de_escola_muda(senhas):
    banco = _banco()
    banco.db["escola_sas"]["e-velha"] = {"id": "e-velha", "nome": "COLÉGIO ALFA"}
    banco.db["aluno"]["a-103"]["escola_sas_id"] = "e-velha"
    carga.carregar(banco, _entrada(), aplicar=True, destino_das_senhas=senhas)
    assert banco.db["escola_sas"]["e-velha"]["nome"] == "Colégio Alfa"
    assert len([e for e in banco.db["escola_sas"].values() if e["nome"] == "Colégio Alfa"]) == 1
    assert banco.db["aluno"]["a-101"]["escola_sas_id"] == "e-velha"
    assert banco.db["aluno"]["a-103"]["escola_sas_id"] != "e-velha"
