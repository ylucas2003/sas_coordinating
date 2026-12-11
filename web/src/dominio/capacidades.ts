// O que cada população tem — a cópia do catálogo de `api/app/capacidades.py`
// (docs/47 §9).
//
// A plataforma tem duas populações, Ari de Sá e SAS, com a mesma identidade
// visual e áreas de tamanhos diferentes. Menu, coluna lateral, botão do Tio Léo
// e a tarja MOCK perguntam AQUI se aparecem, e nunca "é aluno do Ari?". Ligar uma
// função de um lado no outro é acrescentar a população na linha dela — e na
// linha irmã do backend, que é quem abre a rota.
//
// ⚠️ As duas cópias têm de bater: `api/tests/test_capacidades.py` lê este
// arquivo e reprova se divergirem. É o padrão de `CATALOGO_DE_ARTEFATOS`.
//
// Puro de propósito — recebe o tipo, não lê a sessão. Quem lê a sessão é
// `servicos/sessao.ts::tem`.

import type { TipoSessao } from '../tipos/dominio';

export type Populacao = 'ari_de_sa' | 'sas';

export type Capacidade =
  | 'aluno.estudar'
  | 'aluno.banco'
  | 'aluno.hoje'
  | 'aluno.provas'
  | 'aluno.jornada'
  | 'aluno.tio_leo'
  | 'aluno.mock'
  | 'aluno.cantina'
  | 'aluno.aulas'
  | 'aluno.notas'
  | 'coordenacao.alunos'
  | 'coordenacao.banco'
  | 'coordenacao.painel'
  | 'coordenacao.provas'
  | 'coordenacao.administracao'
  | 'coordenacao.assistente'
  | 'coordenacao.entrar_como_aluno'
  | 'coordenacao.entrar_como_observador'
  | 'coordenacao.aulas'
  | 'coordenacao.notas'
  | 'observador.aulas'
  | 'observador.notas';

const AMBAS: readonly Populacao[] = ['ari_de_sa', 'sas'];
const SO_ARI_DE_SA: readonly Populacao[] = ['ari_de_sa'];
const SO_SAS: readonly Populacao[] = ['sas'];

export const CAPACIDADES: Readonly<Record<Capacidade, readonly Populacao[]>> = {
  // ── Área do aluno (docs/47 §5) ─────────────────────────────────────────
  // Estatísticas e horário de estudos: o que as duas populações têm no Estudar.
  'aluno.estudar': AMBAS,
  // O banco de questões do lado do aluno — cartões Banco e Meu progresso,
  // listas, treino, questão em tela cheia e o "Ver as questões" das
  // Estatísticas. Só o Ari de Sá desde 11/12 (docs/47 §5.1).
  'aluno.banco': SO_ARI_DE_SA,
  'aluno.hoje': SO_ARI_DE_SA,
  'aluno.provas': SO_ARI_DE_SA,
  'aluno.jornada': SO_ARI_DE_SA,
  'aluno.tio_leo': SO_ARI_DE_SA,
  'aluno.mock': SO_ARI_DE_SA,
  'aluno.cantina': SO_ARI_DE_SA,
  // A aba Aulas: as aulas ao vivo do Canvas e a presença nelas (docs/47 §12).
  'aluno.aulas': SO_SAS,
  // A aba Notas: os simulados do ano, da plataforma de provas do SAS (docs/47 §13).
  'aluno.notas': SO_SAS,
  // ── Coordenação (docs/47 §5.4) ─────────────────────────────────────────
  'coordenacao.alunos': AMBAS,
  'coordenacao.banco': AMBAS,
  'coordenacao.painel': SO_ARI_DE_SA,
  'coordenacao.provas': SO_ARI_DE_SA,
  'coordenacao.administracao': SO_ARI_DE_SA,
  'coordenacao.assistente': SO_ARI_DE_SA,
  // Entrar como um aluno (docs/49): a rota escolhe a população pela sessão.
  'coordenacao.entrar_como_aluno': AMBAS,
  // Entrar como um observador SAS, só para leitura (docs/47 §15.11). Só a
  // coordenação SAS: o observador só existe no SAS.
  'coordenacao.entrar_como_observador': SO_SAS,
  // A frequência nas aulas ao vivo da turma e as faixas dela (docs/47 §14).
  'coordenacao.aulas': SO_SAS,
  // Os simulados da plataforma de provas do SAS, por turma (docs/47 §14).
  'coordenacao.notas': SO_SAS,
  // ── Observador SAS (docs/47 §15) ───────────────────────────────────────
  // O ponto focal da escola parceira: a frequência e os simulados dos alunos
  // dele, e nada mais (decisão de 11/12/2026).
  'observador.aulas': SO_SAS,
  'observador.notas': SO_SAS,
};

/**
 * O observador SAS tem lado próprio, e não o da coordenação (docs/47 §15.7):
 * com `coordenacao`, toda capacidade `coordenacao.*` do SAS se abriria para ele.
 */
type Lado = 'aluno' | 'coordenacao' | 'observador';

/**
 * População e lado de cada tipo de sessão do FRONT. `administrador` aparece aqui
 * e não no backend porque o front guarda o papel no lugar do tipo
 * (`servicos/sessao.ts::iniciar`); no servidor ele é `coordenador`. A cantina
 * não é de população nenhuma e não tem capacidade nenhuma.
 */
const SESSOES: Partial<Record<TipoSessao, { populacao: Populacao; lado: Lado }>> = {
  aluno: { populacao: 'ari_de_sa', lado: 'aluno' },
  coordenador: { populacao: 'ari_de_sa', lado: 'coordenacao' },
  administrador: { populacao: 'ari_de_sa', lado: 'coordenacao' },
  aluno_sas: { populacao: 'sas', lado: 'aluno' },
  coordenador_sas: { populacao: 'sas', lado: 'coordenacao' },
  observador_sas: { populacao: 'sas', lado: 'observador' },
};

export function populacaoDoTipo(tipo: TipoSessao | null): Populacao | null {
  return (tipo && SESSOES[tipo]?.populacao) || null;
}

/** A sessão desse tipo tem a capacidade? Tipo desconhecido ou nulo não tem nenhuma. */
export function temCapacidade(tipo: TipoSessao | null, capacidade: Capacidade): boolean {
  const sessao = tipo ? SESSOES[tipo] : undefined;
  if (!sessao) return false;
  const lado = capacidade.split('.')[0];
  return sessao.lado === lado && CAPACIDADES[capacidade].includes(sessao.populacao);
}
