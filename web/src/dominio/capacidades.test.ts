// O catálogo de capacidades (docs/47 §9).
//
// A cópia do backend é conferida contra esta por `api/tests/test_capacidades.py`;
// aqui se prova o que só o front decide: a tradução do tipo de sessão (inclusive
// o `administrador`, que só existe deste lado) e o fail-closed.

import { describe, expect, it } from 'vitest';

import { CAPACIDADES, populacaoDoTipo, temCapacidade } from './capacidades';
import type { Capacidade } from './capacidades';

describe('temCapacidade', () => {
  // Estudar é de 01/12; Aulas, de 08/12; Notas, de 09/12 (docs/47 §1). Mudar a
  // lista é decisão de produto, e este teste obriga a decisão a passar pelo doc.
  it('o aluno SAS tem as abas Estudar, Aulas e Notas', () => {
    const doAlunoSas = (Object.keys(CAPACIDADES) as Capacidade[]).filter((c) =>
      temCapacidade('aluno_sas', c),
    );
    expect(doAlunoSas.sort()).toEqual(['aluno.aulas', 'aluno.estudar', 'aluno.notas']);
  });

  it('o aluno do Ari de Sá tem todas as capacidades do aluno, menos Aulas e Notas', () => {
    // A aula ao vivo no Canvas é do SAS; o aluno do Ari de Sá tem aula presencial.
    // As notas dele são a aba Provas, do Canvas; as do SAS vêm de outra plataforma.
    const soDoSas: Capacidade[] = ['aluno.aulas', 'aluno.notas'];
    for (const c of Object.keys(CAPACIDADES) as Capacidade[]) {
      expect(temCapacidade('aluno', c)).toBe(c.startsWith('aluno.') && !soDoSas.includes(c));
    }
  });

  // Alunos e Banco são de 01/12; entrar como aluno, de 04/12 (docs/49); a
  // frequência (Aulas) e os simulados (Notas) da turma, de 10/12 (docs/47 §14);
  // entrar como observador, de 11/12 (docs/47 §15.11).
  // Mudar a lista é decisão de produto, e este teste obriga a decisão a passar
  // pelo doc.
  it('o coordenador SAS tem Alunos, Aulas, Banco, entrar como aluno ou observador e Notas, e mais nada', () => {
    const doCoordenadorSas = (Object.keys(CAPACIDADES) as Capacidade[]).filter((c) =>
      temCapacidade('coordenador_sas', c),
    );
    expect(doCoordenadorSas.sort()).toEqual([
      'coordenacao.alunos',
      'coordenacao.aulas',
      'coordenacao.banco',
      'coordenacao.entrar_como_aluno',
      'coordenacao.entrar_como_observador',
      'coordenacao.notas',
    ]);
  });

  it('a frequência e os simulados da turma são só da coordenação SAS', () => {
    for (const tipo of ['coordenador', 'administrador', 'aluno', 'aluno_sas'] as const) {
      expect(temCapacidade(tipo, 'coordenacao.aulas')).toBe(false);
      expect(temCapacidade(tipo, 'coordenacao.notas')).toBe(false);
    }
  });

  it('administrador é coordenação do Ari de Sá — só o front o separa do coordenador', () => {
    expect(populacaoDoTipo('administrador')).toBe('ari_de_sa');
    expect(temCapacidade('administrador', 'coordenacao.painel')).toBe(true);
  });

  it('capacidade de um lado nunca vale para o outro', () => {
    expect(temCapacidade('coordenador', 'aluno.estudar')).toBe(false);
    expect(temCapacidade('aluno', 'coordenacao.banco')).toBe(false);
  });

  it('cantina e sessão sem tipo não têm capacidade nenhuma', () => {
    for (const c of Object.keys(CAPACIDADES) as Capacidade[]) {
      expect(temCapacidade('cantina', c)).toBe(false);
      expect(temCapacidade(null, c)).toBe(false);
    }
  });
});
