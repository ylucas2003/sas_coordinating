"""Carga única da presença nas aulas ao vivo SAS (docs/47 §11, migration 0087).

O que estes testes guardam:

  * o que vira aula e o que fica fora: sala de teste só sai se nenhum aluno SAS
    entrou, e uma aula vazia continua aula, com todo mundo `entrou = false`;
  * salas da mesma aula (mesmo curso, dia na escola e título) viram UMA aula, e
    a presença soma as salas; dia de início, e não a data do título;
  * a junção à mão, e a parada quando a sala de destino some;
  * `para_quem` vem do curso, e o laboratório de redação é de um aluno só;
  * só aluno SAS ganha linha de presença: conta do Ari de Sá é "de fora";
  * o ensaio não escreve, e rodar duas vezes não duplica;
  * a saída não mostra título nem nome.

Nenhum dado real: ids, nomes e títulos inventados. Os ids de curso são os do
script (`CURSOS`), porque é deles que vem a turma.
"""

from __future__ import annotations

import copy

import pytest

from scripts import carregar_presenca_aulas_sas as carga
from tests.fake_postgrest import FakeCliente

ALUNOS = {"101": "aluno-a", "102": "aluno-b", "103": "aluno-c"}


def _sala(
    id_: int,
    titulo: str,
    *,
    entraram: list[int],
    nao_entraram: list[int],
    inicio: str = "2026-08-10T20:30:00Z",
    fim: str | None = "2026-08-10T23:00:00Z",
) -> dict:
    return {
        "id": id_,
        "title": titulo,
        "started_at": inicio,
        "ended_at": fim,
        "attendees": entraram,
        "invitees": nao_entraram,
        "users": entraram + nao_entraram,
    }


def _plano(salas_por_curso: dict) -> carga.Plano:
    return carga.montar_plano(salas_por_curso, ALUNOS)


def _banco() -> dict:
    return {
        "aluno": {
            "aluno-a": {"id": "aluno-a", "canvas_user_id": "101", "populacao": "sas"},
            "aluno-b": {"id": "aluno-b", "canvas_user_id": "102", "populacao": "sas"},
            "aluno-c": {"id": "aluno-c", "canvas_user_id": "103", "populacao": "sas"},
            "ari-1": {"id": "ari-1", "canvas_user_id": "900", "populacao": "ari_de_sa"},
        },
        "aula_ao_vivo_sas": {},
        "presenca_aula_ao_vivo_sas": {},
    }


SALAS = {
    "691": [
        _sala(
            1,
            "Aula 01 - 10/08/2026 - Trigonometria",
            entraram=[101, 900, 7],
            nao_entraram=[102, 103],
        ),
        _sala(
            2,
            "Tira-dúvidas 01 - 10/08/2026 - Matemática",
            entraram=[7],
            nao_entraram=[101, 102, 103],
        ),
    ],
    "582": [
        _sala(
            3,
            "Aula 01 - 09/03/2026 | Geometria",
            entraram=[101],
            nao_entraram=[103],
            inicio="2026-03-09T18:45:00Z",
            fim="2026-03-09T21:00:00Z",
        ),
    ],
}


# ─── O que vira aula ────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("titulo", "tipo"),
    [
        ("Aula 12 - 21/09/2026 - Comentários sobre prova do IME", "aula"),
        ("Tira-dúvidas 04 - 01/09/2026 - Matemática", "tira_duvidas"),
        ("Química - TIRA-DÚVIDAS - 15/09/2026 - Prof. Fulano", "tira_duvidas"),
        ("FÍSICA 2 - RESOLUÇÃO SIMULADO 01 - 24/04/2026", "resolucao_de_simulado"),
        ("Aula extra - 08/09/2026 - Resolução do Simulado", "resolucao_de_simulado"),
        ("LABORATÓRIO DE REDAÇÃO - FULANA DE TAL - 19/09 - 09:00", "laboratorio_de_redacao"),
    ],
)
def test_tipo_pelo_titulo(titulo, tipo):
    assert carga.tipo_da_sala(titulo) == tipo


def test_titulo_com_teste_e_aula_quando_aluno_entrou():
    plano = _plano(
        {
            "691": [
                _sala(
                    10,
                    "Aula 26 - Álgebra: Teste de Raízes Racionais",
                    entraram=[101],
                    nao_entraram=[102],
                ),
            ]
        }
    )
    assert [a.tipo for a in plano.aulas] == ["aula"]


@pytest.mark.parametrize(
    "titulo", ["Teste", "2026 SAS Química (TURMA 1) Conference TEST", "AINDA NÃO DISPONÍVEL"]
)
def test_sala_de_teste_sem_aluno_dentro_fica_fora(titulo):
    plano = _plano({"691": [_sala(10, titulo, entraram=[7], nao_entraram=[101, 102])]})
    assert plano.aulas == []
    assert plano.fora == {"teste, sem aluno SAS dentro": 1}


