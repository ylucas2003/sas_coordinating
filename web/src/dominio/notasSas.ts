// A regra da aba Notas do aluno SAS (docs/47 §13), sem DOM: o que é cada faixa,
// o que a capa destaca, o que é falta e o que é mês sem simulado.
//
// Veio do desenho "Notas v2" (Claude Design, 09/12), com duas mudanças, e as
// duas vêm do dado de verdade:
//
// - **A nota é a da plataforma, e a faixa sai dela.** O desenho calculava a
//   nota pelos acertos. No 4º e no 5º simulados as questões de Inglês não valem
//   todas o mesmo, e a nota da plataforma difere da conta em até 0,1 — a tela
//   mostraria uma nota que o aluno não viu lá. A faixa é contada sobre a nota
//   para o ponto no gráfico, a cor da célula e as linhas de 5,0 e 7,0 dizerem a
//   mesma coisa. Os acertos ("9 de 12") continuam inteiros, ao lado.
// - **"Mais subiu" só quando subiu.** Quando nenhuma matéria ganhou acerto
//   desde o simulado anterior, o destaque diz "Manteve" ou "Caiu menos", em vez
//   de chamar de subida um "−1 acerto".
//
// Tudo em DÉCIMOS inteiros (7,9 → 79): a régua de 5,0 e 7,0 é comparação
// exata, sem ponto flutuante no limite.

import type { MinhasNotas, SimuladoDoAluno } from '../tipos/notasSas';

export type Faixa = 'desafiar' | 'acompanhar' | 'intervir';

export interface DescricaoDaFaixa {
  nome: string;
  /** Quantas das três barrinhas do medidor vão cheias. */
  nivel: 1 | 2 | 3;
  regra: string;
  texto: string;
}

/** As três faixas, nos intervalos que o usuário deu em 09/12 (docs/47 §13.3). */
export const FAIXAS: Readonly<Record<Faixa, DescricaoDaFaixa>> = {
  desafiar: {
    nome: 'Desafiar',
    nivel: 3,
    regra: 'nota 7,0 ou mais',
    texto: 'Você já domina a base. Hora de questões mais difíceis.',
  },
  acompanhar: {
    nome: 'Acompanhar',
    nivel: 2,
    regra: 'nota de 5,0 a 6,9',
    texto: 'Está no caminho. Mantenha o ritmo e revise o que errou.',
  },
  intervir: {
    nome: 'Intervir',
    nivel: 1,
    regra: 'nota abaixo de 5,0',
    texto: 'Essa matéria precisa de reforço agora. Vale pedir ajuda ao professor.',
  },
};

export const ORDEM_DAS_FAIXAS: readonly Faixa[] = ['desafiar', 'acompanhar', 'intervir'];

/** As linhas de corte, em décimos: a fronteira de Acompanhar e a de Desafiar. */
export const CORTES = { acompanhar: 50, desafiar: 70 } as const;

/** As quatro matérias, na ordem da prova, com a abreviação da tabela no celular. */
export const MATERIAS = [
  { nome: 'Matemática', curto: 'Mat.' },
  { nome: 'Física', curto: 'Fís.' },
  { nome: 'Química', curto: 'Quí.' },
  { nome: 'Inglês', curto: 'Ing.' },
] as const;

const MESES = [
  'janeiro',
  'fevereiro',
  'março',
  'abril',
  'maio',
  'junho',
  'julho',
  'agosto',
  'setembro',
  'outubro',
  'novembro',
  'dezembro',
];

/** 7.9 → 79. A plataforma dá uma casa; o arredondamento só tira o ruído do float. */
export function emDecimos(nota: number): number {
  return Math.round(nota * 10);
}

export function faixaDosDecimos(decimos: number): Faixa {
  if (decimos >= CORTES.desafiar) return 'desafiar';
  if (decimos >= CORTES.acompanhar) return 'acompanhar';
  return 'intervir';
}

/** 79 → "7,9". */
export function fmtDecimos(decimos: number): string {
  return (decimos / 10).toFixed(1).replace('.', ',');
}

