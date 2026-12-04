// A escolha de lado à espera do clique (docs/47 §10).
//
// Mora no `sessionStorage`, como a sessão, porque a tela de escolha é uma rota
// (`/login/escolher`) e tem de sobreviver a um recarregar. Mas mora numa chave
// SEPARADA da sessão: a ficha não é sessão, `autenticado()` continua falso
// enquanto ela existir, e `sessao.encerrar()` (que limpa tudo) a leva junto.

import type { EscolhaPendente } from '../dominio/escolhaDeLado';

const CHAVE = 'sas_escolha_pendente';

export function guardar(escolha: EscolhaPendente): void {
  sessionStorage.setItem(CHAVE, JSON.stringify(escolha));
}

export function ler(): EscolhaPendente | null {
  try {
    const bruto = sessionStorage.getItem(CHAVE);
    return bruto ? (JSON.parse(bruto) as EscolhaPendente) : null;
  } catch {
    return null;
  }
}

export function limpar(): void {
  sessionStorage.removeItem(CHAVE);
}
