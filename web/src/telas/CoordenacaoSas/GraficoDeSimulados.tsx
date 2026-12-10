import { useLayoutEffect, useRef } from 'react';
import type { Dica } from '../../dominio/frequenciaSas';
import { fmtDecimos } from '../../dominio/notasSas';
import { DicaFlutuante, useDica } from './pecasSas';

// A linha dos simulados, da aba Provas e da ficha do aluno (docs/47 §14.2).
//
// Duas séries e um eixo só, de 0 a 10: a medida (DADO, azul, traço de 3px e
// ponto de 7px com o número em cima) e a comparação (REFERÊNCIA, cinza, traço
// de 2px e ponto de 4px, sem número). A diferença de espessura e de marcador é
// a segunda codificação: o cinza contra o fundo claro fica abaixo de 3:1, e a
// tabela logo abaixo do gráfico tem os mesmos valores (R5; skill dataviz).
//
// Simulado não tem nota de corte, e por isso NÃO há linha de ouro aqui — a
// régua de 5,0 e 7,0 é da aba Notas do aluno, não desta tela.
//
// Onde não há nota a linha QUEBRA, em vez de ligar o ponto anterior ao
// seguinte: uma linha contínua por cima da falta desenharia uma nota que não
// existiu.

export interface PontoDoGrafico {
  chave: string;
  /** "5º out", embaixo do ponto. */
  rotulo: string;
  /** Em décimos; nulo quando não há nota. */
  valor: number | null;
  referencia: number | null;
  /** O que escrever no lugar do ponto que falta: "faltou". Nulo = só a quebra. */
  ausencia?: string | null;
  /** A barra de participação embaixo do rótulo (aba Provas). */
  barra?: { fracao: number; texto: string } | null;
  dica: Dica;
}

const L = 1000;
const ESQ = 56;
const DIR = 980;
const TOPO = 28;
const ALTURA_DO_PLOT = 196;
const BASE = TOPO + ALTURA_DO_PLOT;
const MARCAS = [0, 2, 4, 6, 8, 10];

const y = (decimos: number) => TOPO + (1 - decimos / 100) * ALTURA_DO_PLOT;

function caminho(xs: number[], valores: Array<number | null>): string {
  let d = '';
  let aberto = false;
  valores.forEach((v, j) => {
    if (v == null) {
      aberto = false;
      return;
    }
    d += `${aberto ? 'L' : 'M'}${xs[j].toFixed(1)} ${y(v).toFixed(1)}`;
    aberto = true;
  });
  return d;
}

