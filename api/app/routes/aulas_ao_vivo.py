"""HTTP da aba Aulas do aluno SAS (docs/47 §12) e da gravação assistida (docs/50).

Só fronteira: a regra — que aula é do aluno, o que entra na conta, qual gravação
é de qual aula, quanto da gravação conta — mora em `app/aulas_ao_vivo.py` e
`app/gravacao_assistida.py`, e é lá que se testa.

⚠️ Pela capacidade `aluno.aulas`, que só o SAS tem (app/capacidades.py): o aluno
do Ari de Sá não tem aula ao vivo no Canvas. O `aluno_id` sai do token, nunca da
URL — e não existe visão da coordenação aqui; se um dia existir, é outra rota,
com outra autorização.

Na visualização da coordenação (docs/49) o GET funciona e o POST de progresso
leva 403 do middleware de só leitura (app/visualizacao.py): o coordenador pode
abrir o vídeo, mas o que ele assistir não vira presença do aluno. O front nem
manda, mas a garantia é a do servidor.
"""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException

from ..aulas_ao_vivo import aulas_do_aluno
from ..capacidades import exigir_capacidade
from ..gravacao_assistida import DuracaoDesconhecida, registrar_progresso, video_da_aula
from ..schemas.aulas_ao_vivo import EnvioDeProgresso, MinhasAulas, ProgressoRegistrado, VideoDaAula
from ..supabase_client import get_supabase

router = APIRouter(prefix="/me/aulas", tags=["aulas-ao-vivo"])

# Aula que não é do aluno e aula sem gravação respondem igual: não se descobre
# pela rota que aula existe para outra turma.
_SEM_GRAVACAO = "Esta aula não tem gravação para assistir aqui."


@router.get("", response_model=MinhasAulas)
def minhas_aulas(user: dict = Depends(exigir_capacidade("aluno.aulas"))) -> MinhasAulas:
    """As aulas do semestre para as quais o aluno foi chamado, e a presença dele.

    `def`, e não `async def`: só faz I/O síncrono no PostgREST (api/CLAUDE.md,
    Convenções). Funciona também na visualização da coordenação (docs/49), que é
    leitura com o token do próprio aluno.
    """
    return MinhasAulas(**aulas_do_aluno(get_supabase(), user["aluno_id"]))


@router.get("/{aula_id}/video", response_model=VideoDaAula)
def video(aula_id: UUID, user: dict = Depends(exigir_capacidade("aluno.aulas"))) -> VideoDaAula:
    """O link assinado do vídeo da aula e o que o aluno já viu dele.

    Pedido quando o aluno abre o player, e de novo se o link vencer no meio
    (o player volta à posição em que estava).
    """
    achado = video_da_aula(get_supabase(), user["aluno_id"], str(aula_id))
    if achado is None:
        raise HTTPException(status_code=404, detail=_SEM_GRAVACAO)
    return VideoDaAula(**achado)


@router.post("/{aula_id}/progresso", response_model=ProgressoRegistrado)
def progresso(
    aula_id: UUID,
    envio: EnvioDeProgresso,
    user: dict = Depends(exigir_capacidade("aluno.aulas")),
) -> ProgressoRegistrado:
    """Registra os trechos que tocaram desde o último envio (docs/50 §4).

    Chamado a cada ~30 s com o vídeo tocando, e ao pausar, terminar ou sair da
    aba. 409 quando a duração do arquivo ainda não foi medida: o navegador
    guarda os trechos e para de mandar até o player ser aberto de novo.
    """
    try:
        registrado = registrar_progresso(
            get_supabase(),
            user["aluno_id"],
            str(aula_id),
            [(float(ini), float(fim)) for ini, fim in envio.trechos],
            posicao=envio.posicao,
        )
    except DuracaoDesconhecida:
        raise HTTPException(
            status_code=409,
            detail="A duração desta gravação ainda não foi medida. O vídeo toca, mas o progresso não é registrado.",
        ) from None
    if registrado is None:
        raise HTTPException(status_code=404, detail=_SEM_GRAVACAO)
    return ProgressoRegistrado(**registrado)
