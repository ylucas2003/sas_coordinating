"""Carga dos simulados produzidos a partir de livros-rag/simulados/ (docs/51, 0092).

O que estes testes guardam:

  * a tabela de tópicos do fontes.md: só as duas primeiras colunas (a fonte, o
    livro, NÃO sai), e a PARADA quando a tabela falta, pula questão ou tem
    questão sem tópico;
  * o empacotamento: só o que o catálogo lista sobe, a pasta fora dele é
    avisada, PDF que não é PDF para, e o .zip leva a fonte sem os dois PDFs e
    sem lixo de compilação, com os mesmos bytes a cada vez;
  * o banco: o ensaio não escreve nada, aplicar grava arquivos e linhas,
    rodar de novo não duplica e troca as questões, e outro simulado com o
    mesmo número para tudo antes da primeira escrita.

Nenhum dado real: pastas, tópicos e PDFs inventados.

Rodar:  cd api && ./.venv/bin/python -m pytest tests/test_carga_simulados_produzidos.py -q
"""

from __future__ import annotations

import base64
import io
import json
import zipfile
from pathlib import Path

import pytest

from app import storage
from scripts import carregar_simulados_produzidos as carga
from tests.fake_postgrest import FakeCliente

FONTES_MD = """# Fontes — {nome}

De onde vem cada questão.

| Q | Tópicos | Fonte | Adaptação |
|---|---|---|---|
| 1 | Fundamentos; Gravitação | Livro Secreto 1.4 | item c) acrescentado |
| 2 | Física Quântica (corpo negro) | Outro Livro 45.1 | — |

## Trocadas a pedido

- Livro Secreto 9.9
"""


def _pasta(raiz: Path, relativa: str, *, fontes: str | None = None, pdf: bytes = b"%PDF-1.5 x") -> Path:
    pasta = raiz / relativa
    (pasta / "figs").mkdir(parents=True)
    nome = pasta.name
    (pasta / "prova.pdf").write_bytes(pdf)
    (pasta / "resolucao.pdf").write_bytes(b"%PDF-1.5 r")
    (pasta / "prova.tex").write_text("\\documentclass{article}", encoding="utf-8")
    (pasta / "resolucao.tex").write_text("\\documentclass{article}", encoding="utf-8")
    (pasta / "estilo-ita.sty").write_text("% estilo", encoding="utf-8")
    (pasta / "figs" / "q2.png").write_bytes(b"\x89PNG")
    (pasta / "prova.aux").write_text("lixo", encoding="utf-8")
    (pasta / ".DS_Store").write_bytes(b"lixo")
    (pasta / "fontes.md").write_text(fontes or FONTES_MD.format(nome=nome), encoding="utf-8")
    return pasta


def _catalogo(raiz: Path, *entradas: dict) -> None:
    (raiz / "catalogo.json").write_text(json.dumps({"simulados": list(entradas)}), encoding="utf-8")


def _entrada(pasta: str, **extra) -> dict:
    return {
        "pasta": pasta,
        "aprovado_em": "2026-10-07",
        "nivel": "padrao",
        "base_estatistica": "ITA 2025",
        **extra,
    }


@pytest.fixture
def raiz(tmp_path) -> Path:
    raiz = tmp_path / "simulados"
    _pasta(raiz, "definitivos/ita-2fase-fisica-08")
    _pasta(raiz, "matematica/definitivos/ita-2fase-matematica-01")
    _catalogo(
        raiz,
        _entrada("definitivos/ita-2fase-fisica-08"),
        _entrada("matematica/definitivos/ita-2fase-matematica-01", nivel="dificil"),
    )
    return raiz


# ─── A tabela de tópicos ────────────────────────────────────────────────────


def test_le_so_os_topicos_e_nunca_a_fonte():
    questoes = carga.ler_topicos(FONTES_MD.format(nome="x"), "x")
    assert questoes == [
        {"numero": 1, "topicos": ["Fundamentos", "Gravitação"]},
        {"numero": 2, "topicos": ["Física Quântica (corpo negro)"]},
    ]
    assert "Livro" not in json.dumps(questoes)


@pytest.mark.parametrize(
    ("fontes", "trecho"),
    [
        ("# Fontes\n\nsem tabela nenhuma\n", "não tem a tabela"),
        ("| Q | Tópicos | Fonte |\n|---|---|---|\n| 1 | A | x |\n| 3 | B | y |\n", "de 1 a N"),
        ("| Q | Tópicos | Fonte |\n|---|---|---|\n| 1 |  | x |\n", "não tem tópico"),
        ("| Q | Tópicos | Fonte |\n|---|---|---|\n| um | A | x |\n", "ilegível"),
    ],
)
def test_a_tabela_malformada_para(fontes, trecho):
    with pytest.raises(carga.ErroDeCarga, match=trecho):
        carga.ler_topicos(fontes, "ita-2fase-fisica-08")


# ─── O empacotamento ────────────────────────────────────────────────────────


