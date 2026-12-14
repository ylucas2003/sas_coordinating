"""A frequência e os simulados da coordenação SAS — `app/coordenacao_sas.py`
(docs/47 §14).

O que se tranca aqui é o que erraria calado na tela:

* aluno de outra turma, inativo ou do Ari de Sá entrar na conta da turma;
* aula que nenhum aluno da turma teve aparecer como coluna vazia da turma;
* "não foi chamado" virar falta — o aluno que entrou no curso depois, e o
  laboratório de redação de outro aluno;
* o tira-dúvidas entrar na conta da frequência (a regra é a da aba do aluno);
* a gravação assistida no SAS (docs/50) passar por cima do ao vivo, perder a
  data em que contou, ou a tela quebrar numa base sem a 0091;
* a média das duas turmas misturar aluno inativo, e a falta virar nota zero.

Dados inventados — nenhum nome, título ou id daqui existe no Canvas.

Rodar:  cd api && ./.venv/bin/python -m pytest tests/test_coordenacao_sas.py -q
"""

from __future__ import annotations

import copy
from typing import Any

import pytest

from app.auth import get_current_coordenador_sas
from app.capacidades import exigir_capacidade
from app.coordenacao_sas import frequencia_da_turma, simulados_da_turma
from tests.fake_postgrest import FakeCliente

COORD_SAS = {"tipo": "coordenador_sas", "sub": "c-sas", "nome": "Dora"}


def _aluno(id_: str, nome: str, turma: int | None, *, populacao: str = "sas", ativo: bool = True):
    return {"id": id_, "nome": nome, "populacao": populacao, "turma_sas": turma, "ativo": ativo}


def _aula(id_: str, dia: str, *, tipo: str = "aula", materia: str | None = "Física",
          encerrada: bool = True) -> dict[str, Any]:
    return {
        "id": id_, "titulo": f"Aula {id_}", "materia": materia, "tipo": tipo,
        "iniciada_em": f"{dia}T20:00:00+00:00",
        "encerrada_em": f"{dia}T21:30:00+00:00" if encerrada else None,
    }


def _presenca(aluno: str, turma: int, entrou: list[str], nao: list[str],
              gravacao: dict[str, str] | None = None) -> dict[str, Any]:
    """Uma linha da view da 0091 (a da 0089 com `gravacao_em`), como o Postgres
    a devolve."""
    return {"aluno_id": aluno, "turma_sas": turma, "entrou_em": entrou, "nao_entrou_em": nao,
            "gravacao_em": gravacao or {}}


ALUNOS = {
    "a1": _aluno("a1", "Zeca", 1),
    "a2": _aluno("a2", "Ana", 1),
    # Entrou no curso depois das duas primeiras aulas.
    "a3": _aluno("a3", "Bia", 1),
    "b1": _aluno("b1", "Caio", 2),
    "x1": _aluno("x1", "Inativo", 1, ativo=False),
    # Linha que a 0083 recusa — o filtro de população é a segunda camada.
    "x2": _aluno("x2", "Do Ari", 1, populacao="ari_de_sa"),
}


def _banco_de_aulas() -> FakeCliente:
    aulas = [
        _aula("au1", "2026-08-04"),
        _aula("au2", "2026-08-05", materia="Matemática"),
        _aula("td1", "2026-08-06", tipo="tira_duvidas", materia=None),
        _aula("au3", "2026-08-11"),
        # Laboratório de redação de um aluno só: os outros não foram chamados.
        _aula("lab", "2026-08-12", tipo="laboratorio_de_redacao", materia="Redação"),
        # Só a Turma 2 foi chamada: não é aula da Turma 1.
        _aula("t2", "2026-08-13"),
    ]
    return FakeCliente({
        # Cópia funda: um teste que desliga um aluno não pode desligá-lo nos outros.
        "aluno": copy.deepcopy(ALUNOS),
        "aula_ao_vivo_sas": {a["id"]: a for a in aulas},
        "v_presenca_aula_ao_vivo_sas_por_aluno": {
            "a1": _presenca("a1", 1, ["au1", "au3", "lab"], ["au2", "td1"]),
            "a2": _presenca("a2", 1, ["au2", "td1"], ["au1", "au3"]),
            "a3": _presenca("a3", 1, ["au3"], ["td1"]),
            "b1": _presenca("b1", 2, ["t2", "au1"], []),
            "x1": _presenca("x1", 1, ["au1"], []),
        },
    })


