import { useMemo } from 'react';
import type { CSSProperties, MouseEvent as EventoDoMouse } from 'react';
import { Link, useSearchParams } from 'react-router-dom';

import { PillsUnica, RangeDatas } from '../../componentes/ui/filtros/BarraFiltros';
import {
  aulasDoRecorte,
  celula,
  colunas as montarColunas,
  compararPorFrequencia,
  contarFaixas,
  dataCompleta,
  dicaDaCelula,
  distanciaDoMinimo,
  FAIXAS_DE_FREQUENCIA,
  forca,
  frequencia,
  gruposDeColunas,
  prepararTurma,
  presencaDoPrograma,
  recorteDoAno,
  textoDaDica,
  textoDaMedidaDesde,
  textoDasAulas,
} from '../../dominio/frequenciaSas';
import type { Agrupamento, Celula, Coluna, Recorte } from '../../dominio/frequenciaSas';
import {
  alvoDaDica,
  DicaFlutuante,
  EstadoDaCarga,
  FaixaDeFiltros,
  useDica,
  Vazio,
} from './pecasSas';
import { SeletorDoRecorte, useFrequenciaDoRecorte, useRecorteSas } from './recorte';

// A frequência nas aulas ao vivo, aluno por aluno (docs/47 §14.2): uma linha por
// aluno, uma coluna por dia, semana ou mês, e a frequência no período à direita.
// É a tela do requisito "engajamento por dia, semana, mês e intervalo, com
// filtro de quem não cumpriu o mínimo".
//
// O desenho tinha um quarto modo, "Intervalo", que abria um calendário. Aqui o
// intervalo é o campo de período, sempre visível, e vale para os três modos —
// é a faixa de filtros do resto da coordenação (`BarraFiltros`), e o
// calendário próprio seria a segunda maneira de escolher data no sistema.
//
// Tudo o que a pessoa escolhe mora no endereço: o cartão do Painel abre esta
// tela já em "só abaixo do mínimo" e no mês dele.
//
// O filtro a mais é o da dimensão do recorte (`recorte.tsx`): a escola na
// coordenação, a turma no observador. No observador, o resumo diz também a
// presença do programa no período — a referência dele, só o número.

const AGRUPAMENTOS: ReadonlyArray<{ valor: Agrupamento; label: string }> = [
  { valor: 'dia', label: 'Dia' },
  { valor: 'semana', label: 'Semana' },
  { valor: 'mes', label: 'Mês' },
];

const TODAS = '';
const DIA = /^\d{4}-\d{2}-\d{2}$/;

/**
 * A célula da grade: vazada abaixo do mínimo, preenchida acima, hachurada sem
 * aula. O miolo marca que alguma aula da célula foi pela gravação (docs/50): a
 * intensidade continua dizendo a fração, e o miolo, que teve gravação nela.
 */
function estiloDaCelula(cel: Celula): { classe: string; estilo: CSSProperties } {
  const f = forca(cel.assistiu, cel.total);
  const miolo = cel.gravacao > 0 ? ' csas-celula--com-gravacao' : '';
  if (f.preenchida) {
    return {
      classe: `csas-celula--cheia${miolo}`,
      estilo: { '--csas-mistura': `${Math.round(f.quanto * 100)}%` } as CSSProperties,
    };
  }
  return {
    classe: `csas-celula--vazada${miolo}`,
    estilo: { '--csas-traco': `${(1.5 + f.quanto * 1.5).toFixed(2)}px` } as CSSProperties,
  };
}

