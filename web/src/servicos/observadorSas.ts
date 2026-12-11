// As rotas do observador SAS (`api/app/routes/observador_sas.py`, docs/47 §15).
//
// Os alunos saem da SESSÃO, no servidor: o parâmetro `escola` só estreita
// dentro dos alunos dele, e uma escola que não é dele responde 404, como a que
// não existe. Nada aqui recorta aluno — o front não recebe aluno de fora.

import type {
  EscolaDoObservadorSas,
  FrequenciaDaTurmaSas,
  PerfilDoObservadorSas,
  SimuladosDaTurmaSas,
} from '../tipos/coordenacaoSas';
import { get, put } from './http';

export const escolasDoObservador = () => get<EscolaDoObservadorSas[]>('/observador-sas/escolas');

export const frequenciaNaEscola = (escola: string) =>
  get<FrequenciaDaTurmaSas>(`/observador-sas/frequencia?escola=${encodeURIComponent(escola)}`);

export const simuladosNaEscola = (escola: string) =>
  get<SimuladosDaTurmaSas>(`/observador-sas/simulados?escola=${encodeURIComponent(escola)}`);

export const perfilDoObservador = () => get<PerfilDoObservadorSas>('/observador-sas/perfil');

export interface NomeDefinido {
  access_token: string;
  token_type: string;
  nome: string;
}

/** O nome do primeiro acesso. Devolve a sessão reemitida com ele. */
export const definirNomeDoObservador = (nome: string) => put<NomeDefinido>('/observador-sas/perfil', { nome });
