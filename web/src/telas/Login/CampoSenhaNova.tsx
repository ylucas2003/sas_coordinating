import { useState } from 'react';

import { fraseDaRegra, senhaCurta } from '../../dominio/senhaNova';

/**
 * O campo da senha nova no visual da porta (docs/48 §5.6), com a régua embaixo.
 *
 * As duas páginas do "esqueci" — `/login/esqueci` (pelo código) e
 * `/login/redefinir` (pelo link) — usam este, para a regra e o "Mostrar" serem
 * um só. O diálogo do rail desenha o seu no casco da coordenação
 * (`componentes/perfil/TrocarSenha.tsx`); a FRASE é a mesma porque as duas vêm
 * de `dominio/senhaNova.ts`.
 *
 * O e-mail da conta vai num campo de usuário escondido, ao lado: sem ele, o
 * gerenciador de senhas guarda a senha nova sem saber de qual conta ela é.
 */
export function CampoSenhaNova({
  id, valor, onMudar, email,
}: {
  id: string;
  valor: string;
  onMudar: (valor: string) => void;
  /** O e-mail da conta, para o gerenciador de senhas. Mascarado não serve. */
  email: string | null;
}) {
  const [ver, setVer] = useState(false);
  const curta = senhaCurta(valor);
  const emailUtil = email && !email.includes('*') ? email : null;

  return (
    <div className="porta__campo">
      {emailUtil && (
        <input
          className="alu-so-leitor"
          type="email"
          name="username"
          autoComplete="username"
          value={emailUtil}
          readOnly
          tabIndex={-1}
          aria-hidden="true"
        />
      )}
      <label className="porta__rotulo" htmlFor={id}>Senha nova</label>
      <div className="porta__campo-caixa">
        <input
          id={id}
          className="porta__input"
          type={ver ? 'text' : 'password'}
          autoComplete="new-password"
          value={valor}
          onChange={(e) => onMudar(e.target.value)}
          aria-invalid={(Boolean(valor) && curta) || undefined}
          aria-describedby={`${id}-regra`}
        />
        {/* O mesmo "Mostrar" do formulário de login (`FormularioSenha.tsx`). */}
        <button
          type="button"
          className="porta__olho"
          tabIndex={-1}
          aria-label={ver ? 'Ocultar senha' : 'Mostrar senha'}
          onClick={() => setVer((v) => !v)}
        >
          {ver ? 'Ocultar' : 'Mostrar'}
        </button>
      </div>
      <p id={`${id}-regra`} className={`porta__regra${valor && curta ? ' porta__regra--falha' : ''}`}>
        {fraseDaRegra(valor)}
      </p>
    </div>
  );
}
