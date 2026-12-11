// A frequência nas aulas ao vivo vista pela coordenação SAS (docs/47 §14), sem
// DOM: as faixas de frequência, o recorte por período e matéria, e as colunas da
// grade por dia, semana ou mês.
//
// O que NÃO mora aqui é que aula entra na conta: o servidor manda `naConta` em
// cada aula (`app/aulas_ao_vivo.py::entra_na_conta`, a mesma regra da aba Aulas
// do aluno), e este arquivo só soma as que vêm marcadas.
//
// As FAIXAS DE FREQUÊNCIA são as que o usuário deu em 09/12/2026 (docs/47
// §14.1): abaixo de 50% (o mínimo), de 50% a 69%, e 70% ou mais. Elas têm nome
// de faixa, e NUNCA de recomendação: Desafiar, Acompanhar e Intervir são só da
// NOTA (decisão do usuário em 10/12, docs/47 §14.6), e moram em
// `dominio/notasSas.ts::FAIXAS`. A frequência não usa essas palavras em lugar
// nenhum — nem em texto, nem em nome de classe, nem em parâmetro de endereço.
// É a conta da tela porque depende do período e da matéria que a pessoa escolhe.
//
// A faixa é decidida pela FRAÇÃO exata, com inteiros (entrou × 2 < total), e
// não pela porcentagem arredondada: 49,6% arredonda para 50% e continua abaixo
// do mínimo. A porcentagem mostrada é presa à faixa para a tela nunca dizer
// "50%" ao lado de "abaixo do mínimo" (veio do desenho, `pctOf`).

import type { AulaDaTurmaSas, FrequenciaDaTurmaSas, PresencaDoPrograma } from '../tipos/coordenacaoSas';
import type { TipoDeAula } from '../tipos/aulasAoVivo';
import { chaveDoDia, diaDaEscola, diaDaSemana, MESES, partesDaChave, somarDias } from './aulasAoVivo';

// ─── A régua ─────────────────────────────────────────────────────────────

/** `abaixo`: menos de 50% (abaixo do mínimo); `entre`: de 50% a 69%; `acima`: 70% ou mais. */
export type FaixaDeFrequencia = 'abaixo' | 'entre' | 'acima';

/** Pior primeiro: é a ordem do filtro, da faixa do Painel e da ordenação (R6). */
export const ORDEM_DAS_FAIXAS_DE_FREQUENCIA: readonly FaixaDeFrequencia[] = ['abaixo', 'entre', 'acima'];

/**
 * `nome` vai em rótulo e filtro ("Abaixo de 50%"); `curto`, onde não cabe (a
 * faixa do Painel); `regra` completa uma frase ("51 abaixo de 50%").
 */
export const FAIXAS_DE_FREQUENCIA: Readonly<Record<FaixaDeFrequencia, { nome: string; curto: string; regra: string }>> = {
  abaixo: { nome: 'Abaixo de 50%', curto: '< 50%', regra: 'abaixo de 50%' },
  entre: { nome: 'De 50% a 69%', curto: '50–69%', regra: 'entre 50% e 69%' },
  acima: { nome: '70% ou mais', curto: '≥ 70%', regra: 'com 70% ou mais' },
};

/** O mínimo de frequência, em %. É a linha de ouro de toda barra (R2). */
export const MINIMO = 50;

/** As marcas da presença, como o servidor as manda (`app/coordenacao_sas.py`). */
export const ENTROU = '1';
export const NAO_ENTROU = '0';
export const NAO_CHAMADO = '-';

export function faixaDeFrequencia(entrou: number, total: number): FaixaDeFrequencia | null {
  if (!total) return null;
  if (entrou * 2 < total) return 'abaixo';
  if (entrou * 10 < total * 7) return 'entre';
  return 'acima';
}

/** A porcentagem inteira, presa à faixa: 49,6% (abaixo do mínimo) aparece 49%. */
export function porcentagem(entrou: number, total: number): number | null {
  const faixa = faixaDeFrequencia(entrou, total);
  if (!faixa) return null;
  const p = Math.round((entrou * 100) / total);
  if (faixa === 'abaixo') return Math.min(p, MINIMO - 1);
  if (faixa === 'entre') return Math.min(p, 69);
  return p;
}

