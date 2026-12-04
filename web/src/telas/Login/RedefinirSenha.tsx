import { useEffect, useId, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';

import {
  AVISO_SENHA_REDEFINIDA,
  fichaDoFragmento,
  fraseDaFalha,
  senhaCurta,
} from '../../dominio/senhaNova';
import type { EstadoDoLogin } from '../../dominio/senhaNova';
import * as api from '../../servicos/api';
import { ErroApi } from '../../servicos/http';
import { CampoSenhaNova } from './CampoSenhaNova';
import { Porta } from './Porta';

type Situacao = 'conferindo' | 'valida' | 'invalida' | 'falhou';

/**
 * A senha nova pelo LINK do e-mail (docs/48 §5.5): `/login/redefinir#ficha=…`.
 *
 * Três cuidados, e nenhum é enfeite:
 *
 *  * **A ficha vem do fragmento** e sai da barra de endereço assim que é lida
 *    (`history.replaceState`): não fica no histórico, num print nem na aba que
 *    alguém compartilhar. O servidor nunca a viu na URL — o `#` não viaja.
 *  * **Abrir a página não gasta nada.** Antivírus de e-mail corporativo abrem os
 *    links da mensagem para inspecionar; se abrir gastasse, o link chegaria
 *    morto para a pessoa. A página só PERGUNTA se a ficha vale
 *    (`/auth/esqueci/situacao`), e quem gasta é o "Salvar".
 *  * **Perguntar antes de mostrar o campo** é o que permite dizer "este link
 *    venceu" de cara, em vez de deixar a pessoa inventar e digitar uma senha à
 *    toa para só então descobrir.
 *
 * Página pública, fora do casco (`App.tsx`). Não faz login: depois de salvar,
 * volta à porta — quem é dos dois lados ainda precisa escolher o lado, e um
 * link que abrisse sessão seria mais uma porta a proteger.
 */
export function RedefinirSenha() {
  const id = useId();
  const navegar = useNavigate();
  // Lida UMA vez, na montagem: o efeito logo abaixo tira o fragmento da barra, e
  // ler de novo depois disso daria "sem ficha".
  const [ficha] = useState(() => fichaDoFragmento(window.location.hash));
  const [situacao, setSituacao] = useState<Situacao>(ficha ? 'conferindo' : 'invalida');
  const [email, setEmail] = useState<string | null>(null);
  const [tentativa, setTentativa] = useState(0);
  const [nova, setNova] = useState('');
  const [erro, setErro] = useState('');
  const [salvando, setSalvando] = useState(false);

  useEffect(() => {
    if (window.location.hash) {
      // `history.state` preservado: é onde o react-router guarda a chave dele.
      window.history.replaceState(window.history.state, '', window.location.pathname + window.location.search);
    }
  }, []);

  useEffect(() => {
    if (!ficha) return;
    // Com `tentativa` nas dependências, "Tentar de novo" refaz a pergunta.
    void tentativa;
    let viva = true;
    setSituacao('conferindo');
    api.situacaoDaFicha(ficha)
      .then((r) => {
        if (!viva) return;
        setEmail(r.email);
        setSituacao(r.valida ? 'valida' : 'invalida');
      })
      .catch(() => {
        if (viva) setSituacao('falhou');
      });
    return () => {
      viva = false;
    };
  }, [ficha, tentativa]);

  async function salvar(ev: React.FormEvent) {
    ev.preventDefault();
    if (!ficha || senhaCurta(nova)) return;
    setSalvando(true);
    setErro('');
    try {
      await api.redefinirSenha({ ficha, senha_nova: nova.trim() });
      const estado: EstadoDoLogin = { aviso: AVISO_SENHA_REDEFINIDA };
      navegar('/login', { replace: true, state: estado });
    } catch (e) {
      // 400 aqui é o link que deixou de valer entre abrir e salvar (venceu, ou
      // foi usado noutra aba, ou um pedido novo o cancelou): a tela inteira
      // passa a dizer isso, e não só uma linha de erro sobre um campo que não
      // serve mais.
      if (e instanceof ErroApi && e.status === 400) {
        setSituacao('invalida');
      } else {
        setErro(fraseDaFalha((e as Error)?.message, 'Não foi possível trocar a senha. Tente de novo.'));
      }
    } finally {
      setSalvando(false);
    }
  }

  let formulario: React.ReactNode;
  if (situacao === 'conferindo') {
    formulario = <p className="porta__ajuda" role="status">Conferindo o link…</p>;
  } else if (situacao === 'falhou') {
    formulario = (
      <div className="porta__form">
        <p className="porta__erro" role="alert">
          Não conseguimos conferir o link agora. Tente de novo em alguns instantes.
        </p>
        <button type="button" className="alu-tecla alu-tecla--larga" onClick={() => setTentativa((t) => t + 1)}>
          Tentar de novo
        </button>
      </div>
    );
  } else if (situacao === 'invalida') {
    formulario = (
      <div className="porta__form">
        <p className="porta__erro" role="alert">
          Este link venceu ou já foi usado. Peça outro: ele chega com um código também.
        </p>
        <Link className="alu-tecla alu-tecla--larga" to="/login/esqueci">Pedir outro link</Link>
        <p className="porta__links">
          <Link className="porta__link" to="/login">Voltar para o login</Link>
        </p>
      </div>
    );
  } else {
    formulario = (
      <form className="porta__form" noValidate onSubmit={salvar}>
        {email && (
          <p className="porta__ajuda">
            Conta: <b>{email}</b>
          </p>
        )}
        <CampoSenhaNova id={`${id}-nova`} valor={nova} onMudar={setNova} email={email} />
        {erro && <div className="porta__erro" role="alert">{erro}</div>}
        <button type="submit" className="alu-tecla alu-tecla--larga" disabled={salvando || senhaCurta(nova)}>
          {salvando ? 'Salvando…' : 'Salvar a senha nova'}
        </button>
      </form>
    );
  }

  return <Porta modo="redefinir" ssoCanvas={false} avisoCanvas={null} formulario={formulario} />;
}
