"""Classificação dos alunos.

Para cada aluno ativo calcula:
  - media_recente / desvio_recente : sobre as últimas N notas
  - coef_tendencia / tendencia     : regressão linear das mesmas N notas
  - perfil                         : âncora / mistério / regular
  - zona                           : top / cinzenta / risco (pelo critério da casa)

Persiste em `classificacao_aluno (aluno_id PK)`.
"""

from __future__ import annotations

import logging
import statistics as st
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import replace

from supabase import Client

from ..populacao import sem_alunos_sas
from . import criterios, serie_recente
from . import thresholds as th
from .utils import (
    como_float,
    filtro_nota_valida,
    nota_real,
    percentil,
    regressao_linear,
    simulado_entra_no_agregado,
    t_critico,
)

log = logging.getLogger("sas.stats.classificacao")


def recalcular_tudo(cliente: Client) -> int:
    """Recalcula classificação de todos os alunos ativos.

    Notas trabalhadas aqui já estão em escala 0–10 (normalizadas em
    `_notas_recentes_por_aluno`). A zona sai do avaliador de `criterios.py`
    sob a régua da casa (`CRITERIO_DA_CASA`) — o mesmo avaliador que o Painel
    usa, para as duas telas não discordarem sobre o mesmo aluno.

    Retorna a quantidade de alunos efetivamente classificados (com >= 2 notas).
    """
    alunos_ativos = _carregar_alunos_ativos(cliente)
    log.info("classificando %d alunos ativos", len(alunos_ativos))

    notas_por_aluno = _notas_recentes_por_aluno(cliente, janela=th.JANELA_CLASSIFICACAO)
    turmas_por_aluno = _turma_ativa_por_aluno(cliente)
    metricas_turma = _metricas_por_turma(cliente, notas_por_aluno, turmas_por_aluno)
    notas_fase2_por_aluno_materia = _notas_fase2_por_aluno_materia(
        cliente, janela=th.JANELA_CLASSIFICACAO
    )
    codigo_materia_por_id = _mapa_codigo_materia(cliente)

    classificados = 0
    for aluno in alunos_ativos:
        if _classificar_e_salvar(
            cliente,
            aluno_id=aluno["id"],
            notas_por_aluno=notas_por_aluno,
            turmas_por_aluno=turmas_por_aluno,
            metricas_turma=metricas_turma,
            notas_fase2_por_aluno_materia=notas_fase2_por_aluno_materia,
            codigo_materia_por_id=codigo_materia_por_id,
        ):
            classificados += 1

    _gravar_series(cliente, notas_por_aluno, aluno_ids=None)
    return classificados


def recalcular_alunos(cliente: Client, aluno_ids: Iterable[str]) -> int:
    """Recalcula classificação só dos alunos dados — usado pelo sync incremental.

    Para o `perfil` sair correto, as métricas de turma (p85/desvio) precisam ser
    computadas sobre a turma INTEIRA, não só os alunos tocados. Então o escopo
    de leitura são todos os alunos das turmas afetadas; mas só os alunos tocados
    têm a linha de `classificacao_aluno` regravada. Alunos não-tocados dessas
    turmas mantêm o `perfil` levemente defasado até o reconcile diário — `zona`
    e `tendencia` (o que guia a coordenação) são per-aluno e ficam exatos.
    """
    ids = list(dict.fromkeys(aluno_ids))
    if not ids:
        return 0

    turmas_afetadas = set(_turma_ativa_por_aluno(cliente, aluno_ids=ids).values())
    escopo = set(ids) | _alunos_das_turmas(cliente, turmas_afetadas)

    notas_por_aluno = _notas_recentes_por_aluno(
        cliente, janela=th.JANELA_CLASSIFICACAO, aluno_ids=escopo
    )
    turmas_por_aluno = _turma_ativa_por_aluno(cliente, aluno_ids=escopo)
    metricas_turma = _metricas_por_turma(cliente, notas_por_aluno, turmas_por_aluno)
    # Só os tocados são regravados → só as notas fase-2 deles importam aqui.
    notas_fase2_por_aluno_materia = _notas_fase2_por_aluno_materia(
        cliente, janela=th.JANELA_CLASSIFICACAO, aluno_ids=ids
    )
    codigo_materia_por_id = _mapa_codigo_materia(cliente)

    classificados = 0
    for aluno_id in ids:
        if _classificar_e_salvar(
            cliente,
            aluno_id=aluno_id,
            notas_por_aluno=notas_por_aluno,
            turmas_por_aluno=turmas_por_aluno,
            metricas_turma=metricas_turma,
            notas_fase2_por_aluno_materia=notas_fase2_por_aluno_materia,
            codigo_materia_por_id=codigo_materia_por_id,
        ):
            classificados += 1

    _gravar_series(cliente, notas_por_aluno, aluno_ids=ids)
    return classificados


