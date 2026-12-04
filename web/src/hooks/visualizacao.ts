import { useQuery } from '@tanstack/react-query';

import * as api from '../servicos/visualizacao';

/** Os alunos que esta coordenação pode ver (docs/49). */
export function useAlunosParaVisualizar() {
  return useQuery({
    queryKey: ['visualizacao', 'alunos'] as const,
    queryFn: api.alunosParaVisualizar,
  });
}