export function AulasDaTurmaSas() {
  const recorteSas = useRecorteSas();
  const [parametros, setParametros] = useSearchParams();
  const freq = useFrequenciaDoRecorte();
  const preparada = useMemo(() => (freq.data ? prepararTurma(freq.data) : null), [freq.data]);
  const { dica, abrir, fechar } = useDica();

  const modo = (AGRUPAMENTOS.some((a) => a.valor === parametros.get('modo')) ? parametros.get('modo') : 'semana') as Agrupamento;
  const soAbaixo = parametros.get('abaixo') === '1';
  const materiaEscolhida = parametros.get('materia') ?? TODAS;
  const { dimensao } = recorteSas;
  const dimensaoEscolhida = parametros.get(dimensao.parametro) ?? TODAS;

  function mudar(valores: Record<string, string | null>) {
    const proximos = new URLSearchParams(parametros);
    for (const [chave, valor] of Object.entries(valores)) {
      if (valor) proximos.set(chave, valor);
      else proximos.delete(chave);
    }
    setParametros(proximos, { replace: true });
  }

  const ano = preparada ? recorteDoAno(preparada) : null;
  const materia = preparada?.materias.includes(materiaEscolhida) ? materiaEscolhida : TODAS;
  const recorte = useMemo((): Recorte | null => {
    if (!ano) return null;
    const pedidoDe = parametros.get('de') ?? '';
    const pedidoAte = parametros.get('ate') ?? '';
    let de = DIA.test(pedidoDe) ? pedidoDe : ano.de;
    let ate = DIA.test(pedidoAte) ? pedidoAte : ano.ate;
    if (de > ate) [de, ate] = [ate, de];
    return { de, ate, materia: materia || null };
  }, [ano, parametros, materia]);

  const grade = useMemo(() => {
    if (!preparada || !recorte) return null;
    const indices = aulasDoRecorte(preparada, recorte);
    const lista = montarColunas(preparada, recorte, modo);
    const valores = [...new Set(preparada.alunos.map((a) => dimensao.valor(a)).filter((v): v is string => Boolean(v)))]
      .sort((x, y) => x.localeCompare(y, 'pt-BR', { numeric: true }));
    const naDimensao = valores.includes(dimensaoEscolhida) ? dimensaoEscolhida : TODAS;
    const linhas = preparada.alunos
      .filter((a) => !naDimensao || dimensao.valor(a) === naDimensao)
      .map((a) => ({ ...a, frequencia: frequencia(a.presencas, indices) }))
      .sort(compararPorFrequencia);
    return {
      indices,
      colunas: lista,
      grupos: gruposDeColunas(lista),
      linhas,
      faixas: contarFaixas(linhas.map((l) => l.frequencia)),
      valoresDaDimensao: valores,
      naDimensao,
      programa: presencaDoPrograma(preparada, indices),
    };
  }, [preparada, recorte, modo, dimensao, dimensaoEscolhida]);

  function mostrarDica(e: EventoDoMouse) {
    if (!preparada || !grade || !recorte) return;
    const alvo = alvoDaDica(e);
    if (!alvo) return;
    const aluno = grade.linhas[Number(alvo.dataset.linha)];
    const coluna: Coluna | undefined = grade.colunas[Number(alvo.dataset.coluna)];
    if (!aluno || !coluna) return;
    abrir(alvo, dicaDaCelula(preparada, aluno, coluna, modo, recorte.materia));
  }

  const linhasVisiveis = grade ? grade.linhas.filter((l) => !soAbaixo || l.frequencia.faixa === 'abaixo') : [];
  const medidaDesde = textoDaMedidaDesde(preparada?.gravacaoMedidaDesde ?? null);
  const doRecorte = materia ? ` de ${materia}` : '';

  return (
    <div className="tela csas-aulas">
      <SeletorDoRecorte />
      <div className="tela-cabecalho">
        <div>
          <h1 className="tela-titulo">Frequência nas aulas</h1>
          {recorte && (
            <p className="tela-subtitulo">
              {`${recorteSas.nome}${grade?.naDimensao ? ` · ${grade.naDimensao}` : ''} · aulas ao vivo${doRecorte} de ${dataCompleta(recorte.de)} a ${dataCompleta(recorte.ate)}`}
            </p>
          )}
        </div>
      </div>

      {freq.isPending || freq.isError || !preparada ? (
        <EstadoDaCarga
          carregando={freq.isPending}
          falhou={freq.isError}
          oQue={recorteSas.frases.aFrequencia}
          tentarDeNovo={() => freq.refetch()}
        />
      ) : !ano || !recorte || !grade ? (
        <Vazio frase={recorteSas.frases.semAula} />
      ) : (
        <>
          <FaixaDeFiltros
            algumAtivo={Boolean(
              materia || soAbaixo || grade.naDimensao || recorte.de !== ano.de || recorte.ate !== ano.ate,
            )}
            onLimpar={() => setParametros(modo === 'semana' ? {} : { modo }, { replace: true })}
            grupos={[
              {
                chave: 'agrupar',
                rotulo: 'Agrupar por',
                corpo: (
                  <PillsUnica
                    opcoes={[...AGRUPAMENTOS]}
                    selecionado={modo}
                    onSelecionar={(v) => mudar({ modo: v === 'semana' ? null : v })}
                  />
                ),
              },
              {
                chave: 'periodo',
                rotulo: 'Período',
                corpo: (
                  <RangeDatas
                    inicio={recorte.de}
                    fim={recorte.ate}
                    onChange={({ inicio, fim }) =>
                      mudar({
                        de: inicio && inicio !== ano.de ? inicio : null,
                        ate: fim && fim !== ano.ate ? fim : null,
                      })
                    }
                  />
                ),
              },
              {
                chave: 'mostrar',
                rotulo: 'Mostrar',
                corpo: (
                  <button
                    type="button"
                    className={`pill${soAbaixo ? ' is-active' : ''}`}
                    aria-pressed={soAbaixo}
                    onClick={() => mudar({ abaixo: soAbaixo ? null : '1' })}
                  >
                    Só quem está abaixo do mínimo
                  </button>
                ),
              },
              grade.valoresDaDimensao.length > 0 && {
                chave: 'dimensao',
                rotulo: dimensao.rotulo,
                corpo:
                  grade.valoresDaDimensao.length <= 4 ? (
                    <PillsUnica
                      opcoes={[
                        { valor: TODAS, label: 'Todas' },
                        ...grade.valoresDaDimensao.map((v) => ({ valor: v, label: v })),
                      ]}
                      selecionado={grade.naDimensao}
                      onSelecionar={(v) => mudar({ [dimensao.parametro]: v || null })}
                    />
                  ) : (
                    <select
                      className="csas-filtros__lista"
                      aria-label={dimensao.rotulo}
                      value={grade.naDimensao}
                      onChange={(e) => mudar({ [dimensao.parametro]: e.target.value || null })}
                    >
                      <option value={TODAS}>Todas</option>
                      {grade.valoresDaDimensao.map((v) => (
                        <option key={v} value={v}>
                          {v}
                        </option>
                      ))}
                    </select>
                  ),
              },
              preparada.materias.length > 1 && {
                chave: 'materia',
                rotulo: 'Matéria',
                corpo: (
                  <PillsUnica
                    opcoes={[{ valor: TODAS, label: 'Todas' }, ...preparada.materias.map((m) => ({ valor: m, label: m }))]}
                    selecionado={materia}
                    onSelecionar={(v) => mudar({ materia: v || null })}
                  />
                ),
              },
            ]}
          />

          <p className="csas-resumo">
            {`${grade.faixas.abaixo} ${FAIXAS_DE_FREQUENCIA.abaixo.regra} · ${grade.faixas.entre} ${FAIXAS_DE_FREQUENCIA.entre.regra} · ${grade.faixas.acima} ${FAIXAS_DE_FREQUENCIA.acima.regra}`}
            {grade.faixas.semAula ? ` · ${grade.faixas.semAula} sem aula no período` : ''}
            {` · ${grade.indices.length} ${grade.indices.length === 1 ? 'aula' : 'aulas'} na conta`}
            {grade.programa != null && (
              <span className="csas-referencia">{` · presença do programa todo no período: ${grade.programa}%`}</span>
            )}
          </p>
          {medidaDesde && <p className="csas-texto-2 csas-nota-da-gravacao">{medidaDesde}</p>}

          <div className="csas-acima-da-tabela">
            <span className="csas-texto-2">
              Ordenado por <strong className="csas-forte">frequência no período, menor primeiro</strong>
            </span>
            <span className="csas-legenda">
              <span className="csas-legenda__item">
                <span className="csas-celula csas-celula--cheia" style={{ '--csas-mistura': '100%' } as CSSProperties} aria-hidden="true" />
                assistiu a 50% ou mais
              </span>
              <span className="csas-legenda__item" title={medidaDesde ?? undefined}>
                <span
                  className="csas-celula csas-celula--cheia csas-celula--com-gravacao"
                  style={{ '--csas-mistura': '100%' } as CSSProperties}
                  aria-hidden="true"
                />
                com aula pela gravação
              </span>
              <span className="csas-legenda__item">
                <span className="csas-celula csas-celula--vazada" style={{ '--csas-traco': '3px' } as CSSProperties} aria-hidden="true" />
                abaixo de 50%
              </span>
              {modo !== 'dia' && (
                <span className="csas-legenda__item">
                  <span className="csas-celula csas-celula--sem-aula" aria-hidden="true" />
                  sem aula
                </span>
              )}
              <span className="csas-legenda__item">
                <span className="csas-celula csas-celula--nao-chamado" aria-hidden="true" />
                não foi chamado
              </span>
              <span className="csas-legenda__item csas-texto-2">Tira-dúvidas fica fora da conta</span>
            </span>
          </div>

          {grade.colunas.length === 0 ? (
            <Vazio frase={`Nenhuma aula${doRecorte} neste período.`} />
          ) : (
            <div className="csas-caixa csas-caixa--grade">
              <table className="csas-grade">
                <caption className="csas-oculto">Presença de cada aluno por período</caption>
                <thead>
                  <tr>
                    <th scope="col" rowSpan={2} className="csas-grade__aluno">
                      Aluno
                    </th>
                    {grade.grupos.map((g) => (
                      <th key={g.mes} scope="colgroup" colSpan={g.colunas} className="csas-grade__mes">
                        {g.rotulo}
                      </th>
                    ))}
                    <th scope="col" rowSpan={2} className="csas-grade__total">
                      Frequência no período
                    </th>
                  </tr>
                  <tr>
                    {grade.colunas.map((c, i) => (
                      <th
                        key={c.chave}
                        scope="col"
                        className={`csas-grade__coluna csas-grade__coluna--${modo}${
                          i === 0 || grade.colunas[i - 1].mes !== c.mes ? ' is-primeira-do-mes' : ''
                        }`}
                      >
                        <span className="csas-grade__rotulo">{c.rotulo}</span>
                        <span className="csas-grade__detalhe">{c.detalhe}</span>
                      </th>
                    ))}
                  </tr>
                </thead>
                {/* biome-ignore lint/a11y/useKeyWithMouseEvents: a dica é só do mouse. Cada célula leva o mesmo texto no aria-label, e torná-las focáveis poria de 6 a 30 mil paradas de Tab entre o filtro e o fim da tela. */}
                <tbody onMouseOver={mostrarDica} onMouseLeave={fechar}>
                  {linhasVisiveis.map((l) => {
                    const posicao = grade.linhas.indexOf(l);
                    return (
                      <tr key={l.id}>
                        <th scope="row" className="csas-grade__aluno">
                          <Link to={recorteSas.caminhoDaFicha(l.id)}>{l.nome}</Link>
                        </th>
                        {grade.colunas.map((c, i) => {
                          const cel = celula(l.presencas, c);
                          const { classe, estilo } =
                            cel.tipo === 'valor'
                              ? estiloDaCelula(cel)
                              : { classe: `csas-celula--${cel.tipo}`, estilo: undefined };
                          return (
                            <td
                              key={c.chave}
                              className={i === 0 || grade.colunas[i - 1].mes !== c.mes ? 'is-primeira-do-mes' : undefined}
                            >
                              <span
                                role="img"
                                className={`csas-celula csas-celula--${modo} ${classe}`}
                                style={estilo}
                                data-dica=""
                                data-linha={posicao}
                                data-coluna={i}
                                aria-label={textoDaDica(dicaDaCelula(preparada, l, c, modo, recorte.materia))}
                              />
                            </td>
                          );
                        })}
                        <td className="csas-grade__total">
                          <span className="csas-grade__total-conteudo">
                            <span className="csas-freq__pct">
                              {l.frequencia.porcentagem == null ? '—' : `${l.frequencia.porcentagem}%`}
                            </span>
                            <span className="csas-texto-2 csas-grade__aulas">
                              {l.frequencia.total ? textoDasAulas(l.frequencia) : 'sem aula'}
                            </span>
                            {l.frequencia.faixa === 'abaixo' && (
                              <span className="csas-distancia">{distanciaDoMinimo(l.frequencia.porcentagem)}</span>
                            )}
                          </span>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
              {linhasVisiveis.length === 0 && (
                <p className="csas-caixa__vazio">Ninguém abaixo do mínimo com esses filtros.</p>
              )}
            </div>
          )}
          <DicaFlutuante dica={dica} />
        </>
      )}
    </div>
  );
}
