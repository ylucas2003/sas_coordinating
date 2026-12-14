"""Schemas da aba Aulas do aluno SAS (docs/47 §12) e da gravação assistida no
SAS (docs/50).

Fronteira HTTP em camelCase, como o resto do projeto (ver schemas/domain.py), e
espelhada em `web/src/tipos/aulasAoVivo.ts`.
"""

from typing import Annotated, Literal

from pydantic import BaseModel, Field

from ..gravacao_assistida import MAXIMO_DE_TRECHOS

#: Os quatro tipos que a carga reconhece pelo título (0087, CHECK de `tipo`).
TipoDeAula = Literal["aula", "tira_duvidas", "resolucao_de_simulado", "laboratorio_de_redacao"]

#: Ao vivo vence: quem entrou na sala é "ao vivo" mesmo que depois veja a
#: gravação. "gravacao" é quem não entrou e viu pelo menos o limiar dela aqui
#: (docs/50 §5.1).
SituacaoDaAula = Literal["ao_vivo", "gravacao", "nao_assistiu"]


class GravacaoDaAula(BaseModel):
    # Nula enquanto a duração do arquivo não foi medida: o vídeo toca, mas não
    # há como dizer quanto falta (docs/50 §6.1).
    duracaoSegundos: int | None
    segundosAssistidos: int
    # Onde o aluno parou, para o player retomar dali.
    ultimaPosicaoSegundos: int
    # Quando cruzou o limiar. Não volta a nulo (docs/50 §5.1).
    assistidaEm: str | None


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
    # Entrou na sala ao vivo (Canvas, `attendees`).
    entrou: bool
    situacao: SituacaoDaAula
    # O vídeo que se assiste dentro do SAS; nulo quando não há gravação. O link
    # do YouTube saiu da tela do aluno: o que se assiste lá não se mede.
    gravacao: GravacaoDaAula | None


class PresencaNaMateria(BaseModel):
    materia: str | None
    # Entrou ao vivo.
    entrou: int
    # Não entrou, e viu a gravação aqui.
    gravacao: int
    # entrou + gravacao: é o número da presença.
    assistiu: int
    total: int


class Contagem(BaseModel):
    entrou: int
    gravacao: int
    assistiu: int
    total: int


class PresencaDoAluno(BaseModel):
    # Aulas encerradas para as quais o aluno foi chamado, SEM o tira-dúvidas.
    entrou: int
    gravacao: int
    assistiu: int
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


# ─── A gravação assistida no SAS (docs/50) ──────────────────────────────


class VideoDaAula(BaseModel):
    # Link assinado do S3, que vence em `validaAte`. Não guardar: pedir outro.
    url: str
    validaAte: str
    duracaoSegundos: int | None
    # A fração que faz a gravação contar (0.8). Vai junto para a tela dizer
    # "faltam X min" com a mesma conta do servidor.
    limiar: float
    # O que o servidor já registrou, para a barra de progresso começar certa.
    trechos: list[list[float]]
    segundosAssistidos: int
    ultimaPosicaoSegundos: int
    assistidaEm: str | None


#: Um instante do vídeo, em segundos. Negativo, NaN e infinito são recusados na
#: entrada (422); passar do fim do vídeo é cortado pela regra, que sabe a duração.
SegundoDoVideo = Annotated[float, Field(ge=0, allow_inf_nan=False)]


class EnvioDeProgresso(BaseModel):
    # Os trechos que tocaram desde o último envio que deu certo, [início, fim].
    trechos: list[tuple[SegundoDoVideo, SegundoDoVideo]] = Field(max_length=MAXIMO_DE_TRECHOS)
    # Onde o vídeo está agora; nula mantém a última guardada.
    posicao: SegundoDoVideo | None = None


class ProgressoRegistrado(BaseModel):
    duracaoSegundos: int
    segundosAssistidos: int
    ultimaPosicaoSegundos: int
    assistidaEm: str | None
