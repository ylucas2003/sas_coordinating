import { useMemo, useState } from 'react';
import { useLocation } from 'react-router-dom';

import { Avatar } from '../../componentes/ui/Avatar';
import { CabecaDeCampo, CartaoDeCampo } from '../../componentes/ui/Campo';
import { Esqueleto } from '../../componentes/ui/Esqueleto';
import { BarraFiltros, Busca, Pills } from '../../componentes/ui/filtros/BarraFiltros';
import { resumirSelecao } from '../../dominio/filtros';
import { filtrarObservadores } from '../../dominio/visualizacao';
import type { FiltroDeEntrada, ObservadorParaVisualizar } from '../../dominio/visualizacao';
import { useObservadoresParaVisualizar } from '../../hooks/visualizacao';
import * as sessao from '../../servicos/sessao';
import * as api from '../../servicos/visualizacao';

/**
 * Entrar como um observador SAS (docs/47 §15.11): a lista dos pontos focais
 * das escolas parceiras, e o clique que troca de sessão. O mesmo gesto do
 * "Entrar como um aluno" (docs/49), com a mesma trava de só leitura no
 * servidor, para a coordenação SAS conferir o que um observador vê.
 *
 * Entrar recarrega a página, e não navega: o casco do observador é OUTRO
 * pedaço do bundle, montado pelo `App.tsx` a partir do tipo da sessão, e o
 * cache das consultas da coordenação não pode sobrar na tela dele.
 */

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

/** As escolas numa célula: duas cabem; a rede de cinco unidades vira "e mais 3". */
function textoDasEscolas(escolas: readonly string[]): string {
  if (escolas.length === 0) return 'nenhum aluno ativo';
  if (escolas.length <= 2) return escolas.join(', ');
  return `${escolas[0]} e mais ${escolas.length - 1}`;
}

export function EntrarComoObservador() {
  const { pathname } = useLocation();
  const { data: observadores, isPending, isError, refetch } = useObservadoresParaVisualizar();
  const [entrada, setEntrada] = useState<ReadonlySet<FiltroDeEntrada>>(new Set());
  const [busca, setBusca] = useState('');
  const [entrando, setEntrando] = useState<string | null>(null);
  const [erro, setErro] = useState<string | null>(null);

  const opcoesDeEntrada = useMemo(
    () => OPCOES_DE_ENTRADA.map((o) => ({
      ...o,
      contagem: (observadores ?? []).filter((x) => x.jaEntrou === (o.valor === 'entraram')).length,
    })),
    [observadores],
  );
  const visiveis = useMemo(
    () => filtrarObservadores(observadores ?? [], { entrada, busca }),
    [observadores, entrada, busca],
  );
  const algumFiltro = entrada.size > 0 || busca.trim() !== '';

  async function entrar(observador: ObservadorParaVisualizar) {
    setErro(null);
    setEntrando(observador.id);
    try {
      const resposta = await api.entrarComoObservador(observador.id);
      sessao.iniciarVisualizacao(resposta, pathname);
      window.location.replace('/');
    } catch (e) {
      setErro(e instanceof Error && e.message ? e.message : 'Não deu para entrar agora. Tente de novo.');
      setEntrando(null);
    }
  }

  return (
    <div className="tela">
      <CabecaDeCampo titulo="Entrar como um observador" para="/administracao" destino="Administração" />

      <div className="tela-cabecalho">
        <div>
          <p className="tela-subtitulo">
            Abre a plataforma do jeito que o observador da escola a vê, só para olhar: nada do que você
            clicar é gravado em nome dele, e a entrada não conta como acesso dele. A visualização dura uma
            hora e fica registrada.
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
      ) : observadores.length === 0 ? (
        <div className="vis-vazio">
          <p className="vis-vazio__frase">Nenhum observador ativo ainda.</p>
        </div>
      ) : (
        <>
          {/* A busca fora da faixa, como no "Entrar como um aluno": é o gesto
              principal, e aqui ela também acha pela escola. */}
          <div className="vis-busca">
            <Busca
              valor={busca}
              onChange={setBusca}
              placeholder="Buscar por nome, e-mail ou escola…"
              rotulo="Buscar observador por nome, e-mail ou escola"
            />
          </div>

          <BarraFiltros
            tela="entrar-como-observador"
            algumAtivo={algumFiltro}
            onLimpar={() => { setEntrada(new Set()); setBusca(''); }}
            grupos={[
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
              <p className="vis-vazio__frase">Nenhum observador com esses filtros.</p>
            </div>
          ) : (
            <section className="card">
              <table className="data-table data-table--cartoes vis-tabela">
                <thead>
                  <tr>
                    <th scope="col">Observador</th>
                    <th scope="col">Escolas</th>
                    <th scope="col">Alunos</th>
                    <th scope="col">Na plataforma</th>
                    <th scope="col"><span className="vis-so-leitor">Ação</span></th>
                  </tr>
                </thead>
                <tbody>
                  {visiveis.map((o) => {
                    const rotulo = o.nome ?? o.email;
                    return (
                      <tr key={o.id}>
                        <td data-rotulo="Observador" data-titulo>
                          <span className="vis-aluno">
                            {/* Sem foto: a coordenação não tem rota para a foto do
                                observador, e as iniciais bastam para a lista. */}
                            <Avatar tipo="coordenador" id={o.id} nome={rotulo} temFoto={false} className="avatar" tamanho={30} />
                            <span className="vis-aluno__nomes">
                              <span className="vis-aluno__nome">{o.nome ?? 'Ainda sem nome'}</span>
                              <span className="vis-aluno__matricula">{o.email}</span>
                            </span>
                          </span>
                        </td>
                        <td data-rotulo="Escolas" title={o.escolas.join('\n')}>
                          {textoDasEscolas(o.escolas)}
                        </td>
                        <td data-rotulo="Alunos">{o.alunos}</td>
                        <td data-rotulo="Na plataforma">{o.jaEntrou ? 'já entrou' : 'nunca entrou'}</td>
                        <td className="acoes-da-linha">
                          <button
                            type="button"
                            className="btn-editar"
                            disabled={entrando !== null}
                            aria-label={`Entrar como ${rotulo}`}
                            onClick={() => entrar(o)}
                          >
                            {entrando === o.id ? 'Entrando…' : 'Entrar como'}
                          </button>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </section>
          )}
        </>
      )}
    </div>
  );
}

/**
 * O card do hub de Administração da coordenação SAS, ao lado do "Entrar como
 * um aluno". Quem decide se ele aparece é o catálogo de capacidades, a mesma
 * linha que abre a rota no servidor.
 */
export function CartaoEntrarComoObservador() {
  if (!sessao.tem('coordenacao.entrar_como_observador')) return null;
  return (
    <CartaoDeCampo
      olho="Visão do observador"
      titulo="Entrar como um observador"
      para="/administracao/entrar-como-observador"
      subtitulo="A plataforma do jeito que o ponto focal da escola vê · só para olhar, por uma hora"
      vazio=""
      glifo={
        <>
          <path d="M10 30 32 14l22 16" />
          <path d="M16 28v24h32V28" />
          <circle cx="32" cy="40" r="6" />
        </>
      }
    />
  );
}
