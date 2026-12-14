// A aba Aulas do aluno SAS, na parte que é regra e não desenho (docs/47 §12).
//
// O calendário trabalha com CHAVES de dia ('2026-11-18'), e não com `Date`: a
// conta de dias e meses é aritmética de calendário, e um `Date` local carrega o
// fuso do aparelho para dentro dela. O único lugar onde o fuso entra é
// `diaDaEscola`/`horaDaEscola`, e o fuso é o da escola — America/Fortaleza,
// como no backend (`app/banco/missao.py::FUSO_DA_ESCOLA`). Um aluno com o
// aparelho em outro fuso veria a aula das 21h30 de terça na quarta.
//
// A conta da presença NÃO mora aqui: vem pronta do servidor, já por mês
// (`app/aulas_ao_vivo.py::presenca_por_mes`), pelo mesmo motivo que a régua de
// corte não mora no front (web/CLAUDE.md). Daqui sai só o percentual. Desde a
// gravação assistida (docs/50), presença é `assistiu`: ao vivo OU pela gravação
// vista no SAS, e a aula diz qual dos dois em `situacao`.

import type { AulaAoVivo, SituacaoDaAula, TipoDeAula } from '../tipos/aulasAoVivo';

export const FUSO_DA_ESCOLA = 'America/Fortaleza';

export const MESES = [
  'janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho',
  'julho', 'agosto', 'setembro', 'outubro', 'novembro', 'dezembro',
] as const;

/** Domingo primeiro, como a grade do calendário. */
export const DIAS_DA_SEMANA = [
  'Domingo', 'Segunda', 'Terça', 'Quarta', 'Quinta', 'Sexta', 'Sábado',
] as const;

// ─── Fuso ────────────────────────────────────────────────────────────────

const formatoDoDia = new Intl.DateTimeFormat('en-CA', {
  timeZone: FUSO_DA_ESCOLA,
  year: 'numeric',
  month: '2-digit',
  day: '2-digit',
});

const formatoDaHora = new Intl.DateTimeFormat('pt-BR', {
  timeZone: FUSO_DA_ESCOLA,
  hour: '2-digit',
  minute: '2-digit',
  hourCycle: 'h23',
});

/** O dia, na escola, em que esse instante cai: '2026-11-18'. */
export function diaDaEscola(instante: string | Date): string {
  // `en-CA` é o formato ISO de data; as partes evitam depender do separador.
  const partes = Object.fromEntries(
    formatoDoDia.formatToParts(new Date(instante)).map((p) => [p.type, p.value]),
  );
  return `${partes.year}-${partes.month}-${partes.day}`;
}

/** A hora, na escola, no formato do desenho: '17h30'. */
export function horaDaEscola(instante: string | Date): string {
  const partes = Object.fromEntries(
    formatoDaHora.formatToParts(new Date(instante)).map((p) => [p.type, p.value]),
  );
  return `${Number(partes.hour)}h${partes.minute}`;
}

// ─── Aritmética de calendário sobre chaves ───────────────────────────────

const doisDigitos = (n: number) => String(n).padStart(2, '0');

/** Chave de dia a partir de ano, mês (0–11) e dia. Normaliza o transbordo. */
export function chaveDoDia(ano: number, mes: number, dia: number): string {
  const d = new Date(Date.UTC(ano, mes, dia));
  return `${d.getUTCFullYear()}-${doisDigitos(d.getUTCMonth() + 1)}-${doisDigitos(d.getUTCDate())}`;
}

export function partesDaChave(chave: string): { ano: number; mes: number; dia: number } {
  const [ano, mes, dia] = chave.split('-').map(Number);
  return { ano, mes: mes - 1, dia };
}

export function somarDias(chave: string, dias: number): string {
  const { ano, mes, dia } = partesDaChave(chave);
  return chaveDoDia(ano, mes, dia + dias);
}

/** 0 = domingo, como o cabeçalho da grade. */
export function diaDaSemana(chave: string): number {
  const { ano, mes, dia } = partesDaChave(chave);
  return new Date(Date.UTC(ano, mes, dia)).getUTCDay();
}

function diasNoMes(ano: number, mes: number): number {
  return new Date(Date.UTC(ano, mes + 1, 0)).getUTCDate();
}

/** A chave do mês ('2026-11') — a mesma da conta por mês do servidor. */
export function chaveDoMes(ano: number, mes: number): string {
  return chaveDoDia(ano, mes, 1).slice(0, 7);
}

export function mesmoMes(chave: string, ano: number, mes: number): boolean {
  const p = partesDaChave(chave);
  return p.ano === ano && p.mes === mes;
}

/**
 * As semanas do mês, de domingo a sábado, com `null` nas pontas: 4 a 6 linhas
 * de 7. O dia de fora do mês fica vazio, e não com o número cinza do mês
 * vizinho — com aula pintada nele, o aluno o leria como deste mês.
 */
