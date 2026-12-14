// Espelha `api/app/schemas/aulas_ao_vivo.py` (docs/47 §12 e docs/50). Mudou o schema
// Pydantic, mude aqui — é o que faz um campo renomeado quebrar no build, e não
// na tela do aluno.

/** Os quatro tipos que a carga reconhece pelo título da sala (migration 0087). */
export type TipoDeAula = 'aula' | 'tira_duvidas' | 'resolucao_de_simulado' | 'laboratorio_de_redacao';

/** Ao vivo vence; "gravacao" é quem não entrou e viu o limiar dela no SAS
 *  (docs/50 §5.2). */
export type SituacaoDaAula = 'ao_vivo' | 'gravacao' | 'nao_assistiu';

/** A gravação da aula, que se assiste dentro do SAS, e quanto o aluno já viu. */
export interface GravacaoDaAula {
  /** Nula enquanto a duração do arquivo não foi medida: toca, mas não registra. */
  duracaoSegundos: number | null;
  segundosAssistidos: number;
  ultimaPosicaoSegundos: number;
  /** Quando cruzou o limiar. Não volta a nulo. */
  assistidaEm: string | null;
}

/** Uma aula ao vivo para a qual o aluno foi chamado. */
export interface AulaAoVivo {
  id: string;
  /** O título da sala no Canvas, como o professor escreveu. */
  titulo: string;
  /** Nula quando o título da sala do curso preparatório não diz a matéria. */
  materia: string | null;
  tipo: TipoDeAula;
  /** ISO com fuso. O dia do calendário é o de America/Fortaleza
   *  (`dominio/aulasAoVivo.ts::diaDaEscola`), nunca o do aparelho. */
  iniciadaEm: string;
  /** Nula seria aula em andamento; a carga de hoje só grava sala encerrada. */
  encerradaEm: string | null;
  /** Entrou na sala ao vivo. */
  entrou: boolean;
  situacao: SituacaoDaAula;
  /** O vídeo para assistir aqui; nulo quando não há. O link do YouTube saiu:
   *  o que se assiste lá não é medido (docs/50 §5.6). */
  gravacao: GravacaoDaAula | null;
}

/** Ao vivo (`entrou`), pela gravação, e os dois juntos — `assistiu` é o número
 *  da presença. */
export interface Contagem {
  entrou: number;
  gravacao: number;
  assistiu: number;
  total: number;
}

export interface PresencaNaMateria extends Contagem {
  materia: string | null;
}

/** A conta da faixa "Sua presença", feita no SERVIDOR: aulas encerradas para as
 *  quais o aluno foi chamado, sem o tira-dúvidas — que vem à parte. */
export interface PresencaDoAluno extends Contagem {
  porMateria: PresencaNaMateria[];
  tiraDuvidas: Contagem;
}

export interface MinhasAulas {
  /** Em ordem de início. */
  aulas: AulaAoVivo[];
  /** O período inteiro. A faixa não usa mais: ela mostra o mês do calendário. */
  presenca: PresencaDoAluno;
  /** A mesma conta, por mês da escola ('2026-11'). Mês sem aula não tem chave. */
  presencaPorMes: Record<string, PresencaDoAluno>;
}

// ─── A gravação assistida no SAS (docs/50) ──────────────────────────────

/** Um trecho do vídeo que tocou, em segundos: [início, fim]. */
export type Trecho = [number, number];

export interface VideoDaAula {
  /** Link assinado do S3, que vence em `validaAte`. Não guardar: pedir outro. */
  url: string;
  validaAte: string;
  duracaoSegundos: number | null;
  /** A fração que faz a gravação contar — a mesma conta do servidor. */
  limiar: number;
  /** O que o servidor já registrou. */
  trechos: Trecho[];
  segundosAssistidos: number;
  ultimaPosicaoSegundos: number;
  assistidaEm: string | null;
}

export interface EnvioDeProgresso {
  /** Os trechos que tocaram desde o último envio que deu certo. */
  trechos: Trecho[];
  /** Onde o vídeo está agora. */
  posicao: number | null;
}

export interface ProgressoRegistrado {
  duracaoSegundos: number;
  segundosAssistidos: number;
  ultimaPosicaoSegundos: number;
  assistidaEm: string | null;
}
