// A regra da aba Aulas (docs/47 §12): fuso da escola, grade do mês, teclas, o
// que o mês vazio diz e o percentual da presença. Dados inventados.

import { describe, expect, it } from 'vitest';

import type { AulaAoVivo } from '../tipos/aulasAoVivo';
import {
  aulasPorDia,
  chaveDoMes,
  corDaMateria,
  dataLonga,
  diaCurto,
  diaDaEscola,
  diaPelaTecla,
  gradeDoMes,
  horaDaEscola,
  horarioDaAula,
  mensagemDoMes,
  nomeDaAula,
  notaDaSituacao,
  percentual,
  rotuloFalado,
  tituloDoMes,
} from './aulasAoVivo';

function aula(remendo: Partial<AulaAoVivo> = {}): AulaAoVivo {
  return {
    id: 'a1',
    titulo: 'Aula de teste',
    materia: 'Matemática',
    tipo: 'aula',
    iniciadaEm: '2026-11-18T20:30:00+00:00',
    encerradaEm: '2026-11-18T22:00:00+00:00',
    entrou: true,
    situacao: remendo.entrou === false ? 'nao_assistiu' : 'ao_vivo',
    gravacao: null,
    ...remendo,
  };
}

describe('fuso da escola', () => {
  it('põe no dia de Fortaleza a aula que já é amanhã em UTC', () => {
    // 21h30 de terça em Fortaleza é 00h30 de quarta em UTC.
    expect(diaDaEscola('2026-11-18T00:30:00+00:00')).toBe('2026-11-17');
    expect(horaDaEscola('2026-11-18T00:30:00+00:00')).toBe('21h30');
  });

  it('escreve a hora como o desenho: sem zero à esquerda, com os minutos', () => {
    expect(horaDaEscola('2026-11-18T12:05:00+00:00')).toBe('9h05');
    expect(horarioDaAula(aula())).toBe('17h30 às 19h00');
    expect(horarioDaAula(aula({ encerradaEm: null }))).toBe('começou às 17h30');
  });
});

describe('grade do mês', () => {
  it('começa no domingo e deixa vazio o dia de fora do mês', () => {
    // Novembro de 2026 começa num domingo e tem 30 dias: 5 semanas.
    const novembro = gradeDoMes(2026, 10);
    expect(novembro).toHaveLength(5);
    expect(novembro[0][0]).toBe('2026-11-01');
    expect(novembro[4]).toEqual(['2026-11-29', '2026-11-30', null, null, null, null, null]);
  });

  it('tem seis semanas quando o mês pede', () => {
    // Agosto de 2026 começa num sábado.
    const agosto = gradeDoMes(2026, 7);
    expect(agosto).toHaveLength(6);
    expect(agosto[0]).toEqual([null, null, null, null, null, null, '2026-08-01']);
  });

  it('dá nome ao mês e ao dia', () => {
    expect(tituloDoMes(2026, 10)).toBe('Novembro 2026');
    expect(dataLonga('2026-11-18')).toBe('Quarta, 18 de novembro');
  });
});

describe('teclado na grade', () => {
  it('setas andam um dia ou uma semana, atravessando o mês', () => {
    expect(diaPelaTecla('2026-11-30', 'ArrowRight')).toBe('2026-12-01');
    expect(diaPelaTecla('2026-11-03', 'ArrowUp')).toBe('2026-10-27');
  });

  it('Home e End vão ao domingo e ao sábado da semana', () => {
    expect(diaPelaTecla('2026-11-18', 'Home')).toBe('2026-11-15');
    expect(diaPelaTecla('2026-11-18', 'End')).toBe('2026-11-21');
  });

  it('PageUp e PageDown trocam de mês sem pular para o mês seguinte no dia 31', () => {
    expect(diaPelaTecla('2026-10-31', 'PageDown')).toBe('2026-11-30');
    expect(diaPelaTecla('2026-01-15', 'PageUp')).toBe('2025-12-15');
  });

  it('ignora tecla que a grade não usa', () => {
    expect(diaPelaTecla('2026-11-18', 'a')).toBeNull();
  });
});

describe('textos da aula', () => {
  it('nomeia pela matéria, e pelo tipo quando o título não diz a matéria', () => {
    expect(nomeDaAula(aula())).toBe('Matemática');
    expect(nomeDaAula(aula({ materia: null, tipo: 'resolucao_de_simulado' }))).toBe('Resolução de simulado');
  });

  it('dá à matéria que o desenho não previu a cor neutra', () => {
    expect(corDaMateria('Química')).toBe('quimica');
    expect(corDaMateria(null)).toBe('outra');
    expect(corDaMateria('Biologia')).toBe('outra');
  });

  it('o leitor de tela ouve dia, matéria, tipo, hora e presença', () => {
    expect(rotuloFalado(aula({ tipo: 'tira_duvidas', entrou: false }))).toBe(
      'Quarta, 18 de novembro, Matemática, tira-dúvidas, 17h30, você não entrou',
    );
    expect(rotuloFalado(aula({ entrou: false, situacao: 'gravacao' }))).toBe(
      'Quarta, 18 de novembro, Matemática, 17h30, viu a gravação',
    );
  });
});

