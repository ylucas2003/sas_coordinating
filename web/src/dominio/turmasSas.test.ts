import { describe, expect, it } from 'vitest';

import { caminhoAoTrocarDeTurma, caminhoNaTurma, lerCaminhoDaTurma } from './turmasSas';

describe('endereços das turmas da coordenação SAS', () => {
  it('lê turma e aba do endereço', () => {
    expect(lerCaminhoDaTurma('/turma-2/provas')).toEqual({ turma: 2, destino: 'provas' });
    expect(lerCaminhoDaTurma('/turma-1')).toEqual({ turma: 1, destino: null });
  });

  it('fora das turmas não é turma nenhuma', () => {
    // O endereço do Ari de Sá não pode ser lido como turma do SAS.
    expect(lerCaminhoDaTurma('/1ano/alunos')).toBeNull();
    expect(lerCaminhoDaTurma('/banco')).toBeNull();
    expect(lerCaminhoDaTurma('/turma-3/alunos')).toBeNull();
    expect(lerCaminhoDaTurma('/turma-1/ficha')).toBeNull();
  });

  it('trocar de turma mantém a aba', () => {
    expect(caminhoAoTrocarDeTurma('/turma-1/provas', 2)).toBe('/turma-2/provas');
    expect(caminhoAoTrocarDeTurma('/banco', 2)).toBe(caminhoNaTurma(2, 'alunos'));
  });
});
