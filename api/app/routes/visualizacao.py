"""Entrar como um aluno (docs/49): a lista de quem pode ser visto, e a porta.

A coordenação escolhe um aluno e abre a plataforma como ele a vê, só para
leitura. A regra de QUEM cada coordenação vê é a do pedido de 04/12/2026: a
coordenação do Ari de Sá só entra como aluno do Ari de Sá, e a SAS, só como
aluno SAS. Ela mora aqui, no servidor, e vale nas duas rotas — a lista é
conforto; quem decide é o `POST`, que relê tudo.

As duas coordenações, e os dois papéis do Ari de Sá, usam: é ferramenta de
conferência, não de administração. O que a impede de virar outra coisa é a
trava de só leitura (`app/visualizacao.py`), o Tio Léo fechado
(`chat/ferramentas.py`) e a auditoria de cada entrada.
"""

from __future__ import annotations

import logging
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status
from postgrest.exceptions import APIError
from pydantic import BaseModel

from ..auth import get_current_user
from ..capacidades import tem_capacidade
from ..config import get_settings
from ..ingest.upsert import SERIE_DO_CURSO_DE_SIMULADOS
from ..populacao import POPULACAO_SAS, sem_alunos_sas
from ..sessoes import abrir_visualizacao
from ..supabase_client import get_supabase
from ..visualizacao import eh_visualizacao
from .alunos import _mapa_aluno_para_turma_ativa
from .auth_canvas import _acesso_liberado

log = logging.getLogger("sas.visualizacao")

router = APIRouter(prefix="/visualizacao", tags=["visualizacao"])

#: A linha do catálogo (docs/47 §9.1) que diz quem entra como aluno.
CAPACIDADE = "coordenacao.entrar_como_aluno"

#: A tabela da conta de cada coordenação, para reler se ela segue ativa.
_TABELA_DA_COORDENACAO = {
    "coordenador": "usuario_coordenacao",
    "coordenador_sas": "usuario_coordenacao_sas",
}

#: O `ator_tipo` do login de cada população, para o "já entrou".
_ATOR_DO_LOGIN = {"coordenador": "aluno", "coordenador_sas": "aluno_sas"}

#: Quantos logins recentes o "já entrou" lê. A cauda da trilha, como a coluna
#: "Último login" da administração (`administracao.py::_ultimo_login_por_aluno`):
#: quem só entrou antes dos últimos N logins aparece como "nunca", e o erro é de
#: filtro de conforto, não de acesso.
_CAUDA_DE_LOGINS = 5000


class AlunoParaVisualizar(BaseModel):
    id: str
    nome: str
    matricula: str | None
    #: O rótulo do filtro de turma: a section do Canvas no Ari de Sá
    #: ("3o ITA AD"), "Turma 1"/"Turma 2" no SAS.
    turma: str
    temFoto: bool
    #: Já entrou alguma vez (na cauda da trilha). Quem nunca entrou tem a
    #: plataforma vazia — é o filtro que separa "ver como está" de "ver o vazio".
    jaEntrou: bool


async def get_coordenacao_que_visualiza(user: dict = Depends(get_current_user)) -> dict:
    """Quem o catálogo de capacidades deixa entrar — hoje, as duas coordenações.

    O catálogo é consultado AQUI, e não por `Depends(exigir_capacidade(...))`,
    porque a porta tem uma regra a mais que ele não sabe dizer: a própria sessão
    de visualização é recusada por nome. Ela é um token de aluno, e o lado da
    capacidade já a barra — mas "quem está vendo como aluno não abre outra
    visualização" é regra, não consequência.
    """
    if not tem_capacidade(user, CAPACIDADE) or eh_visualizacao(user) or not user.get("sub"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Só a coordenação entra como um aluno.",
        )
    return user


@router.get("/alunos", response_model=list[AlunoParaVisualizar])
async def alunos_para_visualizar(
    coordenacao: dict = Depends(get_coordenacao_que_visualiza),
) -> list[AlunoParaVisualizar]:
    """Os alunos que ESTA coordenação pode ver: ativos, da população dela e que
    conseguem entrar na plataforma.

    Leve de propósito: `GET /alunos` calcula médias e sparklines dos ~900, e
    aqui a pergunta é só "quem é quem". Não pagina, como o resto do projeto
    (CLAUDE.md, armadilha 2).
    """
    cliente = get_supabase()
    tipo = coordenacao["tipo"]
    ja_entraram = _alunos_que_ja_entraram(cliente, _ATOR_DO_LOGIN[tipo])
    if tipo == "coordenador_sas":
        return _alunos_sas(cliente, ja_entraram)
    return _alunos_do_ari(cliente, ja_entraram)


