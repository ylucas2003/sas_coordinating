// Os simulados que a coordenação produz (docs/51): o que a tela e o card do
// hub calculam a partir da lista. Funções puras, com teste ao lado.

import type { SimuladoProduzido } from '../tipos/simuladosProduzidos';

/** "13 simulados · 8 de Física, 5 de Matemática" — o dado vivo do card (C2).
 *  Nulo com a lista vazia: o card mostra a frase de vazio, e não "0 simulados".
 *  As matérias saem na ordem em que a lista as traz, que é a da prova. */
export function resumoDoAcervo(simulados: SimuladoProduzido[] | undefined): string | null {
  if (!simulados?.length) return null;
  const total = `${simulados.length} ${simulados.length === 1 ? 'simulado' : 'simulados'}`;
  const grupos = agruparPorMateria(simulados);
  if (grupos.length === 1) return `${total} de ${grupos[0].materia}`;
  return `${total} · ${grupos.map((g) => `${g.simulados.length} de ${g.materia}`).join(', ')}`;
}

export interface GrupoDeMateria {
  materia: string;
  simulados: SimuladoProduzido[];
}

/** Os simulados por matéria, sem reordenar nada: a API já entrega na ordem da
 *  prova, e o mais novo primeiro dentro de cada matéria. */
export function agruparPorMateria(simulados: SimuladoProduzido[]): GrupoDeMateria[] {
  const grupos: GrupoDeMateria[] = [];
  for (const s of simulados) {
    const grupo = grupos.find((g) => g.materia === s.materia);
    if (grupo) grupo.simulados.push(s);
    else grupos.push({ materia: s.materia, simulados: [s] });
  }
  return grupos;
}

/** "Física Quântica (corpo negro)" → { principal: "Física Quântica", detalhe: "corpo negro" }. */
export function partesDoTopico(topico: string): { principal: string; detalhe: string | null } {
  const achado = /^(.*?)\s*\(([^)]*)\)\s*$/.exec(topico);
  if (!achado?.[1]) return { principal: topico.trim(), detalhe: null };
  return { principal: achado[1].trim(), detalhe: achado[2].trim() || null };
}

/**
 * A chave do destaque: o tópico SEM o assunto entre parênteses.
 *
 * Quem procura "onde cai Física Quântica" quer as cinco variantes juntas —
 * corpo negro, Bohr, de Broglie, Compton —, e não só a que clicou. A grafia
 * fica como o fontes.md escreveu: "Quântica" e "Física Quântica" são chaves
 * diferentes, e juntá-las aqui seria corrigir o registro pela tela.
 */
export function chaveDoTopico(topico: string): string {
  return partesDoTopico(topico).principal;
}

/** A questão tem o tópico destacado? */
export function questaoTemTopico(topicos: string[], chave: string | null): boolean {
  return chave != null && topicos.some((t) => chaveDoTopico(t) === chave);
}

/** Quantas questões, em quantos simulados, caem no tópico. */
export function ondeCai(
  simulados: SimuladoProduzido[],
  chave: string,
): { questoes: number; simulados: number } {
  let questoes = 0;
  let comTopico = 0;
  for (const s of simulados) {
    const aqui = s.questoes.filter((q) => questaoTemTopico(q.topicos, chave)).length;
    questoes += aqui;
    if (aqui) comTopico += 1;
  }
  return { questoes, simulados: comTopico };
}

/** "9 questões em 6 simulados", no singular quando é um. */
export function fraseDeOndeCai({ questoes, simulados }: { questoes: number; simulados: number }): string {
  const q = `${questoes} ${questoes === 1 ? 'questão' : 'questões'}`;
  const s = `${simulados} ${simulados === 1 ? 'simulado' : 'simulados'}`;
  return `${q} em ${s}`;
}

/** "08", como a pasta e a capa do caderno o chamam. */
export function numeroDoCaderno(numero: number): string {
  return String(numero).padStart(2, '0');
}

/** "2026-10-07" → "07/10/2026". Lê a string, sem `Date`: uma data sem hora
 *  interpretada como UTC vira o dia anterior em Fortaleza. */
export function dataDeAprovacao(iso: string): string {
  const achado = /^(\d{4})-(\d{2})-(\d{2})/.exec(iso);
  return achado ? `${achado[3]}/${achado[2]}/${achado[1]}` : iso;
}
