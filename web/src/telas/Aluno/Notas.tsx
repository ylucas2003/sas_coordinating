import { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState, useSyncExternalStore } from 'react';
import type { KeyboardEvent, ReactNode, RefObject } from 'react';
import { useSearchParams } from 'react-router-dom';

import {
  FAIXAS,
  MATERIAS,
  ORDEM_DAS_FAIXAS,
  analisarNotas,
  fmtDecimos,
  nomeDoMes,
  mesCurto,
  resumoDoAno,
  simuladoEscolhido,
} from '../../dominio/notasSas';
import type { AnaliseDasNotas, Destaque, SimuladoAnalisado } from '../../dominio/notasSas';
import { useMinhasNotas } from '../../hooks/notasSas';
import { GraficoDoAno } from './NotasGrafico';
import { BotaoDasFaixas, TabelaDoAno } from './NotasTabela';
import { EtiquetaDaFaixa, Medidor } from './pecas/FaixaDaNota';
import { Folha } from './pecas/Folha';

// A aba Notas do aluno SAS (docs/47 §13): os simulados do ano, da plataforma de
// provas de fora do Canvas. Só o SAS tem (capacidade `aluno.notas`).
//
// O desenho é o "Notas v2" do Claude Design, de 09/12, e as decisões dele que
// não se deduzem do código:
//
// - **Falta não é mês sem simulado.** "Faltou" é tracejado: o aluno estava na
//   lista da prova e não fez. "Sem simulado" é listrado: a escola não aplicou
//   prova naquele mês (julho, férias, e agosto). Antes de o aluno entrar no
//   programa não há nem um nem outro — a tela diz "desde que entrou".
// - **Três faixas, ditas por três canais**: nome, medidor de barras e
//   preenchimento (cheio, meio-tom, vazado). Nunca verde nem vermelho.
// - **Um escolhido só.** O simulado aberto na capa é o mesmo destacado nos
//   chips, no gráfico, nos cartões e na tabela, e mora no endereço
//   (`?simulado=N`), para o link e o voltar do navegador levarem a ele.
//
// Onde a tela se afasta do desenho está no docs/47 §13.4; a regra (faixa,
// destaques, falta e lacuna) está em `dominio/notasSas.ts`, testada sem DOM.

/** Corresponde a uma media query, acompanhando a mudança. O gráfico precisa de
 *  números (altura, margens), e por isso o corte de 900px do casco entra aqui
 *  em JavaScript, e não só no CSS. */
function useCorresponde(consulta: string): boolean {
  const assinar = useCallback(
    (avisar: () => void) => {
      const lista = window.matchMedia(consulta);
      lista.addEventListener('change', avisar);
      return () => lista.removeEventListener('change', avisar);
    },
    [consulta],
  );
  return useSyncExternalStore(
    assinar,
    () => window.matchMedia(consulta).matches,
    () => true,
  );
}

/** Rola até o elemento só se ele estiver fora da vista, descontando a barra de
 *  topo e a de baixo do celular. Devolve se rolou. */
function rolarSePreciso(el: HTMLElement, qual: 'capa' | 'ano', compacto: boolean): boolean {
  const r = el.getBoundingClientRect();
  const topo = compacto ? 53 : 0;
  const base = window.innerHeight - (compacto ? 64 : 0);
  const fora =
    qual === 'capa' ? r.top < topo - 2 || r.top > base - 100 : r.bottom < topo + 140 || r.top > base - 140;
  if (!fora) return false;
  const semMovimento = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  window.scrollTo({ top: window.scrollY + r.top - topo - 16, behavior: semMovimento ? 'auto' : 'smooth' });
  return true;
}

/** Teclas de seta, Home e End num grupo de botões com um só no Tab. */
function teclasDoGrupo(total: number, indice: number, escolher: (j: number) => void) {
  return (ev: KeyboardEvent<HTMLButtonElement>) => {
    let j: number | null = null;
    if (ev.key === 'ArrowRight' || ev.key === 'ArrowDown') j = (indice + 1) % total;
    else if (ev.key === 'ArrowLeft' || ev.key === 'ArrowUp') j = (indice - 1 + total) % total;
    else if (ev.key === 'Home') j = 0;
    else if (ev.key === 'End') j = total - 1;
    if (j === null) return;
    ev.preventDefault();
    const grupo = ev.currentTarget.closest('[data-grupo]');
    escolher(j);
    grupo?.querySelectorAll<HTMLButtonElement>('[data-rova]')[j]?.focus();
  };
}

