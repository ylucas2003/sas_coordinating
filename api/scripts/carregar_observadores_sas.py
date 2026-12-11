#!/usr/bin/env python3
"""Carrega as escolas dos alunos SAS e as contas dos observadores (docs/47 §15).

A fonte é a planilha da coordenação SAS "Relação Escola X Alunos" (decisão de
11/12/2026): uma linha por aluno, com o nome dele, a escola e o e-mail do ponto
focal da escola — o observador. Ela não tem id nenhum, e é por isso que a carga
tem duas metades, como a dos alunos (`carregar_alunos_sas.py`):

  * `--reduzir`, NA MÁQUINA DE QUEM CARREGA: casa cada nome da planilha com a
    lista reduzida dos alunos SAS (a de 09/12, que já tem `canvas_user_id`) e
    imprime um JSON SEM NOME DE ALUNO NENHUM — só escolas, `canvas_user_id` e
    e-mails de observador. É ele que vai para o servidor;
  * `--entrada -`, NO SERVIDOR: lê esse JSON pelo stdin e grava.

O que o observador vê é a relação observador ↔ aluno, e NÃO observador ↔
escola (§15.2): cada um vê só os alunos das linhas que têm o e-mail dele, ainda
que a escola tenha outros. A escola de cada aluno é gravada à parte, em
`aluno.escola_sas_id`, para o filtro da coordenação e o seletor do observador.

As correções da planilha moram em `--reduzir`, e são REGRAS, nunca um e-mail
escrito aqui (o repositório é público):

  * linha sem e-mail numa escola que tem UM e-mail só → herda esse e-mail. É o
    caso de uma escola em 11/12, cujo e-mail "se desvinculou" de sete linhas
    (docs/47 §15.2); numa escola com dois e-mails, a linha vazia fica sem observador,
    porque não há como saber de quem é;
  * e-mail terminado em `.comm` → `.com`. Nenhum domínio de topo `.comm`
    existe, e o único caso na planilha era erro de digitação;
  * uma célula com dois e-mails (separados por `;` ou `,`) são dois
    observadores, e os dois veem o aluno;
  * `--adiar-escola NOME` (repetível) tira os observadores de uma escola desta
    carga, sem tirar a escola dos alunos. Foi o que se fez com as três escolas
    cujos e-mails a Juliana ainda vai confirmar (§15.8). O nome vem pela linha
    de comando, e não daqui, pelo mesmo motivo do e-mail.

No servidor:

  * escola nova → INSERT; escola que já existe (pelo nome, sem caixa) fica com
    o mesmo `id`. Escola que sumiu da planilha NÃO é apagada: só fica sem aluno;
  * a escola de cada aluno SAS é a da planilha; aluno SAS fora dela fica sem
    escola. `canvas_user_id` da entrada que não é de aluno SAS PARA a carga
    inteira, como na carga dos alunos;
  * observador novo → conta com senha SORTEADA, gravada num arquivo e não no
    stdout (ver `criar_coordenador.py::_destino_da_senha`). Quem carrega
    entrega as senhas à mão (§15.5) e apaga o arquivo;
  * observador que já existe → mantém `id` e senha (a trilha de auditoria
    aponta para o `id`), e é reativado se estava desligado;
  * observador que saiu da planilha → `ativo = false` e perde os vínculos; a
    sessão aberta cai em até um minuto (`sessoes_validas.py`);
  * e-mail de observador que já é de conta da coordenação (do Ari de Sá ou do
    SAS) PARA a carga inteira: o login procura a coordenação primeiro, e a
    conta de observador nunca seria achada;
  * os vínculos observador ↔ aluno são os da planilha: entram os que faltam,
    saem os que sobram.

Sem `--aplicar`, só diz o que faria. A saída tem contagens, nunca nome de aluno
nem e-mail: o stdout do servidor é log.

Uso (a partir de api/):
    # Local: casa a planilha com a lista reduzida, e imprime o JSON sem nomes.
    python -m scripts.carregar_observadores_sas \\
        --reduzir "../Relação Escola X Alunos.xlsx" \\
        --lista exportacoes/lista-alunos-sas-reduzida-AAAA-MM-DD.json \\
        --adiar-escola "Colégio Fulano" > observadores.json

    # No servidor, pelo stdin:
    python -m scripts.carregar_observadores_sas --entrada - < observadores.json            # ensaio
    python -m scripts.carregar_observadores_sas --entrada - --aplicar < observadores.json  # grava
"""

