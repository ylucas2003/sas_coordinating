"""Os simulados que a coordenação produz (docs/51, 0092).

Só leitura: o que entra, entra pela carga
(`scripts/carregar_simulados_produzidos.py`), decisão de 14/12/2026.

`get_current_coordenador`: a coordenação do Ari de Sá, nos dois papéis. A
coordenação SAS e o observador ficam de fora (403), como em todo o resto da
Administração do Ari; a varredura de `tests/test_observador_sas.py` confere.
"""

from fastapi import APIRouter, Depends

from ..auth import get_current_coordenador
from ..schemas.simulados_produzidos import SimuladosProduzidos
from ..simulados_produzidos import listar
from ..supabase_client import get_supabase

router = APIRouter(
    prefix="/simulados-produzidos",
    tags=["simulados-produzidos"],
    dependencies=[Depends(get_current_coordenador)],
)


@router.get("", response_model=SimuladosProduzidos)
def listar_simulados_produzidos() -> SimuladosProduzidos:
    """Todos os simulados produzidos, com os tópicos de cada questão e os links
    da prova, da resolução e da fonte LaTeX.

    `def`, e não `async def`: só faz I/O síncrono no PostgREST (api/CLAUDE.md,
    Convenções).
    """
    return SimuladosProduzidos(**listar(get_supabase()))
