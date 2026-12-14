"""Os simulados produzidos pela coordenação: a leitura e a rota (docs/51, 0092).

O que se tranca aqui é o que erraria calado na tela:

* a coordenação SAS, o observador ou o aluno abrirem a lista (é só do Ari);
* as matérias fora da ordem da prova, ou o simulado mais novo no fim;
* as questões fora de ordem, ou as de um simulado aparecerem no outro;
* o PDF baixar em vez de abrir, ou o .zip tentar abrir no navegador;
* o link sair com a chave do Storage como nome de arquivo;
* a carga escrever fora da pasta dos simulados no Storage.

Dados inventados.

Rodar:  cd api && ./.venv/bin/python -m pytest tests/test_simulados_produzidos.py -q
"""

from __future__ import annotations

from urllib.parse import parse_qs, urlparse

import pytest
from fastapi.testclient import TestClient

from app import sessoes_validas, simulados_produzidos, storage
from app.auth import criar_token
from app.routes import simulados_produzidos as rota
from tests.fake_postgrest import FakeCliente


def _settings_local(tmp_path):
    return type("S", (), {
        "storage_dir": str(tmp_path), "storage_bucket": "sas-uploads",
        "jwt_secret_key": "x" * 32, "api_base_url": "http://localhost:8000",
    })()


def _simulado(id_: str, materia: str, numero: int, nivel: str = "padrao") -> dict:
    nome = {"Física": "fisica", "Matemática": "matematica"}[materia]
    identificador = f"ita-2fase-{nome}-{numero:02d}"
    return {
        "id": id_,
        "identificador": identificador,
        "vestibular": "ITA",
        "fase": 2,
        "materia": materia,
        "numero": numero,
        "nivel": nivel,
        "base_estatistica": "ITA 2023 a 2025",
        "aprovado_em": "2026-10-08",
        "prova_storage": f"simulados-produzidos/{identificador}/prova.pdf",
        "resolucao_storage": f"simulados-produzidos/{identificador}/resolucao.pdf",
        "fonte_latex_storage": f"simulados-produzidos/{identificador}/fonte-latex.zip",
    }


def _questao(simulado_id: str, numero: int, *topicos: str) -> tuple[str, dict]:
    return f"{simulado_id}|{numero}", {
        "simulado_produzido_id": simulado_id,
        "numero": numero,
        "topicos": list(topicos),
    }


def _banco() -> FakeCliente:
    simulados = [
        _simulado("f08", "Física", 8),
        _simulado("f14", "Física", 14, "dificil"),
        _simulado("m01", "Matemática", 1),
    ]
    questoes = [
        # Fora de ordem de propósito: a leitura ordena.
        _questao("f08", 2, "Estática"),
        _questao("f08", 1, "Fundamentos", "Gravitação"),
        _questao("f14", 1, "Cinemática", "Dinâmica"),
        _questao("m01", 1, "Polinômios", "Números Complexos"),
    ]
    return FakeCliente({
        "simulado_produzido": {s["id"]: s for s in simulados},
        "simulado_produzido_questao": dict(questoes),
        "usuario_coordenacao": {
            "c-ana": {"id": "c-ana", "ativo": True, "geracao_da_sessao": None},
        },
    })


@pytest.fixture
def local(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "get_settings", lambda: _settings_local(tmp_path))
    return tmp_path


# ─── A leitura ───────────────────────────────────────────────────────────────


def test_ordem_e_materia_da_prova_e_o_mais_novo_primeiro(local):
    saida = simulados_produzidos.listar(_banco())["simulados"]
    assert [s["identificador"] for s in saida] == [
        "ita-2fase-matematica-01",
        "ita-2fase-fisica-14",
        "ita-2fase-fisica-08",
    ]


def test_questoes_em_ordem_e_cada_uma_no_seu_simulado(local):
    por_id = {s["id"]: s for s in simulados_produzidos.listar(_banco())["simulados"]}
    assert por_id["f08"]["questoes"] == [
        {"numero": 1, "topicos": ["Fundamentos", "Gravitação"]},
        {"numero": 2, "topicos": ["Estática"]},
    ]
    assert por_id["f14"]["questoes"] == [{"numero": 1, "topicos": ["Cinemática", "Dinâmica"]}]
    assert por_id["f14"]["nivel"] == "dificil"
    assert por_id["f14"]["baseEstatistica"] == "ITA 2023 a 2025"
    assert por_id["f14"]["aprovadoEm"] == "2026-10-08"


def test_sem_simulado_devolve_lista_vazia_sem_consultar_questoes(local):
    banco = FakeCliente({"simulado_produzido": {}})
    assert simulados_produzidos.listar(banco) == {"simulados": []}


