// A regra da aba Notas do aluno SAS (docs/47 §13), sem DOM. Dados inventados.

import { describe, expect, it } from 'vitest';

import type { MinhasNotas, SimuladoDoAluno } from '../tipos/notasSas';
import {
  analisarNotas,
  descreverLacuna,
  emDecimos,
  faixaDosDecimos,
  fmtDecimos,
  fmtVariacao,
  indiceDoMes,
  juntarComE,
  percentual,
  resumoDoAno,
  simuladoEscolhido,
} from './notasSas';

const ORDEM = ['Matemática', 'Física', 'Química', 'Inglês'];

function fez(
  numero: number,
  mes: string,
  acertos: [number, number, number, number],
  nota?: number,
): SimuladoDoAluno {
  const total = acertos.reduce((a, b) => a + b, 0);
  return {
    numero,
    ano: 2026,
    mes,
    situacao: 'fez',
    nota: nota ?? Math.round((total / 48) * 100) / 10,
    acertos: total,
    questoes: 48,
    // Fora da ordem da prova, de propósito: a análise reordena.
    materias: [3, 0, 2, 1].map((i) => ({
      materia: ORDEM[i],
      acertos: acertos[i],
      questoes: 12,
      nota: Math.round((acertos[i] / 12) * 100) / 10,
    })),
  };
}

function faltou(numero: number, mes: string): SimuladoDoAluno {
  return { numero, ano: 2026, mes, situacao: 'faltou', nota: null, acertos: null, questoes: 48, materias: [] };
}

const SEM_SIMULADO = [
  { mes: '2026-07', motivo: 'férias em julho' },
  { mes: '2026-08', motivo: null },
];

function notas(simulados: SimuladoDoAluno[], entrouDepois = false): MinhasNotas {
  return { simulados, mesesSemSimulado: SEM_SIMULADO, entrouDepois };
}

const ANO_TODO = notas([
  fez(1, '2026-04', [6, 5, 8, 9]),
  fez(2, '2026-05', [7, 6, 8, 9]),
  fez(3, '2026-06', [8, 7, 7, 12]),
  faltou(4, '2026-09'),
  fez(5, '2026-10', [9, 8, 10, 11]),
]);

describe('faixa e números', () => {
  it('as fronteiras são 5,0 e 7,0, e o limite fica na faixa de cima', () => {
    expect(faixaDosDecimos(49)).toBe('intervir');
    expect(faixaDosDecimos(50)).toBe('acompanhar');
    expect(faixaDosDecimos(69)).toBe('acompanhar');
    expect(faixaDosDecimos(70)).toBe('desafiar');
    expect(faixaDosDecimos(100)).toBe('desafiar');
    expect(faixaDosDecimos(0)).toBe('intervir');
  });

  it('a nota vira décimos sem o ruído do ponto flutuante', () => {
    expect(emDecimos(0.7 * 10)).toBe(70);
    expect(emDecimos(6.95 - 0.05)).toBe(69);
    expect(fmtDecimos(79)).toBe('7,9');
    expect(fmtDecimos(100)).toBe('10,0');
    expect(fmtVariacao(6)).toBe('+0,6');
    expect(fmtVariacao(-3)).toBe('−0,3');
    expect(fmtVariacao(0)).toBe('+0,0');
  });

  it('percentual inteiro, meio para cima', () => {
    expect(percentual(38, 48)).toBe(79);
    expect(percentual(6, 12)).toBe(50);
    expect(percentual(1, 8)).toBe(13);
  });

  it('junta com vírgula e "e"', () => {
    expect(juntarComE([])).toBe('');
    expect(juntarComE(['julho'])).toBe('julho');
    expect(juntarComE(['julho', 'agosto'])).toBe('julho e agosto');
    expect(juntarComE(['a', 'b', 'c'])).toBe('a, b e c');
  });

  it('o índice do mês atravessa o ano', () => {
    expect(indiceDoMes('2027-01') - indiceDoMes('2026-12')).toBe(1);
  });
});

