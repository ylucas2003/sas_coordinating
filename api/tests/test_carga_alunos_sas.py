"""Carga dos alunos SAS e conta da coordenação SAS (docs/47 §8.8).

O que estes testes guardam:

  * a lista é validada inteira antes do banco, e lista vazia é recusada — com
    ela, todo aluno SAS seria desativado;
  * o que vai para o servidor (`--reduzir`) não leva CPF, e-mail nem login;
  * a matrícula do aluno SAS não é o SIS id (o CPF);
  * `canvas_user_id` de aluno do Ari de Sá PARA a carga inteira, sem escrita;
  * rodar duas vezes não muda nada na segunda;
  * desativar só alcança aluno SAS;
  * um e-mail de coordenação pertence a um lado só.

Nenhum dado real: nomes e ids inventados.
"""

from __future__ import annotations

import copy

import pytest
from postgrest.exceptions import APIError

from scripts import carregar_alunos_sas as carga
from scripts import criar_coordenador
from tests.fake_postgrest import FakeCliente


def _lista(*alunos: tuple[str, str, str]) -> dict:
    return {"alunos": [{"canvas_user_id": c, "nome": n, "turma": t} for c, n, t in alunos]}


LISTA = _lista(("101", "Ana Teste", "Turma 1"), ("102", "Bruno Teste", "Turma 2"))


def _aluno_ari(canvas_user_id: str) -> dict:
    return {
        "id": f"ari-{canvas_user_id}", "matricula": "12345678", "nome": "Aluno Ari",
        "canvas_user_id": canvas_user_id, "populacao": "ari_de_sa", "turma_sas": None,
        "ativo": True,
    }


# ─── A lista ────────────────────────────────────────────────────────────────


def test_le_a_exportacao_de_acessos_como_esta_e_so_tres_campos():
    exportacao = {
        "gerado_em": "2026-12-03T18:47:50+00:00",
        "coordenacao": [{"nome": "Coord Teste", "canvas_user_id": 9}],
        "alunos": [{
            "nome": "Ana Teste", "nome_no_canvas": "ANA TESTE", "papel": "aluno",
            "turma": "Turma 1", "canvas_user_id": 101, "sis_user_id": "00000000000",
            "email": "escola@exemplo.com", "logins": [{"login": "00000000000"}],
        }],
    }
    assert carga.ler_lista(exportacao) == [carga.AlunoDaLista("101", "Ana Teste", 1)]


def test_reduzir_nao_leva_cpf_email_nem_login():
    exportacao = {"alunos": [{
        "nome": " Ana   Teste ", "turma": "Turma 2", "canvas_user_id": 101,
        "sis_user_id": "00000000000", "email": "escola@exemplo.com",
        "logins": [{"login": "00000000000"}],
    }]}
    reduzida = carga.reduzir(exportacao)
    assert reduzida == {"alunos": [{"canvas_user_id": "101", "nome": "Ana Teste", "turma": "Turma 2"}]}
    assert "00000000000" not in repr(reduzida)
    # E o que sai do --reduzir é entrada válida do --entrada.
    assert carga.ler_lista(reduzida) == [carga.AlunoDaLista("101", "Ana Teste", 2)]


@pytest.mark.parametrize(
    ("dados", "trecho"),
    [
        ({}, "vazia"),
        ({"alunos": []}, "vazia"),
        (_lista(("abc", "Ana", "Turma 1")), "não numérico"),
        (_lista(("101", "Ana", "Turma 1"), ("101", "Bia", "Turma 2")), "repetido"),
        (_lista(("101", "   ", "Turma 1")), "sem nome"),
        (_lista(("101", "Ana", "Turma 3")), "turma desconhecida"),
    ],
)
def test_lista_invalida_e_recusada_inteira(dados, trecho):
    with pytest.raises(ValueError, match=trecho):
        carga.ler_lista(dados)


def test_erro_da_lista_nao_mostra_nome():
    with pytest.raises(ValueError) as erro:
        carga.ler_lista(_lista(("101", "Nome Que Nao Pode Vazar", "Turma 9")))
    assert "Nome Que Nao Pode Vazar" not in str(erro.value)


@pytest.mark.parametrize("turma", ["Turma 1", 1, "1"])
def test_turma_aceita_rotulo_e_numero(turma):
    assert carga.ler_lista(_lista(("101", "Ana", turma)))[0].turma == 1


# ─── A carga contra o banco ─────────────────────────────────────────────────


