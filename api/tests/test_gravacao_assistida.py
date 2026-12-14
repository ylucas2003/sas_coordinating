"""A gravação assistida no SAS — a regra de `app/gravacao_assistida.py` (docs/50).

O que se tranca aqui é o que daria presença a quem não assistiu, ou tiraria de
quem assistiu, sem erro nenhum:

* rever o mesmo trecho contar duas vezes, ou pular para o fim contar o meio;
* dois envios seguidos deixarem um buraco de milissegundos entre os trechos e a
  conta nunca chegar ao fim do vídeo — ou uma tolerância fechar um buraco de
  verdade;
* um cliente forjado ganhar mais que 2x o tempo de relógio, por mais que mande —
  inclusive a armadilha da folga por envio (docs/50 §4.2), que com um envio
  por segundo deixaria passar 62 s de vídeo por segundo;
* quem assiste normalmente, a 1x ou a 2x, perder um segundo que seja;
* `assistida_em` mudar ou voltar a nulo depois de gravado;
* a rota registrar progresso de aula para a qual o aluno não foi chamado, ou de
  vídeo sem a duração medida.

Dados inventados — nenhum id daqui existe no Canvas.

Rodar:  cd api && ./.venv/bin/python -m pytest tests/test_gravacao_assistida.py -q
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from app import gravacao_assistida as regra
from app.gravacao_assistida import (
    LIMIAR,
    MAXIMO_DE_TRECHOS,
    TETO_DO_SALDO,
    DuracaoDesconhecida,
    _so_o_novo,
    aplicar_envio,
    juntar,
    registrar_progresso,
    somar,
    video_da_aula,
)
from app.schemas.aulas_ao_vivo import EnvioDeProgresso
from tests.fake_postgrest import FakeCliente

INICIO = datetime(2026, 12, 14, 15, 0, tzinfo=UTC)
DURACAO = 5400.0  # 90 min


def _depois(segundos: float) -> datetime:
    return INICIO + timedelta(seconds=segundos)


# ─── A união dos trechos ─────────────────────────────────────────────────


def test_juntar_une_o_que_se_sobrepoe_e_o_que_se_toca_e_mantem_o_buraco():
    assert juntar([(50, 60), (0, 10), (5, 20), (20, 30), (40, 45)]) == [(0, 30), (40, 45), (50, 60)]


def test_so_o_novo_devolve_apenas_o_que_ainda_nao_foi_visto():
    vistos = [(10, 20), (30, 40)]
    assert _so_o_novo(vistos, 0, 50) == [(0, 10), (20, 30), (40, 50)]
    assert _so_o_novo(vistos, 12, 18) == []
    assert _so_o_novo(vistos, 15, 35) == [(20, 30)]


def test_rever_nao_conta_duas_vezes_e_pular_nao_conta_o_que_foi_pulado():
    linha = aplicar_envio(None, [(0, 60)], posicao=60, duracao=DURACAO, agora=INICIO)
    # Voltou e reviu o mesmo minuto, depois pulou para 50 min e viu 30 s.
    linha = aplicar_envio(linha, [(0, 60), (3000, 3030)], posicao=3030, duracao=DURACAO, agora=_depois(60))

    assert linha["trechos"] == [[0, 60], [3000, 3030]]
    assert linha["segundos_assistidos"] == 90


def test_trechos_de_envios_seguidos_se_juntam_sem_tolerancia():
    """O navegador fecha um trecho e abre o seguinte na MESMA posição do vídeo.
    Com o arredondamento igual dos dois lados, eles se juntam — sem tolerância,
    que deixaria um buraco de verdade virar vídeo assistido."""
    linha = aplicar_envio(None, [(0, 30.00049)], posicao=30, duracao=DURACAO, agora=INICIO)
    linha = aplicar_envio(linha, [(30.00049, 60)], posicao=60, duracao=DURACAO, agora=_depois(30))
    linha = aplicar_envio(linha, [(60.5, 90)], posicao=90, duracao=DURACAO, agora=_depois(60))

    assert linha["trechos"] == [[0, 60], [60.5, 90]]


def test_trecho_fora_do_video_e_cortado_para_dentro_dele():
    linha = aplicar_envio(None, [(5380, 5500)], posicao=5500, duracao=DURACAO, agora=INICIO)

    assert linha["trechos"] == [[5380, 5400]]
    assert linha["ultima_posicao_segundos"] == 5400


# ─── O balde ─────────────────────────────────────────────────────────────


def test_o_primeiro_envio_traz_no_maximo_o_teto_do_balde():
    """Um cliente forjado manda o vídeo inteiro de uma vez: passam 120 s."""
    linha = aplicar_envio(None, [(0, DURACAO)], posicao=DURACAO, duracao=DURACAO, agora=INICIO)

    assert linha["segundos_assistidos"] == int(TETO_DO_SALDO)
    assert linha["saldo_segundos"] == 0
    assert linha["assistida_em"] is None


def test_um_envio_por_segundo_nao_passa_de_2x_o_tempo_de_relogio():
    """A armadilha da folga por envio (docs/50 §4.2): com "2 × decorrido + 60 s"
    por envio, um envio por segundo daria 62 s de vídeo por segundo. Com o
    balde, 100 envios em 99 s trazem no máximo 120 + 2 × 99."""
    linha = None
    for i in range(100):
        ini = i * 62.0
        linha = aplicar_envio(linha, [(ini, ini + 62)], posicao=ini + 62, duracao=DURACAO, agora=_depois(i))

    assert linha is not None
    assert linha["segundos_assistidos"] <= TETO_DO_SALDO + 2 * 99


@pytest.mark.parametrize("velocidade", [1.0, 1.5, 2.0])
def test_quem_assiste_ate_2x_nao_perde_nenhum_segundo(velocidade):
    """Aula inteira, um envio a cada 25 a 35 s (o sorteio do navegador)."""
    intervalos = [25, 35, 30, 27, 33] * 200
    linha, relogio, video = None, 0.0, 0.0
    for intervalo in intervalos:
        if video >= DURACAO:
            break
        fim = min(DURACAO, video + intervalo * velocidade)
        relogio += intervalo
        linha = aplicar_envio(linha, [(video, fim)], posicao=fim, duracao=DURACAO, agora=_depois(relogio))
        video = fim

    assert linha is not None
    assert linha["segundos_assistidos"] == int(DURACAO)


def test_a_pausa_enche_o_balde_so_ate_o_teto():
    linha = aplicar_envio(None, [(0, 120)], posicao=120, duracao=DURACAO, agora=INICIO)
    # Uma hora depois: o balde voltou ao teto, e não a 7.200 s.
    linha = aplicar_envio(linha, [(120, 3000)], posicao=3000, duracao=DURACAO, agora=_depois(3600))

    assert linha["segundos_assistidos"] == 240


def test_rever_nao_gasta_o_balde():
    linha = aplicar_envio(None, [(0, 100)], posicao=100, duracao=DURACAO, agora=INICIO)
    # Revendo o que já viu, e só 1 s de vídeo novo: o saldo cai 1 s.
    linha = aplicar_envio(linha, [(0, 101)], posicao=101, duracao=DURACAO, agora=INICIO)

    assert linha["saldo_segundos"] == pytest.approx(TETO_DO_SALDO - 101)


# ─── O limiar ────────────────────────────────────────────────────────────


def _assistir_ate(segundos: float) -> dict[str, Any]:
    """Assiste de 0 até `segundos` a 1x, um envio a cada 30 s."""
    linha, video, relogio = None, 0.0, 0.0
    while video < segundos:
        fim = min(segundos, video + 30)
        relogio += 30
        linha = aplicar_envio(linha, [(video, fim)], posicao=fim, duracao=DURACAO, agora=_depois(relogio))
        video = fim
    assert linha is not None
    return linha


def test_conta_a_partir_de_80_por_cento_e_nao_antes():
    assert _assistir_ate(LIMIAR * DURACAO - 1)["assistida_em"] is None
    assert _assistir_ate(LIMIAR * DURACAO)["assistida_em"] is not None


def test_assistida_em_nao_muda_depois_de_gravada():
    linha = _assistir_ate(LIMIAR * DURACAO)
    quando = linha["assistida_em"]

    linha = aplicar_envio(linha, [(4400, 4500)], posicao=4500, duracao=DURACAO, agora=_depois(99999))

    assert linha["assistida_em"] == quando


def test_posicao_nula_mantem_a_ultima_guardada():
    linha = aplicar_envio(None, [(0, 30)], posicao=30, duracao=DURACAO, agora=INICIO)
    linha = aplicar_envio(linha, [], posicao=None, duracao=DURACAO, agora=_depois(10))

    assert linha["ultima_posicao_segundos"] == 30
    assert linha["primeiro_envio_em"] == INICIO.isoformat()


def test_somar():
    assert somar([(0, 10), (20, 25)]) == 15


# ─── As operações das rotas ──────────────────────────────────────────────


def _banco(*, entrou: bool | None = False, duracao: int | None = 5400, com_gravacao: bool = True) -> FakeCliente:
    presencas = {} if entrou is None else {"a1|eu": {"aula_id": "a1", "aluno_id": "eu", "entrou": entrou}}
    gravacoes = (
        {
            "g1": {
                "curso_id": "691",
                "conferencia_id": "101",
                "status": "publicado",
                "s3_bucket": "bucket-de-teste",
                "s3_chave_composto": "aulas/691/101.mp4",
                "duracao_video_segundos": duracao,
            }
        }
        if com_gravacao
        else {}
    )
    return FakeCliente({
        "presenca_aula_ao_vivo_sas": presencas,
        "aula_ao_vivo_sas": {
            "a1": {"id": "a1", "canvas_curso_id": "691", "canvas_conferencia_id": "100", "salas_juntadas": ["101"]}
        },
        "aula_gravacao": gravacoes,
        "progresso_gravacao_aula": {},
    })


@pytest.fixture
def sem_s3(monkeypatch):
    chamadas: list[tuple[str, str, int]] = []

    def assinar(bucket: str, chave: str, *, validade_segundos: int) -> str:
        chamadas.append((bucket, chave, validade_segundos))
        return f"https://{bucket}.s3.amazonaws.com/{chave}?assinado"

    monkeypatch.setattr(regra.armazenamento_s3, "url_assinada", assinar)
    return chamadas


def test_registrar_progresso_grava_uma_linha_e_junta_com_a_que_existe(sem_s3):
    banco = _banco()

    primeiro = registrar_progresso(banco, "eu", "a1", [(0, 30)], posicao=30, agora=INICIO)
    segundo = registrar_progresso(banco, "eu", "a1", [(30, 60)], posicao=60, agora=_depois(30))

    assert primeiro == {"duracaoSegundos": 5400, "segundosAssistidos": 30, "ultimaPosicaoSegundos": 30,
                        "assistidaEm": None}
    assert segundo is not None
    assert segundo["segundosAssistidos"] == 60
    (linha,) = banco.db["progresso_gravacao_aula"].values()
    assert linha["aluno_id"] == "eu"
    assert linha["aula_id"] == "a1"
    assert linha["trechos"] == [[0, 60]]


def test_aula_para_a_qual_o_aluno_nao_foi_chamado_nao_registra_nem_mostra_video(sem_s3):
    banco = _banco(entrou=None)

    assert registrar_progresso(banco, "eu", "a1", [(0, 30)], posicao=30, agora=INICIO) is None
    assert video_da_aula(banco, "eu", "a1") is None
    assert banco.db["progresso_gravacao_aula"] == {}
    assert sem_s3 == []


def test_aula_sem_gravacao_nao_registra(sem_s3):
    banco = _banco(com_gravacao=False)

    assert registrar_progresso(banco, "eu", "a1", [(0, 30)], posicao=30, agora=INICIO) is None
    assert video_da_aula(banco, "eu", "a1") is None


def test_gravacao_sem_duracao_toca_mas_nao_registra(sem_s3):
    banco = _banco(duracao=None)

    with pytest.raises(DuracaoDesconhecida):
        registrar_progresso(banco, "eu", "a1", [(0, 30)], posicao=30, agora=INICIO)
    video = video_da_aula(banco, "eu", "a1", agora=INICIO)

    assert video is not None
    assert video["duracaoSegundos"] is None
    assert banco.db["progresso_gravacao_aula"] == {}


def test_video_da_aula_assina_o_arquivo_da_sala_juntada_e_traz_o_progresso(sem_s3):
    banco = _banco(entrou=True)
    registrar_progresso(banco, "eu", "a1", [(0, 30)], posicao=30, agora=INICIO)

    video = video_da_aula(banco, "eu", "a1", agora=INICIO)

    assert video is not None
    assert sem_s3 == [("bucket-de-teste", "aulas/691/101.mp4", 4 * 3600)]
    assert video["url"].startswith("https://bucket-de-teste.s3.amazonaws.com/")
    assert video["validaAte"] == (INICIO + timedelta(hours=4)).isoformat()
    assert video["limiar"] == LIMIAR
    assert video["trechos"] == [[0, 30]]
    assert video["ultimaPosicaoSegundos"] == 30


# ─── A fronteira HTTP ────────────────────────────────────────────────────


def test_envio_recusa_segundo_negativo_nan_e_trechos_demais():
    with pytest.raises(ValidationError):
        EnvioDeProgresso(trechos=[(-1, 10)])
    with pytest.raises(ValidationError):
        EnvioDeProgresso(trechos=[(0, float("nan"))])
    with pytest.raises(ValidationError):
        EnvioDeProgresso(trechos=[(0, float("inf"))])
    with pytest.raises(ValidationError):
        EnvioDeProgresso(trechos=[(i, i + 1) for i in range(MAXIMO_DE_TRECHOS + 1)])
    assert EnvioDeProgresso(trechos=[]).posicao is None


def test_rotas_respondem_404_e_409_com_o_aluno_do_token(monkeypatch, sem_s3):
    from uuid import UUID

    from app.routes import aulas_ao_vivo as rota

    aula = UUID("00000000-0000-0000-0000-0000000000a1")
    usuario = {"tipo": "aluno_sas", "sub": "eu", "aluno_id": "eu"}

    def banco_com_id(**kw: Any) -> FakeCliente:
        banco = _banco(**kw)
        banco.db["presenca_aula_ao_vivo_sas"] = {
            k: {**v, "aula_id": str(aula)} for k, v in banco.db["presenca_aula_ao_vivo_sas"].items()
        }
        banco.db["aula_ao_vivo_sas"] = {str(aula): {**banco.db["aula_ao_vivo_sas"]["a1"], "id": str(aula)}}
        return banco

    monkeypatch.setattr(rota, "get_supabase", lambda: banco_com_id(entrou=None))
    with pytest.raises(HTTPException) as erro:
        rota.video(aula, usuario)
    assert erro.value.status_code == 404

    monkeypatch.setattr(rota, "get_supabase", lambda: banco_com_id(duracao=None))
    with pytest.raises(HTTPException) as erro:
        rota.progresso(aula, EnvioDeProgresso(trechos=[(0, 30)], posicao=30), usuario)
    assert erro.value.status_code == 409

    banco = banco_com_id()
    monkeypatch.setattr(rota, "get_supabase", lambda: banco)
    registrado = rota.progresso(aula, EnvioDeProgresso(trechos=[(0, 30)], posicao=30), usuario)
    assert registrado.segundosAssistidos == 30
    assert rota.video(aula, usuario).segundosAssistidos == 30


def test_url_assinada_e_sigv4_e_vence(monkeypatch):
    """Sem rede: o boto3 assina localmente. O host é o do bucket, e a validade
    vai no próprio link (X-Amz-Expires)."""
    from app.gravacoes_aula import armazenamento_s3

    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "AKIAFALSAPARATESTE00")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "segredo-falso-de-teste")
    armazenamento_s3._cliente_que_assina.cache_clear()
    try:
        url = armazenamento_s3.url_assinada("bucket-de-teste", "aulas/691/101.mp4", validade_segundos=14400)
    finally:
        armazenamento_s3._cliente_que_assina.cache_clear()

    assert url.startswith("https://bucket-de-teste.s3.amazonaws.com/aulas/691/101.mp4?")
    assert "X-Amz-Algorithm=AWS4-HMAC-SHA256" in url
    assert "X-Amz-Expires=14400" in url
