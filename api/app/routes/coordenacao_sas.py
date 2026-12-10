"""HTTP da coordenação SAS (docs/47 §5.4, §14).

A coordenação SAS tem dois blocos, Turma 1 e Turma 2, e cada um tem Painel,
Alunos, Aulas e Provas. Até 10/12/2026 Painel e Provas eram vazios e Alunos era
só a lista; desde então as três, e a aba Aulas, leem a frequência nas aulas ao
vivo e os simulados da turma (`/frequencia` e `/simulados`). A regra dessas
duas leituras mora em `app/coordenacao_sas.py`; aqui é só fronteira.

⚠️ Toda rota daqui passa por `get_current_coordenador_sas`, e toda consulta filtra
`populacao = 'sas'` no servidor. São duas camadas de propósito: o guard diz quem
pergunta, o filtro diz o que pode voltar. Sem o filtro, uma `turma_sas` gravada
num aluno do Ari de Sá — que a 0083 recusa, mas o CHECK é a última linha, não a
única — o mostraria na lista do SAS.

A coordenação do Ari de Sá não passa por aqui, e o coordenador SAS não passa por
nenhuma rota de lá: `get_current_coordenador` recusa o tipo `coordenador_sas`.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel

from ..auth import get_current_coordenador_sas
from ..capacidades import exigir_capacidade
from ..coordenacao_sas import frequencia_da_turma, simulados_da_turma
from ..schemas.coordenacao_sas import FrequenciaDaTurmaSas, SimuladosDaTurmaSas
from ..supabase_client import get_supabase

router = APIRouter(
    prefix="/coordenacao-sas",
    tags=["coordenacao-sas"],
    dependencies=[Depends(get_current_coordenador_sas)],
)

#: As turmas que a coordenação SAS acompanha, na ordem do rail. Mesmos valores
#: do CHECK de `aluno.turma_sas` (0083).
TURMAS_SAS: tuple[int, ...] = (1, 2)


class TurmaDaCoordenacaoSas(BaseModel):
    turma: int
    alunos: int


class AlunoDaListaSas(BaseModel):
    id: str
    nome: str
    temFoto: bool


@router.get("/turmas", response_model=list[TurmaDaCoordenacaoSas])
async def listar_turmas() -> list[TurmaDaCoordenacaoSas]:
    """As duas turmas, com quantos alunos ATIVOS cada uma tem — o número do rail.

    Lê só a coluna da turma e conta em Python: são as duas populações menores da
    plataforma, e uma view para uma contagem seria uma migration a mais sem
    ganho medido. Não pagina, como o resto do projeto (CLAUDE.md, armadilha 2).
    """
    linhas = (
        get_supabase()
        .table("aluno")
        .select("turma_sas")
        .eq("populacao", "sas")
        .eq("ativo", True)
        .not_.is_("turma_sas", "null")
        .execute()
        .data
    ) or []
    contagem = {turma: 0 for turma in TURMAS_SAS}
    for linha in linhas:
        turma = linha.get("turma_sas")
        if turma in contagem:
            contagem[turma] += 1
    return [TurmaDaCoordenacaoSas(turma=t, alunos=n) for t, n in contagem.items()]


@router.get("/alunos", response_model=list[AlunoDaListaSas])
async def listar_alunos(
    # `int` com limites, e não `Literal[1, 2]`: a query chega como TEXTO, e o
    # pydantic não converte "1" num literal inteiro — a rota respondia 422 para
    # toda turma, e só a camada HTTP mostrava (o teste que chamava a função
    # direto passava com o inteiro).
    turma: int = Query(..., ge=min(TURMAS_SAS), le=max(TURMAS_SAS)),
) -> list[AlunoDaListaSas]:
    """Os alunos ativos de uma turma, em ordem alfabética.

    "Só a lista" (docs/47 §5.4): nome e se há foto. Nenhuma nota, porque o SAS
    ainda não tem prova; nenhuma ficha, porque não foi pedida.
    """
    linhas = (
        get_supabase()
        .table("aluno")
        .select("id, nome, foto_perfil_storage")
        .eq("populacao", "sas")
        .eq("turma_sas", turma)
        .eq("ativo", True)
        .order("nome")
        .execute()
        .data
    ) or []
    return [
        AlunoDaListaSas(
            id=str(linha["id"]),
            nome=linha.get("nome") or "",
            temFoto=linha.get("foto_perfil_storage") is not None,
        )
        for linha in linhas
    ]


@router.get("/frequencia", response_model=FrequenciaDaTurmaSas)
def frequencia(
    turma: int = Query(..., ge=min(TURMAS_SAS), le=max(TURMAS_SAS)),
    _user: dict = Depends(exigir_capacidade("coordenacao.aulas")),
) -> FrequenciaDaTurmaSas:
    """As aulas ao vivo da turma e a presença de cada aluno nelas (docs/47 §14).

    Alimenta o Painel, a lista de Alunos, a aba Aulas e a ficha do aluno: a
    turma inteira de uma vez, e o front recorta por período e matéria.

    `def`, e não `async def`: só faz I/O síncrono no PostgREST (api/CLAUDE.md,
    Convenções), como `/me/aulas`.
    """
    return FrequenciaDaTurmaSas(**frequencia_da_turma(get_supabase(), turma))


@router.get("/simulados", response_model=SimuladosDaTurmaSas)
def simulados(
    turma: int = Query(..., ge=min(TURMAS_SAS), le=max(TURMAS_SAS)),
    _user: dict = Depends(exigir_capacidade("coordenacao.notas")),
) -> SimuladosDaTurmaSas:
    """Os simulados do ano e o resultado de cada aluno da turma (docs/47 §14),
    com a média das duas turmas para a comparação da aba Provas."""
    return SimuladosDaTurmaSas(**simulados_da_turma(get_supabase(), turma))
