import { useMemo } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';

import { Busca, PillsUnica } from '../../componentes/ui/filtros/BarraFiltros';
import {
  aulasDoRecorte,
  compararPorFrequencia,
  contarFaixas,
  dataCompleta,
  diaEMes,
  diasDoMes,
  distanciaDoMinimo,
  frequencia,
  maiuscula,
  nomeDoMes,
  FAIXAS_DE_FREQUENCIA,
  ORDEM_DAS_FAIXAS_DE_FREQUENCIA,
  prepararTurma,
  recorteDoAno,
  textoDasAulas,
  ultimaAulaAssistida,
} from '../../dominio/frequenciaSas';
import type { FaixaDeFrequencia, Frequencia } from '../../dominio/frequenciaSas';
import { FAIXAS, fmtDecimos } from '../../dominio/notasSas';
import type { Faixa } from '../../dominio/notasSas';
import { notasDoAluno, resultadosDoAluno } from '../../dominio/simuladosSas';
import type { NotasDoAluno } from '../../dominio/simuladosSas';
import {
  BarraDeFrequencia,
  EstadoDaCarga,
  FaixaDeFiltros,
  PilulaDaFaixaDaNota,
  RotuloDoMinimo,
  Vazio,
} from './pecasSas';
import { SeletorDoRecorte, useFrequenciaDoRecorte, useRecorteSas, useSimuladosDoRecorte } from './recorte';

// A lista nominal buscável de uma turma SAS (docs/47 §14.2), no desenho
// "Coordenação SAS": frequência no período, última aula, os simulados de cada
// aluno e a recomendação.
//
// Busca, período, faixa de frequência, recomendação, matéria e ordem moram no
// ENDEREÇO: o link do Painel ("Intervir: 38") abre a lista já filtrada, e um
// recorte pode ser salvo e mandado para alguém.
//
// Desafiar, Acompanhar e Intervir são só da NOTA (docs/47 §14.6): a
// recomendação é a faixa da nota do último simulado que o aluno fez, e por isso
// não muda com o período nem com a matéria escolhidos — esses recortam a
// frequência. A faixa de frequência tem nome de faixa ("Abaixo de 50%").
//
// A coluna e o filtro a mais são os do recorte (`recorte.tsx`): a ESCOLA de
// cada aluno na coordenação (docs/47 §15.6), a TURMA no observador (§15.4).

type Ordem = 'freq' | 'freq-desc' | 'nome' | 'media' | 'rec';

const ORDENS: ReadonlyArray<{ valor: Ordem; rotulo: string }> = [
  { valor: 'freq', rotulo: 'frequência, menor primeiro' },
  { valor: 'freq-desc', rotulo: 'frequência, maior primeiro' },
  { valor: 'rec', rotulo: 'recomendação, Intervir primeiro' },
  { valor: 'nome', rotulo: 'nome, de A a Z' },
  { valor: 'media', rotulo: 'média nos simulados, menor primeiro' },
];

const TODAS = '';
/** O filtro de quem ainda não fez simulado nenhum, e por isso não tem recomendação. */
const SEM_SIMULADO = 'sem';

/** Pior primeiro (R6). */
const ORDEM_DA_RECOMENDACAO: readonly Faixa[] = ['intervir', 'acompanhar', 'desafiar'];

/** Sem acento e sem caixa: "joao" acha "João". */
function normalizar(texto: string): string {
  return texto.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();
}

/** Até quantas opções o filtro da dimensão é de pílulas; acima, uma lista. */
const PILULAS_ATE = 4;

interface Linha {
  id: string;
  nome: string;
  /** A escola, ou a turma: a dimensão do recorte. */
  dimensao: string | null;
  frequencia: Frequencia;
  ultimaAula: string | null;
  notas: NotasDoAluno;
}

