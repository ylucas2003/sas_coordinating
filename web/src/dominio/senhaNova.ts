/**
 * A senha da própria conta: trocar logado e recuperar por e-mail (docs/48 §4 e §5).
 *
 * Só o que é regra e não depende de tela: o piso da senha, a ficha do link, o
 * código digitado e a espera do "pedir de novo". As três telas que usam isto —
 * o diálogo do rail, `/login/esqueci` e `/login/redefinir` — desenham o campo
 * cada uma no seu casco (o diálogo da coordenação e a porta do login), e a
 * regra é uma só para as frases não se separarem.
 */

import { fraseDoServidor } from './conexoesDeIa';

/**
 * O mesmo piso de `api/app/senha_definida.py`. Mudou lá, muda aqui.
 *
 * ⚠️ É cortesia, não defesa: o servidor recusa com 422 quem passar por baixo.
 * O campo só evita a viagem até a recusa.
 */
export const MINIMO_DE_CARACTERES = 12;

/** Se a senha digitada ainda não chega ao piso (o servidor apara as pontas). */
export function senhaCurta(texto: string): boolean {
  return texto.trim().length < MINIMO_DE_CARACTERES;
}

/**
 * A linha da regra embaixo do campo, com o contador enquanto se digita.
 *
 * O contador aparece SEMPRE que há texto, e não só no erro: saber quanto falta
 * enquanto digita é diferente de descobrir que faltava depois de salvar. A
 * frase é a do `EscolhaDeSenha` do administrador, letra por letra — duas
 * redações da mesma regra viram duas regras na cabeça de quem lê.
 */
export function fraseDaRegra(texto: string): string {
  const tamanho = texto.trim().length;
  return `Pelo menos ${MINIMO_DE_CARACTERES} caracteres${tamanho ? ` · ${tamanho}` : ''}. `
    + 'Não pode conter o e-mail da conta.';
}

/**
 * A ficha do link do e-mail, lida do FRAGMENTO (`#ficha=…`), ou `null`.
 *
 * Fragmento, e não query string, de propósito (docs/48 §5.5): o browser não
 * manda o que vem depois do `#` ao servidor, então a ficha não entra no log do
 * nginx nem no Referer — e o antivírus de e-mail que abre o link para inspecionar
 * nem chega a apresentá-la. Só caracteres de `token_urlsafe` passam: qualquer
 * outra coisa é link quebrado ou colado pela metade, e a tela diz que ele não
 * vale em vez de mandar lixo ao servidor.
 */
export function fichaDoFragmento(fragmento: string): string | null {
  const semCerquilha = fragmento.startsWith('#') ? fragmento.slice(1) : fragmento;
  const valor = new URLSearchParams(semCerquilha).get('ficha');
  if (!valor) return null;
  const limpo = valor.trim();
  return /^[A-Za-z0-9_-]{16,}$/.test(limpo) ? limpo : null;
}

/**
 * O código de 6 dígitos sem os separadores, se for um; senão `null`.
 *
 * Quem copia "123 456" ou "123-456" do e-mail digitou o código certo. É a mesma
 * régua de `api/app/mcp/emails_ia.py::codigo_no_formato`, que o servidor aplica
 * de novo.
 */
export function codigoNoFormato(texto: string): string | null {
  const limpo = texto.replace(/[\s.-]+/g, '');
  return /^[0-9]{6}$/.test(limpo) ? limpo : null;
}

/**
 * A espera entre dois pedidos do mesmo e-mail, em segundos (docs/48 §5.6).
 *
 * Existe para quem clica várias vezes não estourar o teto por e-mail do
 * servidor (5 por dia) e ficar sem nenhum código no dia em que precisa.
 */
export const ESPERA_PARA_PEDIR_DE_NOVO_S = 60;

/** Quantos segundos faltam para poder pedir de novo; 0 = já pode. */
export function segundosParaPedirDeNovo(enviadoEmMs: number | null, agoraMs: number): number {
  if (enviadoEmMs == null) return 0;
  const passados = Math.floor((agoraMs - enviadoEmMs) / 1000);
  return Math.max(0, ESPERA_PARA_PEDIR_DE_NOVO_S - passados);
}

/**
 * O que a porta do login mostra depois que a senha foi redefinida. Viaja no
 * `state` da navegação, e não na URL: um "?senha=trocada" ficaria no histórico
 * e reapareceria em quem voltasse à página dias depois.
 */
export const AVISO_SENHA_REDEFINIDA = 'Senha trocada. Entre com a nova.';

export interface EstadoDoLogin {
  aviso?: string;
}

/**
 * A frase de uma recusa do servidor, ou a da tela quando a dele não serve.
 *
 * Os 400, 422 e 429 destas rotas trazem uma frase escrita para quem lê ("A
 * senha atual não confere.", a regra que faltou, "Pedidos demais…"), e ela é
 * mais útil que qualquer genérico. Não serve quando a mensagem é o "POST … →
 * 422" do transporte ou o `[object Object]` do 422 de validação do pydantic,
 * cujo `detail` é uma LISTA — aí vale o padrão da tela.
 *
 * ⚠️ O "esqueci" não enumera conta porque o servidor não varia estas frases com
 * o e-mail (docs/48 §5.4). Trocá-las por texto que dependa do e-mail digitado
 * desfaria isso daqui do front.
 */
export function fraseDaFalha(mensagem: string | null | undefined, padrao: string): string {
  return fraseDoServidor(mensagem) ?? padrao;
}

/** O aviso que veio no `state` da navegação, se for um dos que a porta conhece. */
export function avisoDoEstado(estado: unknown): string | null {
  if (!estado || typeof estado !== 'object') return null;
  const aviso = (estado as EstadoDoLogin).aviso;
  return aviso === AVISO_SENHA_REDEFINIDA ? aviso : null;
}
