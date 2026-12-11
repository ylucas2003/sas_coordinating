import { Link, useLocation } from 'react-router-dom';

import { Marca } from '../../componentes/layout/Rail';
import { caminhoNaEscola, lerCaminhoDaEscola } from '../../dominio/escolasSas';
import * as sessao from '../../servicos/sessao';
import type { EscolaDoObservadorSas } from '../../tipos/coordenacaoSas';
import { ContaSas, DESTINOS_DA_TURMA } from '../CoordenacaoSas/RailSas';
import { ContaDaVisualizacao } from './VisualizacaoDoObservador';

/**
 * O rail do observador SAS: um bloco por escola, cada um com Painel, Alunos,
 * Aulas e Provas, e nada mais (decisão de 11/12/2026, docs/47 §15.4) — sem
 * Banco, sem Administração, sem "Entrar como um aluno".
 *
 * É o rail em blocos da coordenação SAS (`CoordenacaoSas/RailSas.tsx`), com as
 * mesmas classes e a mesma conta no rodapé. Os blocos não recolhem: quase todo
 * observador tem uma escola, e o de várias as vê uma por vez — o bloco aberto é
 * o da escola do endereço.
 */
export function RailObservador({ escolas }: { escolas: readonly EscolaDoObservadorSas[] }) {
  const { pathname } = useLocation();
  const atual = lerCaminhoDaEscola(pathname);
  const escolaAtual = atual?.escola ?? escolas[0]?.id;

  return (
    <nav className="rail rail--em-blocos" aria-label="Navegação principal">
      <Marca olho="Observador" />

      <div className="rail__lista">
        {escolas.map((escola) => {
          const naEscola = escola.id === escolaAtual;
          const corpoId = `rail-escola-${escola.id}`;
          return (
            <section
              key={escola.id}
              className={`rail__bloco${naEscola && atual?.destino ? ' is-atual' : ''}${naEscola ? ' is-no-celular' : ''}`}
              aria-label={escola.nome}
            >
              {naEscola ? (
                <div className="rail__bloco-cabeca" id={`${corpoId}-cabeca`}>
                  <span className="rail__bloco-texto">
                    <span className="rail__bloco-nome">{escola.nome}</span>
                    <span className="rail__bloco-contagem">
                      {`${escola.alunos.toLocaleString('pt-BR')} ${escola.alunos === 1 ? 'aluno' : 'alunos'}`}
                    </span>
                  </span>
                </div>
              ) : (
                // A outra escola é um link para o Painel dela: abrir o bloco
                // seria ver quatro abas de uma escola em que não se está.
                <Link className="rail__bloco-cabeca" to={caminhoNaEscola(escola.id, 'painel')}>
                  <span className="rail__bloco-texto">
                    <span className="rail__bloco-nome">{escola.nome}</span>
                    <span className="rail__bloco-contagem">
                      {`${escola.alunos.toLocaleString('pt-BR')} ${escola.alunos === 1 ? 'aluno' : 'alunos'}`}
                    </span>
                  </span>
                </Link>
              )}

              {naEscola && (
                <div className="rail__bloco-corpo" id={corpoId}>
                  {DESTINOS_DA_TURMA.map(({ destino, label, icone: Icone }) => {
                    const ativo = atual?.destino === destino;
                    return (
                      <Link
                        key={destino}
                        to={caminhoNaEscola(escola.id, destino)}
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
              )}
            </section>
          );
        })}
      </div>

      {/* Na visualização (docs/47 §15.11), a conta é a da coordenação guardada:
          "Sair" e "Trocar senha" seriam da conta errada. */}
      {sessao.emVisualizacao() ? <ContaDaVisualizacao /> : <ContaSas />}
    </nav>
  );
}
