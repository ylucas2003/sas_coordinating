"""A aba Notas do aluno SAS — a leitura de `app/notas_sas.py` (docs/47 §13).

O que se tranca aqui é o que erraria calado na tela:

* a nota de OUTRO aluno aparecer;
* o simulado de antes de o aluno entrar virar "faltou" — sem linha, ele não
  aparece, e a tela diz "desde que entrou";
* o mês sem simulado da escola sumir, ou aparecer um mês que teve simulado;
* as matérias fora da ordem da prova, ou as de quem faltou vazarem.

Dados inventados — nenhum id ou nota daqui existe no banco.

Rodar:  cd api && ./.venv/bin/python -m pytest tests/test_notas_sas.py -q
"""

from __future__ import annotations

from typing import Any

from app.notas_sas import meses_sem_simulado, notas_do_aluno
from tests.fake_postgrest import FakeCliente


def _simulado(id_: str, numero: int, aplicado_de: str) -> dict[str, Any]:
    return {
        "id": id_,
        "ano": 2026,
        "numero": numero,
        "nome_na_plataforma": f"{numero}° Simulado",
        "versoes": 1,
        "aplicado_de": aplicado_de,
        "aplicado_ate": aplicado_de,
        "questoes": 48,
    }


SIMULADOS = [
    _simulado("s1", 1, "2026-04-09"),
    _simulado("s2", 2, "2026-05-13"),
    _simulado("s3", 3, "2026-06-11"),
    _simulado("s4", 4, "2026-09-03"),
    _simulado("s5", 5, "2026-10-22"),
]


def _resultado(simulado: str, aluno: str, nota: float | None) -> tuple[str, dict[str, Any]]:
    return f"{simulado}|{aluno}", {
        "simulado_id": simulado,
        "aluno_id": aluno,
        "situacao": "faltou" if nota is None else "fez",
        "nota": nota,
    }


def _materia(
    simulado: str, aluno: str, materia: str, acertos: int, nota: float
) -> tuple[str, dict]:
    return f"{simulado}|{aluno}|{materia}", {
        "simulado_id": simulado,
        "aluno_id": aluno,
        "materia": materia,
        "acertos": acertos,
        "questoes": 12,
        "nota": nota,
    }


def _quatro(
    simulado: str, aluno: str, acertos: tuple[int, int, int, int]
) -> list[tuple[str, dict]]:
    # Na ordem da PLANILHA (Física primeiro), de propósito: a leitura reordena.
    materias = ("Física", "Inglês", "Matemática", "Química")
    por_materia = dict(zip(("Matemática", "Física", "Química", "Inglês"), acertos, strict=True))
    return [
        _materia(simulado, aluno, m, por_materia[m], round(por_materia[m] / 12 * 10, 1))
        for m in materias
    ]


def _banco(resultados: list[tuple], materias: list[tuple]) -> FakeCliente:
    return FakeCliente(
        {
            "simulado_sas": {s["id"]: s for s in SIMULADOS},
            "resultado_simulado_sas": dict(resultados),
            "resultado_materia_simulado_sas": dict(materias),
        }
    )


def test_traz_so_os_simulados_do_aluno_com_fez_e_faltou():
    banco = _banco(
        [
            _resultado("s1", "a", 7.9),
            _resultado("s2", "a", None),
            _resultado("s1", "outro", 9.0),
        ],
        _quatro("s1", "a", (9, 8, 10, 11)) + _quatro("s1", "outro", (12, 12, 12, 12)),
    )

    notas = notas_do_aluno(banco, "a")

    assert [(s["numero"], s["situacao"], s["nota"]) for s in notas["simulados"]] == [
        (1, "fez", 7.9),
        (2, "faltou", None),
    ]
    primeiro = notas["simulados"][0]
    assert primeiro["mes"] == "2026-04"
    assert primeiro["acertos"] == 38
    assert primeiro["questoes"] == 48
    assert [m["materia"] for m in primeiro["materias"]] == [
        "Matemática",
        "Física",
        "Química",
        "Inglês",
    ]
    assert [m["acertos"] for m in primeiro["materias"]] == [9, 8, 10, 11]
    # Quem faltou não tem matéria nem acertos.
    assert notas["simulados"][1]["materias"] == []
    assert notas["simulados"][1]["acertos"] is None


def test_aluno_que_entrou_depois_nao_tem_os_simulados_de_antes():
    banco = _banco(
        [_resultado("s4", "novo", None), _resultado("s5", "novo", 2.1)],
        _quatro("s5", "novo", (2, 3, 2, 3)),
    )

    notas = notas_do_aluno(banco, "novo")

    assert [s["numero"] for s in notas["simulados"]] == [4, 5]
    assert notas["entrouDepois"] is True


def test_aluno_do_primeiro_simulado_nao_entrou_depois():
    banco = _banco([_resultado("s1", "a", None)], [])
    assert notas_do_aluno(banco, "a")["entrouDepois"] is False


def test_aluno_sem_simulado_nenhum_recebe_lista_vazia():
    notas = notas_do_aluno(_banco([], []), "ninguem")

    assert notas["simulados"] == []
    assert notas["entrouDepois"] is False
    # O calendário da escola vem mesmo assim: ele não é do aluno.
    assert [m["mes"] for m in notas["mesesSemSimulado"]] == ["2026-07", "2026-08"]


def test_meses_sem_simulado_sao_os_da_escola_com_o_motivo_conhecido():
    notas = notas_do_aluno(
        _banco([_resultado("s5", "a", 5.0)], _quatro("s5", "a", (6, 6, 6, 6))), "a"
    )

    assert notas["mesesSemSimulado"] == [
        {"mes": "2026-07", "motivo": "férias em julho"},
        {"mes": "2026-08", "motivo": None},
    ]


def test_meses_sem_simulado_atravessam_a_virada_do_ano():
    assert [m["mes"] for m in meses_sem_simulado({"2026-11", "2027-02"})] == ["2026-12", "2027-01"]
    assert meses_sem_simulado(set()) == []
    assert meses_sem_simulado({"2026-04"}) == []


def test_ordem_e_a_de_aplicacao_e_nao_a_do_banco():
    """O fake devolve na ordem de inserção; a leitura ordena pela data."""
    banco = _banco(
        [_resultado("s5", "a", 6.0), _resultado("s1", "a", 5.0)],
        _quatro("s5", "a", (7, 7, 7, 7)) + _quatro("s1", "a", (6, 6, 6, 6)),
    )
    assert [s["numero"] for s in notas_do_aluno(banco, "a")["simulados"]] == [1, 5]


def test_rota_pela_camada_http(monkeypatch):
    """A rota devolve o que o domínio monta, com o `aluno_id` do token."""
    from app.routes import notas_sas as rota

    banco = _banco([_resultado("s1", "a-sas", 7.9)], _quatro("s1", "a-sas", (9, 8, 10, 11)))
    monkeypatch.setattr(rota, "get_supabase", lambda: banco)

    resposta = rota.minhas_notas({"tipo": "aluno_sas", "sub": "a-sas", "aluno_id": "a-sas"})

    assert [s.numero for s in resposta.simulados] == [1]
    assert resposta.simulados[0].materias[0].materia == "Matemática"
    assert resposta.entrouDepois is False