def _gravar_series(
    cliente: Client, notas_por_aluno: dict[str, list[dict]], *, aluno_ids: list[str] | None
) -> None:
    """Regrava sparkline e vetor do kNN (`aluno_serie_recente`, migration 0066).

    Roda DEPOIS do loop de classificação: o vetor traz o `coef_tendencia`, que
    acabou de ser gravado. Uma falha aqui é registrada e NÃO derruba o recálculo
    — a classificação é o produto, a série é cache de leitura, e o backfill
    (`python -m app.stats.serie_recente`) a refaz sem reclassificar ninguém.
    """
    try:
        serie_recente.gravar(cliente, notas_recentes=notas_por_aluno, aluno_ids=aluno_ids)
    except Exception:
        log.exception("falha gravando aluno_serie_recente — séries podem estar defasadas")


def _classificar_e_salvar(
    cliente: Client,
    *,
    aluno_id: str,
    notas_por_aluno: dict[str, list[dict]],
    turmas_por_aluno: dict[str, str],
    metricas_turma: dict[str, dict],
    notas_fase2_por_aluno_materia: dict[str, dict[str, list[float]]],
    codigo_materia_por_id: dict[str, str],
) -> bool:
    """Classifica um aluno e upserta em `classificacao_aluno`.

    Devolve True se classificou (>= 2 notas na janela), False se pulou.
    """
    notas = notas_por_aluno.get(aluno_id, [])
    if len(notas) < 2:
        return False

    valores = [n["pontuacao"] for n in notas]
    media_recente = st.mean(valores)
    desvio_recente = st.stdev(valores) if len(valores) > 1 else 0.0

    slope, t_stat = regressao_linear(valores)
    tendencia = _classificar_tendencia(slope, t_stat, n=len(valores))

    turma_id = turmas_por_aluno.get(aluno_id)
    perfil = _classificar_perfil(
        media_recente=media_recente,
        desvio_recente=desvio_recente,
        metrica_turma=metricas_turma.get(turma_id),
    )

    criterio = criterios.por_slug(criterios.CRITERIO_DA_CASA)
    zona = _classificar_zona_por_materia(
        notas_por_materia_codigo=_resumir_notas_por_materia(
            notas_fase2_por_aluno_materia.get(aluno_id, {}),
            codigo_materia_por_id,
        ),
        media_recente=media_recente,
        criterio=criterio,
    )

    cliente.table("classificacao_aluno").upsert(
        {
            "aluno_id": aluno_id,
            "perfil": perfil,
            "tendencia": tendencia,
            "zona": zona,
            # Qual régua produziu esta zona. Sem isto, `zona = 'risco'` é
            # veredito sem juiz: dá para ler a coluna e não saber contra o
            # quê o aluno foi comparado (migration 0037).
            "criterio_slug": criterio.slug,
            "criterio_versao": 1,
            "media_recente": round(media_recente, 2),
            "desvio_recente": round(desvio_recente, 2),
            "coef_tendencia": round(slope, 3),
            "p_valor_tendencia": None,
            "janela_simulados": th.JANELA_CLASSIFICACAO,
        },
        on_conflict="aluno_id",
    ).execute()
    return True