export function gradeDoMes(ano: number, mes: number): Array<Array<string | null>> {
  const celulas: Array<string | null> = [];
  const primeiro = chaveDoDia(ano, mes, 1);
  for (let i = 0; i < diaDaSemana(primeiro); i++) celulas.push(null);
  for (let d = 1; d <= diasNoMes(ano, mes); d++) celulas.push(chaveDoDia(ano, mes, d));
  while (celulas.length % 7) celulas.push(null);
  const semanas: Array<Array<string | null>> = [];
  for (let i = 0; i < celulas.length; i += 7) semanas.push(celulas.slice(i, i + 7));
  return semanas;
}

/**
 * Para onde a tecla leva o foco na grade — o padrão de grade de datas do APG:
 * setas andam um dia ou uma semana, Home/End vão ao domingo/sábado da semana, e
 * PageUp/PageDown trocam de mês mantendo o dia (31 vira o último do mês curto).
 * `null` para tecla que a grade não usa.
 */
export function diaPelaTecla(chave: string, tecla: string): string | null {
  const passos: Record<string, number> = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -7, ArrowDown: 7 };
  if (tecla in passos) return somarDias(chave, passos[tecla]);
  if (tecla === 'Home') return somarDias(chave, -diaDaSemana(chave));
  if (tecla === 'End') return somarDias(chave, 6 - diaDaSemana(chave));
  if (tecla === 'PageUp' || tecla === 'PageDown') {
    const { ano, mes, dia } = partesDaChave(chave);
    const alvo = mes + (tecla === 'PageUp' ? -1 : 1);
    const alvoNormalizado = new Date(Date.UTC(ano, alvo, 1));
    const ultimo = diasNoMes(alvoNormalizado.getUTCFullYear(), alvoNormalizado.getUTCMonth());
    return chaveDoDia(alvoNormalizado.getUTCFullYear(), alvoNormalizado.getUTCMonth(), Math.min(dia, ultimo));
  }
  return null;
}

// ─── Presença ────────────────────────────────────────────────────────────

/**
 * "Entrou" sobre "total", em percentual inteiro (pedido do usuário em 11/12: a
 * faixa é percentual, não absoluta). O arredondamento não pode dizer o
 * contrário do fato: 199 de 200 seria "100%" para quem faltou, e 1 de 300 seria
 * "0%" para quem entrou — nesses dois casos o número para em 99 e em 1.
 */
export function percentual(entrou: number, total: number): number {
  if (total <= 0) return 0;
  const arredondado = Math.round((entrou / total) * 100);
  if (arredondado === 100 && entrou < total) return 99;
  if (arredondado === 0 && entrou > 0) return 1;
  return arredondado;
}

// ─── Textos ──────────────────────────────────────────────────────────────

export function tituloDoMes(ano: number, mes: number): string {
  const nome = MESES[mes];
  return `${nome[0].toUpperCase()}${nome.slice(1)} ${ano}`;
}

/** 'Quarta, 18 de novembro'. */
export function dataLonga(chave: string): string {
  const { mes, dia } = partesDaChave(chave);
  return `${DIAS_DA_SEMANA[diaDaSemana(chave)]}, ${dia} de ${MESES[mes]}`;
}

export const TIPO_POR_EXTENSO: Record<TipoDeAula, string> = {
  aula: 'Aula',
  tira_duvidas: 'Tira-dúvidas',
  resolucao_de_simulado: 'Resolução de simulado',
  laboratorio_de_redacao: 'Laboratório de redação',
};

/** A terceira linha do chip do desktop. A aula comum não tem: é o caso normal. */
export const TIPO_CURTO: Record<TipoDeAula, string | null> = {
  aula: null,
  tira_duvidas: 'Tira-dúvidas',
  resolucao_de_simulado: 'Simulado',
  laboratorio_de_redacao: 'Laboratório',
};

/**
 * A matéria como o aluno a lê. Sem matéria (sala do curso preparatório cujo
 * título não diz), quem nomeia a aula é o tipo dela.
 */
export function nomeDaAula(aula: Pick<AulaAoVivo, 'materia' | 'tipo'>): string {
  return aula.materia ?? TIPO_POR_EXTENSO[aula.tipo];
}

/**
 * A chave de cor (`data-materia`) que o CSS traduz para `--alu-materia-*`.
 * Matéria que o desenho não previu fica no neutro: cor inventada para ela
 * colidiria com a de outra matéria.
 */
export function corDaMateria(materia: string | null): string {
  switch (materia) {
    case 'Matemática':
      return 'matematica';
    case 'Física':
      return 'fisica';
    case 'Química':
      return 'quimica';
    case 'Inglês':
      return 'ingles';
    case 'Redação':
      return 'redacao';
    default:
      return 'outra';
  }
}

