"""Schemas dos simulados produzidos pela coordenação (docs/51).

Fronteira HTTP em camelCase, como o resto do projeto (ver schemas/domain.py), e
espelhada em `web/src/tipos/simuladosProduzidos.ts`.
"""

from typing import Literal

from pydantic import BaseModel


class QuestaoDeSimuladoProduzido(BaseModel):
    numero: int
    # Na ordem do fontes.md, com o assunto entre parênteses quando ele o dá.
    topicos: list[str]


class LinksDoSimuladoProduzido(BaseModel):
    # Os dois PDFs abrem no navegador; o .zip baixa. Valem duas horas
    # (`app/simulados_produzidos.py::VALIDADE_DOS_LINKS_EM_SEGUNDOS`).
    prova: str
    resolucao: str
    fonteLatex: str


class SimuladoProduzido(BaseModel):
    id: str
    # O nome da pasta de origem ("ita-2fase-fisica-08").
    identificador: str
    vestibular: Literal["ITA", "IME"]
    fase: int
    materia: str
    numero: int
    nivel: Literal["padrao", "dificil"]
    # "ITA 2025", "ITA 2023 a 2025".
    baseEstatistica: str
    # "AAAA-MM-DD".
    aprovadoEm: str
    questoes: list[QuestaoDeSimuladoProduzido]
    links: LinksDoSimuladoProduzido


class SimuladosProduzidos(BaseModel):
    # Por vestibular, fase e matéria (na ordem da prova); dentro da matéria, o
    # mais novo primeiro.
    simulados: list[SimuladoProduzido]
