// A gravação assistida dentro do SAS (docs/50), na parte que é regra e não DOM.
//
// O navegador anota os trechos do vídeo que TOCARAM de verdade e os manda ao
// servidor a cada ~30 s; quem decide se a aula conta é o servidor
// (`api/app/gravacao_assistida.py`), com a duração do arquivo e um balde que
// limita o ganho a 2x o tempo de relógio. Daqui sai só o que o navegador sabe e
// o servidor não: se a aba está visível, se o som está ligado, a que velocidade
// o vídeo toca e se o aluno pulou.
//
// As regras, e cada uma é uma linha daqui:
//
// * **Só conta o que toca com a aba visível (ou em picture-in-picture), com som
//   e a no máximo 2x** (`contaAgora`, docs/50 §4.1). Mudo, aba escondida e 3x
//   não contam; o vídeo continua tocando, só não soma.
// * **Pular não conta o meio** (`SALTO_MAXIMO_SEGUNDOS`). O `timeupdate` chega
//   ~4 vezes por segundo; um avanço maior que 3 s entre dois é busca, e fecha o
//   trecho em vez de esticá-lo.
// * **O trecho continua exatamente onde o envio cortou** (`Rastreio.retirar`). O
//   envio fecha o trecho na posição atual e o seguinte começa no MESMO número;
//   o servidor arredonda os dois do mesmo jeito e junta sem tolerância.
// * **O que não foi enviado sobrevive à aba** (`guardarPendentes`): quem fecha
//   a aba sem rede manda os trechos na próxima vez que abrir a aula. Mandar de
//   novo o que já chegou não soma nada no servidor — é união de trechos.

/** Um trecho do vídeo que tocou, em segundos: [início, fim]. */
export type Trecho = [number, number];

/** A velocidade máxima que conta. O seletor da tela para aqui. */
export const VELOCIDADE_MAXIMA = 2;

/** As velocidades do seletor da tela. O iPhone não mostra seletor nos
 *  controles nativos do vídeo dentro da página, então a tela tem o dela. */
export const VELOCIDADES = [1, 1.25, 1.5, 2] as const;

/** Avanço maior que isto entre dois `timeupdate` é busca, não reprodução. A 2x,
 *  ~4 eventos por segundo, o avanço normal é de ~0,5 s; 3 s dá folga para o
 *  aparelho lento que atrasa evento. */
export const SALTO_MAXIMO_SEGUNDOS = 3;

/** O envio periódico, sorteado entre os dois a cada vez: 450 alunos que abrem
 *  a aula no mesmo minuto não mandam todos no mesmo segundo (docs/50 §9). */
export const INTERVALO_DO_ENVIO_MS = { minimo: 25_000, maximo: 35_000 } as const;

/** O mesmo teto da rota (`MAXIMO_DE_TRECHOS`, api/app/gravacao_assistida.py). */
export const MAXIMO_DE_TRECHOS = 200;

export function proximoIntervaloMs(sorteio: number = Math.random()): number {
  const { minimo, maximo } = INTERVALO_DO_ENVIO_MS;
  return Math.round(minimo + sorteio * (maximo - minimo));
}

// ─── A união dos trechos ─────────────────────────────────────────────────

/** Os trechos em ordem, sem sobreposição: os que se tocam viram um só. */
export function juntar(trechos: readonly Trecho[]): Trecho[] {
  const juntos: Trecho[] = [];
  for (const [ini, fim] of [...trechos].sort((a, b) => a[0] - b[0] || a[1] - b[1])) {
    const ultimo = juntos[juntos.length - 1];
    if (ultimo && ini <= ultimo[1]) ultimo[1] = Math.max(ultimo[1], fim);
    else juntos.push([ini, fim]);
  }
  return juntos;
}

export function somar(trechos: readonly Trecho[]): number {
  return trechos.reduce((total, [ini, fim]) => total + (fim - ini), 0);
}

