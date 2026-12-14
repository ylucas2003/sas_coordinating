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

**O observador SAS lê pelas mesmas funções** (docs/47 §15). O recorte dele não
é uma turma: são os alunos das linhas da planilha com o e-mail dele
(`observador_sas_aluno`, 0090) numa escola. A regra de cada aula, de cada marca
e de cada média é a mesma — só muda quem entra na lista. E a referência dele é o
PROGRAMA inteiro, e só o número (decisão de 11/12/2026): cada aula leva quantos
alunos SAS foram chamados e quantos entraram, sem nome nem id, e cada simulado a
média de todos os alunos SAS (a mesma `mediaDasDuasTurmas` da coordenação).

**A gravação assistida no SAS** (docs/50) entra como uma quarta marca, `"g"`:
o aluno não entrou na sala e viu pelo menos 80% da gravação dentro do SAS. Conta
na presença como o ao vivo, mas a coordenação vê os dois separados, e a data em
que cada gravação passou a contar (`gravacoes`), porque ela pode chegar depois
do mês da aula (docs/50 §5.4).

As faixas de frequência (abaixo de 50%, de 50% a 69%, 70% ou mais) NÃO são
calculadas aqui: dependem do período e da matéria que a pessoa escolhe na tela,
e moram em `web/src/dominio/frequenciaSas.ts`, com teste. Elas não têm nome de
recomendação: Desafiar, Acompanhar e Intervir são só da nota (docs/47 §14.6).
"""

from __future__ import annotations

import logging
from typing import Any

from postgrest.exceptions import APIError

from .aulas_ao_vivo import entra_na_conta
from .notas_sas import ORDEM_DAS_MATERIAS as ORDEM_DAS_MATERIAS_DO_SIMULADO

#: Um caractere por aula, na ordem de `aulas`: compacto o bastante para ~150
#: alunos × ~200 aulas não pesarem na resposta (são ~30 mil marcas).
ENTROU = "1"
#: Não entrou ao vivo e assistiu à gravação no SAS (docs/50). Ao vivo vence:
#: quem entrou é "1" mesmo que depois veja a gravação.
GRAVACAO = "g"
NAO_ENTROU = "0"
NAO_CHAMADO = "-"

_CAMPOS_DA_AULA = "id,titulo,materia,tipo,iniciada_em,encerrada_em"

_VIEW_DA_PRESENCA = "v_presenca_aula_ao_vivo_sas_por_aluno"

#: Quantos ids por `in.(...)`: é a URL do PostgREST (`scripts/carregar_alunos_sas.py`).
_TRECHO_DO_IN = 200

log = logging.getLogger("sas.coordenacao_sas")


def _nomes_das_escolas(cliente: Any) -> dict[str, str]:
    """id → nome de toda escola parceira (são ~100 linhas).

    Base sem a 0090 não é erro da coordenação: as telas dela abriam antes da
    escola existir, e continuam abrindo sem a coluna Escola.
    """
    try:
        linhas = cliente.table("escola_sas").select("id,nome").execute().data or []
    except APIError:
        log.warning("escola_sas indisponivel (a 0090 nao esta aplicada?)", exc_info=True)
        return {}
    return {str(e["id"]): e.get("nome") or "" for e in linhas}


def _alunos_da_turma(cliente: Any, turma: int) -> list[dict[str, Any]]:
    """Os alunos ativos da turma, em ordem alfabética, com a escola de cada um
    (docs/47 §15.6: o filtro por escola da coordenação)."""
    try:
        alunos = (
            cliente.table("aluno")
            .select("id,nome,escola_sas_id")
            .eq("populacao", "sas")
            .eq("turma_sas", turma)
            .eq("ativo", True)
            .order("nome")
            .execute()
            .data
            or []
        )
    except APIError:
        # Base sem a 0090 (sem a coluna): a lista sai sem escola, como antes.
        log.warning("aluno.escola_sas_id indisponivel (a 0090 nao esta aplicada?)", exc_info=True)
        alunos = (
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
    escolas = _nomes_das_escolas(cliente) if any(a.get("escola_sas_id") for a in alunos) else {}
    for a in alunos:
        a["escola"] = escolas.get(str(a.get("escola_sas_id") or "")) or None
    return alunos


def _ler_presenca(cliente: Any, turma: int | None = None) -> list[dict[str, Any]]:
    """A view da presença, uma linha por aluno; de uma turma, ou de todos.

    Base sem a 0091 não tem `gravacao_em`: a frequência sai só com o ao vivo,
    como antes, em vez de a tela da coordenação quebrar.
    """

    def ler(campos: str) -> list[dict[str, Any]]:
        consulta = cliente.table(_VIEW_DA_PRESENCA).select(campos)
        if turma is not None:
            consulta = consulta.eq("turma_sas", turma)
        return consulta.execute().data or []

    try:
        return ler("aluno_id,entrou_em,nao_entrou_em,gravacao_em")
    except APIError:
        log.warning("gravacao_em indisponivel (a 0091 nao esta aplicada?)", exc_info=True)
        return ler("aluno_id,entrou_em,nao_entrou_em")


def _gravacao_medida_desde(cliente: Any) -> str | None:
    """O primeiro envio de progresso de gravação de qualquer aluno: a partir de
    quando a gravação passou a ser medida (docs/50 §5.5). Antes disso, quem viu
    no YouTube não é conhecido, e a tela avisa para não comparar um mês medido
    com um não medido. None: ninguém assistiu ainda, ou base sem a 0091."""
    try:
        linhas = (
            cliente.table("progresso_gravacao_aula")
            .select("primeiro_envio_em")
            .order("primeiro_envio_em")
            .limit(1)
            .execute()
            .data
        )
    except APIError:
        return None
    return str(linhas[0]["primeiro_envio_em"]) if linhas else None


def _presenca_por_aluno(
    agregados: list[dict[str, Any]], ids: set[str]
) -> tuple[dict[str, set[str]], dict[str, set[str]], dict[str, dict[str, str]]]:
    """(entrou, não entrou, gravação) por aluno; a gravação é aula → quando
    passou a contar, e só existe entre as de "não entrou" (a view garante)."""
    entrou: dict[str, set[str]] = {}
    nao_entrou: dict[str, set[str]] = {}
    gravacao: dict[str, dict[str, str]] = {}
    for linha in agregados:
        aluno = str(linha["aluno_id"])
        if aluno not in ids:
            continue
        entrou[aluno] = {str(a) for a in linha.get("entrou_em") or []}
        nao_entrou[aluno] = {str(a) for a in linha.get("nao_entrou_em") or []}
        gravacao[aluno] = {str(a): str(em) for a, em in (linha.get("gravacao_em") or {}).items()}
    return entrou, nao_entrou, gravacao


def _montar_frequencia(
    cliente: Any,
    alunos: list[dict[str, Any]],
    agregados: list[dict[str, Any]],
    *,
    campos_do_aluno: tuple[str, ...] = (),
    programa: dict[str, tuple[int, int, int]] | None = None,
) -> dict[str, Any]:
    """A resposta da frequência para uma lista de alunos já escolhida.

    A aula entra se algum aluno da lista foi chamado para ela. `campos_do_aluno`
    são os que vão junto de cada aluno (a escola, na coordenação; a turma, no
    observador). `programa`, quando vem, é `aula_id → (chamados, entraram,
    gravação)` de todos os alunos SAS ativos: a referência do observador, só o
    número.
    """
    ids = {str(a["id"]) for a in alunos}
    entrou, nao_entrou, gravacao = _presenca_por_aluno(agregados, ids)

    do_recorte = set().union(*entrou.values(), *nao_entrou.values()) if ids else set()
    todas = cliente.table("aula_ao_vivo_sas").select(_CAMPOS_DA_AULA).execute().data or []
    aulas = sorted(
        (a for a in todas if str(a["id"]) in do_recorte),
        key=lambda a: (str(a["iniciada_em"]), str(a["id"])),
    )

    def marca(aluno: str, aula_id: str) -> str:
        if aula_id in entrou.get(aluno, set()):
            return ENTROU
        if aula_id in gravacao.get(aluno, {}):
            return GRAVACAO
        if aula_id in nao_entrou.get(aluno, set()):
            return NAO_ENTROU
        return NAO_CHAMADO

    def marcas(aluno: str) -> str:
        return "".join(marca(aluno, str(a["id"])) for a in aulas)

    def gravacoes(aluno: str) -> dict[str, str]:
        """Índice da aula em `aulas` → quando a gravação passou a contar. Só as
        marcas "g": a maioria dos alunos leva um objeto vazio."""
        do_aluno = gravacao.get(aluno, {})
        return {str(i): do_aluno[str(a["id"])] for i, a in enumerate(aulas) if str(a["id"]) in do_aluno}

    def aula(a: dict[str, Any]) -> dict[str, Any]:
        saida = {
            "titulo": a["titulo"],
            "materia": a.get("materia"),
            "tipo": a["tipo"],
            "iniciadaEm": a["iniciada_em"],
            "naConta": entra_na_conta(a["tipo"], a.get("encerrada_em")),
        }
        if programa is not None:
            chamados, entraram, pela_gravacao = programa.get(str(a["id"]), (0, 0, 0))
            saida["programa"] = {"chamados": chamados, "entraram": entraram, "gravacao": pela_gravacao}
        return saida

    return {
        "aulas": [aula(a) for a in aulas],
        "alunos": [
            {
                "id": str(a["id"]),
                "nome": a.get("nome") or "",
                "presencas": marcas(str(a["id"])),
                "gravacoes": gravacoes(str(a["id"])),
                **{campo: a.get(campo) for campo in campos_do_aluno},
            }
            for a in alunos
        ],
        "gravacaoMedidaDesde": _gravacao_medida_desde(cliente),
    }


def frequencia_da_turma(cliente: Any, turma: int) -> dict[str, Any]:
    """As aulas da turma e, para cada aluno, se entrou em cada uma.

    Três leituras: os alunos, a presença agregada por aluno (a view da 0089,
    uma linha por aluno em vez de uma por aluno e aula) e a tabela de aulas
    inteira, que tem uma linha por aula e cabe sem filtro — o mesmo raciocínio
    de `aulas_do_aluno`, que também evita 200 uuids na URL do PostgREST.
    """
    alunos = _alunos_da_turma(cliente, turma)
    agregados = _ler_presenca(cliente, turma)
    return _montar_frequencia(cliente, alunos, agregados, campos_do_aluno=("escola",))


# ─── O observador SAS (docs/47 §15) ─────────────────────────────────────


def alunos_do_observador(cliente: Any, observador_id: str) -> list[dict[str, Any]]:
    """Os alunos ATIVOS e SAS que o observador vê, em ordem alfabética.

    A lista sai de `observador_sas_aluno` pelo id da CONTA, que vem do token —
    é a única porta. População e `ativo` são a segunda camada, como na
    coordenação: aluno que saiu do programa some da tela do observador também.
    """
    ligacoes = (
        cliente.table("observador_sas_aluno")
        .select("aluno_id")
        .eq("observador_id", observador_id)
        .execute()
        .data
        or []
    )
    ids = sorted({str(linha["aluno_id"]) for linha in ligacoes})
    alunos: list[dict[str, Any]] = []
    for i in range(0, len(ids), _TRECHO_DO_IN):
        alunos.extend(
            cliente.table("aluno")
            .select("id,nome,turma_sas,escola_sas_id")
            .in_("id", ids[i : i + _TRECHO_DO_IN])
            .eq("populacao", "sas")
            .eq("ativo", True)
            .execute()
            .data
            or []
        )
    alunos.sort(key=lambda a: (str(a.get("nome") or ""), str(a["id"])))
    for a in alunos:
        a["turma"] = a.get("turma_sas")
    return alunos


def escolas_do_observador(cliente: Any, observador_id: str) -> list[dict[str, Any]]:
    """As escolas dos alunos que o observador vê, com quantos são em cada uma —
    o seletor (docs/47 §15.4: quem cuida de várias escolas vê uma por vez).

    Em ordem de nome. Aluno sem escola não tem onde aparecer e fica fora: a
    carga sempre grava a escola de quem liga a um observador.
    """
    contagem: dict[str, int] = {}
    for a in alunos_do_observador(cliente, observador_id):
        escola = str(a.get("escola_sas_id") or "")
        if escola:
            contagem[escola] = contagem.get(escola, 0) + 1
    nomes = _nomes_das_escolas(cliente) if contagem else {}
    escolas = [
        {"id": escola, "nome": nomes.get(escola) or "Escola", "alunos": n}
        for escola, n in contagem.items()
    ]
    escolas.sort(key=lambda e: (e["nome"].casefold(), e["id"]))
    return escolas


def _alunos_do_observador_na_escola(
    cliente: Any, observador_id: str, escola_id: str
) -> list[dict[str, Any]] | None:
    """Os alunos dele naquela escola, ou None se a escola não é de nenhum aluno
    dele — a rota responde 404, igual para a escola de outro observador e para a
    que não existe."""
    alunos = [
        a for a in alunos_do_observador(cliente, observador_id)
        if str(a.get("escola_sas_id") or "") == escola_id
    ]
    return alunos or None


def _ids_sas_ativos(cliente: Any) -> set[str]:
    """Os alunos SAS ativos com turma: o "programa" da referência do observador,
    o mesmo universo da `mediaDasDuasTurmas` (`_montar_simulados`)."""
    linhas = (
        cliente.table("aluno")
        .select("id")
        .eq("populacao", "sas")
        .eq("ativo", True)
        .not_.is_("turma_sas", "null")
        .execute()
        .data
        or []
    )
    return {str(a["id"]) for a in linhas}


def _presenca_do_programa(
    agregados: list[dict[str, Any]], ativos: set[str]
) -> dict[str, tuple[int, int, int]]:
    """aula_id → (chamados, entraram ao vivo, viram a gravação), somando todos
    os alunos SAS ativos.

    É a referência do observador: a taxa de presença do programa numa aula, ou
    num conjunto de aulas, é (entraram + gravação) ÷ chamados — a mesma conta da
    presença de cada aluno (docs/50 §5.1). Só contagem — nenhum id nem nome de
    aluno de fora sai daqui.
    """
    chamados: dict[str, int] = {}
    entraram: dict[str, int] = {}
    gravacao: dict[str, int] = {}
    for linha in agregados:
        if str(linha["aluno_id"]) not in ativos:
            continue
        for aula in linha.get("entrou_em") or []:
            chamados[str(aula)] = chamados.get(str(aula), 0) + 1
            entraram[str(aula)] = entraram.get(str(aula), 0) + 1
        for aula in linha.get("nao_entrou_em") or []:
            chamados[str(aula)] = chamados.get(str(aula), 0) + 1
        for aula in linha.get("gravacao_em") or {}:
            gravacao[str(aula)] = gravacao.get(str(aula), 0) + 1
    return {aula: (n, entraram.get(aula, 0), gravacao.get(aula, 0)) for aula, n in chamados.items()}


def frequencia_do_observador(cliente: Any, observador_id: str, escola_id: str) -> dict[str, Any] | None:
    """A frequência dos alunos do observador numa escola, com a turma de cada um
    e a presença do programa em cada aula. None: a escola não é dele.

    Lê a view da presença INTEIRA (uma linha por aluno SAS, ~300): a referência
    do programa precisa de todos, e é o mesmo volume das duas turmas da
    coordenação juntas.
    """
    alunos = _alunos_do_observador_na_escola(cliente, observador_id, escola_id)
    if alunos is None:
        return None
    agregados = _ler_presenca(cliente)
    programa = _presenca_do_programa(agregados, _ids_sas_ativos(cliente))
    return _montar_frequencia(
        cliente, alunos, agregados, campos_do_aluno=("turma",), programa=programa
    )


def simulados_do_observador(cliente: Any, observador_id: str, escola_id: str) -> dict[str, Any] | None:
    """Os simulados dos alunos do observador numa escola, com a média de todos
    os alunos SAS em cada um. None: a escola não é dele."""
    alunos = _alunos_do_observador_na_escola(cliente, observador_id, escola_id)
    if alunos is None:
        return None
    return _montar_simulados(cliente, [str(a["id"]) for a in alunos])


def _ordem_da_materia(materia: str) -> int:
    ordem = ORDEM_DAS_MATERIAS_DO_SIMULADO
    return ordem.index(materia) if materia in ordem else len(ordem)


def simulados_da_turma(cliente: Any, turma: int) -> dict[str, Any]:
    """Os simulados do ano e o resultado de cada aluno da turma neles."""
    return _montar_simulados(cliente, [str(a["id"]) for a in _alunos_da_turma(cliente, turma)])


def _montar_simulados(cliente: Any, ids_do_recorte: list[str]) -> dict[str, Any]:
    """Os simulados do ano e o resultado de cada aluno do recorte neles.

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
    do_recorte = set(ids_do_recorte)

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
        if aluno not in do_recorte:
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
            for aluno in ids_do_recorte
        ],
    }