def test_empacota_o_que_o_catalogo_lista(raiz):
    pacote, relatorio = carga.empacotar(raiz)
    por_id = {s["identificador"]: s for s in pacote["simulados"]}
    assert set(por_id) == {"ita-2fase-fisica-08", "ita-2fase-matematica-01"}
    assert por_id["ita-2fase-matematica-01"]["nivel"] == "dificil"
    assert len(relatorio) == 2


def test_a_pasta_fora_do_catalogo_nao_sobe_e_e_avisada(raiz):
    _pasta(raiz, "definitivos/ita-2fase-fisica-09")
    pacote, relatorio = carga.empacotar(raiz)
    assert "ita-2fase-fisica-09" not in {s["identificador"] for s in pacote["simulados"]}
    assert any("fora do catálogo" in linha and "ita-2fase-fisica-09" in linha for linha in relatorio)


def test_o_zip_leva_a_fonte_sem_os_pdfs_e_sem_lixo(raiz):
    pacote, _ = carga.empacotar(raiz)
    f08 = next(s for s in pacote["simulados"] if s["identificador"] == "ita-2fase-fisica-08")
    conteudo = base64.b64decode(f08["arquivos"]["fonte-latex.zip"])
    nomes = sorted(zipfile.ZipFile(io.BytesIO(conteudo)).namelist())
    assert nomes == [
        "ita-2fase-fisica-08/estilo-ita.sty",
        "ita-2fase-fisica-08/figs/q2.png",
        "ita-2fase-fisica-08/fontes.md",
        "ita-2fase-fisica-08/prova.tex",
        "ita-2fase-fisica-08/resolucao.tex",
    ]


def test_empacotar_duas_vezes_da_os_mesmos_bytes(raiz):
    primeiro, _ = carga.empacotar(raiz)
    segundo, _ = carga.empacotar(raiz)
    assert primeiro == segundo


def test_pdf_que_nao_e_pdf_para(tmp_path):
    raiz = tmp_path / "simulados"
    _pasta(raiz, "definitivos/ita-2fase-fisica-08", pdf=b"<html>")
    _catalogo(raiz, _entrada("definitivos/ita-2fase-fisica-08"))
    with pytest.raises(carga.ErroDeCarga, match="não é um PDF"):
        carga.empacotar(raiz)


@pytest.mark.parametrize(
    ("entrada", "trecho"),
    [
        (_entrada("definitivos/nao-existe"), "não existe"),
        (_entrada("../fora"), "não existe"),
        (_entrada("definitivos/ita-2fase-fisica-08", nivel="medio"), "nível"),
        (_entrada("definitivos/ita-2fase-fisica-08", aprovado_em="07/10/2026"), "AAAA-MM-DD"),
        (_entrada("definitivos/ita-2fase-fisica-08", base_estatistica=""), "base_estatistica"),
    ],
)
def test_catalogo_errado_para(tmp_path, entrada, trecho):
    raiz = tmp_path / "simulados"
    _pasta(raiz, "definitivos/ita-2fase-fisica-08")
    (tmp_path / "fora").mkdir()
    _catalogo(raiz, entrada)
    with pytest.raises(carga.ErroDeCarga, match=trecho):
        carga.empacotar(raiz)


def test_pasta_com_nome_fora_do_padrao_para(tmp_path):
    raiz = tmp_path / "simulados"
    _pasta(raiz, "definitivos/simulado-bom")
    _catalogo(raiz, _entrada("definitivos/simulado-bom"))
    with pytest.raises(carga.ErroDeCarga, match="padrão"):
        carga.empacotar(raiz)


def test_os_arquivos_sao_os_mesmos_do_storage():
    assert set(carga.ARQUIVOS) == set(storage.ARQUIVOS_DE_SIMULADO_PRODUZIDO)


# ─── O pacote ───────────────────────────────────────────────────────────────


def test_pacote_de_outra_versao_para(raiz):
    pacote, _ = carga.empacotar(raiz)
    with pytest.raises(carga.ErroDeCarga, match="versão"):
        carga.ler_pacote({**pacote, "versao": 0})


def test_pacote_com_simulado_repetido_para(raiz):
    pacote, _ = carga.empacotar(raiz)
    repetido = {**pacote, "simulados": pacote["simulados"] + pacote["simulados"][:1]}
    with pytest.raises(carga.ErroDeCarga, match="repete"):
        carga.ler_pacote(repetido)


# ─── O banco ────────────────────────────────────────────────────────────────


class StorageFalso:
    def __init__(self) -> None:
        self.gravados: dict[str, bytes] = {}

    def __call__(self, *, identificador: str, nome_arquivo: str, conteudo: bytes) -> str:
        chave = f"simulados-produzidos/{identificador}/{nome_arquivo}"
        self.gravados[chave] = conteudo
        return chave


