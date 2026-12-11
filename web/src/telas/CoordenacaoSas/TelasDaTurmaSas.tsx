import { Link, useLocation } from 'react-router-dom';

import { caminhoAoTrocarDeTurma, rotuloDaTurma, TURMAS_SAS } from '../../dominio/turmasSas';
import { useTurmasDaCoordenacaoSas } from '../../hooks/coordenacaoSas';
import { CartaoEntrarComoAluno } from '../EntrarComoAluno/EntrarComoAluno';
import { CartaoEntrarComoObservador } from '../EntrarComoObservador/EntrarComoObservador';
import { useTurmaDoEndereco } from './pecasSas';

// O que a coordenação SAS tem fora das quatro abas da turma (docs/47 §5.4): a
// Administração, e a troca de turma no celular.
//
// Painel, Alunos, Aulas e Provas moram cada uma no seu arquivo desde 10/12/2026
// (docs/47 §14). Até lá Painel e Provas eram abas vazias por decisão e Alunos
// era "só a lista".

/**
 * O hub de Administração da coordenação SAS: entrar como um aluno (docs/49) e,
 * desde 11/12/2026, entrar como um observador (docs/47 §15.11). Até 04/12/2026
 * era aba vazia por decisão (docs/47 §1) — a primeira ferramenta que a
 * coordenação SAS pediu foi a do aluno, a mesma do Ari de Sá, com a população
 * recortada pelo servidor.
 */
export function AdministracaoSas() {
  return (
    <div className="tela">
      <div className="tela-cabecalho">
        <div>
          <h1 className="tela-titulo">Administração</h1>
        </div>
      </div>
      <div className="campo-grade">
        <CartaoEntrarComoAluno />
        <CartaoEntrarComoObservador />
      </div>
    </div>
  );
}

/**
 * A troca de turma no celular, com as classes do seletor de bloco do Ari de Sá
 * (`componentes/layout/SeletorDoBloco.tsx`): o `@media` de `casco.css` o mostra
 * só no celular, onde a barra inferior não comporta as duas turmas.
 */
export function SeletorDeTurmaSas() {
  const { pathname } = useLocation();
  const { turma: atual } = useTurmaDoEndereco();
  const { data: turmas = [] } = useTurmasDaCoordenacaoSas();

  return (
    <nav className="seletor-bloco" aria-label="Turmas">
      {TURMAS_SAS.map((turma) => {
        const alunos = turmas.find((t) => t.turma === turma)?.alunos;
        return (
          <Link
            key={turma}
            className={`seletor-bloco__item${turma === atual ? ' is-active' : ''}`}
            aria-current={turma === atual ? 'page' : undefined}
            to={caminhoAoTrocarDeTurma(pathname, turma)}
          >
            <span className="seletor-bloco__nome">{rotuloDaTurma(turma)}</span>
            {alunos != null && (
              <span className="seletor-bloco__detalhe">{alunos.toLocaleString('pt-BR')}</span>
            )}
          </Link>
        );
      })}
    </nav>
  );
}
