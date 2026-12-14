#!/usr/bin/env python3
"""Mede a duração das gravações que já estão no S3 e grava em `aula_gravacao`.

Dentro do container da API, no VPS:

    docker compose exec -T api python -m scripts.medir_duracao_gravacoes            # ENSAIO
    docker compose exec -T api python -m scripts.medir_duracao_gravacoes --aplicar

Por que existe: a gravação assistida no SAS (docs/50) só registra progresso
quando sabe a duração do ARQUIVO — é ela o 100%, e não a que o navegador diz.
A rodada do pipeline mede toda aula nova depois do upload (gravacoes_aula/
rotas.py); este script cobre as que foram publicadas antes da 0091, e qualquer
uma em que a medição da rodada tenha falhado. Rodar de novo é seguro: só pega
quem ainda está sem duração.

Como mede: `ffprobe` num link assinado do S3, que lê o cabeçalho do mp4 por
pedaços (HTTP Range) — não baixa o vídeo. As gravações anteriores ao
`+faststart` têm o índice no FIM do arquivo; o ffprobe pula até lá do mesmo
jeito, com uma requisição a mais.

O ensaio também mede (é só leitura no S3); a diferença é que não grava.
A saída são contagens e ids de conferência — nada de aluno.
"""

from __future__ import annotations

import argparse
import sys

from app.gravacoes_aula import armazenamento_s3, compositor
from app.supabase_client import criar_cliente_supabase

# O link só precisa durar o ffprobe de um arquivo.
_VALIDADE_DO_LINK_SEGUNDOS = 15 * 60


def main() -> int:
    parser = argparse.ArgumentParser(description="Mede e grava a duração das gravações do S3 (docs/50).")
    parser.add_argument("--aplicar", action="store_true", help="grava; sem isto é ensaio")
    args = parser.parse_args()

    cliente = criar_cliente_supabase()
    pendentes = (
        cliente.table("aula_gravacao")
        .select("id,curso_id,conferencia_id,s3_bucket,s3_chave_composto")
        .not_.is_("s3_chave_composto", "null")
        .not_.is_("s3_bucket", "null")
        .is_("duracao_video_segundos", "null")
        .order("conferencia_id")
        .execute()
        .data
    )
    print(f"{len(pendentes)} gravação(ões) no S3 sem duração.")
    if not pendentes:
        return 0

    medidas: list[int] = []
    falhas: list[str] = []
    for linha in pendentes:
        url = armazenamento_s3.url_assinada(
            linha["s3_bucket"], linha["s3_chave_composto"], validade_segundos=_VALIDADE_DO_LINK_SEGUNDOS
        )
        duracao = compositor.medir_duracao(url)
        rotulo = f"curso {linha['curso_id']} · conferência {linha['conferencia_id']}"
        if duracao is None:
            falhas.append(rotulo)
            print(f"  ✗ {rotulo}: não deu para medir")
            continue
        medidas.append(duracao)
        print(f"  ✓ {rotulo}: {duracao // 60} min {duracao % 60:02d} s")
        if args.aplicar:
            cliente.table("aula_gravacao").update({"duracao_video_segundos": duracao}).eq(
                "id", linha["id"]
            ).execute()

    if medidas:
        media = sum(medidas) / len(medidas)
        print(
            f"\nMedidas: {len(medidas)} · média {media / 60:.0f} min · "
            f"menor {min(medidas) / 60:.0f} min · maior {max(medidas) / 60:.0f} min"
        )
    if falhas:
        print(f"Sem medida: {len(falhas)} (rodar de novo; se persistir, o arquivo pode estar corrompido)")
    print("GRAVADO." if args.aplicar else "ENSAIO: nada foi gravado. Use --aplicar para gravar.")
    return 1 if falhas and not medidas else 0


if __name__ == "__main__":
    sys.exit(main())
