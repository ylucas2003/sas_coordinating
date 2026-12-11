import { useState } from 'react';
import type { FormEvent } from 'react';

import { marcarTourVisto } from '../../componentes/onboarding/memoria';
import { useDefinirNomeDoObservador } from '../../hooks/observadorSas';
import { Porta } from '../Login/Porta';

// O primeiro acesso do observador SAS (docs/47 §15.5): o nome, obrigatório, e
// depois a foto, opcional.
//
// A conta nasce da planilha da coordenação, que só tem o e-mail (decisão de
// 11/12/2026: "no onboarding, o observador preenche isso"). Sem nome, o casco
// não abre: a coordenação SAS vê o observador pelo nome na trilha de auditoria.
//
// A foto é o `LembreteFotoPerfil` de sempre, com o "Agora não" de sempre. Ele
// espera o tour, e o observador não tem tour: gravar o nome marca o tour como
// visto, e o lembrete sobe logo em seguida, no casco.
//
// Não há troca de senha obrigatória: a senha foi sorteada e entregue em mãos, e
// o "Trocar senha" fica no rail como para a coordenação (decisão de 11/12/2026).

export function PrimeiroAcessoDoObservador({ onPronto }: { onPronto: (nome: string) => void }) {
  const [nome, setNome] = useState('');
  const [erro, setErro] = useState('');
  const definir = useDefinirNomeDoObservador();

  async function enviar(e: FormEvent) {
    e.preventDefault();
    const limpo = nome.trim().replace(/\s+/g, ' ');
    if (limpo.length < 2) {
      setErro('Escreva o seu nome.');
      return;
    }
    setErro('');
    try {
      const resposta = await definir.mutateAsync(limpo);
      marcarTourVisto(resposta.nome);
      onPronto(resposta.nome);
    } catch (falha) {
      setErro((falha as Error).message || 'Não deu para gravar o nome agora. Tente de novo.');
    }
  }

  return (
    <Porta
      modo="primeiro-acesso"
      ssoCanvas={false}
      avisoCanvas={null}
      formulario={
        <form className="porta__form" noValidate onSubmit={enviar}>
          <div className="porta__campo">
            <label className="porta__rotulo" htmlFor="observador-nome">
              Nome
            </label>
            <div className="porta__campo-caixa">
              <input
                id="observador-nome"
                className="porta__input"
                type="text"
                autoComplete="name"
                maxLength={120}
                value={nome}
                onChange={(e) => setNome(e.target.value)}
                aria-invalid={Boolean(erro)}
                aria-describedby={erro ? 'observador-nome-erro' : undefined}
              />
            </div>
          </div>
          {erro && (
            <p className="porta__erro" id="observador-nome-erro" role="alert">
              {erro}
            </p>
          )}
          <button type="submit" className="alu-tecla alu-tecla--larga" disabled={definir.isPending}>
            {definir.isPending ? 'Gravando…' : 'Continuar'}
          </button>
        </form>
      }
    />
  );
}
