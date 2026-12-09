import { useEffect, useLayoutEffect, useRef, useState } from 'react';
import type { KeyboardEvent } from 'react';

import {
  CORTES,
  FAIXAS,
  MATERIAS,
  descreverLacuna,
  fmtDecimos,
  juntarComE,
  mesCurto,
  nomeDoMes,
  percentual,
} from '../../dominio/notasSas';
import type { AnaliseDasNotas, Faixa, SimuladoAnalisado } from '../../dominio/notasSas';
import { EtiquetaDaFaixa, Medidor } from './pecas/FaixaDaNota';

// O gráfico "Seu ano" e os cartões de matéria da aba Notas (docs/47 §13).
//
// A geometria é a do desenho "Notas v2", em décimos de nota (0 a 100) no eixo
// vertical e um mês por coluna no horizontal — por isso o mês sem simulado
// ocupa lugar, com listras, e a linha que o atravessa é tracejada: o aluno vê
// que o tempo passou sem prova, em vez de dois pontos colados.
//
// SVG desenhado à mão, e não biblioteca de gráfico: são cinco pontos, e a
// biblioteca traria peso e um tema que brigaria com os papéis de cor.

interface Props {
  analise: AnaliseDasNotas;
  escolhido: SimuladoAnalisado;
  /** −1 é Geral; 0 a 3, a matéria de `MATERIAS`. */
  materia: number;
  compacto: boolean;
  estreito: boolean;
  onEscolherSimulado: (numero: number) => void;
  onEscolherMateria: (indice: number) => void;
}

/** A largura de um elemento, acompanhando o redimensionamento. */
function useLargura<T extends HTMLElement>() {
  const ref = useRef<T>(null);
  const [largura, setLargura] = useState(0);
  useLayoutEffect(() => {
    const el = ref.current;
    if (!el) return;
    setLargura(Math.round(el.clientWidth));
    const observador = new ResizeObserver(() => setLargura(Math.round(el.clientWidth)));
    observador.observe(el);
    return () => observador.disconnect();
  }, []);
  return [ref, largura] as const;
}

/** O valor da série: a nota geral, ou a da matéria escolhida. */
function valorDa(s: SimuladoAnalisado, materia: number): number {
  if (materia < 0) return s.decimos ?? 0;
  return s.materias[materia]?.decimos ?? 0;
}

function faixaDa(s: SimuladoAnalisado, materia: number): Faixa {
  if (materia < 0) return s.faixa ?? 'intervir';
  return s.materias[materia]?.faixa ?? 'intervir';
}

function acertosDa(s: SimuladoAnalisado, materia: number): string {
  if (materia < 0) return `${s.acertos} de ${s.questoes} (${s.percentual}%)`;
  const m = s.materias[materia];
  return m ? `${m.acertos} de ${m.questoes} (${percentual(m.acertos, m.questoes)}%)` : '';
}

interface Dica {
  x: number;
  y: number;
  linha1: string;
  linha2: string;
}

