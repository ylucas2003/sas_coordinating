#!/usr/bin/env python3
"""Carga única das aulas ao vivo dos alunos SAS e de quem entrou em cada uma (docs/47 §11).

O aluno SAS só tem aula online, em salas BigBlueButton dentro dos cursos do
Canvas. O Canvas não tem relatório de presença (a ferramenta de chamada,
Roll Call, está instalada e nunca foi usada), mas cada sala devolve, em
`GET /courses/:id/conferences`:

  * `attendees`: quem ENTROU na sala, sem hora nem tempo de permanência;
  * `invitees`: quem foi chamado e NÃO entrou. Não é a lista de convidados
    inteira: os dois são disjuntos, e `users` é a união deles, que é a turma da
    sala (conferido nas 284 salas em 04/12/2026).

Este script lê as salas dos dez cursos SAS de 2026, junta as que eram a mesma
aula e grava uma linha por aula em `aula_ao_vivo_sas` e uma linha por aluno
chamado em `presenca_aula_ao_vivo_sas` (0087). É CARGA ÚNICA, por decisão de
08/12/2026: nada aqui roda sozinho, e aula nova depois da carga não entra.

O que vira aula, e o que não vira:

  * sala que não chamou nenhum aluno SAS → fora (teste do professor, ou
    laboratório de quem não é aluno SAS);
  * sala com título de teste ("Teste", "… Conference", "AINDA NÃO DISPONÍVEL")
    em que nenhum aluno SAS entrou → fora. Com aluno dentro, é aula, porque o
    título engana: "Aula 26 - Álgebra: Teste de Raízes Racionais" é aula;
  * sala nunca aberta, ou sem hora de fim (ainda em andamento) → fora: a lista
    de quem entrou ainda pode crescer;
  * salas do mesmo curso, do mesmo dia (no fuso da escola) e com o mesmo
    título → UMA aula. O professor às vezes abre uma segunda sala, e os alunos
    se dividem entre as duas. Dia de início, e não a data escrita no título:
    professor reaproveita título, e "AULA 08 - 29/05" aconteceu de novo em
    12/06;
  * sala em que ninguém entrou e que tem título de aula (um tira-dúvidas vazio,
    por exemplo) → É aula, com todo mundo `entrou = false`. Isso é dado.

Os alunos são achados pelo `canvas_user_id`, que já está em `aluno` desde a
carga de 04/12/2026, e SÓ entre os de `populacao = 'sas'`: uma conta do Ari de
Sá que entre numa sala conta como "de fora", e nunca ganha linha de presença.

Sem `--aplicar`, só diz o que faria. A saída tem contagens, nunca título nem
nome: o título do laboratório de redação traz o nome do aluno, e o stdout do
servidor é log (ver `carregar_alunos_sas.py`).

Rodar de novo atualiza as mesmas linhas, pela sala que dá o nome à aula
(`canvas_conferencia_id`) e pelo par aula e aluno: não duplica nada. Linha que
já está no banco e que a carga não reconhece fica como está, e a saída diz
quantas são. As aulas entram numa requisição só; a presença, em trechos de
`TRECHO_DA_PRESENCA`. Se algo cair no meio, rodar de novo termina o trabalho.

Uso (a partir de api/, ou no servidor, dentro do container da API, que tem o
token do Canvas):
    python -m scripts.carregar_presenca_aulas_sas            # ensaio
    python -m scripts.carregar_presenca_aulas_sas --aplicar  # grava

    ssh <vps> 'cd /opt/sas/infra/vps && docker compose exec -T api python -m scripts.carregar_presenca_aulas_sas'
"""

from __future__ import annotations

import argparse
import asyncio
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

from app.populacao import POPULACAO_SAS

#: O dia de uma aula é o dia em Fortaleza, como o da missão do dia
#: (`app/banco/missao.py`). Uma aula das 21h30 já é o dia seguinte em UTC.
FUSO_DA_ESCOLA = ZoneInfo("America/Fortaleza")


@dataclass(frozen=True)
class Curso:
    #: Nulo no Preparatório, que tem todas as matérias: lá ela vem do título.
    materia: str | None
    para_quem: str