/** 6 → "+0,6"; −3 → "−0,3". O menos é o U+2212, como em `fmtDelta`. */
export function fmtVariacao(decimos: number): string {
  return (decimos < 0 ? '−' : '+') + fmtDecimos(Math.abs(decimos));
}

/** Percentual inteiro, meio para cima, só com inteiros: 38 de 48 → 79. */
export function percentual(acertos: number, questoes: number): number {
  return Math.floor((acertos * 200 + questoes) / (2 * questoes));
}

/** ["a", "b", "c"] → "a, b e c". */
export function juntarComE(itens: readonly string[]): string {
  if (itens.length < 2) return itens.join('');
  return `${itens.slice(0, -1).join(', ')} e ${itens[itens.length - 1]}`;
}

export function maiuscula(texto: string): string {
  return texto.charAt(0).toUpperCase() + texto.slice(1);
}

/** "2026-04" → 2026 × 12 + 3: meses consecutivos têm índices consecutivos. */
export function indiceDoMes(mes: string): number {
  return Number(mes.slice(0, 4)) * 12 + Number(mes.slice(5, 7)) - 1;
}

/** Índice → "abril". */
export function nomeDoMes(indice: number): string {
  return MESES[((indice % 12) + 12) % 12];
}

/** Índice → "abr". */
export function mesCurto(indice: number): string {
  return nomeDoMes(indice).slice(0, 3);
}

export interface MateriaNoSimulado {
  nome: string;
  curto: string;
  acertos: number;
  questoes: number;
  decimos: number;
  percentual: number;
  faixa: Faixa;
}

export type TipoDeDestaque = 'melhor' | 'subiu' | 'partida' | 'olhar';

export interface Destaque {
  tipo: TipoDeDestaque;
  rotulo: string;
  texto: string;
  /** Nula no "ponto de partida", que não é de matéria nenhuma. */
  faixa: Faixa | null;
}

export interface SimuladoAnalisado {
  numero: number;
  /** Índice do mês (`indiceDoMes`). */
  mes: number;
  fez: boolean;
  /** Nulos se faltou. */
  decimos: number | null;
  acertos: number | null;
  questoes: number;
  percentual: number | null;
  faixa: Faixa | null;
  /** Vazia se faltou, na ordem de `MATERIAS`. */
  materias: MateriaNoSimulado[];
  /** A pílula da capa: a variação desde o simulado feito anterior. */
  pilula: { texto: string; subiu: boolean } | null;
  /** Os três cartões da capa. Vazio se faltou. */
  destaques: Destaque[];
}

export interface MesSemSimuladoNoPeriodo {
  mes: number;
  motivo: string | null;
}

export interface VariacaoNoAno {
  nome: string;
  curto: string;
  decimos: number;
}

export interface AnaliseDasNotas {
  simulados: SimuladoAnalisado[];
  feitos: SimuladoAnalisado[];
  /** O último que o aluno FEZ — é o que a capa abre. */
  ultimoFeito: SimuladoAnalisado | null;
  /** Do primeiro ao último feito: geral e cada matéria. Nula com menos de dois. */
  variacaoNoAno: VariacaoNoAno[] | null;
  /** Os meses sem simulado DENTRO do período do aluno, em trechos consecutivos. */
  lacunas: MesSemSimuladoNoPeriodo[][];
  entrouDepois: boolean;
}

function materiasDoSimulado(s: SimuladoDoAluno): MateriaNoSimulado[] {
  if (s.situacao !== 'fez') return [];
  // Pela ordem de MATERIAS, e não pela da resposta: é a ordem das barras, das
  // linhas da tabela e dos cartões, e uma matéria fora do lugar trocaria o
  // nome da barra de outra.
  return MATERIAS.flatMap(({ nome, curto }) => {
    const m = s.materias.find((x) => x.materia === nome);
    if (!m) return [];
    const decimos = emDecimos(m.nota);
    return [
      {
        nome,
        curto,
        acertos: m.acertos,
        questoes: m.questoes,
        decimos,
        percentual: percentual(m.acertos, m.questoes),
        faixa: faixaDosDecimos(decimos),
      },
    ];
  });
}

