import { useQuery } from '@tanstack/react-query';
import { createContext, useContext, useMemo } from 'react';
import type { ComponentType, ReactNode } from 'react';
import { useLocation } from 'react-router-dom';

import type { AlunoDaTurma } from '../../dominio/frequenciaSas';
import {
  caminhoDaFicha,
  caminhoDoSimulado,
  caminhoNaTurma,
  lerCaminhoDaTurma,
  rotuloDaTurma,
} from '../../dominio/turmasSas';
import type { DestinoDaTurma, TurmaSas } from '../../dominio/turmasSas';
import { chavesCoordenacaoSas } from '../../hooks/coordenacaoSas';
import * as api from '../../servicos/coordenacaoSas';
import type { FrequenciaDaTurmaSas, SimuladosDaTurmaSas } from '../../tipos/coordenacaoSas';

// O RECORTE das telas SAS: de quem são os alunos que a tela mostra (docs/47 §15).
//
// Painel, Alunos, Aulas, Provas, a ficha e o simulado são as MESMAS telas para
// a coordenação SAS e para o observador, e o que muda entre os dois mora aqui:
//
//   * coordenação: uma TURMA (`/turma-1/...`), comparada com a média das duas
//     turmas, e com a escola de cada aluno como coluna e filtro;
//   * observador: os alunos DELE numa ESCOLA (`/escola/<id>/...`), comparados
//     com o programa inteiro — só o número, sem aluno nem escola de fora
//     (decisão de 11/12/2026) —, com a turma de cada aluno como coluna e filtro.
//
// Cada casco monta o seu recorte em volta das rotas; a tela só lê. Por isso
// nenhuma tela decide por `sessao.tipo()`: um terceiro casco (docs/38 §1.1)
// seria mais um recorte, e não mais um `if` em seis telas.

/** Com o que o recorte se compara. */
export type Referencia = 'duas-turmas' | 'programa';

/** A coluna e o filtro que a tela ganha: a escola, ou a turma. */
export interface DimensaoDoRecorte {
  /** O nome da coluna e do grupo de filtro: "Escola", "Turma". */
  rotulo: string;
  /** O parâmetro do endereço que guarda o filtro. */
  parametro: string;
  /** O valor do aluno, como aparece na célula e no filtro; nulo sem valor. */
  valor: (aluno: AlunoDaTurma) => string | null;
}

export interface FrasesDoRecorte {
  /** "Turma 1", ou "Seus alunos": a série nos gráficos e nas dicas. */
  serie: string;
  /** "da Turma 1", "dos seus alunos": "Média ___ em cada simulado". */
  daSerie: string;
  /** "média da turma", "média dos seus alunos": a ficha e as matérias do simulado. */
  mediaDoRecorte: string;
  semAula: string;
  semAluno: string;
  semSimulado: string;
  ninguemFezSimulado: string;
  ninguemFezEste: string;
  alunoFora: string;
  verAlunos: string;
  comoSeDivide: string;
  /** "a frequência da turma": "Não deu para carregar ___ agora." */
  aFrequencia: string;
  aLista: string;
}

export interface RecorteSas {
  /** Estável por recorte: o `key` das telas, para o estado não vazar de um para outro. */
  chave: string;
  /** O título do Painel: "Turma 1", ou o nome da escola. */
  nome: string;
  /** O id do aluno da ficha ou o número do simulado; nulo na tela da aba. */
  item: string | null;
  caminho: (destino: DestinoDaTurma) => string;
  caminhoDaFicha: (alunoId: string) => string;
  caminhoDoSimulado: (numero: number) => string;
  referencia: Referencia;
  dimensao: DimensaoDoRecorte;
  frases: FrasesDoRecorte;
  consultas: {
    frequencia: { chave: readonly unknown[]; ler: () => Promise<FrequenciaDaTurmaSas> };
    simulados: { chave: readonly unknown[]; ler: () => Promise<SimuladosDaTurmaSas> };
  };
  /** A troca de recorte no celular, no topo de cada tela. */
  Seletor: ComponentType;
}

/** O nome da referência, como aparece em legenda e dica. */
export const NOME_DA_REFERENCIA: Readonly<Record<Referencia, string>> = {
  'duas-turmas': 'média das duas turmas',
  programa: 'média do programa',
};

