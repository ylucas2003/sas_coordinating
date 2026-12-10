"""O que a coordenação SAS lê de uma turma: a frequência nas aulas ao vivo e os
simulados (docs/47 §14).

As duas leituras devolvem o dado da turma INTEIRA de uma vez, e é o front que
recorta por período, matéria e aluno. É de propósito: a tela de Aulas troca de
semana para mês, de mês para um intervalo e de matéria a cada clique, e uma
consulta por clique seria a coordenação esperando o servidor para cada recorte.
O volume cabe: uma turma tem ~200 aulas e ~150 alunos, e os simulados são cinco.

O que NÃO desce para o front é regra que já tem dono aqui:

* **Que aula entra na conta** é `entra_na_conta` (app/aulas_ao_vivo.py), a mesma
  da aba Aulas do aluno. Cada aula vai com `naConta`, e a tela só soma: a
  coordenação vê de um aluno o número que ele vê.
* **Que aula é da turma** é "algum aluno ativo da turma foi chamado para ela".
  O 1º semestre teve um curso por turma e o 2º uma sala para as duas (docs/47
  §11.2); a presença decide, e não o `para_quem` da aula.
* **Que aluno é da turma** é `aluno.turma_sas`, ativo, população `sas` — o mesmo
  filtro da lista (routes/coordenacao_sas.py), com a população como segunda
  camada.

As faixas de frequência (abaixo de 50%, de 50% a 69%, 70% ou mais) NÃO são
calculadas aqui: dependem do período e da matéria que a pessoa escolhe na tela,
e moram em `web/src/dominio/frequenciaSas.ts`, com teste. Elas não têm nome de
recomendação: Desafiar, Acompanhar e Intervir são só da nota (docs/47 §14.6).
"""

from __future__ import annotations

from typing import Any

from .aulas_ao_vivo import entra_na_conta
from .notas_sas import ORDEM_DAS_MATERIAS as ORDEM_DAS_MATERIAS_DO_SIMULADO

#: Um caractere por aula, na ordem de `aulas`: compacto o bastante para ~150
#: alunos × ~200 aulas não pesarem na resposta (são ~30 mil marcas).
ENTROU = "1"
NAO_ENTROU = "0"
NAO_CHAMADO = "-"

_CAMPOS_DA_AULA = "id,titulo,materia,tipo,iniciada_em,encerrada_em"


def _alunos_da_turma(cliente: Any, turma: int) -> list[dict[str, Any]]:
    """Os alunos ativos da turma, em ordem alfabética."""
    return (
        cliente.table("aluno")
        .select("id,nome")
        .eq("populacao", "sas")
        .eq("turma_sas", turma)
        .eq("ativo", True)
        .order("nome")
        .execute()
        .data
        or []
    )


def frequencia_da_turma(cliente: Any, turma: int) -> dict[str, Any]:
    """As aulas da turma e, para cada aluno, se entrou em cada uma.

    Três leituras: os alunos, a presença agregada por aluno (a view da 0089,
    uma linha por aluno em vez de uma por aluno e aula) e a tabela de aulas
    inteira, que tem uma linha por aula e cabe sem filtro — o mesmo raciocínio
    de `aulas_do_aluno`, que também evita 200 uuids na URL do PostgREST.
    """
    alunos = _alunos_da_turma(cliente, turma)
    ids = {str(a["id"]) for a in alunos}

    agregados = (
        cliente.table("v_presenca_aula_ao_vivo_sas_por_aluno")
        .select("aluno_id,entrou_em,nao_entrou_em")
        .eq("turma_sas", turma)
        .execute()
        .data
        or []
    )
    entrou: dict[str, set[str]] = {}
    nao_entrou: dict[str, set[str]] = {}
    for linha in agregados:
        aluno = str(linha["aluno_id"])
        if aluno not in ids:
            continue
        entrou[aluno] = {str(a) for a in linha.get("entrou_em") or []}
        nao_entrou[aluno] = {str(a) for a in linha.get("nao_entrou_em") or []}

    da_turma = set().union(*entrou.values(), *nao_entrou.values()) if ids else set()
    todas = cliente.table("aula_ao_vivo_sas").select(_CAMPOS_DA_AULA).execute().data or []
    aulas = sorted(
        (a for a in todas if str(a["id"]) in da_turma),
        key=lambda a: (str(a["iniciada_em"]), str(a["id"])),
    )

    def marcas(aluno: str) -> str:
        sim, nao = entrou.get(aluno, set()), nao_entrou.get(aluno, set())
        return "".join(
            ENTROU if str(a["id"]) in sim else NAO_ENTROU if str(a["id"]) in nao else NAO_CHAMADO
            for a in aulas
        )

    return {
        "aulas": [
            {
                "titulo": a["titulo"],
                "materia": a.get("materia"),
                "tipo": a["tipo"],
                "iniciadaEm": a["iniciada_em"],
                "naConta": entra_na_conta(a["tipo"], a.get("encerrada_em")),
            }
            for a in aulas
        ],
        "alunos": [
            {"id": str(a["id"]), "nome": a.get("nome") or "", "presencas": marcas(str(a["id"]))}
            for a in alunos
        ],
    }


