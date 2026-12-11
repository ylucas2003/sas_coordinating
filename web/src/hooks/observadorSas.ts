import { useMutation, useQuery } from '@tanstack/react-query';

import * as api from '../servicos/observadorSas';
import * as sessao from '../servicos/sessao';

export const chavesObservadorSas = {
  escolas: ['observador-sas', 'escolas'] as const,
  perfil: ['observador-sas', 'perfil'] as const,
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

/**
 * Nome e e-mail da conta. Só a visualização lê (docs/47 §15.11): o observador
 * que ainda não deu nome aparece para a coordenação pelo e-mail, que o token
 * não leva.
 */
export function usePerfilDoObservador(ligado: boolean) {
  return useQuery({
    queryKey: chavesObservadorSas.perfil,
    queryFn: api.perfilDoObservador,
    enabled: ligado,
    staleTime: Number.POSITIVE_INFINITY,
  });
}
