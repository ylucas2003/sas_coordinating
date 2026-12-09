// Espelha `api/app/schemas/notas_sas.py` (docs/47 §13). Mudou o schema
// Pydantic, mude aqui — é o que faz um campo renomeado quebrar no build, e não
// na tela do aluno.

/** Acertos e nota de uma matéria num simulado que o aluno fez. */
export interface ResultadoNaMateria {
  materia: string;
  acertos: number;
  questoes: number;
  /** A nota da plataforma, de 0 a 10. Pode diferir de acertos ÷ questões em
   *  0,1 quando as questões têm peso diferente (migration 0088). */
  nota: number;
}

/** Um simulado em que o aluno estava listado: fez, ou faltou. */
export interface SimuladoDoAluno {
  numero: number;
  ano: number;
  /** "AAAA-MM": o mês em que a prova abriu. */
  mes: string;
  situacao: 'fez' | 'faltou';
  /** Nulas se faltou. */
  nota: number | null;
  acertos: number | null;
  questoes: number;
  /** Vazia se faltou; na ordem da prova. */
  materias: ResultadoNaMateria[];
}

/** Um mês, entre o primeiro e o último simulado da escola, sem simulado para ninguém. */
export interface MesSemSimulado {
  mes: string;
  motivo: string | null;
}

export interface MinhasNotas {
  simulados: SimuladoDoAluno[];
  mesesSemSimulado: MesSemSimulado[];
  /** O primeiro simulado do aluno não é o primeiro da escola. */
  entrouDepois: boolean;
}
