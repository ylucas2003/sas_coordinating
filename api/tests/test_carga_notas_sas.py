"""Carga única das notas SAS a partir das planilhas da plataforma (docs/47 §13, 0088).

O que estes testes guardam:

  * a leitura da planilha: o bloco de metadados, as duas abas, a turma de teste
    fora, e a PARADA quando a forma muda (cabeçalho, matéria, crédito parcial)
    ou quando um nome se repete — o caso em que a nota iria para o aluno errado;
  * a junção das versões: quem fez as duas fica com a "[Nova]", e "faltou" é
    estar listado em alguma versão sem ter feito nenhuma;
  * a redução: só `canvas_user_id` e números saem, nome de fora da lista não
    vira linha, e dois alunos da lista com o mesmo nome param a carga;
  * o banco: o ensaio não escreve, aplicar grava as três tabelas, rodar de
    novo não duplica, e `canvas_user_id` que não é de aluno SAS para tudo;
  * a saída não mostra nome.

Nenhum dado real: nomes, notas e ids inventados.
"""

from __future__ import annotations

import copy
import json

import pytest

from scripts import carregar_notas_sas as carga
from tests.fake_postgrest import FakeCliente

MATERIAS_NA_PLANILHA = ("Física", "Língua Inglesa", "Matemática", "Química")


def _planilha(
    nome_da_prova: str,
    *,
    fizeram: dict[str, tuple[float, tuple[int, int, int, int]]],
    nao_fizeram: list[str],
    inicio: str = "22/10/2026 às 08:00:00",
    fim: str = "26/10/2026 às 18:00:00",
    turma: str = "Turma Única ITA/IME",
    cabecalho: tuple[str, ...] = carga.CABECALHO_DESEMPENHO,
) -> dict[str, list[tuple]]:
    """Uma planilha da plataforma, no formato de 2026. `fizeram` dá a nota geral
    e os acertos por matéria na ordem (Matemática, Física, Química, Inglês)."""
    meta = [
        ("Nome da Atividade", nome_da_prova),
        ("Série/Ano escolar", "Pré-Universitário"),
        ("Turma(s)", turma),
        ("Data de Início", inicio),
        ("Data de encerramento", fim),
        ("Data de extração", fim),
        ("Peso da Prova", 10),
        ("Participação", "50%"),
        ("Média de Acertos", "50%"),
        (),
        ("Informações aluno", None, None, "Desempenho Geral"),
    ]
    notas_finais = [*meta, (*carga.CABECALHO_NOTAS_FINAIS, "Nota Final por peso da prova")]
    for nome, (nota, _) in fizeram.items():
        notas_finais.append(("", nome, turma, str(nota).replace(".", ","), str(nota)))
    for nome in nao_fizeram:
        notas_finais.append(("", nome, turma, "Não entregue", ""))

    desempenho = [*meta, (*cabecalho, "Nota Final por peso da prova")]
    for nome, (nota, acertos) in fizeram.items():
        por_materia = dict(
            zip(("Matemática", "Física", "Química", "Língua Inglesa"), acertos, strict=True)
        )
        for materia in MATERIAS_NA_PLANILHA:
            a = por_materia[materia]
            desempenho.append(
                (
                    "",
                    nome,
                    turma,
                    materia,
                    round(a / 12 * 10, 1),
                    0.0,
                    a,
                    0,
                    12 - a,
                    12,
                    "Outros",
                    nota,
                    nota,
                )
            )
    return {
        "Orientações": [],
        "Notas Finais": notas_finais,
        "Desempenho por disciplina": desempenho,
    }


LISTA = {
    "alunos": [
        {"canvas_user_id": "901", "nome": "ANA TESTE DA SILVA", "turma": "Turma 1"},
        {"canvas_user_id": "902", "nome": "BENTO INVENTADO", "turma": "Turma 2"},
        {"canvas_user_id": "903", "nome": "CAIO FICTÍCIO", "turma": "Turma 2"},
        {"canvas_user_id": "904", "nome": "DORA SEM PROVA", "turma": "Turma 1"},
    ]
}


# ─── A planilha ──────────────────────────────────────────────────────────


