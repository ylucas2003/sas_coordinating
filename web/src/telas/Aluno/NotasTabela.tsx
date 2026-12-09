import { Fragment, useLayoutEffect, useRef, useState } from 'react';
import type { MouseEvent as EventoDeMouse, FocusEvent } from 'react';

import {
  FAIXAS,
  MATERIAS,
  fmtDecimos,
  fmtVariacao,
  juntarComE,
  mesCurto,
  nomeDoMes,
  percentual,
} from '../../dominio/notasSas';
import type { AnaliseDasNotas, MesSemSimuladoNoPeriodo, SimuladoAnalisado } from '../../dominio/notasSas';

// A vista "Tabela" do "Seu ano" (docs/47 §13): uma coluna por simulado, uma
// linha para o Geral e uma por matéria, e a célula pintada pela faixa.
//
// Duas coisas daqui são desenhadas POR CIMA da tabela, medindo as células: o
// contorno da coluna escolhida e a faixa listrada do mês sem simulado. As duas
// atravessam linhas, e uma borda por célula viraria uma pilha de caixinhas
// separadas pelo `border-spacing`.

interface Props {
  analise: AnaliseDasNotas;
  escolhido: SimuladoAnalisado;
  estreito: boolean;
  onEscolherSimulado: (numero: number) => void;
  onEscolherMateria: (indice: number) => void;
  faixasAbertas: boolean;
  onAbrirFaixas: () => void;
}

type Coluna =
  | { tipo: 'simulado'; s: SimuladoAnalisado }
  | { tipo: 'lacuna'; trecho: MesSemSimuladoNoPeriodo[]; chave: number };

interface Caixa {
  l: number;
  t: number;
  w: number;
  h: number;
}

interface Dica {
  texto: string;
  x: number;
  y: number;
  largura: number;
}