# ─── Classificadores ─────────────────────────────────────────────────────


def _classificar_tendencia(slope: float, t_stat: float, n: int) -> str:
    """Subindo / caindo / estável usando slope + significância (t-Student)."""
    if abs(slope) < th.SLOPE_MINIMO:
        return "estavel"
    if n < 3:
        return "estavel"
    critico = t_critico(n - 2)
    if slope > 0 and t_stat > critico:
        return "subindo"
    if slope < 0 and t_stat < -critico:
        return "caindo"
    return "estavel"


def _classificar_perfil(
    *,
    media_recente: float,
    desvio_recente: float,
    metrica_turma: dict | None,
) -> str:
    """Âncora / mistério / regular — comparando contra a turma do aluno."""
    if metrica_turma is None:
        return "regular"

    p85 = metrica_turma.get("percentil_85")
    desvio_turma = metrica_turma.get("desvio_padrao_turma") or 0.0
    mediana_desvios = metrica_turma.get("mediana_desvios") or 0.0

    if p85 is not None and media_recente >= p85 and desvio_recente < th.FATOR_DESVIO_ANCORA * (desvio_turma or 1):
        return "ancora"
    if mediana_desvios > 0 and desvio_recente > th.FATOR_DESVIO_MISTERIO * mediana_desvios:
        return "misterio"
    return "regular"


def _classificar_zona_por_materia(
    *,
    notas_por_materia_codigo: dict[str, float],   # {codigo: nota_media_recente em 0-10}
    media_recente: float,
    criterio: criterios.Criterio,
) -> str:
    """Top / cinzenta / risco — pelo MESMO avaliador que o Painel usa.

    Antes daqui havia uma segunda implementação da regra de corte: matérias
    core fixas em `thresholds.MATERIAS_PARA_CORTE`, mínimo fixo em 4,0 e
    margem fixa em 1,0. Ela ignorava tudo que o critério diz — eliminatório,
    fora-da-média, peso, mínimo em acertos — e por isso o Painel podia mostrar
    um aluno cortado enquanto a tela de Alunos o mostrava em zona "cinzenta"
    (docs/31 §1.1).

    As três zonas viram três perguntas ao mesmo avaliador:

      risco    → o critério corta este aluno
      top      → passaria mesmo se a régua fosse `MARGEM_CONFORTAVEL` mais dura
      cinzenta → passa na régua, não passa na régua endurecida

    "Passaria com a régua mais dura" é `endurecer()`, e não uma comparação
    própria, justamente para a folga não virar a quarta cópia da regra.
    """
    if not notas_por_materia_codigo:
        # Sem nota de Fase 2 por matéria, só resta a média — e o critério
        # também diz o que exige dela. Critério sem exigência de média não
        # tem como opinar: o aluno fica na faixa do meio, não em risco.
        minimo = criterios.corte_da_media(criterio)
        if minimo is None:
            return "cinzenta"
        if media_recente >= minimo + criterios.MARGEM_CONFORTAVEL:
            return "top"
        return "cinzenta" if media_recente >= minimo else "risco"

    notas = {
        codigo: criterios.NotaDaMateria(nota=valor)
        for codigo, valor in notas_por_materia_codigo.items()
    }
    if not criterios.avaliar(criterio, notas).aprovado:
        return "risco"

    # Folga é pergunta de "E" mesmo numa régua de "E": estar confortável quer
    # dizer confortável em TUDO. Avaliar a régua endurecida com o combinador
    # original do Tio Leo ("todos", que só corta se TODOS os requisitos
    # falharem) perdoaria a matéria sem folga e chamaria de "top" um aluno com
    # 4,5 em Matemática. Por isso o combinador vira "algum" aqui: qualquer
    # requisito sem margem já tira do topo.
    duro = replace(
        criterios.endurecer(criterio, criterios.MARGEM_CONFORTAVEL),
        combinador="algum",
    )
    return "top" if criterios.avaliar(duro, notas).aprovado else "cinzenta"


