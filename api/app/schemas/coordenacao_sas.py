"""Schemas da frequência e dos simulados da coordenação SAS (docs/47 §14) e do
observador SAS (docs/47 §15), que lê pelas mesmas funções com outro recorte.

Fronteira HTTP em camelCase, como o resto do projeto (ver schemas/domain.py), e
espelhada em `web/src/tipos/coordenacaoSas.ts`.
"""

from typing import Literal

from pydantic import BaseModel

from .aulas_ao_vivo import TipoDeAula
from .notas_sas import ResultadoNaMateria


class PresencaDoPrograma(BaseModel):
    # Todos os alunos SAS ativos, sem nome nem id: a referência do observador
    # (docs/47 §15.4). A taxa do programa num conjunto de aulas é a soma de
    # `entraram` ÷ a soma de `chamados`.
    chamados: int
    entraram: int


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
    # Só na resposta do observador: a presença do programa nesta aula.
    programa: PresencaDoPrograma | None = None


class PresencaDoAlunoSas(BaseModel):
    id: str
    nome: str
    # Uma marca por aula, na ordem de `aulas`: "1" entrou, "0" foi chamado e não
    # entrou, "-" não foi chamado (ainda não estava no curso, ou a aula era de
    # outro aluno, como o laboratório de redação).
    presencas: str
    # A escola do aluno — só na resposta da coordenação (o filtro por escola,
    # docs/47 §15.6). Nula se o aluno ainda não tem escola.
    escola: str | None = None
    # A turma do aluno — só na resposta do observador, cujos alunos estão nas
    # duas (docs/47 §15.8, decidido em 11/12: coluna e filtro).
    turma: int | None = None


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
    # A média de quem fez, nas duas turmas — todos os alunos SAS ativos, que é
    # também a referência do observador ("o programa"); nula se ninguém fez.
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


class EscolaDoObservadorSas(BaseModel):
    id: str
    nome: str
    # Quantos alunos dele estão nesta escola.
    alunos: int


class PerfilDoObservadorSas(BaseModel):
    # Nulo até o primeiro acesso (docs/47 §15.5).
    nome: str | None
    email: str
    temFoto: bool
