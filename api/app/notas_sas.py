"""As notas do aluno SAS nos simulados — a aba Notas (docs/47 §13).

O dado nasce da carga das planilhas da plataforma de provas
(`scripts/carregar_notas_sas.py`, migration 0088): um simulado por linha em
`simulado_sas`, uma linha por aluno LISTADO em `resultado_simulado_sas` e uma
por matéria de quem fez em `resultado_materia_simulado_sas`. Aqui só se lê, e
só o que é do aluno do token.

Três decisões, e cada uma é uma linha daqui:

* **O simulado do aluno é o que tem linha dele**, com "fez" ou "faltou". Sem
  linha, ele ainda não estava no programa: o simulado não aparece e não conta
  como falta. É o que deixa a tela dizer "desde que entrou" (`entrouDepois`).
* **O mês sem simulado é da escola, e não do aluno.** Julho e agosto de 2026
  não tiveram simulado para ninguém, e a tela os desenha como "sem simulado",
  diferente de "faltou" (desenho de 09/12, docs/47 §13.3). O motivo, quando a
  coordenação deu um, vem junto.
* **A nota é a da plataforma**, não acertos ÷ questões (0088). A faixa
  (Intervir, Acompanhar, Desafiar) é contada pelo front a partir dela, que é o
  único lugar onde ela aparece; se um segundo leitor surgir (Tio Léo,
  coordenação), a regra desce para cá.
"""

from __future__ import annotations

from typing import Any

#: A ordem das matérias na tela: a da prova, como na aba Aulas.
ORDEM_DAS_MATERIAS = ("Matemática", "Física", "Química", "Inglês")

#: Mês sem simulado com motivo conhecido (coordenação SAS, 08/12/2026: "não
#: houve simulado em julho, férias, nem em agosto"). Agosto fica sem motivo
#: porque nenhum foi dado — a tela diz só "não teve simulado".
MOTIVO_DO_MES_SEM_SIMULADO: dict[str, str] = {"2026-07": "férias em julho"}


def _mes(data_iso: str) -> str:
    """'2026-04-09' → '2026-04'."""
    return str(data_iso)[:7]


def _meses_entre(primeiro: str, ultimo: str) -> list[str]:
    ano, mes = int(primeiro[:4]), int(primeiro[5:7])
    meses: list[str] = []
    while f"{ano:04d}-{mes:02d}" <= ultimo:
        meses.append(f"{ano:04d}-{mes:02d}")
        ano, mes = (ano + 1, 1) if mes == 12 else (ano, mes + 1)
    return meses


def meses_sem_simulado(meses_com_simulado: set[str]) -> list[dict[str, Any]]:
    """Os meses, entre o primeiro e o último simulado da escola, em que ninguém
    teve simulado. O front recorta pelo período do aluno."""
    if not meses_com_simulado:
        return []
    return [
        {"mes": mes, "motivo": MOTIVO_DO_MES_SEM_SIMULADO.get(mes)}
        for mes in _meses_entre(min(meses_com_simulado), max(meses_com_simulado))
        if mes not in meses_com_simulado
    ]


def _ordem_da_materia(materia: str) -> int:
    return (
        ORDEM_DAS_MATERIAS.index(materia)
        if materia in ORDEM_DAS_MATERIAS
        else len(ORDEM_DAS_MATERIAS)
    )


def notas_do_aluno(cliente: Any, aluno_id: str) -> dict[str, Any]:
    """O que a aba Notas desenha: os simulados do aluno, em ordem, e os meses
    sem simulado da escola.

    Volume: os simulados são cinco por ano, e as linhas do aluno são no máximo
    uma por simulado e quatro por matéria. Nada aqui lê a turma.
    """
    simulados = (
        cliente.table("simulado_sas").select("id,ano,numero,aplicado_de,questoes").execute().data
        or []
    )
    resultados = (
        cliente.table("resultado_simulado_sas")
        .select("simulado_id,situacao,nota")
        .eq("aluno_id", aluno_id)
        .execute()
        .data
        or []
    )
    linhas_de_materia = (
        cliente.table("resultado_materia_simulado_sas")
        .select("simulado_id,materia,acertos,questoes,nota")
        .eq("aluno_id", aluno_id)
        .execute()
        .data
        or []
    )

    simulados.sort(key=lambda s: (str(s["aplicado_de"]), int(s["numero"])))
    por_simulado = {str(r["simulado_id"]): r for r in resultados}
    materias_por_simulado: dict[str, list[dict[str, Any]]] = {}
    for linha in linhas_de_materia:
        materias_por_simulado.setdefault(str(linha["simulado_id"]), []).append(linha)

    do_aluno: list[dict[str, Any]] = []
    for simulado in simulados:
        resultado = por_simulado.get(str(simulado["id"]))
        if resultado is None:
            continue
        fez = resultado["situacao"] == "fez"
        materias = sorted(
            materias_por_simulado.get(str(simulado["id"]), []) if fez else [],
            key=lambda m: _ordem_da_materia(m["materia"]),
        )
        do_aluno.append(
            {
                "numero": int(simulado["numero"]),
                "ano": int(simulado["ano"]),
                "mes": _mes(simulado["aplicado_de"]),
                "situacao": resultado["situacao"],
                "nota": float(resultado["nota"]) if fez else None,
                "acertos": sum(int(m["acertos"]) for m in materias) if fez else None,
                "questoes": int(simulado["questoes"]),
                "materias": [
                    {
                        "materia": m["materia"],
                        "acertos": int(m["acertos"]),
                        "questoes": int(m["questoes"]),
                        "nota": float(m["nota"]),
                    }
                    for m in materias
                ],
            }
        )

    return {
        "simulados": do_aluno,
        "mesesSemSimulado": meses_sem_simulado({_mes(s["aplicado_de"]) for s in simulados}),
        # Entrou depois do primeiro simulado da escola: a tela diz "desde que
        # entrou", e não conta como falta o que veio antes.
        "entrouDepois": bool(do_aluno) and do_aluno[0]["numero"] != int(simulados[0]["numero"]),
    }