def test_aula_vazia_continua_aula_com_todo_mundo_fora():
    plano = _plano(SALAS)
    tira_duvidas = next(a for a in plano.aulas if a.tipo == "tira_duvidas")
    assert tira_duvidas.presenca == {"aluno-a": False, "aluno-b": False, "aluno-c": False}
    assert tira_duvidas.entraram_de_fora == 1


def test_sala_sem_aluno_sas_chamado_nunca_aberta_ou_sem_fim_fica_fora():
    plano = _plano(
        {
            "691": [
                _sala(10, "Laboratório de redação - outra pessoa", entraram=[7], nao_entraram=[]),
                {**_sala(11, "Aula 02", entraram=[], nao_entraram=[101]), "started_at": None},
                _sala(12, "Aula 03", entraram=[101], nao_entraram=[], fim=None),
            ]
        }
    )
    assert plano.aulas == []
    assert plano.fora == {
        "sem aluno SAS chamado": 1,
        "nunca aberta": 1,
        "ainda sem hora de fim": 1,
    }


# ─── Salas da mesma aula ────────────────────────────────────────────────────


def test_duas_salas_da_mesma_aula_viram_uma_e_a_presenca_soma():
    plano = _plano(
        {
            "583": [
                _sala(
                    20, "FISICA 1 - AULA 08 - 29/05/2026", entraram=[101], nao_entraram=[102, 103]
                ),
                _sala(
                    21,
                    " FISICA 1 -  AULA 08 - 29/05/2026",
                    entraram=[102, 103],
                    nao_entraram=[101],
                    inicio="2026-08-10T20:40:00Z",
                ),
            ]
        }
    )
    [aula] = plano.aulas
    # A que dá o nome é a que teve mais alunos, mesmo tendo aberto depois.
    assert (aula.canvas_conferencia_id, aula.salas_juntadas) == ("21", ["20"])
    assert aula.presenca == {"aluno-a": True, "aluno-b": True, "aluno-c": True}
    assert aula.iniciada_em == "2026-08-10T20:30:00+00:00"
    assert plano.salas_juntadas == 1


def test_titulo_reaproveitado_em_outro_dia_e_outra_aula():
    plano = _plano(
        {
            "583": [
                _sala(
                    20,
                    "FISICA 1 - AULA 08 - 29/05/2026",
                    entraram=[101],
                    nao_entraram=[],
                    inicio="2026-05-29T20:30:00Z",
                    fim="2026-05-29T23:00:00Z",
                ),
                _sala(
                    21,
                    "FISICA 1 - AULA 08 - 29/05/2026",
                    entraram=[101],
                    nao_entraram=[],
                    inicio="2026-06-12T20:30:00Z",
                    fim="2026-06-12T23:00:00Z",
                ),
            ]
        }
    )
    assert len(plano.aulas) == 2


def test_o_dia_e_o_da_escola_e_nao_o_de_utc():
    # 21h30 em Fortaleza já é o dia seguinte em UTC.
    plano = _plano(
        {
            "692": [
                _sala(
                    30,
                    "Tira-dúvidas - Física",
                    entraram=[101],
                    nao_entraram=[],
                    inicio="2026-08-13T22:20:00Z",
                    fim="2026-08-13T23:59:00Z",
                ),
                _sala(
                    31,
                    "Tira-dúvidas - Física",
                    entraram=[102],
                    nao_entraram=[],
                    inicio="2026-08-14T00:30:00Z",
                    fim="2026-08-14T01:30:00Z",
                ),
            ]
        }
    )
    assert len(plano.aulas) == 1


def test_juncao_a_mao_junta_sala_de_titulo_diferente(monkeypatch):
    monkeypatch.setattr(carga, "SALAS_JUNTADAS_A_MAO", {"40": "41"})
    plano = _plano(
        {
            "589": [
                _sala(
                    40,
                    "AINDA NÃO DISPONÍVEL",
                    entraram=[101, 102],
                    nao_entraram=[103],
                    inicio="2026-03-09T20:42:00Z",
                ),
                _sala(
                    41,
                    "FISICA 2 - AULA 01 - 09/03/2026",
                    entraram=[101, 103],
                    nao_entraram=[102],
                    inicio="2026-03-09T20:47:00Z",
                ),
            ]
        }
    )
    [aula] = plano.aulas
    assert aula.titulo == "FISICA 2 - AULA 01 - 09/03/2026"
    assert aula.salas_juntadas == ["40"]
    assert aula.presenca == {"aluno-a": True, "aluno-b": True, "aluno-c": True}


def test_juncao_a_mao_para_se_a_sala_de_destino_sumiu(monkeypatch):
    monkeypatch.setattr(carga, "SALAS_JUNTADAS_A_MAO", {"40": "41"})
    with pytest.raises(carga.ErroDeCarga, match="41"):
        _plano({"589": [_sala(40, "AINDA NÃO DISPONÍVEL", entraram=[101], nao_entraram=[])]})


# ─── Para quem, matéria e quem conta ────────────────────────────────────────


