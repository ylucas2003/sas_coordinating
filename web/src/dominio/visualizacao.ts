// Entrar como um aluno (docs/49): guardar a sessão da coordenação, e a lista.
//
// A visualização É uma sessão de aluno: o `sessionStorage` passa a dizer
// `aluno` (ou `aluno_sas`), e o `App.tsx` monta o casco do aluno sem saber de
// nada — é o que garante que a coordenação vê a MESMA tela que o aluno vê. A
// sessão da coordenação não some: fica guardada inteira numa chave só, e
// "Sair da visualização" a devolve como estava, chave por chave.
//
// Função pura sobre um `Armazem` (o `sessionStorage` tem essa forma) para o
// teste rodar sem navegador. Quem passa o `sessionStorage` é `servicos/sessao.ts`.

import { normalizar } from '../util/formato';
import { destinoInterno } from './voltaDoLogin';

/** O pedaço do `Storage` que a troca usa. */
export interface Armazem {
  readonly length: number;
  key(indice: number): string | null;
  getItem(chave: string): string | null;
  setItem(chave: string, valor: string): void;
  clear(): void;
}

export const CHAVE_DA_VISUALIZACAO = 'sas_visualizacao';

interface CoordenacaoGuardada {
  /** A sessão da coordenação inteira, chave a chave. */
  sessao: Record<string, string>;
  /** A tela de onde se entrou: é para lá que "Sair" volta. */
  volta: string;
}

/**
 * Guarda a sessão da coordenação e deixa o armazém VAZIO para a do aluno.
 *
 * Guarda TUDO, e não só as chaves de `sessao.ts`: o filtro lembrado, a escolha
 * pendente e o que mais alguma tela tenha posto ali voltam junto — a pessoa
 * reencontra a lista como a deixou.
 */
export function guardarCoordenacao(armazem: Armazem, volta: string): void {
  const sessao: Record<string, string> = {};
  for (let i = 0; i < armazem.length; i++) {
    const chave = armazem.key(i);
    if (chave === null || chave === CHAVE_DA_VISUALIZACAO) continue;
    sessao[chave] = armazem.getItem(chave) ?? '';
  }
  armazem.clear();
  const guardada: CoordenacaoGuardada = { sessao, volta };
  armazem.setItem(CHAVE_DA_VISUALIZACAO, JSON.stringify(guardada));
}

export function emVisualizacao(armazem: Armazem): boolean {
  return armazem.getItem(CHAVE_DA_VISUALIZACAO) !== null;
}

/**
 * Devolve a sessão da coordenação e diz para onde voltar.
 *
 * `null` quando não há o que devolver — não está em visualização, ou a chave
 * foi adulterada. Aí o armazém fica como estava, e quem chamou decide (o
 * caminho seguro é o login, que é o que `servicos/http.ts` faz).
 */
export function devolverCoordenacao(armazem: Armazem): string | null {
  const bruto = armazem.getItem(CHAVE_DA_VISUALIZACAO);
  if (bruto === null) return null;
  let guardada: CoordenacaoGuardada;
  try {
    guardada = JSON.parse(bruto) as CoordenacaoGuardada;
  } catch {
    return null;
  }
  if (!guardada || typeof guardada.sessao !== 'object' || guardada.sessao === null) return null;
  armazem.clear();
  for (const [chave, valor] of Object.entries(guardada.sessao)) {
    if (typeof valor === 'string') armazem.setItem(chave, valor);
  }
  // O caminho veio do armazém, que a pessoa pode editar: só interno, como a
  // volta do login (`voltaDoLogin.ts`).
  return destinoInterno(guardada.volta) ?? '/';
}

// ─── A lista ────────────────────────────────────────────────────────────────

/** O que `GET /visualizacao/alunos` devolve, um por aluno. */
export interface AlunoParaVisualizar {
  id: string;
  nome: string;
  matricula: string | null;
  /** A section do Canvas no Ari de Sá ("3o ITA AD"); "Turma 1"/"Turma 2" no SAS. */
  turma: string;
  temFoto: boolean;
  jaEntrou: boolean;
}

export type FiltroDeEntrada = 'entraram' | 'nunca';

export interface FiltrosDaLista {
  turmas: ReadonlySet<string>;
  entrada: ReadonlySet<FiltroDeEntrada>;
  busca: string;
}

/** As turmas presentes, com quantos alunos cada uma tem, em ordem natural. */
export function turmasDaLista(alunos: readonly AlunoParaVisualizar[]) {
  const contagem = new Map<string, number>();
  for (const a of alunos) contagem.set(a.turma, (contagem.get(a.turma) ?? 0) + 1);
  return [...contagem.entries()]
    // `numeric`: "Turma 2" antes de "Turma 10", e "3o ITA A" antes de "3o ITA B".
    .sort(([a], [b]) => a.localeCompare(b, 'pt-BR', { numeric: true }))
    .map(([turma, n]) => ({ valor: turma, label: turma, contagem: n }));
}

/**
 * O recorte da lista. Grupo vazio não filtra — é o estado neutro da
 * `BarraFiltros`. A busca casa nome ou matrícula, sem acento e sem caixa, e
 * cada palavra tem de aparecer: "ana sil" acha "Ana Clara da Silva".
 */
export function filtrarAlunos(
  alunos: readonly AlunoParaVisualizar[],
  filtros: FiltrosDaLista,
): AlunoParaVisualizar[] {
  const palavras = normalizar(filtros.busca.trim()).split(/\s+/).filter(Boolean);
  return alunos.filter((a) => {
    if (filtros.turmas.size && !filtros.turmas.has(a.turma)) return false;
    if (filtros.entrada.size && !filtros.entrada.has(a.jaEntrou ? 'entraram' : 'nunca')) return false;
    if (!palavras.length) return true;
    const alvo = normalizar(`${a.nome} ${a.matricula ?? ''}`);
    return palavras.every((p) => alvo.includes(p));
  });
}

// ─── A lista de observadores (docs/47 §15.11) ───────────────────────────────

/** O que `GET /visualizacao/observadores` devolve, um por observador SAS ativo. */
export interface ObservadorParaVisualizar {
  id: string;
  /** `null` até o primeiro acesso: a conta nasce só com o e-mail (docs/47 §15.5). */
  nome: string | null;
  email: string;
  /** As escolas dos alunos ativos dele, em ordem alfabética. */
  escolas: string[];
  /** Quantos alunos ativos ele acompanha. */
  alunos: number;
  jaEntrou: boolean;
}

export interface FiltrosDosObservadores {
  entrada: ReadonlySet<FiltroDeEntrada>;
  busca: string;
}

/**
 * O recorte da lista de observadores. A busca casa nome, e-mail ou escola, sem
 * acento e sem caixa, e cada palavra tem de aparecer: a coordenação procura
 * tanto pela pessoa quanto pela escola dela ("colegio alfa" acha o observador
 * do Colégio Alfa).
 */
export function filtrarObservadores(
  observadores: readonly ObservadorParaVisualizar[],
  filtros: FiltrosDosObservadores,
): ObservadorParaVisualizar[] {
  const palavras = normalizar(filtros.busca.trim()).split(/\s+/).filter(Boolean);
  return observadores.filter((o) => {
    if (filtros.entrada.size && !filtros.entrada.has(o.jaEntrou ? 'entraram' : 'nunca')) return false;
    if (!palavras.length) return true;
    const alvo = normalizar(`${o.nome ?? ''} ${o.email} ${o.escolas.join(' ')}`);
    return palavras.every((p) => alvo.includes(p));
  });
}