export function AlunosDaTurmaSas() {
  const recorteSas = useRecorteSas();
  const navegar = useNavigate();
  const [parametros, setParametros] = useSearchParams();
  const freq = useFrequenciaDoRecorte();
  const sims = useSimuladosDoRecorte();
  const preparada = useMemo(() => (freq.data ? prepararTurma(freq.data) : null), [freq.data]);

  const busca = parametros.get('q') ?? '';
  const mesEscolhido = parametros.get('mes') ?? TODAS;
  const lida = parametros.get('freq') ?? TODAS;
  const faixaEscolhida = (ORDEM_DAS_FAIXAS_DE_FREQUENCIA as readonly string[]).includes(lida)
    ? (lida as FaixaDeFrequencia)
    : TODAS;
  const recLida = parametros.get('rec') ?? TODAS;
  const recEscolhida =
    recLida === SEM_SIMULADO || (ORDEM_DA_RECOMENDACAO as readonly string[]).includes(recLida) ? recLida : TODAS;
  const materiaEscolhida = parametros.get('materia') ?? TODAS;
  const { dimensao } = recorteSas;
  const dimensaoEscolhida = parametros.get(dimensao.parametro) ?? TODAS;
  const ordem = (ORDENS.some((o) => o.valor === parametros.get('ordem')) ? parametros.get('ordem') : 'freq') as Ordem;

  function mudar(chave: string, valor: string) {
    const proximos = new URLSearchParams(parametros);
    if (valor) proximos.set(chave, valor);
    else proximos.delete(chave);
    setParametros(proximos, { replace: true });
  }

  const ano = preparada ? recorteDoAno(preparada) : null;
  const mes = preparada?.meses.includes(mesEscolhido) ? mesEscolhido : TODAS;
  const materia = preparada?.materias.includes(materiaEscolhida) ? materiaEscolhida : TODAS;

  const linhas = useMemo((): Linha[] => {
    if (!preparada || !ano) return [];
    const recorte = { ...(mes ? diasDoMes(mes) : ano), materia: materia || null };
    const indices = aulasDoRecorte(preparada, recorte);
    return preparada.alunos.map((a) => {
      const ultima = ultimaAulaAssistida(preparada, a.presencas);
      const resultados = sims.data ? [...resultadosDoAluno(sims.data, a.id).values()] : [];
      return {
        id: a.id,
        nome: a.nome,
        dimensao: dimensao.valor(a),
        frequencia: frequencia(a.presencas, indices),
        ultimaAula: ultima == null ? null : preparada.aulas[ultima].dia,
        notas: notasDoAluno(resultados),
      };
    });
  }, [preparada, ano, mes, materia, sims.data, dimensao]);

  // Os valores da dimensão, com quantos alunos cada um.
  const valoresDaDimensao = useMemo(() => {
    const contagem = new Map<string, number>();
    for (const l of linhas) if (l.dimensao) contagem.set(l.dimensao, (contagem.get(l.dimensao) ?? 0) + 1);
    return [...contagem.entries()].sort(([x], [y]) => x.localeCompare(y, 'pt-BR', { numeric: true }));
  }, [linhas]);
  const temDimensao = valoresDaDimensao.length > 0;
  const dimensaoFiltrada = valoresDaDimensao.some(([v]) => v === dimensaoEscolhida) ? dimensaoEscolhida : TODAS;
  const faixas = contarFaixas(linhas.map((l) => l.frequencia));
  const recomendacoes = { intervir: 0, acompanhar: 0, desafiar: 0, [SEM_SIMULADO]: 0 } as Record<string, number>;
  for (const l of linhas) recomendacoes[l.notas.recomendacao ?? SEM_SIMULADO]++;
  const termo = normalizar(busca.trim());
  const visiveis = linhas
    .filter((l) => (!termo || normalizar(l.nome).includes(termo)) && (!faixaEscolhida || l.frequencia.faixa === faixaEscolhida) &&
        (!recEscolhida || (l.notas.recomendacao ?? SEM_SIMULADO) === recEscolhida) &&
        (!dimensaoFiltrada || l.dimensao === dimensaoFiltrada))
    .sort((a, b) => {
      if (ordem === 'nome') return a.nome.localeCompare(b.nome, 'pt-BR');
      if (ordem === 'freq-desc') {
        // Maior primeiro, e quem não teve aula no período continua no fim.
        const pa = a.frequencia.porcentagem;
        const pb = b.frequencia.porcentagem;
        if (pa == null || pb == null) {
          if (pa == null && pb == null) return a.nome.localeCompare(b.nome, 'pt-BR');
          return pa == null ? 1 : -1;
        }
        return pb - pa || a.nome.localeCompare(b.nome, 'pt-BR');
      }
      if (ordem === 'rec') {
        // Intervir, Acompanhar, Desafiar e quem não fez simulado; dentro da
        // faixa, a nota do último simulado, menor primeiro.
        const posicao = (x: Linha) =>
          x.notas.recomendacao ? ORDEM_DA_RECOMENDACAO.indexOf(x.notas.recomendacao) : ORDEM_DA_RECOMENDACAO.length;
        return (
          posicao(a) - posicao(b) ||
          (a.notas.ultimo?.nota ?? 0) - (b.notas.ultimo?.nota ?? 0) ||
          a.nome.localeCompare(b.nome, 'pt-BR')
        );
      }
      if (ordem === 'media') {
        const ma = a.notas.media ?? Number.POSITIVE_INFINITY;
        const mb = b.notas.media ?? Number.POSITIVE_INFINITY;
        return ma === mb ? a.nome.localeCompare(b.nome, 'pt-BR') : ma < mb ? -1 : 1;
      }
      return compararPorFrequencia(a, b);
    });

  const total = linhas.length;
  const periodo = mes ? nomeDoMes(mes) : ano ? `${diaEMes(ano.de)} a ${dataCompleta(ano.ate)}` : '';
  const algumFiltro = Boolean(busca || mes || faixaEscolhida || recEscolhida || materia || dimensaoFiltrada);

  return (
    <div className="tela csas-alunos">
      <SeletorDoRecorte />
      <div className="tela-cabecalho">
        <div>
          <h1 className="tela-titulo">Alunos</h1>
          {preparada && (
            <p className="tela-subtitulo">
              {`${recorteSas.nome} · ${total.toLocaleString('pt-BR')} ${total === 1 ? 'aluno' : 'alunos'}`}
              {dimensaoFiltrada ? ` · ${dimensaoFiltrada}` : ''}
              {periodo ? ` · frequência ${mes ? 'em' : 'de'} ${periodo}` : ''}
              {materia ? ` · ${materia}` : ''}
            </p>
          )}
        </div>
      </div>

      {freq.isPending || freq.isError || !preparada ? (
        <EstadoDaCarga
          carregando={freq.isPending}
          falhou={freq.isError}
          oQue={recorteSas.frases.aLista}
          tentarDeNovo={() => freq.refetch()}
        />
      ) : total === 0 ? (
        <Vazio frase={recorteSas.frases.semAluno} />
      ) : (
        <>
          <FaixaDeFiltros
            algumAtivo={algumFiltro}
            onLimpar={() => setParametros(ordem === 'freq' ? {} : { ordem }, { replace: true })}
            grupos={[
              {
                chave: 'busca',
                rotulo: 'Aluno',
                corpo: (
                  <Busca valor={busca} onChange={(v) => mudar('q', v)} placeholder="Buscar aluno pelo nome" />
                ),
              },
              {
                chave: 'periodo',
                rotulo: 'Período',
                corpo: (
                  <PillsUnica
                    opcoes={[
                      { valor: TODAS, label: 'Ano todo' },
                      ...preparada.meses.map((m) => ({ valor: m, label: maiuscula(nomeDoMes(m)) })),
                    ]}
                    selecionado={mes}
                    onSelecionar={(v) => mudar('mes', v)}
                  />
                ),
              },
              {
                chave: 'frequencia',
                rotulo: 'Frequência',
                corpo: (
                  <PillsUnica
                    opcoes={[
                      { valor: TODAS, label: `Todas · ${total}` },
                      ...ORDEM_DAS_FAIXAS_DE_FREQUENCIA.map((f) => ({
                        valor: f,
                        label: `${FAIXAS_DE_FREQUENCIA[f].nome} · ${faixas[f]}`,
                      })),
                    ]}
                    selecionado={faixaEscolhida}
                    onSelecionar={(v) => mudar('freq', v)}
                  />
                ),
              },
              temDimensao && {
                chave: 'dimensao',
                rotulo: dimensao.rotulo,
                corpo:
                  valoresDaDimensao.length <= PILULAS_ATE ? (
                    <PillsUnica
                      opcoes={[
                        { valor: TODAS, label: `Todas · ${total}` },
                        ...valoresDaDimensao.map(([v, n]) => ({ valor: v, label: `${v} · ${n}` })),
                      ]}
                      selecionado={dimensaoFiltrada}
                      onSelecionar={(v) => mudar(dimensao.parametro, v)}
                    />
                  ) : (
                    // Dezenas de escolas numa turma: em pílulas, a faixa viraria uma
                    // parede. A lista diz quantos alunos cada uma tem, como as pílulas.
                    <select
                      className="csas-filtros__lista"
                      aria-label={dimensao.rotulo}
                      value={dimensaoFiltrada}
                      onChange={(e) => mudar(dimensao.parametro, e.target.value)}
                    >
                      <option value={TODAS}>{`Todas · ${total}`}</option>
                      {valoresDaDimensao.map(([v, n]) => (
                        <option key={v} value={v}>{`${v} · ${n}`}</option>
                      ))}
                    </select>
                  ),
              },
              Boolean(sims.data) && {
                chave: 'recomendacao',
                rotulo: 'Recomendação',
                corpo: (
                  <PillsUnica
                    opcoes={[
                      { valor: TODAS, label: `Todas · ${total}` },
                      ...ORDEM_DA_RECOMENDACAO.map((r) => ({ valor: r, label: `${FAIXAS[r].nome} · ${recomendacoes[r]}` })),
                      ...(recomendacoes[SEM_SIMULADO]
                        ? [{ valor: SEM_SIMULADO, label: `Sem simulado · ${recomendacoes[SEM_SIMULADO]}` }]
                        : []),
                    ]}
                    selecionado={recEscolhida}
                    onSelecionar={(v) => mudar('rec', v)}
                  />
                ),
              },
              preparada.materias.length > 1 && {
                chave: 'materia',
                rotulo: 'Matéria',
                corpo: (
                  <PillsUnica
                    opcoes={[{ valor: TODAS, label: 'Todas' }, ...preparada.materias.map((m) => ({ valor: m, label: m }))]}
                    selecionado={materia}
                    onSelecionar={(v) => mudar('materia', v)}
                  />
                ),
              },
            ]}
          />

          <div className="csas-acima-da-tabela">
            <label className="csas-ordem">
              <span className="csas-texto-2">Ordenado por</span>
              <select value={ordem} onChange={(e) => mudar('ordem', e.target.value === 'freq' ? '' : e.target.value)}>
                {ORDENS.map((o) => (
                  <option key={o.valor} value={o.valor}>
                    {o.rotulo}
                  </option>
                ))}
              </select>
            </label>
            <span className="csas-texto-2">
              {visiveis.length === total ? `${total} alunos` : `${visiveis.length} de ${total} alunos`}
            </span>
          </div>

          <div className="csas-caixa">
            <table className="csas-tabela">
              <caption className="csas-oculto">{`Alunos · ${recorteSas.nome}`}</caption>
              <thead>
                <tr>
                  <th scope="col" className="csas-tabela__fixa">Aluno</th>
                  {temDimensao && <th scope="col">{dimensao.rotulo}</th>}
                  <th scope="col">
                    <span className="csas-tabela__cabeca-freq">
                      Frequência
                      <RotuloDoMinimo />
                    </span>
                  </th>
                  <th scope="col">Última aula</th>
                  <th scope="col">Simulados feitos</th>
                  <th scope="col">Média</th>
                  <th scope="col">Último simulado</th>
                  <th scope="col">Recomendação</th>
                </tr>
              </thead>
              <tbody>
                {visiveis.map((l) => {
                  const ficha = recorteSas.caminhoDaFicha(l.id);
                  return (
                    <tr key={l.id} className="csas-tabela__linha" onClick={() => navegar(ficha)}>
                      <th scope="row" className="csas-tabela__fixa csas-tabela__nome">
                        <Link to={ficha} onClick={(e) => e.stopPropagation()}>
                          {l.nome}
                        </Link>
                      </th>
                      {temDimensao && (
                        <td className="csas-texto-2 csas-tabela__dimensao" title={l.dimensao ?? undefined}>
                          {l.dimensao ?? '—'}
                        </td>
                      )}
                      <td>
                        <span className="csas-freq">
                          <BarraDeFrequencia porcentagem={l.frequencia.porcentagem} faixa={l.frequencia.faixa} />
                          <span className="csas-freq__pct">
                            {l.frequencia.porcentagem == null ? '—' : `${l.frequencia.porcentagem}%`}
                          </span>
                          <span className="csas-texto-2">
                            {l.frequencia.total ? textoDasAulas(l.frequencia) : 'sem aula no período'}
                          </span>
                          {l.frequencia.faixa === 'abaixo' && (
                            <span className="csas-distancia">{distanciaDoMinimo(l.frequencia.porcentagem)}</span>
                          )}
                        </span>
                      </td>
                      <td>{l.ultimaAula ? diaEMes(l.ultimaAula) : '—'}</td>
                      <td>{sims.data ? `${l.notas.feitos} de ${l.notas.listados}` : '…'}</td>
                      <td className="csas-tabela__media">{l.notas.media == null ? '—' : fmtDecimos(l.notas.media)}</td>
                      <td className="csas-sem-quebra">
                        {l.notas.ultimo ? `${fmtDecimos(l.notas.ultimo.nota)} (${l.notas.ultimo.numero}º)` : '—'}
                      </td>
                      <td>{sims.data ? <PilulaDaFaixaDaNota faixa={l.notas.recomendacao} /> : '…'}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
            {visiveis.length === 0 && <p className="csas-caixa__vazio">Nenhum aluno com esses filtros.</p>}
          </div>
          {sims.isError && (
            <p className="csas-texto-2">Os simulados não carregaram: as quatro últimas colunas ficaram sem dado.</p>
          )}
        </>
      )}
    </div>
  );
}
