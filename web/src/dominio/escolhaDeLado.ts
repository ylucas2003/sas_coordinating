// A escolha de lado de quem é de mais de um (docs/47 §10).
//
// O Leonardo Bruno é coordenador do Ari de Sá e do SAS (04/12/2026), e ao
// entrar escolhe para onde vai. O servidor não devolve sessão para quem tem mais
// de um lado: devolve uma FICHA de 10 minutos e os lados, e só `POST
// /auth/escolher` a troca por sessão (api/app/sessoes.py). A ficha não é
// sessão — nenhuma rota a aceita —, então ela mora à parte, e nunca em
// `servicos/sessao.ts`.
//
// Aqui fica só o que não toca em `sessionStorage` nem em API: ler a ficha do
// fragmento do Canvas, reconhecer a resposta do login e o texto de cada lado.

import { destinoInterno } from './voltaDoLogin';

/** Os lados que o servidor pode oferecer. Lado desconhecido é descartado. */
export type LadoDaEscolha = 'coordenador' | 'coordenador_sas' | 'aluno' | 'aluno_sas';

const LADOS: readonly LadoDaEscolha[] = ['coordenador', 'coordenador_sas', 'aluno', 'aluno_sas'];

export interface EscolhaPendente {
  /** A ficha: um JWT de `tipo: "escolha"`, que só o `/auth/escolher` aceita. */
  escolha: string;
  lados: LadoDaEscolha[];
  nome: string;
  /** Para onde ir depois, se a pessoa veio de um link (só caminho interno). */
  proximo: string | null;
}

/** A resposta do `/auth/login` para quem tem mais de um lado. */
export interface RespostaDeEscolha {
  escolha: string;
  lados: string[];
  nome: string;
}

export function ehRespostaDeEscolha(resposta: object): resposta is RespostaDeEscolha {
  return typeof (resposta as RespostaDeEscolha).escolha === 'string';
}

function soLadosConhecidos(lados: readonly string[]): LadoDaEscolha[] {
  return lados.filter((l): l is LadoDaEscolha => (LADOS as readonly string[]).includes(l));
}

/**
 * A escolha que a resposta do login trouxe, ou `null` se ela não serve.
 *
 * Com menos de dois lados conhecidos não há o que escolher, e a tela de escolha
 * com um botão só seria uma porta a mais sem motivo.
 */
export function escolhaDaResposta(
  resposta: RespostaDeEscolha,
  proximo: string | null,
): EscolhaPendente | null {
  const lados = soLadosConhecidos(resposta.lados);
  if (!resposta.escolha || lados.length < 2) return null;
  return { escolha: resposta.escolha, lados, nome: resposta.nome ?? '', proximo: destinoInterno(proximo) };
}

/**
 * A escolha que o callback do Canvas mandou no fragmento (`#escolha=…&lados=…`).
 * O fragmento não vai ao servidor nem fica em log de acesso, e é por isso que a
 * ficha viaja nele, como o token de sessão sempre viajou.
 */
export function escolhaDoFragmento(hash: string): EscolhaPendente | null {
  const frag = new URLSearchParams(hash.replace(/^#/, ''));
  const escolha = frag.get('escolha');
  if (!escolha) return null;
  return escolhaDaResposta(
    { escolha, lados: (frag.get('lados') ?? '').split(','), nome: frag.get('nome') ?? '' },
    frag.get('proximo'),
  );
}

/**
 * O que cada botão diz. O nome curto é o que o usuário usa: "Ari" ou "SAS".
 * `lugar` é o mesmo lado dentro da frase de ajuda (`fraseDosLados`).
 */
export const TEXTO_DO_LADO: Record<LadoDaEscolha, { titulo: string; descricao: string; lugar: string }> = {
  coordenador: {
    titulo: 'Ari de Sá',
    descricao: 'Coordenação das turmas ITA/IME do Colégio Ari de Sá',
    lugar: 'a coordenação do Ari de Sá',
  },
  coordenador_sas: { titulo: 'SAS', descricao: 'Coordenação dos alunos SAS', lugar: 'a coordenação SAS' },
  aluno: { titulo: 'Área do aluno', descricao: 'Sua área de aluno do Colégio Ari de Sá', lugar: 'a área do aluno' },
  aluno_sas: { titulo: 'Área do aluno', descricao: 'Sua área de aluno SAS', lugar: 'a área do aluno' },
};

/**
 * A ajuda da tela de escolha, a partir dos lados que a pessoa TEM. Não dá para
 * ser fixa: pela senha os lados são as duas coordenações, mas pelo Canvas são a
 * área do aluno e a coordenação SAS — e uma frase só estaria errada para um.
 */
export function fraseDosLados(lados: readonly LadoDaEscolha[]): string {
  const lugares = lados.map((l) => TEXTO_DO_LADO[l].lugar);
  const lista = lugares.length > 1
    ? `${lugares.slice(0, -1).join(', ')} e ${lugares[lugares.length - 1]}`
    : (lugares[0] ?? '');
  return `Sua conta abre ${lista}. Para trocar depois, saia e entre de novo.`;
}

/**
 * Para onde ir depois de escolher. O `proximo` é de quem chegou por um link da
 * coordenação do Ari de Sá, e só vale para esse lado: levar um link do Ari de
 * Sá para o casco SAS cairia num endereço que lá não existe.
 */
export function destinoDepoisDaEscolha(lado: LadoDaEscolha, proximo: string | null): string {
  return lado === 'coordenador' && proximo ? proximo : '/';
}