function nomesCom(materias: MateriaNoSimulado[], valor: (m: MateriaNoSimulado) => number, alvo: number) {
  const escolhidas = materias.filter((m) => valor(m) === alvo);
  return { nomes: juntarComE(escolhidas.map((m) => m.nome)), primeira: escolhidas[0] };
}

function plural(n: number, um: string, varios: string): string {
  return Math.abs(n) === 1 ? um : varios;
}

/** Da resposta da API ao que a tela desenha. Função pura: é aqui que a regra mora. */
export function analisarNotas(notas: MinhasNotas): AnaliseDasNotas {
  const simulados: SimuladoAnalisado[] = notas.simulados.map((s) => {
    const fez = s.situacao === 'fez' && s.nota != null;
    const decimos = fez && s.nota != null ? emDecimos(s.nota) : null;
    const acertos = fez ? (s.acertos ?? 0) : null;
    return {
      numero: s.numero,
      mes: indiceDoMes(s.mes),
      fez,
      decimos,
      acertos,
      questoes: s.questoes,
      percentual: acertos != null ? percentual(acertos, s.questoes) : null,
      faixa: decimos != null ? faixaDosDecimos(decimos) : null,
      materias: materiasDoSimulado(s),
      pilula: null,
      destaques: [],
    };
  });

  let anterior: SimuladoAnalisado | null = null;
  for (const s of simulados) {
    if (!s.fez || s.decimos == null) continue;
    const acertosDe = (m: MateriaNoSimulado) => m.acertos;
    const maximo = Math.max(...s.materias.map(acertosDe));
    const minimo = Math.min(...s.materias.map(acertosDe));
    const melhor = nomesCom(s.materias, acertosDe, maximo);
    const pior = nomesCom(s.materias, acertosDe, minimo);

    s.destaques.push({
      tipo: 'melhor',
      rotulo: 'Melhor matéria',
      texto: `${melhor.nomes}, ${maximo} de ${melhor.primeira.questoes}`,
      faixa: melhor.primeira.faixa,
    });

    if (anterior && anterior.decimos != null) {
      const variacao = s.decimos - anterior.decimos;
      s.pilula = {
        texto: `${fmtVariacao(variacao)} desde o ${anterior.numero}º simulado`,
        subiu: variacao > 0,
      };
      const antes = anterior;
      const ganho = (m: MateriaNoSimulado) =>
        m.acertos - (antes.materias.find((x) => x.nome === m.nome)?.acertos ?? m.acertos);
      const maiorGanho = Math.max(...s.materias.map(ganho));
      const quem = nomesCom(s.materias, ganho, maiorGanho);
      const desde = nomeDoMes(antes.mes);
      if (maiorGanho > 0) {
        s.destaques.push({
          tipo: 'subiu',
          rotulo: 'Mais subiu',
          texto: `${quem.nomes}, +${maiorGanho} ${plural(maiorGanho, 'acerto', 'acertos')} desde ${desde}`,
          faixa: quem.primeira.faixa,
        });
      } else if (maiorGanho === 0) {
        s.destaques.push({
          tipo: 'subiu',
          rotulo: 'Manteve',
          texto: `${quem.nomes}, os mesmos acertos de ${desde}`,
          faixa: quem.primeira.faixa,
        });
      } else {
        s.destaques.push({
          tipo: 'subiu',
          rotulo: 'Caiu menos',
          texto: `${quem.nomes}, −${-maiorGanho} ${plural(maiorGanho, 'acerto', 'acertos')} desde ${desde}`,
          faixa: quem.primeira.faixa,
        });
      }
    } else {
      s.pilula = {
        texto: notas.entrouDepois ? 'Seu primeiro simulado' : 'Primeiro simulado do ano',
        subiu: false,
      };
      s.destaques.push({
        tipo: 'partida',
        rotulo: 'Ponto de partida',
        texto: 'Seu primeiro simulado',
        faixa: null,
      });
    }

    s.destaques.push({
      tipo: 'olhar',
      rotulo: 'Para olhar',
      texto: `${pior.nomes}, ${minimo} de ${pior.primeira.questoes}`,
      faixa: pior.primeira.faixa,
    });
    anterior = s;
  }

  const feitos = simulados.filter((s) => s.fez);
  const ultimoFeito = feitos[feitos.length - 1] ?? null;

  let variacaoNoAno: VariacaoNoAno[] | null = null;
  if (feitos.length >= 2 && ultimoFeito) {
    const primeiro = feitos[0];
    variacaoNoAno = [
      {
        nome: 'Geral',
        curto: 'Geral',
        decimos: (ultimoFeito.decimos ?? 0) - (primeiro.decimos ?? 0),
      },
      ...MATERIAS.flatMap(({ nome, curto }) => {
        const de = primeiro.materias.find((m) => m.nome === nome);
        const ate = ultimoFeito.materias.find((m) => m.nome === nome);
        return de && ate ? [{ nome, curto, decimos: ate.decimos - de.decimos }] : [];
      }),
    ];
  }

  // Os meses sem simulado da ESCOLA, recortados pelo período do aluno: o mês
  // de antes de ele entrar não é dele, e não aparece.
  const lacunas: MesSemSimuladoNoPeriodo[][] = [];
  if (simulados.length) {
    const de = simulados[0].mes;
    const ate = simulados[simulados.length - 1].mes;
    const semSimulado = new Map(notas.mesesSemSimulado.map((m) => [indiceDoMes(m.mes), m.motivo]));
    let trecho: MesSemSimuladoNoPeriodo[] = [];
    for (let mes = de; mes <= ate + 1; mes++) {
      if (mes <= ate && semSimulado.has(mes) && !simulados.some((s) => s.mes === mes)) {
        trecho.push({ mes, motivo: semSimulado.get(mes) ?? null });
      } else if (trecho.length) {
        lacunas.push(trecho);
        trecho = [];
      }
    }
  }

  return {
    simulados,
    feitos,
    ultimoFeito,
    variacaoNoAno,
    lacunas,
    entrouDepois: notas.entrouDepois,
  };
}