from __future__ import annotations

import argparse
import json
import re
import secrets
import sys
import unicodedata
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from app.populacao import POPULACAO_SAS

#: Quantos ids por `in.(...)`: é a URL do PostgREST (`carregar_alunos_sas.py`).
TRECHO_DO_IN = 200

#: As colunas da planilha, pelo cabeçalho e não pela posição: uma coluna nova
#: no meio não pode trocar a escola pelo e-mail em silêncio.
COLUNA_DO_ALUNO = "estudante"
COLUNA_DA_ESCOLA = "escola"
COLUNA_DO_EMAIL = "email"

_EMAIL = re.compile(r"^[^@\s;,]+@[^@\s;,]+\.[a-z]{2,}$")


# ─── Normalização ───────────────────────────────────────────────────────────


def normalizar(texto: Any) -> str:
    """Chave de comparação de nome: sem acento, sem caixa, sem pontuação.

    É a mesma régua do casamento de nomes de `exportacoes/` e de
    `carregar_notas_sas.py`: a planilha e a lista vêm da mesma coordenação, e o
    que muda entre elas é acento e espaço.
    """
    sem_acento = unicodedata.normalize("NFKD", str(texto or "")).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", re.sub(r"[^A-Z ]", " ", sem_acento.upper())).strip()


def _espacos(texto: Any) -> str:
    return " ".join(str(texto or "").split())


def corrigir_email(bruto: str) -> str:
    """Caixa baixa, e o `.comm` de digitação vira `.com` (ver o topo)."""
    email = bruto.strip().lower()
    if email.endswith(".comm"):
        email = email[:-1]
    return email


def emails_da_celula(celula: Any) -> list[str]:
    """Uma célula pode ter mais de um e-mail: cada um é um observador."""
    partes = re.split(r"[;,]", str(celula or ""))
    return [corrigir_email(p) for p in partes if p.strip()]


# ─── --reduzir: a planilha ──────────────────────────────────────────────────


@dataclass(frozen=True)
class LinhaDaPlanilha:
    #: Linha na planilha, contando o cabeçalho: é como quem abre o arquivo acha.
    posicao: int
    aluno: str
    escola: str
    emails: tuple[str, ...]


def ler_planilha(linhas: list[tuple[Any, ...]]) -> list[LinhaDaPlanilha]:
    """Lê as linhas cruas (cabeçalho primeiro) e valida tudo antes de casar.

    As mensagens dizem a linha da planilha, nunca o nome do aluno.
    """
    if not linhas:
        raise ValueError("a planilha está vazia")
    cabecalho = [normalizar(c).lower() for c in linhas[0]]
    try:
        i_aluno = cabecalho.index(COLUNA_DO_ALUNO)
        i_escola = cabecalho.index(COLUNA_DA_ESCOLA)
        i_email = cabecalho.index(COLUNA_DO_EMAIL)
    except ValueError:
        raise ValueError(
            "o cabeçalho precisa ter as colunas Estudante, Escola e Email"
        ) from None

    lidas: list[LinhaDaPlanilha] = []
    for posicao, linha in enumerate(linhas[1:], start=2):
        def celula(i: int, linha: tuple[Any, ...] = linha) -> Any:
            return linha[i] if i < len(linha) else None

        aluno = _espacos(celula(i_aluno))
        if not aluno:
            continue  # linha em branco no fim da planilha
        escola = _espacos(celula(i_escola))
        if not escola:
            raise ValueError(f"linha {posicao}: sem escola")
        emails = emails_da_celula(celula(i_email))
        for email in emails:
            if not _EMAIL.match(email):
                raise ValueError(f"linha {posicao}: e-mail inválido")
        lidas.append(LinhaDaPlanilha(posicao, aluno, escola, tuple(dict.fromkeys(emails))))
    if not lidas:
        raise ValueError("a planilha não tem nenhuma linha de aluno")
    return lidas


