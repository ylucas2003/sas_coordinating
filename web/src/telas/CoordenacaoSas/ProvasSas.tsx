import { useMemo } from 'react';
import { Link, useNavigate } from 'react-router-dom';

import { emDecimos, FAIXAS, faixaDosDecimos, fmtDecimos, MATERIAS, ORDEM_DAS_FAIXAS } from '../../dominio/notasSas';
import { dataDoSimulado, resumirSimulados, rotuloDoSimulado } from '../../dominio/simuladosSas';
import { caminhoDaFicha, caminhoDoSimulado, caminhoNaTurma, rotuloDaTurma } from '../../dominio/turmasSas';
import { useFrequenciaDaTurmaSas, useSimuladosDaTurmaSas } from '../../hooks/coordenacaoSas';
import { GraficoDeSimulados } from './GraficoDeSimulados';
import { EstadoDaCarga, PilulaDaFaixaDaNota, useTurmaDoEndereco, Vazio } from './pecasSas';
import { SeletorDeTurmaSas } from './TelasDaTurmaSas';

// Os simulados de uma turma SAS (docs/47 §14.2): a média da turma em cada um,
// contra a média das duas turmas, quantos fizeram, e a ficha de cada simulado.
//
// A participação é sobre quem estava LISTADO no simulado (`dominio/simuladosSas.ts`).

function anoDosSimulados(anos: number[]): string {
  const unicos = [...new Set(anos)];
  return unicos.length === 1 ? ` de ${unicos[0]}` : '';
}