def test_os_pdfs_abrem_no_navegador_e_o_zip_baixa(local):
    f08 = next(s for s in simulados_produzidos.listar(_banco())["simulados"] if s["id"] == "f08")
    tokens = {
        parte: parse_qs(urlparse(url).query)["token"][0] for parte, url in f08["links"].items()
    }
    assert storage.token_abre_no_navegador(tokens["prova"]) is True
    assert storage.token_abre_no_navegador(tokens["resolucao"]) is True
    assert storage.token_abre_no_navegador(tokens["fonteLatex"]) is False
    assert storage.ler_token_download(tokens["prova"]) == (
        "simulados-produzidos/ita-2fase-fisica-08/prova.pdf",
        "ita-2fase-fisica-08-prova.pdf",
    )
    assert storage.ler_token_download(tokens["fonteLatex"])[1] == "ita-2fase-fisica-08-latex.zip"


def test_nome_do_arquivo_tira_o_acento_da_materia():
    simulado = _simulado("m01", "Matemática", 1)
    assert simulados_produzidos.nome_do_arquivo(simulado, "resolucao", "pdf") == (
        "ita-2fase-matematica-01-resolucao.pdf"
    )


# ─── O download ──────────────────────────────────────────────────────────────


def test_o_download_respeita_o_modo_do_link(local):
    from app.routes import arquivos

    destino = local / "simulados-produzidos" / "ita-2fase-fisica-08"
    destino.mkdir(parents=True)
    (destino / "prova.pdf").write_bytes(b"%PDF-1.5 falso")

    from fastapi import FastAPI

    app = FastAPI()
    app.include_router(arquivos.router)
    cliente = TestClient(app)

    def baixar(no_navegador: bool):
        url = storage.gerar_url_download_arquivo(
            "simulados-produzidos/ita-2fase-fisica-08/prova.pdf",
            nome_download="ita-2fase-fisica-08-prova.pdf",
            abrir_no_navegador=no_navegador,
        )
        return cliente.get(url.replace("http://localhost:8000", ""))

    aberto = baixar(True)
    assert aberto.status_code == 200
    assert aberto.headers["content-disposition"].startswith("inline;")
    assert aberto.headers["content-type"] == "application/pdf"
    baixado = baixar(False)
    assert baixado.headers["content-disposition"].startswith("attachment;")


# ─── A guarda de escrita no Storage ─────────────────────────────────────────


def test_o_storage_so_grava_os_tres_arquivos_na_pasta_do_simulado(local):
    chave = storage.salvar_arquivo_de_simulado_produzido(
        identificador="ita-2fase-fisica-08", nome_arquivo="prova.pdf", conteudo=b"%PDF-1.5"
    )
    assert chave == "simulados-produzidos/ita-2fase-fisica-08/prova.pdf"
    assert (local / chave).read_bytes() == b"%PDF-1.5"
    with pytest.raises(ValueError):
        storage.salvar_arquivo_de_simulado_produzido(
            identificador="../fotos-perfil", nome_arquivo="prova.pdf", conteudo=b"x"
        )
    with pytest.raises(ValueError):
        storage.salvar_arquivo_de_simulado_produzido(
            identificador="ita-2fase-fisica-08", nome_arquivo="senha.txt", conteudo=b"x"
        )


# ─── A rota ──────────────────────────────────────────────────────────────────


@pytest.fixture
def api(local, monkeypatch) -> TestClient:
    banco = _banco()
    monkeypatch.setattr(rota, "get_supabase", lambda: banco)
    monkeypatch.setattr(sessoes_validas, "get_supabase", lambda: banco)
    from app.main import create_app

    return TestClient(create_app())


def _bearer(**claims) -> dict:
    return {"Authorization": f"Bearer {criar_token(claims)}"}


@pytest.mark.parametrize("papel", ["coordenador", "administrador"])
def test_a_coordenacao_do_ari_le_nos_dois_papeis(api, papel):
    resposta = api.get(
        "/simulados-produzidos", headers=_bearer(sub="c-ana", tipo="coordenador", papel=papel)
    )
    assert resposta.status_code == 200, resposta.text
    simulados = resposta.json()["simulados"]
    assert len(simulados) == 3
    assert set(simulados[0]["links"]) == {"prova", "resolucao", "fonteLatex"}


@pytest.mark.parametrize(
    "claims",
    [
        {"sub": "c-sas", "tipo": "coordenador_sas"},
        {"sub": "o-olga", "tipo": "observador_sas"},
        {"sub": "a-1", "tipo": "aluno", "aluno_id": "a-1"},
        {"sub": "k-1", "tipo": "cantina", "cantina_id": "k-1"},
    ],
)
def test_quem_nao_e_coordenacao_do_ari_nao_le(api, claims):
    resposta = api.get("/simulados-produzidos", headers=_bearer(**claims))
    # 401 quando a sessão nem confere (a conta SAS e a do observador não estão
    # no banco falso); 403 quando confere e o guard recusa. Os dois fecham.
    assert resposta.status_code in (401, 403)


def test_sem_sessao_nao_le(api):
    assert api.get("/simulados-produzidos").status_code == 401