/** "−7 p.p." até o mínimo; vazio quando cumpre. O menos é o U+2212. */
export function distanciaDoMinimo(p: number | null): string {
  return p != null && p < MINIMO ? `−${MINIMO - p} p.p.` : '';
}

export interface Frequencia {
  entrou: number;
  /** Aulas para as quais o aluno foi chamado. Zero = sem aula no recorte. */
  total: number;
  porcentagem: number | null;
  faixa: FaixaDeFrequencia | null;
}

/** A frequência de um aluno num conjunto de aulas (índices de `aulas`). */
export function frequencia(presencas: string, indices: readonly number[]): Frequencia {
  let entrou = 0;
  let total = 0;
  for (const i of indices) {
    const marca = presencas[i];
    if (marca === ENTROU) {
      entrou++;
      total++;
    } else if (marca === NAO_ENTROU) {
      total++;
    }
  }
  return { entrou, total, porcentagem: porcentagem(entrou, total), faixa: faixaDeFrequencia(entrou, total) };
}

/** "8 de 17 aulas". */
export function textoDasAulas(f: Pick<Frequencia, 'entrou' | 'total'>): string {
  return `${f.entrou} de ${f.total} ${f.total === 1 ? 'aula' : 'aulas'}`;
}

export function contarFaixas(frequencias: Iterable<Frequencia>): Record<FaixaDeFrequencia, number> & { semAula: number } {
  const contagem = { abaixo: 0, entre: 0, acima: 0, semAula: 0 };
  for (const f of frequencias) {
    if (f.faixa) contagem[f.faixa]++;
    else contagem.semAula++;
  }
  return contagem;
}

/**
 * A força da célula (R3): acima do mínimo, preenchida, e quanto mais acima
 * mais escura (0 = no mínimo, 1 = todas); abaixo, vazada, e quanto mais abaixo
 * mais grosso o traço.
 */
export function forca(entrou: number, total: number): { preenchida: boolean; quanto: number } {
  const r = entrou / total;
  if (r >= 0.5) return { preenchida: true, quanto: (r - 0.5) / 0.5 };
  return { preenchida: false, quanto: (0.5 - r) / 0.5 };
}

// ─── Matérias ────────────────────────────────────────────────────────────

/** Aula sem matéria no título (só no curso preparatório, docs/47 §11.4). */
export const OUTRAS = 'Outras';

/** A ordem da aba Aulas do aluno (docs/47 §12.1), com "Outras" no fim. */
const ORDEM_DAS_MATERIAS = ['Matemática', 'Física', 'Química', 'Inglês', 'Redação'];

const ABREVIACOES: Record<string, string> = {
  Matemática: 'Mat.',
  Física: 'Fís.',
  Química: 'Quí.',
  Inglês: 'Ing.',
  Redação: 'Red.',
  [OUTRAS]: 'Out.',
};

export function abreviacao(materia: string): string {
  return ABREVIACOES[materia] ?? `${materia.slice(0, 3)}.`;
}

function ordemDaMateria(materia: string): number {
  const i = ORDEM_DAS_MATERIAS.indexOf(materia);
  if (i >= 0) return i;
  return materia === OUTRAS ? ORDEM_DAS_MATERIAS.length + 1 : ORDEM_DAS_MATERIAS.length;
}

// ─── A turma preparada ───────────────────────────────────────────────────

export interface AulaPreparada {
  indice: number;
  titulo: string;
  materia: string;
  tipo: TipoDeAula;
  naConta: boolean;
  /** O dia na escola: '2026-11-18'. */
  dia: string;
  /** A segunda-feira da semana do dia. */
  semana: string;
  /** '2026-11'. */
  mes: string;
  /** A presença do programa inteiro nesta aula; só na resposta do observador. */
  programa: PresencaDoPrograma | null;
}

export interface AlunoDaTurma {
  id: string;
  nome: string;
  presencas: string;
  /** A escola, na coordenação; a turma, no observador (docs/47 §15). */
  escola?: string | null;
  turma?: number | null;
}

export interface TurmaPreparada {
  aulas: AulaPreparada[];
  alunos: AlunoDaTurma[];
  /** As matérias das aulas na conta, na ordem da aba do aluno. */
  materias: string[];
  /** Os meses com aula na conta, em ordem. */
  meses: string[];
  /** O primeiro e o último dia com aula na conta; nulos sem aula nenhuma. */
  primeiroDia: string | null;
  ultimoDia: string | null;
}

