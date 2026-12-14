import { useMemo, useState } from 'react';
import { useLocation } from 'react-router-dom';

import { CabecaDeCampo, CartaoDeCampo } from '../../componentes/ui/Campo';
import { ILUSTRACOES_DA_ADMINISTRACAO } from '../../dados/ilustracoes';
import { Avatar } from '../../componentes/ui/Avatar';
import { Esqueleto } from '../../componentes/ui/Esqueleto';
import { BarraFiltros, Busca, Pills } from '../../componentes/ui/filtros/BarraFiltros';
import { resumirSelecao } from '../../dominio/filtros';
import { filtrarAlunos, turmasDaLista } from '../../dominio/visualizacao';
import type { AlunoParaVisualizar, FiltroDeEntrada } from '../../dominio/visualizacao';
import { useAlunosParaVisualizar } from '../../hooks/visualizacao';
import * as sessao from '../../servicos/sessao';
import * as api from '../../servicos/visualizacao';

/**
 * Entrar como um aluno (docs/49): a lista, e o clique que troca de sessão.
 *
 * A MESMA tela nas duas coordenações. Quem decide quais alunos aparecem é o
 * servidor, pela sessão que pergunta — a do Ari de Sá recebe alunos do Ari de
 * Sá, a SAS recebe alunos SAS —, e a tela não filtra população nenhuma: um
 * filtro aqui seria a segunda cópia de uma regra de acesso, e a cópia é a que
 * envelhece.
 *
 * Entrar recarrega a página, e não navega: o casco do aluno é OUTRO pedaço do
 * bundle, montado pelo `App.tsx` a partir do tipo da sessão, e o cache das
 * consultas da coordenação não pode sobrar na tela do aluno.
 */

/** Acima disto a lista pede busca, como a de Contas: 900 linhas não se leem. */
const LIMITE_DA_LISTA = 300;

const OPCOES_DE_ENTRADA: Array<{ valor: FiltroDeEntrada; label: string }> = [
  { valor: 'entraram', label: 'Já entraram' },
  { valor: 'nunca', label: 'Nunca entraram' },
];

function alternar<V>(conjunto: ReadonlySet<V>, valor: V): ReadonlySet<V> {
  const novo = new Set(conjunto);
  if (novo.has(valor)) novo.delete(valor);
  else novo.add(valor);
  return novo;
}

