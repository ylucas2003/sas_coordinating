import { Fragment } from 'react';
import { Link, useLocation } from 'react-router-dom';

import { BotaoTema } from '../../componentes/layout/Topbar';
import { Avatar } from '../../componentes/ui/Avatar';
import { caminhoNaEscola, lerCaminhoDaEscola } from '../../dominio/escolasSas';
import * as sessao from '../../servicos/sessao';
import type { EscolaDoObservadorSas } from '../../tipos/coordenacaoSas';
import { useFrequenciaDoRecorte } from '../CoordenacaoSas/recorte';
import { useQuemEstaSendoVisto } from './VisualizacaoDoObservador';

/**
 * A topbar do observador SAS: migalhas, tema e identidade, com as classes da
 * topbar da coordenação SAS (`CoordenacaoSas/TopbarSas.tsx`). A primeira
 * migalha é a escola, e não a turma.
 */

const ROTULO_DO_DESTINO = { painel: 'Painel', alunos: 'Alunos', aulas: 'Aulas', provas: 'Provas' } as const;

export function TopbarObservador({ escolas }: { escolas: readonly EscolaDoObservadorSas[] }) {
  const { pathname } = useLocation();
  const lido = lerCaminhoDaEscola(pathname);
  const escola = (lido && escolas.find((e) => e.id === lido.escola)) ?? escolas[0];
  const naFicha = Boolean(lido?.item && lido.destino === 'alunos');
  // A mesma leitura da ficha (o react-query não lê duas vezes): a migalha diz o
  // nome do aluno, e "Aluno" enquanto ele não chega.
  const { data: frequencia } = useFrequenciaDoRecorte(naFicha);
  const nomeDoAluno = naFicha ? (frequencia?.alunos.find((a) => a.id === lido?.item)?.nome ?? null) : null;

  const trilha: Array<{ texto: string; para?: string }> = [];
  if (escola && lido) {
    const destino = lido.destino ?? 'painel';
    trilha.push({ texto: escola.nome, para: caminhoNaEscola(escola.id, 'painel') });
    if (lido.item && destino === 'alunos') {
      trilha.push({ texto: 'Alunos', para: caminhoNaEscola(escola.id, 'alunos') }, { texto: nomeDoAluno ?? 'Aluno' });
    } else if (lido.item && destino === 'provas') {
      trilha.push({ texto: 'Provas', para: caminhoNaEscola(escola.id, 'provas') }, { texto: `${lido.item}º simulado` });
    } else {
      trilha.push({ texto: ROTULO_DO_DESTINO[destino] });
    }
  }
  const nome = sessao.nome();
  const visualizacao = sessao.emVisualizacao();
  const quem = useQuemEstaSendoVisto();
  const identidade = visualizacao
    ? `Vendo como ${quem} · só leitura`
    : nome ? `${nome} · observador SAS` : 'observador SAS';

  return (
    <header className="topbar">
      <nav className="topbar__migalhas" aria-label="Trilha de navegação">
        {trilha.map((m, i) => (
          <Fragment key={m.texto}>
            {m.para ? (
              <Link className="topbar__migalha topbar__migalha--link" to={m.para}>
                {m.texto}
              </Link>
            ) : (
              <span className="topbar__migalha topbar__migalha--atual" aria-current="page">
                {m.texto}
              </span>
            )}
            {i < trilha.length - 1 && (
              <span className="topbar__separador" aria-hidden="true">
                ›
              </span>
            )}
          </Fragment>
        ))}
      </nav>

      <div className="topbar__acoes">
        <BotaoTema />
        <div className="topbar__identidade">
          <Avatar
            tipo="coordenador"
            proprio
            nome={nome || quem}
            temFoto={sessao.temFoto()}
            className="topbar__identidade-avatar"
          />
          <span className="topbar__identidade-papel">{identidade}</span>
        </div>
      </div>
    </header>
  );
}
