import { describe, expect, it } from 'vitest';

import {
  destinoDepoisDaEscolha,
  ehRespostaDeEscolha,
  escolhaDaResposta,
  escolhaDoFragmento,
  fraseDosLados,
} from './escolhaDeLado';

describe('ehRespostaDeEscolha', () => {
  it('reconhece a ficha pela chave `escolha`', () => {
    expect(ehRespostaDeEscolha({ escolha: 'jwt', lados: ['coordenador', 'coordenador_sas'], nome: 'Leo' }))
      .toBe(true);
  });

  it('a sessão comum não é escolha', () => {
    expect(ehRespostaDeEscolha({ access_token: 'jwt', tipo: 'coordenador' })).toBe(false);
  });
});

describe('escolhaDaResposta', () => {
  it('guarda a ficha, os lados, o nome e o próximo interno', () => {
    expect(
      escolhaDaResposta(
        { escolha: 'jwt', lados: ['coordenador', 'coordenador_sas'], nome: 'Leonardo Bruno' },
        '/alunos/A023?aba=provas',
      ),
    ).toEqual({
      escolha: 'jwt',
      lados: ['coordenador', 'coordenador_sas'],
      nome: 'Leonardo Bruno',
      proximo: '/alunos/A023?aba=provas',
    });
  });

  it('descarta lado desconhecido — e, sobrando um só, não há o que escolher', () => {
    // Um servidor mais novo que o front pode oferecer um lado que esta versão
    // não sabe abrir; um botão só seria uma porta a mais sem motivo.
    expect(escolhaDaResposta({ escolha: 'jwt', lados: ['coordenador', 'cantina'], nome: '' }, null))
      .toBeNull();
    expect(
      escolhaDaResposta({ escolha: 'jwt', lados: ['coordenador', 'cantina', 'coordenador_sas'], nome: '' }, null)
        ?.lados,
    ).toEqual(['coordenador', 'coordenador_sas']);
  });

  it('recusa próximo externo', () => {
    expect(
      escolhaDaResposta({ escolha: 'jwt', lados: ['coordenador', 'coordenador_sas'], nome: '' }, '//sas-falso.com')
        ?.proximo,
    ).toBeNull();
  });

  it('ficha vazia não é escolha', () => {
    expect(escolhaDaResposta({ escolha: '', lados: ['coordenador', 'coordenador_sas'], nome: '' }, null))
      .toBeNull();
  });
});

describe('escolhaDoFragmento', () => {
  it('lê a ficha que o callback do Canvas mandou', () => {
    const hash = `#${new URLSearchParams({
      escolha: 'jwt.da.ficha',
      lados: 'aluno_sas,coordenador_sas',
      nome: 'Ana Souza',
      proximo: '/',
    })}`;
    expect(escolhaDoFragmento(hash)).toEqual({
      escolha: 'jwt.da.ficha',
      lados: ['aluno_sas', 'coordenador_sas'],
      nome: 'Ana Souza',
      proximo: '/',
    });
  });

  it('o fragmento de sessão comum (token) não é escolha', () => {
    expect(escolhaDoFragmento('#token=jwt&tipo=aluno&proximo=%2F')).toBeNull();
    expect(escolhaDoFragmento('')).toBeNull();
  });

  it('sem `lados`, não há o que escolher', () => {
    expect(escolhaDoFragmento('#escolha=jwt')).toBeNull();
  });
});

describe('destinoDepoisDaEscolha', () => {
  it('o próximo vale só para a coordenação do Ari de Sá', () => {
    // Um link do Ari de Sá aberto no casco SAS cairia num endereço que lá não
    // existe; o aluno nunca chega por link da coordenação.
    expect(destinoDepoisDaEscolha('coordenador', '/alunos/A023')).toBe('/alunos/A023');
    expect(destinoDepoisDaEscolha('coordenador_sas', '/alunos/A023')).toBe('/');
    expect(destinoDepoisDaEscolha('aluno_sas', '/alunos/A023')).toBe('/');
  });

  it('sem próximo, a raiz', () => {
    expect(destinoDepoisDaEscolha('coordenador', null)).toBe('/');
  });
});

describe('fraseDosLados', () => {
  it('pela senha: as duas coordenações', () => {
    expect(fraseDosLados(['coordenador', 'coordenador_sas'])).toBe(
      'Sua conta abre a coordenação do Ari de Sá e a coordenação SAS. Para trocar depois, saia e entre de novo.',
    );
  });

  it('pelo Canvas: a área do aluno e a coordenação SAS — e não "do Ari de Sá"', () => {
    expect(fraseDosLados(['aluno_sas', 'coordenador_sas'])).toBe(
      'Sua conta abre a área do aluno e a coordenação SAS. Para trocar depois, saia e entre de novo.',
    );
  });

  it('três lados viram lista', () => {
    expect(fraseDosLados(['coordenador', 'coordenador_sas', 'aluno'])).toContain(
      'a coordenação do Ari de Sá, a coordenação SAS e a área do aluno',
    );
  });
});
