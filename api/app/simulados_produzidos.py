"""Os simulados que a coordenação produz: a leitura (docs/51, 0092).

São provas prontas, sem aluno nenhum. Quem as põe no banco é a carga
(`scripts/carregar_simulados_produzidos.py`); daqui só se lê.

A leitura devolve, junto de cada simulado, os LINKS dos três arquivos já
assinados, e não uma rota por arquivo. Uma rota que devolvesse o link depois do
clique obrigaria a tela a abrir a aba nova depois de um `await`, e o Safari
bloqueia isso como pop-up. O preço é o link vencer: por isso ele vale bem mais
que o tempo em que a tela o considera fresco (`VALIDADE_DOS_LINKS_EM_SEGUNDOS`
contra o `staleTime` de `useSimuladosProduzidos`).
"""

from __future__ import annotations

from collections import defaultdict
from typing import Any

from .storage import gerar_url_download_arquivo

#: Duas horas. A tela reconsulta a lista a cada 30 minutos de uso
#: (`web/src/hooks/consultas.ts::useSimuladosProduzidos`), então um link nunca
#: chega vencido a um clique, a não ser numa aba esquecida aberta por horas.
VALIDADE_DOS_LINKS_EM_SEGUNDOS = 2 * 3600

#: A ordem das matérias, a mesma da prova e das outras telas da coordenação.
ORDEM_DAS_MATERIAS = ("Matemática", "Física", "Química", "Inglês", "Português")

COLUNAS = (
    "id, identificador, vestibular, fase, materia, numero, nivel, base_estatistica, "
    "aprovado_em, prova_storage, resolucao_storage, fonte_latex_storage"
)

_SEM_ACENTO = str.maketrans("áéíóúâêôãõç", "aeiouaeoaoc")


def nome_do_arquivo(simulado: dict[str, Any], parte: str, extensao: str) -> str:
    """"ITA 2ª fase · Física 08 · prova.pdf" vira "ita-2fase-fisica-08-prova.pdf".

    É o nome com que o arquivo chega no computador de quem baixa. Sai do
    vestibular, da matéria e do número, e não da chave do Storage, para que
    uma pasta cheia de downloads se leia sozinha.
    """
    materia = str(simulado["materia"]).lower().translate(_SEM_ACENTO)
    return (
        f"{str(simulado['vestibular']).lower()}-{simulado['fase']}fase-{materia}-"
        f"{int(simulado['numero']):02d}-{parte}.{extensao}"
    )


def _links(simulado: dict[str, Any]) -> dict[str, str]:
    validade = VALIDADE_DOS_LINKS_EM_SEGUNDOS
    return {
        # Os PDFs abrem no navegador: a coordenação abre a prova para LER.
        "prova": gerar_url_download_arquivo(
            simulado["prova_storage"],
            nome_download=nome_do_arquivo(simulado, "prova", "pdf"),
            expira_em_segundos=validade,
            abrir_no_navegador=True,
        ),
        "resolucao": gerar_url_download_arquivo(
            simulado["resolucao_storage"],
            nome_download=nome_do_arquivo(simulado, "resolucao", "pdf"),
            expira_em_segundos=validade,
            abrir_no_navegador=True,
        ),
        # O .zip é download: não há o que o navegador mostre.
        "fonteLatex": gerar_url_download_arquivo(
            simulado["fonte_latex_storage"],
            nome_download=nome_do_arquivo(simulado, "latex", "zip"),
            expira_em_segundos=validade,
        ),
    }


def _ordem(simulado: dict[str, Any]) -> tuple:
    materia = simulado["materia"]
    posicao = ORDEM_DAS_MATERIAS.index(materia) if materia in ORDEM_DAS_MATERIAS else 99
    # Dentro da matéria, o mais NOVO primeiro: é o que acabou de ser aprovado e
    # o que menos gente viu.
    return (simulado["vestibular"], simulado["fase"], posicao, -int(simulado["numero"]))


def listar(cliente) -> dict[str, Any]:
    """Todos os simulados produzidos, com as questões e os links.

    Duas consultas, e não um embed: `simulado_produzido_questao` tem chave
    composta e é pequena (dez linhas por simulado), e juntar em Python poupa
    depender de como o PostgREST resolve o relacionamento.
    """
    simulados = cliente.table("simulado_produzido").select(COLUNAS).execute().data or []
    if not simulados:
        return {"simulados": []}

    ids = [s["id"] for s in simulados]
    questoes = (
        cliente.table("simulado_produzido_questao")
        .select("simulado_produzido_id, numero, topicos")
        .in_("simulado_produzido_id", ids)
        .execute()
        .data
        or []
    )
    por_simulado: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for q in questoes:
        por_simulado[q["simulado_produzido_id"]].append(
            {"numero": int(q["numero"]), "topicos": list(q["topicos"] or [])}
        )

    saida = []
    for s in sorted(simulados, key=_ordem):
        saida.append(
            {
                "id": s["id"],
                "identificador": s["identificador"],
                "vestibular": s["vestibular"],
                "fase": int(s["fase"]),
                "materia": s["materia"],
                "numero": int(s["numero"]),
                "nivel": s["nivel"],
                "baseEstatistica": s["base_estatistica"],
                "aprovadoEm": str(s["aprovado_em"]),
                "questoes": sorted(por_simulado[s["id"]], key=lambda q: q["numero"]),
                "links": _links(s),
            }
        )
    return {"simulados": saida}