// ─── O que conta ─────────────────────────────────────────────────────────

/** O que o player diz no instante do `timeupdate`. */
export interface EstadoDoPlayer {
  tocando: boolean;
  buscando: boolean;
  mudo: boolean;
  volume: number;
  velocidade: number;
  /** Aba visível, ou o vídeo em picture-in-picture. */
  visivel: boolean;
}

export function contaAgora(e: EstadoDoPlayer): boolean {
  return (
    e.tocando && !e.buscando && !e.mudo && e.volume > 0 && e.velocidade > 0 && e.velocidade <= VELOCIDADE_MAXIMA && e.visivel
  );
}

/**
 * O rastreio de uma sessão de player: recebe a posição a cada `timeupdate` e
 * guarda os trechos que tocaram contando, até alguém retirá-los para enviar.
 *
 * `vistos` é o que o servidor já tinha mais o que esta sessão já retirou: é a
 * barra de progresso da tela, que anda sem esperar o próximo envio.
 */
export class Rastreio {
  private pendentes: Trecho[] = [];
  private aberto: Trecho | null = null;
  private ultima: number | null = null;
  private vistos: Trecho[];

  constructor(jaVistos: readonly Trecho[] = [], pendentes: readonly Trecho[] = []) {
    this.vistos = juntar(jaVistos);
    this.pendentes = juntar(pendentes);
  }

  /** Só soma entre dois instantes que CONTAVAM: o pedaço entre o último
   *  `timeupdate` mudo e o primeiro com som não entra. */
  tique(posicao: number, conta: boolean): void {
    if (!Number.isFinite(posicao) || posicao < 0) return;
    if (!conta) {
      this.interromper();
      return;
    }
    const ultima = this.ultima;
    this.ultima = posicao;
    if (ultima === null) return;
    const avanco = posicao - ultima;
    if (avanco > 0 && avanco <= SALTO_MAXIMO_SEGUNDOS) {
      if (this.aberto) this.aberto[1] = posicao;
      else this.aberto = [ultima, posicao];
    } else if (avanco !== 0) {
      this.fechar();
    }
  }

  /** O player parou de contar (pausa, busca, troca de link): fecha o trecho e
   *  esquece a última posição, para o próximo `timeupdate` não ligar as pontas. */
  interromper(): void {
    this.fechar();
    this.ultima = null;
  }

  /**
   * Fecha o trecho aberto e devolve até `maximo` trechos para enviar. O
   * seguinte recomeça na mesma posição — `ultima` fica —, e o servidor junta os
   * dois pelo número igual.
   */
  retirar(maximo: number = MAXIMO_DE_TRECHOS): Trecho[] {
    this.fechar();
    const tudo = juntar(this.pendentes);
    const saida = tudo.slice(0, maximo);
    this.pendentes = tudo.slice(maximo);
    this.vistos = juntar([...this.vistos, ...saida]);
    return saida;
  }

  /** O envio falhou: os trechos voltam para o próximo. */
  devolver(trechos: readonly Trecho[]): void {
    this.pendentes = juntar([...trechos, ...this.pendentes]);
  }

  /** O que ainda não foi enviado, sem mexer em nada — para guardar na aba. */
  naoEnviados(): Trecho[] {
    return juntar([...this.pendentes, ...(this.aberto && this.aberto[1] > this.aberto[0] ? [this.aberto] : [])]);
  }

  temPendente(): boolean {
    return this.naoEnviados().length > 0;
  }

  segundosVistos(): number {
    return somar(juntar([...this.vistos, ...this.naoEnviados()]));
  }

  private fechar(): void {
    if (this.aberto && this.aberto[1] > this.aberto[0]) this.pendentes.push(this.aberto);
    this.aberto = null;
  }
}

// ─── O que sobrevive à aba ───────────────────────────────────────────────