def test_ensaio_nao_escreve(capsys):
    db: dict = {"aluno": {}}
    assert carga.carregar(FakeCliente(db), LISTA, aplicar=False) == 0
    assert db["aluno"] == {}
    assert "novos:       2" in capsys.readouterr().out


def test_aplicar_cria_alunos_sas_com_matricula_que_nao_e_o_sis_id():
    db: dict = {"aluno": {}}
    assert carga.carregar(FakeCliente(db), LISTA, aplicar=True) == 0
    linhas = sorted(db["aluno"].values(), key=lambda linha: linha["canvas_user_id"])
    assert [(l["nome"], l["turma_sas"], l["populacao"], l["ativo"]) for l in linhas] == [
        ("Ana Teste", 1, "sas", True),
        ("Bruno Teste", 2, "sas", True),
    ]
    assert [l["matricula"] for l in linhas] == ["sas-canvas-101", "sas-canvas-102"]


def test_rodar_de_novo_nao_muda_nada(capsys):
    db: dict = {"aluno": {}}
    carga.carregar(FakeCliente(db), LISTA, aplicar=True)
    antes = copy.deepcopy(db)
    capsys.readouterr()
    assert carga.carregar(FakeCliente(db), LISTA, aplicar=True) == 0
    assert db == antes
    saida = capsys.readouterr().out
    assert "novos:       0" in saida
    assert "inalterados: 2" in saida


def test_a_planilha_vence_nome_turma_e_reativa():
    db: dict = {"aluno": {}}
    carga.carregar(FakeCliente(db), LISTA, aplicar=True)
    ana = next(l for l in db["aluno"].values() if l["canvas_user_id"] == "101")
    ana["ativo"] = False
    ana["nome"] = "Nome Antigo"
    nova = _lista(("101", "Ana Teste", "Turma 2"), ("102", "Bruno Teste", "Turma 2"))
    assert carga.carregar(FakeCliente(db), nova, aplicar=True) == 0
    assert (ana["nome"], ana["turma_sas"], ana["ativo"]) == ("Ana Teste", 2, True)
    assert len(db["aluno"]) == 2


def test_quem_sai_da_lista_e_desativado_e_aluno_do_ari_nao_e_tocado():
    db: dict = {"aluno": {"ari-900": _aluno_ari("900")}}
    carga.carregar(FakeCliente(db), LISTA, aplicar=True)
    assert carga.carregar(FakeCliente(db), _lista(("101", "Ana Teste", "Turma 1")), aplicar=True) == 0
    por_canvas = {l["canvas_user_id"]: l for l in db["aluno"].values()}
    assert por_canvas["101"]["ativo"] is True
    assert por_canvas["102"]["ativo"] is False
    # A linha fica: desativar não apaga.
    assert por_canvas["102"]["populacao"] == "sas"
    assert db["aluno"]["ari-900"] == _aluno_ari("900")


def test_canvas_user_id_de_aluno_do_ari_para_tudo_sem_escrever(capsys):
    db: dict = {"aluno": {"ari-102": _aluno_ari("102")}}
    assert carga.carregar(FakeCliente(db), LISTA, aplicar=True) == 2
    assert list(db["aluno"]) == ["ari-102"]  # nem o 101, que não tinha conflito
    assert db["aluno"]["ari-102"]["populacao"] == "ari_de_sa"
    assert "102" in capsys.readouterr().err


def test_canvas_user_id_em_duas_linhas_tambem_para():
    sas = {"canvas_user_id": "101", "populacao": "sas", "turma_sas": 1, "ativo": True, "nome": "Ana"}
    plano = carga.planejar(
        carga.ler_lista(LISTA),
        [{**sas, "id": "a"}, {**sas, "id": "b"}],
        [],
    )
    assert plano.conflitos == ["101"]


def test_linha_sem_populacao_conta_como_ari_de_sa():
    """Base sem a 0083 não tem a coluna: todo aluno é do Ari de Sá."""
    plano = carga.planejar(
        carga.ler_lista(LISTA),
        [{"id": "x", "canvas_user_id": "101", "nome": "Ana", "ativo": True}],
        [],
    )
    assert plano.conflitos == ["101"]


def test_saida_da_carga_nao_mostra_nome(capsys):
    carga.carregar(FakeCliente({"aluno": {}}), LISTA, aplicar=True)
    saida = capsys.readouterr()
    assert "Ana Teste" not in saida.out + saida.err