#: Os cursos do Canvas onde os alunos SAS tiveram aula em 2026, levantados em
#: 04/12/2026 a partir das matrículas dos 283 alunos da planilha.
CURSOS: dict[str, Curso] = {
    # 1º semestre: um curso por turma e matéria, com o mesmo conteúdo em
    # horários diferentes. Conferido nas salas: só entram alunos da turma do
    # nome do curso, mais o aluno que o Canvas e a planilha põem em turmas
    # diferentes (docs/47 §6.12).
    "582": Curso("Matemática", "turma_1"),
    "583": Curso("Física", "turma_1"),
    "584": Curso("Química", "turma_1"),
    "588": Curso("Matemática", "turma_2"),
    "589": Curso("Física", "turma_2"),
    "590": Curso("Química", "turma_2"),
    # 2º semestre: as turmas juntas, uma sala por aula, uma section só.
    "691": Curso("Matemática", "as_duas_turmas"),
    "692": Curso("Física", "as_duas_turmas"),
    "693": Curso("Química", "as_duas_turmas"),
    # Preparatório: resoluções de simulado, Inglês e Redação, e o título diz
    # "Turma 1 e 2".
    "581": Curso(None, "as_duas_turmas"),
}

#: Salas que eram a mesma aula de outra, mas com título diferente: a regra do
#: mesmo título não as pega. Sala daqui → sala da aula. Achadas a olho nas 284
#: salas de 2026 (docs/47 §11.3).
SALAS_JUNTADAS_A_MAO: dict[str, str] = {
    # 589, 09/03: "AINDA NÃO DISPONÍVEL" ficou aberta 3 minutos, e os alunos
    # entraram nela antes de abrir a sala da Aula 01 de Física 2, logo depois.
    "14450": "14485",
    # 581, 23/05: duas salas para a resolução de Inglês do Simulado 02. Na
    # "10:00" nenhum aluno entrou; a aula foi na "10:30 (2)".
    "14946": "14948",
}

#: `ClienteCanvas.listar_conferencias` pede uma página de 100 e não pagina.
#: Um curso que chegue a 100 salas pode ter mais, e a carga seria parcial sem
#: erro nenhum. O maior de 2026 tem 47.
MAXIMO_DE_SALAS_POR_CURSO = 100

#: Linhas de presença por requisição. São ~60 mil ao todo.
TRECHO_DA_PRESENCA = 1000

_MATERIAS_NO_TITULO = (
    ("quimica", "Química"),
    ("fisica", "Física"),
    ("matematica", "Matemática"),
    ("ingles", "Inglês"),
    ("redacao", "Redação"),
)
_TITULO_DE_TESTE = re.compile(r"\bteste?\b|\bconference\b|ainda nao disponivel")


class ErroDeCarga(Exception):
    """Algo no Canvas mudou de um jeito que este script não sabe tratar."""


def sem_acento(texto: str) -> str:
    sem = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return " ".join(sem.lower().split())


def tipo_da_sala(titulo: str) -> str:
    texto = sem_acento(titulo)
    if "tira-duvida" in texto or "tira duvida" in texto:
        return "tira_duvidas"
    if "laboratorio de redacao" in texto:
        return "laboratorio_de_redacao"
    if "resolucao" in texto and "simulado" in texto:
        return "resolucao_de_simulado"
    return "aula"


def parece_teste(titulo: str) -> bool:
    return bool(_TITULO_DE_TESTE.search(sem_acento(titulo)))


def materia_pelo_titulo(titulo: str) -> str | None:
    texto = sem_acento(titulo)
    return next((nome for chave, nome in _MATERIAS_NO_TITULO if chave in texto), None)


def conferir_tamanho(curso_id: str, salas: list[dict[str, Any]]) -> None:
    if len(salas) >= MAXIMO_DE_SALAS_POR_CURSO:
        raise ErroDeCarga(
            f"o curso {curso_id} devolveu {len(salas)} salas, o tamanho da página: pode ter"
            " mais, e a carga ficaria parcial. Pagine `listar_conferencias` antes."
        )


def _instante(texto: str) -> datetime:
    return datetime.fromisoformat(texto.replace("Z", "+00:00"))


def _ids(sala: dict[str, Any], *campos: str) -> set[str]:
    return {str(i) for campo in campos for i in (sala.get(campo) or [])}


