// As rotas da coordenação SAS (`api/app/routes/coordenacao_sas.py`, docs/47 §5.4).
//
// Só leitura, e só da população SAS: o servidor filtra pela população e recusa
// qualquer sessão que não seja `coordenador_sas`.

import type { TurmaSas } from '../dominio/turmasSas';
import { get } from './http';

export interface TurmaDaCoordenacaoSas {
  turma: TurmaSas;
  alunos: number;
}

export interface AlunoDaListaSas {
  id: string;
  nome: string;
  temFoto: boolean;
}

export const turmasDaCoordenacaoSas = () =>
  get<TurmaDaCoordenacaoSas[]>('/coordenacao-sas/turmas');

export const alunosDaTurmaSas = (turma: TurmaSas) =>
  get<AlunoDaListaSas[]>(`/coordenacao-sas/alunos?turma=${turma}`);