/** O horário real da sala: '17h32 às 19h04', ou só o início se não encerrou. */
export function horarioDaAula(aula: Pick<AulaAoVivo, 'iniciadaEm' | 'encerradaEm'>): string {
  const inicio = horaDaEscola(aula.iniciadaEm);
  return aula.encerradaEm ? `${inicio} às ${horaDaEscola(aula.encerradaEm)}` : `começou às ${inicio}`;
}

/** A situação como a tela escreve, ao lado da marca. "Não entrou" continua
 *  verdade para quem começou a gravação e não chegou ao limiar. */
export const SITUACAO_POR_EXTENSO: Record<SituacaoDaAula, string> = {
  ao_vivo: 'Você entrou',
  gravacao: 'Viu a gravação',
  nao_assistiu: 'Você não entrou',
};

/** O que o leitor de tela anuncia no chip e no cartão do dia. */
export function rotuloFalado(aula: AulaAoVivo): string {
  const tipo = aula.tipo === 'aula' || !aula.materia ? '' : `, ${TIPO_POR_EXTENSO[aula.tipo].toLowerCase()}`;
  return (
    `${dataLonga(diaDaEscola(aula.iniciadaEm))}, ${nomeDaAula(aula)}${tipo}, `
    + `${horaDaEscola(aula.iniciadaEm)}, ${SITUACAO_POR_EXTENSO[aula.situacao].toLowerCase()}`
  );
}

/** '14/12', no fuso da escola. */
export function diaCurto(instante: string): string {
  const { mes, dia } = partesDaChave(diaDaEscola(instante));
  return `${doisDigitos(dia)}/${doisDigitos(mes + 1)}`;
}

/**
 * O subtítulo da caixa de situação no detalhe. A falta não leva frase de
 * cobrança: o desenho de 08/12 pede tom neutro, sem cor de alerta. A gravação
 * diz QUANDO contou, porque pode ter sido depois do mês da aula e a presença
 * daquele mês subiu (docs/50 §5.4).
 */
export function notaDaSituacao(aula: Pick<AulaAoVivo, 'tipo' | 'situacao' | 'gravacao'>): string | null {
  if (aula.tipo === 'tira_duvidas') return 'Tira-dúvidas é opcional e não entra na conta da sua presença.';
  if (aula.situacao === 'gravacao' && aula.gravacao?.assistidaEm) {
    return `Contou na sua presença em ${diaCurto(aula.gravacao.assistidaEm)}, no mês da aula.`;
  }
  if (aula.tipo === 'laboratorio_de_redacao') return 'Sessão individual, só sua.';
  // Só promete quando a duração foi medida: sem ela o servidor recusa o envio
  // (409) e a gravação toca sem contar — quem explica é o player.
  if (aula.situacao === 'nao_assistiu' && aula.gravacao?.duracaoSegundos != null) {
    return 'Assistindo à gravação aqui, a aula conta na sua presença.';
  }
  return null;
}

// ─── Agrupar e explicar o mês vazio ──────────────────────────────────────

export function aulasPorDia(aulas: AulaAoVivo[]): Map<string, AulaAoVivo[]> {
  const porDia = new Map<string, AulaAoVivo[]>();
  for (const aula of aulas) {
    const dia = diaDaEscola(aula.iniciadaEm);
    const lista = porDia.get(dia);
    if (lista) lista.push(aula);
    else porDia.set(dia, [aula]);
  }
  return porDia;
}

export interface MensagemDoMes {
  titulo: string;
  texto: string;
  /** O atalho para o mês com aula mais perto — some quando não há aula nenhuma. */
  irPara?: { dia: string; rotulo: string };
}

/**
 * O que o calendário diz quando o mês não tem aula. Aponta para a ÚLTIMA aula
 * antes do mês, ou para a primeira depois, se o mês é anterior a todas — sem
 * isso, quem abre a aba em dezembro vê um calendário vazio e conclui que não
 * teve aula nenhuma.
 */
export function mensagemDoMes(aulas: AulaAoVivo[], ano: number, mes: number): MensagemDoMes | null {
  if (aulas.length === 0) {
    return {
      titulo: 'Você ainda não tem aulas aqui',
      texto: 'As aulas ao vivo do Canvas para as quais você foi chamado aparecem neste calendário.',
    };
  }
  const dias = aulas.map((a) => diaDaEscola(a.iniciadaEm)).sort();
  if (dias.some((d) => mesmoMes(d, ano, mes))) return null;

  const inicioDoMes = chaveDoDia(ano, mes, 1);
  const antes = dias.filter((d) => d < inicioDoMes);
  const alvo = antes.length ? antes[antes.length - 1] : dias[0];
  const { mes: mesAlvo, dia } = partesDaChave(alvo);
  return {
    titulo: `Nenhuma aula em ${MESES[mes]}`,
    texto: `${antes.length ? 'A última aula foi em' : 'A primeira aula foi em'} ${dia} de ${MESES[mesAlvo]}.`,
    irPara: { dia: alvo, rotulo: `Ver ${MESES[mesAlvo]}` },
  };
}
