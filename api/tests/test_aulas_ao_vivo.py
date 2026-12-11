"""A aba Aulas do aluno SAS — a leitura de `app/aulas_ao_vivo.py` (docs/47 §12).

O que se tranca aqui é o que erraria calado na tela:

* a aula de OUTRO aluno (o laboratório individual, com o nome dele no título)
  aparecer para quem não foi chamado;
* o tira-dúvidas entrar na conta da presença, que o desenho de 08/12 tirou;
* a conta do mês misturar meses, ou pôr a aula da noite do dia 30 no mês
  seguinte por ler o UTC do banco;
* a gravação não casar quando o professor gravou na sala que a carga juntou à
  principal;
* o vídeo que ainda não está no canal virar link.

Dados inventados — nenhum nome, título ou id daqui existe no Canvas.

Rodar:  cd api && ./.venv/bin/python -m pytest tests/test_aulas_ao_vivo.py -q
"""

from __future__ import annotations

from typing import Any

from app.aulas_ao_vivo import aulas_do_aluno, mes_da_escola, resumir_presenca
from tests.fake_postgrest import FakeCliente


def _aula(
    id_: str,
    conferencia: str,
    *,
    materia: str | None = "Matemática",
    tipo: str = "aula",
    inicio: str = "2026-11-09T20:30:00+00:00",
    curso: str = "691",
    juntadas: list[str] | None = None,
    titulo: str = "Aula de teste",
) -> dict[str, Any]:
    return {
        "id": id_,
        "canvas_conferencia_id": conferencia,
        "salas_juntadas": juntadas or [],
        "canvas_curso_id": curso,
        "titulo": titulo,
        "materia": materia,
        "tipo": tipo,
        "para_quem": "as_duas_turmas",
        "iniciada_em": inicio,
        "encerrada_em": inicio.replace("T20:30", "T22:00"),
        "entraram_de_fora": 0,
    }


def _presenca(aula_id: str, aluno_id: str, entrou: bool) -> tuple[str, dict[str, Any]]:
    return f"{aula_id}|{aluno_id}", {"aula_id": aula_id, "aluno_id": aluno_id, "entrou": entrou}


def _banco(aulas: list[dict], presencas: list[tuple[str, dict]], gravacoes: list[dict] | None = None) -> FakeCliente:
    return FakeCliente({
        "aula_ao_vivo_sas": {a["id"]: a for a in aulas},
        "presenca_aula_ao_vivo_sas": dict(presencas),
        "aula_gravacao": {str(i): g for i, g in enumerate(gravacoes or [])},
    })


def test_so_traz_a_aula_para_a_qual_o_aluno_foi_chamado():
    """O laboratório individual de outra aluna leva o nome dela no título: não
    pode aparecer para quem não foi chamado."""
    banco = _banco(
        [
            _aula("a1", "100"),
            _aula("lab", "200", materia="Redação", tipo="laboratorio_de_redacao", titulo="Laboratório — Fulana"),
        ],
        [_presenca("a1", "eu", True), _presenca("a1", "outra", False), _presenca("lab", "outra", True)],
    )

    minhas = aulas_do_aluno(banco, "eu")

    assert [a["id"] for a in minhas["aulas"]] == ["a1"]
    assert minhas["aulas"][0]["entrou"] is True


def test_aluno_sem_presenca_nenhuma_recebe_lista_vazia_e_conta_zerada():
    banco = _banco([_aula("a1", "100")], [_presenca("a1", "outro", True)])

    minhas = aulas_do_aluno(banco, "eu")

    assert minhas["aulas"] == []
    assert minhas["presenca"] == {"entrou": 0, "total": 0, "porMateria": [], "tiraDuvidas": {"entrou": 0, "total": 0}}
    assert minhas["presencaPorMes"] == {}


def test_tira_duvidas_aparece_mas_fica_fora_da_conta():
    banco = _banco(
        [
            _aula("a1", "100"),
            _aula("a2", "101", inicio="2026-11-10T20:30:00+00:00"),
            _aula("td", "102", tipo="tira_duvidas", inicio="2026-11-11T22:15:00+00:00"),
        ],
        [_presenca("a1", "eu", True), _presenca("a2", "eu", False), _presenca("td", "eu", True)],
    )

    minhas = aulas_do_aluno(banco, "eu")

    assert [a["id"] for a in minhas["aulas"]] == ["a1", "a2", "td"]
    assert minhas["presenca"]["entrou"] == 1
    assert minhas["presenca"]["total"] == 2
    assert minhas["presenca"]["tiraDuvidas"] == {"entrou": 1, "total": 1}
    assert minhas["presenca"]["porMateria"] == [{"materia": "Matemática", "entrou": 1, "total": 2}]


def test_materias_na_ordem_da_grade_e_a_sem_materia_no_fim():
    aulas = [
        _aula("q", "1", materia="Química"),
        _aula("x", "2", materia=None),
        _aula("m", "3", materia="Matemática"),
        _aula("r", "4", materia="Redação", tipo="laboratorio_de_redacao"),
        _aula("f", "5", materia="Física", tipo="resolucao_de_simulado"),
    ]
    banco = _banco(aulas, [_presenca(a["id"], "eu", True) for a in aulas])

    ordem = [m["materia"] for m in aulas_do_aluno(banco, "eu")["presenca"]["porMateria"]]

    assert ordem == ["Matemática", "Física", "Química", "Redação", None]


