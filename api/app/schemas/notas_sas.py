"""Schemas da aba Notas do aluno SAS (docs/47 §13).

Fronteira HTTP em camelCase, como o resto do projeto (ver schemas/domain.py), e
espelhada em `web/src/tipos/notasSas.ts`.
"""

from typing import Literal

from pydantic import BaseModel


class ResultadoNaMateria(BaseModel):
    materia: str
    acertos: int
    questoes: int
    # A nota da matéria na plataforma, de 0 a 10. Pode diferir de acertos ÷
    # questões em 0,1 quando as questões têm peso diferente (0088).
    nota: float


class SimuladoDoAluno(BaseModel):
    numero: int
    ano: int
    # "AAAA-MM": o mês em que a prova abriu.
    mes: str
    situacao: Literal["fez", "faltou"]
    # Nulas se faltou.
    nota: float | None
    acertos: int | None
    questoes: int
    # Vazia se faltou; na ordem da prova (Matemática, Física, Química, Inglês).
    materias: list[ResultadoNaMateria]


class MesSemSimulado(BaseModel):
    mes: str
    # "férias em julho", quando a coordenação deu o motivo.
    motivo: str | None


class MinhasNotas(BaseModel):
    # Só os simulados em que o aluno estava listado, em ordem de aplicação.
    simulados: list[SimuladoDoAluno]
    # Meses da escola sem simulado, entre o primeiro e o último dela.
    mesesSemSimulado: list[MesSemSimulado]
    # O primeiro simulado do aluno não é o primeiro da escola.
    entrouDepois: bool