/** A segunda-feira da semana do dia (a semana da grade começa na segunda). */
export function segundaDaSemana(dia: string): string {
  return somarDias(dia, -((diaDaSemana(dia) + 6) % 7));
}

export function prepararTurma(dado: FrequenciaDaTurmaSas): TurmaPreparada {
  const aulas = dado.aulas.map((a: AulaDaTurmaSas, indice): AulaPreparada => {
    const dia = diaDaEscola(a.iniciadaEm);
    return {
      indice,
      titulo: a.titulo,
      materia: a.materia ?? OUTRAS,
      tipo: a.tipo,
      naConta: a.naConta,
      dia,
      semana: segundaDaSemana(dia),
      mes: dia.slice(0, 7),
      programa: a.programa ?? null,
    };
  });
  const naConta = aulas.filter((a) => a.naConta);
  const materias = [...new Set(naConta.map((a) => a.materia))].sort(
    (x, y) => ordemDaMateria(x) - ordemDaMateria(y) || x.localeCompare(y, 'pt-BR'),
  );
  const dias = naConta.map((a) => a.dia).sort();
  return {
    aulas,
    alunos: dado.alunos,
    materias,
    meses: [...new Set(dias.map((d) => d.slice(0, 7)))],
    primeiroDia: dias[0] ?? null,
    ultimoDia: dias[dias.length - 1] ?? null,
  };
}

// ─── O recorte ───────────────────────────────────────────────────────────

export interface Recorte {
  /** Dias inclusivos, chaves '2026-08-03'. */
  de: string;
  ate: string;
  /** Nula = todas. */
  materia: string | null;
}

/** O ano todo da turma, todas as matérias — o recorte de quem não escolheu. */
export function recorteDoAno(turma: TurmaPreparada): Recorte | null {
  if (!turma.primeiroDia || !turma.ultimoDia) return null;
  return { de: turma.primeiroDia, ate: turma.ultimoDia, materia: null };
}

/** O primeiro e o último dia de um mês '2026-11'. */
export function diasDoMes(mes: string): { de: string; ate: string } {
  const { ano, mes: m } = partesDaChave(`${mes}-01`);
  return { de: chaveDoDia(ano, m, 1), ate: chaveDoDia(ano, m + 1, 0) };
}

function noRecorte(a: AulaPreparada, recorte: Recorte): boolean {
  return a.dia >= recorte.de && a.dia <= recorte.ate && (recorte.materia == null || a.materia === recorte.materia);
}

/** As aulas na conta do recorte: as que entram na frequência. */
/**
 * A presença do PROGRAMA nas aulas dadas, em porcentagem: todos os que entraram
 * sobre todos os que foram chamados, somando aula a aula. É a referência do
 * observador (docs/47 §15.4) — só o número, sem aluno de fora.
 *
 * É a taxa do conjunto, e não a média das porcentagens de cada aluno (a
 * "média da turma" da coordenação): o observador não recebe aluno de fora, e
 * por isso não tem como tirar a média por aluno. Nula quando nenhuma das aulas
 * traz a contagem, ou ninguém foi chamado.
 */
export function presencaDoPrograma(turma: TurmaPreparada, indices: readonly number[]): number | null {
  let chamados = 0;
  let entraram = 0;
  for (const i of indices) {
    const p = turma.aulas[i]?.programa;
    if (!p) continue;
    chamados += p.chamados;
    entraram += p.entraram;
  }
  return porcentagem(entraram, chamados);
}

export function aulasDoRecorte(turma: TurmaPreparada, recorte: Recorte): number[] {
  return turma.aulas.filter((a) => a.naConta && noRecorte(a, recorte)).map((a) => a.indice);
}

/** O índice da última aula na conta em que o aluno entrou, ou null. */
export function ultimaAulaAssistida(turma: TurmaPreparada, presencas: string): number | null {
  for (let i = turma.aulas.length - 1; i >= 0; i--) {
    if (turma.aulas[i].naConta && presencas[i] === ENTROU) return i;
  }
  return null;
}

/** Quantas aulas na conta, para as quais o aluno foi chamado, vieram depois desta. */
export function aulasDepoisDe(turma: TurmaPreparada, presencas: string, indice: number): number {
  let n = 0;
  for (let i = indice + 1; i < turma.aulas.length; i++) {
    if (turma.aulas[i].naConta && presencas[i] !== NAO_CHAMADO && presencas[i] !== undefined) n++;
  }
  return n;
}

