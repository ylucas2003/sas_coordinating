"""HTTP da aba Notas do aluno SAS (docs/47 §13).

Só fronteira: a regra — que simulado é do aluno, o que é falta e o que é mês sem
simulado — mora em `app/notas_sas.py`, e é lá que se testa.

⚠️ Pela capacidade `aluno.notas`, que só o SAS tem (app/capacidades.py): as notas
do Ari de Sá são outras (Provas, `/me/simulados`) e vêm do Canvas. O `aluno_id`
sai do token, nunca da URL.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends

from ..capacidades import exigir_capacidade
from ..notas_sas import notas_do_aluno
from ..schemas.notas_sas import MinhasNotas
from ..supabase_client import get_supabase

router = APIRouter(prefix="/me/notas", tags=["notas-sas"])


@router.get("", response_model=MinhasNotas)
def minhas_notas(user: dict = Depends(exigir_capacidade("aluno.notas"))) -> MinhasNotas:
    """Os simulados do aluno SAS, com nota e acertos por matéria, e os meses sem
    simulado.

    `def`, e não `async def`: só faz I/O síncrono no PostgREST (api/CLAUDE.md,
    Convenções). Funciona também na visualização da coordenação (docs/49), que é
    leitura com o token do próprio aluno.
    """
    return MinhasNotas(**notas_do_aluno(get_supabase(), user["aluno_id"]))
