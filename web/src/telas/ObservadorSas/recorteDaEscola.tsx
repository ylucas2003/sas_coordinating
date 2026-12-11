import { useMemo } from 'react';
import type { ComponentType, ReactNode } from 'react';
import { Link, Navigate, useLocation } from 'react-router-dom';

import {
  caminhoAoTrocarDeEscola,
  caminhoDaFichaNaEscola,
  caminhoDoSimuladoNaEscola,
  caminhoNaEscola,
  lerCaminhoDaEscola,
} from '../../dominio/escolasSas';
import { chavesObservadorSas, useEscolasDoObservador } from '../../hooks/observadorSas';
import * as api from '../../servicos/observadorSas';
import type { EscolaDoObservadorSas } from '../../tipos/coordenacaoSas';
import { ProvedorDoRecorte } from '../CoordenacaoSas/recorte';
import type { RecorteSas } from '../CoordenacaoSas/recorte';

// O recorte do observador SAS: os alunos DELE numa escola (docs/47 §15.4).
//
// As telas são as da coordenação SAS (`CoordenacaoSas/recorte.tsx` diz o que
// muda). Aqui mora o que é só do observador: a escola sai do endereço e da
// lista DELE, a referência é o programa inteiro, e a dimensão a mais é a turma.

export function recorteDaEscola(
  escola: EscolaDoObservadorSas,
  item: string | null,
  Seletor: ComponentType,
): RecorteSas {
  const id = escola.id;
  return {
    chave: `escola-${id}`,
    nome: escola.nome,
    item,
    caminho: (destino) => caminhoNaEscola(id, destino),
    caminhoDaFicha: (alunoId) => caminhoDaFichaNaEscola(id, alunoId),
    caminhoDoSimulado: (numero) => caminhoDoSimuladoNaEscola(id, numero),
    // A média de todos os alunos SAS, só o número (decisão de 11/12/2026).
    referencia: 'programa',
    // A turma de cada aluno, como coluna e filtro (decisão de 11/12/2026).
    dimensao: { rotulo: 'Turma', parametro: 'turma', valor: (a) => (a.turma != null ? `Turma ${a.turma}` : null) },
    frases: {
      serie: 'Seus alunos',
      daSerie: 'dos seus alunos',
      mediaDoRecorte: 'média dos seus alunos',
      semAula: 'Seus alunos desta escola ainda não têm aula ao vivo registrada.',
      semAluno: 'Nenhum aluno seu nesta escola.',
      semSimulado: 'Ainda não há simulado na plataforma.',
      ninguemFezSimulado: 'Nenhum dos seus alunos fez simulado ainda.',
      ninguemFezEste: 'Nenhum dos seus alunos fez este simulado.',
      alunoFora: 'Este aluno não está entre os seus nesta escola.',
      verAlunos: 'Ver os seus alunos',
      comoSeDivide: 'Como seus alunos se dividem?',
      aFrequencia: 'a frequência dos seus alunos',
      aLista: 'a lista dos seus alunos',
    },
    consultas: {
      frequencia: { chave: chavesObservadorSas.frequencia(id), ler: () => api.frequenciaNaEscola(id) },
      simulados: { chave: chavesObservadorSas.simulados(id), ler: () => api.simuladosNaEscola(id) },
    },
    Seletor,
  };
}

/**
 * O provedor do casco do observador. A escola do endereço tem de ser uma DELE:
 * outra volta à primeira — o servidor responderia 404, e a tela não chega a
 * montar para dar erro (docs/38 §1.1).
 */
export function RecorteDaEscolaSas({
  escolas,
  children,
}: {
  escolas: readonly EscolaDoObservadorSas[];
  children: ReactNode;
}) {
  const { pathname } = useLocation();
  const lido = lerCaminhoDaEscola(pathname);
  const escola = (lido && escolas.find((e) => e.id === lido.escola)) ?? escolas[0];
  const item = lido?.item ?? null;
  const recorte = useMemo(() => recorteDaEscola(escola, item, SeletorDeEscolaSas), [escola, item]);

  if (lido && lido.escola !== escola.id) {
    return <Navigate to={caminhoNaEscola(escola.id, 'painel')} replace />;
  }
  return <ProvedorDoRecorte recorte={recorte}>{children}</ProvedorDoRecorte>;
}

/**
 * A troca de escola no celular, com as classes do seletor de turma da
 * coordenação SAS: o `@media` de `casco.css` o mostra só no celular. Quem tem
 * uma escola só não tem o que trocar.
 */
export function SeletorDeEscolaSas() {
  const { pathname } = useLocation();
  const { data: escolas = [] } = useEscolasDoObservador();
  const atual = lerCaminhoDaEscola(pathname)?.escola ?? escolas[0]?.id;
  if (escolas.length < 2) return null;

  return (
    <nav className="seletor-bloco" aria-label="Escolas">
      {escolas.map((e) => (
        <Link
          key={e.id}
          className={`seletor-bloco__item${e.id === atual ? ' is-active' : ''}`}
          aria-current={e.id === atual ? 'page' : undefined}
          to={caminhoAoTrocarDeEscola(pathname, e.id)}
        >
          <span className="seletor-bloco__nome">{e.nome}</span>
          <span className="seletor-bloco__detalhe">{e.alunos.toLocaleString('pt-BR')}</span>
        </Link>
      ))}
    </nav>
  );
}