def _resumir_notas_por_materia(
    notas_por_materia_id: dict[str, list[float]],
    codigo_por_materia_id: dict[str, str],
) -> dict[str, float]:
    """{materia_codigo: média das notas (0-10) recentes nessa matéria}."""
    out: dict[str, float] = {}
    for materia_id, lista in notas_por_materia_id.items():
        if not lista:
            continue
        codigo = codigo_por_materia_id.get(materia_id)
        if not codigo:
            continue
        out[codigo] = st.mean(lista)
    return out


# ─── Carregadores ────────────────────────────────────────────────────────


def _carregar_alunos_ativos(cliente: Client) -> list[dict]:
    # Sem os alunos SAS (docs/47): eles não têm nota de prova do Ari de Sá, e
    # entrariam na classificação como "sem dado", inflando o denominador.
    resp = sem_alunos_sas(cliente.table("aluno").select("id, nome, ativo")).eq("ativo", True).execute()
    return resp.data or []


_SELECT_NOTA_SIMULADO = (
    "aluno_id, pontuacao, simulado("
    "id, data_aplicacao, anulado, e_agregado, nota_confiavel, materia_id, tipo, nota_maxima)"
)
_TAMANHO_PAGINA = 1000


def _carregar_notas_com_simulado(
    cliente: Client, *, aluno_ids: Iterable[str] | None
) -> list[dict]:
    """Todas as notas presentes (+ dados do simulado), PAGINANDO.

    O PostgREST corta a resposta em 1000 linhas; sem paginar, a classificação
    de todos os alunos rodava sobre uma fatia arbitrária de ~1000 das ~44k
    notas (bug silencioso). `aluno_ids` restringe a varredura (sync
    incremental, poucas linhas → sai na 1ª página); None = tudo.
    """
    linhas: list[dict] = []
    ids = list(aluno_ids) if aluno_ids is not None else None
    offset = 0
    while True:
        query = filtro_nota_valida(
            cliente.table("nota").select(_SELECT_NOTA_SIMULADO)
        )
        if ids is not None:
            query = query.in_("aluno_id", ids)
        lote = query.range(offset, offset + _TAMANHO_PAGINA - 1).execute().data or []
        linhas.extend(lote)
        if len(lote) < _TAMANHO_PAGINA:
            return linhas
        offset += _TAMANHO_PAGINA


def _notas_recentes_por_aluno(
    cliente: Client, *, janela: int, aluno_ids: Iterable[str] | None = None
) -> dict[str, list[dict]]:
    """{aluno_id: [{pontuacao, data_aplicacao, simulado_id, materia_id, tipo}]}.

    Notas em **escala 0–10 já normalizada** — `pontuacao` aqui é `nota_real`
    (acertos / total * 10), não os acertos brutos. Isso é o que permite
    somar/comparar valores entre simulados de matérias diferentes.

    Filtra o que não entra no agregado — anulado, agregado e prova marcada
    como não confiável. Mantém só as últimas `janela` notas
    por aluno. `aluno_ids` restringe a varredura (sync incremental); None = tudo.
    """
    bruto: dict[str, list[dict]] = defaultdict(list)
    for linha in _carregar_notas_com_simulado(cliente, aluno_ids=aluno_ids):
        sim = linha.get("simulado") or {}
        if not simulado_entra_no_agregado(sim):
            continue
        pontuacao_bruta = como_float(linha.get("pontuacao"))
        nota_maxima = como_float(sim.get("nota_maxima"))
        nota = nota_real(pontuacao_bruta, nota_maxima)
        if nota is None:
            continue
        bruto[linha["aluno_id"]].append(
            {
                "pontuacao": nota,                          # já em 0–10
                "data_aplicacao": sim.get("data_aplicacao") or "",
                "simulado_id": sim.get("id"),
                "materia_id": sim.get("materia_id"),
                "tipo": sim.get("tipo"),                    # fase_1 | fase_2 | None
            }
        )

    # Ordena por data e fatia.
    resultado: dict[str, list[dict]] = {}
    for aluno_id, notas in bruto.items():
        notas.sort(key=lambda n: n["data_aplicacao"])
        resultado[aluno_id] = notas[-janela:] if len(notas) > janela else notas
    return resultado