def test_le_metadados_quem_fez_e_quem_esta_listado():
    versao = carga.ler_versao(
        "a.xlsx",
        _planilha(
            "5° Simulado - ITA - Outubro",
            fizeram={"Ana Teste da Silva": (7.9, (9, 8, 10, 11))},
            nao_fizeram=["Bento Inventado"],
        ),
    )

    assert (versao.numero, versao.nova) == (5, False)
    assert versao.aplicado_de.isoformat() == "2026-10-22"
    assert versao.aplicado_ate.isoformat() == "2026-10-26"
    assert versao.listados == {"ana teste da silva", "bento inventado"}
    resultado = versao.fizeram["ana teste da silva"]
    assert resultado.nota == 7.9
    assert resultado.materias["Inglês"].acertos == 11
    assert resultado.materias["Matemática"].questoes == 12
    assert sum(versao.questoes.values()) == 48


def test_nome_da_prova_com_nova_e_com_o_ordinal_do_oficial():
    nova = carga.ler_versao(
        "b.xlsx",
        _planilha("[Nova] 3° Simulado - ITA", fizeram={"X": (5, (6, 6, 6, 6))}, nao_fizeram=[]),
    )
    oficial = carga.ler_versao(
        "c.xlsx",
        _planilha(
            "OFICIAL - 1° SIMULADO ITA/IME - 2026", fizeram={"X": (5, (6, 6, 6, 6))}, nao_fizeram=[]
        ),
    )
    assert (nova.numero, nova.nova) == (3, True)
    assert (oficial.numero, oficial.nova) == (1, False)


def test_turma_de_teste_da_coordenacao_fica_fora():
    planilha = _planilha(
        "2° Simulado", fizeram={"Ana Teste da Silva": (5, (6, 6, 6, 6))}, nao_fizeram=[]
    )
    planilha["Notas Finais"].append(("", "Conta Teste", "Teste interno - Coordenação", "9,0", ""))
    versao = carga.ler_versao("d.xlsx", planilha)
    assert "conta teste" not in versao.listados


def test_cabecalho_diferente_para():
    planilha = _planilha(
        "2° Simulado",
        fizeram={"X": (5, (6, 6, 6, 6))},
        nao_fizeram=[],
        cabecalho=("Cód. matrícula", "Nome", "Turma", "Matéria", *carga.CABECALHO_DESEMPENHO[4:]),
    )
    with pytest.raises(carga.ErroDeCarga, match="cabeçalho"):
        carga.ler_versao("e.xlsx", planilha)


def test_credito_parcial_para():
    planilha = _planilha("2° Simulado", fizeram={"X": (5, (6, 6, 6, 6))}, nao_fizeram=[])
    linha = list(planilha["Desempenho por disciplina"][-1])
    linha[7] = 1
    planilha["Desempenho por disciplina"][-1] = tuple(linha)
    with pytest.raises(carga.ErroDeCarga, match="parcial"):
        carga.ler_versao("f.xlsx", planilha)


def test_nome_repetido_na_mesma_versao_para():
    """Dois alunos de mesmo nome: a carga não sabe de quem é cada nota."""
    planilha = _planilha("2° Simulado", fizeram={"X": (5, (6, 6, 6, 6))}, nao_fizeram=["Y"])
    planilha["Notas Finais"].append(("", "y", "Turma Única ITA/IME", "Não entregue", ""))
    with pytest.raises(carga.ErroDeCarga, match="duas vezes"):
        carga.ler_versao("g.xlsx", planilha)

    fizeram_dois = _planilha("2° Simulado", fizeram={"X": (5, (6, 6, 6, 6))}, nao_fizeram=[])
    fizeram_dois["Desempenho por disciplina"].append(
        ("", "X", "Turma Única ITA/IME", "Física", 5.0, 0.0, 6, 0, 6, 12, "Outros", 5, 5)
    )
    with pytest.raises(carga.ErroDeCarga, match="mesma matéria duas vezes"):
        carga.ler_versao("h.xlsx", fizeram_dois)


def test_materia_desconhecida_para():
    planilha = _planilha("2° Simulado", fizeram={"X": (5, (6, 6, 6, 6))}, nao_fizeram=[])
    linha = list(planilha["Desempenho por disciplina"][-1])
    linha[3] = "Biologia"
    planilha["Desempenho por disciplina"][-1] = tuple(linha)
    with pytest.raises(carga.ErroDeCarga, match="matéria"):
        carga.ler_versao("i.xlsx", planilha)


# ─── As versões ──────────────────────────────────────────────────────────


