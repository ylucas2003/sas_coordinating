// As rotas da coordenação SAS (`api/app/routes/coordenacao_sas.py`, docs/47 §5.4
// e §14).
//
// Só leitura, e só da população SAS: o servidor filtra pela população e recusa
// qualquer sessão que não seja `coordenador_sas`.
//
// A lista de Alunos lia `/coordenacao-sas/alunos` até 10/12/2026; desde então lê
// a frequência, que já traz id e nome de cada aluno ativo da turma.

import type { TurmaSas } from '../dominio/turmasSas';
import type { FrequenciaDaTurmaSas, SimuladosDaTurmaSas } from '../tipos/coordenacaoSas';
import { get } from './http';

export interface TurmaDaCoordenacaoSas {
  turma: TurmaSas;
  alunos: number;
}

export const turmasDaCoordenacaoSas = () =>
  get<TurmaDaCoordenacaoSas[]>('/coordenacao-sas/turmas');

/** A turma inteira de uma vez: o recorte por período e matéria é da tela. */
export const frequenciaDaTurmaSas = (turma: TurmaSas) =>
  get<FrequenciaDaTurmaSas>(`/coordenacao-sas/frequencia?turma=${turma}`);

export const simuladosDaTurmaSas = (turma: TurmaSas) =>
  get<SimuladosDaTurmaSas>(`/coordenacao-sas/simulados?turma=${turma}`);
