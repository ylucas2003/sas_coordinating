// As escolas do observador SAS e o endereço de cada tela (docs/47 §15.4).
//
// É o par de `turmasSas.ts` para o observador: o endereço diz em que escola se
// está (`/escola/<id>/alunos`), para o link poder ser salvo e o "voltar" do
// navegador não trocar de escola escondido. O observador que cuida de várias
// escolas vê uma por vez (decisão de 11/12/2026).
//
// As abas são as MESMAS da coordenação SAS — Painel, Alunos, Aulas e Provas —,
// e o tipo `DestinoDaTurma` é reaproveitado de propósito: as telas são as
// mesmas, e um destino novo lá tem de ser decidido aqui também.

import { DESTINOS_DA_TURMA } from './turmasSas';
import type { DestinoDaTurma } from './turmasSas';

export function caminhoNaEscola(escolaId: string, destino: DestinoDaTurma): string {
  return `/escola/${encodeURIComponent(escolaId)}/${destino}`;
}

/** A ficha de um aluno: debaixo de Alunos, para o rail continuar marcando a aba. */
export function caminhoDaFichaNaEscola(escolaId: string, alunoId: string): string {
  return `${caminhoNaEscola(escolaId, 'alunos')}/${encodeURIComponent(alunoId)}`;
}

/** Um simulado na escola: debaixo de Provas, pelo número. */
export function caminhoDoSimuladoNaEscola(escolaId: string, numero: number): string {
  return `${caminhoNaEscola(escolaId, 'provas')}/${numero}`;
}

const PADRAO = /^\/escola\/([^/]+)(?:\/([a-z]+)(?:\/([^/]+))?)?\/?$/;

/** Só Alunos (a ficha) e Provas (o simulado) têm um item debaixo. */
const TEM_ITEM: ReadonlySet<DestinoDaTurma> = new Set(['alunos', 'provas']);

export interface CaminhoDaEscola {
  escola: string;
  destino: DestinoDaTurma | null;
  /** O id do aluno ou o número do simulado; nulo na tela da aba. */
  item: string | null;
}

/**
 * A escola, a aba e o item de um endereço, ou null fora deles. NÃO confere se a
 * escola é do observador: quem confere é o servidor (404), e o casco, que só
 * monta a tela de uma escola da lista dele.
 */
export function lerCaminhoDaEscola(caminho: string): CaminhoDaEscola | null {
  const achado = PADRAO.exec(caminho);
  if (!achado) return null;
  const destino = achado[2] as DestinoDaTurma | undefined;
  if (destino && !DESTINOS_DA_TURMA.includes(destino)) return null;
  const item = achado[3] ?? null;
  if (item != null && !(destino && TEM_ITEM.has(destino))) return null;
  try {
    return {
      escola: decodeURIComponent(achado[1]),
      destino: destino ?? null,
      item: item == null ? null : decodeURIComponent(item),
    };
  } catch {
    // `%E0` solto no endereço: um link quebrado não pode derrubar o casco.
    return null;
  }
}

/**
 * O mesmo lugar em outra escola — o seletor. O simulado existe em todas e
 * fica; o aluno é de uma escola só, e a troca volta à lista.
 */
export function caminhoAoTrocarDeEscola(caminho: string, escolaId: string): string {
  const lido = lerCaminhoDaEscola(caminho);
  if (lido?.destino === 'provas' && lido.item) return caminhoDoSimuladoNaEscola(escolaId, Number(lido.item));
  return caminhoNaEscola(escolaId, lido?.destino ?? 'painel');
}
