import { useEffect, useId, useRef, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';

import {
  AVISO_SENHA_REDEFINIDA,
  codigoNoFormato,
  fraseDaFalha,
  segundosParaPedirDeNovo,
  senhaCurta,
} from '../../dominio/senhaNova';
import type { EstadoDoLogin } from '../../dominio/senhaNova';
import * as api from '../../servicos/api';
import { CampoSenhaNova } from './CampoSenhaNova';
import { Porta } from './Porta';

/**
 * "Esqueci minha senha" da coordenação — do Ari de Sá e do SAS (docs/48 §5).
 *
 * Dois passos na MESMA tela. O primeiro pede o e-mail; o servidor responde
 * sempre a mesma coisa, exista a conta ou não, e manda (se existir) um e-mail
 * com um link E um código de 6 dígitos (decisão de 04/12/2026). O segundo passo
 * é o caminho do código: quem lê o e-mail no celular e está com o SAS aberto no
 * computador digita os seis dígitos aqui mesmo, sem trocar de aparelho. O link
 * do e-mail leva a `/login/redefinir`, que é a outra metade.
 *
 * ⚠️ A frase do segundo passo começa por "Se houver uma conta com esse e-mail"
 * e não pode virar "Enviamos para…": a resposta do servidor é a mesma para
 * qualquer e-mail, e a tela que afirmasse o envio estaria dizendo quem tem
 * conta — o que o servidor se esforça para não dizer (docs/48 §5.4).
 *
 * Página pública, fora do casco (`App.tsx`): não lê sessão nem chama rota que
 * exija uma.
 */
export function EsqueciSenha() {
  const id = useId();
  const navegar = useNavigate();
  const [passo, setPasso] = useState<'email' | 'codigo'>('email');
  const [email, setEmail] = useState('');
  const [codigo, setCodigo] = useState('');
  const [nova, setNova] = useState('');
  const [erro, setErro] = useState('');
  const [enviando, setEnviando] = useState(false);
  const [enviadoEm, setEnviadoEm] = useState<number | null>(null);
  const [agora, setAgora] = useState(() => Date.now());

  // O relógio do "Pedir de novo" só anda enquanto há espera: parado, a tela não
  // re-renderiza uma vez por segundo à toa.
  const espera = segundosParaPedirDeNovo(enviadoEm, agora);
  useEffect(() => {
    if (espera <= 0) return;
    const relogio = window.setInterval(() => setAgora(Date.now()), 1000);
    return () => window.clearInterval(relogio);
  }, [espera]);

  // O passo troca o formulário inteiro, e o foco ficaria no botão que acabou de
  // sumir: ele vai para o campo do código, que é o que o teclado e o leitor de
  // tela esperam. Por `ref`, e não `autoFocus` (regra de a11y do Biome).
  const campoCodigo = useRef<HTMLInputElement>(null);
  useEffect(() => {
    if (passo === 'codigo') campoCodigo.current?.focus();
  }, [passo]);

  async function pedir(ev?: React.FormEvent) {
    ev?.preventDefault();
    const limpo = email.trim();
    if (!limpo.includes('@')) {
      setErro('Digite o e-mail da sua conta da coordenação.');
      return;
    }
    setEnviando(true);
    setErro('');
    try {
      await api.pedirNovaSenha(limpo);
      const instante = Date.now();
      setEnviadoEm(instante);
      setAgora(instante);
      setPasso('codigo');
    } catch (e) {
      setErro(fraseDaFalha((e as Error)?.message, 'Não foi possível pedir agora. Tente de novo em alguns instantes.'));
    } finally {
      setEnviando(false);
    }
  }

  async function salvar(ev: React.FormEvent) {
    ev.preventDefault();
    const seisDigitos = codigoNoFormato(codigo);
    if (!seisDigitos) {
      setErro('O código tem 6 dígitos. Confira no e-mail.');
      return;
    }
    if (senhaCurta(nova)) return;
    setEnviando(true);
    setErro('');
    try {
      await api.redefinirSenha({ email: email.trim(), codigo: seisDigitos, senha_nova: nova.trim() });
      const estado: EstadoDoLogin = { aviso: AVISO_SENHA_REDEFINIDA };
      navegar('/login', { replace: true, state: estado });
    } catch (e) {
      setErro(fraseDaFalha((e as Error)?.message, 'Não foi possível trocar a senha. Tente de novo.'));
    } finally {
      setEnviando(false);
    }
  }

  function usarOutroEmail() {
    setPasso('email');
    setCodigo('');
    setNova('');
    setErro('');
  }

  const formulario = passo === 'email' ? (
    <form className="porta__form" noValidate onSubmit={pedir}>
      <div className="porta__campo">
        <label className="porta__rotulo" htmlFor={`${id}-email`}>E-mail</label>
        <div className="porta__campo-caixa">
          <input
            id={`${id}-email`}
            className="porta__input"
            type="email"
            placeholder="nome@aridesa.com.br"
            autoComplete="username"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
          />
        </div>
      </div>

      {erro && <div className="porta__erro" role="alert">{erro}</div>}

      <button type="submit" className="alu-tecla alu-tecla--larga" disabled={enviando}>
        {enviando ? 'Pedindo…' : 'Mandar o link e o código'}
      </button>

      <p className="porta__links">
        <Link className="porta__link" to="/login">Voltar para o login</Link>
      </p>
    </form>
  ) : (
    <form className="porta__form" noValidate onSubmit={salvar}>
      <p className="porta__aviso" role="status">
        Se houver uma conta com esse e-mail, mandamos um link e um código. Vale por 15 minutos.
      </p>

      <div className="porta__campo">
        <label className="porta__rotulo" htmlFor={`${id}-codigo`}>Código do e-mail</label>
        <div className="porta__campo-caixa">
          <input
            ref={campoCodigo}
            id={`${id}-codigo`}
            className="porta__input porta__input--codigo"
            type="text"
            inputMode="numeric"
            autoComplete="one-time-code"
            placeholder="123 456"
            maxLength={11}
            value={codigo}
            onChange={(e) => setCodigo(e.target.value)}
          />
        </div>
      </div>

      <CampoSenhaNova id={`${id}-nova`} valor={nova} onMudar={setNova} email={email.trim() || null} />

      {erro && <div className="porta__erro" role="alert">{erro}</div>}

      <button
        type="submit"
        className="alu-tecla alu-tecla--larga"
        disabled={enviando || senhaCurta(nova) || !codigo.trim()}
      >
        {enviando ? 'Salvando…' : 'Salvar a senha nova'}
      </button>

      <p className="porta__ajuda">
        Não chegou? Veja o spam. Se preferir, clique no botão do e-mail em vez de digitar o código.
      </p>

      <p className="porta__links">
        {/* Espera de 60 s entre pedidos: quem clica várias vezes estouraria o
            teto por e-mail do servidor e ficaria sem código no dia (docs/48 §5.6). */}
        <button
          type="button"
          className="porta__link"
          disabled={enviando || espera > 0}
          onClick={() => pedir()}
        >
          {espera > 0 ? `Pedir de novo em ${espera} s` : 'Pedir de novo'}
        </button>
        <button type="button" className="porta__link" onClick={usarOutroEmail}>
          Usar outro e-mail
        </button>
      </p>
    </form>
  );

  return <Porta modo="esqueci" ssoCanvas={false} avisoCanvas={null} formulario={formulario} />;
}