type Vista = 'grafico' | 'tabela';

export function Notas() {
  const consulta = useMinhasNotas();
  const [params, setParams] = useSearchParams();
  const compacto = !useCorresponde('(min-width: 900px)');
  const estreito = !useCorresponde('(min-width: 640px)');
  const [materia, setMateria] = useState(-1);
  const [vista, setVista] = useState<Vista>('grafico');
  const [faixasAbertas, setFaixasAbertas] = useState(false);
  const capa = useRef<HTMLDivElement>(null);
  const ano = useRef<HTMLElement>(null);
  const rolarPara = useRef<'capa' | 'ano' | null>(null);

  const analise = useMemo(() => (consulta.data ? analisarNotas(consulta.data) : null), [consulta.data]);
  const doEndereco = Number(params.get('simulado')) || null;
  const escolhido = analise ? simuladoEscolhido(analise, doEndereco) : null;

  // Depois de escolher, a seção que mudou tem de estar à vista. Roda depois do
  // render, que é quando a capa já mostra o simulado novo.
  useEffect(() => {
    const qual = rolarPara.current;
    rolarPara.current = null;
    const el = qual === 'capa' ? capa.current : qual === 'ano' ? ano.current : null;
    if (!qual || !el) return;
    if (rolarSePreciso(el, qual, compacto) && qual === 'capa') {
      // O pulso da borda diz "foi aqui que mudou" depois da rolagem.
      el.classList.remove('is-pulsando');
      void el.offsetWidth;
      el.classList.add('is-pulsando');
    }
  });

  function escolherSimulado(numero: number) {
    rolarPara.current = 'capa';
    setParams(
      (atual) => {
        const novo = new URLSearchParams(atual);
        novo.set('simulado', String(numero));
        return novo;
      },
      { replace: true },
    );
  }

  function escolherMateria(indice: number) {
    rolarPara.current = 'ano';
    setMateria(indice);
    setVista('grafico');
  }

  if (consulta.isError) {
    return (
      <div className="alu-notas">
        <h1 className="alu-titulo-tela">Notas</h1>
        <Mensagem titulo="Não conseguimos carregar suas notas" texto="Verifique sua conexão e tente de novo.">
          <button type="button" className="alu-tecla" onClick={() => void consulta.refetch()}>
            Tentar de novo
          </button>
        </Mensagem>
      </div>
    );
  }

  if (consulta.isPending || !analise) {
    return (
      <div className="alu-notas" aria-busy="true">
        <h1 className="alu-titulo-tela">Notas</h1>
        <div className="alu-notas-capa alu-notas-capa--carregando">
          <p className="alu-notas-mensagem__texto">Carregando suas notas…</p>
        </div>
      </div>
    );
  }

  if (!escolhido) {
    return (
      <div className="alu-notas">
        <h1 className="alu-titulo-tela">Notas</h1>
        <Mensagem
          titulo="Suas notas vão aparecer aqui"
          texto="Quando você fizer o primeiro simulado, a nota e os acertos por matéria aparecem nesta aba."
        />
      </div>
    );
  }

  return (
    <div className="alu-notas">
      <h1 className="alu-titulo-tela">Notas</h1>

      <section aria-label="Capa do simulado">
        <Capa
          refCapa={capa}
          analise={analise}
          escolhido={escolhido}
          estreito={estreito}
          faixasAbertas={faixasAbertas}
          onEscolherMateria={escolherMateria}
          onAbrirFaixas={() => setFaixasAbertas(true)}
        />
        <SeusSimulados analise={analise} escolhido={escolhido} onEscolher={escolherSimulado} />
      </section>

      <section ref={ano} aria-label="Seu ano" className="alu-notas-ano">
        <div className="alu-notas-ano__cabeca">
          <span className="alu-olho">Seu ano</span>
          <div role="tablist" aria-label="Modo de visualização" data-grupo="vista" className="alu-notas-segmentos">
            {(
              [
                ['grafico', 'Gráfico'],
                ['tabela', 'Tabela'],
              ] as const
            ).map(([chave, rotulo], i, todas) => (
              <button
                key={chave}
                type="button"
                role="tab"
                data-rova
                aria-selected={vista === chave}
                aria-controls="notas-seu-ano-vista"
                tabIndex={vista === chave ? 0 : -1}
                className="alu-notas-segmento"
                onClick={() => setVista(chave)}
                onKeyDown={teclasDoGrupo(todas.length, i, (j) => setVista(todas[j][0]))}
              >
                {rotulo}
              </button>
            ))}
          </div>
        </div>

        <div id="notas-seu-ano-vista" role="tabpanel" key={vista} className="alu-notas-ano__vista">
          {vista === 'grafico' ? (
            <>
              {/* biome-ignore lint/a11y/useSemanticElements: grupo de botões com setas e um só no Tab; <fieldset> traria borda e legenda que o desenho não tem. */}
              <div role="group" aria-label="Escolher matéria" data-grupo="materia" className="alu-notas-chips alu-notas-chips--materia">
                {[{ nome: 'Geral', indice: -1 }, ...MATERIAS.map((m, indice) => ({ nome: m.nome, indice }))].map(
                  (opcao, i, todas) => (
                    <button
                      key={opcao.nome}
                      type="button"
                      data-rova
                      aria-pressed={materia === opcao.indice}
                      tabIndex={materia === opcao.indice ? 0 : -1}
                      className="alu-notas-chip"
                      onClick={() => setMateria(opcao.indice)}
                      onKeyDown={teclasDoGrupo(todas.length, i, (j) => setMateria(todas[j].indice))}
                    >
                      {opcao.nome}
                    </button>
                  ),
                )}
              </div>
              <GraficoDoAno
                analise={analise}
                escolhido={escolhido}
                materia={materia}
                compacto={compacto}
                estreito={estreito}
                onEscolherSimulado={escolherSimulado}
                onEscolherMateria={escolherMateria}
              />
            </>
          ) : (
            <TabelaDoAno
              analise={analise}
              escolhido={escolhido}
              estreito={estreito}
              onEscolherSimulado={escolherSimulado}
              onEscolherMateria={escolherMateria}
              faixasAbertas={faixasAbertas}
              onAbrirFaixas={() => setFaixasAbertas(true)}
            />
          )}
        </div>
      </section>

      <Folha
        aberta={faixasAbertas}
        titulo="As três faixas"
        altura="meio"
        className="alu-notas-folha"
        onFechar={() => setFaixasAbertas(false)}
        rodape={
          <button type="button" className="alu-tecla alu-tecla--larga" onClick={() => setFaixasAbertas(false)}>
            Fechar
          </button>
        }
      >
        <ul className="alu-notas-faixas">
          {ORDEM_DAS_FAIXAS.map((f) => (
            <li key={f}>
              <span className="alu-notas-faixas__topo">
                <EtiquetaDaFaixa faixa={f} />
                <span className="alu-notas-faixas__regra">{FAIXAS[f].regra}</span>
              </span>
              <p>{FAIXAS[f].texto}</p>
            </li>
          ))}
        </ul>
        <ul className="alu-notas-faixas alu-notas-faixas--outras">
          <li>
            <span className="alu-notas-legenda__falta" aria-hidden="true" />
            <span>
              <strong>Faltou:</strong> você não fez o simulado.
            </span>
          </li>
          <li>
            <span className="alu-notas-legenda__quadrado alu-notas-legenda__listras" aria-hidden="true" />
            <span>
              <strong>Sem simulado:</strong> não teve prova naquele mês.
            </span>
          </li>
        </ul>
      </Folha>
    </div>
  );
}

