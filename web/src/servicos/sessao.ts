// Sessão do usuário — o que o login grava no `sessionStorage` e o resto do
// app lê. Centralizado aqui para as chaves cruas (`sas_token`, `sas_tipo`…)
// não se espalharem pelos componentes.

import { temCapacidade } from '../dominio/capacidades';
import type { Capacidade } from '../dominio/capacidades';
import * as visualizacao from '../dominio/visualizacao';
import type { TipoSessao } from '../tipos/dominio';

const CHAVES = {
  token: 'sas_token',
  tipo: 'sas_tipo',
  nome: 'sas_nome',
  auth: 'sas_auth',
  alunoId: 'sas_aluno_id',
  temFoto: 'sas_tem_foto',
  fotoDispensadaNestaSessao: 'sas_foto_dispensada',
  cantina: 'sas_cantina',
} as const;

export function token(): string | null {
  return sessionStorage.getItem(CHAVES.token);
}

export function autenticado(): boolean {
  return sessionStorage.getItem(CHAVES.auth) === '1';
}

// ⚠️ Um tipo que não está nesta lista faz `tipo()` devolver `null`, e uma
// sessão com tipo nulo nasce morta: `RotaProtegida` a manda para o login em
// loop, com o token gravado e válido. Foi o terceiro dos três lugares que o
// tipo `cantina` obrigou a mexer (docs/38 §1.1), e os dois tipos SAS passaram
// pelos mesmos três (docs/47), como o observador SAS (docs/47 §15).
const TIPOS: readonly TipoSessao[] = [
  'aluno', 'coordenador', 'administrador', 'cantina', 'aluno_sas', 'coordenador_sas', 'observador_sas',
];

export function tipo(): TipoSessao | null {
  const valor = sessionStorage.getItem(CHAVES.tipo);
  return TIPOS.includes(valor as TipoSessao) ? (valor as TipoSessao) : null;
}

/**
 * Esta sessão tem a capacidade? (`dominio/capacidades.ts`, docs/47 §9)
 *
 * É a pergunta que menu, coluna, Tio Léo e tarja fazem — nunca "é aluno do
 * Ari?". O tipo não muda durante a sessão, então a resposta também não, e por
 * isso pode ser lida fora de hook.
 */
export function tem(capacidade: Capacidade): boolean {
  return temCapacidade(tipo(), capacidade);
}

/** Atalho para as telas que escondem o que só o administrador pode fazer. */
export function ehAdministrador(): boolean {
  return tipo() === 'administrador';
}

/** O nome do estabelecimento, para o casco da cantina. Vazio nas outras sessões. */
export function nomeDaCantina(): string {
  return sessionStorage.getItem(CHAVES.cantina) ?? '';
}

export function nome(): string {
  return sessionStorage.getItem(CHAVES.nome) ?? '';
}

export function alunoId(): string | null {
  return sessionStorage.getItem(CHAVES.alunoId);
}

export interface RespostaAutenticacao {
  access_token: string;
  tipo: string;
  /**
   * Só vem do login da coordenação: 'coordenador' ou 'administrador'
   * (migration 0045). O SSO do Canvas não manda — de lá só entra aluno, e o
   * login da cantina manda `null`.
   */
  papel?: string | null;
  /** Só vem do login da cantina: o nome do estabelecimento (docs/38 §2.1). */
  cantina?: string | null;
  nome: string;
  aluno_id?: string | null;
  temFoto: boolean;
}

/**
 * Grava a sessão. `/auth/login` e o callback do Canvas devolvem o mesmo shape.
 *
 * ⚠️ `sas_tipo` guarda o PAPEL quando ele vem, e não o `tipo` cru do token.
 * A divergência é de propósito e mora só aqui: no servidor o administrador
 * precisa ter `tipo: "coordenador"` para passar por todo guard de coordenação
 * (docs/35 §11.3), enquanto no front a única pergunta é "o que esta pessoa
 * vê" — e aí administrador e coordenador não são a mesma resposta. Juntar os
 * dois em UM valor evita que cada tela tenha que lembrar de olhar dois campos.
 *
 * A cantina passa reto por essa tradução: ela manda `papel: null`, então o
 * `||` cai no `tipo`, que já é 'cantina'. É o que `RotaProtegida` lê para
 * montar o casco certo.
 */
