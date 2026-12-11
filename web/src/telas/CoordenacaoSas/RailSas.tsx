import { useState } from 'react';
import { Link, NavLink, useLocation, useNavigate } from 'react-router-dom';

import {
  IconeAdmin,
  IconeAlunos,
  IconeBanco,
  IconePainel,
  IconeProvas,
  IconeSair,
  IconeSeta,
  Marca,
} from '../../componentes/layout/Rail';
import { BotaoTrocarSenha } from '../../componentes/perfil/TrocarSenha';
import { Avatar } from '../../componentes/ui/Avatar';
import {
  caminhoNaTurma,
  lerCaminhoDaTurma,
  rotuloDaTurma,
  TURMAS_SAS,
} from '../../dominio/turmasSas';
import type { DestinoDaTurma, TurmaSas } from '../../dominio/turmasSas';
import { useTurmasDaCoordenacaoSas } from '../../hooks/coordenacaoSas';
import * as sessao from '../../servicos/sessao';

/**
 * O rail da coordenação SAS: Turma 1 e Turma 2, cada uma com Painel, Alunos,
 * Aulas e Provas, e Banco e Administração fora delas (docs/47 §5.4 e §14).
 *
 * É a forma "em blocos" do rail do Ari de Sá (`componentes/layout/Rail.tsx`), com
 * as MESMAS classes e os mesmos ícones: a identidade visual é uma só (docs/47 §1),
 * e é o CSS de `casco.css` — inclusive o do celular, onde o rail vira barra
 * inferior — que a garante. O que muda é de onde vêm os blocos.
 */

/**
 * A aula ao vivo: a tela com o botão de tocar, do desenho "Coordenação SAS".
 * O Ari de Sá não tem essa aba, e por isso o ícone mora aqui, no grid de 20×20
 * e traço 1.6 dos outros (`componentes/layout/Rail.tsx`).
 */
export function IconeAulas() {
  return (
    <svg width={20} height={20} viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth={1.6} aria-hidden>
      <rect x="2.5" y="4" width="15" height="12" rx="2.6" />
      <path d="M8.4 7.8v4.4l3.9-2.2z" strokeLinejoin="round" />
    </svg>
  );
}

/** As abas de cada bloco — da turma aqui, da escola no rail do observador. */
export const DESTINOS_DA_TURMA: Array<{ destino: DestinoDaTurma; label: string; icone: () => React.JSX.Element }> = [
  { destino: 'painel', label: 'Painel', icone: IconePainel },
  { destino: 'alunos', label: 'Alunos', icone: IconeAlunos },
  { destino: 'aulas', label: 'Aulas', icone: IconeAulas },
  { destino: 'provas', label: 'Provas', icone: IconeProvas },
];

const DESTINOS_COMUNS = [
  { caminho: '/banco', label: 'Banco', icone: IconeBanco },
  { caminho: '/administracao', label: 'Administração', icone: IconeAdmin },
];

/** Preferência de quem usa, guardada no navegador; separada da do Ari de Sá. */
const CHAVE_DAS_FECHADAS = 'sas_rail_turmas_sas_fechadas';

function lerFechadas(): TurmaSas[] {
  try {
    const salvo: unknown = JSON.parse(localStorage.getItem(CHAVE_DAS_FECHADAS) ?? '[]');
    return Array.isArray(salvo) ? (salvo as TurmaSas[]) : [];
  } catch {
    return [];
  }
}

function gravarFechadas(fechadas: TurmaSas[]) {
  try {
    localStorage.setItem(CHAVE_DAS_FECHADAS, JSON.stringify(fechadas));
  } catch {
    // Sem armazenamento, a turma só não lembra que estava fechada.
  }
}

