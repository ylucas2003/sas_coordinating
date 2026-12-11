import { useMemo } from 'react';
import { Link } from 'react-router-dom';

import {
  aulasDoRecorte,
  dataCompleta,
  diaEMes,
  diasDoMes,
  distanciaDoMinimo,
  frequencia,
  nomeDoMes,
  prepararTurma,
  presencaDoPrograma,
  textoDasAulas,
  ultimaAulaAssistida,
} from '../../dominio/frequenciaSas';
import { FAIXAS } from '../../dominio/notasSas';
import type { Faixa } from '../../dominio/notasSas';
import { notasDoAluno, resultadosDoAluno, resumirSimulados } from '../../dominio/simuladosSas';
import {
  BarraDeFrequencia,
  EstadoDaCarga,
  RotuloDoMinimo,
  Vazio,
} from './pecasSas';
import { SeletorDoRecorte, useFrequenciaDoRecorte, useRecorteSas, useSimuladosDoRecorte } from './recorte';

// O Painel de uma turma SAS (docs/47 §14.2): três perguntas e a lista de quem
// está abaixo do mínimo agora, no desenho "Coordenação SAS" (Claude Design,
// 10/12/2026). O mesmo Painel é o do observador, nos alunos dele numa escola
// (docs/47 §15.4): o recorte (`recorte.tsx`) diz de quem são os alunos.
//
// Desafiar, Acompanhar e Intervir são só da NOTA (docs/47 §14.6): o cartão da
// recomendação divide a turma pela nota do último simulado que cada um fez
// (`notasDoAluno().recomendacao`), e o da frequência e a lista de baixo falam
// em mínimo e porcentagem, nunca nessas palavras.
//
// O mês do Painel é o ÚLTIMO MÊS COM AULA, e não o mês do relógio: em dezembro
// não há aula, e um Painel de dezembro diria "0 abaixo do mínimo" — a frase mais
// tranquilizadora e mais falsa possível. O subtítulo diz o mês, para o atraso
// nunca ficar escondido.
//
// Só o cartão da frequência tem o numeral grande: é a regra do padrão de campo
// (`componentes/ui/Campo.tsx`, "só um card por tela"). O desenho dava numeral
// aos dois primeiros.

const QUANTOS_NA_LISTA = 7;

/** Pior primeiro (R6), como a faixa do desenho. */
const ORDEM_DA_RECOMENDACAO: readonly Faixa[] = ['intervir', 'acompanhar', 'desafiar'];