export function ProvasDaTurmaSas() {
  const { turma } = useTurmaDoEndereco();
  const navegar = useNavigate();
  const sims = useSimuladosDaTurmaSas(turma);
  const resumo = useMemo(() => (sims.data ? resumirSimulados(sims.data) : null), [sims.data]);
  const titulo = `Simulados${sims.data ? anoDosSimulados(sims.data.simulados.map((s) => s.ano)) : ''}`;

  return (
    <div className="tela csas-provas">
      <SeletorDeTurmaSas />
      <div className="tela-cabecalho">
        <div>
          <h1 className="tela-titulo">{titulo}</h1>
          <p className="tela-subtitulo">{rotuloDaTurma(turma)}</p>
        </div>
      </div>

      {sims.isPending || sims.isError || !resumo ? (
        <EstadoDaCarga
          carregando={sims.isPending}
          falhou={sims.isError}
          oQue="os simulados"
          tentarDeNovo={() => sims.refetch()}
        />
      ) : resumo.length === 0 ? (
        <Vazio frase={`Ainda não há simulado da ${rotuloDaTurma(turma)} na plataforma.`} />
      ) : (
        <>
          <section className="csas-secao" aria-label="Média por simulado">
            <GraficoDeSimulados
              titulo={`Média da ${rotuloDaTurma(turma)} em cada simulado, com a média das duas turmas`}
              nomeDaSerie={rotuloDaTurma(turma)}
              nomeDaReferencia="média das duas turmas"
              pontos={resumo.map((s) => ({
                chave: String(s.numero),
                rotulo: rotuloDoSimulado(s),
                valor: s.media,
                referencia: s.mediaDasDuasTurmas,
                barra: s.listados ? { fracao: s.fizeram / s.listados, texto: `${s.fizeram} / ${s.listados}` } : null,
                dica: {
                  titulo: `${s.numero}º simulado · ${dataDoSimulado(s)}`,
                  linhas: [
                    { texto: `Média da ${rotuloDaTurma(turma)}: ${s.media == null ? '—' : fmtDecimos(s.media)}` },
                    {
                      texto: `Média das duas turmas: ${s.mediaDasDuasTurmas == null ? '—' : fmtDecimos(s.mediaDasDuasTurmas)}`,
                      apagada: true,
                    },
                    { texto: `Fizeram ${s.fizeram} de ${s.listados} listados` },
                  ],
                },
              }))}
            />
            <p className="csas-secao__rodape">
              A barra embaixo de cada simulado é quantos fizeram, de quem estava listado nele. Simulado não tem nota de
              corte, por isso não há linha de mínimo aqui.
            </p>
          </section>

          <div className="csas-caixa">
            <table className="csas-tabela csas-tabela--simulados">
              <caption className="csas-oculto">{`Simulados da ${rotuloDaTurma(turma)}`}</caption>
              <thead>
                <tr>
                  <th scope="col">Simulado</th>
                  <th scope="col">Aplicado em</th>
                  <th scope="col" className="csas-num">Fizeram</th>
                  <th scope="col" className="csas-num">Faltaram</th>
                  <th scope="col" className="csas-num">Média</th>
                  <th scope="col" className="csas-num">Duas turmas</th>
                  <th scope="col" className="csas-num">Maior nota</th>
                  <th scope="col" className="csas-num">Menor nota</th>
                  <th scope="col">
                    <span className="csas-oculto">Abrir</span>
                  </th>
                </tr>
              </thead>
              <tbody>
                {resumo.map((s) => {
                  const destino = caminhoDoSimulado(turma, s.numero);
                  return (
                    <tr key={s.numero} className="csas-tabela__linha" onClick={() => navegar(destino)}>
                      <th scope="row" className="csas-tabela__nome">
                        <Link to={destino} onClick={(e) => e.stopPropagation()}>{`${s.numero}º simulado`}</Link>
                      </th>
                      <td>{dataDoSimulado(s)}</td>
                      <td className="csas-num">{s.fizeram}</td>
                      <td className="csas-num">{s.faltaram}</td>
                      <td className="csas-num csas-forte">{s.media == null ? '—' : fmtDecimos(s.media)}</td>
                      <td className="csas-num csas-referencia">
                        {s.mediaDasDuasTurmas == null ? '—' : fmtDecimos(s.mediaDasDuasTurmas)}
                      </td>
                      <td className="csas-num">{s.maior == null ? '—' : fmtDecimos(s.maior)}</td>
                      <td className="csas-num">{s.menor == null ? '—' : fmtDecimos(s.menor)}</td>
                      <td className="csas-seta" aria-hidden="true">
                        ›
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  );
}

/** "6,4": acertos médios com uma casa. */
function fmtUmaCasa(n: number): string {
  return n.toFixed(1).replace('.', ',');
}

export function SimuladoDaTurmaSas() {
  const { turma, item } = useTurmaDoEndereco();
  const navegar = useNavigate();
  const sims = useSimuladosDaTurmaSas(turma);
  const freq = useFrequenciaDaTurmaSas(turma);
  const numero = Number(item);

  const simulado = useMemo(
    () => (sims.data ? (resumirSimulados(sims.data).find((s) => s.numero === numero) ?? null) : null),
    [sims.data, numero],
  );

  // O nome vem da lista da turma: a rota dos simulados manda só o id. A faixa
  // de cada linha é a da NOTA deste simulado, com a régua da aba Notas do aluno
  // (7,0 e 5,0) — o que ele vê lá. Desafiar, Acompanhar e Intervir são só da
  // nota (docs/47 §14.6), e a frequência não entra nesta tabela.
  const nomes = useMemo(() => new Map((freq.data?.alunos ?? []).map((a) => [a.id, a.nome])), [freq.data]);

  const linhas = useMemo(() => {
    if (!sims.data) return [];
    return sims.data.alunos
      .map((a) => ({ id: a.id, resultado: a.resultados.find((r) => r.numero === numero) }))
      .filter((l) => l.resultado?.situacao === 'fez' && l.resultado.nota != null)
      .map((l) => ({
        id: l.id,
        nome: nomes.get(l.id) ?? '',
        nota: emDecimos(l.resultado?.nota as number),
        materias: l.resultado?.materias ?? [],
      }))
      .sort((a, b) => a.nota - b.nota || a.nome.localeCompare(b.nome, 'pt-BR'));
  }, [sims.data, numero, nomes]);

  if (sims.isPending || sims.isError) {
    return (
      <div className="tela">
        <EstadoDaCarga carregando={sims.isPending} falhou={sims.isError} oQue="o simulado" tentarDeNovo={() => sims.refetch()} />
      </div>
    );
  }

  if (!simulado) {
    return (
      <div className="tela">
        <div className="csas-vazio">
          <p className="csas-vazio__frase">{`Não há ${item}º simulado da ${rotuloDaTurma(turma)}.`}</p>
          <Link className="csas-link" to={caminhoNaTurma(turma, 'provas')}>
            Ver os simulados
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="tela csas-simulado">
      <SeletorDeTurmaSas />
      <div className="tela-cabecalho">
        <div>
          <h1 className="tela-titulo">{`${simulado.numero}º simulado`}</h1>
          <p className="tela-subtitulo">
            {`Aplicado em ${dataDoSimulado(simulado)} · ${simulado.fizeram} de ${simulado.listados} fizeram · ${simulado.faltaram} ${simulado.faltaram === 1 ? 'faltou' : 'faltaram'}`}
            {simulado.media != null ? ` · média ${fmtDecimos(simulado.media)}` : ''}
          </p>
        </div>
      </div>

      {simulado.materias.length > 0 && (
        <section className="csas-secao" aria-labelledby="csas-materias">
          <h2 className="csas-secao__titulo" id="csas-materias">Acertos por matéria, média da turma</h2>
          <div className="csas-materias">
            {simulado.materias.map((m) => (
              <div key={m.materia} className="csas-materias__linha">
                <span className="csas-materias__nome">{m.materia}</span>
                <span className="csas-materias__trilho" aria-hidden="true">
                  <span
                    className="csas-materias__barra"
                    style={{ width: `${Math.min(100, (m.acertosMedios / m.questoes) * 100)}%` }}
                  />
                </span>
                <span className="csas-materias__texto">
                  <strong className="csas-forte">{fmtUmaCasa(m.acertosMedios)}</strong>
                  {` de ${m.questoes} · nota ${fmtDecimos(m.nota)}`}
                </span>
              </div>
            ))}
          </div>
        </section>
      )}

      <div className="csas-acima-da-tabela">
        <span className="csas-texto-2">
          Ordenado por <strong className="csas-forte">nota, menor primeiro</strong>
        </span>
        <span className="csas-texto-2">{`${linhas.length} ${linhas.length === 1 ? 'aluno' : 'alunos'}`}</span>
      </div>

      {linhas.length === 0 ? (
        <Vazio frase="Ninguém da turma fez este simulado." />
      ) : (
        <div className="csas-caixa">
          <table className="csas-tabela">
            <caption className="csas-oculto">{`Notas do ${simulado.numero}º simulado`}</caption>
            <thead>
              <tr>
                <th scope="col" className="csas-tabela__fixa">Aluno</th>
                <th scope="col" className="csas-num">Nota</th>
                {MATERIAS.map((m) => (
                  <th key={m.nome} scope="col" className="csas-num">
                    {m.nome}
                  </th>
                ))}
                <th scope="col">Faixa da nota</th>
              </tr>
            </thead>
            <tbody>
              {linhas.map((l) => {
                const ficha = caminhoDaFicha(turma, l.id);
                return (
                  <tr key={l.id} className="csas-tabela__linha" onClick={() => navegar(ficha)}>
                    <th scope="row" className="csas-tabela__fixa csas-tabela__nome">
                      <Link to={ficha} onClick={(e) => e.stopPropagation()}>
                        {l.nome || 'Aluno'}
                      </Link>
                    </th>
                    <td className="csas-num csas-forte">{fmtDecimos(l.nota)}</td>
                    {MATERIAS.map((m) => {
                      const r = l.materias.find((x) => x.materia === m.nome);
                      return (
                        <td key={m.nome} className="csas-num">
                          {r ? `${r.acertos} de ${r.questoes}` : '—'}
                        </td>
                      );
                    })}
                    <td>
                      <PilulaDaFaixaDaNota faixa={faixaDosDecimos(l.nota)} />
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
      <p className="csas-texto-2">
        {`A faixa é a da aba Notas do aluno, pela nota deste simulado: ${[...ORDEM_DAS_FAIXAS]
          .map((f) => `${FAIXAS[f].nome}, ${FAIXAS[f].regra}`)
          .join('; ')}.`}
      </p>
    </div>
  );
}