def _rodar(banco: FakeCliente, pacote: dict, *, aplicar: bool, salvar=None) -> tuple[int, str]:
    saida = io.StringIO()
    codigo = carga.carregar(banco, pacote, aplicar=aplicar, salvar=salvar, saida=saida)
    return codigo, saida.getvalue()


def test_o_ensaio_nao_escreve_nada(raiz):
    pacote, _ = carga.empacotar(raiz)
    banco, salvar = FakeCliente({"simulado_produzido": {}}), StorageFalso()
    codigo, texto = _rodar(banco, pacote, aplicar=False, salvar=salvar)
    assert codigo == 0
    assert "Ensaio" in texto and "novo" in texto
    assert banco.db["simulado_produzido"] == {}
    assert salvar.gravados == {}


def test_aplicar_grava_os_arquivos_e_as_linhas(raiz):
    pacote, _ = carga.empacotar(raiz)
    banco, salvar = FakeCliente({"simulado_produzido": {}}), StorageFalso()
    codigo, _ = _rodar(banco, pacote, aplicar=True, salvar=salvar)
    assert codigo == 0
    assert len(salvar.gravados) == 6
    linhas = {s["identificador"]: s for s in banco.db["simulado_produzido"].values()}
    f08 = linhas["ita-2fase-fisica-08"]
    assert (f08["vestibular"], f08["fase"], f08["materia"], f08["numero"]) == ("ITA", 2, "Física", 8)
    assert f08["prova_storage"] == "simulados-produzidos/ita-2fase-fisica-08/prova.pdf"
    assert f08["fonte_latex_storage"] == "simulados-produzidos/ita-2fase-fisica-08/fonte-latex.zip"
    assert linhas["ita-2fase-matematica-01"]["materia"] == "Matemática"
    questoes = [
        q for q in banco.db["simulado_produzido_questao"].values()
        if q["simulado_produzido_id"] == f08["id"]
    ]
    assert sorted((q["numero"], q["topicos"]) for q in questoes) == [
        (1, ["Fundamentos", "Gravitação"]),
        (2, ["Física Quântica (corpo negro)"]),
    ]


def test_rodar_de_novo_nao_duplica_e_troca_as_questoes(raiz):
    pacote, _ = carga.empacotar(raiz)
    banco, salvar = FakeCliente({"simulado_produzido": {}}), StorageFalso()
    _rodar(banco, pacote, aplicar=True, salvar=salvar)
    id_antes = next(
        s["id"] for s in banco.db["simulado_produzido"].values()
        if s["identificador"] == "ita-2fase-fisica-08"
    )

    # A tabela do fontes.md perdeu a questão 2: ela sai do banco também.
    (raiz / "definitivos/ita-2fase-fisica-08/fontes.md").write_text(
        "| Q | Tópicos | Fonte |\n|---|---|---|\n| 1 | Estática | x |\n", encoding="utf-8"
    )
    pacote, _ = carga.empacotar(raiz)
    codigo, texto = _rodar(banco, pacote, aplicar=True, salvar=salvar)
    assert codigo == 0 and "atualiza" in texto
    assert len(banco.db["simulado_produzido"]) == 2
    f08 = next(
        s for s in banco.db["simulado_produzido"].values()
        if s["identificador"] == "ita-2fase-fisica-08"
    )
    assert f08["id"] == id_antes
    questoes = [
        q for q in banco.db["simulado_produzido_questao"].values()
        if q["simulado_produzido_id"] == id_antes
    ]
    assert [(q["numero"], q["topicos"]) for q in questoes] == [(1, ["Estática"])]


def test_outro_simulado_com_o_mesmo_numero_para_antes_de_escrever(raiz):
    pacote, _ = carga.empacotar(raiz)
    banco = FakeCliente({
        "simulado_produzido": {
            "velho": {
                "id": "velho", "identificador": "ita-2fase-fisica-8",
                "vestibular": "ITA", "fase": 2, "materia": "Física", "numero": 8,
            }
        }
    })
    salvar = StorageFalso()
    codigo, texto = _rodar(banco, pacote, aplicar=True, salvar=salvar)
    assert codigo == 2
    assert "PARADO" in texto and "ita-2fase-fisica-8" in texto
    assert salvar.gravados == {}
    assert list(banco.db["simulado_produzido"]) == ["velho"]


def test_o_que_esta_no_banco_e_fora_do_pacote_fica_e_e_listado(raiz):
    pacote, _ = carga.empacotar(raiz)
    banco = FakeCliente({
        "simulado_produzido": {
            "antigo": {
                "id": "antigo", "identificador": "ita-2fase-fisica-07",
                "vestibular": "ITA", "fase": 2, "materia": "Física", "numero": 7,
            }
        }
    })
    codigo, texto = _rodar(banco, pacote, aplicar=True, salvar=StorageFalso())
    assert codigo == 0
    assert "fora do pacote" in texto and "ita-2fase-fisica-07" in texto
    assert "antigo" in banco.db["simulado_produzido"]
