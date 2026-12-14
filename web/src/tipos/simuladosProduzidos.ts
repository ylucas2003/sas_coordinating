// Espelha `api/app/schemas/simulados_produzidos.py` (docs/51). Mudou o schema
// Pydantic, mude aqui — é o que faz um campo renomeado quebrar no build, e não
// na tela da coordenação.

/** Os tópicos de uma questão, na ordem do fontes.md. */
export interface QuestaoDeSimuladoProduzido {
  numero: number;
  /** Com o assunto entre parênteses quando o fontes.md o dá: "Física Quântica (corpo negro)". */
  topicos: string[];
}

/** Os links já assinados. Valem duas horas; os PDFs abrem no navegador, o .zip baixa. */
export interface LinksDoSimuladoProduzido {
  prova: string;
  resolucao: string;
  fonteLatex: string;
}

export interface SimuladoProduzido {
  id: string;
  /** O nome da pasta de origem: "ita-2fase-fisica-08". */
  identificador: string;
  vestibular: 'ITA' | 'IME';
  fase: number;
  materia: string;
  numero: number;
  nivel: 'padrao' | 'dificil';
  /** "ITA 2025", "ITA 2023 a 2025". */
  baseEstatistica: string;
  /** "AAAA-MM-DD". */
  aprovadoEm: string;
  questoes: QuestaoDeSimuladoProduzido[];
  links: LinksDoSimuladoProduzido;
}

export interface SimuladosProduzidos {
  /** Por matéria, na ordem da prova; dentro da matéria, o mais novo primeiro. */
  simulados: SimuladoProduzido[];
}