export function EntrarComoAluno() {
  const { pathname } = useLocation();
  const { data: alunos, isPending, isError, refetch } = useAlunosParaVisualizar();
  const [turmas, setTurmas] = useState<ReadonlySet<string>>(new Set());
  const [entrada, setEntrada] = useState<ReadonlySet<FiltroDeEntrada>>(new Set());
  const [busca, setBusca] = useState('');
  const [entrando, setEntrando] = useState<string | null>(null);
  const [erro, setErro] = useState<string | null>(null);
  // A coordenação SAS não tem rota de foto de aluno (a de lá é do Ari de Sá), e
  // o aluno SAS não tem Tio Léo — as duas diferenças que a tela precisa saber.
  const daSas = sessao.tipo() === 'coordenador_sas';

  const opcoesDeTurma = useMemo(() => turmasDaLista(alunos ?? []), [alunos]);
  const opcoesDeEntrada = useMemo(
    () => OPCOES_DE_ENTRADA.map((o) => ({
      ...o,
      contagem: (alunos ?? []).filter((a) => a.jaEntrou === (o.valor === 'entraram')).length,
    })),
    [alunos],
  );
  const visiveis = useMemo(
    () => filtrarAlunos(alunos ?? [], { turmas, entrada, busca }),
    [alunos, turmas, entrada, busca],
  );
  const algumFiltro = turmas.size > 0 || entrada.size > 0 || busca.trim() !== '';

  async function entrar(aluno: AlunoParaVisualizar) {
    setErro(null);
    setEntrando(aluno.id);
    try {
      const resposta = await api.entrarComoAluno(aluno.id);
      sessao.iniciarVisualizacao(resposta, pathname);
      window.location.replace('/');
    } catch (e) {
      setErro(e instanceof Error && e.message ? e.message : 'Não deu para entrar agora. Tente de novo.');
      setEntrando(null);
    }
  }

  return (
    <div className="tela">
      <CabecaDeCampo titulo="Entrar como um aluno" para="/administracao" destino="Administração" />

      <div className="tela-cabecalho">
        <div>
          <p className="tela-subtitulo">
            {daSas
              ? 'Abre a plataforma do jeito que o aluno a vê, só para olhar: nada do que você clicar é gravado em nome dele. A visualização dura uma hora e fica registrada.'
              : 'Abre a plataforma do jeito que o aluno a vê, só para olhar: nada do que você clicar é gravado em nome dele, e as conversas com o Tio Léo ficam fechadas. A visualização dura uma hora e fica na auditoria.'}
          </p>
        </div>
      </div>

      {isPending ? (
        <Esqueleto />
      ) : isError ? (
        <div className="vis-vazio">
          <p className="vis-vazio__frase">Não deu para carregar a lista agora.</p>
          <button type="button" className="btn btn--ghost" onClick={() => refetch()}>
            Tentar de novo
          </button>
        </div>
      ) : alunos.length === 0 ? (
        <div className="vis-vazio">
          <p className="vis-vazio__frase">Nenhum aluno com acesso à plataforma ainda.</p>
        </div>
      ) : (
        <>
          {/* A busca FORA da faixa, e é o único lugar do SAS assim. Nesta tela ela
              é o gesto principal — a pessoa chega sabendo o nome —, e a faixa
              colapsa quando quebra linha: com as ~10 turmas do 3º, ela vivia
              fechada, e a busca ficava atrás de um clique. Verificado no browser
              em 04/12/2026, já com três turmas. */}
          <div className="vis-busca">
            <Busca
              valor={busca}
              onChange={setBusca}
              placeholder="Buscar por nome ou matrícula…"
              rotulo="Buscar aluno por nome ou matrícula"
            />
          </div>

          <BarraFiltros
            tela="entrar-como-aluno"
            algumAtivo={algumFiltro}
            onLimpar={() => { setTurmas(new Set()); setEntrada(new Set()); setBusca(''); }}
            grupos={[
              opcoesDeTurma.length > 1 && {
                chave: 'turma', rotulo: 'Turma',
                resumo: resumirSelecao(turmas, opcoesDeTurma, 'turma', 'turmas'),
                corpo: (
                  <Pills
                    opcoes={opcoesDeTurma}
                    selecionados={turmas}
                    onToggle={(t) => setTurmas((atual) => alternar(atual, t))}
                  />
                ),
              },
              {
                chave: 'entrada', rotulo: 'Na plataforma',
                resumo: resumirSelecao(entrada, OPCOES_DE_ENTRADA, 'situação', 'situações'),
                corpo: (
                  <Pills
                    opcoes={opcoesDeEntrada}
                    selecionados={entrada}
                    onToggle={(v) => setEntrada((atual) => alternar(atual, v))}
                  />
                ),
              },
            ]}
          />

          {erro && <p className="vis-erro" role="alert">{erro}</p>}

          {visiveis.length === 0 ? (
            <div className="vis-vazio">
              <p className="vis-vazio__frase">Nenhum aluno com esses filtros.</p>
            </div>
          ) : (
            <section className="card">
              <table className="data-table data-table--cartoes vis-tabela">
                <thead>
                  <tr>
                    <th scope="col">Aluno</th>
                    <th scope="col">Turma</th>
                    <th scope="col">Na plataforma</th>
                    <th scope="col"><span className="vis-so-leitor">Ação</span></th>
                  </tr>
                </thead>
                <tbody>
                  {visiveis.slice(0, LIMITE_DA_LISTA).map((a) => (
                    <tr key={a.id}>
                      <td data-rotulo="Aluno" data-titulo>
                        <span className="vis-aluno">
                          <Avatar
                            tipo="aluno" id={a.id} nome={a.nome} temFoto={!daSas && a.temFoto}
                            className="avatar" tamanho={30}
                          />
                          <span className="vis-aluno__nomes">
                            <span className="vis-aluno__nome">{a.nome}</span>
                            {a.matricula && <span className="vis-aluno__matricula">{a.matricula}</span>}
                          </span>
                        </span>
                      </td>
                      <td data-rotulo="Turma">{a.turma}</td>
                      <td data-rotulo="Na plataforma">{a.jaEntrou ? 'já entrou' : 'nunca entrou'}</td>
                      <td className="acoes-da-linha">
                        <button
                          type="button"
                          className="btn-editar"
                          disabled={entrando !== null}
                          aria-label={`Entrar como ${a.nome}`}
                          onClick={() => entrar(a)}
                        >
                          {entrando === a.id ? 'Entrando…' : 'Entrar como'}
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
              {visiveis.length > LIMITE_DA_LISTA && (
                <p className="section__subtitle vis-limite">
                  {`Mostrando ${LIMITE_DA_LISTA} de ${visiveis.length}. Use a busca ou os filtros.`}
                </p>
              )}
            </section>
          )}
        </>
      )}
    </div>
  );
}

/**
 * O card do hub de Administração, o MESMO nos dois cascos — o do Ari de Sá e o
 * da coordenação SAS, em que ele é o único.
 *
 * Subtítulo fixo: o dado vivo (quantos alunos podem ser vistos) custaria a lista
 * inteira a cada visita ao hub. Por isso o título é verbo, não pergunta — a
 * regra de nome do hub (`HubAdministracao.tsx`).
 *
 * A ilustração vem com o card, e por isso aparece também no hub da coordenação
 * SAS: são as mesmas três cores do resto da Administração.
 *
 * Quem decide se ele aparece é o catálogo de capacidades (docs/47 §9.1), a
 * mesma linha que abre a rota no servidor — não um "é do Ari de Sá?" aqui.
 */
export function CartaoEntrarComoAluno() {
  if (!sessao.tem('coordenacao.entrar_como_aluno')) return null;
  return (
    <CartaoDeCampo
      olho="Visão do aluno"
      titulo="Entrar como um aluno"
      para="/administracao/entrar-como-aluno"
      subtitulo="A plataforma do jeito que ele vê · só para olhar, por uma hora"
      imagem={ILUSTRACOES_DA_ADMINISTRACAO.entrarComoAluno}
      vazio=""
    />
  );
}
