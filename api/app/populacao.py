"""As duas populações da plataforma: Ari de Sá e SAS (docs/47).

O aluno SAS mora em `aluno`, como o do Ari de Sá, e quem os separa é a coluna
`aluno.populacao` (0083). A separação tem dois lados:

  * **o que o aluno SAS vê** é decidido pelo TIPO da sessão (`aluno_sas`), que
    fecha por construção: rota que não o aceita explicitamente o recusa
    (app/auth.py);
  * **o que a coordenação do Ari de Sá vê** NÃO fecha sozinho: toda leitura de
    `aluno` que lista gente sem passar pela matrícula de uma turma do Ari de Sá
    enxergaria as duas populações. É para essas que existe `sem_alunos_sas`.

As leituras que chegam ao aluno por matrícula, por nota ou por id vindo de uma
delas não precisam do filtro: o aluno SAS não tem matrícula em turma do Ari de
Sá nem nota de prova de lá. docs/47 §8 lista as que receberam o filtro.
"""

from __future__ import annotations

from typing import TypeVar

POPULACAO_ARI_DE_SA = "ari_de_sa"
POPULACAO_SAS = "sas"

_Consulta = TypeVar("_Consulta")


def sem_alunos_sas(consulta: _Consulta) -> _Consulta:
    """A mesma consulta de `aluno`, sem os alunos SAS.

    `neq` e não `eq("populacao", "ari_de_sa")`: a coluna é NOT NULL com CHECK de
    dois valores (0083), então as duas formas devolvem as mesmas linhas no
    banco — e esta diz o que se quer, que é tirar o SAS, sem obrigar cada linha
    de teste escrita antes da 0083 a ganhar a coluna.
    """
    return consulta.neq("populacao", POPULACAO_SAS)  # type: ignore[attr-defined]