# ─── Frequência ──────────────────────────────────────────────────────────


def test_frequencia_traz_so_os_alunos_ativos_da_turma_em_ordem():
    resultado = frequencia_da_turma(_banco_de_aulas(), 1)
    assert [a["nome"] for a in resultado["alunos"]] == ["Ana", "Bia", "Zeca"]


def test_frequencia_traz_so_as_aulas_da_turma_em_ordem():
    """A aula só da Turma 2 não vira coluna da Turma 1, e a do aluno inativo
    também não traria nada que os ativos não tenham."""
    resultado = frequencia_da_turma(_banco_de_aulas(), 1)
    assert [a["titulo"] for a in resultado["aulas"]] == [
        "Aula au1", "Aula au2", "Aula td1", "Aula au3", "Aula lab",
    ]


def test_marcas_distinguem_entrou_faltou_e_nao_chamado():
    resultado = frequencia_da_turma(_banco_de_aulas(), 1)
    marcas = {a["nome"]: a["presencas"] for a in resultado["alunos"]}
    #                  au1 au2 td1 au3 lab
    assert marcas["Zeca"] == "10011"
    assert marcas["Ana"] == "0110-"
    # Entrou no curso depois: as duas primeiras aulas não são falta.
    assert marcas["Bia"] == "--01-"


def test_tira_duvidas_fica_fora_da_conta():
    """A mesma regra da aba Aulas do aluno (`entra_na_conta`)."""
    resultado = frequencia_da_turma(_banco_de_aulas(), 1)
    na_conta = {a["titulo"]: a["naConta"] for a in resultado["aulas"]}
    assert na_conta["Aula td1"] is False
    assert na_conta["Aula au1"] is True
    assert na_conta["Aula lab"] is True


def test_aula_em_andamento_fica_fora_da_conta():
    banco = _banco_de_aulas()
    banco.db["aula_ao_vivo_sas"]["au3"]["encerrada_em"] = None
    resultado = frequencia_da_turma(banco, 1)
    na_conta = {a["titulo"]: a["naConta"] for a in resultado["aulas"]}
    assert na_conta["Aula au3"] is False


def test_aluno_sem_presenca_nenhuma_tem_so_nao_chamado():
    banco = _banco_de_aulas()
    banco.db["aluno"]["a4"] = _aluno("a4", "Davi", 1)
    resultado = frequencia_da_turma(banco, 1)
    marcas = {a["nome"]: a["presencas"] for a in resultado["alunos"]}
    assert marcas["Davi"] == "-----"


def test_turma_sem_aluno_nao_tem_aula():
    banco = _banco_de_aulas()
    banco.db["aluno"]["b1"]["ativo"] = False
    resultado = frequencia_da_turma(banco, 2)
    assert resultado == {"aulas": [], "alunos": [], "gravacaoMedidaDesde": None}


# ─── A gravação assistida no SAS (docs/50) ───────────────────────────────


def test_gravacao_vira_a_marca_g_com_a_data_em_que_contou():
    banco = _banco_de_aulas()
    # A Ana não entrou na au1 e viu a gravação dela duas semanas depois.
    banco.db["v_presenca_aula_ao_vivo_sas_por_aluno"]["a2"] = _presenca(
        "a2", 1, ["au2", "td1"], ["au1", "au3"], {"au1": "2026-08-18T15:00:00+00:00"}
    )
    resultado = frequencia_da_turma(banco, 1)
    ana = next(a for a in resultado["alunos"] if a["nome"] == "Ana")
    zeca = next(a for a in resultado["alunos"] if a["nome"] == "Zeca")
    #                  au1 au2 td1 au3 lab
    assert ana["presencas"] == "g110-"
    assert ana["gravacoes"] == {"0": "2026-08-18T15:00:00+00:00"}
    assert zeca["gravacoes"] == {}


