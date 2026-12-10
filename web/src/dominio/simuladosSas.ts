// Os simulados vistos pela coordenação SAS (docs/47 §14), sem DOM: o resumo de
// cada simulado na turma, e as notas de um aluno.
//
// Tudo em DÉCIMOS inteiros, como na aba Notas do aluno (`dominio/notasSas.ts`):
// a nota é a da plataforma, com uma casa, e a média é arredondada uma vez só,
// no fim.
//
// A PARTICIPAÇÃO é sobre quem estava listado no simulado (fez + faltou), e não
// sobre o tamanho de hoje da turma: aluno que entrou no programa depois do 1º
// simulado não tem linha nele (migration 0088), e contá-lo como falta inventaria
// uma ausência. O desenho dividia pelo tamanho da turma.
//
// A RECOMENDAÇÃO de cada aluno (Desafiar, Acompanhar, Intervir) é a faixa da
// nota do ÚLTIMO SIMULADO QUE ELE FEZ (decisão do usuário em 10/12/2026, docs/47
// §14.6), com a régua da aba Notas (`faixaDosDecimos`: 7,0 e 5,0). É o mesmo
// simulado que a capa da aba Notas dele abre (`analisarNotas().ultimoFeito`),
// então o aluno e a coordenação veem a mesma palavra. Faltar ao mais recente
// não apaga a recomendação: ela fica no último que fez, e a tela diz qual.
// Quem não fez nenhum fica sem recomendação. Frequência nunca entra aqui.

import type {
  ResultadoDoAlunoSas,
  SimuladoDaTurmaSas,
  SimuladosDaTurmaSas,
} from '../tipos/coordenacaoSas';
import { emDecimos, faixaDosDecimos, MATERIAS } from './notasSas';
import type { Faixa } from './notasSas';

export interface MateriaNaTurma {
  materia: string;
  /** Acertos médios de quem fez, com uma casa: 6,4 de 12. */
  acertosMedios: number;
  questoes: number;
  /** A nota média da matéria, em décimos. */
  nota: number;
}

export interface SimuladoNaTurma {
  numero: number;
  aplicadoDe: string;
  aplicadoAte: string;
  /** Quem estava listado: fez ou faltou. */
  listados: number;
  fizeram: number;
  faltaram: number;
  /** Em décimos; nulos se ninguém da turma fez. */
  media: number | null;
  maior: number | null;
  menor: number | null;
  mediaDasDuasTurmas: number | null;
  materias: MateriaNaTurma[];
}

function mediaEmDecimos(decimos: readonly number[]): number | null {
  if (!decimos.length) return null;
  return Math.round(decimos.reduce((s, d) => s + d, 0) / decimos.length);
}

export function resumirSimulados(dado: SimuladosDaTurmaSas): SimuladoNaTurma[] {
  return dado.simulados.map((s: SimuladoDaTurmaSas) => {
    const resultados = dado.alunos
      .map((a) => a.resultados.find((r) => r.numero === s.numero))
      .filter((r): r is ResultadoDoAlunoSas => r != null);
    const feitos = resultados.filter((r) => r.situacao === 'fez' && r.nota != null);
    const notas = feitos.map((r) => emDecimos(r.nota as number));
    const materias = MATERIAS.map(({ nome }): MateriaNaTurma | null => {
      const linhas = feitos.flatMap((r) => r.materias.filter((m) => m.materia === nome));
      if (!linhas.length) return null;
      const acertos = linhas.reduce((t, m) => t + m.acertos, 0) / linhas.length;
      return {
        materia: nome,
        acertosMedios: Math.round(acertos * 10) / 10,
        questoes: linhas[0].questoes,
        nota: mediaEmDecimos(linhas.map((m) => emDecimos(m.nota))) ?? 0,
      };
    }).filter((m): m is MateriaNaTurma => m != null);
    return {
      numero: s.numero,
      aplicadoDe: s.aplicadoDe,
      aplicadoAte: s.aplicadoAte,
      listados: resultados.length,
      fizeram: feitos.length,
      faltaram: resultados.length - feitos.length,
      media: mediaEmDecimos(notas),
      maior: notas.length ? Math.max(...notas) : null,
      menor: notas.length ? Math.min(...notas) : null,
      mediaDasDuasTurmas: s.mediaDasDuasTurmas == null ? null : emDecimos(s.mediaDasDuasTurmas),
      materias,
    };
  });
}

/** O resultado de um aluno em cada simulado, pelo número. Sem linha = não estava listado. */
export function resultadosDoAluno(dado: SimuladosDaTurmaSas, alunoId: string): Map<number, ResultadoDoAlunoSas> {
  const aluno = dado.alunos.find((a) => a.id === alunoId);
  return new Map((aluno?.resultados ?? []).map((r) => [r.numero, r]));
}

export interface NotasDoAluno {
  feitos: number;
  listados: number;
  /** Em décimos. */
  media: number | null;
  /** O último simulado que FEZ, com a nota em décimos. */
  ultimo: { numero: number; nota: number } | null;
  /** A faixa da nota do último que fez. Nula se não fez nenhum. */
  recomendacao: Faixa | null;
}

export function notasDoAluno(resultados: readonly ResultadoDoAlunoSas[]): NotasDoAluno {
  // Pelo número do simulado, e não pela ordem da resposta: "último" é o mais
  // recente que fez, e a recomendação depende disso.
  const feitos = resultados
    .filter((r) => r.situacao === 'fez' && r.nota != null)
    .sort((a, b) => a.numero - b.numero);
  const ultimo = feitos[feitos.length - 1];
  const notaDoUltimo = ultimo ? emDecimos(ultimo.nota as number) : null;
  return {
    feitos: feitos.length,
    listados: resultados.length,
    media: mediaEmDecimos(feitos.map((r) => emDecimos(r.nota as number))),
    ultimo: ultimo && notaDoUltimo != null ? { numero: ultimo.numero, nota: notaDoUltimo } : null,
    recomendacao: notaDoUltimo != null ? faixaDosDecimos(notaDoUltimo) : null,
  };
}

const MESES_CURTOS = ['jan', 'fev', 'mar', 'abr', 'mai', 'jun', 'jul', 'ago', 'set', 'out', 'nov', 'dez'];

/** "5º out": o rótulo do eixo e da coluna. */
export function rotuloDoSimulado(s: { numero: number; aplicadoDe: string }): string {
  return `${s.numero}º ${MESES_CURTOS[Number(s.aplicadoDe.slice(5, 7)) - 1]}`;
}

/** "02/04/2026", ou "02 a 04/04/2026" quando a aplicação durou mais de um dia. */
export function dataDoSimulado(s: { aplicadoDe: string; aplicadoAte: string }): string {
  const [ano, mes, dia] = s.aplicadoDe.split('-');
  const [anoAte, mesAte, diaAte] = s.aplicadoAte.split('-');
  if (s.aplicadoDe === s.aplicadoAte) return `${dia}/${mes}/${ano}`;
  if (ano === anoAte && mes === mesAte) return `${dia} a ${diaAte}/${mes}/${ano}`;
  if (ano === anoAte) return `${dia}/${mes} a ${diaAte}/${mesAte}/${ano}`;
  return `${dia}/${mes}/${ano} a ${diaAte}/${mesAte}/${anoAte}`;
}
