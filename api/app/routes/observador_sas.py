"""HTTP do observador SAS (docs/47 §15).

O observador é o ponto focal de uma escola parceira. Ele tem Painel, Alunos,
Aulas e Provas, e nada mais (decisão de 11/12/2026): as quatro telas leem a
frequência (`/frequencia`) e os simulados (`/simulados`) dos alunos dele numa
escola, e o seletor lê as escolas (`/escolas`). O primeiro acesso pede o nome
(`/perfil`); a foto é a de sempre (`/me/foto`), e a senha também (`/conta/senha`
e o "esqueci minha senha").

⚠️ **Os alunos saem do TOKEN, nunca de um parâmetro.** O `sub` da sessão é a conta
do observador, e `observador_sas_aluno` (0090) diz quem ele vê: as linhas da
planilha com o e-mail dele. O parâmetro `escola` só ESTREITA dentro desse
conjunto; uma escola que não é de nenhum aluno dele é 404, igual à que não
existe, para a resposta não confirmar nada a quem tenta ids.

A regra das duas leituras é a da coordenação (`app/coordenacao_sas.py`), com a
referência do PROGRAMA no lugar da média da turma: só número, nenhum aluno nem
escola de fora (docs/47 §15.4).
"""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel

from ..auditoria import registrar as auditar
from ..auth import get_current_observador_sas
from ..capacidades import exigir_capacidade
from ..coordenacao_sas import (
    escolas_do_observador,
    frequencia_do_observador,
    simulados_do_observador,
)
from ..schemas.coordenacao_sas import (
    EscolaDoObservadorSas,
    FrequenciaDaTurmaSas,
    PerfilDoObservadorSas,
    SimuladosDaTurmaSas,
)
from ..sessoes import reemitir_token
from ..supabase_client import get_supabase

router = APIRouter(
    prefix="/observador-sas",
    tags=["observador-sas"],
    dependencies=[Depends(get_current_observador_sas)],
)

#: O nome preenchido no primeiro acesso: o bastante para nome e sobrenome
#: compostos, e não um texto livre.
TAMANHO_MAXIMO_DO_NOME = 120

_ESCOLA_NAO_ENCONTRADA = "Escola não encontrada."


@router.get("/escolas", response_model=list[EscolaDoObservadorSas])
def escolas(user: dict = Depends(get_current_observador_sas)) -> list[EscolaDoObservadorSas]:
    """As escolas dos alunos que o observador vê, com quantos em cada uma.

    `def`, e não `async def`: só faz I/O síncrono no PostgREST (api/CLAUDE.md),
    como as rotas da coordenação SAS.
    """
    return [EscolaDoObservadorSas(**e) for e in escolas_do_observador(get_supabase(), str(user["sub"]))]


@router.get("/frequencia", response_model=FrequenciaDaTurmaSas)
def frequencia(
    escola: UUID = Query(...),
    user: dict = Depends(exigir_capacidade("observador.aulas")),
) -> FrequenciaDaTurmaSas:
    """A frequência dos alunos dele naquela escola, com a turma de cada um e a
    presença do programa em cada aula (docs/47 §15.4)."""
    dado = frequencia_do_observador(get_supabase(), str(user["sub"]), str(escola))
    if dado is None:
        raise HTTPException(status_code=404, detail=_ESCOLA_NAO_ENCONTRADA)
    return FrequenciaDaTurmaSas(**dado)


@router.get("/simulados", response_model=SimuladosDaTurmaSas)
def simulados(
    escola: UUID = Query(...),
    user: dict = Depends(exigir_capacidade("observador.notas")),
) -> SimuladosDaTurmaSas:
    """Os simulados dos alunos dele naquela escola, com a média de todos os
    alunos SAS em cada um."""
    dado = simulados_do_observador(get_supabase(), str(user["sub"]), str(escola))
    if dado is None:
        raise HTTPException(status_code=404, detail=_ESCOLA_NAO_ENCONTRADA)
    return SimuladosDaTurmaSas(**dado)


def _conta(cliente, user: dict) -> dict:
    linhas = (
        cliente.table("usuario_observador_sas")
        .select("id, nome, email, ativo, foto_perfil_storage")
        .eq("id", str(user["sub"]))
        .limit(1)
        .execute()
        .data
    ) or []
    if not linhas or not linhas[0].get("ativo"):
        # A sessão passou pelo guard, mas a conta sumiu ou foi desativada no
        # meio: o mesmo 401 de `routes/conta.py`, que o front leva ao login.
        raise HTTPException(status_code=401, detail="Sua sessão foi encerrada. Entre de novo.")
    return linhas[0]


@router.get("/perfil", response_model=PerfilDoObservadorSas)
def perfil(user: dict = Depends(get_current_observador_sas)) -> PerfilDoObservadorSas:
    conta = _conta(get_supabase(), user)
    return PerfilDoObservadorSas(
        nome=conta.get("nome") or None,
        email=str(conta.get("email") or ""),
        temFoto=conta.get("foto_perfil_storage") is not None,
    )


class NomeBody(BaseModel):
    nome: str


def validar_nome(bruto: str) -> str:
    """Espaços juntados, sem controle, de 2 a 120 caracteres, com letra."""
    nome = " ".join("".join(c for c in bruto if c.isprintable()).split())
    if len(nome) < 2 or not any(c.isalpha() for c in nome):
        raise HTTPException(status_code=422, detail="Escreva o seu nome.")
    if len(nome) > TAMANHO_MAXIMO_DO_NOME:
        raise HTTPException(
            status_code=422, detail=f"O nome pode ter até {TAMANHO_MAXIMO_DO_NOME} caracteres."
        )
    return nome


@router.put("/perfil")
def definir_nome(
    body: NomeBody, request: Request, user: dict = Depends(get_current_observador_sas)
) -> dict:
    """O nome que o observador preenche no primeiro acesso (docs/47 §15.5), ou
    corrige depois. Devolve a sessão reemitida com o nome novo, com o mesmo
    `exp`: o casco lê o nome da sessão para decidir se ainda pergunta."""
    cliente = get_supabase()
    _conta(cliente, user)
    nome = validar_nome(body.nome)
    cliente.table("usuario_observador_sas").update({"nome": nome}).eq("id", str(user["sub"])).execute()
    auditar(
        cliente, "nome_definido", canal="acesso", ator_tipo="observador_sas",
        ator_id=str(user["sub"]), recurso=f"usuario_observador_sas/{user['sub']}",
        ip=request.client.host if request.client else None,
        detalhe={"primeiro_acesso": not user.get("nome")},
    )
    return {"access_token": reemitir_token(user, {"nome": nome}), "token_type": "bearer", "nome": nome}