export function PainelDaTurmaSas() {
  const recorteSas = useRecorteSas();
  const freq = useFrequenciaDoRecorte();
  const sims = useSimuladosDoRecorte();
  const preparada = useMemo(() => (freq.data ? prepararTurma(freq.data) : null), [freq.data]);

  const painel = useMemo(() => {
    if (!preparada) return null;
    const ultimoMes = preparada.meses[preparada.meses.length - 1] ?? null;
    const mesAnterior = preparada.meses[preparada.meses.length - 2] ?? null;
    const doMes = ultimoMes ? aulasDoRecorte(preparada, { ...diasDoMes(ultimoMes), materia: null }) : [];
    const doAnterior = mesAnterior ? aulasDoRecorte(preparada, { ...diasDoMes(mesAnterior), materia: null }) : [];

    const linhas = preparada.alunos.map((a) => ({
      aluno: a,
      noMes: frequencia(a.presencas, doMes),
      noAnterior: frequencia(a.presencas, doAnterior),
    }));
    const abaixo = linhas
      .filter((l) => l.noMes.faixa === 'abaixo')
      .sort(
        (x, y) =>
          (x.noMes.porcentagem ?? 0) - (y.noMes.porcentagem ?? 0) || x.aluno.nome.localeCompare(y.aluno.nome, 'pt-BR'),
      );
    return {
      ultimoMes,
      mesAnterior,
      aulasNoMes: doMes.length,
      // Só o observador recebe a presença do programa: a referência dele.
      programaNoMes: presencaDoPrograma(preparada, doMes),
      abaixo,
      abaixoAntes: linhas.filter((l) => l.noAnterior.faixa === 'abaixo').length,
    };
  }, [preparada]);

  // A recomendação de cada aluno ativo da turma: a faixa da nota do último
  // simulado que fez. Quem não fez nenhum fica de fora das três faixas.
  const recomendacoes = useMemo(() => {
    if (!preparada || !sims.data) return null;
    const contagem: Record<Faixa, number> & { semSimulado: number } = {
      intervir: 0,
      acompanhar: 0,
      desafiar: 0,
      semSimulado: 0,
    };
    for (const a of preparada.alunos) {
      const r = notasDoAluno([...resultadosDoAluno(sims.data, a.id).values()]).recomendacao;
      if (r) contagem[r]++;
      else contagem.semSimulado++;
    }
    return contagem;
  }, [preparada, sims.data]);

  const simulados = useMemo(() => (sims.data ? resumirSimulados(sims.data) : null), [sims.data]);

  const titulo = (
    <div className="tela-cabecalho">
      <div>
        <h1 className="tela-titulo">{recorteSas.nome}</h1>
        {preparada && painel?.ultimoMes && (
          <p className="tela-subtitulo">
            {`${preparada.alunos.length.toLocaleString('pt-BR')} alunos · ${nomeDoMes(painel.ultimoMes)} de ${painel.ultimoMes.slice(0, 4)}, o último mês com aula`}
          </p>
        )}
      </div>
    </div>
  );

  if (freq.isPending || freq.isError || !preparada || !painel) {
    return (
      <div className="tela">
        <SeletorDoRecorte />
        {titulo}
        <EstadoDaCarga
          carregando={freq.isPending}
          falhou={freq.isError}
          oQue={recorteSas.frases.aFrequencia}
          tentarDeNovo={() => freq.refetch()}
        />
      </div>
    );
  }

  const { ultimoMes, mesAnterior, abaixo, abaixoAntes } = painel;
  const paraAulas = ultimoMes
    ? `${recorteSas.caminho('aulas')}?abaixo=1&de=${diasDoMes(ultimoMes).de}&ate=${diasDoMes(ultimoMes).ate}`
    : recorteSas.caminho('aulas');
  const ultimoSimulado = simulados?.[simulados.length - 1] ?? null;
  const penultimo = simulados?.[simulados.length - 2] ?? null;
  const totalNasFaixas = recomendacoes ? recomendacoes.intervir + recomendacoes.acompanhar + recomendacoes.desafiar : 0;

  return (
    <div className="tela csas-painel">
      <SeletorDoRecorte />
      {titulo}

      {!ultimoMes ? (
        <Vazio frase={recorteSas.frases.semAula} />
      ) : (
        <>
          <div className="csas-cartoes">
            <Link className="csas-cartao" to={paraAulas}>
              <span className="csas-cartao__olho">Frequência</span>
              <span className="csas-cartao__pergunta">Quem está abaixo do mínimo?</span>
              <span className="csas-cartao__magnitude">
                <span className="csas-cartao__numero">{abaixo.length.toLocaleString('pt-BR')}</span>
                <span className="csas-cartao__legenda">{abaixo.length === 1 ? 'aluno' : 'alunos'}</span>
              </span>
              <span className="csas-cartao__sub">
                {`abaixo de 50% das aulas em ${nomeDoMes(ultimoMes)}`}
                {mesAnterior ? ` · eram ${abaixoAntes} em ${nomeDoMes(mesAnterior)}` : ''}
              </span>
              {painel.programaNoMes != null && (
                <span className="csas-cartao__sub csas-referencia">
                  {`O programa todo teve ${painel.programaNoMes}% de presença em ${nomeDoMes(ultimoMes)}.`}
                </span>
              )}
              <span className="csas-cartao__ir">Ver em Aulas →</span>
            </Link>

            <Link className="csas-cartao" to={recorteSas.caminho('provas')}>
              <span className="csas-cartao__olho">Simulados</span>
              <span className="csas-cartao__pergunta">Quem fez o último simulado?</span>
              {sims.isPending ? (
                <span className="csas-cartao__sub">Carregando os simulados…</span>
              ) : sims.isError ? (
                <span className="csas-cartao__sub">Não deu para carregar os simulados agora.</span>
              ) : ultimoSimulado ? (
                <>
                  <span className="csas-cartao__destaque">
                    {`${ultimoSimulado.fizeram} de ${ultimoSimulado.listados}`}
                  </span>
                  <span className="csas-cartao__sub">
                    {`fizeram o ${ultimoSimulado.numero}º simulado, de ${dataCompleta(ultimoSimulado.aplicadoDe).slice(0, 5)}`}
                    {penultimo ? ` · no ${penultimo.numero}º foram ${penultimo.fizeram} de ${penultimo.listados}` : ''}
                  </span>
                </>
              ) : (
                <span className="csas-cartao__sub">{recorteSas.frases.semSimulado}</span>
              )}
              <span className="csas-cartao__ir">Ver em Provas →</span>
            </Link>

            <div className="csas-cartao csas-cartao--sem-destino">
              <span className="csas-cartao__olho">Recomendação</span>
              <Link className="csas-cartao__pergunta csas-cartao__pergunta--link" to={recorteSas.caminho('alunos')}>
                {recorteSas.frases.comoSeDivide}
              </Link>
              {sims.isPending ? (
                <span className="csas-cartao__sub">Carregando os simulados…</span>
              ) : !recomendacoes ? (
                <span className="csas-cartao__sub">Não deu para carregar os simulados agora.</span>
              ) : totalNasFaixas === 0 ? (
                <span className="csas-cartao__sub">{recorteSas.frases.ninguemFezSimulado}</span>
              ) : (
                <>
                  <div className="csas-faixas">
                    {ORDEM_DA_RECOMENDACAO.map((r) => (
                      <Link
                        key={r}
                        className="csas-faixas__faixa"
                        // A largura é a parte da turma; um mínimo garante que a faixa
                        // de 2 alunos continue tocável.
                        style={{ flexGrow: Math.max(recomendacoes[r], totalNasFaixas / 12) }}
                        to={`${recorteSas.caminho('alunos')}?rec=${r}`}
                        aria-label={`${FAIXAS[r].nome}: ${recomendacoes[r]} ${recomendacoes[r] === 1 ? 'aluno' : 'alunos'}`}
                      >
                        <span className={`csas-faixas__barra csas-faixas__barra--nota-${r}`}>{recomendacoes[r]}</span>
                        <span className="csas-faixas__nome">{FAIXAS[r].nome}</span>
                      </Link>
                    ))}
                  </div>
                  <span className="csas-cartao__sub">
                    Pela nota do último simulado que cada um fez. Toque numa faixa para ver os alunos.
                    {recomendacoes.semSimulado
                      ? ` ${recomendacoes.semSimulado} ainda não ${recomendacoes.semSimulado === 1 ? 'fez' : 'fizeram'} nenhum.`
                      : ''}
                  </span>
                </>
              )}
            </div>
          </div>

          <section className="csas-secao" aria-labelledby="csas-abaixo">
            <div className="csas-secao__cabeca">
              <h2 className="csas-secao__titulo" id="csas-abaixo">Abaixo do mínimo agora</h2>
              <span className="csas-secao__nota">
                {`Frequência em ${nomeDoMes(ultimoMes)} · ${painel.aulasNoMes} ${painel.aulasNoMes === 1 ? 'aula' : 'aulas'} · menor primeiro`}
              </span>
            </div>
            {abaixo.length === 0 ? (
              <p className="csas-secao__vazio">{`Ninguém abaixo do mínimo em ${nomeDoMes(ultimoMes)}.`}</p>
            ) : (
              <div className="csas-rolavel">
              <table className="csas-abaixo">
                <caption className="csas-oculto">{`Alunos abaixo do mínimo em ${nomeDoMes(ultimoMes)}`}</caption>
                <thead>
                  <tr>
                    <th scope="col">Aluno</th>
                    <th scope="col" className="csas-abaixo__barra">
                      <span className="csas-oculto">Barra de frequência</span>
                      <RotuloDoMinimo />
                    </th>
                    <th scope="col">Freq.</th>
                    <th scope="col">Aulas</th>
                    <th scope="col">Última aula assistida</th>
                    <th scope="col">Distância</th>
                    <th scope="col">
                      <span className="csas-oculto">Ficha</span>
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {abaixo.slice(0, QUANTOS_NA_LISTA).map(({ aluno, noMes }) => {
                    const ultima = ultimaAulaAssistida(preparada, aluno.presencas);
                    return (
                      <tr key={aluno.id}>
                        <th scope="row" className="csas-abaixo__nome">{aluno.nome}</th>
                        <td className="csas-abaixo__barra">
                          <BarraDeFrequencia porcentagem={noMes.porcentagem} faixa={noMes.faixa} />
                        </td>
                        <td className="csas-abaixo__pct">{`${noMes.porcentagem}%`}</td>
                        <td className="csas-texto-2">{textoDasAulas(noMes)}</td>
                        <td className="csas-texto-2">
                          {ultima == null ? 'nenhuma' : diaEMes(preparada.aulas[ultima].dia)}
                        </td>
                        <td className="csas-distancia">{distanciaDoMinimo(noMes.porcentagem)}</td>
                        <td>
                          <Link className="csas-link" to={recorteSas.caminhoDaFicha(aluno.id)}>
                            Abrir ficha
                          </Link>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
              </div>
            )}
            {abaixo.length > 0 && (
              <div className="csas-secao__pe">
                <Link className="csas-link" to={paraAulas}>
                  {abaixo.length > QUANTOS_NA_LISTA
                    ? `Ver os ${abaixo.length} em Aulas →`
                    : 'Ver em Aulas →'}
                </Link>
              </div>
            )}
          </section>
        </>
      )}
    </div>
  );
}
