import { Fragment, useMemo } from 'react';
import type { CSSProperties } from 'react';
import { Link } from 'react-router-dom';

import {
  aulasDepoisDe,
  aulasDoRecorte,
  celula,
  colunas as montarColunas,
  dataCompleta,
  diaEMes,
  dicaDaCelula,
  assistiu,
  distanciaDoMinimo,
  FAIXAS_DE_FREQUENCIA,
  forca,
  frequencia,
  NAO_CHAMADO,
  prepararTurma,
  presencaDoPrograma,
  recorteDoAno,
  textoDaDica,
  textoDaMedidaDesde,
  textoDasAulas,
  ultimaAulaAssistida,
} from '../../dominio/frequenciaSas';
import type { FaixaDeFrequencia, Frequencia } from '../../dominio/frequenciaSas';
import { emDecimos, FAIXAS, fmtDecimos, MATERIAS } from '../../dominio/notasSas';
import {
  dataDoSimulado,
  notasDoAluno,
  resultadosDoAluno,
  resumirSimulados,
  rotuloDoSimulado,
} from '../../dominio/simuladosSas';
import { GraficoDeSimulados } from './GraficoDeSimulados';
import {
  alvoDaDica,
  BarraDeFrequencia,
  DicaFlutuante,
  EstadoDaCarga,
  iniciais,
  PilulaDaFaixaDaNota,
  RotuloDoMinimo,
  useDica,
} from './pecasSas';
import { NOME_DA_REFERENCIA, useFrequenciaDoRecorte, useRecorteSas, useSimuladosDoRecorte } from './recorte';

// A ficha de um aluno SAS (docs/47 §14.2): frequência no ano, semana a semana e
// por matéria, os simulados, e à direita a recomendação, a faixa de frequência
// e o porquê de cada uma.
//
// Desafiar, Acompanhar e Intervir são só da NOTA (docs/47 §14.6): a
// recomendação é a faixa da nota do último simulado que o aluno fez, o mesmo
// que a capa da aba Notas dele abre. A faixa de frequência tem nome de faixa
// ("De 50% a 69%").
//
// O período da ficha é o ANO da turma (da primeira à última aula na conta), e
// não o recorte que a pessoa tinha na lista: a ficha é o retrato do aluno, e o
// cartão "Período" diz qual é.
//
// A referência muda com o recorte (`recorte.tsx`): na coordenação é a média da
// TURMA; no observador é o PROGRAMA inteiro — a presença de todos os alunos SAS
// e a média deles no simulado, só o número (docs/47 §15.4). A média dos alunos
// do observador numa escola seria de dois ou três alunos, e diria mais de cada
// um deles do que de uma turma.

function motivo(faixa: FaixaDeFrequencia, f: Frequencia, periodo: string): string {
  if (faixa === 'abaixo') {
    return `Frequência de ${f.porcentagem}% ${periodo}, abaixo do mínimo de 50%. Assistiu a ${f.assistiu} das ${f.total} aulas.`;
  }
  if (faixa === 'entre') {
    return `Frequência de ${f.porcentagem}% ${periodo}: cumpre o mínimo de 50%, mas está abaixo de 70%.`;
  }
  return `Frequência de ${f.porcentagem}% ${periodo}, de 70% ou mais.`;
}

function media(valores: number[]): number | null {
  return valores.length ? Math.round(valores.reduce((s, v) => s + v, 0) / valores.length) : null;
}

