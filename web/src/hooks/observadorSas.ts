import { useMutation, useQuery } from '@tanstack/react-query';

import * as api from '../servicos/observadorSas';
import * as sessao from '../servicos/sessao';

export const chavesObservadorSas = {
  escolas: ['observador-sas', 'escolas'] as const,
  frequencia: (escola: string) => ['observador-sas', 'frequencia', escola] as const,
  simulados: (escola: string) => ['observador-sas', 'simulados', escola] as const,
};

/** As escolas dos alunos dele, com quantos em cada uma — o seletor e a entrada. */
export function useEscolasDoObservador() {
  return useQuery({
    queryKey: chavesObservadorSas.escolas,
    queryFn: api.escolasDoObservador,
    staleTime: 5 * 60 * 1000,
  });
}

/**
 * O nome do primeiro acesso (docs/47 §15.5). Grava na sessão o nome e o token
 * reemitido que já o leva: sem os dois, o casco perguntaria de novo.
 */
export function useDefinirNomeDoObservador() {
  return useMutation({
    mutationFn: (nome: string) => api.definirNomeDoObservador(nome),
    onSuccess: (resposta) => sessao.definirNome(resposta.nome, resposta.access_token),
  });
}