export function GraficoDeSimulados({
  pontos,
  titulo,
  nomeDaSerie,
  nomeDaReferencia,
}: {
  pontos: PontoDoGrafico[];
  /** O `aria-label` do gráfico: diga o que ele compara. */
  titulo: string;
  nomeDaSerie: string;
  nomeDaReferencia: string;
}) {
  const { dica, abrir, fechar } = useDica();
  // Quando o gráfico rola de lado (celular), ele abre no fim: o simulado mais
  // recente é o que se veio ver. No notebook não há rolagem e isto não faz nada.
  const rolagem = useRef<HTMLDivElement>(null);
  const quantos = pontos.length;
  useLayoutEffect(() => {
    const caixa = rolagem.current;
    if (caixa && quantos > 0) caixa.scrollLeft = caixa.scrollWidth;
  }, [quantos]);
  const comBarras = pontos.some((p) => p.barra);
  const A = comBarras ? 310 : 252;
  const passo = (DIR - ESQ) / Math.max(pontos.length, 1);
  const xs = pontos.map((_, j) => ESQ + passo * (j + 0.5));
  const larguraDaBarra = Math.min(150, passo - 24);

  // Rótulo HTML por cima do SVG, em % do viewBox: o texto fica no tamanho da
  // tela, e não escalado junto com o desenho.
  const em = (x: number, yv: number) => ({ left: `${(x / L) * 100}%`, top: `${(yv / A) * 100}%` });

  return (
    <div className="csas-grafico">
      <div className="csas-grafico__legenda">
        <span className="csas-grafico__item">
          <span className="csas-grafico__traco csas-grafico__traco--serie" aria-hidden="true" />
          {nomeDaSerie}
        </span>
        <span className="csas-grafico__item">
          <span className="csas-grafico__traco csas-grafico__traco--referencia" aria-hidden="true" />
          {nomeDaReferencia}
        </span>
        {pontos.some((p) => p.valor == null && p.ausencia) && (
          <span className="csas-grafico__item">
            <span className="csas-grafico__falta" aria-hidden="true" />
            faltou
          </span>
        )}
      </div>
      {/* No celular o gráfico guarda uma largura mínima e a caixa rola de lado,
          como as tabelas: espremido em 320px, o eixo e os rótulos se encavalam. */}
      <div className="csas-grafico__rolagem" ref={rolagem}>
        <div className="csas-grafico__area">
          <svg viewBox={`0 0 ${L} ${A}`} width="100%" role="img" aria-label={titulo} className="csas-grafico__svg">
            {MARCAS.map((m) => (
              <line key={m} x1={ESQ} x2={DIR} y1={y(m * 10)} y2={y(m * 10)} className="csas-grafico__grade" />
            ))}
            <path d={caminho(xs, pontos.map((p) => p.referencia))} className="csas-grafico__linha--referencia" />
            {pontos.map((p, j) =>
              p.referencia == null ? null : (
                <circle key={`r${p.chave}`} cx={xs[j]} cy={y(p.referencia)} r={4} className="csas-grafico__ponto--referencia" />
              ),
            )}
            <path d={caminho(xs, pontos.map((p) => p.valor))} className="csas-grafico__linha--serie" />
            {pontos.map((p, j) =>
              p.valor != null ? (
                <circle key={`v${p.chave}`} cx={xs[j]} cy={y(p.valor)} r={7} className="csas-grafico__ponto--serie" />
              ) : p.ausencia ? (
                <circle key={`a${p.chave}`} cx={xs[j]} cy={BASE} r={7} className="csas-grafico__ponto--falta" />
              ) : null,
            )}
            {comBarras &&
              pontos.map((p, j) =>
                p.barra ? (
                  <g key={`b${p.chave}`}>
                    <rect x={xs[j] - larguraDaBarra / 2} y={258} width={larguraDaBarra} height={12} rx={6} className="csas-grafico__trilho" />
                    <rect
                      x={xs[j] - larguraDaBarra / 2}
                      y={258}
                      width={Math.max(larguraDaBarra * p.barra.fracao, p.barra.fracao > 0 ? 12 : 0)}
                      height={12}
                      rx={6}
                      className="csas-grafico__barra"
                    />
                  </g>
                ) : null,
              )}
            {/* O alvo do mouse é a coluna inteira, maior que o ponto. */}
            {pontos.map((p, j) => (
              <rect
                key={`h${p.chave}`}
                x={xs[j] - passo / 2}
                y={0}
                width={passo}
                height={A}
                className="csas-grafico__alvo"
                onMouseEnter={(e) => abrir(e.currentTarget, p.dica)}
                onMouseLeave={fechar}
              />
            ))}
          </svg>
          <div className="csas-grafico__rotulos" aria-hidden="true">
            {MARCAS.map((m) => (
              <span key={m} className="csas-grafico__eixo" style={em(ESQ - 12, y(m * 10))}>
                {m}
              </span>
            ))}
            {pontos.map((p, j) => {
              if (p.valor == null) {
                return p.ausencia ? (
                  <span key={p.chave} className="csas-grafico__ausencia" style={em(xs[j], BASE - 20)}>
                    {p.ausencia}
                  </span>
                ) : null;
              }
              // Em cima do ponto, ou embaixo quando a referência está acima dele —
              // para o número não cair em cima da linha cinza.
              const embaixo = p.referencia != null && p.referencia > p.valor;
              return (
                <span key={p.chave} className="csas-grafico__valor" style={em(xs[j], y(p.valor) + (embaixo ? 24 : -22))}>
                  {fmtDecimos(p.valor)}
                </span>
              );
            })}
            {pontos.map((p, j) => (
              <span key={`x${p.chave}`} className="csas-grafico__x" style={em(xs[j], BASE + 18)}>
                {p.rotulo}
              </span>
            ))}
            {pontos.map((p, j) =>
              p.barra ? (
                <span key={`t${p.chave}`} className="csas-grafico__participacao" style={em(xs[j], 290)}>
                  {p.barra.texto}
                </span>
              ) : null,
            )}
          </div>
        </div>
      </div>
      <DicaFlutuante dica={dica} />
    </div>
  );
}
