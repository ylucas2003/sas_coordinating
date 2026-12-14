import { describe, expect, it } from 'vitest';

import type { AulaDaTurmaSas, FrequenciaDaTurmaSas } from '../tipos/coordenacaoSas';
import {
  aulasDepoisDe,
  aulasDoRecorte,
  celula,
  colunas,
  compararPorFrequencia,
  contarFaixas,
  dicaDaCelula,
  diasDoMes,
  distanciaDoMinimo,
  forca,
  frequencia,
  gruposDeColunas,
  OUTRAS,
  porcentagem,
  prepararTurma,
  presencaDoPrograma,
  faixaDeFrequencia,
  FAIXAS_DE_FREQUENCIA,
  recorteDoAno,
  segundaDaSemana,
  situacaoNaAula,
  textoDaMedidaDesde,
  textoDasAulas,
  ultimaAulaAssistida,
} from './frequenciaSas';

// Dados inventados. 20h UTC é 17h em Fortaleza: o dia não vira.
function aula(dia: string, materia: string | null, extra: Partial<AulaDaTurmaSas> = {}): AulaDaTurmaSas {
  return { titulo: `Aula ${dia}`, materia, tipo: 'aula', iniciadaEm: `${dia}T20:00:00+00:00`, naConta: true, ...extra };
}

const DADO: FrequenciaDaTurmaSas = {
  aulas: [
    aula('2026-08-04', 'Física'), //                     0  ter, semana de 03/08
    aula('2026-08-05', 'Matemática'), //                 1  qua
    aula('2026-08-07', null, { tipo: 'tira_duvidas', naConta: false }), // 2
    aula('2026-08-11', 'Física'), //                     3  semana de 10/08
    aula('2026-09-01', 'Química'), //                    4  semana de 31/08
    aula('2026-09-02', null), //                         5  sem matéria
  ],
  alunos: [
    { id: 'a', nome: 'Zeca', presencas: '101111' },
    { id: 'b', nome: 'Ana', presencas: '0-0100' },
    { id: 'c', nome: 'Bia', presencas: '------' },
  ],
};

const TURMA = prepararTurma(DADO);

describe('a régua da frequência', () => {
  it('decide a faixa pela fração exata, nunca pelo arredondado', () => {
    expect(faixaDeFrequencia(0, 0)).toBeNull();
    expect(faixaDeFrequencia(1, 3)).toBe('abaixo');
    // 99 de 199 é 49,7%: arredonda para 50%, e continua abaixo do mínimo.
    expect(faixaDeFrequencia(99, 199)).toBe('abaixo');
    expect(faixaDeFrequencia(1, 2)).toBe('entre');
    expect(faixaDeFrequencia(69, 100)).toBe('entre');
    expect(faixaDeFrequencia(7, 10)).toBe('acima');
  });

  it('a frequência não usa as palavras da nota (docs/47 §14.6)', () => {
    // Desafiar, Acompanhar e Intervir são só da nota (dominio/notasSas.ts).
    const textos = Object.values(FAIXAS_DE_FREQUENCIA).flatMap((f) => [f.nome, f.curto, f.regra]).join(' ');
    expect(textos).not.toMatch(/intervir|acompanhar|desafiar/i);
  });

  it('a porcentagem fica presa à faixa', () => {
    expect(porcentagem(99, 199)).toBe(49);
    expect(porcentagem(139, 200)).toBe(69); // 69,5% (de 50% a 69%) não vira 70%
    expect(porcentagem(7, 10)).toBe(70);
    expect(porcentagem(0, 0)).toBeNull();
  });

  it('a distância só aparece abaixo do mínimo, com o menos tipográfico', () => {
    expect(distanciaDoMinimo(43)).toBe('−7 p.p.');
    expect(distanciaDoMinimo(50)).toBe('');
    expect(distanciaDoMinimo(null)).toBe('');
  });

  it('não chamado não é falta', () => {
    expect(frequencia('1-0-', [0, 1, 2, 3])).toMatchObject({ assistiu: 1, total: 2, faixa: 'entre' });
    expect(frequencia('----', [0, 1])).toMatchObject({ total: 0, porcentagem: null, faixa: null });
  });

  it('conta as faixas e quem ficou sem aula', () => {
    const f = [frequencia('0', [0]), frequencia('1', [0]), frequencia('-', [0])];
    expect(contarFaixas(f)).toEqual({ abaixo: 1, entre: 0, acima: 1, semAula: 1 });
  });

  it('a força cresce com a distância do mínimo, dos dois lados', () => {
    expect(forca(1, 2)).toEqual({ preenchida: true, quanto: 0 });
    expect(forca(4, 4)).toEqual({ preenchida: true, quanto: 1 });
    expect(forca(0, 4)).toEqual({ preenchida: false, quanto: 1 });
    expect(forca(1, 4).preenchida).toBe(false);
  });
});

