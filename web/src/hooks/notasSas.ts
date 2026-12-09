// O hook da aba Notas do aluno SAS (docs/47 §13). Só leitura: as notas vêm das
// planilhas da plataforma de provas, e o aluno não escreve nada aqui.

import { useQuery } from '@tanstack/react-query';

import * as api from '../servicos/api';

export const chavesNotasSas = {
  minhas: ['me', 'notas'] as const,
};

/**
 * Os simulados do aluno e os meses sem simulado, numa consulta só.
 *
 * Falha de consulta NÃO é "sem notas": a tela lê `isError` antes de olhar
 * `simulados.length`, senão um 500 diria ao aluno que ele nunca fez simulado.
 */
export function useMinhasNotas() {
  return useQuery({
    queryKey: chavesNotasSas.minhas,
    queryFn: api.minhasNotasMe,
  });
}
