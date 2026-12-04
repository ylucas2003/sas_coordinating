#!/usr/bin/env python3
"""Carrega os alunos SAS da lista da coordenação no banco (docs/47 §6.12, §8.8).

Quem é aluno SAS, e em que turma, vem SÓ da planilha da coordenação ("Programa
ITA _ IME - Turmas", decisão de 03/12/2026). Ela não tem id nenhum: o casamento
de cada nome com a conta do Canvas é feito fora daqui, em `exportacoes/`
(fora do git, porque são dados de menores), e o que chega a este script já é a
lista casada — nome, turma e `canvas_user_id`.

O `canvas_user_id` é a chave, e não o nome nem a matrícula, porque é por ele
que o login acha o aluno (`routes/auth_canvas.py::_aluno_do_canvas`): o aluno
SAS entra pelo Canvas, como o do Ari de Sá.

⚠️ **A matrícula do aluno SAS NÃO é o SIS id do Canvas.** No Ari de Sá o SIS id
é o RA, e `aluno.matricula` o guarda (0001). Nos alunos SAS o SIS id é o CPF —
conferido pelo dígito verificador em 03/12/2026 —, e gravá-lo traria o CPF de
282 menores para uma base que hoje não tem CPF nenhum, sem uso: nada no SAS lê
a matrícula desses alunos. Ela é `sas-canvas-<canvas_user_id>`, que é única,
estável e diz de onde veio. Se um dia uma integração precisar do SIS id, ele
continua no Canvas.

O que o script faz com a lista:

  * aluno novo → INSERT, com `populacao = 'sas'` e a turma;
  * aluno SAS que já existe → atualiza nome e turma, e reativa se estava
    inativo. Vale o que a planilha diz;
  * aluno SAS ativo que SAIU da lista → `ativo = false`. A linha fica, como a do
    Ari de Sá (0001: "mantemos a linha para preservar histórico");
  * `canvas_user_id` que já é de um aluno do **Ari de Sá** → o script PARA antes
    de escrever qualquer coisa. Converter alguém de população muda tudo o que
    ele vê e o tira das listas da coordenação do Ari de Sá; não é decisão de
    script.

Sem `--aplicar`, só diz o que faria. A saída tem contagens e `canvas_user_id`,
nunca nome: o stdout do servidor é log (ver `criar_coordenador.py`).

Os novos entram numa requisição só, que o Postgres executa como um INSERT só:
ou entram todos, ou nenhum. Atualizar e desativar vêm depois, uma requisição por
linha. Se algo cair no meio, rodar de novo termina o trabalho, porque o script
compara com o banco a cada vez.

Uso (a partir de api/):
    # Local: reduz a exportação aos três campos, sem CPF, e-mail nem login.
    python -m scripts.carregar_alunos_sas --reduzir exportacoes/acessos-alunos-sas-AAAA-MM-DD.json > lista.json

    # No servidor, a lista chega por stdin, sem arquivo no container:
    python -m scripts.carregar_alunos_sas --entrada - < lista.json             # ensaio
    python -m scripts.carregar_alunos_sas --entrada - --aplicar < lista.json   # grava
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from app.populacao import POPULACAO_SAS

#: As turmas que existem, com o rótulo da planilha. Mesmos valores do CHECK de
#: `aluno.turma_sas` (0083) e de `routes/coordenacao_sas.py::TURMAS_SAS`.
TURMAS: dict[str, int] = {"Turma 1": 1, "Turma 2": 2}

#: Quantos ids por `in.(...)`: é a URL do PostgREST, e um trecho de 200 é o que
#: `routes/cadastro_canvas.py` já usa.
TRECHO_DO_IN = 200

PREFIXO_DA_MATRICULA = "sas-canvas-"


def matricula_sas(canvas_user_id: str) -> str:
    """A matrícula de um aluno SAS: não é o SIS id, que é o CPF (ver o topo)."""
    return f"{PREFIXO_DA_MATRICULA}{canvas_user_id}"


@dataclass(frozen=True)
class AlunoDaLista:
    canvas_user_id: str
    nome: str
    turma: int


def _turma(valor: Any) -> int | None:
    if isinstance(valor, bool):
        return None
    if isinstance(valor, int):
        return valor if valor in TURMAS.values() else None
    if isinstance(valor, str):
        texto = valor.strip()
        if texto in TURMAS:
            return TURMAS[texto]
        if texto.isdigit() and int(texto) in TURMAS.values():
            return int(texto)
    return None


def ler_lista(dados: Any) -> list[AlunoDaLista]:
    """Valida a lista inteira ANTES de qualquer consulta ao banco.

    Aceita o JSON de acessos (`gerar_acessos.py`) como está, porque só lê três
    campos de cada aluno. As mensagens de erro dizem a posição e o
    `canvas_user_id`, nunca o nome.

    Lista vazia é erro, e não "nada a fazer": com ela, todo aluno SAS do banco
    sairia da lista e seria desativado.
    """
    alunos = dados.get("alunos") if isinstance(dados, dict) else None
    if not isinstance(alunos, list) or not alunos:
        raise ValueError("a entrada não tem a lista 'alunos', ou ela está vazia")

    lidos: list[AlunoDaLista] = []
    vistos: set[str] = set()
    for posicao, item in enumerate(alunos, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"aluno {posicao}: não é um objeto")
        bruto = item.get("canvas_user_id")
        canvas_user_id = str(bruto).strip() if bruto is not None else ""
        if not canvas_user_id.isdigit():
            raise ValueError(f"aluno {posicao}: canvas_user_id ausente ou não numérico")
        if canvas_user_id in vistos:
            raise ValueError(f"aluno {posicao}: canvas_user_id {canvas_user_id} repetido na lista")
        nome = " ".join(str(item.get("nome") or "").split())
        if not nome:
            raise ValueError(f"aluno {posicao} (canvas {canvas_user_id}): sem nome")
        turma = _turma(item.get("turma"))
        if turma is None:
            raise ValueError(
                f"aluno {posicao} (canvas {canvas_user_id}): turma desconhecida;"
                f" as que existem são {', '.join(TURMAS)}"
            )
        vistos.add(canvas_user_id)
        lidos.append(AlunoDaLista(canvas_user_id=canvas_user_id, nome=nome, turma=turma))
    return lidos


def reduzir(dados: Any) -> dict[str, Any]:
    """Só o que a carga precisa: nome, turma e `canvas_user_id` de cada aluno.

    É isto, e não a exportação inteira, que vai para o servidor. A exportação
    tem CPF (o login), e-mail e histórico de acesso, e nada disso é necessário
    para cadastrar ninguém.
    """
    lista = ler_lista(dados)
    rotulo = {numero: rotulo for rotulo, numero in TURMAS.items()}
    return {
        "alunos": [
            {"canvas_user_id": a.canvas_user_id, "nome": a.nome, "turma": rotulo[a.turma]}
            for a in lista
        ]
    }


@dataclass
class Plano:
    novos: list[dict[str, Any]] = field(default_factory=list)
    atualizar: list[tuple[str, dict[str, Any]]] = field(default_factory=list)
    desativar: list[str] = field(default_factory=list)
    #: canvas_user_id que já é de aluno de OUTRA população, ou que aparece em
    #: mais de uma linha de `aluno`. Qualquer um deles impede a carga inteira.
    conflitos: list[str] = field(default_factory=list)
    inalterados: int = 0
    por_turma: Counter = field(default_factory=Counter)


def planejar(
    lista: list[AlunoDaLista],
    existentes: list[dict[str, Any]],
    sas_no_banco: list[dict[str, Any]],
) -> Plano:
    """Compara a lista com o banco. Função pura: é aqui que mora a regra.

    `existentes` são as linhas de `aluno` cujo `canvas_user_id` está na lista,
    de QUALQUER população. `sas_no_banco` são todas as linhas SAS, para achar
    quem saiu da lista.
    """
    plano = Plano()
    por_canvas: dict[str, list[dict[str, Any]]] = {}
    for linha in existentes:
        por_canvas.setdefault(str(linha.get("canvas_user_id")), []).append(linha)

    for aluno in lista:
        plano.por_turma[aluno.turma] += 1
        linhas = por_canvas.get(aluno.canvas_user_id, [])
        if len(linhas) > 1 or any(
            (linha.get("populacao") or "ari_de_sa") != POPULACAO_SAS for linha in linhas
        ):
            plano.conflitos.append(aluno.canvas_user_id)
            continue
        if not linhas:
            plano.novos.append({
                "matricula": matricula_sas(aluno.canvas_user_id),
                "nome": aluno.nome,
                "canvas_user_id": aluno.canvas_user_id,
                "populacao": POPULACAO_SAS,
                "turma_sas": aluno.turma,
                "ativo": True,
            })
            continue
        atual = linhas[0]
        desejado = {"nome": aluno.nome, "turma_sas": aluno.turma, "ativo": True}
        mudou = {k: v for k, v in desejado.items() if atual.get(k) != v}
        if mudou:
            plano.atualizar.append((str(atual["id"]), mudou))
        else:
            plano.inalterados += 1

    na_lista = {a.canvas_user_id for a in lista}
    plano.desativar = [
        str(linha["id"])
        for linha in sas_no_banco
        if linha.get("ativo") and str(linha.get("canvas_user_id")) not in na_lista
    ]
    return plano


def _ler_banco(cliente, lista: list[AlunoDaLista]) -> tuple[list[dict], list[dict]]:
    ids = [a.canvas_user_id for a in lista]
    existentes: list[dict] = []
    for i in range(0, len(ids), TRECHO_DO_IN):
        existentes.extend(
            cliente.table("aluno")
            .select("id, canvas_user_id, nome, populacao, turma_sas, ativo")
            .in_("canvas_user_id", ids[i : i + TRECHO_DO_IN])
            .execute()
            .data
            or []
        )
    sas_no_banco = (
        cliente.table("aluno")
        .select("id, canvas_user_id, ativo")
        .eq("populacao", POPULACAO_SAS)
        .execute()
        .data
        or []
    )
    return existentes, sas_no_banco


def _relatar(plano: Plano, aplicar: bool) -> None:
    verbo = "Gravado" if aplicar else "Ensaio (nada foi gravado)"
    print(f"{verbo}:")
    for rotulo, numero in TURMAS.items():
        print(f"  {rotulo}: {plano.por_turma.get(numero, 0)} aluno(s) na lista")
    print(f"  novos:       {len(plano.novos)}")
    print(f"  atualizados: {len(plano.atualizar)}")
    print(f"  inalterados: {plano.inalterados}")
    print(f"  desativados: {len(plano.desativar)} (alunos SAS que saíram da lista)")


def aplicar_plano(cliente, plano: Plano) -> None:
    agora = datetime.now(UTC).isoformat()
    if plano.novos:
        # Uma requisição, um INSERT: tudo ou nada (ver o topo).
        cliente.table("aluno").insert(plano.novos).execute()
    for aluno_id, patch in plano.atualizar:
        cliente.table("aluno").update({**patch, "atualizado_em": agora}).eq("id", aluno_id).execute()
    for aluno_id in plano.desativar:
        cliente.table("aluno").update({"ativo": False, "atualizado_em": agora}).eq(
            "id", aluno_id
        ).eq("populacao", POPULACAO_SAS).execute()


def carregar(cliente, dados: Any, *, aplicar: bool) -> int:
    try:
        lista = ler_lista(dados)
    except ValueError as erro:
        print(f"Entrada recusada: {erro}", file=sys.stderr)
        return 1

    existentes, sas_no_banco = _ler_banco(cliente, lista)
    plano = planejar(lista, existentes, sas_no_banco)

    if plano.conflitos:
        print(
            f"PARADO: {len(plano.conflitos)} canvas_user_id da lista já são de aluno do"
            " Ari de Sá, ou aparecem em mais de uma linha de `aluno`. Nada foi gravado.",
            file=sys.stderr,
        )
        print("  canvas_user_id: " + ", ".join(sorted(plano.conflitos, key=int)), file=sys.stderr)
        return 2

    if aplicar:
        aplicar_plano(cliente, plano)
    _relatar(plano, aplicar)
    if not aplicar:
        print("\nPara gravar, rode de novo com --aplicar.")
    return 0


def _ler_entrada(caminho: str) -> Any:
    if caminho == "-":
        return json.load(sys.stdin)
    with open(caminho, encoding="utf-8") as arquivo:
        return json.load(arquivo)


def main() -> int:
    p = argparse.ArgumentParser(description="Carga dos alunos SAS (docs/47 §8.8).")
    modo = p.add_mutually_exclusive_group(required=True)
    modo.add_argument("--entrada", help="JSON com a lista ('-' lê de stdin)")
    modo.add_argument("--reduzir", metavar="EXPORTACAO",
                      help="imprime só nome, turma e canvas_user_id da exportação, sem tocar no banco")
    p.add_argument("--aplicar", action="store_true", help="grava; sem isto, só ensaia")
    args = p.parse_args()

    if args.reduzir:
        try:
            saida = reduzir(_ler_entrada(args.reduzir))
        except ValueError as erro:
            print(f"Entrada recusada: {erro}", file=sys.stderr)
            return 1
        json.dump(saida, sys.stdout, ensure_ascii=False, indent=1)
        sys.stdout.write("\n")
        return 0

    from dotenv import load_dotenv

    # Só rodando como script (tests/test_scripts_sem_efeito_no_import.py).
    load_dotenv()
    from app.supabase_client import get_supabase

    return carregar(get_supabase(), _ler_entrada(args.entrada), aplicar=args.aplicar)


if __name__ == "__main__":
    sys.exit(main())
