import * as sessao from '../../servicos/sessao';
import { Icone } from './pecas/Icone';

/**
 * A saída da visualização (docs/49): devolve a sessão da coordenação e volta
 * para a lista de onde se entrou. A regra mora em `servicos/sessao.ts`, porque
 * o casco do observador (docs/47 §15.11) sai pelo mesmo caminho.
 */
export function sairDaVisualizacao(): void {
  sessao.voltarDaVisualizacao();
}

/**
 * O botão fixo no canto inferior esquerdo, em TODA tela do aluno — inclusive as
 * três de tela cheia (treino, resumo, questão), que ficam fora do casco. Por
 * isso é o `AppAluno` que o monta, e não o `CascoAluno`.
 *
 * Diz de quem é a tela antes de dizer o que faz: quem olha precisa saber, a
 * cada tela, que aquilo não é a conta dele — e que nada ali vai gravar.
 */
export function BotaoSairDaVisualizacao() {
  const nome = sessao.nome();
  const primeiro = nome.split(' ')[0] || nome;
  return (
    <button type="button" className="alu-visualizacao" onClick={sairDaVisualizacao}>
      <Icone nome="olho" tamanho={18} />
      <span className="alu-visualizacao__texto">
        <span className="alu-visualizacao__quem">{`Vendo como ${primeiro} · só leitura`}</span>
        <span className="alu-visualizacao__acao">Sair da visualização</span>
      </span>
    </button>
  );
}