export function TabelaDoAno({
  analise,
  escolhido,
  estreito,
  onEscolherSimulado,
  onEscolherMateria,
  faixasAbertas,
  onAbrirFaixas,
}: Props) {
  const interno = useRef<HTMLDivElement>(null);
  const [contorno, setContorno] = useState<Caixa | null>(null);
  const [listras, setListras] = useState<Caixa[]>([]);
  const [dica, setDica] = useState<Dica | null>(null);
  const { simulados, lacunas, variacaoNoAno } = analise;

  const colunas: Coluna[] = [];
  let chaveDaLacuna = 0;
  for (let m = simulados[0].mes; m <= simulados[simulados.length - 1].mes; m++) {
    const s = simulados.find((x) => x.mes === m);
    if (s) {
      colunas.push({ tipo: 'simulado', s });
      continue;
    }
    const trecho = lacunas.find((t) => t[0].mes === m);
    if (trecho) colunas.push({ tipo: 'lacuna', trecho, chave: chaveDaLacuna++ });
  }

  const linhas = [
    { nome: 'Geral', curto: 'Geral', indice: -1 },
    ...MATERIAS.map((m, indice) => ({ nome: m.nome, curto: m.curto, indice })),
  ];
  const comVariacao = Boolean(variacaoNoAno) && !estreito;
  const larguraDaLacuna = estreito ? 14 : 28;
  const totalDeLacunas = colunas.filter((c) => c.tipo === 'lacuna').length;

  // Mede depois de pintar, e de novo a cada redimensionamento. Comparar antes
  // de guardar evita o laço render → medida → render.
  // biome-ignore lint/correctness/useExhaustiveDependencies: o escolhido e a largura mudam a geometria medida.
  useLayoutEffect(() => {
    const el = interno.current;
    if (!el) return;
    function medir() {
      if (!el) return;
      const base = el.getBoundingClientRect();
      let caixa: Caixa | null = null;
      const cabeca = el.querySelector(`[data-coluna="${escolhido.numero}"]`);
      if (cabeca) {
        const celulas = el.querySelectorAll(`[data-celula="${escolhido.numero}"]`);
        const ultima = celulas.length ? celulas[celulas.length - 1] : cabeca;
        const a = cabeca.getBoundingClientRect();
        const z = ultima.getBoundingClientRect();
        const folga = estreito ? 3 : 5;
        caixa = {
          l: Math.round(a.left - base.left - folga),
          t: Math.round(a.top - base.top - folga),
          w: Math.round(a.width + 2 * folga),
          h: Math.round(z.bottom - a.top + 2 * folga),
        };
      }
      const faixas: Caixa[] = [];
      for (const th of el.querySelectorAll('[data-lacuna]')) {
        const k = th.getAttribute('data-lacuna');
        const celulas = el.querySelectorAll(`[data-celula-lacuna="${k}"]`);
        if (!celulas.length) continue;
        const a = celulas[0].getBoundingClientRect();
        const z = celulas[celulas.length - 1].getBoundingClientRect();
        faixas.push({
          l: Math.round(a.left - base.left),
          t: Math.round(a.top - base.top),
          w: Math.round(a.width),
          h: Math.round(z.bottom - a.top),
        });
      }
      setContorno((atual) => (JSON.stringify(atual) === JSON.stringify(caixa) ? atual : caixa));
      setListras((atual) => (JSON.stringify(atual) === JSON.stringify(faixas) ? atual : faixas));
    }
    medir();
    const observador = new ResizeObserver(medir);
    observador.observe(el);
    return () => observador.disconnect();
  }, [escolhido.numero, estreito, colunas.length]);

  function mostrar(texto: string) {
    return (ev: EventoDeMouse<HTMLElement> | FocusEvent<HTMLElement>) => {
      const el = interno.current;
      if (!el) return;
      const base = el.getBoundingClientRect();
      const a = ev.currentTarget.getBoundingClientRect();
      setDica({ texto, x: a.left - base.left + a.width / 2, y: a.top - base.top, largura: el.clientWidth });
    };
  }
  const esconder = () => setDica(null);

  const meiaDica = estreito ? 120 : 170;
  const esquerdaDaDica = dica
    ? Math.min(Math.max(dica.x, meiaDica), Math.max(meiaDica, (dica.largura || 600) - meiaDica))
    : 0;

  return (
    <>
      <div className="alu-notas-tabela__rolagem">
        <div ref={interno} className="alu-notas-tabela__interno">
          <table
            className="alu-notas-tabela"
            style={{
              minWidth: estreito
                ? 0
                : 160 +
                  simulados.length * 96 +
                  totalDeLacunas * larguraDaLacuna +
                  (comVariacao ? 84 : 0) +
                  10 * (colunas.length + 3),
            }}
          >
            <caption className="alu-so-leitor">Notas por simulado e matéria, com a faixa de cada nota</caption>
            <thead>
              <tr>
                <th scope="col" className="alu-notas-tabela__canto">
                  <span className="alu-so-leitor">Matéria</span>
                </th>
                {colunas.map((c) =>
                  c.tipo === 'lacuna' ? (
                    <th
                      key={`g${c.chave}`}
                      scope="col"
                      data-lacuna={c.chave}
                      className="alu-notas-tabela__lacuna-cabeca"
                      style={{ width: larguraDaLacuna, minWidth: larguraDaLacuna, maxWidth: larguraDaLacuna }}
                    >
                      <span className="alu-so-leitor">
                        {`Sem simulado em ${juntarComE(c.trecho.map((m) => nomeDoMes(m.mes)))}`}
                      </span>
                      {!estreito && (
                        <span className="alu-notas-tabela__lacuna-meses" aria-hidden="true">
                          {c.trecho.map((m) => (
                            <span key={m.mes}>{mesCurto(m.mes)}</span>
                          ))}
                        </span>
                      )}
                    </th>
                  ) : (
                    <th key={c.s.numero} scope="col" data-coluna={c.s.numero} className="alu-notas-tabela__cabeca">
                      <button
                        type="button"
                        aria-pressed={c.s.numero === escolhido.numero}
                        aria-label={`${c.s.numero}º simulado, ${nomeDoMes(c.s.mes)}${c.s.fez ? '' : ', faltou'}. Escolher este simulado`}
                        className="alu-notas-tabela__botao-coluna"
                        onClick={() => onEscolherSimulado(c.s.numero)}
                      >
                        {estreito ? mesCurto(c.s.mes) : `${c.s.numero}º ${mesCurto(c.s.mes)}`}
                      </button>
                    </th>
                  ),
                )}
                {comVariacao && (
                  <th scope="col" className="alu-notas-tabela__variacao-cabeca">
                    <span className="alu-so-leitor">Variação no ano</span>
                  </th>
                )}
              </tr>
            </thead>
            <tbody>
              {linhas.map((linha, i) => {
                const geral = linha.indice < 0;
                const variacao = variacaoNoAno ? variacaoNoAno[i] : null;
                return (
                  <Fragment key={linha.nome}>
                    <tr>
                      <th scope="row" className="alu-notas-tabela__linha-cabeca">
                        <button
                          type="button"
                          aria-label={`${linha.nome}: ver no gráfico`}
                          className={`alu-notas-tabela__botao-linha${geral ? ' is-geral' : ''}`}
                          onClick={() => onEscolherMateria(linha.indice)}
                        >
                          {estreito ? linha.curto : linha.nome}
                        </button>
                      </th>
                      {colunas.map((c) => {
                        if (c.tipo === 'lacuna') {
                          return (
                            <td
                              key={`g${c.chave}`}
                              data-celula-lacuna={c.chave}
                              aria-hidden="true"
                              style={{ width: larguraDaLacuna, minWidth: larguraDaLacuna, maxWidth: larguraDaLacuna }}
                            />
                          );
                        }
                        const s = c.s;
                        const rotuloDoSimulado = `${s.numero}º simulado (${mesCurto(s.mes)})`;
                        if (!s.fez) {
                          const texto = `${linha.nome} · ${rotuloDoSimulado} · faltou`;
                          return (
                            <td
                              key={s.numero}
                              data-celula={s.numero}
                              // biome-ignore lint/a11y/noNoninteractiveTabindex: a célula tem dica no foco, como no desenho.
                              tabIndex={0}
                              aria-label={texto}
                              className="alu-notas-celula alu-notas-celula--faltou"
                              onMouseEnter={mostrar(texto)}
                              onMouseLeave={esconder}
                              onFocus={mostrar(texto)}
                              onBlur={esconder}
                              onClick={mostrar(texto)}
                            >
                              faltou
                            </td>
                          );
                        }
                        const m = geral ? null : s.materias[linha.indice];
                        const decimos = geral ? (s.decimos ?? 0) : (m?.decimos ?? 0);
                        const faixa = geral ? (s.faixa ?? 'intervir') : (m?.faixa ?? 'intervir');
                        const acertos = geral
                          ? `${s.acertos} de ${s.questoes} (${s.percentual}%)`
                          : m
                            ? `${m.acertos} de ${m.questoes} (${percentual(m.acertos, m.questoes)}%)`
                            : '';
                        const texto = `${linha.nome} · ${rotuloDoSimulado} · ${acertos} · ${fmtDecimos(decimos)} · ${FAIXAS[faixa].nome}`;
                        return (
                          <td
                            key={s.numero}
                            data-celula={s.numero}
                            // biome-ignore lint/a11y/noNoninteractiveTabindex: a célula tem dica no foco, como no desenho.
                            tabIndex={0}
                            aria-label={texto}
                            className={`alu-notas-celula alu-notas-celula--${faixa}`}
                            onMouseEnter={mostrar(texto)}
                            onMouseLeave={esconder}
                            onFocus={mostrar(texto)}
                            onBlur={esconder}
                            onClick={mostrar(texto)}
                          >
                            {fmtDecimos(decimos)}
                          </td>
                        );
                      })}
                      {comVariacao && (
                        <td className="alu-notas-tabela__variacao">
                          <span aria-hidden="true" className="alu-notas-tabela__seta">
                            →{' '}
                          </span>
                          <span className={variacao && variacao.decimos < 0 ? 'is-caiu' : undefined}>
                            {variacao ? fmtVariacao(variacao.decimos) : ''}
                          </span>
                        </td>
                      )}
                    </tr>
                    {geral && (
                      // biome-ignore lint/a11y/noAriaHiddenOnFocusable: falso positivo — a linha divisória não tem nada focável; o aria-hidden a tira da navegação da tabela.
                      <tr aria-hidden="true">
                        <td colSpan={1 + colunas.length + (comVariacao ? 1 : 0)} className="alu-notas-tabela__divisor" />
                      </tr>
                    )}
                  </Fragment>
                );
              })}
            </tbody>
          </table>

          {listras.map((caixa) => (
            <div
              key={`${caixa.l}-${caixa.t}`}
              aria-hidden="true"
              className="alu-notas-tabela__listras"
              style={{ left: caixa.l, top: caixa.t, width: caixa.w, height: caixa.h }}
            >
              {!estreito && <span>sem simulado</span>}
            </div>
          ))}
          {contorno && (
            <div
              aria-hidden="true"
              className="alu-notas-tabela__contorno"
              style={{ left: contorno.l, top: contorno.t, width: contorno.w, height: contorno.h }}
            />
          )}
          {dica && (
            <div role="tooltip" className="alu-notas-dica alu-notas-dica--tabela" style={{ left: esquerdaDaDica, top: dica.y }}>
              <span className="alu-notas-dica__linha2">{dica.texto}</span>
              <span className="alu-notas-dica__seta" style={{ left: `calc(50% + ${dica.x - esquerdaDaDica}px)` }} />
            </div>
          )}
        </div>
      </div>

      {variacaoNoAno && estreito && (
        <ul className="alu-notas-variacoes" aria-label="Variação no ano">
          {variacaoNoAno.map((v) => (
            <li key={v.nome}>
              {v.curto} <span className={v.decimos < 0 ? 'is-caiu' : undefined}>{fmtVariacao(v.decimos)}</span>
            </li>
          ))}
        </ul>
      )}

      <div className="alu-notas-legenda alu-notas-legenda--tabela">
        <ul aria-label="Legenda da tabela">
          {(['desafiar', 'acompanhar', 'intervir'] as const).map((f) => (
            <li key={f}>
              <span className={`alu-notas-legenda__quadrado alu-notas-celula--${f}`} aria-hidden="true" />
              {FAIXAS[f].nome}
            </li>
          ))}
          {simulados.some((s) => !s.fez) && (
            <li>
              <span className="alu-notas-legenda__quadrado alu-notas-celula--faltou" aria-hidden="true" />
              Faltou
            </li>
          )}
          {lacunas.length > 0 && (
            <li>
              <span className="alu-notas-legenda__quadrado alu-notas-legenda__listras" aria-hidden="true" />
              Sem simulado
            </li>
          )}
        </ul>
        <BotaoDasFaixas aberta={faixasAbertas} onAbrir={onAbrirFaixas} />
      </div>
    </>
  );
}

/** O "?" que abre as três faixas: 44px de alvo, 28px de desenho. */
export function BotaoDasFaixas({ aberta, onAbrir }: { aberta: boolean; onAbrir: () => void }) {
  return (
    <button
      type="button"
      aria-label="O que são as faixas"
      aria-haspopup="dialog"
      aria-expanded={aberta}
      className="alu-notas-ajuda"
      onClick={onAbrir}
    >
      <span aria-hidden="true">?</span>
    </button>
  );
}
