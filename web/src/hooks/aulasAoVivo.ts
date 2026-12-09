// O hook da aba Aulas do aluno SAS (docs/47 §12). Só leitura: a presença vem do
// Canvas, e o aluno não escreve nada aqui.

import { useQuery } from '@tanstack/react-query';

import * as api from '../servicos/api';

export const chavesAulasAoVivo = {
  minhas: ['me', 'aulas'] as const,
};

/**
 * As aulas do aluno e a conta da presença, numa consulta só.
 *
 * Falha de consulta NÃO é "sem aulas": a tela lê `isError` antes de olhar
 * `aulas.length`, senão um 500 diria ao aluno que ele nunca teve aula.
 */
export function useMinhasAulas() {
  return useQuery({
    queryKey: chavesAulasAoVivo.minhas,
    queryFn: api.minhasAulasMe,
  });
}
