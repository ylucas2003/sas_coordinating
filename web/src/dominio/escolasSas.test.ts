import { describe, expect, it } from 'vitest';

import {
  caminhoAoTrocarDeEscola,
  caminhoDaFichaNaEscola,
  caminhoDoSimuladoNaEscola,
  caminhoNaEscola,
  lerCaminhoDaEscola,
} from './escolasSas';

const E = '11111111-1111-1111-1111-111111111111';

describe('endereços das escolas do observador SAS', () => {
  it('lê escola e aba do endereço', () => {
    expect(lerCaminhoDaEscola(`/escola/${E}/aulas`)).toEqual({ escola: E, destino: 'aulas', item: null });
    expect(lerCaminhoDaEscola(`/escola/${E}`)).toEqual({ escola: E, destino: null, item: null });
  });

  it('lê a ficha do aluno e o simulado', () => {
    expect(lerCaminhoDaEscola(caminhoDaFichaNaEscola(E, 'a-1'))).toEqual({ escola: E, destino: 'alunos', item: 'a-1' });
    expect(lerCaminhoDaEscola(caminhoDoSimuladoNaEscola(E, 3))).toEqual({ escola: E, destino: 'provas', item: '3' });
  });

  it('fora das escolas, ou numa aba que não existe, não é escola nenhuma', () => {
    // O endereço da coordenação SAS não pode ser lido como escola.
    expect(lerCaminhoDaEscola('/turma-1/alunos')).toBeNull();
    expect(lerCaminhoDaEscola('/banco')).toBeNull();
    expect(lerCaminhoDaEscola(`/escola/${E}/administracao`)).toBeNull();
    expect(lerCaminhoDaEscola(`/escola/${E}/painel/x`)).toBeNull();
    expect(lerCaminhoDaEscola('/escola/%E0/painel')).toBeNull();
  });

  it('trocar de escola mantém a aba e o simulado, e larga o aluno', () => {
    const outra = '22222222-2222-2222-2222-222222222222';
    expect(caminhoAoTrocarDeEscola(caminhoNaEscola(E, 'provas'), outra)).toBe(caminhoNaEscola(outra, 'provas'));
    expect(caminhoAoTrocarDeEscola(caminhoDoSimuladoNaEscola(E, 4), outra)).toBe(caminhoDoSimuladoNaEscola(outra, 4));
    expect(caminhoAoTrocarDeEscola(caminhoDaFichaNaEscola(E, 'a-1'), outra)).toBe(caminhoNaEscola(outra, 'alunos'));
    expect(caminhoAoTrocarDeEscola('/turma-1/painel', outra)).toBe(caminhoNaEscola(outra, 'painel'));
  });
});
