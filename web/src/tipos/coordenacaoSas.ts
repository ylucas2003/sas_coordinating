// Espelha `api/app/schemas/coordenacao_sas.py` (docs/47 §14). Mudou o schema
// Pydantic, mude aqui — é o que faz um campo renomeado quebrar no build, e não
// na tela da coordenação.

import type { TipoDeAula } from './aulasAoVivo';
import type { ResultadoNaMateria } from './notasSas';

/**
 * A presença de TODOS os alunos SAS ativos numa aula: a referência do
 * observador (docs/47 §15.4). Só contagem — nenhum aluno de fora.
 */
export interface PresencaDoPrograma {
  chamados: number;
  /** Entraram ao vivo. */
  entraram: number;
  /** Não entraram e viram a gravação no SAS (docs/50). Ausente em resposta
   *  anterior à 0091. */
  gravacao?: number;
}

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
  /** Só na resposta do observador: a presença do programa inteiro nesta aula. */
  programa?: PresencaDoPrograma | null;
}

/** Um aluno ativo da turma e a presença dele, uma marca por aula. */
export interface PresencaDoAlunoSas {
  id: string;
  nome: string;
  /**
   * Um caractere por aula, na ordem de `aulas`: `1` entrou, `g` não entrou e
   * assistiu à gravação no SAS (docs/50), `0` foi chamado e não fez nenhum dos
   * dois, `-` não foi chamado (não estava no curso, ou a sala era de outro
   * aluno). `-` NÃO é falta; `g` é presença.
   */
  presencas: string;
  /** Só das marcas `g`: índice da aula (texto) → quando a gravação contou. */
  gravacoes?: Record<string, string>;
  /** Só na resposta da coordenação: a escola parceira do aluno (docs/47 §15.6). */
  escola?: string | null;
  /** Só na resposta do observador: a turma do aluno (docs/47 §15.4). */
  turma?: number | null;
}

export interface FrequenciaDaTurmaSas {
  /** Em ordem de início. */
  aulas: AulaDaTurmaSas[];
  /** Em ordem alfabética. */
  alunos: PresencaDoAlunoSas[];
  /** O primeiro progresso de gravação no SAS, de qualquer aluno (docs/50
   *  §5.5): antes dele, quem viu no YouTube não é conhecido. */
  gravacaoMedidaDesde?: string | null;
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

// ─── O observador SAS (docs/47 §15) ─────────────────────────────────────

/** Uma escola do seletor do observador: só as dos alunos dele. */
export interface EscolaDoObservadorSas {
  id: string;
  nome: string;
  /** Quantos alunos DELE na escola, não quantos a escola tem. */
  alunos: number;
}

export interface PerfilDoObservadorSas {
  /** Nulo até o primeiro acesso, quando ele o preenche. */
  nome: string | null;
  email: string;
  temFoto: boolean;
}