function Mensagem({ titulo, texto, children }: { titulo: string; texto: string; children?: ReactNode }) {
  return (
    <div className="alu-notas-mensagem">
      <svg width="72" height="72" viewBox="0 0 56 56" aria-hidden="true" className="alu-notas-icone">
        <path d="M15 7h18l9 9v31a2 2 0 0 1-2 2H15a2 2 0 0 1-2-2V9a2 2 0 0 1 2-2z" className="is-preenchido" />
        <path d="M33 7v9h9" />
        <path d="M20 26h16M20 33h16M20 40h10" />
      </svg>
      <h2 className="alu-notas-mensagem__titulo">{titulo}</h2>
      <p className="alu-notas-mensagem__texto">{texto}</p>
      {children}
    </div>
  );
}

interface PropsCapa {
  refCapa: RefObject<HTMLDivElement | null>;
  analise: AnaliseDasNotas;
  escolhido: SimuladoAnalisado;
  estreito: boolean;
  faixasAbertas: boolean;
  onEscolherMateria: (indice: number) => void;
  onAbrirFaixas: () => void;
}

function Capa({ refCapa, analise, escolhido, estreito, faixasAbertas, onEscolherMateria, onAbrirFaixas }: PropsCapa) {
  const ultimo = analise.ultimoFeito?.numero === escolhido.numero;
  const olho = `${ultimo ? 'Último simulado · ' : ''}${escolhido.numero}º simulado ITA · ${nomeDoMes(escolhido.mes)}`;

  return (
    <>
      <div ref={refCapa} className={`alu-notas-capa${escolhido.fez ? '' : ' is-faltou'}`}>
        <div key={escolhido.numero} className="alu-notas-capa__lado alu-notas-entra" aria-live="polite">
          <div className="alu-olho">{olho}</div>
          {escolhido.fez && escolhido.decimos != null && escolhido.faixa ? (
            <>
              <div className="alu-notas-capa__nota">
                <span className="alu-magnitude">{fmtDecimos(escolhido.decimos)}</span>
                <span className="alu-notas-capa__de-dez">/10</span>
              </div>
              <div className="alu-notas-capa__acertos">
                {`${escolhido.percentual}% de acertos · ${escolhido.acertos} de ${escolhido.questoes}`}
              </div>
              <div className="alu-notas-capa__selos">
                {escolhido.pilula && (
                  <span className={`alu-notas-pilula${escolhido.pilula.subiu ? ' is-subiu' : ''}`}>
                    {escolhido.pilula.texto}
                  </span>
                )}
                <span className="alu-notas-capa__faixa">
                  <EtiquetaDaFaixa faixa={escolhido.faixa} />
                  <BotaoDasFaixas aberta={faixasAbertas} onAbrir={onAbrirFaixas} />
                </span>
              </div>
            </>
          ) : (
            <div className="alu-notas-capa__faltou">
              <span className="alu-notas-capa__circulo" aria-hidden="true">
                —
              </span>
              <div>
                <div className="alu-notas-capa__faltou-titulo">Faltou</div>
                <div className="alu-notas-capa__faltou-texto">Você não fez este simulado.</div>
              </div>
            </div>
          )}
        </div>

        {escolhido.fez && (
          <div className="alu-notas-capa__materias">
            {escolhido.materias.map((m) => (
              <button
                key={m.nome}
                type="button"
                className="alu-notas-barra"
                aria-label={`${m.nome}: ${m.acertos} de ${m.questoes}, nota ${fmtDecimos(m.decimos)}, ${FAIXAS[m.faixa].nome}. Ver no gráfico do ano`}
                onClick={() => onEscolherMateria(MATERIAS.findIndex((x) => x.nome === m.nome))}
              >
                <span className="alu-notas-barra__nome">{m.nome}</span>
                <span className="alu-notas-barra__trilho">
                  <span className="alu-notas-barra__cheio" style={{ width: `${Math.min(100, m.decimos)}%` }} />
                  <span className="alu-notas-barra__corte" style={{ left: 'calc(50% - 1px)' }} />
                  <span className="alu-notas-barra__corte" style={{ left: 'calc(70% - 1px)' }} />
                </span>
                <span className="alu-notas-barra__valor">
                  <span>{`${m.acertos} de ${m.questoes}`}</span>
                  {estreito ? <Medidor nivel={FAIXAS[m.faixa].nivel} /> : <EtiquetaDaFaixa faixa={m.faixa} pequena />}
                </span>
              </button>
            ))}
          </div>
        )}
      </div>

      {escolhido.fez ? (
        <Destaques key={escolhido.numero} destaques={escolhido.destaques} estreito={estreito} />
      ) : (
        <p className="alu-notas-capa__outros">Os outros simulados continuam aqui embaixo.</p>
      )}
    </>
  );
}

