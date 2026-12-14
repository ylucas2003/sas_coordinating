"""O que o compositor muda para a gravação assistida no SAS (docs/50 §6.2).

* O mp4 sai com o índice no começo (`+faststart`): sem isso o player do
  navegador baixa o fim do arquivo antes de tocar e não pula para o meio.
* A duração é a do arquivo, lida pelo ffprobe, e falhar em medir devolve None —
  nunca derruba a publicação da aula.

O teste de medida usa um vídeo sintético de 3 s gerado pelo próprio ffmpeg, e é
pulado na máquina sem ffmpeg (o container da API tem).

Rodar:  cd api && ./.venv/bin/python -m pytest tests/test_compositor_gravacao.py -q
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.gravacoes_aula import compositor


def test_o_mp4_sai_com_o_indice_no_comeco(monkeypatch, tmp_path):
    comandos: list[list[str]] = []

    def rodar(comando, **_kw):
        comandos.append(comando)
        return SimpleNamespace(returncode=0, stderr="", stdout="")

    monkeypatch.setattr(compositor.shutil, "which", lambda nome: f"/usr/bin/{nome}")
    monkeypatch.setattr(compositor.subprocess, "run", rodar)
    destino = tmp_path / "composto.mp4"

    compositor.compor(webcam=tmp_path / "webcams.mp4", tela_compartilhada=None, destino=destino)

    (comando,) = comandos
    i = comando.index("-movflags")
    assert comando[i + 1] == "+faststart"
    # Opção de SAÍDA: tem de vir depois das entradas e antes do arquivo final.
    assert comando[-1] == str(destino.resolve())
    assert i > max(j for j, arg in enumerate(comando) if arg == "-i")


def test_sem_ffprobe_a_duracao_e_nula(monkeypatch, tmp_path):
    monkeypatch.setattr(compositor.shutil, "which", lambda _nome: None)
    assert compositor.medir_duracao(tmp_path / "qualquer.mp4") is None


def test_ffprobe_que_nao_entende_o_arquivo_devolve_nula(monkeypatch, tmp_path):
    monkeypatch.setattr(compositor.shutil, "which", lambda nome: f"/usr/bin/{nome}")
    monkeypatch.setattr(
        compositor.subprocess, "run", lambda *_a, **_kw: SimpleNamespace(returncode=0, stdout="N/A\n", stderr="")
    )
    assert compositor.medir_duracao(tmp_path / "qualquer.mp4") is None


@pytest.mark.skipif(shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None, reason="sem ffmpeg")
def test_mede_a_duracao_de_um_mp4_de_verdade(tmp_path: Path):
    video = tmp_path / "tres-segundos.mp4"
    subprocess.run(  # noqa: S603 — binário do PATH, argumentos constantes
        [
            shutil.which("ffmpeg") or "ffmpeg", "-y", "-v", "error",
            "-f", "lavfi", "-i", "testsrc=size=160x120:rate=15:duration=3",
            "-f", "lavfi", "-i", "sine=frequency=440:duration=3",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest",
            "-movflags", "+faststart", str(video),
        ],
        check=True,
        capture_output=True,
    )

    assert compositor.medir_duracao(video) == 3
    texto = tmp_path / "nao-e-video.mp4"
    texto.write_text("isto não é um vídeo")
    assert compositor.medir_duracao(texto) is None
