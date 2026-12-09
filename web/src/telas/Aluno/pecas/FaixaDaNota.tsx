import { FAIXAS } from '../../../dominio/notasSas';
import type { Faixa } from '../../../dominio/notasSas';

// As duas peças da faixa da aba Notas (docs/47 §13): o medidor de três barras e
// a etiqueta. A faixa é dita por TRÊS canais ao mesmo tempo — nome, quantas
// barras cheias e o preenchimento da etiqueta —, para não depender só de cor:
// Desafiar é cheio, Acompanhar é meio-tom, Intervir é vazado (a regra "vazio é
// vazado" de aluno-tokens.css, e nunca vermelho).

/** Três barrinhas; `nivel` delas cheias. Na cor do texto em volta. */
export function Medidor({ nivel }: { nivel: number }) {
  return (
    <span className="alu-notas-medidor" aria-hidden="true">
      {[0, 1, 2].map((i) => (
        <span key={i} className={i < nivel ? 'is-cheia' : undefined} />
      ))}
    </span>
  );
}

interface Props {
  /** `faltou` é a etiqueta tracejada de quem não fez. */
  faixa: Faixa | 'faltou';
  pequena?: boolean;
}

export function EtiquetaDaFaixa({ faixa, pequena = false }: Props) {
  const classe = `alu-notas-etiqueta alu-notas-etiqueta--${faixa}${pequena ? ' alu-notas-etiqueta--pequena' : ''}`;
  if (faixa === 'faltou') return <span className={classe}>faltou</span>;
  return (
    <span className={classe}>
      <Medidor nivel={FAIXAS[faixa].nivel} />
      {FAIXAS[faixa].nome}
    </span>
  );
}
