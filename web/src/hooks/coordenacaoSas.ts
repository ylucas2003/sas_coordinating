import { useQuery } from '@tanstack/react-query';

import type { TurmaSas } from '../dominio/turmasSas';
import * as api from '../servicos/coordenacaoSas';

export const chavesCoordenacaoSas = {
  turmas: ['coordenacao-sas', 'turmas'] as const,
  alunos: (turma: TurmaSas) => ['coordenacao-sas', 'alunos', turma] as const,
};

/** As duas turmas com a contagem de alunos — o número do rail. */
export function useTurmasDaCoordenacaoSas() {
  return useQuery({
    queryKey: chavesCoordenacaoSas.turmas,
    queryFn: api.turmasDaCoordenacaoSas,
  });
}

export function useAlunosDaTurmaSas(turma: TurmaSas) {
  return useQuery({
    queryKey: chavesCoordenacaoSas.alunos(turma),
    queryFn: () => api.alunosDaTurmaSas(turma),
  });
}
