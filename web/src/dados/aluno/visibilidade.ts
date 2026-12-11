// Se uma fonte do inventário aparece para ESTA sessão (docs/47 §4).
//
// O aluno do Ari de Sá vê tudo, com a tarja MOCK no que não é real (docs/35 §10).
// O aluno SAS não vê nada que não seja real: nem o `mock`, nem o `sem-rota`, que
// na tela também é número de exemplo — a própria tarja diz isso a ele.
//
// A régua é a MESMA linha de `registro.ts` que a tarja lê, nunca uma lista
// paralela do que "o SAS não vê": desmockar uma fonte a faz aparecer para o SAS
// sozinha, e uma fonte nova nasce escondida dele, porque `estadoDaFonte` trata
// chave desconhecida como mock.

import * as sessao from '../../servicos/sessao';
import { estadoDaFonte } from './registro';

export function fonteVisivel(chave: string): boolean {
  return estadoDaFonte(chave) === 'real' || sessao.tem('aluno.mock');
}

/**
 * De onde a sessão de treino pode vir, para ESTA sessão (docs/47 §4.3).
 *
 * `lista` é a fila que o próprio aluno montou, em ordem dele — real. As outras
 * dependem do que nem todo aluno tem: a missão do dia é da aba Hoje, a fila de
 * erros conta erros que ainda são número de exemplo (`meusErros`, `sem-rota`), e
 * a de assunto ordena por um fixture (`importanciaDoAssunto`).
 */
export function origemDoTreinoPermitida(origem: string): boolean {
  // Toda fila de treino é feita de questões do banco: sem o banco do aluno (o
  // SAS, desde 11/12 — docs/47 §5.1), nenhuma origem abre.
  if (!sessao.tem('aluno.banco')) return false;
  switch (origem) {
    case 'lista':
      return true;
    case 'prioridade':
      return sessao.tem('aluno.hoje');
    case 'erros':
      return fonteVisivel('meusErros');
    case 'assunto':
      return fonteVisivel('importanciaDoAssunto');
    default:
      // Origem que esta versão não conhece segue como sempre foi para quem vê
      // mock, e não abre para quem não vê: na dúvida, nada inventado aparece.
      return sessao.tem('aluno.mock');
  }
}