def herdar_email_da_escola(linhas: list[LinhaDaPlanilha]) -> list[LinhaDaPlanilha]:
    """Linha sem e-mail numa escola de um e-mail só herda esse e-mail."""
    por_escola: dict[str, set[str]] = defaultdict(set)
    for linha in linhas:
        por_escola[normalizar(linha.escola)].update(linha.emails)
    resultado = []
    for linha in linhas:
        unicos = por_escola[normalizar(linha.escola)]
        if not linha.emails and len(unicos) == 1:
            linha = LinhaDaPlanilha(linha.posicao, linha.aluno, linha.escola, tuple(unicos))
        resultado.append(linha)
    return resultado


def reduzir(
    linhas_da_planilha: list[tuple[Any, ...]],
    lista_reduzida: Any,
    adiar: list[str] | None = None,
) -> tuple[dict[str, Any], dict[str, int]]:
    """Casa a planilha com a lista dos alunos SAS e devolve o JSON sem nomes.

    Devolve também contagens para quem roda saber o que ficou de fora. Linha da
    planilha que não casa com aluno nenhum é ERRO, e não aviso: uma escola com
    um aluno a menos não se nota na tela.
    """
    alunos = lista_reduzida.get("alunos") if isinstance(lista_reduzida, dict) else None
    if not isinstance(alunos, list) or not alunos:
        raise ValueError("a lista reduzida não tem 'alunos', ou está vazia")

    por_nome: dict[str, str] = {}
    repetidos: set[str] = set()
    for aluno in alunos:
        chave = normalizar(aluno.get("nome"))
        canvas = str(aluno.get("canvas_user_id") or "").strip()
        if not chave or not canvas.isdigit():
            raise ValueError("a lista reduzida tem aluno sem nome ou sem canvas_user_id")
        if chave in por_nome:
            repetidos.add(chave)
        por_nome[chave] = canvas

    linhas = herdar_email_da_escola(ler_planilha(linhas_da_planilha))
    adiadas = {normalizar(nome) for nome in (adiar or [])}
    escolas_da_planilha = {normalizar(linha.escola) for linha in linhas}
    desconhecidas = adiadas - escolas_da_planilha
    if desconhecidas:
        raise ValueError(
            f"{len(desconhecidas)} escola(s) de --adiar-escola não estão na planilha"
        )

    grafias: dict[str, Counter] = defaultdict(Counter)
    escola_do_aluno: dict[str, str] = {}
    observadores: dict[str, set[str]] = defaultdict(set)
    sem_observador = 0
    adiados = 0
    for linha in linhas:
        chave = normalizar(linha.aluno)
        if chave in repetidos:
            raise ValueError(f"linha {linha.posicao}: dois alunos da lista têm este nome")
        canvas = por_nome.get(chave)
        if canvas is None:
            raise ValueError(f"linha {linha.posicao}: o aluno não está na lista reduzida")
        if canvas in escola_do_aluno:
            raise ValueError(f"linha {linha.posicao}: o aluno aparece em mais de uma linha")
        escola = normalizar(linha.escola)
        grafias[escola][linha.escola] += 1
        escola_do_aluno[canvas] = escola
        if escola in adiadas:
            adiados += 1
            continue
        if not linha.emails:
            sem_observador += 1
        for email in linha.emails:
            observadores[email].add(canvas)

    # O nome que fica é a grafia mais usada da escola; no empate, a primeira.
    nome_da_escola = {chave: contagem.most_common(1)[0][0] for chave, contagem in grafias.items()}
    alunos_da_escola: dict[str, list[str]] = defaultdict(list)
    for canvas, escola in escola_do_aluno.items():
        alunos_da_escola[nome_da_escola[escola]].append(canvas)

    saida = {
        "escolas": [
            {"nome": nome, "alunos": sorted(ids, key=int)}
            for nome, ids in sorted(alunos_da_escola.items(), key=lambda par: normalizar(par[0]))
        ],
        "observadores": [
            {"email": email, "alunos": sorted(ids, key=int)}
            for email, ids in sorted(observadores.items())
        ],
    }
    contagens = {
        "linhas": len(linhas),
        "escolas": len(alunos_da_escola),
        "observadores": len(observadores),
        "alunos_sem_linha": len(alunos) - len(escola_do_aluno),
        "alunos_sem_observador": sem_observador,
        "alunos_de_escola_adiada": adiados,
        "escolas_adiadas": len(adiadas),
    }
    return saida, contagens


