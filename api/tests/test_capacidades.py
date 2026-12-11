"""O catálogo de capacidades por população (docs/47 §9).

Duas cópias, uma em cada lado — `app/capacidades.py` abre a rota,
`web/src/dominio/capacidades.ts` mostra a aba —, e uma pergunta só: "esta
população tem isto?". Se as duas divergirem, o front mostra uma aba que o
servidor recusa (403 na cara do aluno) ou esconde uma que o servidor abre. Este
teste é o que impede, no padrão de `CATALOGO_DE_ARTEFATOS`
(`test_chat_ferramentas.py`).

Rodar:  cd api && ./.venv/bin/python -m pytest tests/test_capacidades.py -q
"""

from __future__ import annotations

import asyncio
import re
from pathlib import Path

import pytest
from fastapi import HTTPException

from app.capacidades import CAPACIDADES, exigir_capacidade, tem_capacidade

_FRONT = Path(__file__).resolve().parents[2] / "web" / "src" / "dominio" / "capacidades.ts"


def _catalogo_do_front() -> dict[str, frozenset[str]]:
    if not _FRONT.exists():
        pytest.skip("sem o front ao lado (imagem só da API)")
    texto = _FRONT.read_text(encoding="utf-8")
    constantes = {
        nome: frozenset(re.findall(r"'([a-z_]+)'", corpo))
        for nome, corpo in re.findall(r"const ([A-Z_]+): readonly Populacao\[\] = \[(.*?)\];", texto)
    }
    bloco = re.search(r"export const CAPACIDADES[^=]*= \{(.*?)\n\};", texto, re.S)
    assert bloco, "CAPACIDADES sumiu de web/src/dominio/capacidades.ts"
    return {
        chave: constantes[valor]
        for chave, valor in re.findall(r"'([a-z_.]+)': ([A-Z_]+),", bloco.group(1))
    }


def test_front_e_back_tem_o_mesmo_catalogo():
    assert _catalogo_do_front() == CAPACIDADES


def test_o_aluno_sas_tem_estudar_aulas_e_notas():
    """Estudar desde 01/12, Aulas desde 08/12 e Notas desde 09/12 (docs/47 §1).
    Mudar isto é decisão de produto, e o teste obriga a decisão a passar pelo doc."""
    do_aluno_sas = sorted(c for c in CAPACIDADES if tem_capacidade({"tipo": "aluno_sas"}, c))
    assert do_aluno_sas == ["aluno.aulas", "aluno.estudar", "aluno.notas"]


def test_o_banco_do_aluno_e_so_do_ari_de_sa():
    """Os cartões Banco e Meu progresso saíram do Estudar do SAS em 11/12, a
    pedido do usuário (docs/47 §5.1). O Estudar do SAS fica com Estatísticas e
    Horário de estudos."""
    assert tem_capacidade({"tipo": "aluno"}, "aluno.banco")
    assert not tem_capacidade({"tipo": "aluno_sas"}, "aluno.banco")
    assert not tem_capacidade({"tipo": "coordenador_sas"}, "aluno.banco")


def test_a_aba_notas_e_so_do_sas():
    """As notas do Ari de Sá são a aba Provas, do Canvas; a aba Notas lê as
    planilhas da plataforma de provas do SAS (docs/47 §13)."""
    assert not tem_capacidade({"tipo": "aluno"}, "aluno.notas")
    assert not tem_capacidade({"tipo": "coordenador_sas"}, "aluno.notas")


def test_a_aba_aulas_e_so_do_sas():
    """O aluno do Ari de Sá não tem aula ao vivo no Canvas: a aba não existe para
    ele, e a rota o recusa (docs/47 §12)."""
    assert not tem_capacidade({"tipo": "aluno"}, "aluno.aulas")
    assert not tem_capacidade({"tipo": "coordenador_sas"}, "aluno.aulas")


def test_a_coordenacao_sas_tem_aulas_e_notas_da_turma():
    """Frequência e simulados da turma desde 10/12 (docs/47 §14), só do SAS: a
    coordenação do Ari de Sá não tem aula ao vivo nem a plataforma de provas, e
    o aluno não lê a turma."""
    da_coordenacao_sas = sorted(
        c for c in CAPACIDADES if tem_capacidade({"tipo": "coordenador_sas"}, c)
    )
    assert da_coordenacao_sas == [
        "coordenacao.alunos", "coordenacao.aulas", "coordenacao.banco",
        "coordenacao.entrar_como_aluno", "coordenacao.entrar_como_observador", "coordenacao.notas",
    ]
    for tipo in ("coordenador", "aluno_sas", "aluno"):
        assert not tem_capacidade({"tipo": tipo}, "coordenacao.aulas"), tipo
        assert not tem_capacidade({"tipo": tipo}, "coordenacao.notas"), tipo


def test_so_a_coordenacao_sas_entra_como_observador():
    """O observador só existe no SAS (docs/47 §15.11): a coordenação do Ari de
    Sá entra como aluno, mas não como observador."""
    for tipo in ("coordenador", "aluno", "aluno_sas", "observador_sas"):
        assert not tem_capacidade({"tipo": tipo}, "coordenacao.entrar_como_observador"), tipo
    assert tem_capacidade({"tipo": "coordenador_sas"}, "coordenacao.entrar_como_observador")


def test_a_coordenacao_sas_nao_tem_capacidade_que_le_todos_os_alunos():
    """⚠️ Ligar não é funcionar (docs/47 §9.3). Painel, provas, administração e
    assistente leem todos os alunos do bloco por consultas que não sabem de
    população; ligá-los para o SAS antes do bloco virar entidade mostraria o Ari
    de Sá ao coordenador SAS."""
    for capacidade in ("coordenacao.painel", "coordenacao.provas",
                       "coordenacao.administracao", "coordenacao.assistente"):
        assert not tem_capacidade({"tipo": "coordenador_sas"}, capacidade), capacidade


def test_capacidade_desconhecida_falha_no_import():
    with pytest.raises(KeyError):
        exigir_capacidade("aluno.inexistente")


def test_o_mesmo_nome_devolve_o_mesmo_guard():
    """É o que deixa o teste de rota perguntar por identidade e o
    `dependency_overrides` funcionar."""
    assert exigir_capacidade("aluno.estudar") is exigir_capacidade("aluno.estudar")


@pytest.mark.parametrize(
    "sessao",
    [
        {"tipo": "coordenador", "sub": "c1", "papel": "administrador"},
        {"tipo": "coordenador_sas", "sub": "c2"},
        {"tipo": "cantina", "sub": "k1", "cantina_id": "x"},
        {"tipo": "aluno_sas", "sub": "a1"},  # sem aluno_id: não filtraria nada
    ],
)
def test_guard_do_estudar_recusa_quem_nao_e_aluno_com_identidade(sessao):
    with pytest.raises(HTTPException) as erro:
        asyncio.run(exigir_capacidade("aluno.estudar")(sessao))
    assert erro.value.status_code == 403
