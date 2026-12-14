import { describe, expect, it } from 'vitest';
import {
  agruparPorMateria, chaveDoTopico, dataDeAprovacao, fraseDeOndeCai, numeroDoCaderno, ondeCai,
  partesDoTopico, questaoTemTopico, resumoDoAcervo,
} from './simuladosProduzidos';
import type { SimuladoProduzido } from '../tipos/simuladosProduzidos';

function sim(materia: string, numero: number, ...questoes: string[][]): SimuladoProduzido {
  return {
    id: `${materia}-${numero}`,
    identificador: `ita-2fase-x-${numero}`,
    vestibular: 'ITA',
    fase: 2,
    materia,
    numero,
    nivel: 'padrao',
    baseEstatistica: 'ITA 2025',
    aprovadoEm: '2026-10-07',
    questoes: questoes.map((topicos, i) => ({ numero: i + 1, topicos })),
    links: { prova: 'p', resolucao: 'r', fonteLatex: 'z' },
  };
}

const ACERVO = [
  sim('Matemática', 2, ['Polinômios', 'Números Complexos']),
  sim('Matemática', 1, ['Geometria Plana']),
  sim('Física', 15, ['Física Quântica (Bohr)'], ['Magnetismo']),
  sim('Física', 14, ['Magnetismo', 'Física Quântica (corpo negro)'], ['Quântica']),
  sim('Física', 8, ['Estática']),
];

describe('resumoDoAcervo', () => {
  it('conta por matéria, na ordem da lista', () => {
    expect(resumoDoAcervo(ACERVO)).toBe('5 simulados · 2 de Matemática, 3 de Física');
  });

  it('com uma matéria só, não repete o total', () => {
    expect(resumoDoAcervo([sim('Física', 8, ['Estática'])])).toBe('1 simulado de Física');
  });

  it('vazio ou ainda sem dado é nulo, e não "0 simulados"', () => {
    expect(resumoDoAcervo([])).toBeNull();
    expect(resumoDoAcervo(undefined)).toBeNull();
  });
});

describe('agruparPorMateria', () => {
  it('não reordena nem as matérias nem os simulados', () => {
    const grupos = agruparPorMateria(ACERVO);
    expect(grupos.map((g) => g.materia)).toEqual(['Matemática', 'Física']);
    expect(grupos[1].simulados.map((s) => s.numero)).toEqual([15, 14, 8]);
  });
});

describe('o tópico', () => {
  it('separa o assunto entre parênteses', () => {
    expect(partesDoTopico('Física Quântica (corpo negro)')).toEqual({
      principal: 'Física Quântica', detalhe: 'corpo negro',
    });
    expect(partesDoTopico('Magnetismo')).toEqual({ principal: 'Magnetismo', detalhe: null });
  });

  it('a chave junta as variantes do mesmo tópico', () => {
    expect(chaveDoTopico('Física Quântica (Bohr)')).toBe(chaveDoTopico('Física Quântica (de Broglie)'));
  });

  it('não corrige a grafia do registro: "Quântica" não é "Física Quântica"', () => {
    expect(chaveDoTopico('Quântica')).not.toBe(chaveDoTopico('Física Quântica'));
  });

  it('sem destaque, nenhuma questão tem o tópico', () => {
    expect(questaoTemTopico(['Magnetismo'], null)).toBe(false);
    expect(questaoTemTopico(['Magnetismo', 'Estática'], 'Estática')).toBe(true);
  });
});

describe('ondeCai', () => {
  it('conta questões e simulados, com as variantes juntas', () => {
    const fisicaQuantica = ondeCai(ACERVO, 'Física Quântica');
    expect(fisicaQuantica).toEqual({ questoes: 2, simulados: 2 });
    expect(fraseDeOndeCai(fisicaQuantica)).toBe('2 questões em 2 simulados');
  });

  it('no singular quando é um', () => {
    expect(fraseDeOndeCai(ondeCai(ACERVO, 'Estática'))).toBe('1 questão em 1 simulado');
  });
});

describe('formatação', () => {
  it('o número tem dois dígitos, como a pasta', () => {
    expect(numeroDoCaderno(8)).toBe('08');
    expect(numeroDoCaderno(15)).toBe('15');
  });

  it('a data é lida da string, sem fuso', () => {
    expect(dataDeAprovacao('2026-10-07')).toBe('07/10/2026');
  });
});