/** O cabeçalho curto da coluna da referência. */
export const COLUNA_DA_REFERENCIA: Readonly<Record<Referencia, string>> = {
  'duas-turmas': 'Duas turmas',
  programa: 'Programa',
};

const Contexto = createContext<RecorteSas | null>(null);

export function ProvedorDoRecorte({ recorte, children }: { recorte: RecorteSas; children: ReactNode }) {
  return <Contexto.Provider value={recorte}>{children}</Contexto.Provider>;
}

/** O recorte do casco. Fora de um, é erro de programação, e falha alto. */
export function useRecorteSas(): RecorteSas {
  const recorte = useContext(Contexto);
  if (!recorte) throw new Error('Tela SAS montada fora de um recorte (ProvedorDoRecorte).');
  return recorte;
}

/**
 * Presença e simulados mudam por carga, não durante o dia (docs/47 §11.5 e
 * §13.3): cinco minutos de frescor evitam refazer a leitura do recorte inteiro
 * a cada troca entre Painel, Alunos e Aulas, que leem a mesma resposta.
 */
const FRESCOR = 5 * 60 * 1000;

export function useFrequenciaDoRecorte(ligado = true) {
  const { consultas } = useRecorteSas();
  return useQuery({
    queryKey: consultas.frequencia.chave,
    queryFn: consultas.frequencia.ler,
    staleTime: FRESCOR,
    enabled: ligado,
  });
}

export function useSimuladosDoRecorte() {
  const { consultas } = useRecorteSas();
  return useQuery({ queryKey: consultas.simulados.chave, queryFn: consultas.simulados.ler, staleTime: FRESCOR });
}

/** A troca de recorte no celular: o `Seletor` do casco. */
export function SeletorDoRecorte() {
  const { Seletor } = useRecorteSas();
  return <Seletor />;
}

// ─── O recorte da coordenação SAS: a turma ───────────────────────────────

export function recorteDaTurma(turma: TurmaSas, item: string | null, Seletor: ComponentType): RecorteSas {
  const rotulo = rotuloDaTurma(turma);
  return {
    chave: `turma-${turma}`,
    nome: rotulo,
    item,
    caminho: (destino) => caminhoNaTurma(turma, destino),
    caminhoDaFicha: (alunoId) => caminhoDaFicha(turma, alunoId),
    caminhoDoSimulado: (numero) => caminhoDoSimulado(turma, numero),
    referencia: 'duas-turmas',
    // A escola parceira de cada aluno: o filtro da coordenação (docs/47 §15.6).
    dimensao: { rotulo: 'Escola', parametro: 'escola', valor: (a) => a.escola ?? null },
    frases: {
      serie: rotulo,
      daSerie: `da ${rotulo}`,
      mediaDoRecorte: 'média da turma',
      semAula: `A ${rotulo} ainda não tem aula ao vivo registrada.`,
      semAluno: `Nenhum aluno na ${rotulo} ainda.`,
      semSimulado: `Ainda não há simulado da ${rotulo} na plataforma.`,
      ninguemFezSimulado: 'Ninguém da turma fez simulado ainda.',
      ninguemFezEste: 'Ninguém da turma fez este simulado.',
      alunoFora: `Este aluno não está na ${rotulo}.`,
      verAlunos: 'Ver os alunos da turma',
      comoSeDivide: 'Como a turma se divide?',
      aFrequencia: 'a frequência da turma',
      aLista: 'a lista da turma',
    },
    consultas: {
      frequencia: { chave: chavesCoordenacaoSas.frequencia(turma), ler: () => api.frequenciaDaTurmaSas(turma) },
      simulados: { chave: chavesCoordenacaoSas.simulados(turma), ler: () => api.simuladosDaTurmaSas(turma) },
    },
    Seletor,
  };
}

/** O provedor do casco da coordenação SAS: a turma sai do endereço. */
export function RecorteDaTurmaSas({ Seletor, children }: { Seletor: ComponentType; children: ReactNode }) {
  const { pathname } = useLocation();
  const lido = lerCaminhoDaTurma(pathname);
  const turma = lido?.turma ?? 1;
  const item = lido?.item ?? null;
  const recorte = useMemo(() => recorteDaTurma(turma, item, Seletor), [turma, item, Seletor]);
  return <ProvedorDoRecorte recorte={recorte}>{children}</ProvedorDoRecorte>;
}
