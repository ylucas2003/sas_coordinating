"""Guarda o vídeo composto no S3.

Um cliente só, criado sob demanda e reaproveitado — diferente dos scripts de
`banco-questoes/pipeline/`, que instanciam `boto3.client("s3", ...)` do zero
em cada arquivo.

Diferença importante em relação ao banco de questões: lá os PNGs de prova são
públicos; aqui é gravação de sala de aula com aluno menor de idade na câmera
e no chat. O upload NÃO leva ACL pública — quem precisar do objeto lê com
credencial AWS. O aluno SAS assiste por um link assinado que vence
(`url_assinada`, docs/50 §3); o do Ari de Sá, pelo link "não listado" do
YouTube.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

from ..config import get_settings


class S3NaoConfigurado(Exception):
    pass


@lru_cache
def _cliente() -> Any:
    # Import tardio (mesmo padrão de lembretes/email.py): boto3 só é
    # necessário quando há upload de verdade.
    import boto3

    settings = get_settings()
    if not settings.s3_bucket_gravacoes:
        raise S3NaoConfigurado("S3_BUCKET_GRAVACOES não configurado")
    return boto3.client(
        "s3",
        region_name=settings.aws_region or "us-east-1",
        aws_access_key_id=settings.aws_access_key_id or None,
        aws_secret_access_key=settings.aws_secret_access_key or None,
    )


@lru_cache
def _cliente_que_assina() -> Any:
    """Outro cliente só para assinar, com a assinatura v4 explícita.

    Separado do de cima para a mudança não encostar no upload, que funciona.
    A v4 é a que vale para bucket criado depois de 2020 e a única que aceita
    validade em horas; sem ela declarada, a versão escolhida depende da versão
    do botocore e da região. A região é a do BUCKET (`AWS_REGION`, us-east-1,
    conferido em 11/12/2026 — docs/50 §7): a URL assinada não segue
    redirecionamento de região, ao contrário do upload.
    """
    import boto3
    from botocore.config import Config

    settings = get_settings()
    return boto3.client(
        "s3",
        region_name=settings.aws_region or "us-east-1",
        aws_access_key_id=settings.aws_access_key_id or None,
        aws_secret_access_key=settings.aws_secret_access_key or None,
        config=Config(signature_version="s3v4"),
    )


def url_assinada(bucket: str, chave: str, *, validade_segundos: int) -> str:
    """Um link de leitura que vence, para o player do aluno (docs/50 §3).

    É o navegador do aluno que busca o vídeo, direto do S3: o VPS só assina, um
    cálculo local, sem ida à AWS. O bucket continua privado — quem não tem o
    link não lê, e o link vence. Herda a permissão de quem assina: a chave
    precisa de `s3:GetObject`.
    """
    return _cliente_que_assina().generate_presigned_url(
        "get_object",
        Params={"Bucket": bucket, "Key": chave},
        ExpiresIn=validade_segundos,
    )


def enviar_video(caminho: Path, *, curso_id: str, conferencia_id: str) -> tuple[str, str]:
    """Sobe o mp4 e devolve (bucket, chave)."""
    settings = get_settings()
    bucket = settings.s3_bucket_gravacoes
    chave = f"aulas/{curso_id}/{conferencia_id}.mp4"
    _cliente().upload_file(
        str(caminho), bucket, chave, ExtraArgs={"ContentType": "video/mp4"}
    )
    return bucket, chave
