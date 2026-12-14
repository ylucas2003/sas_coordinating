"""Quanto da gravação o aluno SAS assistiu, dentro do SAS (docs/50).

O aluno assiste à gravação na folha da aula, num player do navegador que lê o
arquivo do S3 por um link assinado. O navegador anota os trechos que tocaram de
verdade e os manda a cada ~30 s; aqui eles viram UMA linha por aluno e aula
(`progresso_gravacao_aula`, 0091).

A regra inteira mora aqui, em funções puras, e cada decisão é uma constante:

* **A medida é a união dos trechos** (`juntar`): rever não conta duas vezes, e o
  que foi pulado não conta. O navegador só manda o que tocou com a aba visível,
  o som ligado e no máximo 2x (`web/src/dominio/gravacaoAssistida.ts`).
* **A duração é a do arquivo**, medida pelo servidor (`ffprobe`), nunca a que o
  navegador diz. Sem ela, nada é registrado (`DuracaoDesconhecida`).
* **Um balde limita o ganho** (`aplicar_envio`): enche 2 s por segundo de
  relógio, até 120 s, e cada segundo NOVO de vídeo gasta 1 s. No longo prazo
  ninguém ganha mais que 2x o tempo real, por mais que envie. ⚠️ Não trocar por
  "2 × o tempo desde o último envio + uma folga": a folga somaria a cada envio,
  e com um envio por segundo passariam 62 s de vídeo por segundo (docs/50 §4.2).
* **Conta como assistida a partir de 80%** (`LIMIAR`). Quando cruza, grava
  `assistida_em`, e ele não volta a nulo: a gravação só soma (docs/50 §5.1).
  A folga de 20% cobre a espera do começo da sala, o intervalo e o fim.

O que esta medida NÃO sabe é se havia alguém olhando: é um sinal de que o aluno
assistiu, e não uma prova (docs/50 §4.3).
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from .aulas_ao_vivo import gravacao_da_aula, gravacoes_dos_cursos
from .gravacoes_aula import armazenamento_s3

#: A partir de quanto do vídeo a gravação conta na presença (docs/50 §5.3).
#: Proposta do Claude, a confirmar: a alternativa discutida era 50%.
LIMIAR = 0.8

#: A velocidade máxima que conta. O seletor da tela para aqui.
VELOCIDADE_MAXIMA = 2.0

#: O teto do balde, e o saldo de quem começa: o maior ganho de um envio só.
TETO_DO_SALDO = 120.0

#: Quantos trechos um envio pode trazer. São ~30 s de vídeo por envio; mais que
#: isso é cliente com defeito ou forjado, e a rota recusa (422).
MAXIMO_DE_TRECHOS = 200

#: A validade do link do vídeo. Cobre uma aula inteira com pausas; se vencer no
#: meio, o player pede outro e volta à mesma posição.
VALIDADE_DO_LINK = timedelta(hours=4)

#: As casas decimais guardadas. O navegador manda o fim de um trecho e o
#: começo do seguinte com o MESMO número (a posição do vídeo); arredondados do
#: mesmo jeito, continuam iguais e se juntam sem tolerância nenhuma — uma
#: tolerância deixaria buraco virar vídeo assistido.
_CASAS = 3

Trecho = tuple[float, float]


class DuracaoDesconhecida(Exception):
    """A gravação ainda não tem a duração do arquivo medida (0091)."""


# ─── A regra, pura ───────────────────────────────────────────────────────


def juntar(trechos: list[Trecho]) -> list[Trecho]:
    """Os trechos em ordem, sem sobreposição: os que se tocam viram um só."""
    juntos: list[Trecho] = []
    for ini, fim in sorted(trechos):
        if juntos and ini <= juntos[-1][1]:
            juntos[-1] = (juntos[-1][0], max(juntos[-1][1], fim))
        else:
            juntos.append((ini, fim))
    return juntos


def somar(trechos: list[Trecho]) -> float:
    return sum(fim - ini for ini, fim in trechos)


def _so_o_novo(antigos: list[Trecho], ini: float, fim: float) -> list[Trecho]:
    """O que de [ini, fim] ainda não estava em `antigos` (já juntados)."""
    pedacos: list[Trecho] = []
    cursor = ini
    for a_ini, a_fim in antigos:
        if a_fim <= cursor:
            continue
        if a_ini >= fim:
            break
        if a_ini > cursor:
            pedacos.append((cursor, a_ini))
        cursor = max(cursor, a_fim)
        if cursor >= fim:
            break
    if cursor < fim:
        pedacos.append((cursor, fim))
    return pedacos


def conta_como_assistida(segundos: float, duracao: float) -> bool:
    return duracao > 0 and segundos >= LIMIAR * duracao


def _instante(valor: Any) -> datetime:
    if isinstance(valor, datetime):
        return valor
    return datetime.fromisoformat(str(valor).replace("Z", "+00:00"))


def aplicar_envio(
    atual: dict[str, Any] | None,
    trechos: list[Trecho],
    *,
    posicao: float | None,
    duracao: float,
    agora: datetime,
) -> dict[str, Any]:
    """A linha nova de `progresso_gravacao_aula`, sem `aluno_id` e `aula_id`.

    `atual` é a linha que já existe (ou None, no primeiro envio). Trecho fora do
    vídeo é cortado para dentro dele; o que passar do saldo do balde é
    descartado, sem erro — o navegador não tem o que corrigir.
    """
    antigos = juntar([(float(a), float(b)) for a, b in (atual or {}).get("trechos") or []])
    if atual is None:
        saldo = TETO_DO_SALDO
        primeiro = agora
    else:
        decorrido = max(0.0, (agora - _instante(atual["ultimo_envio_em"])).total_seconds())
        saldo = min(TETO_DO_SALDO, float(atual.get("saldo_segundos") or 0) + VELOCIDADE_MAXIMA * decorrido)
        primeiro = _instante(atual["primeiro_envio_em"])

    base = antigos
    for ini, fim in sorted(trechos):
        ini = round(max(0.0, min(float(ini), duracao)), _CASAS)
        fim = round(max(0.0, min(float(fim), duracao)), _CASAS)
        for p_ini, p_fim in _so_o_novo(base, ini, fim):
            if saldo <= 0:
                break
            p_fim = min(p_fim, round(p_ini + saldo, _CASAS))
            if p_fim <= p_ini:
                continue
            base = juntar([*base, (p_ini, p_fim)])
            saldo -= p_fim - p_ini

    segundos = somar(base)
    ja_assistida = (atual or {}).get("assistida_em")
    assistida_em = ja_assistida or (agora.isoformat() if conta_como_assistida(segundos, duracao) else None)
    if posicao is None:
        ultima_posicao = int((atual or {}).get("ultima_posicao_segundos") or 0)
    else:
        ultima_posicao = int(max(0.0, min(float(posicao), duracao)))

    return {
        "trechos": [[a, b] for a, b in base],
        "segundos_assistidos": int(segundos),
        "ultima_posicao_segundos": ultima_posicao,
        "saldo_segundos": round(max(0.0, saldo), _CASAS),
        "primeiro_envio_em": primeiro.isoformat(),
        "ultimo_envio_em": agora.isoformat(),
        "assistida_em": assistida_em,
    }


# ─── As duas operações das rotas ─────────────────────────────────────────


def _aula_com_gravacao(cliente: Any, aluno_id: str, aula_id: str) -> tuple[dict[str, Any], dict[str, Any] | None] | None:
    """(aula, gravação) se o aluno foi chamado para a aula; None se não foi.

    A presença é a porta, como em `aulas_do_aluno`: aula para a qual o aluno
    não foi chamado responde igual à que não existe. A gravação pode ser None.
    """
    chamado = (
        cliente.table("presenca_aula_ao_vivo_sas")
        .select("entrou")
        .eq("aula_id", aula_id)
        .eq("aluno_id", aluno_id)
        .limit(1)
        .execute()
        .data
    )
    if not chamado:
        return None
    linhas = (
        cliente.table("aula_ao_vivo_sas")
        .select("id,canvas_curso_id,canvas_conferencia_id,salas_juntadas")
        .eq("id", aula_id)
        .limit(1)
        .execute()
        .data
    )
    if not linhas:
        return None
    aula = linhas[0]
    gravacoes = gravacoes_dos_cursos(cliente, {str(aula["canvas_curso_id"])})
    return aula, gravacao_da_aula(aula, gravacoes)


def _progresso(cliente: Any, aluno_id: str, aula_id: str) -> dict[str, Any] | None:
    linhas = (
        cliente.table("progresso_gravacao_aula")
        .select("*")
        .eq("aluno_id", aluno_id)
        .eq("aula_id", aula_id)
        .limit(1)
        .execute()
        .data
    )
    return linhas[0] if linhas else None


def video_da_aula(
    cliente: Any, aluno_id: str, aula_id: str, *, agora: datetime | None = None
) -> dict[str, Any] | None:
    """O link do vídeo e o que o aluno já viu dele. None: aula que não é do
    aluno, ou sem gravação — a rota responde 404 nos dois casos."""
    achado = _aula_com_gravacao(cliente, aluno_id, aula_id)
    if achado is None or achado[1] is None:
        return None
    _, gravacao = achado
    agora = agora or datetime.now(UTC)
    progresso = _progresso(cliente, aluno_id, aula_id) or {}
    return {
        "url": armazenamento_s3.url_assinada(
            gravacao["bucket"], gravacao["chave"], validade_segundos=int(VALIDADE_DO_LINK.total_seconds())
        ),
        "validaAte": (agora + VALIDADE_DO_LINK).isoformat(),
        "duracaoSegundos": gravacao.get("duracao"),
        "limiar": LIMIAR,
        "trechos": progresso.get("trechos") or [],
        "segundosAssistidos": int(progresso.get("segundos_assistidos") or 0),
        "ultimaPosicaoSegundos": int(progresso.get("ultima_posicao_segundos") or 0),
        "assistidaEm": progresso.get("assistida_em"),
    }


def registrar_progresso(
    cliente: Any,
    aluno_id: str,
    aula_id: str,
    trechos: list[Trecho],
    *,
    posicao: float | None,
    agora: datetime | None = None,
) -> dict[str, Any] | None:
    """Junta os trechos novos ao que o aluno já viu e grava. None: aula que não
    é do aluno, ou sem gravação (404).

    ⚠️ Ler e gravar não é atômico: dois envios do MESMO aluno e aula ao mesmo
    tempo (o periódico e o de fechar a aba) podem perder os trechos de um deles
    — no máximo ~30 s de vídeo, que voltam no envio seguinte se o aluno
    continuar vendo. Uma função no banco resolveria; o teste de carga (docs/50
    §9) não mostrou necessidade, e o PostgREST não tem trava por linha.
    """
    achado = _aula_com_gravacao(cliente, aluno_id, aula_id)
    if achado is None or achado[1] is None:
        return None
    _, gravacao = achado
    duracao = gravacao.get("duracao")
    if not duracao:
        raise DuracaoDesconhecida(aula_id)

    linha = aplicar_envio(
        _progresso(cliente, aluno_id, aula_id),
        trechos,
        posicao=posicao,
        duracao=float(duracao),
        agora=agora or datetime.now(UTC),
    )
    cliente.table("progresso_gravacao_aula").upsert(
        {"aluno_id": aluno_id, "aula_id": aula_id, **linha}, on_conflict="aluno_id,aula_id"
    ).execute()
    return {
        "duracaoSegundos": int(duracao),
        "segundosAssistidos": linha["segundos_assistidos"],
        "ultimaPosicaoSegundos": linha["ultima_posicao_segundos"],
        "assistidaEm": linha["assistida_em"],
    }
