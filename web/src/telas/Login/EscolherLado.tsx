import { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';

import { destinoDepoisDaEscolha, fraseDosLados, TEXTO_DO_LADO } from '../../dominio/escolhaDeLado';
import type { LadoDaEscolha } from '../../dominio/escolhaDeLado';
import * as api from '../../servicos/api';
import * as escolhaPendente from '../../servicos/escolhaPendente';
import * as sessao from '../../servicos/sessao';
import { Porta } from './Porta';

/**
 * "Para onde você quer ir?" — para quem é de mais de um lado (docs/47 §10).
 *
 * O pedido (04/12/2026) é que o Leonardo, coordenador do Ari de Sá e do SAS, ao
 * entrar escolha se vai para o Ari ou para o SAS. A senha (ou o Canvas) já
 * provou quem ele é; esta tela só troca a ficha pela sessão do lado escolhido.
 *
 * É a MESMA porta do login, com outro painel: a escolha é o último passo de
 * entrar, e não uma tela de dentro de um dos lados — ainda não há casco, porque
 * ainda não há sessão.
 *
 * A ficha vale 10 minutos. Vencida, o servidor responde 401 e a única saída é
 * entrar de novo; a tela diz isso em vez de deixar o botão falhar calado.
 */
export function EscolherLado() {
  const navegar = useNavigate();
  const [pendente] = useState(escolhaPendente.ler);
  const [enviando, setEnviando] = useState<LadoDaEscolha | null>(null);
  const [erro, setErro] = useState('');

  useEffect(() => {
    if (!pendente) navegar('/login', { replace: true });
  }, [pendente, navegar]);

  if (!pendente) return null;

  async function escolher(lado: LadoDaEscolha) {
    if (!pendente) return;
    setEnviando(lado);
    setErro('');
    try {
      const dados = await api.escolherLado(pendente.escolha, lado);
      escolhaPendente.limpar();
      sessao.iniciar(dados);
      navegar(destinoDepoisDaEscolha(lado, pendente.proximo), { replace: true });
    } catch {
      escolhaPendente.limpar();
      setErro('A escolha expirou. Entre de novo para continuar.');
      setEnviando(null);
    }
  }

  const primeiroNome = pendente.nome.split(' ')[0];
  return (
    <Porta
      modo="escolha"
      ssoCanvas={false}
      avisoCanvas={null}
      ajuda={fraseDosLados(pendente.lados)}
      formulario={(
        <div className="porta__lados">
          {primeiroNome && <p className="porta__ola">Olá, {primeiroNome}.</p>}
          {pendente.lados.map((lado) => (
            <button
              key={lado}
              type="button"
              className="alu-tecla alu-tecla--larga porta__lado"
              disabled={enviando !== null || Boolean(erro)}
              aria-describedby={`lado-${lado}`}
              onClick={() => escolher(lado)}
            >
              {enviando === lado ? 'Entrando…' : TEXTO_DO_LADO[lado].titulo}
              <span id={`lado-${lado}`} className="alu-so-leitor">{TEXTO_DO_LADO[lado].descricao}</span>
            </button>
          ))}
          {erro && (
            <p className="porta__erro" role="alert">
              {erro}{' '}
              <Link className="porta__link" to="/login" replace>Entrar de novo</Link>
            </p>
          )}
        </div>
      )}
    />
  );
}