def _ordem_da_materia(materia: str) -> int:
    ordem = ORDEM_DAS_MATERIAS_DO_SIMULADO
    return ordem.index(materia) if materia in ordem else len(ordem)


def simulados_da_turma(cliente: Any, turma: int) -> dict[str, Any]:
    """Os simulados do ano e o resultado de cada aluno da turma neles.

    Lê as três tabelas da 0088 inteiras: são cinco simulados, ~1.400 resultados
    e ~4.000 linhas de matéria no ano — menos que uma página de qualquer outra
    tela. A média das DUAS turmas sai daqui porque o front só recebe uma.

    Aluno sem linha num simulado não estava no programa quando ele foi aplicado
    (0088): não aparece nos `resultados` dele, e não conta como falta.
    """
    alunos_sas = (
        cliente.table("aluno")
        .select("id,turma_sas")
        .eq("populacao", "sas")
        .eq("ativo", True)
        .not_.is_("turma_sas", "null")
        .execute()
        .data
        or []
    )
    turma_de = {str(a["id"]): a.get("turma_sas") for a in alunos_sas}
    ids_da_turma = [a["id"] for a in _alunos_da_turma(cliente, turma)]

    simulados = (
        cliente.table("simulado_sas")
        .select("id,ano,numero,aplicado_de,aplicado_ate,questoes")
        .execute()
        .data
        or []
    )
    simulados.sort(key=lambda s: (str(s["aplicado_de"]), int(s["numero"])))
    resultados = (
        cliente.table("resultado_simulado_sas")
        .select("simulado_id,aluno_id,situacao,nota")
        .execute()
        .data
        or []
    )
    linhas_de_materia = (
        cliente.table("resultado_materia_simulado_sas")
        .select("simulado_id,aluno_id,materia,acertos,questoes,nota")
        .execute()
        .data
        or []
    )

    numero_de = {str(s["id"]): int(s["numero"]) for s in simulados}
    materias: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for linha in linhas_de_materia:
        materias.setdefault((str(linha["simulado_id"]), str(linha["aluno_id"])), []).append(linha)

    notas_das_duas: dict[str, list[float]] = {}
    por_aluno: dict[str, list[dict[str, Any]]] = {}
    for r in resultados:
        simulado, aluno = str(r["simulado_id"]), str(r["aluno_id"])
        if simulado not in numero_de or aluno not in turma_de:
            continue
        fez = r["situacao"] == "fez"
        if fez:
            notas_das_duas.setdefault(simulado, []).append(float(r["nota"]))
        if turma_de[aluno] != turma:
            continue
        por_aluno.setdefault(aluno, []).append(
            {
                "numero": numero_de[simulado],
                "situacao": r["situacao"],
                "nota": float(r["nota"]) if fez else None,
                "materias": [
                    {
                        "materia": m["materia"],
                        "acertos": int(m["acertos"]),
                        "questoes": int(m["questoes"]),
                        "nota": float(m["nota"]),
                    }
                    for m in sorted(
                        materias.get((simulado, aluno), []) if fez else [],
                        key=lambda m: _ordem_da_materia(m["materia"]),
                    )
                ],
            }
        )

    def media(notas: list[float]) -> float | None:
        return sum(notas) / len(notas) if notas else None

    return {
        "simulados": [
            {
                "numero": int(s["numero"]),
                "ano": int(s["ano"]),
                "aplicadoDe": str(s["aplicado_de"]),
                "aplicadoAte": str(s["aplicado_ate"]),
                "questoes": int(s["questoes"]),
                "mediaDasDuasTurmas": media(notas_das_duas.get(str(s["id"]), [])),
            }
            for s in simulados
        ],
        "alunos": [
            {
                "id": str(aluno),
                "resultados": sorted(por_aluno.get(str(aluno), []), key=lambda r: r["numero"]),
            }
            for aluno in ids_da_turma
        ],
    }