/** Ordem da tela de frequência: menor primeiro, quem não teve aula no fim, e o nome desempata. */
export function compararPorFrequencia(
  a: { nome: string; frequencia: Frequencia },
  b: { nome: string; frequencia: Frequencia },
): number {
  const pa = a.frequencia.porcentagem ?? Number.POSITIVE_INFINITY;
  const pb = b.frequencia.porcentagem ?? Number.POSITIVE_INFINITY;
  if (pa !== pb) return pa < pb ? -1 : 1;
  return a.nome.localeCompare(b.nome, 'pt-BR');
}

// ─── A grade ─────────────────────────────────────────────────────────────

export type Agrupamento = 'dia' | 'semana' | 'mes';

export interface Coluna {
  chave: string;
  /** A primeira linha do cabeçalho: "S12", "18/11" ou "nov". */
  rotulo: string;
  /** A segunda: a segunda-feira da semana, a matéria da aula, ou "8 aulas". */
  detalhe: string;
  /** O título da dica: "Semana de 03/08", "Física 18/11", "Novembro". */
  titulo: string;
  mes: string;
  /** As aulas na conta do recorte: as que dão o valor da célula. */
  naConta: number[];
  /** As que caem na coluna e ficam fora da conta (tira-dúvidas), só para a dica. */
  foraDaConta: number[];
}

export interface GrupoDeColunas {
  mes: string;
  rotulo: string;
  colunas: number;
}

/** '2026-11-18' → '18/11'. */
export function diaEMes(dia: string): string {
  return `${dia.slice(8, 10)}/${dia.slice(5, 7)}`;
}

/** '2026-11-18' → '18/11/2026'. */
export function dataCompleta(dia: string): string {
  return `${diaEMes(dia)}/${dia.slice(0, 4)}`;
}

/** '2026-11' → 'novembro'. */
export function nomeDoMes(mes: string): string {
  return MESES[Number(mes.slice(5, 7)) - 1];
}

export function maiuscula(texto: string): string {
  return texto.charAt(0).toUpperCase() + texto.slice(1);
}

function semanasEntre(de: string, ate: string): number {
  const a = partesDaChave(de);
  const b = partesDaChave(ate);
  return Math.round((Date.UTC(b.ano, b.mes, b.dia) - Date.UTC(a.ano, a.mes, a.dia)) / (7 * 864e5));
}

function proximoMes(mes: string): string {
  const { ano, mes: m } = partesDaChave(`${mes}-01`);
  return chaveDoDia(ano, m + 1, 1).slice(0, 7);
}

export function colunas(turma: TurmaPreparada, recorte: Recorte, agrupamento: Agrupamento): Coluna[] {
  const doRecorte = turma.aulas.filter((a) => noRecorte(a, recorte));
  const contadas = doRecorte.filter((a) => a.naConta);

  if (agrupamento === 'dia') {
    return contadas.map((a) => ({
      chave: String(a.indice),
      rotulo: diaEMes(a.dia),
      detalhe: abreviacao(a.materia),
      titulo: `${a.materia} ${diaEMes(a.dia)}`,
      mes: a.mes,
      naConta: [a.indice],
      foraDaConta: [],
    }));
  }

  if (agrupamento === 'semana') {
    // A semana é numerada a partir da primeira do ano da turma, e não do
    // recorte: a "S12" continua a S12 quando a pessoa muda o período.
    const origem = segundaDaSemana(turma.primeiroDia ?? recorte.de);
    const saida: Coluna[] = [];
    for (let semana = segundaDaSemana(recorte.de); semana <= recorte.ate; semana = somarDias(semana, 7)) {
      const daSemana = doRecorte.filter((a) => a.semana === semana);
      saida.push({
        chave: semana,
        rotulo: `S${semanasEntre(origem, semana) + 1}`,
        detalhe: diaEMes(semana),
        titulo: `Semana de ${diaEMes(semana)}`,
        mes: semana.slice(0, 7),
        naConta: daSemana.filter((a) => a.naConta).map((a) => a.indice),
        foraDaConta: daSemana.filter((a) => !a.naConta).map((a) => a.indice),
      });
    }
    return saida;
  }

  const saida: Coluna[] = [];
  for (let mes = recorte.de.slice(0, 7); mes <= recorte.ate.slice(0, 7); mes = proximoMes(mes)) {
    const doMes = contadas.filter((a) => a.mes === mes).map((a) => a.indice);
    saida.push({
      chave: mes,
      rotulo: nomeDoMes(mes).slice(0, 3),
      detalhe: `${doMes.length} ${doMes.length === 1 ? 'aula' : 'aulas'}`,
      titulo: maiuscula(nomeDoMes(mes)),
      mes,
      naConta: doMes,
      foraDaConta: [],
    });
  }
  return saida;
}