export function iniciar(dados: RespostaAutenticacao): void {
  sessionStorage.setItem(CHAVES.token, dados.access_token);
  sessionStorage.setItem(CHAVES.tipo, dados.papel || dados.tipo);
  sessionStorage.setItem(CHAVES.nome, dados.nome);
  sessionStorage.setItem(CHAVES.auth, '1');
  if (dados.aluno_id) sessionStorage.setItem(CHAVES.alunoId, dados.aluno_id);
  sessionStorage.setItem(CHAVES.temFoto, dados.temFoto ? '1' : '0');
  if (dados.cantina) sessionStorage.setItem(CHAVES.cantina, dados.cantina);
}

/**
 * Troca SÓ o token da sessão aberta — depois de trocar a própria senha
 * (docs/48 §4.1).
 *
 * A troca carimba a conta, e o carimbo derruba todo token emitido antes dele:
 * sem gravar o novo, quem acabou de trocar a senha seria deslogado na
 * requisição seguinte. Tipo, papel, nome e foto não mudam — o servidor devolve
 * os mesmos claims —, e por isso não passam por `iniciar()`.
 */
export function trocarToken(novo: string): void {
  if (!autenticado()) return;
  sessionStorage.setItem(CHAVES.token, novo);
}

/**
 * O nome que o observador SAS preencheu no primeiro acesso (docs/47 §15.5),
 * com o token reemitido que já o leva. Sem gravar os dois, o casco perguntaria
 * o nome de novo na próxima tela.
 */
export function definirNome(nome: string, novoToken: string): void {
  if (!autenticado()) return;
  sessionStorage.setItem(CHAVES.nome, nome);
  sessionStorage.setItem(CHAVES.token, novoToken);
}

export function encerrar(): void {
  sessionStorage.clear();
}

// ─── Entrar como um aluno (docs/49) ─────────────────────────────────────
// A visualização é uma sessão de aluno de verdade (`iniciar` de sempre), com a
// da coordenação guardada ao lado. As regras moram em `dominio/visualizacao.ts`.
// `encerrar()` leva a guarda junto, e isso é o certo: quem sai da CONTA sai de
// tudo.

/** Troca a sessão da coordenação pela do aluno, guardando a primeira. */
export function iniciarVisualizacao(dados: RespostaAutenticacao, volta: string): void {
  visualizacao.guardarCoordenacao(sessionStorage, volta);
  iniciar(dados);
}

/** A sessão aberta é a coordenação vendo como um aluno? */
export function emVisualizacao(): boolean {
  return visualizacao.emVisualizacao(sessionStorage);
}

/** Devolve a sessão da coordenação; o retorno é para onde voltar, ou `null`. */
export function sairDaVisualizacao(): string | null {
  return visualizacao.devolverCoordenacao(sessionStorage);
}

/**
 * O botão "Sair da visualização", nos dois cascos que podem estar em
 * visualização (o do aluno, docs/49, e o do observador, docs/47 §15.11):
 * devolve a sessão da coordenação e RECARREGA na tela de onde se entrou — o
 * casco da coordenação é outro pedaço do bundle, e o cache de quem se olhava
 * não pode sobrar. Sem sessão guardada para devolver (a guarda foi
 * adulterada), o caminho seguro é o login, nunca ficar na tela sem saída.
 */
export function voltarDaVisualizacao(): void {
  const volta = sairDaVisualizacao();
  if (volta) {
    window.location.replace(volta);
    return;
  }
  encerrar();
  window.location.replace('/login');
}

// ─── Foto de perfil ─────────────────────────────────────────────────────
// O lembrete de foto (componentes/perfil/LembreteFotoPerfil) só olha isto:
// nasce de `iniciar()` no login e é a mesma resposta pra quem acabou de criar
// conta (P2 do sprint) e pra quem já tinha uma sem foto (P3) — sem os dois
// mecanismos separados que o plano original desenhava.

export function temFoto(): boolean {
  return sessionStorage.getItem(CHAVES.temFoto) === '1';
}

/** Chamar depois de um upload bem-sucedido, sem precisar de outro login. */
export function marcarFotoDefinida(): void {
  sessionStorage.setItem(CHAVES.temFoto, '1');
}

/** "Agora não": o lembrete some pro resto desta sessão, mas volta na próxima
 * (novo login) enquanto a conta não tiver foto — é o que cobre P3. */
export function dispensarFotoNestaSessao(): void {
  sessionStorage.setItem(CHAVES.fotoDispensadaNestaSessao, '1');
}

export function fotoFoiDispensadaNestaSessao(): boolean {
  return sessionStorage.getItem(CHAVES.fotoDispensadaNestaSessao) === '1';
}
