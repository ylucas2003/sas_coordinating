import { Fragment } from 'react';
import { Link, useLocation } from 'react-router-dom';

import { BotaoTema } from '../../componentes/layout/Topbar';
import { Avatar } from '../../componentes/ui/Avatar';
import { caminhoNaTurma, lerCaminhoDaTurma, rotuloDaTurma } from '../../dominio/turmasSas';
import type { CaminhoDaTurma } from '../../dominio/turmasSas';
import { useFrequenciaDaTurmaSas } from '../../hooks/coordenacaoSas';
import * as sessao from '../../servicos/sessao';

/**
 * A topbar da coordenação SAS: migalhas, tema e identidade, com as classes da
 * topbar do Ari de Sá (`componentes/layout/Topbar.tsx`).
 *
 * As migalhas são montadas aqui, e não pelo `useMigalhas` de lá: aquele lê a
 * SÉRIE do endereço e os blocos do Ari de Sá, e diria "3º e cursinho" numa tela
 * do SAS. Quando o bloco virar entidade (docs/47 §9.4), os dois se fundem.
 */

const ROTULO_DO_DESTINO = { painel: 'Painel', alunos: 'Alunos', aulas: 'Aulas', provas: 'Provas' } as const;

function migalhas(caminho: string, lido: CaminhoDaTurma | null, nomeDoAluno: string | null): Array<{ texto: string; para?: string }> {
  if (lido) {
    const destino = lido.destino ?? 'painel';
    const turma = { texto: rotuloDaTurma(lido.turma), para: caminhoNaTurma(lido.turma, 'painel') };
    if (lido.item && destino === 'alunos') {
      // O nome vem da mesma leitura da ficha (o react-query não lê duas vezes);
      // enquanto não chega, a migalha diz "Aluno" em vez de mostrar o id.
      return [turma, { texto: 'Alunos', para: caminhoNaTurma(lido.turma, 'alunos') }, { texto: nomeDoAluno ?? 'Aluno' }];
    }
    if (lido.item && destino === 'provas') {
      return [turma, { texto: 'Provas', para: caminhoNaTurma(lido.turma, 'provas') }, { texto: `${lido.item}º simulado` }];
    }
    return [turma, { texto: ROTULO_DO_DESTINO[destino] }];
  }
  if (caminho.startsWith('/banco')) return [{ texto: 'Banco' }];
  if (caminho.startsWith('/administracao/entrar-como-aluno')) {
    return [{ texto: 'Administração', para: '/administracao' }, { texto: 'Entrar como um aluno' }];
  }
  if (caminho.startsWith('/administracao/entrar-como-observador')) {
    return [{ texto: 'Administração', para: '/administracao' }, { texto: 'Entrar como um observador' }];
  }
  if (caminho.startsWith('/administracao')) return [{ texto: 'Administração' }];
  return [];
}

export function TopbarSas() {
  const { pathname } = useLocation();
  const lido = lerCaminhoDaTurma(pathname);
  const naFicha = Boolean(lido?.item && lido.destino === 'alunos');
  const { data: frequencia } = useFrequenciaDaTurmaSas(lido?.turma ?? 1, naFicha);
  const nomeDoAluno = naFicha ? (frequencia?.alunos.find((a) => a.id === lido?.item)?.nome ?? null) : null;
  const trilha = migalhas(pathname, lido, nomeDoAluno);
  const nome = sessao.nome();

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
            nome={nome}
            temFoto={sessao.temFoto()}
            className="topbar__identidade-avatar"
          />
          <span className="topbar__identidade-papel">{nome ? `${nome} · coordenação SAS` : 'coordenação SAS'}</span>
        </div>
      </div>
    </header>
  );
}