def _linhas_do_xlsx(caminho: str) -> list[tuple[Any, ...]]:
    import openpyxl

    planilha = openpyxl.load_workbook(caminho, read_only=True, data_only=True)
    try:
        return [tuple(linha) for linha in planilha.worksheets[0].iter_rows(values_only=True)]
    finally:
        planilha.close()


# ─── --entrada: o JSON reduzido ─────────────────────────────────────────────


@dataclass(frozen=True)
class Entrada:
    #: nome da escola → canvas_user_id dos alunos dela.
    escolas: dict[str, frozenset[str]]
    #: e-mail do observador → canvas_user_id dos alunos que ele vê.
    observadores: dict[str, frozenset[str]]


def _ids(valor: Any, onde: str) -> frozenset[str]:
    if not isinstance(valor, list) or not valor:
        raise ValueError(f"{onde}: 'alunos' ausente ou vazio")
    ids = [str(v).strip() for v in valor]
    if not all(i.isdigit() for i in ids):
        raise ValueError(f"{onde}: canvas_user_id não numérico")
    if len(set(ids)) != len(ids):
        raise ValueError(f"{onde}: canvas_user_id repetido")
    return frozenset(ids)


def ler_entrada(dados: Any) -> Entrada:
    """Valida o JSON inteiro antes de qualquer consulta ao banco.

    Lista vazia é erro, e não "nada a fazer": sem escolas, todo aluno ficaria
    sem escola; sem observadores, todo observador seria desligado.
    """
    if not isinstance(dados, dict):
        raise ValueError("a entrada não é um objeto")
    escolas_brutas = dados.get("escolas")
    observadores_brutos = dados.get("observadores")
    if not isinstance(escolas_brutas, list) or not escolas_brutas:
        raise ValueError("a entrada não tem a lista 'escolas', ou ela está vazia")
    if not isinstance(observadores_brutos, list) or not observadores_brutos:
        raise ValueError("a entrada não tem a lista 'observadores', ou ela está vazia")

    escolas: dict[str, frozenset[str]] = {}
    nomes_vistos: set[str] = set()
    alunos_vistos: set[str] = set()
    for posicao, item in enumerate(escolas_brutas, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"escola {posicao}: não é um objeto")
        nome = _espacos(item.get("nome"))
        if not nome:
            raise ValueError(f"escola {posicao}: sem nome")
        if nome.lower() in nomes_vistos:
            raise ValueError(f"escola {posicao}: nome repetido")
        ids = _ids(item.get("alunos"), f"escola {posicao}")
        if ids & alunos_vistos:
            raise ValueError(f"escola {posicao}: aluno que já está em outra escola")
        nomes_vistos.add(nome.lower())
        alunos_vistos |= ids
        escolas[nome] = ids

    observadores: dict[str, frozenset[str]] = {}
    for posicao, item in enumerate(observadores_brutos, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"observador {posicao}: não é um objeto")
        email = corrigir_email(str(item.get("email") or ""))
        if not _EMAIL.match(email):
            raise ValueError(f"observador {posicao}: e-mail inválido")
        if email in observadores:
            raise ValueError(f"observador {posicao}: e-mail repetido")
        ids = _ids(item.get("alunos"), f"observador {posicao}")
        if not ids <= alunos_vistos:
            raise ValueError(f"observador {posicao}: aluno que não está em escola nenhuma")
        observadores[email] = ids
    return Entrada(escolas=escolas, observadores=observadores)


# ─── O plano ────────────────────────────────────────────────────────────────


@dataclass
class Banco:
    #: linhas de `aluno` cujo `canvas_user_id` está na entrada, de qualquer população.
    alunos_da_entrada: list[dict[str, Any]]
    #: todos os alunos SAS, para tirar a escola de quem saiu da planilha.
    alunos_sas: list[dict[str, Any]]
    escolas: list[dict[str, Any]]
    observadores: list[dict[str, Any]]
    vinculos: list[dict[str, Any]]
    #: e-mails, em caixa baixa, das contas da coordenação (Ari de Sá e SAS).
    emails_da_coordenacao: set[str]


