"""A aba Aulas do aluno SAS — a leitura de `app/aulas_ao_vivo.py` (docs/47 §12).

O que se tranca aqui é o que erraria calado na tela:

* a aula de OUTRO aluno (o laboratório individual, com o nome dele no título)
  aparecer para quem não foi chamado;
* o tira-dúvidas entrar na conta da presença, que o desenho de 08/12 tirou;
* a conta do mês misturar meses, ou pôr a aula da noite do dia 30 no mês
  seguinte por ler o UTC do banco;
* a gravação não casar quando o professor gravou na sala que a carga juntou à
  principal;
* o vídeo que ainda não terminou o pipeline, ou que não está no S3, virar
  player;
* a gravação assistida no SAS (docs/50) contar por cima do ao vivo, ou não
  entrar na presença.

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


def _gravacao(conferencia: str, *, curso: str = "691", status: str = "publicado", duracao: int | None = 5400,
              no_s3: bool = True) -> dict[str, Any]:
    return {
        "curso_id": curso,
        "conferencia_id": conferencia,
        "status": status,
        "s3_bucket": "bucket-de-teste" if no_s3 else None,
        "s3_chave_composto": f"aulas/{curso}/{conferencia}.mp4" if no_s3 else None,
        "duracao_video_segundos": duracao,
    }


def _progresso(aula_id: str, aluno_id: str, segundos: int, assistida_em: str | None = None) -> tuple[str, dict]:
    return f"{aluno_id}|{aula_id}", {
        "aluno_id": aluno_id,
        "aula_id": aula_id,
        "segundos_assistidos": segundos,
        "ultima_posicao_segundos": segundos,
        "assistida_em": assistida_em,
    }


def _banco(
    aulas: list[dict],
    presencas: list[tuple[str, dict]],
    gravacoes: list[dict] | None = None,
    progresso: list[tuple[str, dict]] | None = None,
) -> FakeCliente:
    return FakeCliente({
        "aula_ao_vivo_sas": {a["id"]: a for a in aulas},
        "presenca_aula_ao_vivo_sas": dict(presencas),
        "aula_gravacao": {str(i): g for i, g in enumerate(gravacoes or [])},
        "progresso_gravacao_aula": dict(progresso or []),
    })


_ZERADA = {"entrou": 0, "gravacao": 0, "assistiu": 0, "total": 0}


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
    assert minhas["presenca"] == {**_ZERADA, "porMateria": [], "tiraDuvidas": _ZERADA}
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
    assert minhas["presenca"]["tiraDuvidas"] == {"entrou": 1, "gravacao": 0, "assistiu": 1, "total": 1}
    assert minhas["presenca"]["porMateria"] == [
        {"materia": "Matemática", "entrou": 1, "gravacao": 0, "assistiu": 1, "total": 2}
    ]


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
        [_gravacao("101")],
    )

    (aula,) = aulas_do_aluno(banco, "eu")["aulas"]

    assert aula["gravacao"] == {
        "duracaoSegundos": 5400,
        "segundosAssistidos": 0,
        "ultimaPosicaoSegundos": 0,
        "assistidaEm": None,
    }


def test_gravacao_que_nao_terminou_o_pipeline_ou_nao_esta_no_s3_nao_vira_player():
    banco = _banco(
        [_aula("a1", "100"), _aula("a2", "200"), _aula("a3", "300"), _aula("a4", "400")],
        [_presenca(a, "eu", True) for a in ("a1", "a2", "a3", "a4")],
        [
            # O arquivo já está no S3 desde 'composto', mas a coordenação ainda
            # vê a aula em andamento: o aluno não vê antes dela.
            _gravacao("100", status="compondo"),
            _gravacao("200", status="erro"),
            # Publicada, mas sem chave no S3: não há o que tocar.
            _gravacao("300", no_s3=False),
            # Subiu sem a confirmação do YouTube: o arquivo do S3 é o mesmo, e toca.
            _gravacao("400", status="publicado_sem_confirmacao"),
        ],
    )

    assert [a["gravacao"] is not None for a in aulas_do_aluno(banco, "eu")["aulas"]] == [False, False, False, True]


def test_gravacao_sem_duracao_medida_toca_mas_vai_sem_duracao():
    banco = _banco([_aula("a1", "100")], [_presenca("a1", "eu", False)], [_gravacao("100", duracao=None)])

    (aula,) = aulas_do_aluno(banco, "eu")["aulas"]

    assert aula["gravacao"]["duracaoSegundos"] is None


def test_gravacao_de_outro_curso_com_o_mesmo_id_de_sala_nao_casa():
    banco = _banco(
        [_aula("a1", "100", curso="691")],
        [_presenca("a1", "eu", True)],
        [_gravacao("100", curso="692")],
    )

    assert aulas_do_aluno(banco, "eu")["aulas"][0]["gravacao"] is None


def test_ao_vivo_vence_e_a_gravacao_que_cruzou_o_limiar_conta_na_presenca():
    """Os três estados (docs/50 §5.2): quem entrou é ao vivo mesmo tendo revisto
    a gravação; quem não entrou e cruzou o limiar é gravação; quem só começou a
    ver não assistiu — mas leva o quanto viu, para a tela dizer quanto falta."""
    aulas = [
        _aula("vivo", "1", inicio="2026-11-09T20:30:00+00:00"),
        _aula("grav", "2", inicio="2026-11-10T20:30:00+00:00"),
        _aula("meio", "3", inicio="2026-11-11T20:30:00+00:00"),
        _aula("nada", "4", inicio="2026-11-12T20:30:00+00:00"),
    ]
    banco = _banco(
        aulas,
        [_presenca("vivo", "eu", True), _presenca("grav", "eu", False), _presenca("meio", "eu", False),
         _presenca("nada", "eu", False)],
        [_gravacao(c) for c in ("1", "2", "3", "4")],
        [
            _progresso("vivo", "eu", 5400, "2026-11-20T12:00:00+00:00"),
            _progresso("grav", "eu", 4400, "2026-11-21T12:00:00+00:00"),
            _progresso("meio", "eu", 1800),
            # O progresso de OUTRO aluno na mesma aula não vaza.
            _progresso("nada", "outro", 5400, "2026-11-21T12:00:00+00:00"),
        ],
    )

    minhas = aulas_do_aluno(banco, "eu")

    assert [a["situacao"] for a in minhas["aulas"]] == ["ao_vivo", "gravacao", "nao_assistiu", "nao_assistiu"]
    assert minhas["aulas"][2]["gravacao"]["segundosAssistidos"] == 1800
    assert minhas["aulas"][3]["gravacao"]["segundosAssistidos"] == 0
    assert {k: minhas["presenca"][k] for k in _ZERADA} == {"entrou": 1, "gravacao": 1, "assistiu": 2, "total": 4}


def test_gravacao_conta_no_mes_da_aula_e_nao_no_mes_em_que_foi_vista():
    """Sem prazo (docs/50 §5.4): a aula de outubro vista em dezembro sobe a
    presença de outubro."""
    banco = _banco(
        [_aula("o1", "1", inicio="2026-10-20T20:30:00+00:00")],
        [_presenca("o1", "eu", False)],
        [_gravacao("1")],
        [_progresso("o1", "eu", 5000, "2026-12-05T12:00:00+00:00")],
    )

    por_mes = aulas_do_aluno(banco, "eu")["presencaPorMes"]

    assert list(por_mes) == ["2026-10"]
    assert por_mes["2026-10"]["assistiu"] == 1


def test_gravacao_que_ja_contou_continua_contando_se_o_video_sumir():
    """A gravação só soma (docs/50 §5.1): se o vídeo sair do S3 depois, a aula
    não volta a falta."""
    banco = _banco(
        [_aula("a1", "100")],
        [_presenca("a1", "eu", False)],
        [],
        [_progresso("a1", "eu", 5000, "2026-11-20T12:00:00+00:00")],
    )

    (aula,) = aulas_do_aluno(banco, "eu")["aulas"]

    assert aula["situacao"] == "gravacao"
    assert aula["gravacao"] is None


def test_aula_em_andamento_nao_entra_na_conta_ate_terminar():
    """A carga de hoje só grava sala encerrada; a regra fica escrita para o dia
    da sincronização contínua (desenho de 08/12)."""
    aulas = [
        {"id": "a1", "tipo": "aula", "materia": "Física", "entrou": True, "situacao": "ao_vivo",
         "encerradaEm": "2026-11-18T22:00:00+00:00"},
        {"id": "a2", "tipo": "aula", "materia": "Física", "entrou": True, "situacao": "ao_vivo", "encerradaEm": None},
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
        {"materia": "Matemática", "entrou": 1, "gravacao": 0, "assistiu": 1, "total": 1},
        {"materia": "Física", "entrou": 0, "gravacao": 0, "assistiu": 0, "total": 1},
    ]
    assert por_mes["2026-11"]["tiraDuvidas"] == {"entrou": 1, "gravacao": 0, "assistiu": 1, "total": 1}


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
