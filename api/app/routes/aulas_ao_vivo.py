"""HTTP da aba Aulas do aluno SAS (docs/47 §12).

Só fronteira: a regra — que aula é do aluno, o que entra na conta, qual gravação
é de qual aula — mora em `app/aulas_ao_vivo.py`, e é lá que se testa.

⚠️ Pela capacidade `aluno.aulas`, que só o SAS tem (app/capacidades.py): o aluno
do Ari de Sá não tem aula ao vivo no Canvas. O `aluno_id` sai do token, nunca da
URL — e não existe visão da coordenação aqui; se um dia existir, é outra rota,
com outra autorização.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends

from ..aulas_ao_vivo import aulas_do_aluno
from ..capacidades import exigir_capacidade
from ..schemas.aulas_ao_vivo import MinhasAulas
from ..supabase_client import get_supabase

router = APIRouter(prefix="/me/aulas", tags=["aulas-ao-vivo"])


@router.get("", response_model=MinhasAulas)
def minhas_aulas(user: dict = Depends(exigir_capacidade("aluno.aulas"))) -> MinhasAulas:
    """As aulas do semestre para as quais o aluno foi chamado, e a presença dele.

    `def`, e não `async def`: só faz I/O síncrono no PostgREST (api/CLAUDE.md,
    Convenções). Funciona também na visualização da coordenação (docs/49), que é
    leitura com o token do próprio aluno.
    """
    return MinhasAulas(**aulas_do_aluno(get_supabase(), user["aluno_id"]))
