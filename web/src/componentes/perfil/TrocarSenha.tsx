import { useEffect, useId, useRef, useState } from 'react';

import { fraseDaFalha, fraseDaRegra, senhaCurta } from '../../dominio/senhaNova';
import { useContaDaSenha } from '../../hooks/consultas';
import { useTrocarMinhaSenha } from '../../hooks/mutacoes';
import { Dialogo } from '../dialogos/Dialogo';

/**
 * "Trocar senha" — a própria, com o login feito (docs/48 §4).
 *
 * Até 04/12/2026 a senha da coordenação só mudava pelas mãos do administrador
 * ("Nova senha" em Contas) ou do script no servidor. O botão mora no rodapé do
 * rail, ao lado do sino e do Sair, nos DOIS rails — o do Ari de Sá
 * (`layout/Rail.tsx`) e o da coordenação SAS (`CoordenacaoSas/RailSas.tsx`, que
 * tem o rodapé próprio) —, porque a senha é da conta, e a conta mora ali.
 *
 * ⚠️ Sem campo "repita a senha": com o "Mostrar", ele só cria um terceiro jeito
 * de errar (docs/48 §4.2). E sem o "Gerar uma" do `EscolhaDeSenha`: quem escolhe
 * a própria senha não sorteia uma que não vai lembrar.
 */
export function BotaoTrocarSenha() {
  const [aberto, setAberto] = useState(false);
  return (
    <>
      {/* A mesma peça de 36px do Sair (`.rail__sair`), como o sino dos avisos.
          `.rail__chave` some no celular (casco.css), pelo motivo do sino. */}
      <button
        type="button"
        className="rail__sair rail__chave"
        onClick={() => setAberto(true)}
        title="Trocar senha"
        aria-label="Trocar senha"
      >
        <IconeChave />
      </button>
      {aberto && <DialogoTrocarSenha onFechar={() => setAberto(false)} />}
    </>
  );
}

function DialogoTrocarSenha({ onFechar }: { onFechar: () => void }) {
  const id = useId();
  const conta = useContaDaSenha(true);
  const trocar = useTrocarMinhaSenha();
  const [atual, setAtual] = useState('');
  const [nova, setNova] = useState('');
  const [verAtual, setVerAtual] = useState(false);
  const [verNova, setVerNova] = useState(false);
  const [erro, setErro] = useState('');
  const [trocada, setTrocada] = useState(false);

  // O foco entra no primeiro campo quando o diálogo abre: é um modal, e deixá-lo
  // no botão do rail, atrás do fundo escuro, é o teclado perdido. Por `ref`, e
  // não `autoFocus`, porque a regra de a11y do Biome recusa o atributo.
  const campoAtual = useRef<HTMLInputElement>(null);
  useEffect(() => {
    campoAtual.current?.focus();
  }, []);

  const curta = senhaCurta(nova);
  const pronta = Boolean(atual) && !curta && !trocar.isPending;

  async function salvar(ev: React.FormEvent) {
    ev.preventDefault();
    if (!pronta) return;
    setErro('');
    try {
      await trocar.mutateAsync({ senha_atual: atual, senha_nova: nova.trim() });
      setAtual('');
      setNova('');
      setTrocada(true);
    } catch (e) {
      setErro(fraseDaFalha((e as Error)?.message, 'Não foi possível trocar a senha. Tente de novo.'));
    }
  }

  if (trocada) {
    return (
      <Dialogo
        titulo="Senha trocada"
        onFechar={onFechar}
        rodape={<button type="button" className="btn btn--primary" onClick={onFechar}>Fechar</button>}
      >
        {/* A frase diz o efeito do carimbo (docs/48 §3): as OUTRAS sessões caem,
            esta continua. Sem ela, quem usa dois computadores acharia que o SAS
            o deslogou por defeito. */}
        <p className="agendar__ajuda" role="status">
          Senha trocada. Se você estava logado em outro aparelho, vai precisar entrar de novo lá.
        </p>
      </Dialogo>
    );
  }

  return (
    <Dialogo
      titulo="Trocar senha"
      subtitulo="Ao trocar, as sessões abertas em outros aparelhos são encerradas. Esta continua."
      onFechar={onFechar}
      rodape={(
        <>
          <button type="button" className="btn btn--ghost" onClick={onFechar}>Cancelar</button>
          <button type="submit" form={`${id}-form`} className="btn btn--primary" disabled={!pronta}>
            {trocar.isPending ? 'Trocando…' : 'Trocar senha'}
          </button>
        </>
      )}
    >
      <form id={`${id}-form`} className="trocar-senha" noValidate onSubmit={salvar}>
        {/* O gerenciador de senhas precisa saber DE QUAL conta é a senha nova, e
            só descobre pelo campo de usuário do mesmo formulário (docs/48 §4.2).
            Escondido, e fora da ordem de tabulação: não é para ninguém digitar. */}
        <input
          className="alu-so-leitor"
          type="email"
          name="username"
          autoComplete="username"
          value={conta.data?.email ?? ''}
          readOnly
          tabIndex={-1}
          aria-hidden="true"
        />

        {conta.data?.senhaDoAriDeSa && (
          <p className="agendar__ajuda">
            Esta é a senha da sua conta do Ari de Sá. Ela vale para os dois lados.
          </p>
        )}

        <div className="dialog__campo">
          <label className="dialog__label" htmlFor={`${id}-atual`}>Senha atual</label>
          <div className="senha-escolha__campo">
            <input
              ref={campoAtual}
              id={`${id}-atual`}
              className="dialog__input"
              type={verAtual ? 'text' : 'password'}
              autoComplete="current-password"
              value={atual}
              onChange={(e) => setAtual(e.target.value)}
            />
            <button type="button" className="btn btn--ghost senha-escolha__ver" onClick={() => setVerAtual((v) => !v)}>
              {verAtual ? 'Ocultar' : 'Mostrar'}
            </button>
          </div>
        </div>

        <div className="dialog__campo">
          <label className="dialog__label" htmlFor={`${id}-nova`}>Senha nova</label>
          <div className="senha-escolha__campo">
            <input
              id={`${id}-nova`}
              className="dialog__input"
              type={verNova ? 'text' : 'password'}
              autoComplete="new-password"
              value={nova}
              onChange={(e) => setNova(e.target.value)}
              aria-invalid={(Boolean(nova) && curta) || undefined}
              aria-describedby={`${id}-regra`}
            />
            <button type="button" className="btn btn--ghost senha-escolha__ver" onClick={() => setVerNova((v) => !v)}>
              {verNova ? 'Ocultar' : 'Mostrar'}
            </button>
          </div>
          <p
            id={`${id}-regra`}
            className={`senha-escolha__regra${nova && curta ? ' senha-escolha__regra--falha' : ''}`}
          >
            {fraseDaRegra(nova)}
          </p>
        </div>

        {erro && <div className="agendar__erro" role="alert">{erro}</div>}
      </form>
    </Dialogo>
  );
}

/** Uma chave, no traço dos ícones do rail (20×20, 1.6). */
function IconeChave() {
  return (
    <svg
      width={20}
      height={20}
      viewBox="0 0 20 20"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.6}
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden
    >
      <circle cx="6.6" cy="13.4" r="3.4" />
      <path d="M9 11 16.6 3.4M13.6 6.4l2 2M11.8 8.2l1.6 1.6" />
    </svg>
  );
}