# ─── Conta da coordenação SAS ───────────────────────────────────────────────


@pytest.fixture
def saida_da_senha(tmp_path, monkeypatch):
    monkeypatch.setenv("SAS_SAIDA_SENHA", str(tmp_path))
    return tmp_path


def test_sas_cria_conta_na_tabela_sas_sem_papel(saida_da_senha):
    db: dict = {"usuario_coordenacao": {}, "usuario_coordenacao_sas": {}}
    assert criar_coordenador._gravar(
        FakeCliente(db), " Coord@Escola.com ", "Coord Teste", None, False, None,
        criar_coordenador.TABELA_SAS,
    ) == 0
    assert db["usuario_coordenacao"] == {}
    (conta,) = db["usuario_coordenacao_sas"].values()
    assert conta["email"] == "coord@escola.com"
    assert "papel" not in conta
    assert (saida_da_senha / "senha-coord-sas-coord.txt").exists()


def test_sas_recusa_email_que_ja_e_do_ari(saida_da_senha):
    db: dict = {
        "usuario_coordenacao": {"u1": {"id": "u1", "email": "coord@escola.com", "nome": "X"}},
        "usuario_coordenacao_sas": {},
    }
    assert criar_coordenador._gravar(
        FakeCliente(db), "coord@escola.com", "Coord", None, False, None,
        criar_coordenador.TABELA_SAS,
    ) == 1
    assert db["usuario_coordenacao_sas"] == {}


def test_ari_recusa_email_que_ja_e_da_sas(saida_da_senha):
    db: dict = {
        "usuario_coordenacao": {},
        "usuario_coordenacao_sas": {"s1": {"id": "s1", "email": "coord@escola.com", "nome": "X"}},
    }
    assert criar_coordenador._gravar(
        FakeCliente(db), "coord@escola.com", "Coord", None, False, None
    ) == 1
    assert db["usuario_coordenacao"] == {}


class _SemTabelaSas(FakeCliente):
    def table(self, nome):
        if nome == "usuario_coordenacao_sas":
            raise APIError({"code": "PGRST205", "message": "relation does not exist"})
        return super().table(nome)


def test_ari_cria_conta_mesmo_sem_a_tabela_sas(saida_da_senha):
    db: dict = {"usuario_coordenacao": {}}
    assert criar_coordenador._gravar(
        _SemTabelaSas(db), "coord@escola.com", "Coord", None, False, None
    ) == 0
    (conta,) = db["usuario_coordenacao"].values()
    assert conta["papel"] == "coordenador"


def test_sas_lista_mascarando_o_email(capsys):
    db: dict = {"usuario_coordenacao_sas": {"s1": {
        "id": "s1", "email": "coord@escola.com", "nome": "Coord", "ativo": True,
    }}}
    assert criar_coordenador._listar(FakeCliente(db), criar_coordenador.TABELA_SAS) == 0
    assert "co***@escola.com" in capsys.readouterr().out


# ─── O sync do Ari de Sá não busca e-mail de aluno SAS ──────────────────────


class _CanvasQueAnota:
    def __init__(self):
        self.canais_pedidos: list[str] = []

    async def listar_usuarios_do_curso(self, course_id):
        return []

    async def listar_canais_de_comunicacao(self, canvas_user_id):
        self.canais_pedidos.append(canvas_user_id)
        return [{"type": "email", "workflow_state": "active", "address": f"x{canvas_user_id}@exemplo.com"}]


def test_sync_nao_preenche_email_de_aluno_sas():
    import asyncio

    from app.canvas_sync.sincronizar import ResumoSincronizacao, _preencher_emails_incremental

    base = {"email": None, "ativo": True, "email_verificado_em": None}
    db: dict = {"aluno": {
        "ari": {**base, "id": "ari", "canvas_user_id": "900", "populacao": "ari_de_sa"},
        "sas": {**base, "id": "sas", "canvas_user_id": "101", "populacao": "sas"},
    }}
    canvas = _CanvasQueAnota()
    asyncio.run(_preencher_emails_incremental(
        cliente=FakeCliente(db), canvas=canvas, course_id="577", resumo=ResumoSincronizacao(),
    ))
    assert canvas.canais_pedidos == ["900"]
    assert db["aluno"]["ari"]["email"] == "x900@exemplo.com"
    assert db["aluno"]["sas"]["email"] is None
    assert db["aluno"]["sas"]["email_verificado_em"] is None