describe('a turma preparada', () => {
  it('põe o dia, a semana e o mês de cada aula', () => {
    expect(TURMA.aulas[0]).toMatchObject({ dia: '2026-08-04', semana: '2026-08-03', mes: '2026-08' });
    expect(segundaDaSemana('2026-08-09')).toBe('2026-08-03'); // domingo fica na semana que começou na segunda
  });

  it('as matérias são só as das aulas na conta, na ordem da aba do aluno', () => {
    expect(TURMA.materias).toEqual(['Matemática', 'Física', 'Química', OUTRAS]);
  });

  it('o ano vai da primeira à última aula na conta', () => {
    expect(recorteDoAno(TURMA)).toEqual({ de: '2026-08-04', ate: '2026-09-02', materia: null });
    expect(TURMA.meses).toEqual(['2026-08', '2026-09']);
    expect(recorteDoAno(prepararTurma({ aulas: [], alunos: [] }))).toBeNull();
  });

  it('o recorte deixa o tira-dúvidas de fora e filtra matéria e período', () => {
    expect(aulasDoRecorte(TURMA, { de: '2026-08-01', ate: '2026-08-31', materia: null })).toEqual([0, 1, 3]);
    expect(aulasDoRecorte(TURMA, { de: '2026-08-01', ate: '2026-09-30', materia: 'Física' })).toEqual([0, 3]);
    expect(diasDoMes('2026-02')).toEqual({ de: '2026-02-01', ate: '2026-02-28' });
  });

  it('a última aula assistida e as que vieram depois', () => {
    expect(ultimaAulaAssistida(TURMA, '0-0100')).toBe(3);
    expect(aulasDepoisDe(TURMA, '0-0100', 3)).toBe(2);
    expect(ultimaAulaAssistida(TURMA, '------')).toBeNull();
    // A última aula vista é na conta: o tira-dúvidas não vale.
    expect(ultimaAulaAssistida(TURMA, '001000')).toBeNull();
  });

  it('ordena menor primeiro, sem aula no fim, e o nome desempata', () => {
    const linhas = [
      { nome: 'Caio', frequencia: frequencia('-', [0]) },
      { nome: 'Bia', frequencia: frequencia('1', [0]) },
      { nome: 'Ana', frequencia: frequencia('1', [0]) },
      { nome: 'Davi', frequencia: frequencia('0', [0]) },
    ];
    expect(linhas.sort(compararPorFrequencia).map((l) => l.nome)).toEqual(['Davi', 'Ana', 'Bia', 'Caio']);
  });
});

describe('a grade', () => {
  const ANO = { de: '2026-08-04', ate: '2026-09-02', materia: null };

  it('por dia, uma coluna por aula na conta', () => {
    const lista = colunas(TURMA, ANO, 'dia');
    expect(lista.map((c) => `${c.rotulo} ${c.detalhe}`)).toEqual([
      '04/08 Fís.', '05/08 Mat.', '11/08 Fís.', '01/09 Quí.', '02/09 Out.',
    ]);
  });

  it('por semana, inclusive as sem aula, numeradas desde a primeira do ano', () => {
    const lista = colunas(TURMA, ANO, 'semana');
    expect(lista.map((c) => c.rotulo)).toEqual(['S1', 'S2', 'S3', 'S4', 'S5']);
    expect(lista[0]).toMatchObject({ detalhe: '03/08', naConta: [0, 1], foraDaConta: [2] });
    expect(lista[2].naConta).toEqual([]);
    // Mudar o período não renumera a semana.
    const recortada = colunas(TURMA, { ...ANO, de: '2026-08-31' }, 'semana');
    expect(recortada.map((c) => c.rotulo)).toEqual(['S5']);
  });

  it('por mês, com quantas aulas teve', () => {
    const lista = colunas(TURMA, ANO, 'mes');
    expect(lista.map((c) => `${c.rotulo} ${c.detalhe}`)).toEqual(['ago 3 aulas', 'set 2 aulas']);
    expect(gruposDeColunas(lista)).toEqual([
      { mes: '2026-08', rotulo: 'Agosto', colunas: 1 },
      { mes: '2026-09', rotulo: 'Setembro', colunas: 1 },
    ]);
  });

  it('a célula distingue sem aula, não chamado e valor', () => {
    const [s1, , s3] = colunas(TURMA, ANO, 'semana');
    expect(celula('101111', s1)).toEqual({ tipo: 'valor', assistiu: 1, gravacao: 0, total: 2 });
    expect(celula('0-0100', s1)).toEqual({ tipo: 'valor', assistiu: 0, gravacao: 0, total: 1 });
    expect(celula('------', s1).tipo).toBe('nao-chamado');
    expect(celula('101111', s3).tipo).toBe('sem-aula');
  });

  it('a dica da semana lista as aulas e põe o tira-dúvidas à parte', () => {
    const [s1] = colunas(TURMA, ANO, 'semana');
    const dica = dicaDaCelula(TURMA, { presencas: '101111' }, s1, 'semana', null);
    expect(dica.titulo).toBe('Semana de 03/08 · 1 de 2 aulas');
    expect(dica.linhas).toEqual([
      { texto: 'Física 04/08: entrou' },
      { texto: 'Matemática 05/08: não entrou' },
      { texto: 'Tira-dúvidas 07/08: entrou · fora da conta', apagada: true },
    ]);
    const vazia = dicaDaCelula(TURMA, { presencas: '101111' }, colunas(TURMA, ANO, 'semana')[2], 'semana', 'Física');
    expect(vazia.titulo).toBe('Semana de 17/08 · não houve aula de Física');
  });
});