@dataclass
class Aula:
    canvas_conferencia_id: str
    salas_juntadas: list[str]
    canvas_curso_id: str
    titulo: str
    materia: str | None
    tipo: str
    para_quem: str
    iniciada_em: str
    encerrada_em: str | None
    entraram_de_fora: int
    #: aluno_id → entrou
    presenca: dict[str, bool]

    def linha(self) -> dict[str, Any]:
        """A linha de `aula_ao_vivo_sas`. `carregada_em` fica fora: é a data
        da primeira carga, e rodar de novo não a muda."""
        return {
            "canvas_conferencia_id": self.canvas_conferencia_id,
            "salas_juntadas": self.salas_juntadas,
            "canvas_curso_id": self.canvas_curso_id,
            "titulo": self.titulo,
            "materia": self.materia,
            "tipo": self.tipo,
            "para_quem": self.para_quem,
            "iniciada_em": self.iniciada_em,
            "encerrada_em": self.encerrada_em,
            "entraram_de_fora": self.entraram_de_fora,
        }


@dataclass
class Plano:
    aulas: list[Aula] = field(default_factory=list)
    salas_lidas: int = 0
    #: motivo → quantas salas não viraram aula
    fora: Counter = field(default_factory=Counter)
    salas_juntadas: int = 0


@dataclass
class _Sala:
    curso_id: str
    bruta: dict[str, Any]
    id: str
    inicio: datetime
    alunos_chamados: set[str]
    alunos_que_entraram: set[str]
    de_fora_que_entraram: set[str]


def montar_plano(
    salas_por_curso: dict[str, list[dict[str, Any]]],
    aluno_por_canvas: dict[str, str],
) -> Plano:
    """Das salas do Canvas às aulas. Função pura: é aqui que mora a regra.

    `aluno_por_canvas` leva o `canvas_user_id` de cada aluno SAS ao `aluno.id`.
    """
    plano = Plano()
    salas: list[_Sala] = []
    for curso_id, brutas in salas_por_curso.items():
        for bruta in brutas:
            plano.salas_lidas += 1
            if not bruta.get("started_at"):
                plano.fora["nunca aberta"] += 1
                continue
            if not bruta.get("ended_at"):
                plano.fora["ainda sem hora de fim"] += 1
                continue
            entraram = _ids(bruta, "attendees")
            # `users` já é a união dos outros dois; os três juntos protegem
            # contra uma resposta que traga só parte deles.
            chamados = _ids(bruta, "users", "invitees", "attendees")
            alunos_chamados = {aluno_por_canvas[c] for c in chamados if c in aluno_por_canvas}
            alunos_que_entraram = {aluno_por_canvas[c] for c in entraram if c in aluno_por_canvas}
            if not alunos_chamados:
                plano.fora["sem aluno SAS chamado"] += 1
                continue
            if not alunos_que_entraram and parece_teste(bruta.get("title") or ""):
                plano.fora["teste, sem aluno SAS dentro"] += 1
                continue
            salas.append(
                _Sala(
                    curso_id=curso_id,
                    bruta=bruta,
                    id=str(bruta["id"]),
                    inicio=_instante(bruta["started_at"]),
                    alunos_chamados=alunos_chamados,
                    alunos_que_entraram=alunos_que_entraram,
                    de_fora_que_entraram={c for c in entraram if c not in aluno_por_canvas},
                )
            )

    def chave_propria(sala: _Sala) -> tuple[str, str, str]:
        dia = sala.inicio.astimezone(FUSO_DA_ESCOLA).date().isoformat()
        return (sala.curso_id, dia, sem_acento(sala.bruta.get("title") or ""))

    por_id = {sala.id: sala for sala in salas}
    grupos: dict[tuple[str, str, str], list[_Sala]] = defaultdict(list)
    for sala in salas:
        destino = SALAS_JUNTADAS_A_MAO.get(sala.id)
        if destino is None:
            grupos[chave_propria(sala)].append(sala)
            continue
        if destino not in por_id:
            raise ErroDeCarga(
                f"a sala {sala.id} é para ser juntada à {destino}, que não veio do Canvas"
                " ou não virou aula. Confira SALAS_JUNTADAS_A_MAO antes de carregar."
            )
        grupos[chave_propria(por_id[destino])].append(sala)

    for grupo in grupos.values():
        # A sala que dá o nome à aula é a que teve mais alunos; no empate, a
        # primeira a abrir. Sala juntada à mão nunca dá o nome: ela é a sala
        # provisória ou a vazia, e a aula é a de destino, mesmo que a provisória
        # tenha aberto antes com tantos alunos quanto.
        grupo.sort(
            key=lambda s: (
                s.id in SALAS_JUNTADAS_A_MAO,
                -len(s.alunos_que_entraram),
                s.inicio,
                s.id,
            )
        )
        principal = grupo[0]
        plano.salas_juntadas += len(grupo) - 1
        curso = CURSOS[principal.curso_id]
        titulo = " ".join((principal.bruta.get("title") or "").split())
        tipo = tipo_da_sala(titulo)
        chamados = set().union(*(s.alunos_chamados for s in grupo))
        entraram = set().union(*(s.alunos_que_entraram for s in grupo))
        fins = [_instante(s.bruta["ended_at"]) for s in grupo]
        plano.aulas.append(
            Aula(
                canvas_conferencia_id=principal.id,
                salas_juntadas=sorted((s.id for s in grupo[1:]), key=int),
                canvas_curso_id=principal.curso_id,
                titulo=titulo,
                materia=curso.materia or materia_pelo_titulo(titulo),
                tipo=tipo,
                para_quem="um_aluno" if tipo == "laboratorio_de_redacao" else curso.para_quem,
                iniciada_em=min(s.inicio for s in grupo).isoformat(),
                encerrada_em=max(fins).isoformat(),
                entraram_de_fora=len(set().union(*(s.de_fora_que_entraram for s in grupo))),
                presenca={aluno: aluno in entraram for aluno in sorted(chamados)},
            )
        )

    plano.aulas.sort(key=lambda a: (a.iniciada_em, a.canvas_conferencia_id))
    return plano