export function RailSas() {
  const { pathname } = useLocation();
  const atual = lerCaminhoDaTurma(pathname);
  const { data: turmas = [] } = useTurmasDaCoordenacaoSas();
  const [fechadas, setFechadas] = useState<TurmaSas[]>(lerFechadas);

  function alternar(turma: TurmaSas) {
    const proximas = fechadas.includes(turma)
      ? fechadas.filter((t) => t !== turma)
      : [...fechadas, turma];
    setFechadas(proximas);
    gravarFechadas(proximas);
  }

  return (
    <nav className="rail rail--em-blocos" aria-label="Navegação principal">
      <Marca />

      <div className="rail__lista">
        {TURMAS_SAS.map((turma) => {
          const aberta = !fechadas.includes(turma);
          const naTurma = atual?.turma === turma;
          const corpoId = `rail-turma-sas-${turma}`;
          const alunos = turmas.find((t) => t.turma === turma)?.alunos;
          return (
            <section
              key={turma}
              className={`rail__bloco${naTurma && atual?.destino ? ' is-atual' : ''}${
                (atual?.turma ?? 1) === turma ? ' is-no-celular' : ''
              }`}
              aria-label={rotuloDaTurma(turma)}
            >
              <button
                type="button"
                className="rail__bloco-cabeca"
                aria-expanded={aberta}
                aria-controls={corpoId}
                onClick={() => alternar(turma)}
              >
                <span className="rail__bloco-texto">
                  <span className="rail__bloco-nome">{rotuloDaTurma(turma)}</span>
                  {/* Sem número enquanto a contagem não chega: "0 alunos" seria
                      um número inventado (docs/47 §4). */}
                  {alunos != null && (
                    <span className="rail__bloco-contagem">
                      {`${alunos.toLocaleString('pt-BR')} ${alunos === 1 ? 'aluno' : 'alunos'}`}
                    </span>
                  )}
                </span>
                <IconeSeta />
              </button>

              <div className="rail__bloco-corpo" id={corpoId} hidden={!aberta}>
                {DESTINOS_DA_TURMA.map(({ destino, label, icone: Icone }) => {
                  const ativo = naTurma && atual?.destino === destino;
                  return (
                    <Link
                      key={destino}
                      to={caminhoNaTurma(turma, destino)}
                      className={`rail__item${ativo ? ' is-active' : ''}`}
                      aria-current={ativo ? 'page' : undefined}
                    >
                      <span className="rail__icone">
                        <Icone />
                      </span>
                      <span className="rail__label">{label}</span>
                    </Link>
                  );
                })}
              </div>
            </section>
          );
        })}

        {DESTINOS_COMUNS.map(({ caminho, label, icone: Icone }) => (
          <NavLink
            key={caminho}
            to={caminho}
            className={({ isActive }) => `rail__item${isActive ? ' is-active' : ''}`}
          >
            <span className="rail__icone">
              <Icone />
            </span>
            <span className="rail__label">{label}</span>
          </NavLink>
        ))}
      </div>

      <ContaSas />
    </nav>
  );
}

/**
 * A conta no rodapé do rail, como no Ari de Sá, sem a seção de avisos no
 * aparelho: a coordenação SAS não recebe push (o servidor recusa o tipo dela).
 * O "Trocar senha" está aqui como lá (docs/48 §4.2). É a mesma do observador
 * SAS, que também entra com e-mail e senha e também não recebe push.
 */
export function ContaSas() {
  const navegar = useNavigate();
  const nome = sessao.nome();

  function sair() {
    sessao.encerrar();
    navegar('/login', { replace: true });
  }

  return (
    <div className="rail__usuario">
      <Avatar tipo="coordenador" proprio nome={nome} temFoto={sessao.temFoto()} className="rail__avatar" />
      <span className="rail__usuario-nome">{nome}</span>
      {/* A coordenação SAS também entra com e-mail e senha desde 04/12 (0085), e
          troca a própria pelo mesmo diálogo do Ari de Sá (docs/48 §4.2). */}
      <BotaoTrocarSenha />
      <button
        type="button"
        className="rail__sair"
        onClick={sair}
        title={nome ? `Sair (${nome})` : 'Sair'}
        aria-label={nome ? `Sair da conta de ${nome}` : 'Sair'}
      >
        <IconeSair />
      </button>
    </div>
  );
}