def test_versoes_juntadas_quem_fez_as_duas_fica_com_a_nova():
    original = carga.ler_versao(
        "orig.xlsx",
        _planilha(
            "3° Simulado - ITA - Junho",
            fizeram={
                "Ana Teste da Silva": (1.3, (1, 2, 1, 2)),
                "Bento Inventado": (6.0, (7, 7, 7, 8)),
            },
            nao_fizeram=["Caio Fictício"],
            inicio="11/06/2026 às 07:00:00",
            fim="16/06/2026 às 19:00:00",
        ),
    )
    nova = carga.ler_versao(
        "nova.xlsx",
        _planilha(
            "[Nova] 3° Simulado - ITA",
            fizeram={"Ana Teste da Silva": (8.5, (10, 10, 10, 11))},
            nao_fizeram=[],
            inicio="13/06/2026 às 08:48:00",
            fim="13/06/2026 às 18:00:00",
        ),
    )

    # A ordem das planilhas na pasta não importa.
    (simulado,) = carga.juntar_versoes([nova, original])

    assert simulado.numero == 3
    assert simulado.versoes == 2
    assert simulado.nome_na_plataforma == "3° Simulado - ITA - Junho"
    assert simulado.fizeram["ana teste da silva"].nota == 8.5
    assert simulado.fizeram_duas_vezes == 1
    assert simulado.aplicado_de.isoformat() == "2026-06-11"
    assert simulado.aplicado_ate.isoformat() == "2026-06-16"
    assert "caio ficticio" in simulado.listados
    assert "caio ficticio" not in simulado.fizeram


def test_quem_faltou_na_original_e_fez_a_nova_fez():
    original = carga.ler_versao(
        "o.xlsx",
        _planilha(
            "4° Simulado",
            fizeram={"Bento Inventado": (5, (6, 6, 6, 6))},
            nao_fizeram=["Ana Teste da Silva"],
        ),
    )
    nova = carga.ler_versao(
        "n.xlsx",
        _planilha(
            "[Nova] 4° Simulado",
            fizeram={"Ana Teste da Silva": (7, (8, 8, 8, 9))},
            nao_fizeram=["Bento Inventado"],
        ),
    )
    (simulado,) = carga.juntar_versoes([original, nova])
    assert set(simulado.fizeram) == {"ana teste da silva", "bento inventado"}


def test_duas_planilhas_originais_do_mesmo_simulado_param():
    um = carga.ler_versao(
        "1.xlsx", _planilha("2° Simulado", fizeram={"X": (5, (6, 6, 6, 6))}, nao_fizeram=[])
    )
    outro = carga.ler_versao(
        "2.xlsx", _planilha("2° Simulado ITA", fizeram={"X": (5, (6, 6, 6, 6))}, nao_fizeram=[])
    )
    with pytest.raises(carga.ErroDeCarga, match="não são"):
        carga.juntar_versoes([um, outro])


# ─── A redução ───────────────────────────────────────────────────────────


def _reduzido() -> tuple[dict, list[str]]:
    quinto = carga.ler_versao(
        "5.xlsx",
        _planilha(
            "5° Simulado - ITA - Outubro",
            # "Ana Teste-da Silva": hífen e caixa diferentes da lista.
            fizeram={
                "Ana Teste-da Silva": (7.9, (9, 8, 10, 11)),
                "Desistente Qualquer": (3.0, (4, 3, 3, 4)),
            },
            nao_fizeram=["Bento Inventado", "Outro Desistente"],
        ),
    )
    return carga.reduzir(carga.juntar_versoes([quinto]), LISTA)


def test_reducao_casa_pelo_nome_e_so_leva_canvas_user_id():
    reduzida, relatorio = _reduzido()

    assert [(r["canvas_user_id"], r["situacao"], r["nota"]) for r in reduzida["resultados"]] == [
        ("901", "fez", 7.9),
        ("902", "faltou", None),
    ]
    assert [m["materia"] for m in reduzida["resultados"][0]["materias"]] == [
        "Matemática",
        "Física",
        "Química",
        "Inglês",
    ]
    assert reduzida["simulados"] == [
        {
            "ano": 2026,
            "numero": 5,
            "nome_na_plataforma": "5° Simulado - ITA - Outubro",
            "versoes": 1,
            "aplicado_de": "2026-10-22",
            "aplicado_ate": "2026-10-26",
            "questoes": 48,
        }
    ]
    texto = json.dumps(reduzida, ensure_ascii=False).lower() + "\n".join(relatorio).lower()
    for nome in ("ana", "bento", "desistente", "caio", "dora"):
        assert nome not in texto
    assert "fora da lista de alunos SAS: 2" in "\n".join(relatorio)
    assert "sem linha em simulado nenhum: 2" in relatorio[-1]


