import { useEffect, useState } from 'react';
import { Link, useLocation, useNavigate, useSearchParams } from 'react-router-dom';

import { ehRespostaDeEscolha, escolhaDaResposta } from '../../dominio/escolhaDeLado';
import type { RespostaDeEscolha } from '../../dominio/escolhaDeLado';
import { avisoDoEstado } from '../../dominio/senhaNova';
import { destinoInterno } from '../../dominio/voltaDoLogin';
import * as api from '../../servicos/api';
import * as escolhaPendente from '../../servicos/escolhaPendente';
import * as sessao from '../../servicos/sessao';
import { FormularioSenha } from './FormularioSenha';
import { Porta } from './Porta';
import type { Modo } from './Porta';

// Tela de login: duas portas, UM casco.
//
// ⚠️ O `.lp` institucional MORREU em 05/09/2026. Até então, clicar em "Sou da
// coordenação" trocava a PÁGINA INTEIRA por outro desenho — coluna dupla,
// logos, selo de 108 anos, manchete própria — e a coordenação parecia outro
// produto a um clique de distância. Foram apagados `PainelDireito.tsx`,
// `modos.ts` e as 625 linhas de `login.css`.
//
// Agora as duas portas são a mesma `Porta`, e só o painel da direita troca de
// conteúdo. A coordenação herda a cena, a marca e o cobogó — que é exatamente
// o que o brief pedia ao dizer que o login da coordenação é "a mesma fachada,
// outro ângulo". Antes isso era uma treliça desenhada à parte no painel velho;
// agora não precisa existir, porque a fachada já está lá.
//
// A porta é o CASCO e não conhece sessão nem API: o formulário entra como slot.
//
// ⚠️ O botão "Entrar com o Canvas" é só da porta do ALUNO. A coordenação, do Ari
// de Sá e da SAS, não entra por lá — clicar levaria ao `?canvas=sem-conta`, que é
// uma recusa correta explicada de um jeito que não serviria para quem tem conta
// (docs/35 §11.6, docs/47 §10). As duas coordenações usam este mesmo formulário.
//
// Quem é dos dois lados recebe do login uma ficha, e não sessão: a ficha vai
// para `servicos/escolhaPendente` e a pessoa escolhe em `/login/escolher`.

