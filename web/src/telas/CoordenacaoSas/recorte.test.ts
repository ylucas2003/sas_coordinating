import { describe, expect, it } from 'vitest';

import { recorteDaEscola } from '../ObservadorSas/recorteDaEscola';
import { recorteDaTurma } from './recorte';

// O que muda entre a coordenação SAS e o observador mora no recorte
// (docs/47 §15): se ele erra, as seis telas erram juntas.

const Nada = () => null;
const ESCOLA = { id: 'e-1', nome: 'Escola Um', alunos: 3 };
const ALUNO = { id: 'a-1', nome: 'Zeca', presencas: '10', escola: 'Escola Um', turma: 2 };

describe('o recorte da coordenação SAS: a turma', () => {
  const r = recorteDaTurma(1, null, Nada);

  it('compara com as duas turmas e tem a escola como dimensão', () => {
    expect(r.referencia).toBe('duas-turmas');
    expect(r.dimensao.rotulo).toBe('Escola');
    expect(r.dimensao.valor(ALUNO)).toBe('Escola Um');
    expect(r.dimensao.valor({ ...ALUNO, escola: null })).toBeNull();
  });

  it('mantém os endereços da turma e a chave das consultas da coordenação', () => {
    expect(r.caminho('aulas')).toBe('/turma-1/aulas');
    expect(r.caminhoDaFicha('a-1')).toBe('/turma-1/alunos/a-1');
    expect(r.consultas.frequencia.chave).toEqual(['coordenacao-sas', 'frequencia', 1]);
  });
});

describe('o recorte do observador: os alunos dele numa escola', () => {
  const r = recorteDaEscola(ESCOLA, 'a-1', Nada);

  it('compara com o programa e tem a turma como dimensão', () => {
    expect(r.referencia).toBe('programa');
    expect(r.dimensao.rotulo).toBe('Turma');
    expect(r.dimensao.valor(ALUNO)).toBe('Turma 2');
  });

  it('lê pelas rotas do observador, com a escola, e nunca pelas da coordenação', () => {
    expect(r.caminho('painel')).toBe('/escola/e-1/painel');
    expect(r.consultas.frequencia.chave).toEqual(['observador-sas', 'frequencia', 'e-1']);
    expect(r.consultas.simulados.chave).toEqual(['observador-sas', 'simulados', 'e-1']);
    expect(r.item).toBe('a-1');
  });

  it('não chama os alunos dele de turma', () => {
    for (const frase of Object.values(r.frases)) expect(frase.toLowerCase()).not.toContain('turma');
  });
});