def _turma_ativa_por_aluno(
    cliente: Client, *, aluno_ids: Iterable[str] | None = None
) -> dict[str, str]:
    """{aluno_id: turma_id} a partir da matrícula com ativo_ate IS NULL.

    `aluno_ids` restringe a varredura (sync incremental); None = todos.
    """
    query = (
        cliente.table("matricula_turma")
        .select("aluno_id, turma_id, ativo_desde")
        .is_("ativo_ate", "null")
    )
    if aluno_ids is not None:
        query = query.in_("aluno_id", list(aluno_ids))
    resp = query.execute()
    mapa: dict[str, tuple[str, str]] = {}
    for linha in resp.data or []:
        aluno_id = linha["aluno_id"]
        ativo_desde = linha.get("ativo_desde") or ""
        existente = mapa.get(aluno_id)
        if existente is None or ativo_desde > existente[1]:
            mapa[aluno_id] = (linha["turma_id"], ativo_desde)
    return {aluno_id: v[0] for aluno_id, v in mapa.items()}


def _alunos_das_turmas(cliente: Client, turma_ids: Iterable[str]) -> set[str]:
    """{aluno_id} de todos os alunos com matrícula ativa nas turmas dadas.

    Usado pelo recompute-alvo: as métricas de turma (p85/desvio) precisam da
    turma inteira, não só dos alunos tocados.
    """
    ids = list(turma_ids)
    if not ids:
        return set()
    resp = (
        cliente.table("matricula_turma")
        .select("aluno_id")
        .is_("ativo_ate", "null")
        .in_("turma_id", ids)
        .execute()
    )
    return {linha["aluno_id"] for linha in (resp.data or [])}


def _metricas_por_turma(
    cliente: Client,
    notas_por_aluno: dict[str, list[dict]],
    turmas_por_aluno: dict[str, str],
) -> dict[str, dict]:
    """Pré-computa, para cada turma:
       - percentil_85 das médias recentes dos alunos da turma
       - desvio_padrao_turma  (desvio padrão das mesmas médias)
       - mediana_desvios      (mediana dos desvios individuais dos alunos)
    """
    medias_por_turma: dict[str, list[float]] = defaultdict(list)
    desvios_por_turma: dict[str, list[float]] = defaultdict(list)

    for aluno_id, notas in notas_por_aluno.items():
        if len(notas) < 2:
            continue
        turma_id = turmas_por_aluno.get(aluno_id)
        if not turma_id:
            continue
        valores = [n["pontuacao"] for n in notas]
        medias_por_turma[turma_id].append(st.mean(valores))
        desvios_por_turma[turma_id].append(st.stdev(valores))

    resultado: dict[str, dict] = {}
    for turma_id, medias in medias_por_turma.items():
        desvios = desvios_por_turma.get(turma_id, [])
        resultado[turma_id] = {
            "percentil_85": percentil(medias, 85),
            "desvio_padrao_turma": st.stdev(medias) if len(medias) > 1 else 0.0,
            "mediana_desvios": st.median(desvios) if desvios else 0.0,
            "media_turma": st.mean(medias),
            "n_alunos": len(medias),
        }
    return resultado


