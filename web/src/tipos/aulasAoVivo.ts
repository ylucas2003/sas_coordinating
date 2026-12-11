// Espelha `api/app/schemas/aulas_ao_vivo.py` (docs/47 §12). Mudou o schema
// Pydantic, mude aqui — é o que faz um campo renomeado quebrar no build, e não
// na tela do aluno.

/** Os quatro tipos que a carga reconhece pelo título da sala (migration 0087). */
export type TipoDeAula = 'aula' | 'tira_duvidas' | 'resolucao_de_simulado' | 'laboratorio_de_redacao';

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
  entrou: boolean;
  /** O vídeo que o pipeline publicou no YouTube; nulo quando não há. */
  gravacaoUrl: string | null;
}

export interface PresencaNaMateria {
  materia: string | null;
  entrou: number;
  total: number;
}

/** A conta da faixa "Sua presença", feita no SERVIDOR: aulas encerradas para as
 *  quais o aluno foi chamado, sem o tira-dúvidas — que vem à parte. */
export interface PresencaDoAluno {
  entrou: number;
  total: number;
  porMateria: PresencaNaMateria[];
  tiraDuvidas: { entrou: number; total: number };
}

export interface MinhasAulas {
  /** Em ordem de início. */
  aulas: AulaAoVivo[];
  /** O período inteiro. A faixa não usa mais: ela mostra o mês do calendário. */
  presenca: PresencaDoAluno;
  /** A mesma conta, por mês da escola ('2026-11'). Mês sem aula não tem chave. */
  presencaPorMes: Record<string, PresencaDoAluno>;
}