describe('a presença do programa — a referência do observador (docs/47 §15.4)', () => {
  const COM_PROGRAMA = prepararTurma({
    aulas: [
      aula('2026-08-04', 'Física', { programa: { chamados: 200, entraram: 150 } }),
      aula('2026-08-05', 'Matemática', { programa: { chamados: 100, entraram: 30 } }),
      aula('2026-08-11', 'Física'),
    ],
    alunos: [{ id: 'a', nome: 'Zeca', presencas: '101' }],
  });

  it('soma aula a aula: quem entrou sobre quem foi chamado, não a média das aulas', () => {
    // (150 + 30) / (200 + 100) = 60%, e não (75% + 30%) / 2.
    expect(presencaDoPrograma(COM_PROGRAMA, [0, 1])).toBe(60);
    expect(presencaDoPrograma(COM_PROGRAMA, [1])).toBe(30);
  });

  it('quem viu a gravação conta na presença do programa (docs/50)', () => {
    const comGravacao = prepararTurma({
      aulas: [aula('2026-08-04', 'Física', { programa: { chamados: 200, entraram: 90, gravacao: 30 } })],
      alunos: [],
    });
    expect(presencaDoPrograma(comGravacao, [0])).toBe(60);
  });

  it('a aula sem contagem fica de fora, e sem contagem nenhuma não há número', () => {
    expect(presencaDoPrograma(COM_PROGRAMA, [0, 2])).toBe(75);
    expect(presencaDoPrograma(COM_PROGRAMA, [2])).toBeNull();
    // A resposta da coordenação não traz `programa`: a referência dela é outra.
    expect(presencaDoPrograma(TURMA, [0, 1, 3])).toBeNull();
  });
});

describe('a gravação assistida no SAS (docs/50)', () => {
  // Zeca: ao vivo na 0, gravação na 1 (vista em 20/08), tira-dúvidas pela
  // gravação na 2, falta na 3, gravação na 4 sem data, não chamado na 5.
  const ZECA = { presencas: '1gg0g-', gravacoes: { '1': '2026-08-20T23:30:00+00:00' } };

  it('a marca "g" é presença, e a conta separa quantas foram pela gravação', () => {
    expect(frequencia(ZECA.presencas, [0, 1, 3, 4])).toMatchObject({ assistiu: 3, gravacao: 2, total: 4, porcentagem: 75 });
    expect(textoDasAulas(frequencia(ZECA.presencas, [0, 1, 3, 4]))).toBe('3 de 4 aulas · 2 pela gravação');
    expect(textoDasAulas(frequencia('10', [0, 1]))).toBe('1 de 2 aulas');
  });

  it('a última aula assistida pode ter sido pela gravação', () => {
    expect(ultimaAulaAssistida(TURMA, '0g0000')).toBe(1);
  });

  it('a célula conta a gravação à parte, para a grade marcar o miolo', () => {
    const [s1] = colunas(TURMA, { de: '2026-08-04', ate: '2026-09-02', materia: null }, 'semana');
    expect(celula(ZECA.presencas, s1)).toEqual({ tipo: 'valor', assistiu: 2, gravacao: 1, total: 2 });
  });

  it('a dica diz quando a gravação contou, no dia da escola', () => {
    // 23h30 UTC de 20/08 é 20h30 em Fortaleza: continua 20/08.
    expect(situacaoNaAula('g', '2026-08-20T23:30:00+00:00')).toBe('pela gravação, em 20/08');
    expect(situacaoNaAula('g')).toBe('pela gravação');
    const [s1] = colunas(TURMA, { de: '2026-08-04', ate: '2026-09-02', materia: null }, 'semana');
    expect(dicaDaCelula(TURMA, ZECA, s1, 'semana', null).linhas).toEqual([
      { texto: 'Física 04/08: entrou' },
      { texto: 'Matemática 05/08: pela gravação, em 20/08' },
      { texto: 'Tira-dúvidas 07/08: pela gravação · fora da conta', apagada: true },
    ]);
  });

  it('a medida desde vem na data da escola, e some quando ninguém viu', () => {
    expect(textoDaMedidaDesde('2026-12-15T02:00:00+00:00')).toBe(
      'Gravação no SAS medida desde 14/12/2026; antes disso, quem viu no YouTube não aparece.',
    );
    expect(textoDaMedidaDesde(null)).toBeNull();
    expect(prepararTurma({ aulas: [], alunos: [] }).gravacaoMedidaDesde).toBeNull();
  });
});