@dataclass
class Plano:
    escolas_novas: list[str] = field(default_factory=list)
    #: (id da escola, nome novo): a mesma escola com outra caixa ou acento.
    escolas_renomeadas: list[tuple[str, str]] = field(default_factory=list)
    #: nome da escola (ou None, sem escola) → ids de `aluno` que passam a ela.
    escola_dos_alunos: dict[str | None, list[str]] = field(default_factory=dict)
    observadores_novos: list[str] = field(default_factory=list)
    reativar: list[str] = field(default_factory=list)
    desativar: list[str] = field(default_factory=list)
    #: (e-mail do observador, id do aluno).
    vinculos_novos: list[tuple[str, str]] = field(default_factory=list)
    #: (id do observador, id do aluno).
    vinculos_removidos: list[tuple[str, str]] = field(default_factory=list)
    #: escolas novas de cada observador novo, para o arquivo das senhas.
    escolas_do_observador: dict[str, list[str]] = field(default_factory=dict)
    #: canvas_user_id da entrada que não é de aluno SAS (ou é de duas linhas).
    conflitos_de_aluno: list[str] = field(default_factory=list)
    #: e-mails de observador que já são de conta da coordenação.
    conflitos_de_email: list[str] = field(default_factory=list)
    alunos_inalterados: int = 0
    escolas_sem_aluno: int = 0


def planejar(entrada: Entrada, banco: Banco) -> Plano:
    """Compara a entrada com o banco. Função pura: é aqui que mora a regra."""
    plano = Plano()

    por_canvas: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for linha in banco.alunos_da_entrada:
        por_canvas[str(linha.get("canvas_user_id"))].append(linha)
    aluno_do_canvas: dict[str, dict[str, Any]] = {}
    for ids in entrada.escolas.values():
        for canvas in ids:
            linhas = por_canvas.get(canvas, [])
            if len(linhas) != 1 or linhas[0].get("populacao") != POPULACAO_SAS:
                plano.conflitos_de_aluno.append(canvas)
            else:
                aluno_do_canvas[canvas] = linhas[0]

    plano.conflitos_de_email = sorted(
        email for email in entrada.observadores if email in banco.emails_da_coordenacao
    )

    # Escolas: casadas pelo nome sem caixa, que é o índice único da 0090.
    escola_existente = {str(e["nome"]).lower(): e for e in banco.escolas}
    id_da_escola: dict[str, str | None] = {}
    for nome in entrada.escolas:
        atual = escola_existente.get(nome.lower())
        if atual is None:
            plano.escolas_novas.append(nome)
            id_da_escola[nome] = None
        else:
            id_da_escola[nome] = str(atual["id"])
            if atual["nome"] != nome:
                plano.escolas_renomeadas.append((str(atual["id"]), nome))
    nomes_da_entrada = {nome.lower() for nome in entrada.escolas}
    plano.escolas_sem_aluno = sum(1 for e in banco.escolas if str(e["nome"]).lower() not in nomes_da_entrada)

    # A escola de cada aluno SAS: a da planilha, ou nenhuma.
    escola_do_canvas = {canvas: nome for nome, ids in entrada.escolas.items() for canvas in ids}
    mudancas: dict[str | None, list[str]] = defaultdict(list)
    for aluno in banco.alunos_sas:
        nome = escola_do_canvas.get(str(aluno.get("canvas_user_id")))
        desejado = id_da_escola.get(nome) if nome else None
        atual = aluno.get("escola_sas_id")
        if nome is not None and desejado is None:
            mudancas[nome].append(str(aluno["id"]))     # escola nova: o id vem no INSERT
        elif atual != desejado:
            mudancas[nome].append(str(aluno["id"]))
        else:
            plano.alunos_inalterados += 1
    plano.escola_dos_alunos = dict(mudancas)

    # Observadores: casados pelo e-mail sem caixa, o índice único da 0090.
    observador_existente = {str(o["email"]).lower(): o for o in banco.observadores}
    email_do_observador = {str(o["id"]): str(o["email"]).lower() for o in banco.observadores}
    for email in entrada.observadores:
        atual = observador_existente.get(email)
        if atual is None:
            plano.observadores_novos.append(email)
        elif not atual.get("ativo"):
            plano.reativar.append(str(atual["id"]))
    plano.desativar = [
        str(o["id"]) for o in banco.observadores
        if o.get("ativo") and str(o["email"]).lower() not in entrada.observadores
    ]

    for email in plano.observadores_novos:
        plano.escolas_do_observador[email] = sorted(
            {escola_do_canvas[c] for c in entrada.observadores[email]}, key=normalizar
        )

    # Vínculos: os da planilha. Observador que sai perde todos.
    desejados: set[tuple[str, str]] = set()
    for email, ids in entrada.observadores.items():
        for canvas in ids:
            aluno = aluno_do_canvas.get(canvas)
            if aluno is not None:
                desejados.add((email, str(aluno["id"])))
    existentes: set[tuple[str, str]] = set()
    for vinculo in banco.vinculos:
        observador_id = str(vinculo["observador_id"])
        email = email_do_observador.get(observador_id)
        par = (email, str(vinculo["aluno_id"])) if email else None
        if par is not None and par in desejados:
            existentes.add(par)
        else:
            plano.vinculos_removidos.append((observador_id, str(vinculo["aluno_id"])))
    plano.vinculos_novos = sorted(desejados - existentes)
    return plano