def _ler_alunos_sas(cliente) -> dict[str, str]:
    """`canvas_user_id` → `aluno.id`, dos alunos SAS ativos e inativos: quem
    saiu da planilha depois também esteve nas aulas."""
    linhas = (
        cliente.table("aluno")
        .select("id, canvas_user_id")
        .eq("populacao", POPULACAO_SAS)
        .execute()
        .data
        or []
    )
    return {str(l["canvas_user_id"]): str(l["id"]) for l in linhas if l.get("canvas_user_id")}


def _aulas_no_banco(cliente) -> dict[str, str]:
    """`canvas_conferencia_id` → `id` do que já está em `aula_ao_vivo_sas`."""
    linhas = (
        cliente.table("aula_ao_vivo_sas").select("id, canvas_conferencia_id").execute().data or []
    )
    return {str(l["canvas_conferencia_id"]): str(l["id"]) for l in linhas}


def aplicar_plano(cliente, plano: Plano) -> None:
    if not plano.aulas:
        return
    # Uma requisição, um INSERT … ON CONFLICT: as aulas entram todas ou nenhuma.
    cliente.table("aula_ao_vivo_sas").upsert(
        [aula.linha() for aula in plano.aulas], on_conflict="canvas_conferencia_id"
    ).execute()
    id_da_aula = _aulas_no_banco(cliente)
    presenca = [
        {"aula_id": id_da_aula[aula.canvas_conferencia_id], "aluno_id": aluno_id, "entrou": entrou}
        for aula in plano.aulas
        for aluno_id, entrou in aula.presenca.items()
    ]
    for inicio in range(0, len(presenca), TRECHO_DA_PRESENCA):
        cliente.table("presenca_aula_ao_vivo_sas").upsert(
            presenca[inicio : inicio + TRECHO_DA_PRESENCA], on_conflict="aula_id,aluno_id"
        ).execute()