def test_para_quem_vem_do_curso_e_o_laboratorio_e_de_um_aluno():
    plano = _plano(
        {
            **SALAS,
            "581": [
                _sala(
                    50,
                    "LABORATÓRIO DE REDAÇÃO - FULANA DE TAL - 19/09 - 09:00",
                    entraram=[101],
                    nao_entraram=[],
                ),
                _sala(
                    51,
                    "QUÍMICA - RESOLUÇÃO SIMULADO 01 - 22/04/2026",
                    entraram=[102],
                    nao_entraram=[101],
                ),
            ],
        }
    )
    por_sala = {a.canvas_conferencia_id: (a.para_quem, a.materia) for a in plano.aulas}
    assert por_sala == {
        "1": ("as_duas_turmas", "Matemática"),
        "2": ("as_duas_turmas", "Matemática"),
        "3": ("turma_1", "Matemática"),
        "50": ("um_aluno", "Redação"),
        "51": ("as_duas_turmas", "Química"),
    }


def test_so_aluno_sas_ganha_presenca_e_conta_do_ari_e_de_fora():
    plano = _plano(SALAS)
    aula = next(a for a in plano.aulas if a.canvas_conferencia_id == "1")
    # 900 é conta do Ari de Sá e 7 é o professor: nenhum dos dois é aluno SAS.
    assert aula.presenca == {"aluno-a": True, "aluno-b": False, "aluno-c": False}
    assert aula.entraram_de_fora == 2


def test_curso_com_pagina_cheia_para():
    with pytest.raises(carga.ErroDeCarga, match="parcial"):
        carga.conferir_tamanho("691", [{}] * carga.MAXIMO_DE_SALAS_POR_CURSO)
    carga.conferir_tamanho("691", [{}] * (carga.MAXIMO_DE_SALAS_POR_CURSO - 1))


# ─── A carga contra o banco ─────────────────────────────────────────────────


def test_ensaio_nao_escreve(capsys):
    db = _banco()
    assert carga.carregar(FakeCliente(db), SALAS, aplicar=False) == 0
    assert db["aula_ao_vivo_sas"] == {} and db["presenca_aula_ao_vivo_sas"] == {}
    assert "aulas: 3 (novas: 3, já no banco: 0)" in capsys.readouterr().out


def test_aplicar_grava_aulas_e_presenca():
    db = _banco()
    assert carga.carregar(FakeCliente(db), SALAS, aplicar=True) == 0
    aulas = {l["canvas_conferencia_id"]: l for l in db["aula_ao_vivo_sas"].values()}
    assert set(aulas) == {"1", "2", "3"}
    assert aulas["3"]["para_quem"] == "turma_1"
    presenca = {
        (aulas_id_para_sala, linha["aluno_id"]): linha["entrou"]
        for linha in db["presenca_aula_ao_vivo_sas"].values()
        for aulas_id_para_sala in [next(s for s, a in aulas.items() if a["id"] == linha["aula_id"])]
    }
    assert presenca[("1", "aluno-a")] is True
    assert presenca[("2", "aluno-a")] is False
    assert ("3", "aluno-b") not in presenca  # não estava no curso da Turma 1
    assert len(presenca) == 3 + 3 + 2
    assert not any(
        linha["aluno_id"] == "ari-1" for linha in db["presenca_aula_ao_vivo_sas"].values()
    )


def _sem_id_da_presenca(db: dict) -> dict:
    """O fake dá um `id` novo a cada upsert de tabela de chave composta; a
    `presenca_aula_ao_vivo_sas` de verdade nem tem essa coluna."""
    copia = copy.deepcopy(db)
    for linha in copia["presenca_aula_ao_vivo_sas"].values():
        linha.pop("id", None)
    return copia


def test_rodar_de_novo_nao_duplica(capsys):
    db = _banco()
    carga.carregar(FakeCliente(db), SALAS, aplicar=True)
    antes = _sem_id_da_presenca(db)
    capsys.readouterr()
    assert carga.carregar(FakeCliente(db), SALAS, aplicar=True) == 0
    assert _sem_id_da_presenca(db) == antes
    assert "aulas: 3 (novas: 0, já no banco: 3)" in capsys.readouterr().out


def test_sem_aluno_sas_no_banco_para_sem_escrever(capsys):
    db = _banco()
    db["aluno"] = {k: v for k, v in db["aluno"].items() if v["populacao"] != "sas"}
    assert carga.carregar(FakeCliente(db), SALAS, aplicar=True) == 2
    assert db["aula_ao_vivo_sas"] == {}
    assert "PARADO" in capsys.readouterr().err


def test_saida_nao_mostra_titulo_nem_nome(capsys):
    salas = {
        "581": [
            _sala(
                50,
                "LABORATÓRIO DE REDAÇÃO - FULANA DE TAL - 19/09 - 09:00",
                entraram=[101],
                nao_entraram=[],
            ),
        ]
    }
    carga.carregar(FakeCliente(_banco()), salas, aplicar=True)
    saida = capsys.readouterr()
    assert "FULANA" not in saida.out + saida.err
    assert "LABORATÓRIO" not in saida.out + saida.err