describe('a nota da situação (docs/50)', () => {
  const gravacao = { duracaoSegundos: 5400, segundosAssistidos: 0, ultimaPosicaoSegundos: 0, assistidaEm: null };

  it('a gravação que contou diz o dia, no fuso da escola', () => {
    // 01h de 3/12 em UTC ainda é 2/12 em Fortaleza.
    const vista = aula({
      entrou: false,
      situacao: 'gravacao',
      gravacao: { ...gravacao, segundosAssistidos: 4400, assistidaEm: '2026-12-03T01:00:00+00:00' },
    });
    expect(notaDaSituacao(vista)).toBe('Contou na sua presença em 02/12, no mês da aula.');
    expect(diaCurto('2026-12-03T01:00:00+00:00')).toBe('02/12');
  });

  it('quem não entrou e tem gravação ouve que ela conta, sem cobrança', () => {
    expect(notaDaSituacao(aula({ entrou: false, gravacao }))).toBe(
      'Assistindo à gravação aqui, a aula conta na sua presença.',
    );
    expect(notaDaSituacao(aula({ entrou: false }))).toBeNull();
    expect(notaDaSituacao(aula({ entrou: true, gravacao }))).toBeNull();
  });

  it('sem a duração medida, não promete que conta', () => {
    const semDuracao = { ...gravacao, duracaoSegundos: null };
    expect(notaDaSituacao(aula({ entrou: false, gravacao: semDuracao }))).toBeNull();
  });

  it('o tira-dúvidas continua dizendo que não conta', () => {
    expect(notaDaSituacao(aula({ tipo: 'tira_duvidas', entrou: false, gravacao }))).toBe(
      'Tira-dúvidas é opcional e não entra na conta da sua presença.',
    );
  });
});

describe('o mês sem aula', () => {
  const aulas = [
    aula({ id: 'a', iniciadaEm: '2026-08-10T20:30:00+00:00' }),
    aula({ id: 'b', iniciadaEm: '2026-11-27T20:30:00+00:00' }),
  ];

  it('agrupa pelo dia da escola', () => {
    expect([...aulasPorDia(aulas).keys()]).toEqual(['2026-08-10', '2026-11-27']);
  });

  it('mês com aula não tem mensagem', () => {
    expect(mensagemDoMes(aulas, 2026, 10)).toBeNull();
  });

  it('depois da última aula, aponta para ela', () => {
    expect(mensagemDoMes(aulas, 2026, 11)).toEqual({
      titulo: 'Nenhuma aula em dezembro',
      texto: 'A última aula foi em 27 de novembro.',
      irPara: { dia: '2026-11-27', rotulo: 'Ver novembro' },
    });
  });

  it('antes da primeira aula, aponta para a primeira', () => {
    expect(mensagemDoMes(aulas, 2026, 6)?.irPara).toEqual({ dia: '2026-08-10', rotulo: 'Ver agosto' });
  });

  it('entre duas aulas, aponta para a de antes', () => {
    expect(mensagemDoMes(aulas, 2026, 9)?.irPara?.dia).toBe('2026-08-10');
  });

  it('sem aula nenhuma, diz isso e não oferece atalho', () => {
    const mensagem = mensagemDoMes([], 2026, 11);
    expect(mensagem?.titulo).toBe('Você ainda não tem aulas aqui');
    expect(mensagem?.irPara).toBeUndefined();
  });
});

describe('presença do mês', () => {
  it('a chave do mês é a da conta por mês do servidor', () => {
    expect(chaveDoMes(2026, 10)).toBe('2026-11');
    expect(chaveDoMes(2026, 0)).toBe('2026-01');
    // O mês que passa de dezembro, como `trocarMes` gera, vira janeiro.
    expect(chaveDoMes(2026, 12)).toBe('2027-01');
  });

  it('arredonda ao inteiro', () => {
    expect(percentual(44, 161)).toBe(27);
    expect(percentual(18, 60)).toBe(30);
    expect(percentual(60, 60)).toBe(100);
    expect(percentual(0, 5)).toBe(0);
  });

  it('não diz 100% para quem faltou nem 0% para quem entrou', () => {
    expect(percentual(199, 200)).toBe(99);
    expect(percentual(1, 300)).toBe(1);
  });

  it('sem aula, é zero e não divide por zero', () => {
    expect(percentual(0, 0)).toBe(0);
  });
});