const ICONES_DOS_DESTAQUES: Record<Destaque['tipo'], ReactNode> = {
  melhor: (
    <>
      <path d="M19 10h18v11a9 9 0 0 1-18 0z" className="is-preenchido" />
      <path d="M19 14h-5a6 6 0 0 0 6 7.5M37 14h5a6 6 0 0 1-6 7.5" />
      <path d="M28 30v7M21 46h14M23 46v-5a4 4 0 0 1 4-4h2a4 4 0 0 1 4 4v5" />
    </>
  ),
  subiu: (
    <>
      <rect x="10" y="32" width="8" height="14" rx="2" />
      <rect x="24" y="25" width="8" height="21" rx="2" />
      <rect x="38" y="18" width="8" height="28" rx="2" className="is-preenchido" />
      <path d="M9 24l12-10 6 4 14-10" />
      <path d="M35 8h6v6" />
    </>
  ),
  olhar: (
    <>
      <path d="M5 28s8.5-13 23-13 23 13 23 13-8.5 13-23 13S5 28 5 28z" />
      <circle cx="28" cy="28" r="7" className="is-preenchido" />
      <circle cx="28" cy="28" r="2.5" className="is-cheio" />
    </>
  ),
  partida: (
    <>
      <path d="M15 48V8" />
      <path d="M15 10h25l-6 8 6 8H15" className="is-preenchido" />
    </>
  ),
};

