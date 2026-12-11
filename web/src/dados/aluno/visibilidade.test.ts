// Nada de mock para o aluno SAS (docs/47 §4).
//
// A visibilidade lê o tipo da sessão do `sessionStorage`, que em node não existe:
// o preparo empresta um, como `servicos/http.test.ts`.

import { afterEach, describe, expect, it, vi } from 'vitest';

import { fontesPorEstado } from './registro';
import { fonteVisivel, origemDoTreinoPermitida } from './visibilidade';

function comSessao(tipo: string) {
  vi.stubGlobal('sessionStorage', {
    getItem: (chave: string) => (chave === 'sas_tipo' ? tipo : null),
    setItem: () => undefined,
    removeItem: () => undefined,
  });
}

afterEach(() => {
  vi.unstubAllGlobals();
});

describe('fonteVisivel', () => {
  it('o aluno SAS não vê nenhuma fonte mock nem sem-rota', () => {
    comSessao('aluno_sas');
    for (const f of [...fontesPorEstado('mock'), ...fontesPorEstado('sem-rota')]) {
      expect(fonteVisivel(f.chave), f.chave).toBe(false);
    }
    for (const f of fontesPorEstado('real')) {
      expect(fonteVisivel(f.chave), f.chave).toBe(true);
    }
  });

  it('o aluno do Ari de Sá continua vendo tudo, com a tarja', () => {
    comSessao('aluno');
    expect(fonteVisivel('xp')).toBe(true);
    expect(fonteVisivel('meusErros')).toBe(true);
  });

  it('fonte que não está no inventário não aparece para o aluno SAS', () => {
    comSessao('aluno_sas');
    expect(fonteVisivel('fonteQueAindaNaoExiste')).toBe(false);
  });
});

describe('origemDoTreinoPermitida', () => {
  it('o aluno SAS não treina por origem nenhuma: o banco do aluno saiu dele em 11/12', () => {
    comSessao('aluno_sas');
    expect(origemDoTreinoPermitida('lista')).toBe(false);
    expect(origemDoTreinoPermitida('prioridade')).toBe(false);
    expect(origemDoTreinoPermitida('erros')).toBe(false);
    expect(origemDoTreinoPermitida('assunto')).toBe(false);
    expect(origemDoTreinoPermitida('inventada')).toBe(false);
  });

  it('para o aluno do Ari de Sá nada muda', () => {
    comSessao('aluno');
    for (const origem of ['lista', 'prioridade', 'erros', 'assunto']) {
      expect(origemDoTreinoPermitida(origem), origem).toBe(true);
    }
  });
});
