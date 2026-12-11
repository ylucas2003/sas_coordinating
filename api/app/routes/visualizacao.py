"""Entrar como um aluno (docs/49): a lista de quem pode ser visto, e a porta.

A coordenação escolhe um aluno e abre a plataforma como ele a vê, só para
leitura. A regra de QUEM cada coordenação vê é a do pedido de 04/12/2026: a
coordenação do Ari de Sá só entra como aluno do Ari de Sá, e a SAS, só como
aluno SAS. Ela mora aqui, no servidor, e vale nas duas rotas — a lista é
conforto; quem decide é o `POST`, que relê tudo.

As duas coordenações, e os dois papéis do Ari de Sá, usam: é ferramenta de
conferência, não de administração.

Desde 11/12/2026, a coordenação SAS também entra como um OBSERVADOR (docs/47
§15.11), pelas duas rotas de `/visualizacao/observadores`, com as mesmas três
travas. Só ela: o observador só existe no SAS. O que a impede de virar outra coisa é a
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
from ..sessoes import abrir_visualizacao, abrir_visualizacao_do_observador
from ..supabase_client import get_supabase
from ..visualizacao import eh_visualizacao
from .alunos import _mapa_aluno_para_turma_ativa
from .auth_canvas import _acesso_liberado

log = logging.getLogger("sas.visualizacao")

router = APIRouter(prefix="/visualizacao", tags=["visualizacao"])

#: A linha do catálogo (docs/47 §9.1) que diz quem entra como aluno.
CAPACIDADE = "coordenacao.entrar_como_aluno"

#: E a que diz quem entra como observador SAS (docs/47 §15.11).
CAPACIDADE_DO_OBSERVADOR = "coordenacao.entrar_como_observador"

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


class ObservadorParaVisualizar(BaseModel):
    id: str
    #: Vazio até o primeiro acesso: a conta nasce da planilha só com o e-mail
    #: (docs/47 §15.5), e a lista mostra o e-mail no lugar.
    nome: str | None
    email: str
    #: As escolas dos alunos ativos dele, em ordem alfabética.
    escolas: list[str]
    #: Quantos alunos ativos ele acompanha.
    alunos: int
    #: Já entrou alguma vez. Lê `ultimo_login_em`, que só o login DELE grava —
    #: a visualização não toca no campo.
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


async def get_coordenacao_que_ve_observador(user: dict = Depends(get_current_user)) -> dict:
    """Quem entra como observador: a linha do catálogo, e a mesma regra a mais
    da porta do aluno — quem já está vendo como alguém não abre outra."""
    if not tem_capacidade(user, CAPACIDADE_DO_OBSERVADOR) or eh_visualizacao(user) or not user.get("sub"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Só a coordenação SAS entra como um observador.",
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


@router.get("/observadores", response_model=list[ObservadorParaVisualizar])
async def observadores_para_visualizar(
    _coordenacao: dict = Depends(get_coordenacao_que_ve_observador),
) -> list[ObservadorParaVisualizar]:
    """Os observadores ativos, com as escolas e quantos alunos cada um acompanha.

    Quatro leituras inteiras e pequenas (~90 contas, ~280 vínculos, ~280
    alunos SAS, ~90 escolas), sem paginar, como o resto do projeto.
    """
    return _observadores(get_supabase())


@router.post("/observadores/{observador_id}")
async def entrar_como_observador(
    observador_id: UUID,
    request: Request,
    coordenacao: dict = Depends(get_coordenacao_que_ve_observador),
) -> dict[str, Any]:
    """Abre a sessão do observador (1 h, só leitura) e registra na auditoria.

    Relê as duas pontas, como a porta do aluno: a conta da coordenação
    desativada depois do login não entra, e o observador desligado responde o
    mesmo 404 de quem não existe.
    """
    cliente = get_supabase()
    conta = _conta_ativa(cliente, _TABELA_DA_COORDENACAO[coordenacao["tipo"]], coordenacao["sub"])
    if not conta:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Esta conta da coordenação foi desativada.",
        )
    observador = _observador(cliente, str(observador_id))
    if not observador or not observador.get("ativo"):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Observador não encontrado.")

    ip = request.client.host if request.client else None
    por = {"tipo": coordenacao["tipo"], "id": coordenacao["sub"], "nome": conta.get("nome") or ""}
    return abrir_visualizacao_do_observador(cliente, observador, por=por, ip=ip)


# ─── Leituras ───────────────────────────────────────────────────────────────


def _observador(cliente, observador_id: str) -> dict[str, Any] | None:
    linhas = (
        cliente.table("usuario_observador_sas")
        .select("id, nome, email, ativo, foto_perfil_storage")
        .eq("id", observador_id)
        .limit(1)
        .execute()
        .data
    ) or []
    return linhas[0] if linhas else None


def _observadores(cliente) -> list[ObservadorParaVisualizar]:
    """Cada observador ativo com as escolas e os alunos ATIVOS dele.

    Conta sem aluno ativo aparece com zero: é o que ela vê ao entrar ("ainda
    não há aluno ligado à sua conta"), e a coordenação pode querer conferir.
    """
    contas = (
        cliente.table("usuario_observador_sas")
        .select("id, nome, email, ultimo_login_em")
        .eq("ativo", True)
        .execute()
        .data
    ) or []
    vinculos = cliente.table("observador_sas_aluno").select("observador_id, aluno_id").execute().data or []
    escola_do_aluno = {
        a["id"]: a.get("escola_sas_id")
        for a in (
            cliente.table("aluno")
            .select("id, escola_sas_id")
            .eq("populacao", POPULACAO_SAS)
            .eq("ativo", True)
            .execute()
            .data
            or []
        )
    }
    nome_da_escola = {
        e["id"]: e["nome"] for e in (cliente.table("escola_sas").select("id, nome").execute().data or [])
    }
    alunos_de: dict[str, list[str]] = {}
    for v in vinculos:
        if v["aluno_id"] in escola_do_aluno:
            alunos_de.setdefault(str(v["observador_id"]), []).append(v["aluno_id"])

    lista = []
    for c in contas:
        alunos = alunos_de.get(str(c["id"]), [])
        escolas = sorted(
            {nome_da_escola[e] for e in (escola_do_aluno[a] for a in alunos) if e in nome_da_escola},
            key=str.casefold,
        )
        lista.append(ObservadorParaVisualizar(
            id=str(c["id"]), nome=c.get("nome") or None, email=c["email"], escolas=escolas,
            alunos=len(alunos), jaEntrou=c.get("ultimo_login_em") is not None,
        ))
    # Pelo que a tela mostra primeiro: o nome, ou o e-mail de quem ainda não deu nome.
    return sorted(lista, key=lambda o: (o.nome or o.email).casefold())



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