function Destaques({ destaques, estreito }: { destaques: Destaque[]; estreito: boolean }) {
  const [atual, setAtual] = useState(0);
  return (
    <div className="alu-notas-entra">
      <ul
        className="alu-notas-destaques"
        aria-label="Destaques do simulado"
        onScroll={(ev) => {
          if (!estreito) return;
          const el = ev.currentTarget;
          const primeiro = el.firstElementChild;
          if (!primeiro) return;
          const i = Math.min(
            destaques.length - 1,
            Math.round(el.scrollLeft / (primeiro.getBoundingClientRect().width + 12)),
          );
          if (i !== atual) setAtual(i);
        }}
      >
        {destaques.map((d) => (
          <li key={d.tipo} className="alu-notas-destaque">
            <div className="alu-notas-destaque__texto">
              <span className="alu-olho">{d.rotulo}</span>
              <span className="alu-notas-destaque__frase">{d.texto}</span>
              {d.faixa && <EtiquetaDaFaixa faixa={d.faixa} pequena />}
            </div>
            <svg width="56" height="56" viewBox="0 0 56 56" aria-hidden="true" className="alu-notas-icone">
              {ICONES_DOS_DESTAQUES[d.tipo]}
            </svg>
          </li>
        ))}
      </ul>
      {estreito && (
        <div className="alu-notas-pontos" aria-hidden="true">
          {destaques.map((d, i) => (
            <span key={d.tipo} className={i === atual ? 'is-atual' : undefined} />
          ))}
        </div>
      )}
    </div>
  );
}

function SeusSimulados({
  analise,
  escolhido,
  onEscolher,
}: {
  analise: AnaliseDasNotas;
  escolhido: SimuladoAnalisado;
  onEscolher: (numero: number) => void;
}) {
  const fila = useRef<HTMLDivElement>(null);

  // No celular a fila rola de lado e começa no FIM: o simulado mais recente é
  // o que o aluno quer ver primeiro.
  useLayoutEffect(() => {
    const el = fila.current;
    if (el) el.scrollLeft = el.scrollWidth;
  }, []);

  return (
    <>
      <h2 className="alu-notas-subtitulo">Seus simulados</h2>
      {/* biome-ignore lint/a11y/useSemanticElements: grupo de botões com setas e um só no Tab; <fieldset> traria borda e legenda que o desenho não tem. */}
      <div ref={fila} role="group" aria-label="Escolher simulado" data-grupo="simulados" className="alu-notas-chips alu-notas-chips--simulados">
        {analise.simulados.map((s: SimuladoAnalisado, i, todos) => {
          const ativo = s.numero === escolhido.numero;
          return (
            <button
              key={s.numero}
              type="button"
              data-rova
              aria-pressed={ativo}
              aria-label={`${s.numero}º simulado, ${nomeDoMes(s.mes)}: ${s.fez && s.decimos != null && s.faixa ? `${fmtDecimos(s.decimos)}, ${FAIXAS[s.faixa].nome}` : 'faltou'}`}
              tabIndex={ativo ? 0 : -1}
              className={`alu-notas-chip alu-notas-chip--simulado${s.fez ? '' : ' is-faltou'}`}
              onClick={() => onEscolher(s.numero)}
              onKeyDown={teclasDoGrupo(todos.length, i, (j) => onEscolher(todos[j].numero))}
            >
              {!s.fez && <span className="alu-notas-chip__falta" aria-hidden="true" />}
              <span>{`${s.numero}º · ${mesCurto(s.mes)} · ${s.fez && s.decimos != null ? fmtDecimos(s.decimos) : 'faltou'}`}</span>
              {s.fez && s.faixa && <Medidor nivel={FAIXAS[s.faixa].nivel} />}
            </button>
          );
        })}
      </div>
      <p className="alu-notas-resumo">{resumoDoAno(analise)}</p>
    </>
  );
}