def _relatar(plano: Plano, *, aplicar: bool, ja_no_banco: dict[str, str], alunos_sas: int) -> None:
    verbo = "Gravado" if aplicar else "Ensaio (nada foi gravado)"
    linhas_de_presenca = [e for aula in plano.aulas for e in aula.presenca.values()]
    alunos_com_aula = {a for aula in plano.aulas for a in aula.presenca}
    planejadas = {a.canvas_conferencia_id for a in plano.aulas}
    novas = len(planejadas - set(ja_no_banco))
    juntadas = {s for a in plano.aulas for s in a.salas_juntadas}
    nao_reconhecidas = len(set(ja_no_banco) - planejadas - juntadas)
    por_quem = Counter(a.para_quem for a in plano.aulas)
    por_tipo = Counter(a.tipo for a in plano.aulas)

    print(f"{verbo}:")
    print(f"  salas lidas no Canvas: {plano.salas_lidas}, em {len(CURSOS)} cursos")
    print(f"  salas que não viraram aula: {sum(plano.fora.values())}")
    for motivo, n in sorted(plano.fora.items()):
        print(f"    {motivo}: {n}")
    print(f"  salas juntadas a outra da mesma aula: {plano.salas_juntadas}")
    print(f"  aulas: {len(plano.aulas)} (novas: {novas}, já no banco: {len(plano.aulas) - novas})")
    print("    para quem: " + " · ".join(f"{k} {por_quem[k]}" for k in sorted(por_quem)))
    print("    tipo: " + " · ".join(f"{k} {por_tipo[k]}" for k in sorted(por_tipo)))
    print(
        f"  presença: {len(linhas_de_presenca)} linhas, {sum(linhas_de_presenca)} com entrou,"
        f" de {len(alunos_com_aula)} alunos SAS"
    )
    print(f"  alunos SAS no banco sem nenhuma aula: {alunos_sas - len(alunos_com_aula)}")
    print(f"  aulas no banco que esta carga não reconhece: {nao_reconhecidas} (ficam como estão)")


def carregar(cliente, salas_por_curso: dict[str, list[dict[str, Any]]], *, aplicar: bool) -> int:
    aluno_por_canvas = _ler_alunos_sas(cliente)
    if not aluno_por_canvas:
        # Sem eles, toda sala cairia em "sem aluno SAS chamado" e a carga
        # gravaria zero aulas dizendo que deu certo.
        print(
            "PARADO: nenhum aluno SAS com canvas_user_id no banco. Nada foi gravado.",
            file=sys.stderr,
        )
        return 2
    try:
        plano = montar_plano(salas_por_curso, aluno_por_canvas)
    except ErroDeCarga as erro:
        print(f"PARADO: {erro} Nada foi gravado.", file=sys.stderr)
        return 2

    ja_no_banco = _aulas_no_banco(cliente)
    if aplicar:
        aplicar_plano(cliente, plano)
    _relatar(
        plano,
        aplicar=aplicar,
        ja_no_banco=ja_no_banco,
        alunos_sas=len(set(aluno_por_canvas.values())),
    )
    if not aplicar:
        print("\nPara gravar, rode de novo com --aplicar.")
    return 0


async def ler_salas_do_canvas() -> dict[str, list[dict[str, Any]]]:
    from app.canvas_sync.cliente import ClienteCanvas
    from app.config import get_settings

    settings = get_settings()
    salas: dict[str, list[dict[str, Any]]] = {}
    async with ClienteCanvas(
        base_url=settings.canvas_base_url, token=settings.canvas_api_token
    ) as canvas:
        for curso_id in CURSOS:
            lista = await canvas.listar_conferencias(curso_id)
            conferir_tamanho(curso_id, lista)
            salas[curso_id] = lista
    return salas


def main() -> int:
    p = argparse.ArgumentParser(
        description="Carga única da presença nas aulas ao vivo SAS (docs/47 §11)."
    )
    p.add_argument("--aplicar", action="store_true", help="grava; sem isto, só ensaia")
    args = p.parse_args()

    from dotenv import load_dotenv

    # Só rodando como script (tests/test_scripts_sem_efeito_no_import.py).
    load_dotenv()
    from app.supabase_client import get_supabase

    try:
        salas = asyncio.run(ler_salas_do_canvas())
    except ErroDeCarga as erro:
        print(f"PARADO: {erro} Nada foi gravado.", file=sys.stderr)
        return 2
    return carregar(get_supabase(), salas, aplicar=args.aplicar)


if __name__ == "__main__":
    sys.exit(main())
