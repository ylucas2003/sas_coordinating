// As turmas da coordenação SAS e o endereço de cada tela (docs/47 §5.4).
//
// É o par de `dominio/blocos.ts` para o SAS: o endereço diz em que turma se está
// (`/turma-1/alunos`), para o link poder ser salvo e não existir modo escondido.
//
// ⚠️ Turma aqui é o BLOCO da coordenação SAS, não a tabela `turma` do schema
// (que é a section do Canvas). No banco é `aluno.turma_sas` (0083).
//
// Até o bloco virar entidade (docs/47 §9.4), os blocos do SAS e os do Ari de Sá
// são duas listas. Quando virar, as duas viram linhas da mesma tabela, e este
// arquivo se funde ao `blocos.ts`.

export type TurmaSas = 1 | 2;

export const TURMAS_SAS: readonly TurmaSas[] = [1, 2];

/** O que cada turma tem: o Painel, a lista, a frequência e os simulados (docs/47 §14). */
export type DestinoDaTurma = 'painel' | 'alunos' | 'aulas' | 'provas';

export const DESTINOS_DA_TURMA: readonly DestinoDaTurma[] = ['painel', 'alunos', 'aulas', 'provas'];

/**
 * A primeira tela da coordenação SAS: o Painel da Turma 1. Até 10/12/2026 era a
 * lista, porque o Painel estava vazio; desde a frequência e os simulados
 * (docs/47 §14) ele diz quem merece atenção antes do primeiro clique.
 */
export const ENTRADA_SAS = '/turma-1/painel';

export function rotuloDaTurma(turma: TurmaSas): string {
  return `Turma ${turma}`;
}

export function caminhoNaTurma(turma: TurmaSas, destino: DestinoDaTurma): string {
  return `/turma-${turma}/${destino}`;
}

/** A ficha de um aluno: debaixo de Alunos, para o rail continuar marcando a aba. */
export function caminhoDaFicha(turma: TurmaSas, alunoId: string): string {
  return `${caminhoNaTurma(turma, 'alunos')}/${encodeURIComponent(alunoId)}`;
}

/** Um simulado na turma: debaixo de Provas, pelo número. */
export function caminhoDoSimulado(turma: TurmaSas, numero: number): string {
  return `${caminhoNaTurma(turma, 'provas')}/${numero}`;
}

const PADRAO = /^\/turma-(\d+)(?:\/([a-z]+)(?:\/([^/]+))?)?\/?$/;

/** Só Alunos (a ficha) e Provas (o simulado) têm um item debaixo. */
const TEM_ITEM: ReadonlySet<DestinoDaTurma> = new Set(['alunos', 'provas']);

export interface CaminhoDaTurma {
  turma: TurmaSas;
  destino: DestinoDaTurma | null;
  /** O id do aluno ou o número do simulado; nulo na tela da aba. */
  item: string | null;
}

/** A turma, a aba e o item de um endereço, ou null fora delas (Banco, Administração). */
export function lerCaminhoDaTurma(caminho: string): CaminhoDaTurma | null {
  const achado = PADRAO.exec(caminho);
  if (!achado) return null;
  const turma = Number(achado[1]);
  if (!TURMAS_SAS.includes(turma as TurmaSas)) return null;
  const destino = achado[2] as DestinoDaTurma | undefined;
  if (destino && !DESTINOS_DA_TURMA.includes(destino)) return null;
  const item = achado[3] ?? null;
  if (item != null && !(destino && TEM_ITEM.has(destino))) return null;
  let decodificado: string | null = null;
  try {
    decodificado = item == null ? null : decodeURIComponent(item);
  } catch {
    // `%E0` solto no endereço: um link quebrado não pode derrubar o casco.
    return null;
  }
  return { turma: turma as TurmaSas, destino: destino ?? null, item: decodificado };
}

/**
 * O mesmo lugar em outra turma — a troca de turma no celular. O simulado
 * existe nas duas e fica; o aluno é de uma turma só, e a troca volta à lista.
 */
export function caminhoAoTrocarDeTurma(caminho: string, turma: TurmaSas): string {
  const lido = lerCaminhoDaTurma(caminho);
  if (lido?.destino === 'provas' && lido.item) return caminhoDoSimulado(turma, Number(lido.item));
  return caminhoNaTurma(turma, lido?.destino ?? 'painel');
}