def _notas_fase2_por_aluno_materia(
    cliente: Client,
    *,
    janela: int,
    aluno_ids: Iterable[str] | None = None,
) -> dict[str, dict[str, list[float]]]:
    """{aluno_id: {materia_id: [notas normalizadas recentes em 0-10]}}.

    Restringido a simulados de **Fase 2** (onde vale a regra do corte por
    matéria). Fase 1 fica de fora porque ela tem nota combinada — não dá pra
    falar "matemática da Fase 1 abaixo de 4" do mesmo jeito.
    `aluno_ids` restringe a varredura (sync incremental); None = todos.
    """
    bruto: dict[str, dict[str, list[tuple[str, float]]]] = defaultdict(lambda: defaultdict(list))
    for linha in _carregar_notas_com_simulado(cliente, aluno_ids=aluno_ids):
        sim = linha.get("simulado") or {}
        if not simulado_entra_no_agregado(sim):
            continue
        if sim.get("tipo") != "fase_2":
            continue
        materia_id = sim.get("materia_id")
        if not materia_id:
            continue
        nota = nota_real(como_float(linha.get("pontuacao")), como_float(sim.get("nota_maxima")))
        if nota is None:
            continue
        bruto[linha["aluno_id"]][materia_id].append(
            (sim.get("data_aplicacao") or "", nota)
        )

    # Ordena por data e fatia pra janela.
    resultado: dict[str, dict[str, list[float]]] = {}
    for aluno_id, por_materia in bruto.items():
        resumo: dict[str, list[float]] = {}
        for materia_id, pares in por_materia.items():
            pares.sort(key=lambda x: x[0])
            recentes = pares[-janela:] if len(pares) > janela else pares
            resumo[materia_id] = [nota for _, nota in recentes]
        resultado[aluno_id] = resumo
    return resultado


def _mapa_codigo_materia(cliente: Client) -> dict[str, str]:
    """{materia_id: codigo} pra traduzir o id da matéria pro slug usado em thresholds."""
    resp = cliente.table("materia").select("id, codigo").execute()
    return {linha["id"]: linha["codigo"] for linha in (resp.data or [])}


def _menor_corte_por_aluno(cliente: Client) -> dict[str, float]:
    """{aluno_id: menor nota_corte entre vestibulares-alvo}.

    Usa o ano letivo mais recente para nota_corte. Se o aluno não tem alvos
    configurados, fica fora do mapa (a função de zona devolve 'cinzenta').
    """
    alvos = cliente.table("vestibular_alvo_aluno").select("aluno_id, vestibular").execute()
    if not (alvos.data or []):
        return {}

    # Mais recente: ano com maior valor de `ano`.
    anos = cliente.table("ano_letivo").select("id, ano").order("ano", desc=True).limit(1).execute()
    if not anos.data:
        return {}
    ano_letivo_id = anos.data[0]["id"]

    cortes_resp = (
        cliente.table("nota_corte_vestibular")
        .select("vestibular, nota_corte")
        .eq("ano_letivo_id", ano_letivo_id)
        .execute()
    )
    cortes = {linha["vestibular"]: como_float(linha["nota_corte"]) for linha in (cortes_resp.data or [])}
    if not cortes:
        return {}

    resultado: dict[str, float] = {}
    por_aluno: dict[str, list[float]] = defaultdict(list)
    for alvo in alvos.data:
        corte = cortes.get(alvo["vestibular"])
        if corte is not None:
            por_aluno[alvo["aluno_id"]].append(corte)
    for aluno_id, lista in por_aluno.items():
        if lista:
            resultado[aluno_id] = min(lista)
    return resultado


# ─── Consultas auxiliares ────────────────────────────────────────────────


def mapa_classificacao(
    cliente: Client, *, aluno_ids: Iterable[str] | None = None
) -> dict[str, dict]:
    """{aluno_id: linha de classificacao_aluno} usado pelas rotas.

    `aluno_ids` restringe a leitura: a ficha de UM aluno não precisa da tabela
    inteira.
    """
    def consulta():
        return cliente.table("classificacao_aluno").select(
            "aluno_id, perfil, tendencia, zona, media_recente, desvio_recente, coef_tendencia, janela_simulados"
        )

    if aluno_ids is None:
        linhas = consulta().execute().data or []
    else:
        ids = list(dict.fromkeys(aluno_ids))
        linhas = []
        for inicio in range(0, len(ids), 200):
            linhas.extend(consulta().in_("aluno_id", ids[inicio : inicio + 200]).execute().data or [])
    return {linha["aluno_id"]: linha for linha in linhas}