def test_gravacao_casa_pela_sala_juntada():
    """A carga escolhe UMA sala como principal; o professor pode ter gravado
    justamente na outra."""
    banco = _banco(
        [_aula("a1", "100", juntadas=["101"])],
        [_presenca("a1", "eu", False)],
        [{"curso_id": "691", "conferencia_id": "101", "status": "publicado", "youtube_video_id": "vid101"}],
    )

    (aula,) = aulas_do_aluno(banco, "eu")["aulas"]

    assert aula["gravacaoUrl"] == "https://youtu.be/vid101"


def test_gravacao_que_ainda_nao_esta_no_canal_nao_vira_link():
    banco = _banco(
        [_aula("a1", "100"), _aula("a2", "200"), _aula("a3", "300")],
        [_presenca("a1", "eu", True), _presenca("a2", "eu", True), _presenca("a3", "eu", True)],
        [
            {"curso_id": "691", "conferencia_id": "100", "status": "compondo", "youtube_video_id": None},
            {"curso_id": "691", "conferencia_id": "200", "status": "erro", "youtube_video_id": "velho"},
            # Subiu sem confirmação e sem o id: não há para onde apontar.
            {"curso_id": "691", "conferencia_id": "300", "status": "publicado_sem_confirmacao", "youtube_video_id": None},
        ],
    )

    assert [a["gravacaoUrl"] for a in aulas_do_aluno(banco, "eu")["aulas"]] == [None, None, None]


def test_gravacao_de_outro_curso_com_o_mesmo_id_de_sala_nao_casa():
    banco = _banco(
        [_aula("a1", "100", curso="691")],
        [_presenca("a1", "eu", True)],
        [{"curso_id": "692", "conferencia_id": "100", "status": "publicado", "youtube_video_id": "outro"}],
    )

    assert aulas_do_aluno(banco, "eu")["aulas"][0]["gravacaoUrl"] is None


def test_aula_em_andamento_nao_entra_na_conta_ate_terminar():
    """A carga de hoje só grava sala encerrada; a regra fica escrita para o dia
    da sincronização contínua (desenho de 08/12)."""
    aulas = [
        {"id": "a1", "tipo": "aula", "materia": "Física", "entrou": True, "encerradaEm": "2026-11-18T22:00:00+00:00"},
        {"id": "a2", "tipo": "aula", "materia": "Física", "entrou": True, "encerradaEm": None},
    ]

    assert resumir_presenca(aulas)["total"] == 1


def test_conta_por_mes_nao_mistura_os_meses():
    """A faixa da tela mostra o mês aberto no calendário (pedido de 11/12)."""
    banco = _banco(
        [
            _aula("o1", "1", inicio="2026-10-20T20:30:00+00:00"),
            _aula("n1", "2", inicio="2026-11-09T20:30:00+00:00"),
            _aula("n2", "3", materia="Física", inicio="2026-11-10T20:30:00+00:00"),
            _aula("ntd", "4", tipo="tira_duvidas", inicio="2026-11-11T20:30:00+00:00"),
        ],
        [
            _presenca("o1", "eu", False),
            _presenca("n1", "eu", True),
            _presenca("n2", "eu", False),
            _presenca("ntd", "eu", True),
        ],
    )

    por_mes = aulas_do_aluno(banco, "eu")["presencaPorMes"]

    assert list(por_mes) == ["2026-10", "2026-11"]
    assert por_mes["2026-10"]["entrou"] == 0
    assert por_mes["2026-10"]["total"] == 1
    assert por_mes["2026-11"]["entrou"] == 1
    assert por_mes["2026-11"]["total"] == 2
    assert por_mes["2026-11"]["porMateria"] == [
        {"materia": "Matemática", "entrou": 1, "total": 1},
        {"materia": "Física", "entrou": 0, "total": 1},
    ]
    assert por_mes["2026-11"]["tiraDuvidas"] == {"entrou": 1, "total": 1}


def test_mes_e_o_da_escola_e_nao_o_utc_do_banco():
    """21h30 de 30/11 em Fortaleza é 00h30 de 1º/12 em UTC: o calendário põe a
    aula no dia 30, e a conta tem de pôr no mesmo mês."""
    assert mes_da_escola("2026-12-01T00:30:00+00:00") == "2026-11"
    assert mes_da_escola("2026-12-01T03:00:00+00:00") == "2026-12"


def test_rota_pela_camada_http(monkeypatch):
    """A rota devolve o que o domínio monta, com o `aluno_id` do token."""
    from app.routes import aulas_ao_vivo as rota

    banco = _banco([_aula("a1", "100")], [_presenca("a1", "a-sas", True)])
    monkeypatch.setattr(rota, "get_supabase", lambda: banco)

    resposta = rota.minhas_aulas({"tipo": "aluno_sas", "sub": "a-sas", "aluno_id": "a-sas"})

    assert [a.id for a in resposta.aulas] == ["a1"]
    assert resposta.presenca.entrou == 1
    assert resposta.presencaPorMes["2026-11"].entrou == 1
