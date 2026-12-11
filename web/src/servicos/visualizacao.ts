// Entrar como um aluno (`api/app/routes/visualizacao.py`, docs/49).
//
// As duas rotas respondem à coordenação que pergunta: a do Ari de Sá recebe
// alunos do Ari de Sá, a SAS recebe alunos SAS — o recorte é do servidor.

import type { AlunoParaVisualizar, ObservadorParaVisualizar } from '../dominio/visualizacao';
import { get, post } from './http';
import type { RespostaAutenticacao } from './sessao';

export const alunosParaVisualizar = () => get<AlunoParaVisualizar[]>('/visualizacao/alunos');

/** A sessão do aluno, só leitura, por 1 h. A mesma forma do login. */
export const entrarComoAluno = (alunoId: string) =>
  post<RespostaAutenticacao>(`/visualizacao/alunos/${encodeURIComponent(alunoId)}`);

/** Os observadores SAS ativos (docs/47 §15.11). Só a coordenação SAS lê. */
export const observadoresParaVisualizar = () => get<ObservadorParaVisualizar[]>('/visualizacao/observadores');

/** A sessão do observador, só leitura, por 1 h. A mesma forma do login. */
export const entrarComoObservador = (observadorId: string) =>
  post<RespostaAutenticacao>(`/visualizacao/observadores/${encodeURIComponent(observadorId)}`);
