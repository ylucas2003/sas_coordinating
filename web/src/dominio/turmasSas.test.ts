import { describe, expect, it } from 'vitest';

import {
  caminhoAoTrocarDeTurma,
  caminhoDaFicha,
  caminhoDoSimulado,
  caminhoNaTurma,
  lerCaminhoDaTurma,
} from './turmasSas';

describe('endereços das turmas da coordenação SAS', () => {
  it('lê turma e aba do endereço', () => {
    expect(lerCaminhoDaTurma('/turma-2/provas')).toEqual({ turma: 2, destino: 'provas', item: null });
    expect(lerCaminhoDaTurma('/turma-1/aulas')).toEqual({ turma: 1, destino: 'aulas', item: null });
    expect(lerCaminhoDaTurma('/turma-1')).toEqual({ turma: 1, destino: null, item: null });
  });

  it('lê a ficha do aluno e o simulado', () => {
    expect(lerCaminhoDaTurma(caminhoDaFicha(1, 'a-1'))).toEqual({ turma: 1, destino: 'alunos', item: 'a-1' });
    expect(lerCaminhoDaTurma(caminhoDoSimulado(2, 5))).toEqual({ turma: 2, destino: 'provas', item: '5' });
  });

  it('fora das turmas não é turma nenhuma', () => {
    // O endereço do Ari de Sá não pode ser lido como turma do SAS.
    expect(lerCaminhoDaTurma('/1ano/alunos')).toBeNull();
    expect(lerCaminhoDaTurma('/banco')).toBeNull();
    expect(lerCaminhoDaTurma('/turma-3/alunos')).toBeNull();
    expect(lerCaminhoDaTurma('/turma-1/ficha')).toBeNull();
    // Só Alunos e Provas têm item debaixo.
    expect(lerCaminhoDaTurma('/turma-1/painel/x')).toBeNull();
  });

  it('trocar de turma mantém a aba e o simulado, e larga o aluno', () => {
    expect(caminhoAoTrocarDeTurma('/turma-1/provas', 2)).toBe('/turma-2/provas');
    expect(caminhoAoTrocarDeTurma('/turma-1/provas/4', 2)).toBe('/turma-2/provas/4');
    expect(caminhoAoTrocarDeTurma(caminhoDaFicha(1, 'a-1'), 2)).toBe('/turma-2/alunos');
    expect(caminhoAoTrocarDeTurma('/banco', 2)).toBe(caminhoNaTurma(2, 'painel'));
  });
});
