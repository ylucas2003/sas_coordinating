"""Schemas da frequência e dos simulados da coordenação SAS (docs/47 §14).

Fronteira HTTP em camelCase, como o resto do projeto (ver schemas/domain.py), e
espelhada em `web/src/tipos/coordenacaoSas.ts`.
"""

from typing import Literal

from pydantic import BaseModel

from .aulas_ao_vivo import TipoDeAula
from .notas_sas import ResultadoNaMateria


class AulaDaTurmaSas(BaseModel):
    titulo: str
    # Nula quando o título da sala do curso preparatório não diz a matéria.
    materia: str | None
    tipo: TipoDeAula
    # O instante; o dia na escola (Fortaleza) é o front que tira, como na aba
    # Aulas do aluno (`dominio/aulasAoVivo.ts::diaDaEscola`).
    iniciadaEm: str
    # Entra na conta da frequência: encerrada e não é tira-dúvidas
    # (app/aulas_ao_vivo.py::entra_na_conta).
    naConta: bool


class PresencaDoAlunoSas(BaseModel):
    id: str
    nome: str
    # Uma marca por aula, na ordem de `aulas`: "1" entrou, "0" foi chamado e não
    # entrou, "-" não foi chamado (ainda não estava no curso, ou a aula era de
    # outro aluno, como o laboratório de redação).
    presencas: str


class FrequenciaDaTurmaSas(BaseModel):
    # As aulas para as quais algum aluno ativo da turma foi chamado, em ordem.
    aulas: list[AulaDaTurmaSas]
    # Os alunos ativos da turma, em ordem alfabética.
    alunos: list[PresencaDoAlunoSas]


class SimuladoDaTurmaSas(BaseModel):
    numero: int
    ano: int
    # "AAAA-MM-DD": a janela em que a prova ficou aberta, em qualquer versão.
    aplicadoDe: str
    aplicadoAte: str
    questoes: int
    # A média de quem fez, nas duas turmas; nula se ninguém fez.
    mediaDasDuasTurmas: float | None


class ResultadoDoAlunoSas(BaseModel):
    numero: int
    situacao: Literal["fez", "faltou"]
    # Nula se faltou.
    nota: float | None
    # Vazia se faltou; na ordem da prova (Matemática, Física, Química, Inglês).
    materias: list[ResultadoNaMateria]


class AlunoNosSimuladosSas(BaseModel):
    id: str
    # Só os simulados em que o aluno estava listado, em ordem.
    resultados: list[ResultadoDoAlunoSas]


class SimuladosDaTurmaSas(BaseModel):
    simulados: list[SimuladoDaTurmaSas]
    alunos: list[AlunoNosSimuladosSas]
