"""O que cada população tem — o catálogo único de capacidades (docs/47 §9).

A plataforma tem duas populações, Ari de Sá e SAS, com a mesma identidade visual
e áreas de tamanhos diferentes. A pergunta "o aluno SAS tem a aba Provas?" tem
UMA resposta, e ela mora aqui. Ligar uma função de um lado no outro é acrescentar
a população na linha dela — o backend abre a rota, o front mostra a aba.

O front tem a cópia deste catálogo em `web/src/dominio/capacidades.ts`, e
`tests/test_capacidades.py` reprova se as duas divergirem. É o padrão do
catálogo de cartões do chat (`ferramentas.TIPOS_DE_ARTEFATO`).

Duas camadas, e as duas fecham por omissão:

  * o TIPO da sessão (`aluno_sas`, `coordenador_sas`) faz toda rota antiga
    recusar o SAS sem ninguém lembrar dela (app/auth.py);
  * a CAPACIDADE é o que abre. Capacidade desconhecida é erro no import, não
    acesso.

⚠️ **Ligar não é o mesmo que funcionar.** Para o ALUNO quase toda rota filtra pelo
`aluno_id` do token, então ligar costuma bastar: ele vê o que é dele. Para a
COORDENAÇÃO as telas leem "todos os alunos do bloco", e as consultas de hoje não
sabem de população — ligar `coordenacao.painel` para o SAS sem antes dar escopo
a elas mostraria o Ari de Sá ao coordenador SAS. Por isso as capacidades da
coordenação SAS ficam fora daqui até o bloco virar entidade (docs/47 §9.4), e a
coordenação SAS tem rotas próprias (`routes/coordenacao_sas.py`).
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from functools import cache

from fastapi import Depends, HTTPException, status

from .auth import get_current_user
from .populacao import POPULACAO_ARI_DE_SA, POPULACAO_SAS

_AMBAS = frozenset({POPULACAO_ARI_DE_SA, POPULACAO_SAS})
_SO_ARI_DE_SA = frozenset({POPULACAO_ARI_DE_SA})
_SO_SAS = frozenset({POPULACAO_SAS})

#: De que população e de que lado é cada tipo de sessão. A cantina não está aqui
#: de propósito: ela não é de população nenhuma e não tem capacidade nenhuma.
POPULACAO_DO_TIPO: dict[str, str] = {
    "aluno": POPULACAO_ARI_DE_SA,
    "coordenador": POPULACAO_ARI_DE_SA,
    "aluno_sas": POPULACAO_SAS,
    "coordenador_sas": POPULACAO_SAS,
    "observador_sas": POPULACAO_SAS,
}
#: O LADO é o prefixo da capacidade. O observador SAS tem um lado PRÓPRIO, e não
#: o da coordenação (docs/47 §15.7): com `coordenacao`, toda capacidade
#: `coordenacao.*` do SAS — o Banco e o "Entrar como um aluno" inclusive — se
#: abriria para gente de fora da escola SAS, que só pode ver as quatro telas dele.
LADO_DO_TIPO: dict[str, str] = {
    "aluno": "aluno",
    "aluno_sas": "aluno",
    "coordenador": "coordenacao",
    "coordenador_sas": "coordenacao",
    "observador_sas": "observador",
}

#: {capacidade: populações que a têm}. O prefixo é o LADO: uma capacidade
#: `aluno.*` nunca vale para sessão de coordenação, e vice-versa.
CAPACIDADES: dict[str, frozenset[str]] = {
    # ── Área do aluno (docs/47 §5) ───────────────────────────────────────
    # A aba Estudar: estatísticas e horário de estudos — o que as duas
    # populações têm nela.
    "aluno.estudar": _AMBAS,
    # O banco de questões do lado do aluno: os cartões Banco e Meu progresso da
    # aba Estudar, as listas, o treino e a questão em tela cheia, e o "Ver as
    # questões" das Estatísticas. Só o Ari de Sá desde 11/12, a pedido do
    # usuário (docs/47 §5.1). As rotas de questão e de lista (`/banco/questoes`,
    # `/banco/listas`) ficam no `get_current_user`, porque a coordenação também
    # as usa; o que fecha aqui é o dado pessoal (`/banco/estudo`, `/banco/progresso`).
    "aluno.banco": _SO_ARI_DE_SA,
    "aluno.hoje": _SO_ARI_DE_SA,
    "aluno.provas": _SO_ARI_DE_SA,
    "aluno.jornada": _SO_ARI_DE_SA,
    # O agente de IA (docs/47 §5.2).
    "aluno.tio_leo": _SO_ARI_DE_SA,
    # Mostrar o que é `mock` ou `sem-rota` no inventário, com a tarja (docs/47 §4).
    "aluno.mock": _SO_ARI_DE_SA,
    "aluno.cantina": _SO_ARI_DE_SA,
    # A aba Aulas: o calendário das aulas ao vivo e a presença nelas (docs/47
    # §12). Só o SAS: é ele quem tem aula ao vivo no Canvas — o aluno do Ari de
    # Sá tem aula presencial, e a presença dele não passa pelo SAS.
    "aluno.aulas": _SO_SAS,
    # A aba Notas: os simulados do ano, com nota e acertos por matéria (docs/47
    # §13). Só o SAS: as notas dele vêm das planilhas de uma plataforma de
    # provas de fora (0088); as do Ari de Sá são a aba Provas, do Canvas.
    "aluno.notas": _SO_SAS,
    # ── Coordenação (docs/47 §5.4) ───────────────────────────────────────
    "coordenacao.alunos": _AMBAS,
    "coordenacao.banco": _AMBAS,
    "coordenacao.painel": _SO_ARI_DE_SA,
    "coordenacao.provas": _SO_ARI_DE_SA,
    "coordenacao.administracao": _SO_ARI_DE_SA,
    "coordenacao.assistente": _SO_ARI_DE_SA,
    # Entrar como um aluno, só para leitura (docs/49). Nas duas desde o começo,
    # e sem o risco do §9.3: a rota não lê "todos os alunos do bloco", ela
    # escolhe a população pela sessão (`routes/visualizacao.py`).
    "coordenacao.entrar_como_aluno": _AMBAS,
    # Entrar como um observador SAS, só para leitura (docs/47 §15.11): o mesmo
    # gesto de cima, para conferir o que o ponto focal de uma escola vê. Só a
    # coordenação SAS, porque o observador só existe no SAS.
    "coordenacao.entrar_como_observador": _SO_SAS,
    # A frequência nas aulas ao vivo, por aluno, semana e mês, e as faixas dela
    # (docs/47 §14). Só o SAS, como `aluno.aulas`: é ele quem tem
    # aula ao vivo no Canvas. Não é `coordenacao.painel` ligado para o SAS — a
    # rota é outra e lê pela turma SAS (`routes/coordenacao_sas.py`).
    "coordenacao.aulas": _SO_SAS,
    # Os simulados da plataforma de provas de fora, por turma (docs/47 §14), o
    # par de `aluno.notas`. As Provas do Ari de Sá são `coordenacao.provas`.
    "coordenacao.notas": _SO_SAS,
    # ── Observador SAS (docs/47 §15) ─────────────────────────────────────
    # O ponto focal da escola parceira: a frequência (Painel, Alunos, Aulas e a
    # ficha) e os simulados (Provas) dos alunos das linhas dele na planilha. O
    # par das duas de cima, pelas rotas `routes/observador_sas.py`, que tiram os
    # alunos do token. Nada mais (decisão de 11/12/2026).
    "observador.aulas": _SO_SAS,
    "observador.notas": _SO_SAS,
}


def populacao_da_sessao(user: dict) -> str | None:
    return POPULACAO_DO_TIPO.get(user.get("tipo") or "")


def tem_capacidade(user: dict, capacidade: str) -> bool:
    """A sessão tem a capacidade? Tipo sem população (cantina, desconhecido) não tem nenhuma."""
    if capacidade not in CAPACIDADES:
        raise KeyError(f"capacidade desconhecida: {capacidade}")
    lado = capacidade.split(".", 1)[0]
    tipo = user.get("tipo") or ""
    return LADO_DO_TIPO.get(tipo) == lado and populacao_da_sessao(user) in CAPACIDADES[capacidade]


@cache
def exigir_capacidade(capacidade: str) -> Callable[..., Awaitable[dict]]:
    """O guard de uma rota que pertence a uma capacidade.

    `@cache` para a MESMA capacidade devolver o MESMO guard: é o que deixa os
    testes perguntarem "esta rota exige `aluno.estudar`?" por identidade, e o
    `dependency_overrides` do FastAPI funcionar.

    A capacidade é conferida no IMPORT: um nome digitado errado derruba a API ao
    subir, em vez de virar uma rota que ninguém alcança ou que todo mundo alcança.
    """
    if capacidade not in CAPACIDADES:
        raise KeyError(f"capacidade desconhecida: {capacidade}")
    lado = capacidade.split(".", 1)[0]

    async def guard(user: dict = Depends(get_current_user)) -> dict:
        if not tem_capacidade(user, capacidade):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Esta conta não tem acesso a esta parte do SAS.",
            )
        # A identidade que as rotas daquele lado usam para filtrar. Sem ela a
        # rota não filtraria nada — e "não filtra nada" é ver todo mundo.
        identidade = user.get("aluno_id") if lado == "aluno" else user.get("sub")
        if not identidade:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Token sem identidade",
            )
        return user

    guard.__name__ = f"exigir_{capacidade.replace('.', '_')}"
    guard.__qualname__ = guard.__name__
    return guard
