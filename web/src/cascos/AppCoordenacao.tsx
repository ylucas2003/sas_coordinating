// O casco da COORDENAÇÃO, em módulo próprio para virar um PEDAÇO próprio do
// bundle — a mesma razão de `AppAluno.tsx`, e aqui o peso é maior: são 24
// rotas, o chat e o banco de questões.
//
// ⚠️ O import a partir do `App.tsx` tem de continuar DINÂMICO. Um `import`
// estático desfaz a divisão sem erro nenhum (docs/40 §12.1.4).

import { Fragment, lazy, Suspense, type ReactNode } from 'react';
import { Navigate, Route, Routes, useParams } from 'react-router-dom';

import { AppShell } from '../componentes/layout/AppShell';
import { BLOCOS } from '../dominio/blocos';
import { Alunos } from '../telas/Alunos/Alunos';
import { Provas } from '../telas/Provas/Provas';
import { Ciclos } from '../telas/Ciclos/Ciclos';
import { Simulados } from '../telas/Simulados/Simulados';
import { SimuladoFicha } from '../telas/SimuladoFicha/SimuladoFicha';
import { CicloFicha } from '../telas/CicloFicha/CicloFicha';
import { CicloCalibracao } from '../telas/CicloFicha/CicloCalibracao';
import { CicloComparacao } from '../telas/CicloFicha/CicloComparacao';
import { AlunoFicha } from '../telas/AlunoFicha/AlunoFicha';
import { Painel } from '../telas/Painel/Painel';
import { Importar } from '../telas/Importar/Importar';
import { Auditoria } from '../telas/Auditoria/Auditoria';
import { Calibracao } from '../telas/Calibracao/Calibracao';
import { HubAdministracao } from '../telas/Administracao/HubAdministracao';
import { Contas } from '../telas/Administracao/Contas';
import { TrocaDeTelas } from '../telas/Administracao/TrocaDeTelas';
import { SimuladosProduzidos } from '../telas/Administracao/SimuladosProduzidos';
import { CadastroCanvas } from '../telas/Administracao/CadastroCanvas';
import { Captacao } from '../telas/Administracao/Captacao';
import { CaptacaoPerfil } from '../telas/Administracao/CaptacaoPerfil';
import { CaptacaoConquistas } from '../telas/Administracao/CaptacaoConquistas';
import { ConexoesDeIa } from '../telas/Administracao/ConexoesDeIa';
import { EntrarComoAluno } from '../telas/EntrarComoAluno/EntrarComoAluno';
import { Integracoes } from '../telas/Integracoes/Integracoes';
import { SincronizacaoAulas } from '../telas/Integracoes/SincronizacaoAulas';
import {
  CalendarioNaCoordenacao, CardapioNaCoordenacao, DiaNaCoordenacao, HubDaCantina,
} from '../telas/Cantina/NaCoordenacao';
import { CustosDaCantina } from '../telas/Cantina/CustosDaCantina';
import { AcessoDaCantina, DireitosDaCantina } from '../telas/Administracao/Cantina';
import { LimiteDeErro } from '../componentes/LimiteDeErro';
import { LembreteFotoPerfil } from '../componentes/perfil/LembreteFotoPerfil';
import { Esqueleto } from '../componentes/ui/Esqueleto';
import {
  CAPACIDADES_COORDENADOR, SUGESTOES_COORDENADOR, sugestoesDoCoordenador,
} from '../dados/perfisSugestoes';
import * as sessao from '../servicos/sessao';

/**
 * As duas peças CARAS da coordenação, cada uma num pedaço próprio.
 *
 *   Banco  — arrasta o KaTeX junto (256 KB, 75 KB comprimido, mais 19 fontes),
 *            porque é ele que desenha fórmula. Antes disto o KaTeX vinha com
 *            `modulepreload` em TODA rota, inclusive no login da cantina.
 *   Chat   — o launcher fica montado no casco inteiro, mas ninguém o abre ao
 *            entrar. Carregar o reducer de streaming e o Markdown junto do
 *            Painel é pagar adiantado por algo que talvez não aconteça.
 */
