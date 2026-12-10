import { describe, expect, it } from 'vitest';

import type { ResultadoDoAlunoSas, SimuladosDaTurmaSas } from '../tipos/coordenacaoSas';
import { dataDoSimulado, notasDoAluno, resultadosDoAluno, resumirSimulados, rotuloDoSimulado } from './simuladosSas';

// Dados inventados.
function fez(numero: number, nota: number, acertos: [number, number, number, number]): ResultadoDoAlunoSas {
  const nomes = ['Matemática', 'Física', 'Química', 'Inglês'];
  return {
    numero,
    situacao: 'fez',
    nota,
    materias: acertos.map((a, i) => ({ materia: nomes[i], acertos: a, questoes: 12, nota: (a / 12) * 10 })),
  };
}

const faltou = (numero: number): ResultadoDoAlunoSas => ({ numero, situacao: 'faltou', nota: null, materias: [] });

const DADO: SimuladosDaTurmaSas = {
  simulados: [
    { numero: 1, ano: 2026, aplicadoDe: '2026-04-02', aplicadoAte: '2026-04-04', questoes: 48, mediaDasDuasTurmas: 5.25 },
    { numero: 2, ano: 2026, aplicadoDe: '2026-05-07', aplicadoAte: '2026-05-07', questoes: 48, mediaDasDuasTurmas: null },
  ],
  alunos: [
    { id: 'a', resultados: [fez(1, 6.0, [8, 7, 6, 8])] },
    { id: 'b', resultados: [fez(1, 4.5, [4, 5, 6, 7]), faltou(2)] },
    // Entrou no programa depois do 1º: não estava listado nele.
    { id: 'c', resultados: [faltou(2)] },
    { id: 'd', resultados: [faltou(1)] },
  ],
};

describe('o resumo dos simulados na turma', () => {
  const [primeiro, segundo] = resumirSimulados(DADO);

  it('a participação é sobre quem estava listado', () => {
    expect(primeiro).toMatchObject({ listados: 3, fizeram: 2, faltaram: 1 });
    expect(segundo).toMatchObject({ listados: 2, fizeram: 0, faltaram: 2 });
  });

  it('média, maior e menor em décimos, e a média das duas turmas', () => {
    // (60 + 45) / 2 = 52,5 → 53: arredondado uma vez só, no fim.
    expect(primeiro).toMatchObject({ media: 53, maior: 60, menor: 45, mediaDasDuasTurmas: 53 });
    expect(segundo).toMatchObject({ media: null, maior: null, menor: null, mediaDasDuasTurmas: null });
  });

  it('acertos médios por matéria, na ordem da prova', () => {
    expect(primeiro.materias.map((m) => [m.materia, m.acertosMedios])).toEqual([
      ['Matemática', 6],
      ['Física', 6],
      ['Química', 6],
      ['Inglês', 7.5],
    ]);
    expect(segundo.materias).toEqual([]);
  });
});

describe('as notas de um aluno', () => {
  it('feitos, média e o último que fez', () => {
    const r = [...resultadosDoAluno(DADO, 'b').values()];
    expect(notasDoAluno(r)).toEqual({
      feitos: 1,
      listados: 2,
      media: 45,
      ultimo: { numero: 1, nota: 45 },
      recomendacao: 'intervir',
    });
    expect(notasDoAluno([])).toEqual({ feitos: 0, listados: 0, media: null, ultimo: null, recomendacao: null });
  });

  it('a recomendação é a faixa da nota do último simulado que fez (docs/47 §14.6)', () => {
    // Fez o 1º (8,0) e o 2º (5,0), faltou ao 3º: vale o 2º, mesmo fora de ordem na resposta.
    const r = [faltou(3), fez(2, 5.0, [6, 6, 6, 6]), fez(1, 8.0, [10, 10, 9, 9])];
    expect(notasDoAluno(r)).toMatchObject({ ultimo: { numero: 2, nota: 50 }, recomendacao: 'acompanhar' });
    // Nas bordas da régua da aba Notas: 7,0 é Desafiar, 4,9 é Intervir.
    expect(notasDoAluno([fez(1, 7.0, [8, 8, 8, 8])]).recomendacao).toBe('desafiar');
    expect(notasDoAluno([fez(1, 4.9, [6, 6, 6, 5])]).recomendacao).toBe('intervir');
    // Só faltou: sem recomendação.
    expect(notasDoAluno([faltou(1), faltou(2)]).recomendacao).toBeNull();
  });

  it('aluno sem linha num simulado não estava listado', () => {
    expect(resultadosDoAluno(DADO, 'c').has(1)).toBe(false);
    expect(resultadosDoAluno(DADO, 'ninguém').size).toBe(0);
  });
});

describe('os textos', () => {
  it('rótulo e data da aplicação', () => {
    expect(rotuloDoSimulado({ numero: 5, aplicadoDe: '2026-10-29' })).toBe('5º out');
    expect(dataDoSimulado({ aplicadoDe: '2026-05-07', aplicadoAte: '2026-05-07' })).toBe('07/05/2026');
    expect(dataDoSimulado({ aplicadoDe: '2026-04-02', aplicadoAte: '2026-04-04' })).toBe('02 a 04/04/2026');
    expect(dataDoSimulado({ aplicadoDe: '2026-04-30', aplicadoAte: '2026-05-02' })).toBe('30/04 a 02/05/2026');
  });
});