# ─── Banco ──────────────────────────────────────────────────────────────────


def _em_trechos(cliente, tabela: str, colunas: str, coluna: str, valores: list[str]) -> list[dict]:
    linhas: list[dict] = []
    for i in range(0, len(valores), TRECHO_DO_IN):
        linhas.extend(
            cliente.table(tabela).select(colunas).in_(coluna, valores[i : i + TRECHO_DO_IN]).execute().data
            or []
        )
    return linhas


def ler_banco(cliente, entrada: Entrada) -> Banco:
    ids = sorted({c for alunos in entrada.escolas.values() for c in alunos}, key=int)
    alunos_da_entrada = _em_trechos(
        cliente, "aluno", "id, canvas_user_id, populacao", "canvas_user_id", ids
    )
    alunos_sas = (
        cliente.table("aluno")
        .select("id, canvas_user_id, escola_sas_id")
        .eq("populacao", POPULACAO_SAS)
        .execute()
        .data
        or []
    )
    escolas = cliente.table("escola_sas").select("id, nome").execute().data or []
    observadores = (
        cliente.table("usuario_observador_sas").select("id, email, ativo").execute().data or []
    )
    vinculos = (
        cliente.table("observador_sas_aluno").select("observador_id, aluno_id").execute().data or []
    )
    emails_da_coordenacao: set[str] = set()
    for tabela in ("usuario_coordenacao", "usuario_coordenacao_sas"):
        for conta in cliente.table(tabela).select("email").execute().data or []:
            if conta.get("email"):
                emails_da_coordenacao.add(str(conta["email"]).strip().lower())
    return Banco(
        alunos_da_entrada=alunos_da_entrada,
        alunos_sas=alunos_sas,
        escolas=escolas,
        observadores=observadores,
        vinculos=vinculos,
        emails_da_coordenacao=emails_da_coordenacao,
    )


def sortear_senha() -> str:
    """16 caracteres: acima da régua de 12 das contas da coordenação."""
    return secrets.token_urlsafe(12)


