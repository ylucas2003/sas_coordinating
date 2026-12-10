// Espelha `api/app/schemas/coordenacao_sas.py` (docs/47 §14). Mudou o schema
// Pydantic, mude aqui — é o que faz um campo renomeado quebrar no build, e não
// na tela da coordenação.

import type { TipoDeAula } from './aulasAoVivo';
import type { ResultadoNaMateria } from './notasSas';

/** Uma aula ao vivo para a qual algum aluno ativo da turma foi chamado. */
export interface AulaDaTurmaSas {
  titulo: string;
  /** Nula quando o título da sala do curso preparatório não diz a matéria. */
  materia: string | null;
  tipo: TipoDeAula;
  /** ISO com fuso. O dia é o de America/Fortaleza (`diaDaEscola`). */
  iniciadaEm: string;
  /** `entra_na_conta` do servidor: encerrada e não tira-dúvidas. A tela só
   *  soma as que têm `true` — é a mesma conta da aba Aulas do aluno. */
  naConta: boolean;
}

/** Um aluno ativo da turma e a presença dele, uma marca por aula. */
export interface PresencaDoAlunoSas {
  id: string;
  nome: string;
  /**
   * Um caractere por aula, na ordem de `aulas`: `1` entrou, `0` foi chamado e
   * não entrou, `-` não foi chamado (não estava no curso, ou a sala era de
   * outro aluno). `-` NÃO é falta.
   */
  presencas: string;
}

export interface FrequenciaDaTurmaSas {
  /** Em ordem de início. */
  aulas: AulaDaTurmaSas[];
  /** Em ordem alfabética. */
  alunos: PresencaDoAlunoSas[];
}

export interface SimuladoDaTurmaSas {
  numero: number;
  ano: number;
  aplicadoDe: string;
  aplicadoAte: string;
  questoes: number;
  /** Média de quem fez, nas duas turmas. Nula se ninguém fez. */
  mediaDasDuasTurmas: number | null;
}

export interface ResultadoDoAlunoSas {
  numero: number;
  situacao: 'fez' | 'faltou';
  nota: number | null;
  /** Vazio quando faltou. Na ordem da prova. */
  materias: ResultadoNaMateria[];
}

export interface AlunoNosSimuladosSas {
  id: string;
  /** Só os simulados em que o aluno estava listado, em ordem de número. */
  resultados: ResultadoDoAlunoSas[];
}

export interface SimuladosDaTurmaSas {
  /** Em ordem de aplicação. */
  simulados: SimuladoDaTurmaSas[];
  /** Os alunos ativos da turma, na ordem do nome. */
  alunos: AlunoNosSimuladosSas[];
}