describe('analisarNotas', () => {
  it('a faixa vem da nota da plataforma, e não dos acertos', () => {
    // 24 de 48 é 50%, mas a plataforma deu 4,9 (questões de peso diferente).
    const a = analisarNotas(notas([fez(1, '2026-04', [6, 6, 6, 6], 4.9)]));
    expect(a.simulados[0].decimos).toBe(49);
    expect(a.simulados[0].faixa).toBe('intervir');
    expect(a.simulados[0].percentual).toBe(50);
  });

  it('matérias na ordem da prova, com acertos, nota e faixa', () => {
    const [primeiro] = analisarNotas(ANO_TODO).simulados;
    expect(primeiro.materias.map((m) => m.nome)).toEqual(ORDEM);
    expect(primeiro.materias.map((m) => m.acertos)).toEqual([6, 5, 8, 9]);
    expect(primeiro.materias.map((m) => m.faixa)).toEqual(['acompanhar', 'intervir', 'acompanhar', 'desafiar']);
  });

  it('a capa abre no último simulado FEITO, e não no último da lista', () => {
    const a = analisarNotas(
      notas([fez(1, '2026-04', [6, 5, 8, 9]), fez(2, '2026-05', [7, 6, 8, 9]), faltou(3, '2026-06')]),
    );
    expect(a.ultimoFeito?.numero).toBe(2);
    expect(simuladoEscolhido(a, null)?.numero).toBe(2);
    expect(simuladoEscolhido(a, 3)?.numero).toBe(3);
    // Um número que não é do aluno não abre nada estranho.
    expect(simuladoEscolhido(a, 9)?.numero).toBe(2);
  });

  it('quem faltou a todos abre no último, sem destaque', () => {
    const a = analisarNotas(notas([faltou(1, '2026-04'), faltou(2, '2026-05')]));
    expect(a.ultimoFeito).toBeNull();
    expect(simuladoEscolhido(a, null)?.numero).toBe(2);
    expect(a.simulados[1].destaques).toEqual([]);
    expect(resumoDoAno(a)).toBe('Você faltou aos 2 simulados.');
  });

  it('primeiro simulado: ponto de partida e a pílula do ano ou do aluno', () => {
    const doAno = analisarNotas(ANO_TODO).simulados[0];
    expect(doAno.pilula).toEqual({ texto: 'Primeiro simulado do ano', subiu: false });
    expect(doAno.destaques.map((d) => d.tipo)).toEqual(['melhor', 'partida', 'olhar']);

    const novato = analisarNotas(notas([faltou(4, '2026-09'), fez(5, '2026-10', [2, 3, 2, 3])], true));
    expect(novato.simulados[1].pilula?.texto).toBe('Seu primeiro simulado');
  });

  it('a pílula compara com o simulado FEITO anterior, pulando a falta', () => {
    const quinto = analisarNotas(ANO_TODO).simulados[4];
    // 3º: 34 de 48 → 7,1; 5º: 38 de 48 → 7,9.
    expect(quinto.pilula).toEqual({ texto: '+0,8 desde o 3º simulado', subiu: true });
    expect(quinto.destaques[1]).toMatchObject({
      tipo: 'subiu',
      rotulo: 'Mais subiu',
      texto: 'Química, +3 acertos desde junho',
    });
  });

  it('empate junta os nomes', () => {
    const a = analisarNotas(notas([fez(1, '2026-04', [9, 4, 9, 4])]));
    expect(a.simulados[0].destaques[0].texto).toBe('Matemática e Química, 9 de 12');
    expect(a.simulados[0].destaques[2].texto).toBe('Física e Inglês, 4 de 12');
  });

  it('sem subida, o destaque não diz "Mais subiu"', () => {
    const caiu = analisarNotas(notas([fez(1, '2026-04', [8, 8, 8, 8]), fez(2, '2026-05', [7, 6, 7, 5])]));
    expect(caiu.simulados[1].destaques[1]).toMatchObject({
      rotulo: 'Caiu menos',
      texto: 'Matemática e Química, −1 acerto desde abril',
    });
    expect(caiu.simulados[1].pilula?.subiu).toBe(false);

    const igual = analisarNotas(notas([fez(1, '2026-04', [8, 8, 8, 8]), fez(2, '2026-05', [8, 6, 7, 5])]));
    expect(igual.simulados[1].destaques[1]).toMatchObject({
      rotulo: 'Manteve',
      texto: 'Matemática, os mesmos acertos de abril',
    });
  });

  it('variação no ano: do primeiro ao último feito, geral e por matéria', () => {
    const v = analisarNotas(ANO_TODO).variacaoNoAno;
    expect(v?.map((x) => [x.curto, x.decimos])).toEqual([
      ['Geral', 79 - 58],
      ['Mat.', 75 - 50],
      ['Fís.', 67 - 42],
      ['Quí.', 83 - 67],
      ['Ing.', 92 - 75],
    ]);
    expect(analisarNotas(notas([fez(1, '2026-04', [6, 5, 8, 9])])).variacaoNoAno).toBeNull();
  });
});

describe('falta e mês sem simulado', () => {
  it('os meses sem simulado da escola entram só dentro do período do aluno', () => {
    const a = analisarNotas(ANO_TODO);
    expect(a.lacunas.map((t) => t.map((m) => m.mes))).toEqual([[indiceDoMes('2026-07'), indiceDoMes('2026-08')]]);
    expect(descreverLacuna(a.lacunas[0])).toEqual({
      rotulo: 'Julho e agosto',
      texto: 'não teve simulado (férias em julho)',
    });

    // Quem entrou em setembro não "viu" julho nem agosto.
    const novato = analisarNotas(notas([faltou(4, '2026-09'), fez(5, '2026-10', [2, 3, 2, 3])], true));
    expect(novato.lacunas).toEqual([]);
  });

  it('o resumo separa falta de mês sem simulado', () => {
    expect(resumoDoAno(analisarNotas(ANO_TODO))).toBe(
      'Você fez 4 dos 5 simulados e faltou a 1. Em julho e agosto não teve simulado.',
    );
    const novato = analisarNotas(notas([faltou(4, '2026-09'), fez(5, '2026-10', [2, 3, 2, 3])], true));
    expect(resumoDoAno(novato)).toBe('Você fez 1 dos 2 simulados desde que entrou e faltou a 1.');
    const todos = analisarNotas(notas([fez(1, '2026-04', [6, 5, 8, 9]), fez(2, '2026-05', [7, 6, 8, 9])]));
    expect(resumoDoAno(todos)).toBe('Você fez os 2 simulados.');
  });

  it('lacuna sem motivo diz só que não teve', () => {
    expect(descreverLacuna([{ mes: indiceDoMes('2026-08'), motivo: null }])).toEqual({
      rotulo: 'Agosto',
      texto: 'não teve simulado',
    });
  });
});