/** A forma do `localStorage` que esta regra usa — para o teste rodar sem navegador. */
export interface Armazem {
  getItem(chave: string): string | null;
  setItem(chave: string, valor: string): void;
  removeItem(chave: string): void;
}

/** Por aluno E aula: num computador da família, o irmão que entra depois não
 *  manda os trechos do outro. */
export function chaveDosPendentes(alunoId: string, aulaId: string): string {
  return `sas_gravacao_pendente:${alunoId}:${aulaId}`;
}

function ehTrecho(valor: unknown): valor is Trecho {
  return (
    Array.isArray(valor)
    && valor.length === 2
    && valor.every((n) => typeof n === 'number' && Number.isFinite(n) && n >= 0)
    && valor[1] > valor[0]
  );
}

export function lerPendentes(armazem: Armazem, chave: string): Trecho[] {
  try {
    const salvo: unknown = JSON.parse(armazem.getItem(chave) ?? '[]');
    return Array.isArray(salvo) ? juntar(salvo.filter(ehTrecho)) : [];
  } catch {
    return [];
  }
}

/** Grava (ou apaga, se vazio). Falhar em gravar — Safari em janela privada,
 *  cota cheia — só perde a garantia de quem fecha a aba sem rede. */
export function guardarPendentes(armazem: Armazem, chave: string, trechos: readonly Trecho[]): void {
  try {
    if (trechos.length) armazem.setItem(chave, JSON.stringify(trechos));
    else armazem.removeItem(chave);
  } catch {
    // De propósito: a medida continua, só sem a rede de segurança.
  }
}

// ─── Textos ──────────────────────────────────────────────────────────────

/** Quanto falta para a gravação contar, em segundos (0 quando já conta). */
export function faltaParaContar(segundosVistos: number, duracao: number, limiar: number): number {
  return Math.max(0, Math.ceil(limiar * duracao - segundosVistos));
}

/** Minutos sempre, e nunca "0 min" para o que ainda falta: 20 s viram 1 min. */
function minutosQueFaltam(segundos: number): string {
  return `${Math.max(1, Math.ceil(segundos / 60))} min`;
}

function minutosVistos(segundos: number): string {
  return `${Math.floor(segundos / 60)} min`;
}

/**
 * A linha de progresso embaixo do player. Diz o que já viu e o quanto falta,
 * sem cobrança — o mesmo tom neutro da falta na aba (docs/47 §12.2).
 *
 * Antes do primeiro minuto não diz nada: a frase da meta ("Assistindo 72 min
 * dos 90 min (80%), a aula conta…") saiu a pedido do usuário em 14/12. A
 * barra, com a marca do limiar, já mostra a meta sem texto.
 */
export function textoDoProgresso({
  segundosVistos,
  duracao,
  limiar,
  jaConta,
}: {
  segundosVistos: number;
  duracao: number | null;
  limiar: number;
  /** A aula já conta na presença (ao vivo, ou a gravação já cruzou o limiar). */
  jaConta: boolean;
}): string {
  // Sem duração o servidor não registra (409): dizer com todas as letras que
  // não conta, em vez de deixar o aluno assistir achando que conta.
  if (duracao == null) {
    return jaConta
      ? 'Esta aula já conta na sua presença.'
      : 'Esta gravação ainda não é medida: por enquanto, assistir a ela aqui não conta na sua presença.';
  }
  const total = `${Math.round(duracao / 60)} min`;
  if (jaConta) return `Você viu ${minutosVistos(segundosVistos)} de ${total}. Esta aula já conta na sua presença.`;
  const falta = faltaParaContar(segundosVistos, duracao, limiar);
  if (falta === 0) return `Você viu ${minutosVistos(segundosVistos)} de ${total}. Conta na sua presença no próximo envio.`;
  if (segundosVistos < 60) return '';
  return `Você viu ${minutosVistos(segundosVistos)} de ${total}. Faltam ${minutosQueFaltam(falta)} para contar na sua presença.`;
}