/** O simulado aberto na capa: o do endereço, se for do aluno; senão o último feito. */
export function simuladoEscolhido(analise: AnaliseDasNotas, doEndereco: number | null): SimuladoAnalisado | null {
  const doLink = analise.simulados.find((s) => s.numero === doEndereco);
  return doLink ?? analise.ultimoFeito ?? analise.simulados[analise.simulados.length - 1] ?? null;
}

/** "Você fez 4 dos 5 simulados e faltou a 1. Em julho e agosto não teve simulado." */
export function resumoDoAno(analise: AnaliseDasNotas): string {
  const total = analise.simulados.length;
  const fez = analise.feitos.length;
  const faltou = total - fez;
  const desde = analise.entrouDepois ? ' desde que entrou' : '';
  let frase: string;
  if (fez === 0) {
    frase = total === 1 ? `Você faltou ao simulado${desde}.` : `Você faltou aos ${total} simulados${desde}.`;
  } else if (faltou === 0) {
    frase = total === 1 ? `Você fez o simulado${desde}.` : `Você fez os ${total} simulados${desde}.`;
  } else {
    frase = `Você fez ${fez} dos ${total} simulados${desde} e faltou a ${faltou}.`;
  }
  const meses = analise.lacunas.flat().map((m) => nomeDoMes(m.mes));
  return meses.length ? `${frase} Em ${juntarComE(meses)} não teve simulado.` : frase;
}

/** O que a tela diz de um trecho sem simulado: "Julho e agosto" e "não teve simulado (férias em julho)". */
export function descreverLacuna(trecho: MesSemSimuladoNoPeriodo[]): { rotulo: string; texto: string } {
  const motivos = trecho.map((m) => m.motivo).filter((m): m is string => Boolean(m));
  return {
    rotulo: maiuscula(juntarComE(trecho.map((m) => nomeDoMes(m.mes)))),
    texto: `não teve simulado${motivos.length ? ` (${motivos.join(', ')})` : ''}`,
  };
}
