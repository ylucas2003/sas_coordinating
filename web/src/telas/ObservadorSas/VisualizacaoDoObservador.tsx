import { usePerfilDoObservador } from '../../hooks/observadorSas';
import * as sessao from '../../servicos/sessao';

/**
 * A coordenação SAS vendo como um observador (docs/47 §15.11). É a sessão dele
 * de verdade, com a da coordenação guardada ao lado (`dominio/visualizacao.ts`),
 * como no "Entrar como um aluno" (docs/49). O casco do observador muda três
 * coisas, e nenhuma é segurança (a trava é do servidor):
 *
 * - não pergunta o nome do primeiro acesso: a coordenação não pode gravá-lo, e
 *   quase todo observador ainda não entrou;
 * - não oferece foto, troca de senha nem "Sair da conta";
 * - a conta do rodapé vira "Vendo como … · Sair da visualização".
 */

/** Quem está sendo visto: o nome, ou o e-mail de quem ainda não deu nome. */
export function useQuemEstaSendoVisto(): string {
  const nome = sessao.nome();
  const perfil = usePerfilDoObservador(!nome);
  return nome || perfil.data?.email || 'o observador';
}

function IconeOlho() {
  return (
    <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M2 12c2.5-4.5 6-7 10-7s7.5 2.5 10 7c-2.5 4.5-6 7-10 7s-7.5-2.5-10-7z" />
      <circle cx="12" cy="12" r="3" />
    </svg>
  );
}

/**
 * O rodapé do rail na visualização: no canto inferior esquerdo, como o botão do
 * aluno, e em toda tela. No celular o rail vira barra inferior, e o bloco sai
 * dela e flutua logo acima (`coordenacao-sas.css`): a saída não pode sumir.
 *
 * Diz de quem é a tela antes de dizer o que faz: quem olha precisa saber, a
 * cada tela, que aquilo não é a conta dele, e que nada ali grava.
 */
export function ContaDaVisualizacao() {
  const quem = useQuemEstaSendoVisto();
  return (
    <button
      type="button"
      className="csas-visualizacao"
      onClick={sessao.voltarDaVisualizacao}
      title={`Vendo como ${quem}, só para leitura. Clique para voltar à coordenação.`}
    >
      <IconeOlho />
      <span className="csas-visualizacao__texto">
        <span className="csas-visualizacao__quem">{`Vendo como ${quem} · só leitura`}</span>
        <span className="csas-visualizacao__acao">Sair da visualização</span>
      </span>
    </button>
  );
}