def test_ao_vivo_vence_a_gravacao_na_marca():
    """A view só põe em `gravacao_em` quem não entrou; se um dia vier as duas
    coisas, o ao vivo vence, como na aba do aluno."""
    banco = _banco_de_aulas()
    banco.db["v_presenca_aula_ao_vivo_sas_por_aluno"]["a1"]["gravacao_em"] = {"au1": "2026-08-18T15:00:00+00:00"}
    marcas = {a["nome"]: a["presencas"] for a in frequencia_da_turma(banco, 1)["alunos"]}
    assert marcas["Zeca"][0] == "1"


def test_gravacao_medida_desde_e_o_primeiro_envio_de_qualquer_aluno():
    banco = _banco_de_aulas()
    banco.db["progresso_gravacao_aula"] = {
        "b1|t2": {"aluno_id": "b1", "aula_id": "t2", "primeiro_envio_em": "2026-12-15T10:00:00+00:00"},
        "a2|au1": {"aluno_id": "a2", "aula_id": "au1", "primeiro_envio_em": "2026-12-14T20:00:00+00:00"},
    }
    assert frequencia_da_turma(banco, 1)["gravacaoMedidaDesde"] == "2026-12-14T20:00:00+00:00"


def test_base_sem_a_0091_mostra_so_o_ao_vivo_em_vez_de_quebrar():
    from postgrest.exceptions import APIError

    class SemA0091(FakeCliente):
        def table(self, nome: str):
            if nome == "progresso_gravacao_aula":
                raise APIError({"message": "relation does not exist", "code": "42P01"})
            tabela = super().table(nome)
            if nome != "v_presenca_aula_ao_vivo_sas_por_aluno":
                return tabela
            original = tabela.select

            def select(campos: str, *a: Any, **kw: Any):
                if "gravacao_em" in campos:
                    raise APIError({"message": "column gravacao_em does not exist", "code": "42703"})
                return original(campos, *a, **kw)

            tabela.select = select
            return tabela

    banco = _banco_de_aulas()
    resultado = frequencia_da_turma(SemA0091(banco.db), 1)
    marcas = {a["nome"]: a["presencas"] for a in resultado["alunos"]}
    assert marcas["Zeca"] == "10011"
    assert resultado["gravacaoMedidaDesde"] is None


# ─── Simulados ───────────────────────────────────────────────────────────


def _resultado(simulado: str, aluno: str, nota: float | None) -> dict[str, Any]:
    return {"simulado_id": simulado, "aluno_id": aluno,
            "situacao": "fez" if nota is not None else "faltou", "nota": nota}


def _materia(simulado: str, aluno: str, materia: str, acertos: int, nota: float) -> dict[str, Any]:
    return {"simulado_id": simulado, "aluno_id": aluno, "materia": materia,
            "acertos": acertos, "questoes": 12, "nota": nota}


def _banco_de_simulados() -> FakeCliente:
    simulados = {
        "s2": {"id": "s2", "ano": 2026, "numero": 2, "aplicado_de": "2026-05-07",
               "aplicado_ate": "2026-05-09", "questoes": 48},
        "s1": {"id": "s1", "ano": 2026, "numero": 1, "aplicado_de": "2026-04-02",
               "aplicado_ate": "2026-04-04", "questoes": 48},
    }
    resultados = [
        _resultado("s1", "a1", 6.0),
        _resultado("s1", "a2", None),
        _resultado("s1", "b1", 4.0),
        # Inativo e do Ari de Sá: fora da média das duas turmas.
        _resultado("s1", "x1", 10.0),
        _resultado("s1", "x2", 10.0),
        _resultado("s2", "a1", 5.0),
        _resultado("s2", "a2", 7.0),
        _resultado("s2", "a3", 3.0),
    ]
    materias = [
        _materia("s1", "a1", "Inglês", 9, 7.5),
        _materia("s1", "a1", "Matemática", 6, 5.0),
        _materia("s1", "a1", "Física", 5, 4.2),
        _materia("s1", "a1", "Química", 7, 5.8),
    ]
    return FakeCliente({
        # Cópia funda: um teste que desliga um aluno não pode desligá-lo nos outros.
        "aluno": copy.deepcopy(ALUNOS),
        "simulado_sas": simulados,
        "resultado_simulado_sas": {f"{r['simulado_id']}-{r['aluno_id']}": r for r in resultados},
        "resultado_materia_simulado_sas": {
            f"{m['simulado_id']}-{m['aluno_id']}-{m['materia']}": m for m in materias
        },
    })