export function FichaDoAlunoSas() {
  const recorteSas = useRecorteSas();
  const alunoId = recorteSas.item;
  const freq = useFrequenciaDoRecorte();
  const sims = useSimuladosDoRecorte();
  const { dica, abrir, fechar } = useDica();
  const preparada = useMemo(() => (freq.data ? prepararTurma(freq.data) : null), [freq.data]);
  const comPrograma = recorteSas.referencia === 'programa';
  const nomeDaReferenciaDaFrequencia = comPrograma ? 'presença do programa' : 'média da turma';
  const nomeDaReferenciaDoSimulado = comPrograma ? NOME_DA_REFERENCIA.programa : 'média da turma';

  const aluno = useMemo(
    () => (preparada && alunoId ? (preparada.alunos.find((a) => a.id === alunoId) ?? null) : null),
    [preparada, alunoId],
  );

  const ficha = useMemo(() => {
    if (!preparada || !aluno) return null;
    const ano = recorteDoAno(preparada);
    if (!ano) return null;
    const indices = aulasDoRecorte(preparada, ano);
    const doAluno = frequencia(aluno.presencas, indices);
    const daTurma = preparada.alunos.map((a) => frequencia(a.presencas, indices)).filter((f) => f.total > 0);
    const porMateria = preparada.materias.map((m) => {
      const ix = aulasDoRecorte(preparada, { ...ano, materia: m });
      const deTodos = preparada.alunos.map((a) => frequencia(a.presencas, ix)).filter((f) => f.total > 0);
      return {
        materia: m,
        frequencia: frequencia(aluno.presencas, ix),
        mediaDaTurma: comPrograma
          ? presencaDoPrograma(preparada, ix)
          : media(deTodos.map((f) => (f.assistiu * 100) / f.total)),
      };
    });
    const semanas = montarColunas(preparada, ano, 'semana');
    const tiraDuvidas = preparada.aulas.filter(
      (a) => a.tipo === 'tira_duvidas' && aluno.presencas[a.indice] !== NAO_CHAMADO,
    );
    const primeiraChamada = preparada.aulas.find((a) => a.naConta && aluno.presencas[a.indice] !== NAO_CHAMADO);
    const ultima = ultimaAulaAssistida(preparada, aluno.presencas);
    return {
      base: preparada,
      ano,
      doAluno,
      mediaDaTurma: comPrograma
        ? presencaDoPrograma(preparada, indices)
        : media(daTurma.map((f) => (f.assistiu * 100) / f.total)),
      porMateria,
      semanas,
      tiraDuvidas: {
        assistiu: tiraDuvidas.filter((a) => assistiu(aluno.presencas[a.indice])).length,
        total: tiraDuvidas.length,
      },
      desde: primeiraChamada && primeiraChamada.dia > ano.de ? primeiraChamada.dia : null,
      ultima: ultima == null ? null : preparada.aulas[ultima],
      depois: ultima == null ? 0 : aulasDepoisDe(preparada, aluno.presencas, ultima),
    };
  }, [preparada, aluno, comPrograma]);

  const simulados = useMemo(() => {
    if (!sims.data || !alunoId) return null;
    const resumo = resumirSimulados(sims.data);
    const doAluno = resultadosDoAluno(sims.data, alunoId);
    const notas = notasDoAluno([...doAluno.values()]);
    const ultimoFeito = notas.ultimo ? (resumo.find((s) => s.numero === notas.ultimo?.numero) ?? null) : null;
    // Os simulados em que estava listado DEPOIS do último que fez: faltou a eles,
    // e a recomendação continua no último que fez.
    const faltouDepois = [...doAluno.values()]
      .filter((r) => r.situacao === 'faltou' && r.numero > (notas.ultimo?.numero ?? 0))
      .map((r) => r.numero)
      .sort((a, b) => a - b);
    return { linhas: resumo.map((s) => ({ s, r: doAluno.get(s.numero) ?? null })), notas, ultimoFeito, faltouDepois };
  }, [sims.data, alunoId]);

  if (freq.isPending || freq.isError) {
    return (
      <div className="tela">
        <EstadoDaCarga carregando={freq.isPending} falhou={freq.isError} oQue="a ficha" tentarDeNovo={() => freq.refetch()} />
      </div>
    );
  }

  if (!aluno) {
    return (
      <div className="tela">
        <div className="csas-vazio">
          <p className="csas-vazio__frase">{recorteSas.frases.alunoFora}</p>
          <Link className="csas-link" to={recorteSas.caminho('alunos')}>
            {recorteSas.frases.verAlunos}
          </Link>
        </div>
      </div>
    );
  }

  const cabeca = (
    <div className="csas-ficha__cabeca">
      <span className="csas-ficha__avatar" aria-hidden="true">
        {iniciais(aluno.nome)}
      </span>
      <div className="csas-ficha__nome">
        <h1 className="tela-titulo">{aluno.nome}</h1>
        <p className="tela-subtitulo">
          {/* A turma (coordenação) e a escola, ou a escola e a turma (observador). */}
          {recorteSas.dimensao.valor(aluno) ? `${recorteSas.nome} · ${recorteSas.dimensao.valor(aluno)}` : recorteSas.nome}
          {ficha?.desde ? ` · chamado para as aulas desde ${diaEMes(ficha.desde)}` : ''}
        </p>
      </div>
    </div>
  );

  if (!ficha) {
    return (
      <div className="tela csas-ficha">
        {cabeca}
        <div className="csas-vazio">
          <p className="csas-vazio__frase">{recorteSas.frases.semAula}</p>
        </div>
      </div>
    );
  }

  const { base, ano, doAluno, porMateria, semanas, tiraDuvidas, ultima, depois } = ficha;
  const medidaDesde = textoDaMedidaDesde(base.gravacaoMedidaDesde);
  const periodo = `entre ${diaEMes(ano.de)} e ${diaEMes(ano.ate)}`;
  const mesesVistos = new Set<string>();

  return (
    <div className="tela csas-ficha">
      <div className="csas-ficha__grade">
        <div className="csas-ficha__principal">
          {cabeca}

          <section className="csas-secao" aria-labelledby="csas-ficha-freq">
            <h2 className="csas-olho" id="csas-ficha-freq">Frequência no período</h2>
            <div className="csas-ficha__numero">
              <span className="csas-magnitude">{doAluno.porcentagem == null ? '—' : `${doAluno.porcentagem}%`}</span>
              {doAluno.faixa === 'abaixo' && (
                <span className="csas-distancia">{`${distanciaDoMinimo(doAluno.porcentagem)} do mínimo`}</span>
              )}
            </div>
            <p className="csas-ficha__contexto">
              {doAluno.total ? textoDasAulas(doAluno) : 'Não foi chamado para nenhuma aula do período'}
              {ficha.mediaDaTurma != null && (
                <span className="csas-referencia">{` · ${nomeDaReferenciaDaFrequencia} ${ficha.mediaDaTurma}%`}</span>
              )}
            </p>

            {/* biome-ignore lint/a11y/useKeyWithMouseEvents: a dica é só do mouse; cada semana leva o mesmo texto no aria-label, que é o que o leitor de tela lê. */}
            <div
              className="csas-faixa-semanal"
              onMouseOver={(e) => {
                const alvo = alvoDaDica(e);
                const coluna = alvo ? semanas[Number(alvo.dataset.coluna)] : undefined;
                if (alvo && coluna) abrir(alvo, dicaDaCelula(base, aluno, coluna, 'semana', null));
              }}
              onMouseLeave={fechar}
            >
              <div className="csas-faixa-semanal__celulas" style={{ '--csas-semanas': semanas.length } as CSSProperties}>
                {semanas.map((c, i) => {
                  const cel = celula(aluno.presencas, c);
                  let classe = `csas-celula--${cel.tipo}`;
                  let estilo: CSSProperties | undefined;
                  if (cel.tipo === 'valor') {
                    const f = forca(cel.assistiu, cel.total);
                    classe = f.preenchida ? 'csas-celula--cheia' : 'csas-celula--vazada';
                    if (cel.gravacao > 0) classe += ' csas-celula--com-gravacao';
                    estilo = (
                      f.preenchida
                        ? ({ '--csas-mistura': `${Math.round(f.quanto * 100)}%` } as CSSProperties)
                        : ({ '--csas-traco': `${(1.5 + f.quanto * 1.5).toFixed(2)}px` } as CSSProperties)
                    );
                  }
                  return (
                    <span
                      key={c.chave}
                      role="img"
                      className={`csas-celula csas-celula--faixa ${classe}`}
                      style={estilo}
                      data-dica=""
                      data-coluna={i}
                      aria-label={textoDaDica(dicaDaCelula(base, aluno, c, 'semana', null))}
                    />
                  );
                })}
              </div>
              <div className="csas-faixa-semanal__meses" style={{ '--csas-semanas': semanas.length } as CSSProperties} aria-hidden="true">
                {semanas.map((c) => {
                  const novo = !mesesVistos.has(c.mes);
                  mesesVistos.add(c.mes);
                  return <span key={c.chave}>{novo ? rotuloDoMes(c.mes) : ''}</span>;
                })}
              </div>
            </div>

            <div className="csas-ficha__materias">
              <span />
              <span className="csas-ficha__minimo">
                <RotuloDoMinimo />
              </span>
              <span />
              <span />
              {porMateria.map((m) => (
                <Fragment key={m.materia}>
                  <span className="csas-ficha__materia">{m.materia}</span>
                  <span className="csas-ficha__barra">
                    <BarraDeFrequencia porcentagem={m.frequencia.porcentagem} faixa={m.frequencia.faixa} larga />
                    {m.mediaDaTurma != null && (
                      <span className="csas-ficha__media" style={{ left: `${m.mediaDaTurma}%` }} aria-hidden="true" />
                    )}
                  </span>
                  <span className="csas-ficha__pct">
                    {m.frequencia.porcentagem == null ? '—' : `${m.frequencia.porcentagem}%`}
                  </span>
                  <span className="csas-texto-2">{m.frequencia.total ? textoDasAulas(m.frequencia) : 'sem aula'}</span>
                </Fragment>
              ))}
            </div>
            <p className="csas-secao__rodape csas-ficha__legenda">
              <span className="csas-ficha__media-amostra" aria-hidden="true" />
              {`${nomeDaReferenciaDaFrequencia} na matéria`}
            </p>
          </section>

          <section className="csas-secao" aria-labelledby="csas-ficha-sims">
            <h2 className="csas-olho" id="csas-ficha-sims">Simulados</h2>
            {sims.isPending ? (
              <p className="csas-texto-2">Carregando os simulados…</p>
            ) : sims.isError || !simulados ? (
              <p className="csas-texto-2">Não deu para carregar os simulados agora.</p>
            ) : simulados.linhas.length === 0 ? (
              <p className="csas-texto-2">Ainda não houve simulado.</p>
            ) : (
              <>
                <GraficoDeSimulados
                  titulo={`Notas de ${aluno.nome} nos simulados, com a ${nomeDaReferenciaDoSimulado}`}
                  nomeDaSerie={aluno.nome}
                  nomeDaReferencia={nomeDaReferenciaDoSimulado}
                  pontos={simulados.linhas.map(({ s, r }) => {
                    const nota = r?.situacao === 'fez' && r.nota != null ? emDecimos(r.nota) : null;
                    const referencia = comPrograma ? s.mediaDasDuasTurmas : s.media;
                    return {
                      chave: String(s.numero),
                      rotulo: rotuloDoSimulado(s),
                      valor: nota,
                      referencia,
                      ausencia: r?.situacao === 'faltou' ? 'faltou' : r ? null : 'não listado',
                      dica: {
                        titulo: `${s.numero}º simulado · ${dataDoSimulado(s)}`,
                        linhas: [
                          {
                            texto:
                              nota != null
                                ? `Nota: ${fmtDecimos(nota)}`
                                : r?.situacao === 'faltou'
                                  ? 'Faltou'
                                  : 'Não estava listado neste simulado',
                          },
                          {
                            texto: `${comPrograma ? 'Média do programa' : 'Média da turma'}: ${referencia == null ? '—' : fmtDecimos(referencia)}`,
                            apagada: true,
                          },
                        ],
                      },
                    };
                  })}
                />
                <div className="csas-caixa csas-caixa--sem-borda">
                  <table className="csas-tabela csas-tabela--compacta">
                    <caption className="csas-oculto">Nota e acertos por matéria em cada simulado</caption>
                    <thead>
                      <tr>
                        <th scope="col">Matéria</th>
                        {simulados.linhas.map(({ s }) => (
                          <th key={s.numero} scope="col" className="csas-num">
                            {rotuloDoSimulado(s)}
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      <tr>
                        <th scope="row" className="csas-forte">Nota</th>
                        {simulados.linhas.map(({ s, r }) => (
                          <td key={s.numero} className={`csas-num${r?.situacao === 'fez' ? ' csas-forte' : ' csas-texto-2'}`}>
                            {r?.situacao === 'fez' && r.nota != null ? fmtDecimos(emDecimos(r.nota)) : r ? 'faltou' : '—'}
                          </td>
                        ))}
                      </tr>
                      {MATERIAS.map((m) => (
                        <tr key={m.nome}>
                          <th scope="row">{m.nome}</th>
                          {simulados.linhas.map(({ s, r }) => {
                            const x = r?.materias.find((y) => y.materia === m.nome);
                            return (
                              <td key={s.numero} className={`csas-num${x ? '' : ' csas-texto-2'}`}>
                                {x ? `${x.acertos} de ${x.questoes}` : r?.situacao === 'faltou' ? 'faltou' : '—'}
                              </td>
                            );
                          })}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </>
            )}
          </section>
        </div>

        <div className="csas-ficha__lado">
          <section className="csas-secao csas-secao--lado">
            <h2 className="csas-olho">Recomendação</h2>
            {!simulados ? (
              <p className="csas-texto-2">
                {sims.isPending ? 'Carregando os simulados…' : 'Não deu para carregar os simulados agora.'}
              </p>
            ) : (
              <>
                <PilulaDaFaixaDaNota faixa={simulados.notas.recomendacao} grande />
                <p className="csas-ficha__motivo">
                  {simulados.notas.ultimo && simulados.notas.recomendacao
                    ? `Nota ${fmtDecimos(simulados.notas.ultimo.nota)} no ${simulados.notas.ultimo.numero}º simulado${
                        simulados.ultimoFeito ? ` (${dataDoSimulado(simulados.ultimoFeito)})` : ''
                      }, o último que fez: ${FAIXAS[simulados.notas.recomendacao].regra}.`
                    : simulados.notas.listados
                      ? `Sem recomendação: faltou ${simulados.notas.listados === 1 ? 'ao simulado em que estava listado' : `aos ${simulados.notas.listados} simulados em que estava listado`}.`
                      : 'Sem recomendação: não estava listado em nenhum simulado.'}
                </p>
                {simulados.notas.ultimo && simulados.faltouDepois.length > 0 && (
                  <p className="csas-texto-2">
                    {`Depois dele, faltou ${juntarOrdinais(simulados.faltouDepois)}.`}
                  </p>
                )}
                <p className="csas-texto-2">
                  Pela nota do último simulado que fez, a mesma faixa que ele vê na aba Notas.
                </p>
              </>
            )}
          </section>
          <section className="csas-secao csas-secao--lado">
            <h2 className="csas-olho">Faixa de frequência</h2>
            <div className="csas-ficha__grande">
              {doAluno.faixa ? FAIXAS_DE_FREQUENCIA[doAluno.faixa].nome : 'sem aula'}
            </div>
            <p className="csas-ficha__motivo">
              {doAluno.faixa
                ? motivo(doAluno.faixa, doAluno, periodo)
                : 'O aluno não foi chamado para nenhuma aula do período.'}
            </p>
          </section>
          <section className="csas-secao csas-secao--lado">
            <h2 className="csas-olho">Última aula assistida</h2>
            <div className="csas-ficha__grande">{ultima ? `${diaEMes(ultima.dia)} · ${ultima.materia}` : 'nenhuma'}</div>
            <p className="csas-texto-2">
              {!ultima
                ? 'Não assistiu a nenhuma aula do período.'
                : depois === 0
                  ? 'Foi a última aula do período.'
                  : `Não assistiu a nenhuma das ${depois} ${depois === 1 ? 'aula seguinte' : 'aulas seguintes'}.`}
            </p>
          </section>
          <section className="csas-secao csas-secao--lado">
            <h2 className="csas-olho">Período</h2>
            <div className="csas-ficha__grande csas-ficha__grande--menor">{`${diaEMes(ano.de)} – ${dataCompleta(ano.ate)}`}</div>
            <p className="csas-texto-2">
              {`${doAluno.total} ${doAluno.total === 1 ? 'aula ao vivo contada' : 'aulas ao vivo contadas'}. `}
              {tiraDuvidas.total
                ? `Tira-dúvidas fica fora da conta: assistiu a ${tiraDuvidas.assistiu} de ${tiraDuvidas.total}.`
                : 'Tira-dúvidas fica fora da conta.'}
              {medidaDesde && ` ${medidaDesde}`}
            </p>
          </section>
        </div>
      </div>
      <DicaFlutuante dica={dica} />
    </div>
  );
}

/** [4, 5] → "ao 4º e ao 5º". */
function juntarOrdinais(numeros: number[]): string {
  const partes = numeros.map((n) => `ao ${n}º`);
  return partes.length > 1 ? `${partes.slice(0, -1).join(', ')} e ${partes[partes.length - 1]}` : partes[0];
}

const MESES_CURTOS = ['jan', 'fev', 'mar', 'abr', 'mai', 'jun', 'jul', 'ago', 'set', 'out', 'nov', 'dez'];

function rotuloDoMes(mes: string): string {
  return MESES_CURTOS[Number(mes.slice(5, 7)) - 1];
}
