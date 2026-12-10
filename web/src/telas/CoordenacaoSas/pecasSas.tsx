import { useCallback, useEffect, useState } from 'react';
import type { CSSProperties, MouseEvent as EventoDoMouse, ReactNode } from 'react';
import { useLocation } from 'react-router-dom';

import { Esqueleto } from '../../componentes/ui/Esqueleto';
import { MINIMO } from '../../dominio/frequenciaSas';
import type { Dica, FaixaDeFrequencia } from '../../dominio/frequenciaSas';
import { FAIXAS } from '../../dominio/notasSas';
import type { Faixa } from '../../dominio/notasSas';
import { lerCaminhoDaTurma } from '../../dominio/turmasSas';
import type { TurmaSas } from '../../dominio/turmasSas';

// As peças que as telas da coordenação SAS dividem (docs/47 §14): a barra de
// frequência com a régua do mínimo, a pílula da faixa da NOTA, a dica flutuante
// e o estado de carga.
//
// A barra segue as regras R1–R7 da coordenação
// (docs/brief-claude-design-coordenacao.md): acima do mínimo é PREENCHIDO,
// abaixo é VAZADO, a régua de ouro está sempre desenhada, e a intensidade —
// claro de 50% a 69%, cheio de 70% em diante, traço mais grosso quanto mais
// abaixo — carrega a distância. O vermelho fica só na etiqueta "−7 p.p.".

/** A turma e o item do endereço. As rotas só montam estas telas com uma turma válida. */
export function useTurmaDoEndereco(): { turma: TurmaSas; item: string | null } {
  const { pathname } = useLocation();
  const lido = lerCaminhoDaTurma(pathname);
  return { turma: lido?.turma ?? 1, item: lido?.item ?? null };
}

/** A barra de frequência: trilho, preenchimento e a régua de 50%. */
export function BarraDeFrequencia({
  porcentagem,
  faixa,
  larga = false,
}: {
  porcentagem: number | null;
  faixa: FaixaDeFrequencia | null;
  /** Ocupa a coluna inteira (ficha do aluno), em vez da largura fixa da tabela. */
  larga?: boolean;
}) {
  const estilo: CSSProperties | undefined =
    porcentagem == null
      ? undefined
      : faixa === 'abaixo'
        ? ({
            '--csas-largura': `${porcentagem}%`,
            // De 1,5px no mínimo a 3,5px em zero: o traço engrossa com a distância (R3).
            '--csas-traco': `${(1.5 + ((MINIMO - porcentagem) / MINIMO) * 2).toFixed(2)}px`,
          } as CSSProperties)
        : ({ '--csas-largura': `${porcentagem}%` } as CSSProperties);
  return (
    <span className={`csas-barra${larga ? ' csas-barra--larga' : ''}`} aria-hidden="true">
      {porcentagem != null && faixa && (
        <span className={`csas-barra__valor csas-barra__valor--${faixa}`} style={estilo} />
      )}
      <span className="csas-barra__regua" />
    </span>
  );
}

/** "mínimo 50%", em ouro, em cima da régua da coluna. */
export function RotuloDoMinimo() {
  return (
    <span className="csas-minimo" aria-hidden="true">
      <span className="csas-minimo__texto">mínimo {MINIMO}%</span>
    </span>
  );
}

/**
 * A faixa de uma NOTA de simulado — Desafiar, Acompanhar ou Intervir —, com a
 * régua da aba Notas do aluno (`dominio/notasSas.ts`: 7,0 e 5,0). É a ÚNICA
 * peça da coordenação SAS que diz essas palavras (docs/47 §14.6): a faixa da
 * nota de um simulado, ou a recomendação do aluno, que é a faixa da nota do
 * último simulado que ele fez (`dominio/simuladosSas.ts`). Frequência nunca
 * passa por aqui.
 */
export function PilulaDaFaixaDaNota({ faixa, grande = false }: { faixa: Faixa | null; grande?: boolean }) {
  if (!faixa) return <span className="csas-pilula csas-pilula--sem">—</span>;
  return (
    <span className={`csas-pilula csas-pilula--nota-${faixa}${grande ? ' csas-pilula--grande' : ''}`}>
      {FAIXAS[faixa].nome}
    </span>
  );
}

/** Carregando, falhou, ou o conteúdo. A falha diz o que não veio e oferece de novo. */
export function EstadoDaCarga({
  carregando,
  falhou,
  oQue,
  tentarDeNovo,
}: {
  carregando: boolean;
  falhou: boolean;
  oQue: string;
  tentarDeNovo: () => void;
}) {
  if (carregando) return <Esqueleto />;
  if (!falhou) return null;
  return (
    <div className="csas-vazio">
      <p className="csas-vazio__frase">{`Não deu para carregar ${oQue} agora.`}</p>
      <button type="button" className="btn btn--ghost" onClick={tentarDeNovo}>
        Tentar de novo
      </button>
    </div>
  );
}