def aplicar_plano(cliente, plano: Plano, gravar_senhas) -> int:
    """Grava o plano. Devolve quantas senhas foram sorteadas.

    `gravar_senhas` recebe as linhas `email;senha;escolas` e é chamado logo
    depois do INSERT das contas, antes do resto: se algo cair adiante, as
    senhas já estão no arquivo e rodar de novo termina o trabalho.
    """
    from app.auth import hash_senha

    agora = datetime.now(UTC).isoformat()

    if plano.escolas_novas:
        cliente.table("escola_sas").insert([{"nome": nome} for nome in plano.escolas_novas]).execute()
    for escola_id, nome in plano.escolas_renomeadas:
        cliente.table("escola_sas").update({"nome": nome}).eq("id", escola_id).execute()
    id_da_escola = {
        str(e["nome"]).lower(): str(e["id"])
        for e in cliente.table("escola_sas").select("id, nome").execute().data or []
    }

    for nome, alunos in plano.escola_dos_alunos.items():
        escola_id = id_da_escola[nome.lower()] if nome else None
        for i in range(0, len(alunos), TRECHO_DO_IN):
            cliente.table("aluno").update(
                {"escola_sas_id": escola_id, "atualizado_em": agora}
            ).in_("id", alunos[i : i + TRECHO_DO_IN]).eq("populacao", POPULACAO_SAS).execute()

    sorteadas = 0
    if plano.observadores_novos:
        senhas = {email: sortear_senha() for email in plano.observadores_novos}
        # Um INSERT só: ou entram todas as contas, ou nenhuma.
        cliente.table("usuario_observador_sas").insert([
            {"email": email, "senha_hash": hash_senha(senha), "ativo": True}
            for email, senha in senhas.items()
        ]).execute()
        gravar_senhas([
            f"{email};{senha};{' | '.join(plano.escolas_do_observador.get(email, []))}"
            for email, senha in senhas.items()
        ])
        sorteadas = len(senhas)
    for observador_id in plano.reativar:
        cliente.table("usuario_observador_sas").update({"ativo": True}).eq("id", observador_id).execute()
    for observador_id in plano.desativar:
        cliente.table("usuario_observador_sas").update({"ativo": False}).eq("id", observador_id).execute()

    id_do_observador = {
        str(o["email"]).lower(): str(o["id"])
        for o in cliente.table("usuario_observador_sas").select("id, email").execute().data or []
    }
    if plano.vinculos_novos:
        cliente.table("observador_sas_aluno").insert([
            {"observador_id": id_do_observador[email], "aluno_id": aluno_id}
            for email, aluno_id in plano.vinculos_novos
        ]).execute()
    removidos: dict[str, list[str]] = defaultdict(list)
    for observador_id, aluno_id in plano.vinculos_removidos:
        removidos[observador_id].append(aluno_id)
    for observador_id, alunos in removidos.items():
        for i in range(0, len(alunos), TRECHO_DO_IN):
            cliente.table("observador_sas_aluno").delete().eq("observador_id", observador_id).in_(
                "aluno_id", alunos[i : i + TRECHO_DO_IN]
            ).execute()
    return sorteadas


def _mascarar_email(email: str) -> str:
    local, _, dominio = email.partition("@")
    return f"{local[:2]}***@{dominio}" if dominio else "—"


def _relatar(entrada: Entrada, plano: Plano, aplicar: bool) -> None:
    verbo = "Gravado" if aplicar else "Ensaio (nada foi gravado)"
    mudaram = sum(len(ids) for ids in plano.escola_dos_alunos.values())
    sem_escola = len(plano.escola_dos_alunos.get(None, []))
    print(f"{verbo}:")
    print(f"  escolas na planilha:     {len(entrada.escolas)}")
    print(f"    novas:                 {len(plano.escolas_novas)}")
    print(f"    renomeadas:            {len(plano.escolas_renomeadas)}")
    print(f"    no banco, sem aluno:   {plano.escolas_sem_aluno}")
    print(f"  alunos com escola nova:  {mudaram - sem_escola}")
    print(f"  alunos que ficam sem escola: {sem_escola}")
    print(f"  alunos inalterados:      {plano.alunos_inalterados}")
    print(f"  observadores na planilha: {len(entrada.observadores)}")
    print(f"    novos (senha sorteada): {len(plano.observadores_novos)}")
    print(f"    reativados:            {len(plano.reativar)}")
    print(f"    desligados:            {len(plano.desativar)}")
    print(f"  vínculos novos:          {len(plano.vinculos_novos)}")
    print(f"  vínculos removidos:      {len(plano.vinculos_removidos)}")