const Banco = lazy(() =>
  import('../telas/Banco/Banco').then((m) => ({ default: m.Banco })));
/**
 * A proposta de cronograma de 2027: o plano vem num JSON estático de ~300 KB (`dados/cronograma2027.json`), e só
 * quem abre a porta do Painel paga por ele.
 */
const Cronograma = lazy(() =>
  import('../telas/Cronograma/Cronograma').then((m) => ({ default: m.Cronograma })));
const ChatLauncher = lazy(() =>
  import('../componentes/chat/ChatLauncher').then((m) => ({ default: m.ChatLauncher })));

export default function AppCoordenacao() {
  return (
    <AppShell>
      <Routes>
        <Route path="/" element={<Navigate to="/painel" replace />} />
        {/* Os blocos novos (docs/44 §4). As telas são as mesmas, e leem a série do
            endereço. As fichas ficam de fora: e-mail e chat apontam para elas. */}
        {BLOCOS.filter((b) => b.prefixo).map(({ prefixo }) => (
          <Fragment key={prefixo}>
            <Route path={prefixo} element={<Navigate to={`${prefixo}/painel`} replace />} />
            <Route path={`${prefixo}/painel`} element={<Painel />} />
            <Route path={`${prefixo}/alunos`} element={<Alunos />} />
            <Route path={`${prefixo}/provas`} element={<Provas />} />
            <Route path={`${prefixo}/provas/ciclos`} element={<Ciclos />} />
            <Route path={`${prefixo}/provas/simulados`} element={<Simulados />} />
          </Fragment>
        ))}
        <Route path="/painel" element={<Painel />} />
        <Route path="/alunos" element={<Alunos />} />
        <Route path="/alunos/:id" element={<AlunoFicha />} />
        {/* PROVAS — hub e as duas listas.

            As abas (`?aba=simulados`) viraram três endereços: cada lista é
            tela inteira com URL própria (C3, docs/39 fase 3). O hub em si
            traduz o `?aba=` antigo, porque o roteador não casa query string.

            Os caminhos antigos seguem valendo — estão em link salvo e em
            e-mail de lembrete, e removê-los é proibição registrada no
            `web/CLAUDE.md`. */}
        <Route path="/provas" element={<Provas />} />
        <Route path="/provas/ciclos" element={<Ciclos />} />
        <Route path="/provas/simulados" element={<Simulados />} />
        <Route path="/simulados" element={<Navigate to="/provas/simulados" replace />} />
        <Route path="/simulados/:id" element={<SimuladoFicha />} />
        <Route path="/ciclos" element={<Navigate to="/provas/ciclos" replace />} />
        {/* A ficha de ciclo virou entrada + campos (C3: cada destino é tela
            inteira, com URL própria). `/ciclos/:id` continua sendo a entrada,
            então nenhum link salvo quebra. */}
        <Route path="/ciclos/:id" element={<CicloFicha />} />
        <Route path="/ciclos/:id/calibracao" element={<CicloCalibracao />} />
        <Route path="/ciclos/:id/regua" element={<ReguaAbsorvidaPelaFicha />} />
        <Route path="/ciclos/:id/comparacao" element={<CicloComparacao />} />
        <Route path="/importar" element={<Importar />} />
        {/* `Suspense` local, e não no topo: quem já está na coordenação vê o
            casco inteiro de pé com só o miolo em esqueleto. Um fallback lá em
            cima piscaria a tela toda para trocar de aba. */}
        <Route
          path="/banco/*"
          element={
            <Suspense fallback={<Esqueleto />}>
              <Banco perfil="coordenacao" />
            </Suspense>
          }
        />
        {/* PROPOSTA DE CRONOGRAMA de 2027 — só do 3º e cursinho (a porta é o card do Painel dele), sem prefixo de
            bloco. A aba, a matéria e o professor vão na query string (`?ver=professor&materia=…`). */}
        <Route
          path="/cronograma"
          element={
            <Suspense fallback={<Esqueleto />}>
              <Cronograma />
            </Suspense>
          }
        />
        <Route path="/auditoria" element={<Auditoria />} />
        <Route path="/calibracao" element={<Calibracao />} />
        {/* `/administracao` era a tela de Contas e passa a ser o HUB de quatro
            campos; Contas ganhou rota própria. Quem tiver o link antigo salvo
            cai no hub, a um clique de distância, e não num 404. */}
        <Route path="/administracao" element={<HubAdministracao />} />
        <Route path="/administracao/contas" element={<Contas />} />
        <Route path="/administracao/captacao" element={<Captacao />} />
        <Route path="/administracao/troca-de-telas" element={<TrocaDeTelas />} />
        {/* Os simulados que a coordenação produz (docs/51): de toda a coordenação
            do Ari, sem `SoAdministrador` — é leitura, e a rota da API já recusa
            quem não é daqui. */}
        <Route path="/administracao/simulados-produzidos" element={<SimuladosProduzidos />} />
        <Route path="/administracao/cadastro-canvas" element={<CadastroCanvas />} />
        {/* CONEXÕES DE IA — os tokens do MCP da coordenação e os e-mails da IA
            (docs/43 §5.3).

            Sem `SoAdministrador`, de propósito: desde 26/10 coordenador e
            administrador conectam (decisão do dono), e cada um vê e revoga as
            conexões em nome dele. Se o servidor for configurado para só o
            administrador emitir (`emissaoSoAdministrador`), a tela esconde o
            botão sozinha e diz por quê.

            O CONSENTIMENTO do OAuth (`/conectar-ia`) NÃO mora aqui: desde
            26/10 é rota pública, em `App.tsx`, fora da `RotaProtegida` — a
            aprovação é por código no e-mail da IA, sem login. */}
        <Route path="/administracao/conexoes-de-ia" element={<ConexoesDeIa />} />
        {/* Entrar como um aluno (docs/49): toda a coordenação, os dois papéis. */}
        <Route path="/administracao/entrar-como-aluno" element={<EntrarComoAluno />} />
        {/* Uma rota só pra qualquer nome — sem fila de fusão, sem ficha
            separada (simplificação de 25/09/2026): CaptacaoPerfil.tsx abre
            pra qualquer nome, fragmentado ou não. */}
        <Route path="/administracao/captacao/:nome" element={<CaptacaoPerfil />} />
        {/* A ficha de LEITURA de um perfil — pedido de 28/09/2026: filtrar as
            conquistas por ano/prova, vendo o detalhe de cada uma sem clique.
            Elo "Ver conquistas em detalhe" em cada cartão da lane. */}
        <Route
          path="/administracao/captacao/:nome/:candidatoId"
          element={<CaptacaoConquistas />}
        />
        <Route path="/integracoes" element={<Integracoes />} />
        <Route path="/integracoes/aulas" element={<SincronizacaoAulas />} />
        {/* CANTINA — o hub e as quatro portas (docs/39 fase 5).

            A coordenação LÊ o cardápio e ESCREVE só duas coisas: quem tem
            direito e quem lança. Publicar é da cantina, que tem casco próprio
            (docs/38 §6) — não há rota de edição de cardápio aqui, e é por isso
            que nenhuma destas telas oferece uma.

            ⚠️ `/cantina/cardapios`, `/cantina/direitos` e `/cantina/acesso`
            convivem com `/cantina/:data` sem ambiguidade porque o roteador
            ranqueia segmento ESTÁTICO acima de dinâmico, independentemente da
            ordem em que as rotas aparecem aqui. A ordem abaixo é para quem lê,
            não para o casamento — mas não invente um `:data` que colida com
            uma das três palavras, porque aí a palavra ganha em silêncio. */}
        <Route path="/cantina" element={<HubDaCantina />} />
        <Route path="/cantina/cardapios" element={<CalendarioNaCoordenacao />} />
        <Route path="/cantina/direitos" element={<DireitosDaCantina />} />
        {/* Custos é LEITURA de qualquer coordenador — sem `SoAdministrador`.
            Ver quanto custou não é o mesmo que decidir quanto custa, e
            cadastrar o valor continua em `/cantina/acesso` (docs/40 §12.11.4). */}
        <Route path="/cantina/custos" element={<CustosDaCantina />} />
        <Route
          path="/cantina/acesso"
          element={<SoAdministrador><AcessoDaCantina /></SoAdministrador>}
        />
        {/* O dia inteiro, com as duas refeições — é o destino do card do
            Painel, que pula o hub para o caminho diário caber em um clique. */}
        <Route path="/cantina/:data" element={<DiaNaCoordenacao />} />
        <Route path="/cantina/:data/:refeicao" element={<CardapioNaCoordenacao />} />
        {/* A tela antiga se dividiu em duas. O link salvo cai no hub, que é o
            único destino válido para os DOIS papéis: quem não é administrador
            não tem `/cantina/acesso`, e mandá-lo para lá seria trocar um link
            velho por um beco. */}
        <Route path="/administracao/cantina" element={<Navigate to="/cantina" replace />} />
        {/* Rota desconhecida cai no painel, como o roteador antigo fazia. */}
        <Route path="*" element={<Navigate to="/painel" replace />} />
      </Routes>

      {/* Sem fallback visível: o chat é um botão flutuante, e um esqueleto de
          botão aparecendo sozinho na tela seria mais estranho que a ausência
          de meio segundo. */}
      <Suspense fallback={null}>
        <ChatComLimite
        sugestoes={SUGESTOES_COORDENADOR}
        capacidades={CAPACIDADES_COORDENADOR}
          derivarSugestoes={sugestoesDoCoordenador}
        />
      </Suspense>
      <LembreteFotoPerfil />
    </AppShell>
  );
}