def test_simulados_vem_em_ordem_de_aplicacao_com_a_media_das_duas_turmas():
    resultado = simulados_da_turma(_banco_de_simulados(), 1)
    assert [s["numero"] for s in resultado["simulados"]] == [1, 2]
    primeiro, segundo = resultado["simulados"]
    # 6,0 (Turma 1) e 4,0 (Turma 2); a falta não é zero, e inativo e Ari de Sá
    # ficam fora.
    assert primeiro["mediaDasDuasTurmas"] == pytest.approx(5.0)
    assert segundo["mediaDasDuasTurmas"] == pytest.approx(5.0)
    assert primeiro["aplicadoDe"] == "2026-04-02"


def test_resultados_sao_so_dos_alunos_da_turma():
    resultado = simulados_da_turma(_banco_de_simulados(), 1)
    assert [a["id"] for a in resultado["alunos"]] == ["a2", "a3", "a1"]  # ordem do nome
    por_aluno = {a["id"]: a["resultados"] for a in resultado["alunos"]}
    assert [r["numero"] for r in por_aluno["a1"]] == [1, 2]
    # Sem linha no 1º: não estava no programa, e não aparece como falta.
    assert [r["numero"] for r in por_aluno["a3"]] == [2]


def test_falta_nao_tem_nota_nem_materia_e_materias_vem_na_ordem_da_prova():
    resultado = simulados_da_turma(_banco_de_simulados(), 1)
    por_aluno = {a["id"]: a["resultados"] for a in resultado["alunos"]}
    falta = por_aluno["a2"][0]
    assert (falta["situacao"], falta["nota"], falta["materias"]) == ("faltou", None, [])
    fez = por_aluno["a1"][0]
    assert [m["materia"] for m in fez["materias"]] == ["Matemática", "Física", "Química", "Inglês"]


# ─── HTTP ────────────────────────────────────────────────────────────────


@pytest.fixture
def cliente_http(monkeypatch):
    from fastapi.testclient import TestClient

    from app.main import create_app
    from app.routes import coordenacao_sas

    banco = _banco_de_aulas()
    banco.db.update(_banco_de_simulados().db)
    monkeypatch.setattr(coordenacao_sas, "get_supabase", lambda: banco)
    app = create_app()
    app.dependency_overrides[get_current_coordenador_sas] = lambda: COORD_SAS
    app.dependency_overrides[exigir_capacidade("coordenacao.aulas")] = lambda: COORD_SAS
    app.dependency_overrides[exigir_capacidade("coordenacao.notas")] = lambda: COORD_SAS
    return TestClient(app)


def test_frequencia_pela_camada_http(cliente_http):
    resposta = cliente_http.get("/coordenacao-sas/frequencia?turma=1")
    assert resposta.status_code == 200, resposta.text
    corpo = resposta.json()
    assert [a["nome"] for a in corpo["alunos"]] == ["Ana", "Bia", "Zeca"]
    assert corpo["aulas"][0]["iniciadaEm"].startswith("2026-08-04")
    assert cliente_http.get("/coordenacao-sas/frequencia?turma=3").status_code == 422


def test_simulados_pela_camada_http(cliente_http):
    resposta = cliente_http.get("/coordenacao-sas/simulados?turma=1")
    assert resposta.status_code == 200, resposta.text
    assert [s["numero"] for s in resposta.json()["simulados"]] == [1, 2]


def test_as_rotas_novas_exigem_a_capacidade_e_o_guard_da_coordenacao_sas():
    from app.main import create_app

    guardas: dict[str, set] = {}
    for rota in create_app().routes:
        dependant = getattr(rota, "dependant", None)
        if dependant is None:
            continue

        def juntar(d, acc):
            for sub in d.dependencies:
                acc.add(sub.call)
                juntar(sub, acc)
            return acc

        guardas[rota.path] = juntar(dependant, set())

    assert exigir_capacidade("coordenacao.aulas") in guardas["/coordenacao-sas/frequencia"]
    assert exigir_capacidade("coordenacao.notas") in guardas["/coordenacao-sas/simulados"]
    for caminho in ("/coordenacao-sas/frequencia", "/coordenacao-sas/simulados"):
        assert get_current_coordenador_sas in guardas[caminho], caminho