export function GraficoDoAno({
  analise,
  escolhido,
  materia,
  compacto,
  estreito,
  onEscolherSimulado,
  onEscolherMateria,
}: Props) {
  const [caixa, largura] = useLargura<HTMLDivElement>();
  const [dica, setDica] = useState<string | null>(null);

  // Esc fecha a dica, como no desenho; a folha das faixas tem o Esc dela.
  useEffect(() => {
    if (!dica) return;
    function aoTeclar(ev: globalThis.KeyboardEvent) {
      if (ev.key === 'Escape') setDica(null);
    }
    document.addEventListener('keydown', aoTeclar);
    return () => document.removeEventListener('keydown', aoTeclar);
  }, [dica]);

  // Trocar de matéria fecha a dica: ela falava da série de antes.
  // biome-ignore lint/correctness/useExhaustiveDependencies: a matéria é o gatilho, e não é lida dentro.
  useEffect(() => setDica(null), [materia]);

  const { simulados, feitos, lacunas } = analise;
  const H = compacto ? 220 : 340;
  const W = Math.max(240, largura || (compacto ? 320 : 900));
  const comFaixasNaMargem = !estreito;
  const padL = compacto ? 26 : 36;
  const padT = compacto ? 30 : 40;
  const padB = compacto ? 28 : 36;
  const plotR = W - (comFaixasNaMargem ? 110 : 6);
  const insetL = compacto ? 16 : 26;
  // Sem as faixas na margem, o rótulo "70%"/"50%" fica dentro da área do gráfico,
  // na ponta direita: o último ponto recua o bastante para não cair em cima dele.
  const insetR = comFaixasNaMargem ? (compacto ? 34 : 48) : 58;
  const m0 = simulados[0].mes;
  const m1 = simulados[simulados.length - 1].mes;
  const colunas = m1 - m0 + 1;
  const x0 = padL + insetL;
  const x1 = plotR - insetR;
  const X = (m: number) => (colunas === 1 ? (x0 + x1) / 2 : x0 + ((m - m0) * (x1 - x0)) / (colunas - 1));
  const Y = (decimos: number) => padT + (1 - decimos / 100) * (H - padT - padB);
  const fonteEixo = compacto ? 12 : 14;
  const fonteMes = compacto ? 12 : 15;
  const fonteValor = compacto ? 14 : 17;
  const mesesSemSimulado = new Set(lacunas.flat().map((m) => m.mes));
  // "faltou" escrito em cada falta só cabe se a coluna tiver ~um rótulo de largura;
  // abaixo disso (celular, ano cheio de faltas) os rótulos se encostam e viram
  // "faltoufaltou". O círculo tracejado e a legenda continuam dizendo o mesmo.
  const cabeRotuloDaFalta = colunas === 1 || (x1 - x0) / (colunas - 1) >= 52;
  const nomeDaSerie = materia < 0 ? 'Geral' : MATERIAS[materia].nome;

  let tracoCheio = '';
  let tracoPontilhado = '';
  for (let i = 1; i < feitos.length; i++) {
    const a = feitos[i - 1];
    const b = feitos[i];
    const trecho = `M${X(a.mes)} ${Y(valorDa(a, materia))}L${X(b.mes)} ${Y(valorDa(b, materia))}`;
    // Mês seguido de mês é linha cheia; com mês sem prova (ou falta) no meio, tracejada.
    if (b.mes - a.mes === 1) tracoCheio += trecho;
    else tracoPontilhado += trecho;
  }

  const topoDaLacuna = padT - (compacto ? 26 : 30);
  const lacunasDesenhadas = lacunas.map((trecho, k) => {
    const xa = Math.max(padL, X(trecho[0].mes - 0.5));
    const xb = Math.min(plotR, X(trecho[trecho.length - 1].mes + 0.5));
    const { rotulo, texto } = descreverLacuna(trecho);
    return { chave: `g${k}`, xa, xb, cx: (xa + xb) / 2, rotulo, texto };
  });

  const pontos = feitos.map((s) => {
    const valor = valorDa(s, materia);
    const ativo = s.numero === escolhido.numero;
    const r = ativo ? 9 : 7;
    const faixa = faixaDa(s, materia);
    return {
      s,
      chave: `p${s.numero}`,
      cx: X(s.mes),
      cy: Y(valor),
      r,
      ativo,
      faixa,
      rotulo: fmtDecimos(valor),
      linha1: `${s.numero}º simulado · ${nomeDoMes(s.mes)}`,
      linha2: `${materia < 0 ? '' : `${nomeDaSerie} · `}${fmtDecimos(valor)} · ${acertosDa(s, materia)} · ${FAIXAS[faixa].nome}`,
      aria: `${s.numero}º simulado, ${nomeDoMes(s.mes)}: ${nomeDaSerie} ${fmtDecimos(valor)}, ${FAIXAS[faixa].nome}. Escolher este simulado`,
    };
  });

  const faltas = simulados
    .filter((s) => !s.fez)
    .map((s) => ({
      s,
      chave: `m${s.numero}`,
      cx: X(s.mes),
      cy: Y(0),
      ly: Y(0) - 16,
      linha1: `${s.numero}º simulado · ${nomeDoMes(s.mes)}`,
      aria: `${s.numero}º simulado, ${nomeDoMes(s.mes)}: você faltou`,
    }));

  let dicaAtual: Dica | null = null;
  if (dica) {
    const p = pontos.find((q) => q.chave === dica);
    const f = faltas.find((q) => q.chave === dica);
    const g = lacunasDesenhadas.find((q) => q.chave === dica);
    if (p) dicaAtual = { x: p.cx, y: p.cy - p.r - 4, linha1: p.linha1, linha2: p.linha2 };
    else if (f) dicaAtual = { x: f.cx, y: f.ly - 14, linha1: f.linha1, linha2: 'você faltou' };
    else if (g) dicaAtual = { x: g.cx, y: Y(55), linha1: g.rotulo, linha2: g.texto };
  }
  const meiaDica = estreito ? 130 : 175;
  const esquerdaDaDica = dicaAtual ? Math.min(Math.max(dicaAtual.x, meiaDica), Math.max(meiaDica, W - meiaDica)) : 0;

  const pairar = (chave: string) => ({
    onMouseEnter: () => setDica(chave),
    onMouseLeave: () => setDica((atual) => (atual === chave ? null : atual)),
    onFocus: () => setDica(chave),
    onBlur: () => setDica((atual) => (atual === chave ? null : atual)),
  });

  const descricao = `Linhas de corte em 5,0 e 7,0. ${simulados
    .map((s) => `${nomeDoMes(s.mes)}: ${s.fez ? `${fmtDecimos(valorDa(s, materia))} (${FAIXAS[faixaDa(s, materia)].nome})` : 'faltou'}`)
    .join('; ')}${mesesSemSimulado.size ? `. Sem simulado em ${juntarComE([...mesesSemSimulado].map(nomeDoMes))}.` : ''}`;

  return (
    <>
      <div ref={caixa} className="alu-notas-grafico" style={{ height: H }}>
        <svg
          width={W}
          height={H}
          viewBox={`0 0 ${W} ${H}`}
          role="img"
          aria-labelledby="notas-grafico-titulo notas-grafico-descricao"
          className="alu-notas-grafico__svg"
        >
          <title id="notas-grafico-titulo">{`Sua nota em cada simulado · ${nomeDaSerie}`}</title>
          <desc id="notas-grafico-descricao">{descricao}</desc>
          <defs>
            <pattern
              id="notas-listras"
              width="7"
              height="7"
              patternUnits="userSpaceOnUse"
              patternTransform="rotate(45)"
            >
              <line x1="0.5" y1="0" x2="0.5" y2="7" className="alu-notas-grafico__listra" />
            </pattern>
          </defs>

          {[0, 2, 4, 6, 8, 10].map((v) => (
            <g key={v}>
              <line x1={padL} x2={plotR} y1={Y(v * 10)} y2={Y(v * 10)} className="alu-notas-grafico__grade" />
              <text
                x={padL - 8}
                y={Y(v * 10) + fonteEixo * 0.35}
                textAnchor="end"
                fontSize={fonteEixo}
                className="alu-notas-grafico__eixo"
              >
                {v}
              </text>
            </g>
          ))}

          {Array.from({ length: colunas }, (_, i) => m0 + i).map((m) => {
            const semSimulado = mesesSemSimulado.has(m);
            return (
              <g key={m}>
                {!semSimulado && (
                  <line x1={X(m)} x2={X(m)} y1={padT - 10} y2={H - padB} className="alu-notas-grafico__grade" />
                )}
                <text
                  x={X(m)}
                  y={H - padB + (compacto ? 18 : 24)}
                  textAnchor="middle"
                  fontSize={fonteMes}
                  className={semSimulado ? 'alu-notas-grafico__mes is-sem-simulado' : 'alu-notas-grafico__mes'}
                >
                  {mesCurto(m)}
                </text>
              </g>
            );
          })}

          {lacunasDesenhadas.map((g) => (
            // biome-ignore lint/a11y/noInteractiveElementToNoninteractiveRole: o <g> só é focável para a dica (o motivo, férias, só aparece nela); o papel img dá o nome ao leitor.
            <g key={g.chave} tabIndex={0} role="img" aria-label={`${g.rotulo}: ${g.texto}`} {...pairar(g.chave)}>
              <rect
                x={g.xa}
                y={topoDaLacuna}
                width={g.xb - g.xa}
                height={H - padB - topoDaLacuna}
                fill="url(#notas-listras)"
              />
              <text
                x={g.cx}
                y={topoDaLacuna + (compacto ? 13 : 16)}
                textAnchor="middle"
                fontSize={compacto ? 11 : 13}
                fontStyle="italic"
                className="alu-notas-grafico__eixo"
              >
                sem simulado
              </text>
            </g>
          ))}

          <line x1={padL} x2={plotR} y1={Y(CORTES.acompanhar)} y2={Y(CORTES.acompanhar)} className="alu-notas-grafico__corte" />
          <line x1={padL} x2={plotR} y1={Y(CORTES.desafiar)} y2={Y(CORTES.desafiar)} className="alu-notas-grafico__corte" />
          <text x={plotR} y={Y(CORTES.acompanhar) - 6} textAnchor="end" className="alu-notas-grafico__corte-rotulo">
            50%
          </text>
          <text x={plotR} y={Y(CORTES.desafiar) - 6} textAnchor="end" className="alu-notas-grafico__corte-rotulo">
            70%
          </text>

          {comFaixasNaMargem &&
            (
              [
                ['desafiar', 85],
                ['acompanhar', 60],
                ['intervir', 25],
              ] as const
            ).map(([faixa, v]) => {
              const lx = plotR + 12;
              const cy = Y(v);
              return (
                <g key={faixa}>
                  {[0, 1, 2].map((i) =>
                    i < FAIXAS[faixa].nivel ? (
                      <rect key={i} x={lx + i * 5} y={cy - 5.5} width={3} height={11} rx={1} className="alu-notas-grafico__barrinha is-cheia" />
                    ) : (
                      <rect
                        key={i}
                        x={lx + i * 5 + 0.75}
                        y={cy - 4.75}
                        width={1.5}
                        height={9.5}
                        rx={1}
                        className="alu-notas-grafico__barrinha"
                      />
                    ),
                  )}
                  <text x={lx + 19} y={cy + 4.5} className="alu-notas-grafico__faixa">
                    {FAIXAS[faixa].nome}
                  </text>
                </g>
              );
            })}

          {materia >= 0 && (
            <g>
              <path
                d={feitos.map((s, i) => `${i ? 'L' : 'M'}${X(s.mes)} ${Y(s.decimos ?? 0)}`).join('')}
                className="alu-notas-grafico__referencia"
              />
              {feitos.map((s) => (
                <circle key={s.numero} cx={X(s.mes)} cy={Y(s.decimos ?? 0)} r={4} className="alu-notas-grafico__referencia-ponto" />
              ))}
            </g>
          )}

          {/* A chave pela matéria refaz o <g> ao trocar de série, e a animação
              de entrada desenha a linha da esquerda para a direita. */}
          <g key={materia} className="alu-notas-grafico__linhas">
            <path d={tracoPontilhado} className="alu-notas-grafico__linha is-pontilhada" />
            <path d={tracoCheio} className="alu-notas-grafico__linha" />
          </g>

          {faltas.map((f) => (
            // biome-ignore lint/a11y/noInteractiveElementToNoninteractiveRole: o <g> só é focável para a dica, como o ponto ao lado; o papel img dá o nome ao leitor.
            <g key={f.chave} tabIndex={0} role="img" aria-label={f.aria} {...pairar(f.chave)}>
              <circle cx={f.cx} cy={f.cy} r={20} fill="transparent" />
              <circle cx={f.cx} cy={f.cy} r={8} className="alu-notas-grafico__falta" />
              {cabeRotuloDaFalta && (
                <text x={f.cx} y={f.ly} textAnchor="middle" fontSize={compacto ? 12 : 13} className="alu-notas-grafico__falta-rotulo">
                  faltou
                </text>
              )}
            </g>
          ))}

          {pontos.map((p) => (
            // biome-ignore lint/a11y/useSemanticElements: <button> não existe dentro de SVG; o <g> com role e teclado é o padrão do desenho.
            <g
              key={p.chave}
              tabIndex={0}
              role="button"
              aria-label={p.aria}
              aria-pressed={p.ativo}
              className="alu-notas-grafico__alvo"
              {...pairar(p.chave)}
              onClick={() => {
                setDica(p.chave);
                onEscolherSimulado(p.s.numero);
              }}
              onKeyDown={(ev: KeyboardEvent) => {
                if (ev.key === 'Enter' || ev.key === ' ') {
                  ev.preventDefault();
                  onEscolherSimulado(p.s.numero);
                }
              }}
            >
              <circle cx={p.cx} cy={p.cy} r={22} fill="transparent" />
              {p.ativo && <circle cx={p.cx} cy={p.cy} r={16} className="alu-notas-grafico__halo" />}
              <circle cx={p.cx} cy={p.cy} r={p.r} className={`alu-notas-ponto alu-notas-ponto--${p.faixa}`} />
              <text x={p.cx} y={p.cy - p.r - 9} textAnchor="middle" fontSize={fonteValor} className="alu-notas-grafico__valor">
                {p.rotulo}
              </text>
            </g>
          ))}
        </svg>

        {feitos.length < 2 && (
          <div className="alu-notas-grafico__aviso" style={{ width: plotR }}>
            <p>
              {feitos.length === 1
                ? 'A linha aparece a partir do segundo simulado.'
                : 'A linha aparece quando você fizer um simulado.'}
            </p>
          </div>
        )}

        {dicaAtual && (
          <div role="tooltip" className="alu-notas-dica" style={{ left: esquerdaDaDica, top: dicaAtual.y }}>
            <div className="alu-notas-dica__linha1">{dicaAtual.linha1}</div>
            <div className="alu-notas-dica__linha2">{dicaAtual.linha2}</div>
            <span className="alu-notas-dica__seta" style={{ left: `calc(50% + ${dicaAtual.x - esquerdaDaDica}px)` }} />
          </div>
        )}

        <table className="alu-so-leitor">
          <caption>{`Sua nota em cada simulado · ${nomeDaSerie}`}</caption>
          <tbody>
            {simulados.map((s) => (
              <tr key={s.numero}>
                <th scope="row">{`${s.numero}º simulado (${nomeDoMes(s.mes)})`}</th>
                <td>{s.fez ? `${fmtDecimos(valorDa(s, materia))}, ${FAIXAS[faixaDa(s, materia)].nome}` : 'faltou'}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <ul className="alu-notas-legenda" aria-label="Legenda do gráfico">
        {(['desafiar', 'acompanhar', 'intervir'] as const).map((f) => (
          <li key={f}>
            <Medidor nivel={FAIXAS[f].nivel} />
            {FAIXAS[f].nome}
          </li>
        ))}
        {faltas.length > 0 && (
          <li>
            <span className="alu-notas-legenda__falta" aria-hidden="true" />
            Faltou
          </li>
        )}
        {lacunas.length > 0 && (
          <li>
            <span className="alu-notas-legenda__listras" aria-hidden="true" />
            Sem simulado
          </li>
        )}
      </ul>

      <CartoesDeMateria
        analise={analise}
        escolhido={escolhido}
        materia={materia}
        compacto={compacto}
        largura={W}
        onEscolherMateria={onEscolherMateria}
      />
    </>
  );
}

interface PropsCartoes {
  analise: AnaliseDasNotas;
  escolhido: SimuladoAnalisado;
  materia: number;
  compacto: boolean;
  largura: number;
  onEscolherMateria: (indice: number) => void;
}

function CartoesDeMateria({ analise, escolhido, materia, compacto, largura, onEscolherMateria }: PropsCartoes) {
  const { simulados, feitos } = analise;
  const colunas = compacto ? 2 : 4;
  const espaco = compacto ? 12 : 18;
  const mw = Math.max(80, Math.round((largura - espaco * (colunas - 1)) / colunas - 44));
  const m0 = simulados[0].mes;
  const vao = simulados[simulados.length - 1].mes - m0;
  const MX = (m: number) => (vao === 0 ? mw / 2 : 6 + ((m - m0) / vao) * (mw - 12));
  const MY = (decimos: number) => 6 + (1 - decimos / 100) * 36;

  return (
    <div className="alu-notas-cartoes">
      {MATERIAS.map(({ nome }, i) => {
        const ativo = materia === i;
        const doEscolhido = escolhido.fez ? escolhido.materias[i] : undefined;
        const pontos = feitos.flatMap((s) => {
          const m = s.materias[i];
          return m ? [{ s, m, cx: MX(s.mes), cy: MY(m.decimos), ativo: s.numero === escolhido.numero }] : [];
        });
        return (
          <button
            key={nome}
            type="button"
            aria-pressed={ativo}
            aria-label={`${nome}: ${doEscolhido ? `${doEscolhido.acertos} de ${doEscolhido.questoes}, ${FAIXAS[doEscolhido.faixa].nome}` : 'faltou'}${ativo ? '. Voltar para Geral' : '. Ver no gráfico'}`}
            className="alu-notas-cartao"
            onClick={() => onEscolherMateria(ativo ? -1 : i)}
          >
            <span className="alu-olho">{nome}</span>
            <span className={doEscolhido ? 'alu-notas-cartao__valor' : 'alu-notas-cartao__valor is-vazio'}>
              {doEscolhido ? `${doEscolhido.acertos} de ${doEscolhido.questoes}` : '—'}
            </span>
            <EtiquetaDaFaixa faixa={doEscolhido ? doEscolhido.faixa : 'faltou'} pequena />
            <svg
              width="100%"
              height="48"
              viewBox={`0 0 ${mw} 48`}
              preserveAspectRatio="xMidYMid meet"
              aria-hidden="true"
              className="alu-notas-cartao__linha"
            >
              <path d={pontos.map((p, j) => `${j ? 'L' : 'M'}${p.cx} ${p.cy}`).join('')} className="alu-notas-cartao__traco" />
              {pontos.map((p) => (
                <g key={p.s.numero}>
                  {p.ativo && <circle cx={p.cx} cy={p.cy} r={8} className="alu-notas-grafico__halo" />}
                  <circle
                    cx={p.cx}
                    cy={p.cy}
                    r={p.ativo ? 4.5 : 3.5}
                    className={`alu-notas-ponto alu-notas-ponto--${p.m.faixa} alu-notas-ponto--pequeno`}
                  />
                </g>
              ))}
            </svg>
          </button>
        );
      })}
    </div>
  );
}
