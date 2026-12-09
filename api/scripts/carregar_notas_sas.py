#!/usr/bin/env python3
"""Carga única das notas dos alunos SAS nos simulados de 2026 (docs/47 §13).

O aluno SAS não faz prova no Canvas. Os cinco simulados de 2026 foram aplicados
numa plataforma de provas de fora, e as notas chegaram como planilhas
exportadas de lá, uma por versão de prova (`resultados_….xlsx`, fora do git:
têm nome de menor). Cada planilha tem três abas que importam:

  * "Notas Finais": todo aluno da turma da prova, com a nota ou com "Não
    entregue" / "Não Iniciado";
  * "Desempenho por disciplina": só quem fez, uma linha por matéria, com
    acertos, questões e a nota da matéria;
  * "Orientações", que não se lê, e "Questões", que não se carrega ainda.

As planilhas não têm id nenhum (o "Cód. matrícula" vem vazio), então o
casamento é pelo NOME, contra a lista de alunos SAS casada com o Canvas
(`carregar_alunos_sas.py`). Por isso a carga tem dois passos, como a de alunos:

  1. `--reduzir`, NA MÁQUINA de quem tem as planilhas: lê os .xlsx, junta as
     versões, casa os nomes e escreve um JSON só com `canvas_user_id`, situação
     e números. Nenhum nome sai daqui.
  2. `--entrada`, no servidor: lê esse JSON por stdin, acha cada aluno pelo
     `canvas_user_id` e grava em `simulado_sas`, `resultado_simulado_sas` e
     `resultado_materia_simulado_sas` (0088).

As regras, todas da coordenação SAS (08 e 09/12/2026, docs/47 §13.1):

  * versões da mesma prova ("[Nova]", com o mesmo gabarito) são JUNTADAS, e
    quem fez as duas fica com a nova: a coordenação reaplicou a prova a quem
    teve problema de acesso na original;
  * "fez" é estar no "Desempenho por disciplina" de alguma versão. "Faltou" é
    estar nas "Notas Finais" de alguma versão sem ter feito nenhuma. Quem não
    está em versão nenhuma não ganha linha: não estava no programa ainda;
  * a turma "Teste interno …" é a conta de teste da coordenação, e sai;
  * nome que não está na lista de alunos SAS é de quem desistiu, e sai. A saída
    diz quantos.

A carga PARA, sem escrever, se a planilha mudar de forma (cabeçalho, matérias,
crédito parcial), se um nome aparecer duas vezes na mesma versão, ou se dois
alunos da lista tiverem o mesmo nome: são os casos em que um casamento errado
poria a nota de um aluno na tela de outro.

Sem `--aplicar`, só diz o que faria. A saída tem contagens, nunca nome: o
stdout do servidor é log (ver `carregar_alunos_sas.py`). Rodar de novo atualiza
as mesmas linhas, pelo ano e número do simulado e pelo par simulado e aluno:
não duplica nada.

Uso (a partir de api/):
    # Local, com as planilhas e a lista casada (as duas fora do git):
    python -m scripts.carregar_notas_sas --reduzir ../notas-sas \\
        --alunos ../exportacoes/lista-alunos-sas-reduzida-AAAA-MM-DD.json > notas.json

    # No servidor, a carga chega por stdin, sem arquivo no container:
    python -m scripts.carregar_notas_sas --entrada - < notas.json             # ensaio
    python -m scripts.carregar_notas_sas --entrada - --aplicar < notas.json   # grava
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from collections import Counter
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

from app.populacao import POPULACAO_SAS

#: Matéria como a planilha escreve → como o banco guarda (CHECK da 0088, que é
#: o mesmo nome da aba Aulas, 0087).
MATERIAS_DA_PLANILHA: dict[str, str] = {
    "Matemática": "Matemática",
    "Física": "Física",
    "Química": "Química",
    "Língua Inglesa": "Inglês",
}

#: A ordem em que as matérias aparecem na tela: a da prova.
ORDEM_DAS_MATERIAS = ("Matemática", "Física", "Química", "Inglês")

#: A tabela das duas abas começa aqui (1-indexado). Em cima dela fica o bloco
#: de metadados da prova.
LINHA_DO_CABECALHO = 12

CABECALHO_NOTAS_FINAIS = (
    "Cod. matrícula",
    "Nome",
    "Turma",
    "Nota peso/10 Geral Final",
)
CABECALHO_DESEMPENHO = (
    "Cód. matrícula",
    "Nome",
    "Turma",
    "Disciplina",
    "Nota Peso/10",
    "Pontuação",
    "Qtd. de questões corretas",
    "Qtd. de questões parciais",
    "Qtd. de questões erradas",
    "Qtd. de questões",
    "Assuntos",
    "Nota Peso/10 Geral Final",
)

#: O que a planilha escreve no lugar da nota de quem não fez.
NAO_FEZ = {"nao entregue", "nao iniciado"}

_TURMA_DE_TESTE = "teste interno"
_NUMERO_DO_SIMULADO = re.compile(r"(\d+)\s*[°º]")
_MARCA_DE_NOVA_VERSAO = "[nova]"
_DATA = re.compile(r"(\d{2})/(\d{2})/(\d{4})")

#: Linhas de matéria por requisição: são ~3 mil ao todo.
TRECHO = 1000


class ErroDeCarga(Exception):
    """A planilha ou a lista não estão como a carga espera. Nada é gravado."""


def normalizar_nome(nome: str) -> str:
    """Sem acento, sem caixa, hífen vira espaço: é assim que a planilha da
    plataforma e a da coordenação escrevem o mesmo aluno de jeitos diferentes."""
    sem = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode()
    return " ".join(sem.lower().replace("-", " ").split())


def _data(texto: Any) -> date:
    achada = _DATA.search(str(texto or ""))
    if not achada:
        raise ErroDeCarga(f"data que a carga não sabe ler: {texto!r}")
    dia, mes, ano = (int(p) for p in achada.groups())
    return date(ano, mes, dia)


def _nota(valor: Any, onde: str) -> float:
    """A nota de 0 a 10 com uma casa, como a plataforma escreve."""
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        raise ErroDeCarga(f"{onde}: nota que não é número")
    nota = round(float(valor), 1)
    if abs(nota - float(valor)) > 1e-9 or not 0 <= nota <= 10:
        raise ErroDeCarga(f"{onde}: nota fora de 0 a 10 com uma casa ({valor})")
    return nota


def _inteiro(valor: Any, onde: str) -> int:
    if isinstance(valor, bool) or not isinstance(valor, (int, float)) or int(valor) != valor:
        raise ErroDeCarga(f"{onde}: contagem que não é inteira")
    return int(valor)


# ─── Passo 1: as planilhas ───────────────────────────────────────────────


@dataclass
class ResultadoDaMateria:
    materia: str
    acertos: int
    questoes: int
    nota: float


@dataclass
class ResultadoLido:
    nota: float
    materias: dict[str, ResultadoDaMateria]


@dataclass
class Versao:
    """Uma planilha: uma versão de um simulado."""

    arquivo: str
    numero: int
    nova: bool
    nome: str
    aplicado_de: date
    aplicado_ate: date
    #: nome normalizado → listado nas Notas Finais
    listados: set[str] = field(default_factory=set)
    #: nome normalizado → o que fez
    fizeram: dict[str, ResultadoLido] = field(default_factory=dict)
    #: questões por matéria, iguais para todo aluno
    questoes: dict[str, int] = field(default_factory=dict)


def _conferir_cabecalho(linha: tuple, esperado: tuple[str, ...], aba: str, arquivo: str) -> None:
    lido = tuple(str(c).strip() if c is not None else "" for c in linha[: len(esperado)])
    if lido != esperado:
        raise ErroDeCarga(
            f"{arquivo}, aba {aba!r}: o cabeçalho da linha {LINHA_DO_CABECALHO} mudou."
            " A planilha não está no formato que a carga conhece."
        )


def _de_teste(turma: Any) -> bool:
    return _TURMA_DE_TESTE in normalizar_nome(str(turma or ""))


def ler_versao(arquivo: str, abas: dict[str, list[tuple]]) -> Versao:
    """Uma planilha já aberta (`{aba: linhas}`) → `Versao`. Função pura: é
    aqui que mora a leitura, e é ela que os testes exercitam."""
    try:
        notas_finais = abas["Notas Finais"]
        desempenho = abas["Desempenho por disciplina"]
    except KeyError as falta:
        raise ErroDeCarga(f"{arquivo}: falta a aba {falta}") from None

    meta = {str(l[0]).strip(): l[1] for l in notas_finais[: LINHA_DO_CABECALHO - 1] if l and l[0]}
    nome = str(meta.get("Nome da Atividade") or "").strip()
    numero = _NUMERO_DO_SIMULADO.search(nome)
    if not numero:
        raise ErroDeCarga(f"{arquivo}: o nome da atividade não diz o número do simulado")
    versao = Versao(
        arquivo=arquivo,
        numero=int(numero.group(1)),
        nova=_MARCA_DE_NOVA_VERSAO in nome.lower(),
        nome=nome,
        aplicado_de=_data(meta.get("Data de Início")),
        aplicado_ate=_data(meta.get("Data de encerramento")),
    )

    _conferir_cabecalho(
        notas_finais[LINHA_DO_CABECALHO - 1], CABECALHO_NOTAS_FINAIS, "Notas Finais", arquivo
    )
    for linha in notas_finais[LINHA_DO_CABECALHO:]:
        if not linha or len(linha) < 3 or not linha[1] or _de_teste(linha[2]):
            continue
        chave = normalizar_nome(str(linha[1]))
        if chave in versao.listados:
            raise ErroDeCarga(
                f"{arquivo}: um nome aparece duas vezes nas Notas Finais. Com dois alunos"
                " de mesmo nome, a carga não sabe de quem é cada nota."
            )
        versao.listados.add(chave)

    _conferir_cabecalho(
        desempenho[LINHA_DO_CABECALHO - 1], CABECALHO_DESEMPENHO, "Desempenho", arquivo
    )
    linhas_por_aluno: dict[str, list[tuple]] = {}
    for linha in desempenho[LINHA_DO_CABECALHO:]:
        if not linha or len(linha) < 12 or not linha[1] or _de_teste(linha[2]):
            continue
        linhas_por_aluno.setdefault(normalizar_nome(str(linha[1])), []).append(linha)

    for posicao, (chave, linhas) in enumerate(linhas_por_aluno.items(), start=1):
        onde = f"{arquivo}, aluno {posicao} do Desempenho"
        materias: dict[str, ResultadoDaMateria] = {}
        for linha in linhas:
            materia = MATERIAS_DA_PLANILHA.get(str(linha[3]).strip())
            if materia is None:
                raise ErroDeCarga(f"{onde}: matéria que a carga não conhece ({linha[3]!r})")
            if materia in materias:
                raise ErroDeCarga(
                    f"{onde}: a mesma matéria duas vezes. Dois alunos de mesmo nome"
                    " fizeram a prova, e a carga não sabe de quem é cada nota."
                )
            if _inteiro(linha[7], onde):
                raise ErroDeCarga(f"{onde}: questão com crédito parcial, que a 0088 não guarda")
            questoes = _inteiro(linha[9], onde)
            acertos = _inteiro(linha[6], onde)
            if questoes <= 0 or not 0 <= acertos <= questoes:
                raise ErroDeCarga(f"{onde}: acertos fora de 0 a {questoes}")
            materias[materia] = ResultadoDaMateria(
                materia, acertos, questoes, _nota(linha[4], onde)
            )
            if versao.questoes.setdefault(materia, questoes) != questoes:
                raise ErroDeCarga(
                    f"{arquivo}: {materia} com número de questões diferente entre alunos"
                )
        if set(materias) != set(ORDEM_DAS_MATERIAS):
            raise ErroDeCarga(f"{onde}: não tem as quatro matérias")
        notas_gerais = {_nota(l[11], onde) for l in linhas}
        if len(notas_gerais) != 1:
            raise ErroDeCarga(f"{onde}: nota geral diferente entre as linhas do aluno")
        versao.fizeram[chave] = ResultadoLido(notas_gerais.pop(), materias)
        # Quem fez está listado, mesmo que a aba de notas o tenha deixado de fora.
        versao.listados.add(chave)

    if not versao.fizeram:
        raise ErroDeCarga(f"{arquivo}: ninguém fez esta versão; a planilha está vazia ou mudou")
    return versao


def abrir_planilha(caminho: Path) -> dict[str, list[tuple]]:
    import openpyxl

    livro = openpyxl.load_workbook(caminho, read_only=True, data_only=True)
    try:
        return {aba: list(livro[aba].iter_rows(values_only=True)) for aba in livro.sheetnames}
    finally:
        livro.close()


@dataclass
class SimuladoJuntado:
    numero: int
    ano: int
    nome_na_plataforma: str
    versoes: int
    aplicado_de: date
    aplicado_ate: date
    questoes_por_materia: dict[str, int]
    listados: set[str]
    #: nome normalizado → o resultado que vale
    fizeram: dict[str, ResultadoLido]
    #: quantos fizeram mais de uma versão (e ficaram com a nova)
    fizeram_duas_vezes: int

    @property
    def questoes(self) -> int:
        return sum(self.questoes_por_materia.values())


def juntar_versoes(versoes: list[Versao]) -> list[SimuladoJuntado]:
    por_numero: dict[int, list[Versao]] = {}
    for versao in versoes:
        por_numero.setdefault(versao.numero, []).append(versao)

    juntados: list[SimuladoJuntado] = []
    for numero, grupo in sorted(por_numero.items()):
        # A original primeiro: a nova vem depois e, para quem fez as duas, vence.
        grupo.sort(key=lambda v: (v.nova, v.aplicado_de, v.arquivo))
        originais = [v for v in grupo if not v.nova]
        if len(originais) > 1:
            raise ErroDeCarga(
                f"o {numero}º simulado tem {len(originais)} planilhas que não são"
                " '[Nova]'. Duas exportações da mesma prova? Deixe só uma."
            )
        questoes = grupo[0].questoes
        if any(v.questoes != questoes for v in grupo):
            raise ErroDeCarga(
                f"as versões do {numero}º simulado não têm as mesmas questões por matéria"
            )
        fizeram: dict[str, ResultadoLido] = {}
        duas_vezes = 0
        for versao in grupo:
            for chave, resultado in versao.fizeram.items():
                duas_vezes += chave in fizeram
                fizeram[chave] = resultado
        principal = originais[0] if originais else grupo[0]
        juntados.append(
            SimuladoJuntado(
                numero=numero,
                ano=principal.aplicado_de.year,
                nome_na_plataforma=principal.nome,
                versoes=len(grupo),
                aplicado_de=min(v.aplicado_de for v in grupo),
                aplicado_ate=max(v.aplicado_ate for v in grupo),
                questoes_por_materia=dict(questoes),
                listados=set().union(*(v.listados for v in grupo)),
                fizeram=fizeram,
                fizeram_duas_vezes=duas_vezes,
            )
        )
    return juntados


def _alunos_por_nome(dados: Any) -> dict[str, str]:
    """A lista casada (`carregar_alunos_sas.py --reduzir`) → {nome normalizado: canvas_user_id}."""
    alunos = dados.get("alunos") if isinstance(dados, dict) else None
    if not isinstance(alunos, list) or not alunos:
        raise ErroDeCarga("a lista de alunos não tem 'alunos', ou está vazia")
    por_nome: dict[str, str] = {}
    for posicao, aluno in enumerate(alunos, start=1):
        if not isinstance(aluno, dict) or not aluno.get("nome") or not aluno.get("canvas_user_id"):
            raise ErroDeCarga(f"aluno {posicao} da lista: falta nome ou canvas_user_id")
        chave = normalizar_nome(str(aluno["nome"]))
        if chave in por_nome:
            raise ErroDeCarga(
                f"aluno {posicao} da lista: dois alunos SAS com o mesmo nome. O casamento"
                " pelo nome não serve para eles; decida à mão antes de carregar."
            )
        por_nome[chave] = str(aluno["canvas_user_id"]).strip()
    return por_nome


def reduzir(
    simulados: list[SimuladoJuntado], lista_de_alunos: Any
) -> tuple[dict[str, Any], list[str]]:
    """Os simulados juntados e a lista casada → (a carga, o relatório).

    A carga só tem `canvas_user_id` e números. O relatório só tem contagens.
    """
    por_nome = _alunos_por_nome(lista_de_alunos)
    carga: dict[str, Any] = {"simulados": [], "resultados": []}
    relatorio: list[str] = []
    com_linha: set[str] = set()

    for simulado in simulados:
        carga["simulados"].append(
            {
                "ano": simulado.ano,
                "numero": simulado.numero,
                "nome_na_plataforma": simulado.nome_na_plataforma,
                "versoes": simulado.versoes,
                "aplicado_de": simulado.aplicado_de.isoformat(),
                "aplicado_ate": simulado.aplicado_ate.isoformat(),
                "questoes": simulado.questoes,
            }
        )
        fez = faltou = fora_da_lista = 0
        for chave in sorted(simulado.listados):
            canvas_user_id = por_nome.get(chave)
            if canvas_user_id is None:
                fora_da_lista += 1
                continue
            com_linha.add(canvas_user_id)
            resultado = simulado.fizeram.get(chave)
            linha: dict[str, Any] = {
                "canvas_user_id": canvas_user_id,
                "ano": simulado.ano,
                "numero": simulado.numero,
                "situacao": "fez" if resultado else "faltou",
                "nota": resultado.nota if resultado else None,
                "materias": [],
            }
            if resultado:
                fez += 1
                linha["materias"] = [
                    {
                        "materia": m,
                        "acertos": resultado.materias[m].acertos,
                        "questoes": resultado.materias[m].questoes,
                        "nota": resultado.materias[m].nota,
                    }
                    for m in ORDEM_DAS_MATERIAS
                ]
            else:
                faltou += 1
            carga["resultados"].append(linha)
        relatorio.append(
            f"  {simulado.numero}º simulado ({simulado.aplicado_de:%m/%Y}, {simulado.versoes}"
            f" versão(ões)): fez {fez}, faltou {faltou}; fora da lista de alunos SAS:"
            f" {fora_da_lista}; fez duas versões e ficou com a nova: {simulado.fizeram_duas_vezes}"
        )

    sem_linha = len(set(por_nome.values()) - com_linha)
    relatorio.append(f"  alunos SAS da lista sem linha em simulado nenhum: {sem_linha}")
    return carga, relatorio


# ─── Passo 2: o banco ────────────────────────────────────────────────────


@dataclass
class Carga:
    simulados: list[dict[str, Any]]
    resultados: list[dict[str, Any]]


def ler_carga(dados: Any) -> Carga:
    """Valida a carga inteira ANTES de qualquer consulta ao banco. As mensagens
    dizem a posição, nunca o aluno."""
    if not isinstance(dados, dict):
        raise ErroDeCarga("a entrada não é um objeto JSON")
    simulados, resultados = dados.get("simulados"), dados.get("resultados")
    if not isinstance(simulados, list) or not simulados or not isinstance(resultados, list):
        raise ErroDeCarga("a entrada não tem 'simulados' e 'resultados'")

    chaves_dos_simulados: set[tuple[int, int]] = set()
    for posicao, s in enumerate(simulados, start=1):
        onde = f"simulado {posicao}"
        if not isinstance(s, dict):
            raise ErroDeCarga(f"{onde}: não é um objeto")
        for campo in ("ano", "numero", "versoes", "questoes"):
            if _inteiro(s.get(campo), f"{onde}, {campo}") <= 0:
                raise ErroDeCarga(f"{onde}: {campo} tem de ser positivo")
        if not str(s.get("nome_na_plataforma") or "").strip():
            raise ErroDeCarga(f"{onde}: falta o nome na plataforma")
        try:
            de = date.fromisoformat(str(s.get("aplicado_de")))
            ate = date.fromisoformat(str(s.get("aplicado_ate")))
        except ValueError:
            raise ErroDeCarga(f"{onde}: data que não é AAAA-MM-DD") from None
        if de > ate:
            raise ErroDeCarga(f"{onde}: termina antes de começar")
        chaves_dos_simulados.add((s["ano"], s["numero"]))
    if len(chaves_dos_simulados) != len(simulados):
        raise ErroDeCarga("dois simulados com o mesmo ano e número")

    vistos: set[tuple[int, int, str]] = set()
    for posicao, r in enumerate(resultados, start=1):
        onde = f"resultado {posicao}"
        if not isinstance(r, dict) or not str(r.get("canvas_user_id") or "").strip():
            raise ErroDeCarga(f"{onde}: falta o canvas_user_id")
        chave = (r.get("ano"), r.get("numero"))
        if chave not in chaves_dos_simulados:
            raise ErroDeCarga(f"{onde}: simulado que não está na carga")
        par = (*chave, str(r["canvas_user_id"]).strip())
        if par in vistos:
            raise ErroDeCarga(f"{onde}: o mesmo aluno duas vezes no mesmo simulado")
        vistos.add(par)
        materias = r.get("materias") or []
        if r.get("situacao") == "fez":
            _nota(r.get("nota"), onde)
            if sorted(m.get("materia") for m in materias) != sorted(ORDEM_DAS_MATERIAS):
                raise ErroDeCarga(f"{onde}: quem fez tem de ter as quatro matérias")
            for m in materias:
                questoes = _inteiro(m.get("questoes"), onde)
                acertos = _inteiro(m.get("acertos"), onde)
                if questoes <= 0 or not 0 <= acertos <= questoes:
                    raise ErroDeCarga(f"{onde}: acertos fora de 0 a {questoes}")
                _nota(m.get("nota"), onde)
        elif r.get("situacao") == "faltou":
            if r.get("nota") is not None or materias:
                raise ErroDeCarga(f"{onde}: quem faltou não tem nota")
        else:
            raise ErroDeCarga(f"{onde}: situação que não é 'fez' nem 'faltou'")
    return Carga(simulados=simulados, resultados=resultados)


def _ler_alunos_sas(cliente) -> dict[str, str]:
    """`canvas_user_id` → `aluno.id`, dos alunos SAS ativos e inativos: quem
    saiu da lista depois também fez simulado."""
    linhas = (
        cliente.table("aluno")
        .select("id, canvas_user_id")
        .eq("populacao", POPULACAO_SAS)
        .execute()
        .data
        or []
    )
    return {str(l["canvas_user_id"]): str(l["id"]) for l in linhas if l.get("canvas_user_id")}


def _simulados_no_banco(cliente) -> dict[tuple[int, int], str]:
    linhas = cliente.table("simulado_sas").select("id, ano, numero").execute().data or []
    return {(int(l["ano"]), int(l["numero"])): str(l["id"]) for l in linhas}


def aplicar_carga(cliente, carga: Carga, aluno_por_canvas: dict[str, str]) -> None:
    # Uma requisição, um INSERT … ON CONFLICT: os simulados entram todos ou nenhum.
    cliente.table("simulado_sas").upsert(carga.simulados, on_conflict="ano,numero").execute()
    id_do_simulado = _simulados_no_banco(cliente)

    resultados, materias = [], []
    for r in carga.resultados:
        simulado_id = id_do_simulado[(r["ano"], r["numero"])]
        aluno_id = aluno_por_canvas[str(r["canvas_user_id"]).strip()]
        resultados.append(
            {
                "simulado_id": simulado_id,
                "aluno_id": aluno_id,
                "situacao": r["situacao"],
                "nota": r["nota"],
            }
        )
        materias.extend(
            {
                "simulado_id": simulado_id,
                "aluno_id": aluno_id,
                "materia": m["materia"],
                "acertos": m["acertos"],
                "questoes": m["questoes"],
                "nota": m["nota"],
            }
            for m in r.get("materias") or []
        )
    # O resultado antes da matéria: a linha da matéria aponta para ele (0088).
    for inicio in range(0, len(resultados), TRECHO):
        cliente.table("resultado_simulado_sas").upsert(
            resultados[inicio : inicio + TRECHO], on_conflict="simulado_id,aluno_id"
        ).execute()
    for inicio in range(0, len(materias), TRECHO):
        cliente.table("resultado_materia_simulado_sas").upsert(
            materias[inicio : inicio + TRECHO], on_conflict="simulado_id,aluno_id,materia"
        ).execute()


def _relatar(
    carga: Carga, *, aplicar: bool, ja_no_banco: set[tuple[int, int]], alunos_sas: int
) -> None:
    verbo = "Gravado" if aplicar else "Ensaio (nada foi gravado)"
    novos = sum((s["ano"], s["numero"]) not in ja_no_banco for s in carga.simulados)
    situacoes = Counter(r["situacao"] for r in carga.resultados)
    com_resultado = {str(r["canvas_user_id"]).strip() for r in carga.resultados}
    linhas_de_materia = sum(len(r.get("materias") or []) for r in carga.resultados)
    print(f"{verbo}:")
    print(
        f"  simulados: {len(carga.simulados)} (novos: {novos}, já no banco: {len(carga.simulados) - novos})"
    )
    for s in sorted(carga.simulados, key=lambda s: (s["ano"], s["numero"])):
        do_simulado = Counter(
            r["situacao"]
            for r in carga.resultados
            if (r["ano"], r["numero"]) == (s["ano"], s["numero"])
        )
        print(
            f"    {s['numero']}º de {s['ano']}: fez {do_simulado['fez']}, faltou {do_simulado['faltou']}"
        )
    print(
        f"  resultados: {len(carga.resultados)} (fez {situacoes['fez']}, faltou {situacoes['faltou']})"
    )
    print(f"  linhas de matéria: {linhas_de_materia}")
    print(f"  alunos SAS com algum resultado: {len(com_resultado)}")
    print(f"  alunos SAS no banco sem resultado nenhum: {alunos_sas - len(com_resultado)}")


def carregar(cliente, dados: Any, *, aplicar: bool) -> int:
    try:
        carga = ler_carga(dados)
    except ErroDeCarga as erro:
        print(f"PARADO: {erro}. Nada foi gravado.", file=sys.stderr)
        return 2

    aluno_por_canvas = _ler_alunos_sas(cliente)
    desconhecidos = {str(r["canvas_user_id"]).strip() for r in carga.resultados} - set(
        aluno_por_canvas
    )
    if desconhecidos:
        # A carga veio de uma lista que o banco não tem: gravar pularia esses
        # alunos em silêncio, ou pior, a lista é de outra carga.
        print(
            f"PARADO: {len(desconhecidos)} canvas_user_id da carga não são de aluno SAS no"
            f" banco: {', '.join(sorted(desconhecidos)[:10])}. Nada foi gravado.",
            file=sys.stderr,
        )
        return 2

    ja_no_banco = set(_simulados_no_banco(cliente))
    if aplicar:
        aplicar_carga(cliente, carga, aluno_por_canvas)
    _relatar(
        carga,
        aplicar=aplicar,
        ja_no_banco=ja_no_banco,
        alunos_sas=len(set(aluno_por_canvas.values())),
    )
    if not aplicar:
        print("\nPara gravar, rode de novo com --aplicar.")
    return 0


def _ler_json(caminho: str) -> Any:
    if caminho == "-":
        return json.load(sys.stdin)
    with open(caminho, encoding="utf-8") as arquivo:
        return json.load(arquivo)


def main() -> int:
    p = argparse.ArgumentParser(description="Carga única das notas SAS (docs/47 §13).")
    modo = p.add_mutually_exclusive_group(required=True)
    modo.add_argument("--entrada", help="JSON reduzido ('-' lê de stdin)")
    modo.add_argument("--reduzir", metavar="PASTA", help="pasta com as planilhas resultados_*.xlsx")
    p.add_argument("--alunos", help="com --reduzir: a lista casada de alunos SAS (JSON)")
    p.add_argument("--aplicar", action="store_true", help="grava; sem isto, só ensaia")
    args = p.parse_args()

    if args.reduzir:
        if not args.alunos:
            p.error("--reduzir precisa de --alunos")
        planilhas = sorted(Path(args.reduzir).glob("resultados_*.xlsx"))
        if not planilhas:
            print(f"PARADO: nenhuma planilha resultados_*.xlsx em {args.reduzir}.", file=sys.stderr)
            return 2
        try:
            versoes = [ler_versao(c.name, abrir_planilha(c)) for c in planilhas]
            carga, relatorio = reduzir(juntar_versoes(versoes), _ler_json(args.alunos))
        except ErroDeCarga as erro:
            print(f"PARADO: {erro}", file=sys.stderr)
            return 2
        print(
            f"Lidas {len(planilhas)} planilhas, {len(carga['simulados'])} simulados:",
            file=sys.stderr,
        )
        for linha in relatorio:
            print(linha, file=sys.stderr)
        json.dump(carga, sys.stdout, ensure_ascii=False, indent=1)
        print(file=sys.stdout)
        print("A carga tem só canvas_user_id e números, nenhum nome.", file=sys.stderr)
        return 0

    from dotenv import load_dotenv

    # Só rodando como script (tests/test_scripts_sem_efeito_no_import.py).
    load_dotenv()
    from app.supabase_client import get_supabase

    return carregar(get_supabase(), _ler_json(args.entrada), aplicar=args.aplicar)


if __name__ == "__main__":
    sys.exit(main())
