"""As aulas ao vivo do aluno SAS e a presença dele nelas — a aba Aulas (docs/47 §12).

O dado nasce da carga do Canvas (`scripts/carregar_presenca_aulas_sas.py`,
migration 0087): uma linha por aula em `aula_ao_vivo_sas` e uma por aluno
CHAMADO em `presenca_aula_ao_vivo_sas`. Aqui só se lê, e só o que é do aluno do
token.

As decisões, e cada uma é uma linha daqui:

* **A aula do aluno é a aula para a qual ele foi chamado** — a que tem linha de
  presença dele, com `entrou` verdadeiro ou falso. O laboratório de redação de
  outro aluno e o tira-dúvidas da outra turma não aparecem: não são dele, e o
  título do laboratório leva o nome de quem foi atendido (docs/47 §11.3).
* **A conta é "assistiu, sobre chamado", e o tira-dúvidas fica FORA** (desenho de
  08/12, docs/47 §12.2). É opcional: contá-lo puniria quem não precisou de
  ajuda. Ele aparece no calendário e tem a contagem dele, à parte.
* **Assistiu é ao vivo OU pela gravação** (docs/50 §5.2): a aula separa os dois
  (decisão do usuário, 11/12/2026), e o ao vivo vence — quem entrou e depois
  reviu conta como ao vivo. A gravação conta quando a regra de
  `app/gravacao_assistida.py` gravou `assistida_em`; aqui só se lê.
* **A faixa da tela é a conta do MÊS que o calendário mostra** (pedido do
  usuário em 11/12, docs/47 §12.2), e por isso a conta vem também por mês, no
  fuso da escola — o mesmo em que o front põe a aula no dia do calendário.
* **A gravação é o arquivo que o pipeline guardou no S3** (`aula_gravacao`,
  0034/0035), casada pela conferência do Canvas — a principal OU uma das salas
  juntadas, porque o professor pode ter gravado justamente na sala que a carga
  não escolheu como principal. O link do YouTube saiu da tela do aluno: quem
  assiste por lá não é contado, e dois caminhos para a mesma aula seriam uma
  injustiça (docs/50 §5.6).

⚠️ Não existe aula futura aqui. O Canvas só cria a sala quando a aula começa
(docs/47 §11.1), então "próxima aula" não tem fonte — a tela diz isso em vez de
inventar um cronograma.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from .banco.missao import FUSO_DA_ESCOLA

#: A ordem das matérias na faixa de presença: a da grade do curso. Matéria fora
#: daqui (ou nula, que a carga deixa quando o título não diz) vem no fim.
ORDEM_DAS_MATERIAS = ("Matemática", "Física", "Química", "Inglês", "Redação")

#: O tipo que fica fora da conta da presença.
TIPO_FORA_DA_CONTA = "tira_duvidas"

#: O que o pipeline de gravação considera vídeo pronto (`gravacoes_aula/consulta.py`).
#: O arquivo já está no S3 desde o status `composto`; exigir o fim do pipeline
#: é não mostrar ao aluno uma aula que a coordenação ainda vê "em andamento".
_STATUS_PUBLICADOS = ("publicado", "publicado_sem_confirmacao")

#: Os três estados de uma aula para o aluno (docs/50 §5.2).
AO_VIVO = "ao_vivo"
GRAVACAO = "gravacao"
NAO_ASSISTIU = "nao_assistiu"

_CAMPOS_DA_AULA = "id,canvas_conferencia_id,salas_juntadas,canvas_curso_id,titulo,materia,tipo,iniciada_em,encerrada_em"


def gravacoes_dos_cursos(cliente: Any, cursos: set[str]) -> dict[tuple[str, str], dict[str, Any]]:
    """{(curso, conferência): {bucket, chave, duracao}} dos vídeos prontos nesses
    cursos e que estão no S3.

    `duracao` é a do ARQUIVO (0091), e pode ser nula até alguém medir
    (`scripts/medir_duracao_gravacoes.py`): o vídeo toca, mas o progresso não é
    registrado sem ela.
    """
    if not cursos:
        return {}
    linhas = (
        cliente.table("aula_gravacao")
        .select("curso_id,conferencia_id,s3_bucket,s3_chave_composto,duracao_video_segundos")
        .in_("curso_id", sorted(cursos))
        .in_("status", list(_STATUS_PUBLICADOS))
        .execute()
        .data
        or []
    )
    return {
        (str(g["curso_id"]), str(g["conferencia_id"])): {
            "bucket": g["s3_bucket"],
            "chave": g["s3_chave_composto"],
            "duracao": g.get("duracao_video_segundos"),
        }
        for g in linhas
        if g.get("s3_bucket") and g.get("s3_chave_composto")
    }


def gravacao_da_aula(
    aula: dict[str, Any], gravacoes: dict[tuple[str, str], dict[str, Any]]
) -> dict[str, Any] | None:
    """A gravação da aula: a da sala principal, senão a de uma sala juntada."""
    curso = str(aula["canvas_curso_id"])
    salas = [str(aula["canvas_conferencia_id"]), *(str(s) for s in aula.get("salas_juntadas") or [])]
    return next((gravacoes[(curso, s)] for s in salas if (curso, s) in gravacoes), None)


def situacao_da_aula(entrou: bool, assistida_em: str | None) -> str:
    """Ao vivo vence; depois, a gravação que já conta; senão, não assistiu."""
    if entrou:
        return AO_VIVO
    if assistida_em:
        return GRAVACAO
    return NAO_ASSISTIU


def _ordem_da_materia(materia: str | None) -> int:
    return ORDEM_DAS_MATERIAS.index(materia) if materia in ORDEM_DAS_MATERIAS else len(ORDEM_DAS_MATERIAS)


def entra_na_conta(tipo: str, encerrada_em: Any) -> bool:
    """A aula entra na conta da presença? É a regra ÚNICA: a aba Aulas do aluno
    (`resumir_presenca`) e a frequência da coordenação SAS
    (`app/coordenacao_sas.py`) perguntam aqui, e a coordenação vê de um aluno o
    mesmo número que ele vê (docs/47 §12.2, §14).

    Só aula encerrada conta: a carga de hoje só grava sala encerrada, mas a
    regra fica aqui para o dia em que houver sincronização contínua e uma aula
    em andamento (desenho de 08/12: "a aula em andamento entra quando termina").
    O tira-dúvidas fica fora: é opcional, e contá-lo puniria quem não precisou.
    """
    return bool(encerrada_em) and tipo != TIPO_FORA_DA_CONTA


def _contagem(aulas: list[dict[str, Any]]) -> dict[str, int]:
    """Ao vivo (`entrou`), pela gravação, e os dois juntos (`assistiu`)."""
    ao_vivo = sum(1 for a in aulas if a["situacao"] == AO_VIVO)
    gravacao = sum(1 for a in aulas if a["situacao"] == GRAVACAO)
    return {"entrou": ao_vivo, "gravacao": gravacao, "assistiu": ao_vivo + gravacao, "total": len(aulas)}


def resumir_presenca(aulas: list[dict[str, Any]]) -> dict[str, Any]:
    """A conta da faixa "Sua presença", a partir das aulas já montadas.

    O que entra na conta é `entra_na_conta`; o tira-dúvidas encerrado tem a
    contagem dele, à parte. `entrou` continua sendo o AO VIVO, com o mesmo
    sentido de antes da 0091; a presença é `assistiu` (ao vivo + gravação).
    """
    encerradas = [a for a in aulas if a["encerradaEm"]]
    na_conta = [a for a in encerradas if entra_na_conta(a["tipo"], a["encerradaEm"])]
    tira_duvidas = [a for a in encerradas if a["tipo"] == TIPO_FORA_DA_CONTA]

    por_materia: dict[str | None, list[dict[str, Any]]] = {}
    for aula in na_conta:
        por_materia.setdefault(aula["materia"], []).append(aula)

    return {
        **_contagem(na_conta),
        "porMateria": [
            {"materia": materia, **_contagem(lista)}
            for materia, lista in sorted(por_materia.items(), key=lambda par: _ordem_da_materia(par[0]))
        ],
        "tiraDuvidas": _contagem(tira_duvidas),
    }


def mes_da_escola(instante: str) -> str:
    """O mês, na escola, em que esse instante cai: '2026-11'.

    É o fuso da escola, e não o UTC do banco: a aula das 21h30 do dia 30, em
    Fortaleza, já é dia 1º em UTC, e cairia no mês seguinte ao do calendário
    (que põe a aula no dia pelo mesmo fuso, `dominio/aulasAoVivo.ts::diaDaEscola`).
    """
    return datetime.fromisoformat(instante).astimezone(FUSO_DA_ESCOLA).strftime("%Y-%m")


def presenca_por_mes(aulas: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """{'2026-11': a conta de `resumir_presenca` só com as aulas daquele mês}.

    Mês sem aula não tem chave: a tela já diz "nenhuma aula em {mês}". A
    gravação conta no mês da AULA, e não no mês em que foi assistida (docs/50
    §5.4): é a aula que o aluno recuperou.
    """
    por_mes: dict[str, list[dict[str, Any]]] = {}
    for aula in aulas:
        por_mes.setdefault(mes_da_escola(aula["iniciadaEm"]), []).append(aula)
    return {mes: resumir_presenca(lista) for mes, lista in sorted(por_mes.items())}


def _progresso_do_aluno(cliente: Any, aluno_id: str) -> dict[str, dict[str, Any]]:
    """{aula_id: a linha de progresso}. Uma linha por aula que o aluno começou a
    ver — no máximo as ~270 aulas dele, e nunca as de outro aluno."""
    linhas = (
        cliente.table("progresso_gravacao_aula")
        .select("aula_id,segundos_assistidos,ultima_posicao_segundos,assistida_em")
        .eq("aluno_id", aluno_id)
        .execute()
        .data
        or []
    )
    return {str(p["aula_id"]): p for p in linhas}


def _gravacao_para_o_aluno(gravacao: dict[str, Any] | None, progresso: dict[str, Any] | None) -> dict[str, Any] | None:
    if gravacao is None:
        return None
    progresso = progresso or {}
    return {
        "duracaoSegundos": gravacao.get("duracao"),
        "segundosAssistidos": int(progresso.get("segundos_assistidos") or 0),
        "ultimaPosicaoSegundos": int(progresso.get("ultima_posicao_segundos") or 0),
        "assistidaEm": progresso.get("assistida_em"),
    }


def aulas_do_aluno(cliente: Any, aluno_id: str) -> dict[str, Any]:
    """As aulas para as quais o aluno foi chamado, com a presença, a gravação e
    quanto dela ele já viu.

    Leituras pequenas, e não um `in_` com os ids das aulas: um aluno do semestre
    inteiro tem ~270 aulas, e 270 uuids na URL do PostgREST beiram o limite de
    linha de requisição. A tabela de aulas inteira tem o mesmo tamanho (uma
    linha por aula, não por aluno), então lê-la toda custa o mesmo e não tem
    teto escondido — sem paginação, como o resto do projeto (CLAUDE.md,
    armadilha 2). O progresso é só o do aluno, pela chave.
    """
    presencas = (
        cliente.table("presenca_aula_ao_vivo_sas")
        .select("aula_id,entrou")
        .eq("aluno_id", aluno_id)
        .execute()
        .data
        or []
    )
    entrou_por_aula = {str(p["aula_id"]): bool(p["entrou"]) for p in presencas}
    if not entrou_por_aula:
        return {"aulas": [], "presenca": resumir_presenca([]), "presencaPorMes": {}}

    todas = cliente.table("aula_ao_vivo_sas").select(_CAMPOS_DA_AULA).execute().data or []
    do_aluno = [a for a in todas if str(a["id"]) in entrou_por_aula]
    gravacoes = gravacoes_dos_cursos(cliente, {str(a["canvas_curso_id"]) for a in do_aluno})
    progresso = _progresso_do_aluno(cliente, aluno_id)

    def montar(a: dict[str, Any]) -> dict[str, Any]:
        id_ = str(a["id"])
        entrou = entrou_por_aula[id_]
        dele = progresso.get(id_)
        return {
            "id": id_,
            "titulo": a["titulo"],
            "materia": a.get("materia"),
            "tipo": a["tipo"],
            "iniciadaEm": a["iniciada_em"],
            "encerradaEm": a.get("encerrada_em"),
            "entrou": entrou,
            # A situação lê o progresso mesmo se a gravação sumiu depois: o que
            # já contou continua contando (docs/50 §5.1, "a gravação só soma").
            "situacao": situacao_da_aula(entrou, (dele or {}).get("assistida_em")),
            "gravacao": _gravacao_para_o_aluno(gravacao_da_aula(a, gravacoes), dele),
        }

    aulas = sorted((montar(a) for a in do_aluno), key=lambda a: (a["iniciadaEm"], a["id"]))
    return {"aulas": aulas, "presenca": resumir_presenca(aulas), "presencaPorMes": presenca_por_mes(aulas)}
