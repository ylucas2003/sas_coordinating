import { describe, expect, it } from 'vitest';

import {
  CHAVE_DA_VISUALIZACAO,
  devolverCoordenacao,
  emVisualizacao,
  filtrarAlunos,
  filtrarObservadores,
  guardarCoordenacao,
  turmasDaLista,
} from './visualizacao';
import type { AlunoParaVisualizar, Armazem, ObservadorParaVisualizar } from './visualizacao';

/** Um `sessionStorage` de mentira, na ordem de inserção. */
function armazem(inicial: Record<string, string> = {}): Armazem & { tudo(): Record<string, string> } {
  const mapa = new Map(Object.entries(inicial));
  return {
    get length() { return mapa.size; },
    key: (i) => [...mapa.keys()][i] ?? null,
    getItem: (k) => mapa.get(k) ?? null,
    setItem: (k, v) => { mapa.set(k, v); },
    clear: () => mapa.clear(),
    tudo: () => Object.fromEntries(mapa),
  };
}

const COORDENACAO = {
  sas_token: 'token-da-eva',
  sas_tipo: 'administrador',
  sas_nome: 'Eva',
  sas_auth: '1',
  'filtro.administracao': 'aberta',
};

describe('guardar e devolver a sessão da coordenação', () => {
  it('guarda tudo e deixa o armazém só com a guarda', () => {
    const a = armazem(COORDENACAO);
    guardarCoordenacao(a, '/administracao/entrar-como-aluno');
    expect(Object.keys(a.tudo())).toEqual([CHAVE_DA_VISUALIZACAO]);
    expect(emVisualizacao(a)).toBe(true);
  });

  it('a sessão do aluno por cima não apaga a guarda, e sair devolve a coordenação inteira', () => {
    const a = armazem(COORDENACAO);
    guardarCoordenacao(a, '/administracao/entrar-como-aluno');
    a.setItem('sas_token', 'token-do-aluno');
    a.setItem('sas_tipo', 'aluno');

    expect(devolverCoordenacao(a)).toBe('/administracao/entrar-como-aluno');
    expect(a.tudo()).toEqual(COORDENACAO);
    expect(emVisualizacao(a)).toBe(false);
  });

  it('fora da visualização não há o que devolver, e nada é tocado', () => {
    const a = armazem(COORDENACAO);
    expect(devolverCoordenacao(a)).toBeNull();
    expect(a.tudo()).toEqual(COORDENACAO);
  });

  it('guarda adulterada não vira sessão', () => {
    const a = armazem({ [CHAVE_DA_VISUALIZACAO]: '{quebrado', sas_token: 'token-do-aluno' });
    expect(devolverCoordenacao(a)).toBeNull();
    expect(a.getItem('sas_token')).toBe('token-do-aluno');
  });

  it('volta externa cai na raiz', () => {
    const a = armazem(COORDENACAO);
    guardarCoordenacao(a, '//sas-falso.com/login');
    expect(devolverCoordenacao(a)).toBe('/');
  });
});

const ALUNOS: AlunoParaVisualizar[] = [
  { id: '1', nome: 'Ana Clara da Silva', matricula: '2026001', turma: '3o ITA B', temFoto: false, jaEntrou: true },
  { id: '2', nome: 'Bruno Araújo', matricula: '2026002', turma: '3o ITA A', temFoto: true, jaEntrou: false },
  { id: '3', nome: 'Caio Ândrade', matricula: null, turma: '3o ITA A', temFoto: false, jaEntrou: true },
];

const SEM_FILTRO = { turmas: new Set<string>(), entrada: new Set<'entraram' | 'nunca'>(), busca: '' };

describe('a lista', () => {
  it('turmas em ordem natural, com a contagem', () => {
    expect(turmasDaLista(ALUNOS)).toEqual([
      { valor: '3o ITA A', label: '3o ITA A', contagem: 2 },
      { valor: '3o ITA B', label: '3o ITA B', contagem: 1 },
    ]);
    const sas = ['Turma 10', 'Turma 2'].map((turma, i) => ({ ...ALUNOS[0], id: String(i), turma }));
    expect(turmasDaLista(sas).map((t) => t.valor)).toEqual(['Turma 2', 'Turma 10']);
  });

  it('sem filtro, todos', () => {
    expect(filtrarAlunos(ALUNOS, SEM_FILTRO)).toHaveLength(3);
  });

  it('busca por pedaços do nome, sem acento e sem caixa', () => {
    expect(filtrarAlunos(ALUNOS, { ...SEM_FILTRO, busca: 'ana sil' }).map((a) => a.id)).toEqual(['1']);
    expect(filtrarAlunos(ALUNOS, { ...SEM_FILTRO, busca: 'andrade' }).map((a) => a.id)).toEqual(['3']);
    expect(filtrarAlunos(ALUNOS, { ...SEM_FILTRO, busca: 'ARAUJO' }).map((a) => a.id)).toEqual(['2']);
  });

  it('busca pela matrícula', () => {
    expect(filtrarAlunos(ALUNOS, { ...SEM_FILTRO, busca: '2026002' }).map((a) => a.id)).toEqual(['2']);
  });

  it('turma e entrada se somam', () => {
    const filtros = { ...SEM_FILTRO, turmas: new Set(['3o ITA A']), entrada: new Set(['entraram'] as const) };
    expect(filtrarAlunos(ALUNOS, filtros).map((a) => a.id)).toEqual(['3']);
    expect(filtrarAlunos(ALUNOS, { ...SEM_FILTRO, entrada: new Set(['nunca'] as const) }).map((a) => a.id))
      .toEqual(['2']);
  });
});

describe('a lista de observadores (docs/47 §15.11)', () => {
  const observadores: ObservadorParaVisualizar[] = [
    { id: 'o1', nome: 'Olga Teste', email: 'olga@escola-um.test', escolas: ['Colégio Alfa'], alunos: 3, jaEntrou: true },
    { id: 'o2', nome: null, email: 'ponto.focal@rede.test', escolas: ['Escola Beta', 'Escola Gama'], alunos: 5, jaEntrou: false },
  ];
  const nenhum = { entrada: new Set<never>(), busca: '' };

  it('sem filtro, todos', () => {
    expect(filtrarObservadores(observadores, nenhum).map((o) => o.id)).toEqual(['o1', 'o2']);
  });

  it('a busca acha pelo nome, pelo e-mail e pela escola, sem acento e sem caixa', () => {
    expect(filtrarObservadores(observadores, { ...nenhum, busca: 'olga' }).map((o) => o.id)).toEqual(['o1']);
    expect(filtrarObservadores(observadores, { ...nenhum, busca: 'PONTO.FOCAL' }).map((o) => o.id)).toEqual(['o2']);
    expect(filtrarObservadores(observadores, { ...nenhum, busca: 'colegio alfa' }).map((o) => o.id)).toEqual(['o1']);
    expect(filtrarObservadores(observadores, { ...nenhum, busca: 'gama' }).map((o) => o.id)).toEqual(['o2']);
  });

  it('quem ainda não deu nome não quebra a busca', () => {
    expect(filtrarObservadores(observadores, { ...nenhum, busca: 'null' })).toEqual([]);
  });

  it('o filtro de entrada separa quem já entrou de quem nunca entrou', () => {
    expect(filtrarObservadores(observadores, { entrada: new Set(['nunca'] as const), busca: '' }).map((o) => o.id)).toEqual(['o2']);
    expect(filtrarObservadores(observadores, { entrada: new Set(['entraram'] as const), busca: '' }).map((o) => o.id)).toEqual(['o1']);
  });
});
