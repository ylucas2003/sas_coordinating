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

/** O que cada turma tem — as mesmas três abas do bloco do Ari de Sá. */
export type DestinoDaTurma = 'painel' | 'alunos' | 'provas';

export const DESTINOS_DA_TURMA: readonly DestinoDaTurma[] = ['painel', 'alunos', 'provas'];

/** A primeira tela da coordenação SAS: a lista, que é a única aba com dado hoje. */
export const ENTRADA_SAS = '/turma-1/alunos';

export function rotuloDaTurma(turma: TurmaSas): string {
  return `Turma ${turma}`;
}

export function caminhoNaTurma(turma: TurmaSas, destino: DestinoDaTurma): string {
  return `/turma-${turma}/${destino}`;
}

const PADRAO = /^\/turma-(\d+)(?:\/([a-z]+))?\/?$/;

/** A turma e a aba de um endereço, ou null fora delas (Banco, Administração). */
export function lerCaminhoDaTurma(
  caminho: string,
): { turma: TurmaSas; destino: DestinoDaTurma | null } | null {
  const achado = PADRAO.exec(caminho);
  if (!achado) return null;
  const turma = Number(achado[1]);
  if (!TURMAS_SAS.includes(turma as TurmaSas)) return null;
  const destino = achado[2] as DestinoDaTurma | undefined;
  if (destino && !DESTINOS_DA_TURMA.includes(destino)) return null;
  return { turma: turma as TurmaSas, destino: destino ?? null };
}

/** O mesmo destino em outra turma — a troca de turma no celular. */
export function caminhoAoTrocarDeTurma(caminho: string, turma: TurmaSas): string {
  const lido = lerCaminhoDaTurma(caminho);
  return caminhoNaTurma(turma, lido?.destino ?? 'alunos');
}
