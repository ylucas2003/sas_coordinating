import { Link, useLocation } from 'react-router-dom';

// A tabela é a da lista do Ari de Sá, e a folha dela só entra com aquela tela
// (`telas/Alunos/Alunos.tsx`) — que o casco do SAS nunca monta.
import '../../../styles/alunos.css';

import { Avatar } from '../../componentes/ui/Avatar';
import { Esqueleto } from '../../componentes/ui/Esqueleto';
import {
  caminhoAoTrocarDeTurma,
  lerCaminhoDaTurma,
  rotuloDaTurma,
  TURMAS_SAS,
} from '../../dominio/turmasSas';
import type { TurmaSas } from '../../dominio/turmasSas';
import { useAlunosDaTurmaSas, useTurmasDaCoordenacaoSas } from '../../hooks/coordenacaoSas';
import { CartaoEntrarComoAluno } from '../EntrarComoAluno/EntrarComoAluno';

// As telas da coordenação SAS (docs/47 §5.4).
//
// Painel e Provas existem e estão vazias por decisão; Alunos é "só a lista". As
// três leem a turma do ENDEREÇO (`/turma-2/alunos`), como os blocos do Ari de Sá
// leem a série — sem modo escondido.

/** A turma do endereço. A rota só monta estas telas com uma turma válida. */
function useTurmaDoEndereco(): TurmaSas {
  const { pathname } = useLocation();
  return lerCaminhoDaTurma(pathname)?.turma ?? 1;
}

/**
 * Uma aba que ainda não tem nada, dizendo isso — e nada além. Página em branco
 * parece defeito, e cartão zerado é número inventado (docs/47 §4).
 */
export function TelaVaziaSas({ titulo, frase }: { titulo: string; frase: string }) {
  return (
    <div className="tela">
      <div className="tela-cabecalho">
        <div>
          <h1 className="tela-titulo">{titulo}</h1>
        </div>
      </div>
      <div className="csas-vazio">
        <p className="csas-vazio__frase">{frase}</p>
      </div>
    </div>
  );
}

export function PainelDaTurmaSas() {
  const turma = useTurmaDoEndereco();
  return (
    <TelaVaziaSas
      titulo="Painel"
      frase={`O painel da ${rotuloDaTurma(turma)} ainda não tem nada para mostrar.`}
    />
  );
}

export function ProvasDaTurmaSas() {
  const turma = useTurmaDoEndereco();
  return (
    <TelaVaziaSas
      titulo="Provas"
      frase={`Ainda não há provas da ${rotuloDaTurma(turma)} na plataforma.`}
    />
  );
}

/**
 * O hub de Administração da coordenação SAS: um card só, o de entrar como um
 * aluno (docs/49). Até 04/12/2026 era aba vazia por decisão (docs/47 §1) — a
 * primeira ferramenta que a coordenação SAS pediu foi esta, e ela é a mesma do
 * Ari de Sá, com a população recortada pelo servidor.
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
      </div>
    </div>
  );
}

/**
 * Os alunos de uma turma: nome e foto, em ordem alfabética, e mais nada.
 *
 * "Só a lista" (docs/47 §5.4): sem cartões de recorte, sem filtro por nota e sem
 * coluna de desempenho, porque o SAS ainda não tem prova que os alimente. A linha
 * não é link: a ficha do aluno é quase toda desempenho e não foi pedida (§6.14).
 */
export function AlunosDaTurmaSas() {
  const turma = useTurmaDoEndereco();
  const { data: alunos, isPending, isError, refetch } = useAlunosDaTurmaSas(turma);

  return (
    <div className="tela csas-alunos">
      <SeletorDeTurmaSas />
      <div className="tela-cabecalho">
        <div>
          <h1 className="tela-titulo">Alunos</h1>
          <p className="tela-subtitulo">
            {rotuloDaTurma(turma)}
            {alunos ? ` · ${alunos.length.toLocaleString('pt-BR')} ${alunos.length === 1 ? 'aluno' : 'alunos'}` : ''}
          </p>
        </div>
      </div>

      {isPending ? (
        <Esqueleto />
      ) : isError ? (
        <div className="csas-vazio">
          <p className="csas-vazio__frase">Não deu para carregar a lista agora.</p>
          <button type="button" className="btn btn--ghost" onClick={() => refetch()}>
            Tentar de novo
          </button>
        </div>
      ) : alunos.length === 0 ? (
        <div className="csas-vazio">
          <p className="csas-vazio__frase">{`Nenhum aluno na ${rotuloDaTurma(turma)} ainda.`}</p>
        </div>
      ) : (
        <div className="alunos-caixa">
          <table className="alunos-tabela">
            <thead>
              <tr>
                <th className="alunos-tabela__th-aluno" scope="col">
                  Aluno
                </th>
              </tr>
            </thead>
            <tbody>
              {alunos.map((a) => (
                <tr key={a.id}>
                  <td className="alunos-tabela__td-aluno">
                    <span className="alunos-linha__link">
                      {/* Sem foto de outro aluno por enquanto: a rota de foto da
                          coordenação é do Ari de Sá. A inicial não é dado inventado. */}
                      <Avatar tipo="aluno" id={a.id} nome={a.nome} temFoto={false} className="avatar" tamanho={30} />
                      <span className="alunos-linha__nomes">
                        <span className="alunos-linha__nome">{a.nome}</span>
                      </span>
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

/**
 * A troca de turma no celular, com as classes do seletor de bloco do Ari de Sá
 * (`componentes/layout/SeletorDoBloco.tsx`): o `@media` de `casco.css` o mostra
 * só no celular, onde a barra inferior não comporta as duas turmas.
 */
function SeletorDeTurmaSas() {
  const { pathname } = useLocation();
  const atual = useTurmaDoEndereco();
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