@router.post("/alunos/{aluno_id}")
async def entrar_como_aluno(
    aluno_id: UUID,
    request: Request,
    coordenacao: dict = Depends(get_coordenacao_que_visualiza),
) -> dict[str, Any]:
    """Abre a sessão de visualização (1 h, só leitura) e registra na auditoria.

    Relê as duas pontas no banco: a conta da coordenação desativada depois do
    login não entra como ninguém, e o aluno que saiu, ou é da outra população,
    responde o mesmo 404 de quem não existe — a coordenação SAS não descobre por
    aqui quais ids são alunos do Ari de Sá.
    """
    cliente = get_supabase()
    tipo = coordenacao["tipo"]
    conta = _conta_ativa(cliente, _TABELA_DA_COORDENACAO[tipo], coordenacao["sub"])
    if not conta:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Esta conta da coordenação foi desativada.",
        )

    aluno = _aluno(cliente, str(aluno_id))
    da_sas = (aluno or {}).get("populacao") == POPULACAO_SAS
    if not aluno or not aluno.get("ativo") or da_sas != (tipo == "coordenador_sas"):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Aluno não encontrado.")

    # A trava de série da porta do Canvas (docs/44 §4): ver como o aluno vê só
    # faz sentido para quem consegue ver. É a MESMA função do login, e não uma
    # cópia, para as duas não discordarem sobre quem entra.
    if not da_sas and not _acesso_liberado(cliente, str(aluno_id)):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="O acesso dos alunos desta série ainda não foi aberto.",
        )

    ip = request.client.host if request.client else None
    por = {"tipo": tipo, "id": coordenacao["sub"], "nome": conta.get("nome") or ""}
    return abrir_visualizacao(cliente, aluno, por=por, ip=ip)


# ─── Leituras ───────────────────────────────────────────────────────────────


def _conta_ativa(cliente, tabela: str, conta_id: str) -> dict[str, Any] | None:
    linhas = (
        cliente.table(tabela).select("id, nome, ativo").eq("id", conta_id).limit(1).execute().data
    ) or []
    return linhas[0] if linhas and linhas[0].get("ativo") else None


def _aluno(cliente, aluno_id: str) -> dict[str, Any] | None:
    linhas = (
        cliente.table("aluno")
        .select("id, nome, ativo, populacao, foto_perfil_storage")
        .eq("id", aluno_id)
        .limit(1)
        .execute()
        .data
    ) or []
    return linhas[0] if linhas else None


def _alunos_que_ja_entraram(cliente, ator_tipo: str) -> set[str]:
    try:
        eventos = (
            cliente.table("evento_auditoria")
            .select("ator_id")
            .eq("acao", "login_ok")
            .eq("ator_tipo", ator_tipo)
            .order("ocorrido_em", desc=True)
            .limit(_CAUDA_DE_LOGINS)
            .execute()
            .data
        ) or []
    except APIError:
        # O filtro é conforto: sem a trilha, a lista sai inteira como "nunca".
        log.warning("nao consegui ler os logins para o filtro 'ja entrou'", exc_info=True)
        return set()
    return {e["ator_id"] for e in eventos if e.get("ator_id")}


def _alunos_sas(cliente, ja_entraram: set[str]) -> list[AlunoParaVisualizar]:
    linhas = (
        cliente.table("aluno")
        .select("id, nome, matricula, turma_sas, foto_perfil_storage")
        .eq("populacao", POPULACAO_SAS)
        .eq("ativo", True)
        .not_.is_("turma_sas", "null")
        .order("nome")
        .execute()
        .data
    ) or []
    return [
        AlunoParaVisualizar(
            id=linha["id"], nome=linha["nome"], matricula=linha.get("matricula"),
            turma=f"Turma {linha['turma_sas']}",
            temFoto=linha.get("foto_perfil_storage") is not None,
            jaEntrou=linha["id"] in ja_entraram,
        )
        for linha in linhas
    ]


def _alunos_do_ari(cliente, ja_entraram: set[str]) -> list[AlunoParaVisualizar]:
    """Os alunos do Ari de Sá com turma ativa numa série já aberta.

    Turma ativa pelo mesmo mapa da lista da coordenação (`routes/alunos.py`): o
    aluno sem turma não aparece lá, e não apareceria aqui. A série é a do bloco
    (`serie_do_curso`); o `POST` confere de novo com a regra exata do login.
    """
    aluno_para_turma = _mapa_aluno_para_turma_ativa(cliente)
    turmas = {
        t["id"]: t
        for t in (
            cliente.table("turma").select("id, serie_do_curso, section_original").execute().data or []
        )
    }
    abertas = get_settings().series_com_acesso
    linhas = (
        sem_alunos_sas(
            cliente.table("aluno").select("id, nome, matricula, foto_perfil_storage").eq("ativo", True)
        )
        .order("nome")
        .execute()
        .data
    ) or []

    alunos: list[AlunoParaVisualizar] = []
    for linha in linhas:
        turma = turmas.get(aluno_para_turma.get(linha["id"], ""))
        if not turma or (turma.get("serie_do_curso") or SERIE_DO_CURSO_DE_SIMULADOS) not in abertas:
            continue
        alunos.append(
            AlunoParaVisualizar(
                id=linha["id"], nome=linha["nome"], matricula=linha.get("matricula"),
                turma=turma.get("section_original") or "—",
                temFoto=linha.get("foto_perfil_storage") is not None,
                jaEntrou=linha["id"] in ja_entraram,
            )
        )
    return alunos