/**
 * `/ciclos/:id/regua` SOME — a tabela dela foi absorvida pela ficha do ciclo
 * (docs/39 fase 3), com as colunas Situação e Distância junto, que são a única
 * explicação de corte do produto.
 *
 * Redireciona em vez de dar 404 porque quem tem o link salvo quer a resposta,
 * não a tela: ele cai onde a pergunta passou a ser respondida. `<Navigate>`
 * puro não serve — ele não interpola `:id`, e o parâmetro é justamente o que
 * não se pode perder no caminho.
 */
function ReguaAbsorvidaPelaFicha() {
  const { id } = useParams();
  return <Navigate to={`/ciclos/${id}`} replace />;
}

/**
 * `/cantina/acesso` é escrita exclusiva do administrador, e o portão é aqui.
 *
 * O hub já não desenha o card para quem não pode — o card SOME, não fica cinza.
 * Este é o outro lado da mesma decisão: quem chega pela URL (link colado,
 * histórico, um papel que mudou desde ontem) é levado ao hub, e não a uma tela
 * que monta para depois dar 403. Tela que monta para dar erro ensina a pessoa a
 * desconfiar do produto (docs/38 §1.1).
 */
function SoAdministrador({ children }: { children: ReactNode }) {
  if (!sessao.ehAdministrador()) return <Navigate to="/cantina" replace />;
  return <>{children}</>;
}

/**
 * O chat isolado: se ele quebrar, quem some é o painel do chat, não a tela
 * que o usuário está usando.
 */
function ChatComLimite(props: React.ComponentProps<typeof ChatLauncher>) {
  return (
    <LimiteDeErro
      fallback={(mensagem) => (
        <div className="chat-fab" title={mensagem}>
          <span className="chat-fab__icone">⚠️</span>
          <span className="chat-fab__label">Chat indisponível</span>
        </div>
      )}
    >
      <ChatLauncher {...props} />
    </LimiteDeErro>
  );
}