export function Vazio({ frase }: { frase: string }) {
  return (
    <div className="csas-vazio">
      <p className="csas-vazio__frase">{frase}</p>
    </div>
  );
}

// ─── A faixa de filtros ──────────────────────────────────────────────────

export interface GrupoDeFiltro {
  chave: string;
  rotulo: string;
  corpo: ReactNode;
}

/**
 * A faixa de filtros das telas SAS: as classes e as pílulas da `BarraFiltros`
 * da coordenação, mas SEMPRE ABERTA, quebrando em linhas como no desenho.
 *
 * A `BarraFiltros` recolhe a faixa quando ela passa de uma linha, e aqui passa
 * sempre (dez meses de período e sete matérias): a lista abria com a BUSCA
 * escondida atrás de um clique, e a aba Aulas com o "Agrupar por" escondido —
 * o requisito é "lista nominal buscável" (docs/47 §14.1). Aberta, nenhum
 * filtro em vigor fica invisível, que é a regra que o recolher existe para
 * proteger.
 */
export function FaixaDeFiltros({
  grupos,
  onLimpar,
  algumAtivo,
}: {
  grupos: Array<GrupoDeFiltro | false>;
  onLimpar: () => void;
  algumAtivo: boolean;
}) {
  return (
    <div className="barra-filtros csas-filtros">
      {grupos
        .filter((g): g is GrupoDeFiltro => Boolean(g))
        .map((g) => (
          <div key={g.chave} className="barra-filtros__grupo csas-filtros__grupo">
            <span className="barra-filtros__rotulo" id={`csas-filtro-${g.chave}`}>
              {g.rotulo}
            </span>
            {/* biome-ignore lint/a11y/useSemanticElements: o mesmo `div role="group"` da `BarraFiltros`, para as pílulas terem a mesma métrica. */}
            <div className="barra-filtros__grupo" role="group" aria-labelledby={`csas-filtro-${g.chave}`}>
              {g.corpo}
            </div>
          </div>
        ))}
      <button type="button" className="barra-filtros__limpar" disabled={!algumAtivo} onClick={onLimpar}>
        Limpar filtros
      </button>
    </div>
  );
}

// ─── A dica flutuante ────────────────────────────────────────────────────

interface DicaAberta extends Dica {
  x: number;
  topo: number;
  base: number;
}

/**
 * A dica das células e dos pontos: posição fixa, acima do alvo (ou abaixo, no
 * topo da tela). Some ao rolar e com Esc. É só para o mouse: o mesmo texto vai
 * no `aria-label` do alvo, e é ele que o leitor de tela lê.
 */
export function useDica() {
  const [dica, setDica] = useState<DicaAberta | null>(null);

  useEffect(() => {
    if (!dica) return;
    const fechar = () => setDica(null);
    const tecla = (e: KeyboardEvent) => {
      if (e.key === 'Escape') fechar();
    };
    window.addEventListener('scroll', fechar, true);
    document.addEventListener('keydown', tecla);
    return () => {
      window.removeEventListener('scroll', fechar, true);
      document.removeEventListener('keydown', tecla);
    };
  }, [dica]);

  const abrir = useCallback((alvo: Element, conteudo: Dica) => {
    const r = alvo.getBoundingClientRect();
    setDica({ ...conteudo, x: r.left + r.width / 2, topo: r.top, base: r.bottom });
  }, []);
  const fechar = useCallback(() => setDica(null), []);

  return { dica, abrir, fechar };
}

export function DicaFlutuante({ dica }: { dica: DicaAberta | null }) {
  if (!dica) return null;
  const embaixo = dica.topo < 150;
  return (
    <div
      role="tooltip"
      className={`csas-dica${embaixo ? ' csas-dica--embaixo' : ''}`}
      style={{ left: dica.x, top: embaixo ? dica.base + 10 : dica.topo - 10 }}
    >
      <div className="csas-dica__titulo">{dica.titulo}</div>
      {dica.linhas.map((l, i) => (
        // biome-ignore lint/suspicious/noArrayIndexKey: as linhas não reordenam enquanto a dica está aberta.
        <div key={i} className={`csas-dica__linha${l.apagada ? ' is-apagada' : ''}`}>
          {l.texto}
        </div>
      ))}
    </div>
  );
}

/** Para o `onMouseOver` de uma tabela inteira: acha a célula com `data-dica`. */
export function alvoDaDica(e: EventoDoMouse): HTMLElement | null {
  const alvo = (e.target as HTMLElement).closest<HTMLElement>('[data-dica]');
  return alvo && e.currentTarget.contains(alvo) ? alvo : null;
}

/** Iniciais para o avatar da ficha: "Caio Henrique Souza" → "CH". */
export function iniciais(nome: string): string {
  const partes = nome.split(/\s+/).filter(Boolean);
  return ((partes[0]?.[0] ?? '') + (partes[1]?.[0] ?? '')).toUpperCase();
}
