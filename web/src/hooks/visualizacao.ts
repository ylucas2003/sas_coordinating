import { useQuery } from '@tanstack/react-query';

import * as api from '../servicos/visualizacao';

/** Os alunos que esta coordenação pode ver (docs/49). */
export function useAlunosParaVisualizar() {
  return useQuery({
    queryKey: ['visualizacao', 'alunos'] as const,
    queryFn: api.alunosParaVisualizar,
  });
}

/** Os observadores SAS que a coordenação SAS pode ver (docs/47 §15.11). */
export function useObservadoresParaVisualizar() {
  return useQuery({
    queryKey: ['visualizacao', 'observadores'] as const,
    queryFn: api.observadoresParaVisualizar,
  });
}