def test_dois_alunos_da_lista_com_o_mesmo_nome_param():
    lista = copy.deepcopy(LISTA)
    lista["alunos"].append(
        {"canvas_user_id": "999", "nome": "Ana Teste da Silva", "turma": "Turma 2"}
    )
    quinto = carga.ler_versao(
        "5.xlsx", _planilha("5° Simulado", fizeram={"X": (5, (6, 6, 6, 6))}, nao_fizeram=[])
    )
    with pytest.raises(carga.ErroDeCarga, match="mesmo nome"):
        carga.reduzir(carga.juntar_versoes([quinto]), lista)


# ─── O banco ─────────────────────────────────────────────────────────────


def _banco() -> FakeCliente:
    return FakeCliente(
        {
            "aluno": {
                "a1": {"id": "a1", "canvas_user_id": "901", "populacao": "sas"},
                "a2": {"id": "a2", "canvas_user_id": "902", "populacao": "sas"},
                "a3": {"id": "a3", "canvas_user_id": "903", "populacao": "sas"},
                "ari": {"id": "ari", "canvas_user_id": "555", "populacao": "ari_de_sa"},
            },
            "simulado_sas": {},
            "resultado_simulado_sas": {},
            "resultado_materia_simulado_sas": {},
        }
    )


def test_ensaio_nao_escreve(capsys):
    banco = _banco()
    assert carga.carregar(banco, _reduzido()[0], aplicar=False) == 0
    assert banco.db["simulado_sas"] == {}
    assert banco.db["resultado_simulado_sas"] == {}
    assert "Ensaio" in capsys.readouterr().out


def test_aplicar_grava_as_tres_tabelas(capsys):
    banco = _banco()
    assert carga.carregar(banco, _reduzido()[0], aplicar=True) == 0

    (simulado,) = banco.db["simulado_sas"].values()
    assert (simulado["ano"], simulado["numero"], simulado["questoes"]) == (2026, 5, 48)
    resultados = sorted(
        (r["aluno_id"], r["situacao"], r["nota"])
        for r in banco.db["resultado_simulado_sas"].values()
    )
    assert resultados == [("a1", "fez", 7.9), ("a2", "faltou", None)]
    materias = banco.db["resultado_materia_simulado_sas"].values()
    assert sorted((m["materia"], m["acertos"]) for m in materias if m["aluno_id"] == "a1") == [
        ("Física", 8),
        ("Inglês", 11),
        ("Matemática", 9),
        ("Química", 10),
    ]
    assert all(m["simulado_id"] == simulado["id"] for m in materias)
    saida = capsys.readouterr().out
    assert "fez 1, faltou 1" in saida
    assert "sem resultado nenhum: 1" in saida


def test_rodar_de_novo_nao_duplica(capsys):
    banco = _banco()
    reduzida = _reduzido()[0]
    carga.carregar(banco, reduzida, aplicar=True)
    carga.carregar(banco, copy.deepcopy(reduzida), aplicar=True)

    assert len(banco.db["simulado_sas"]) == 1
    assert len(banco.db["resultado_simulado_sas"]) == 2
    assert len(banco.db["resultado_materia_simulado_sas"]) == 4
    assert "já no banco: 1" in capsys.readouterr().out


def test_canvas_user_id_que_nao_e_aluno_sas_para_sem_escrever(capsys):
    banco = _banco()
    reduzida = _reduzido()[0]
    reduzida["resultados"][1]["canvas_user_id"] = "555"  # do Ari de Sá

    assert carga.carregar(banco, reduzida, aplicar=True) == 2
    assert banco.db["simulado_sas"] == {}
    assert "PARADO" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("estrago", "mensagem"),
    [
        (lambda c: c["resultados"][0].update(nota=None), "nota"),
        (lambda c: c["resultados"][1].update(nota=4.0), "faltou"),
        (lambda c: c["resultados"][0]["materias"].pop(), "quatro"),
        (lambda c: c["resultados"][0]["materias"][0].update(acertos=13), "acertos"),
        (lambda c: c["resultados"][0].update(situacao="ausente"), "situação"),
        (lambda c: c["resultados"].append(copy.deepcopy(c["resultados"][0])), "duas vezes"),
        (lambda c: c["resultados"][0].update(numero=9), "simulado"),
        (lambda c: c["simulados"][0].update(aplicado_de="22/10/2026"), "AAAA-MM-DD"),
    ],
)
def test_carga_estragada_para_antes_do_banco(capsys, estrago, mensagem):
    banco = _banco()
    reduzida = _reduzido()[0]
    estrago(reduzida)

    assert carga.carregar(banco, reduzida, aplicar=True) == 2
    assert banco.db["simulado_sas"] == {}
    assert mensagem in capsys.readouterr().err
