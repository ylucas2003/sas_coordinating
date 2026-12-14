"""Compõe o vídeo final: template da marca + tela compartilhada + câmera.

O BigBlueButton entrega os componentes separados (ver downloader.py); quem
junta é o ffmpeg, sobrepondo cada um no seu lugar dentro do template — faixa
lateral com logo do Ari, SAS Educação e escudos ITA/IME, o resto do quadro
vazio de propósito, pra receber os vídeos.

São DOIS templates, escolhidos pelo que a aula tem:

  template_aula.png         tela compartilhada (área grande) + câmera (cantinho)
  template_aula_camera.png  só câmera, numa área 4:3 centralizada no quadro

Ambos saem de scripts/montar_template_gravacao.py.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

TEMPLATE = Path(__file__).parent / "template_aula.png"

LARGURA_SAIDA, ALTURA_SAIDA = 1920, 1080
# Área grande (tela compartilhada) e área pequena (câmera, canto inferior direito).
#
# Todas as dimensões são PARES de propósito: o h264 em yuv420p exige lado par,
# e o `scale` arredonda pra cima pra conseguir isso — com um lado ímpar aqui,
# o vídeo escalado fica 1px maior que o `pad` de destino e o ffmpeg aborta com
# "Padded dimensions cannot be smaller than input dimensions".
# Coordenadas ESCOLHIDAS, não medidas: o template é montado por composição
# (ver scripts de montagem), então estes números são a fonte da verdade e o
# PNG é derivado deles — não o contrário.
#
# A tela compartilhada é 16:9 para o deskshare (1280x720) encaixar sem tarja
# preta; a câmera é 4:3 porque a webcam do BBB é 640x480.
TELA_X, TELA_Y, TELA_W, TELA_H = 480, 135, 1440, 810
CAM_X, CAM_Y, CAM_W, CAM_H = 44, 393, 392, 294

# Aula sem tela compartilhada: template PRÓPRIO, com uma área só, CENTRALIZADA
# no quadro (os logos vão pros cantos, que é o que sobra de moldura).
# Reaproveitar o de duas áreas publicava o retângulo pequeno da coluna
# desenhado e vazio durante a aula inteira, e a câmera (4:3 no BBB, 640x480)
# entrava na área 16:9 com duas faixas escuras dos lados. Aqui é 4:3 e ela
# preenche exato.
TEMPLATE_SOLO = Path(__file__).parent / "template_aula_camera.png"
SOLO_X, SOLO_Y, SOLO_W, SOLO_H = 420, 135, 1080, 810

# Teto de núcleos do ffmpeg. A composição divide CPU com a API que serve o
# site — melhor a aula demorar mais do que o site engasgar no horário de aula.
THREADS_FFMPEG = 2

# Teto de duração. Com 2 threads, 93 min de 1080p levam de 30 a 60 min; 4 h dá
# folga larga para a aula mais longa e ainda assim garante que um ffmpeg travado
# não segure a trava de processamento indefinidamente.
TIMEOUT_FFMPEG_SEGUNDOS = 4 * 3600

# FPS de saída, fixado de propósito. A webcam do BBB vem a 15 fps e a tela
# compartilhada a 5 fps; sem declarar nada, o ffmpeg adota 25 fps (o default do
# `-loop 1` da imagem) e passa a duplicar os frames de 15 em 25 de forma
# irregular — vídeo picotado E, pior, a linha de tempo do vídeo estica em
# relação ao áudio (medido: 1s de dessincronia em 20s de teste, o que numa aula
# de 93 min vira minutos). Casar com a taxa da webcam elimina os dois.
FPS_SAIDA = 15


class FalhaNaComposicao(Exception):
    pass


def _caminho_seguro(caminho: Path) -> str:
    """Absolutiza antes de virar argumento do ffmpeg.

    Não é sobre shell injection (a chamada é lista, sem `shell=True`): é que
    um caminho relativo começando com "-" seria lido pelo ffmpeg como FLAG,
    não como arquivo. Absoluto sempre começa com "/", então nunca colide."""
    return str(caminho.resolve())


def compor(
    *, webcam: Path, tela_compartilhada: Path | None, destino: Path
) -> Path:
    """Gera o mp4 final.

    Sem tela compartilhada (aula em que o professor não compartilhou nada, e o
    BBB entrega só webcams.mp4), troca de TEMPLATE: o de uma área só, onde a
    câmera ocupa o quadro inteiro em vez do cantinho. Senão o vídeo sairia com
    o retângulo grande vazio a aula toda."""
    if tela_compartilhada is not None:
        filtro = (
            f"[0:v]scale={LARGURA_SAIDA}:{ALTURA_SAIDA},fps={FPS_SAIDA}[bg];"
            f"[1:v]scale={TELA_W}:{TELA_H}:force_original_aspect_ratio=decrease:force_divisible_by=2,"
            f"pad={TELA_W}:{TELA_H}:(ow-iw)/2:(oh-ih)/2:color=black@0,fps={FPS_SAIDA}[tela];"
            f"[2:v]scale={CAM_W}:{CAM_H}:force_original_aspect_ratio=decrease:force_divisible_by=2,"
            f"pad={CAM_W}:{CAM_H}:(ow-iw)/2:(oh-ih)/2:color=black@0,fps={FPS_SAIDA}[cam];"
            f"[bg][tela]overlay={TELA_X}:{TELA_Y}[tmp];"
            f"[tmp][cam]overlay={CAM_X}:{CAM_Y}:shortest=1[out]"
        )
        entradas = [
            "-i", _caminho_seguro(TEMPLATE),
            "-i", _caminho_seguro(tela_compartilhada),
            "-i", _caminho_seguro(webcam),
        ]
        audio = "2:a"
    else:
        filtro = (
            f"[0:v]scale={LARGURA_SAIDA}:{ALTURA_SAIDA},fps={FPS_SAIDA}[bg];"
            f"[1:v]scale={SOLO_W}:{SOLO_H}:force_original_aspect_ratio=decrease:force_divisible_by=2,"
            f"pad={SOLO_W}:{SOLO_H}:(ow-iw)/2:(oh-ih)/2:color=black@0,fps={FPS_SAIDA}[cam];"
            f"[bg][cam]overlay={SOLO_X}:{SOLO_Y}:shortest=1[out]"
        )
        entradas = ["-i", _caminho_seguro(TEMPLATE_SOLO), "-i", _caminho_seguro(webcam)]
        audio = "1:a"

    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg is None:
        raise FalhaNaComposicao("ffmpeg não encontrado no PATH do container")

    comando = [
        ffmpeg, "-y",
        # `-framerate` ANTES do -loop: declara a taxa da imagem em vez de deixar
        # o ffmpeg adotar 25 fps e reamostrar todo o resto em cima disso.
        "-framerate", str(FPS_SAIDA), "-loop", "1", *entradas,
        "-filter_complex", filtro,
        # Os dois tetos de CPU precisam vir DEPOIS das entradas: `-threads`
        # antes do primeiro `-i` é opção de ENTRADA e limitaria só o decoder do
        # PNG, deixando o x264 (que é quem realmente queima CPU) livre para
        # tomar todos os núcleos. Isto roda no MESMO container que serve o site
        # para ~900 alunos: melhor a aula demorar do que o site engasgar.
        "-filter_complex_threads", str(THREADS_FFMPEG),
        "-map", "[out]", "-map", audio,
        "-c:v", "libx264", "-threads", str(THREADS_FFMPEG),
        "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k",
        # CFR explícito: sem isto o mux ainda pode gravar timestamps
        # irregulares (frames faltando no meio), que é o que se vê como
        # "picotado" mesmo com a taxa certa declarada.
        "-r", str(FPS_SAIDA), "-fps_mode", "cfr",
        # Corrige deriva do áudio inserindo/removendo amostras em vez de
        # deixar a dessincronia acumular ao longo dos 93 min.
        "-af", "aresample=async=1",
        "-shortest",
        # O índice do mp4 (moov) vai para o COMEÇO do arquivo. Sem isto ele
        # fica no fim, e o player do navegador, que lê o vídeo do S3 aos
        # pedaços, precisa baixar o fim antes de tocar o primeiro segundo —
        # e não consegue pular para o meio sem baixar tudo (docs/50 §6.1).
        "-movflags", "+faststart",
        _caminho_seguro(destino),
    ]
    # S603: a chamada é lista (sem shell=True), o binário vem resolvido do
    # PATH por shutil.which e todo caminho passa por _caminho_seguro() — não
    # há shell nem argumento capaz de virar flag. O filtro é montado só de
    # constantes deste módulo.
    #
    # O `timeout` não é decoração: sem ele, um ffmpeg que trave (arquivo
    # corrompido, filtro que nunca converge) segura a trava de processamento
    # para sempre e nenhuma aula volta a ser publicada — com o processo vivo,
    # nem a varredura de órfãos resolve.
    try:
        resultado = subprocess.run(  # noqa: S603
            comando, capture_output=True, text=True, timeout=TIMEOUT_FFMPEG_SEGUNDOS
        )
    except subprocess.TimeoutExpired as exc:
        raise FalhaNaComposicao(
            f"ffmpeg passou de {TIMEOUT_FFMPEG_SEGUNDOS}s e foi abortado"
        ) from exc
    if resultado.returncode != 0:
        # stderr do ffmpeg é longo; as últimas linhas é que dizem o que falhou.
        raise FalhaNaComposicao(
            f"ffmpeg falhou ({resultado.returncode}): {resultado.stderr[-1500:]}"
        )
    return destino


# Ler só o cabeçalho é rápido mesmo por HTTP (o faststart põe o índice no
# começo); o teto existe para um S3 lento não segurar a rodada.
TIMEOUT_FFPROBE_SEGUNDOS = 120


def medir_duracao(origem: Path | str) -> int | None:
    """A duração do vídeo em segundos inteiros, lida pelo ffprobe; None se não
    deu para medir.

    `origem` é o mp4 composto (na rodada) ou um link assinado do S3 (no script
    que mede as gravações antigas, scripts/medir_duracao_gravacoes.py). É a
    duração que a gravação assistida usa como 100% (docs/50 §4.1): a do
    arquivo, e nunca a que o navegador informa, que o aluno controla.

    None em vez de exceção: medir é um extra da publicação, e falhar aqui não
    pode derrubar a aula. Sem duração, o vídeo toca e o progresso espera o
    script medir.
    """
    ffprobe = shutil.which("ffprobe")
    if ffprobe is None:
        return None
    # Link começa com "https://", caminho absoluto com "/": nenhum vira flag.
    alvo = origem if isinstance(origem, str) else _caminho_seguro(origem)
    comando = [
        ffprobe, "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        alvo,
    ]
    try:
        # S603: mesma razão do ffmpeg acima — lista, binário do PATH, sem shell.
        resultado = subprocess.run(  # noqa: S603
            comando, capture_output=True, text=True, timeout=TIMEOUT_FFPROBE_SEGUNDOS
        )
    except (subprocess.TimeoutExpired, OSError):
        return None
    if resultado.returncode != 0:
        return None
    try:
        segundos = float(resultado.stdout.strip())
    except ValueError:
        # "N/A" quando o contêiner não diz a duração.
        return None
    inteiro = round(segundos)
    return inteiro if inteiro > 0 else None