def carregar(cliente, dados: Any, *, aplicar: bool, destino_das_senhas=None) -> int:
    try:
        entrada = ler_entrada(dados)
    except ValueError as erro:
        print(f"Entrada recusada: {erro}", file=sys.stderr)
        return 1

    plano = planejar(entrada, ler_banco(cliente, entrada))

    if plano.conflitos_de_aluno:
        print(
            f"PARADO: {len(plano.conflitos_de_aluno)} canvas_user_id da entrada não são de"
            " aluno SAS (ou aparecem em mais de uma linha de `aluno`). Rode antes a carga dos"
            " alunos (carregar_alunos_sas.py). Nada foi gravado.",
            file=sys.stderr,
        )
        print("  canvas_user_id: " + ", ".join(sorted(plano.conflitos_de_aluno, key=int)), file=sys.stderr)
        return 2
    if plano.conflitos_de_email:
        print(
            f"PARADO: {len(plano.conflitos_de_email)} e-mail(s) de observador já são de conta da"
            " coordenação, e o login nunca acharia a conta de observador. Nada foi gravado.",
            file=sys.stderr,
        )
        for email in plano.conflitos_de_email:
            print(f"  {_mascarar_email(email)}", file=sys.stderr)
        return 2

    if aplicar:
        destino = None
        if plano.observadores_novos:
            if destino_das_senhas is None:
                from scripts.criar_coordenador import _destino_da_senha

                carimbo = datetime.now(UTC).strftime("%Y%m%dT%H%M%S")
                # Testado ANTES do banco: uma senha sorteada que não chega ao
                # arquivo fica perdida como hash (ver _destino_da_senha).
                destino = _destino_da_senha(f"senhas-observadores-sas-{carimbo}.csv")
            else:
                destino = destino_das_senhas

        def gravar_senhas(linhas: list[str]) -> None:
            destino.write_text("email;senha;escolas\n" + "\n".join(linhas) + "\n", encoding="utf-8")

        sorteadas = aplicar_plano(cliente, plano, gravar_senhas)
        _relatar(entrada, plano, aplicar)
        if sorteadas:
            print(f"\n{sorteadas} senha(s) gravada(s) em {destino} (chmod 600).")
            print("Entregue cada uma à mão (docs/47 §15.6) e APAGUE o arquivo.")
        return 0

    _relatar(entrada, plano, aplicar)
    print("\nPara gravar, rode de novo com --aplicar.")
    return 0


def _ler_json(caminho: str) -> Any:
    if caminho == "-":
        return json.load(sys.stdin)
    with open(caminho, encoding="utf-8") as arquivo:
        return json.load(arquivo)


def main() -> int:
    p = argparse.ArgumentParser(description="Carga das escolas e dos observadores SAS (docs/47 §15).")
    modo = p.add_mutually_exclusive_group(required=True)
    modo.add_argument("--entrada", help="JSON reduzido ('-' lê de stdin)")
    modo.add_argument("--reduzir", metavar="PLANILHA",
                      help="casa a planilha (.xlsx) com a lista e imprime o JSON sem nomes, sem tocar no banco")
    p.add_argument("--lista", help="com --reduzir: a lista reduzida dos alunos SAS (JSON)")
    p.add_argument("--adiar-escola", action="append", default=[], metavar="NOME",
                   help="com --reduzir: deixa os observadores desta escola para depois (repetível)")
    p.add_argument("--aplicar", action="store_true", help="grava; sem isto, só ensaia")
    args = p.parse_args()

    if args.reduzir:
        if not args.lista:
            p.error("--reduzir precisa de --lista")
        try:
            saida, contagens = reduzir(
                _linhas_do_xlsx(args.reduzir), _ler_json(args.lista), args.adiar_escola
            )
        except ValueError as erro:
            print(f"Planilha recusada: {erro}", file=sys.stderr)
            return 1
        json.dump(saida, sys.stdout, ensure_ascii=False, indent=1)
        sys.stdout.write("\n")
        # Para o stderr, para não ir parar dentro do JSON redirecionado.
        for chave, valor in contagens.items():
            print(f"  {chave}: {valor}", file=sys.stderr)
        return 0

    from dotenv import load_dotenv

    # Só rodando como script (tests/test_scripts_sem_efeito_no_import.py).
    load_dotenv()
    from app.supabase_client import get_supabase

    return carregar(get_supabase(), _ler_json(args.entrada), aplicar=args.aplicar)


if __name__ == "__main__":
    sys.exit(main())
