import { useQuery } from '@tanstack/react-query';

import type { TurmaSas } from '../dominio/turmasSas';
import * as api from '../servicos/coordenacaoSas';

export const chavesCoordenacaoSas = {
  turmas: ['coordenacao-sas', 'turmas'] as const,
  frequencia: (turma: TurmaSas) => ['coordenacao-sas', 'frequencia', turma] as const,
  simulados: (turma: TurmaSas) => ['coordenacao-sas', 'simulados', turma] as const,
};

/**
 * Presença e simulados mudam por carga, não durante o dia (docs/47 §11.5 e
 * §13.3): cinco minutos de frescor evitam refazer a leitura da turma inteira a
 * cada troca entre Painel, Alunos e Aulas, que leem a mesma resposta.
 */
const FRESCOR = 5 * 60 * 1000;

/** As duas turmas com a contagem de alunos — o número do rail. */
export function useTurmasDaCoordenacaoSas() {
  return useQuery({
    queryKey: chavesCoordenacaoSas.turmas,
    queryFn: api.turmasDaCoordenacaoSas,
  });
}

/** As aulas da turma e a presença de cada aluno ativo nelas (docs/47 §14). */
export function useFrequenciaDaTurmaSas(turma: TurmaSas, ligado = true) {
  return useQuery({
    queryKey: chavesCoordenacaoSas.frequencia(turma),
    queryFn: () => api.frequenciaDaTurmaSas(turma),
    staleTime: FRESCOR,
    enabled: ligado,
  });
}

/** Os simulados do ano e o resultado de cada aluno da turma (docs/47 §14). */
export function useSimuladosDaTurmaSas(turma: TurmaSas) {
  return useQuery({
    queryKey: chavesCoordenacaoSas.simulados(turma),
    queryFn: () => api.simuladosDaTurmaSas(turma),
    staleTime: FRESCOR,
  });
}