export function Login() {
  const navegar = useNavigate();
  const [params] = useSearchParams();
  // Canvas como identidade (docs/18 §4.2). O botão da porta do aluno só existe
  // se o servidor tiver a Developer Key; sem ela, ninguém entra por lá — e a
  // porta diz isso, em vez de ficar sem nada.
  const [ssoCanvas, setSsoCanvas] = useState(false);
  useEffect(() => {
    api.ssoCanvasDisponivel().then((r) => setSsoCanvas(r.disponivel)).catch(() => setSsoCanvas(false));
  }, []);

  // Motivos que o Canvas devolve quando a CHAVE está errada — não o usuário.
  // Aparecem porque o conserto é de quem administra, não de quem clicou.
  const MOTIVO_CANVAS: Record<string, string> = {
    unauthorized_client: 'a Developer Key do SAS está desligada no Canvas (Admin → Developer Keys → ON).',
    invalid_scope: 'a Developer Key não permite o escopo que o SAS pede.',
    invalid_request: 'a redirect URI configurada no Canvas não bate com a do servidor.',
  };
  const motivo = params.get('motivo') ?? '';
  const avisoCanvas = {
    cancelado: null,
    recusado: `O Canvas recusou o login: ${MOTIVO_CANVAS[motivo] ?? motivo}`,
    // Sem "ou entre com matrícula e senha": essa saída não existe mais.
    falhou: 'O Canvas não confirmou o login. Tente de novo em alguns instantes.',
    // A recusa certa (o SAS decide quem entra), dita de um jeito que ensina o
    // que fazer. Quem cria aluno é o sync do Canvas, a partir da matrícula no
    // curso de simulados — e é isso que a mensagem manda conferir.
    //
    // ⚠️ Sem ecoar o e-mail na mensagem, embora ele fosse o texto mais útil
    // possível: ele viajaria na query string, e query string entra em
    // histórico de navegador e em log de acesso do nginx.
    'sem-conta':
      'Sua conta do Canvas não está na lista de alunos do SAS. A lista vem da sua matrícula no '
      + 'curso de simulados do ITA/IME no Canvas: matrícula nova leva alguns minutos para chegar '
      + 'aqui. Se a sua já está lá, fale com a coordenação.',
    // A conta existe, mas a turma ainda não foi aberta (docs/44 §4): a
    // coordenação confere os números antes de liberar o 1º e o 2º ano.
    'em-breve':
      'O SAS da sua turma ainda não foi aberto para os alunos. A coordenação avisa quando '
      + 'estiver liberado.',
  }[params.get('canvas') ?? ''] ?? null;

  // A VOLTA: `RotaProtegida` manda para cá quem chegou sem sessão, com o
  // caminho em `?proximo=` — todo link aberto numa aba nova chega assim, porque
  // a sessão mora no `sessionStorage`. O valor vem da URL, então passa pela
  // regra de `dominio/voltaDoLogin.ts` — só caminho interno; `//`, `\` e URL
  // absoluta viram `null`, e `null` é a volta para `/` de sempre.
  //
  // ⚠️ Só a porta da COORDENAÇÃO honra a volta. O aluno entra pelo Canvas, cujo
  // link manda `proximo=/` fixo (`Porta.tsx`), e a cantina tem endereço próprio.
  // E o consentimento do OAuth, que fez a volta nascer, não passa mais por
  // aqui: desde 26/10 ele é página pública, aprovada por código no e-mail da IA
  // (`telas/ConectarIa`).
  const destino = destinoInterno(params.get('proximo'));
  // Quem acabou de criar a senha nova pelo "esqueci" (docs/48 §5) volta para cá
  // com o aviso no `state` da navegação, e a porta abre na coordenação: é a
  // única que tem senha para usar.
  const aviso = avisoDoEstado(useLocation().state);
  const [modo, setModo] = useState<Modo>(aviso ? 'coordenador' : 'aluno');

  function entrar(dados: api.RespostaAutenticacao | RespostaDeEscolha) {
    if (ehRespostaDeEscolha(dados)) {
      const escolha = escolhaDaResposta(dados, destino);
      // Ficha sem dois lados conhecidos é servidor mais novo que o front: o
      // erro sai na caixa do formulário, em vez de o botão não fazer nada.
      if (!escolha) throw new Error('escolha de lado sem lados conhecidos');
      escolhaPendente.guardar(escolha);
      navegar('/login/escolher', { replace: true });
      return;
    }
    sessao.iniciar(dados);
    navegar(destino ?? '/', { replace: true });
  }

  return (
    <Porta
      modo={modo}
      ssoCanvas={ssoCanvas}
      avisoCanvas={avisoCanvas}
      onTrocarModo={setModo}
      formulario={(
        <>
        {aviso && <p className="porta__aviso" role="status">{aviso}</p>}
        <FormularioSenha
          tipo="coordenador"
          onEntrar={entrar}
          exemploEmail="nome@aridesa.com.br"
          /* O "esqueci a senha" existe desde 04/12/2026 (docs/48 §5), para a
             coordenação do Ari de Sá e do SAS: um link e um código vão ao
             e-mail da conta. Até lá a senha só era redefinida pelo
             administrador, em /administracao/contas — que continua, para quem
             perdeu acesso ao próprio e-mail. O aluno segue sem senha no SAS. */
          ajuda={<Link className="porta__link" to="/login/esqueci">Esqueci minha senha</Link>}
          aposErro={(
            /* DUAS PORTAS, e elas são diferentes: a coordenação entra por
               e-mail e senha; o aluno entra SÓ pelo Canvas. Quem errar de
               porta precisa saber para onde ir — senão tenta a mesma senha
               três vezes e conclui que a conta foi bloqueada. Só aparece
               DEPOIS de uma falha: antes dela seria ruído na porta certa. */
            <button type="button" className="porta__link" onClick={() => setModo('aluno')}>
              É aluno? A entrada de aluno é pelo Canvas.
            </button>
          )}
        />
        </>
      )}
    />
  );
}