/** As colunas agrupadas por mês, para a primeira linha do cabeçalho. */
export function gruposDeColunas(lista: readonly Coluna[]): GrupoDeColunas[] {
  const anos = new Set(lista.map((c) => c.mes.slice(0, 4)));
  const grupos: GrupoDeColunas[] = [];
  for (const c of lista) {
    const ultimo = grupos[grupos.length - 1];
    if (ultimo && ultimo.mes === c.mes) {
      ultimo.colunas++;
    } else {
      const nome = maiuscula(nomeDoMes(c.mes));
      grupos.push({ mes: c.mes, rotulo: anos.size > 1 ? `${nome} de ${c.mes.slice(0, 4)}` : nome, colunas: 1 });
    }
  }
  return grupos;
}

export type TipoDeCelula = 'sem-aula' | 'nao-chamado' | 'valor';

export interface Celula {
  tipo: TipoDeCelula;
  entrou: number;
  total: number;
}

export function celula(presencas: string, coluna: Coluna): Celula {
  if (!coluna.naConta.length) return { tipo: 'sem-aula', entrou: 0, total: 0 };
  const f = frequencia(presencas, coluna.naConta);
  if (!f.total) return { tipo: 'nao-chamado', entrou: 0, total: 0 };
  return { tipo: 'valor', entrou: f.entrou, total: f.total };
}

/** O que a marca diz de uma aula, na dica. */
export function situacaoNaAula(marca: string | undefined): string {
  if (marca === ENTROU) return 'entrou';
  if (marca === NAO_ENTROU) return 'não entrou';
  return 'não foi chamado';
}

export interface Dica {
  titulo: string;
  linhas: Array<{ texto: string; apagada?: boolean }>;
}

/** O texto da célula: a dica do mouse e o rótulo do leitor de tela. */
export function dicaDaCelula(
  turma: TurmaPreparada,
  presencas: string,
  coluna: Coluna,
  agrupamento: Agrupamento,
  materiaDoRecorte: string | null,
): Dica {
  const c = celula(presencas, coluna);
  const doQue = materiaDoRecorte ? ` de ${materiaDoRecorte}` : '';
  const resumo =
    c.tipo === 'sem-aula'
      ? `não houve aula${doQue}`
      : c.tipo === 'nao-chamado'
        ? 'não foi chamado'
        : `${c.entrou} de ${c.total} ${c.total === 1 ? 'aula' : 'aulas'}`;

  if (agrupamento === 'dia') {
    return { titulo: coluna.titulo, linhas: [{ texto: situacaoNaAula(presencas[coluna.naConta[0]]) }] };
  }
  if (agrupamento === 'mes') {
    const p = porcentagem(c.entrou, c.total);
    return {
      titulo: `${coluna.titulo} · ${resumo}`,
      linhas: c.tipo === 'valor' && p != null ? [{ texto: `${p}% de frequência no mês` }] : [],
    };
  }
  const linhas: Dica['linhas'] = coluna.naConta.map((i) => {
    const a = turma.aulas[i];
    return { texto: `${a.materia} ${diaEMes(a.dia)}: ${situacaoNaAula(presencas[i])}` };
  });
  for (const i of coluna.foraDaConta) {
    const marca = presencas[i];
    if (marca === NAO_CHAMADO || marca === undefined) continue;
    const a = turma.aulas[i];
    const nome = a.tipo === 'tira_duvidas' ? 'Tira-dúvidas' : a.materia;
    linhas.push({ texto: `${nome} ${diaEMes(a.dia)}: ${situacaoNaAula(marca)} · fora da conta`, apagada: true });
  }
  return { titulo: `${coluna.titulo} · ${resumo}`, linhas };
}

export function textoDaDica(dica: Dica): string {
  return [dica.titulo, ...dica.linhas.map((l) => l.texto)].join('. ');
}
