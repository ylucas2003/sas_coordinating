"""Schemas da aba Aulas do aluno SAS (docs/47 §12).

Fronteira HTTP em camelCase, como o resto do projeto (ver schemas/domain.py), e
espelhada em `web/src/tipos/aulasAoVivo.ts`.
"""

from typing import Literal

from pydantic import BaseModel

#: Os quatro tipos que a carga reconhece pelo título (0087, CHECK de `tipo`).
TipoDeAula = Literal["aula", "tira_duvidas", "resolucao_de_simulado", "laboratorio_de_redacao"]


class AulaAoVivo(BaseModel):
    id: str
    # O título da sala no Canvas, como o professor escreveu.
    titulo: str
    # Nula quando o título da sala do curso preparatório não diz a matéria.
    materia: str | None
    tipo: TipoDeAula
    iniciadaEm: str
    # Nula seria aula em andamento; a carga de hoje só grava sala encerrada.
    encerradaEm: str | None
    entrou: bool
    # O vídeo que o pipeline publicou no YouTube; nulo quando não há.
    gravacaoUrl: str | None


class PresencaNaMateria(BaseModel):
    materia: str | None
    entrou: int
    total: int


class Contagem(BaseModel):
    entrou: int
    total: int


class PresencaDoAluno(BaseModel):
    # Aulas encerradas para as quais o aluno foi chamado, SEM o tira-dúvidas.
    entrou: int
    total: int
    porMateria: list[PresencaNaMateria]
    # O tira-dúvidas à parte: aparece, mas não entra na conta.
    tiraDuvidas: Contagem


class MinhasAulas(BaseModel):
    # Em ordem de início. Sem paginação: um semestre inteiro são ~270 aulas.
    aulas: list[AulaAoVivo]
    # O período inteiro. A faixa da tela não usa mais: fica para quem quiser o
    # total (Tio Léo, MCP) sem somar os meses.
    presenca: PresencaDoAluno
    # A mesma conta, por mês da escola ('2026-11'): é a da faixa, que mostra o
    # mês aberto no calendário (pedido de 11/12, docs/47 §12.2).
    presencaPorMes: dict[str, PresencaDoAluno]
