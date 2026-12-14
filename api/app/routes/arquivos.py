"""Download de arquivos do Storage local.

Existe só quando `STORAGE_DIR` está configurado (stack do docker compose). No
modo Supabase o download vai direto para a signed URL do bucket e esta rota
nunca é chamada — por isso ela não usa `Depends(get_current_*)`: a autorização
está no próprio token assinado, exatamente como na signed URL que ela
substitui. Ver `app/storage.py`.
"""

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import FileResponse
from jose import JWTError

from ..storage import ler_token_download, resolver_caminho_local, token_abre_no_navegador

router = APIRouter(prefix="/arquivos", tags=["arquivos"])


@router.get("/download")
async def baixar_arquivo(token: str = Query(..., description="JWT emitido por gerar_url_download_arquivo")):
    try:
        caminho_storage, nome_download = ler_token_download(token)
        no_navegador = token_abre_no_navegador(token)
    except (JWTError, ValueError, KeyError):
        # `from None` de propósito: o 403 é deliberadamente genérico, e encadear
        # a causa contaria ao portador do link por que o token falhou.
        raise HTTPException(status_code=403, detail="Link inválido ou expirado.") from None

    try:
        destino = resolver_caminho_local(caminho_storage)
    except (RuntimeError, ValueError):
        raise HTTPException(status_code=403, detail="Link inválido ou expirado.") from None

    if not destino.is_file():
        raise HTTPException(status_code=404, detail="Arquivo não encontrado no Storage.")

    # `inline` só quando o link pediu (os PDFs dos simulados produzidos,
    # docs/51): o navegador mostra em vez de salvar. O nome vai junto nos dois
    # casos, e é o que aparece se a pessoa salvar a partir do visualizador.
    return FileResponse(
        destino,
        filename=nome_download,
        content_disposition_type="inline" if no_navegador else "attachment",
    )
