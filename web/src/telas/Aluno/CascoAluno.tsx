import { useState } from 'react';
import { NavLink, Navigate, Route, Routes } from 'react-router-dom';

import { LimiteDeErro } from '../../componentes/LimiteDeErro';
import { AvisosNoAparelho } from '../../componentes/perfil/AvisosNoAparelho';
import { Avatar } from '../../componentes/ui/Avatar';
import { fonteVisivel, useLiga, useProximoSimulado, useSequencia, useXp } from '../../dados/aluno';
import type { Capacidade } from '../../dominio/capacidades';
import { useConfiguracaoDosAvisos, useEsteAparelho } from '../../hooks/avisosNoAparelho';
import { useEventosDaCantina } from '../../hooks/eventosCantina';
import { desativarAoSair } from '../../servicos/avisosNoAparelho';
import * as sessao from '../../servicos/sessao';
import { Estudar } from './Estudar';
import { EstudarBanco } from './EstudarBanco';
import { EstudarEstatisticas } from './EstudarEstatisticas';
import { EstudarHorario } from './EstudarHorario';
import { EstudarProgresso } from './EstudarProgresso';
import { EstudarLista } from './EstudarLista';
import { EstudarListas } from './EstudarListas';
import { CantinaDoAluno } from './Cantina';
import { RetiradaDoAluno } from './CantinaRetirada';
import { Aulas } from './Aulas';
import { Notas } from './Notas';
import { Hoje } from './Hoje';
import { Jornada } from './Jornada';
import { LigaTela } from './Liga';
import { Provas } from './Provas';
import { ProvaFicha } from './ProvaFicha';
import { ExtratoXpTela } from './ExtratoXp';
import { ContagemRegressiva } from './pecas/ContagemRegressiva';
import { Corrente } from './pecas/Corrente';
import { Chama, FichaXp, Icone } from './pecas/Icone';
import type { NomeIcone } from './pecas/Icone';
import { Folha } from './pecas/Folha';
import { TarjaFonte } from './pecas/TarjaFonte';
import { fmtInteiro } from './pecas/formato';
import { useTema } from '../../servicos/tema';
import { FabTioLeo } from './TioLeo/FabTioLeo';
import { sairDaVisualizacao } from './SairDaVisualizacao';

// O casco da área do aluno.
//
// A barra de navegação tem QUATRO destinos, e a lista sai do que o aluno vem
// fazer, não do modelo de dados (docs/24 §7.1):
//
//   Hoje     o que eu faço agora
//   Estudar  o que eu preciso treinar
//   Provas   como eu fui
//   Jornada  estou evoluindo
//
// O Banco deixou de ser aba e virou o MOTOR de Estudar — "banco de questões" é
// vocabulário interno, não do aluno.
//
// ⚠️ `/treino/:origem` e `/questao/:id` NÃO estão aqui. São rotas de topo, em
// tela cheia, sem barra inferior e sem o Tio Léo — quem as monta é o `App.tsx`.

//
// ⚠️ Cada destino diz a CAPACIDADE de que depende (`dominio/capacidades.ts`,
// docs/47 §9), e o casco é UM para as duas populações: o aluno SAS vê Estudar
// e Aulas, sem coluna lateral e sem Tio Léo, porque o catálogo diz isso — não
// porque existe um casco dele. Ligar uma aba para o SAS é mexer no catálogo.
//
// Aulas é a única aba que vai no sentido contrário: existe SÓ para o SAS, que
// tem aula ao vivo no Canvas (docs/47 §12). Fica depois de Estudar, e não na
// frente, para a tela de entrada do aluno SAS continuar sendo a de antes.
// Notas (docs/47 §13) também é só do SAS, e vem depois de Aulas.

const DESTINOS: Array<{
  para: string;
  rotulo: string;
  icone: NomeIcone;
  fim: boolean;
  capacidade: Capacidade;
}> = [
  { para: '/', rotulo: 'Hoje', icone: 'casa', fim: true, capacidade: 'aluno.hoje' },
  { para: '/estudar', rotulo: 'Estudar', icone: 'livro', fim: false, capacidade: 'aluno.estudar' },
  { para: '/aulas', rotulo: 'Aulas', icone: 'aula', fim: false, capacidade: 'aluno.aulas' },
  { para: '/notas', rotulo: 'Notas', icone: 'folha', fim: false, capacidade: 'aluno.notas' },
  { para: '/provas', rotulo: 'Provas', icone: 'prancheta', fim: false, capacidade: 'aluno.provas' },
  { para: '/jornada', rotulo: 'Jornada', icone: 'bandeira', fim: false, capacidade: 'aluno.jornada' },
];

/** O que fica na coluna lateral e na barra de topo, e com que capacidade. */
function widgetsDaSessao() {
  return {
    sequencia: sessao.tem('aluno.provas') && fonteVisivel('sequencia'),
    proximoSimulado: sessao.tem('aluno.provas') && fonteVisivel('proximoSimulado'),
    xp: sessao.tem('aluno.jornada') && fonteVisivel('xp'),
    liga: sessao.tem('aluno.jornada') && fonteVisivel('liga'),
  };
}

// Sair desativa os avisos NESTE aparelho antes de encerrar (docs/45 §12,
// decisão 5: computador da escola é compartilhado). Fechar a aba não passa por
// aqui — e não deve: o aviso existe para quem está com o SAS fechado.
async function sair() {
  await desativarAoSair();
  sessao.encerrar();
  window.location.replace('/login');
}

export function CascoAluno() {
  // O aluno assina o stream da cantina mesmo sem ter direito a refeição: o
  // servidor não vaza nada por ele (o recorte é lá), e é justamente quem AINDA
  // não tem direito que precisa ver o card aparecer no instante em que a
  // coordenação o concede.
  // Sem a cantina (o aluno SAS, docs/47 §6.6), o stream nem abre: a rota dele é
  // do Ari de Sá, e um EventSource recusado reconecta para sempre.
  useEventosDaCantina('/me/cantina/eventos', sessao.tem('aluno.cantina'));
  // A reconciliação dos avisos a cada abertura (`/push/inscricoes/confirmar`):
  // mantém o `vista_em` do servidor e deixa a folha "Minha conta" já sabendo o
  // estado. Nunca cria inscrição — só o clique em "Ativar" cria. O aluno SAS
  // recebe `ativo: false` do servidor, e a seção some sozinha.
  //
  // Na visualização (docs/49) a reconciliação NÃO roda: este navegador é o da
  // coordenação, e confirmar a inscrição dele como sendo do aluno é exatamente
  // o que não pode acontecer. O servidor recusaria (é um POST), mas a tentativa
  // já seria o erro.
  const visualizacao = sessao.emVisualizacao();
  const avisos = useConfiguracaoDosAvisos({ habilitada: !visualizacao });
  useEsteAparelho(avisos.data);
  const nome = sessao.nome();
  const primeiro = nome.split(' ')[0] || nome;
  const [conta, setConta] = useState<'fechada' | 'menu'>('fechada');

  const widgets = widgetsDaSessao();
  const destinos = DESTINOS.filter((d) => sessao.tem(d.capacidade));
  // A tela de entrada é a Hoje; sem ela (o aluno SAS), o primeiro destino que a
  // sessão tem.
  const inicio = destinos[0]?.para ?? '/estudar';
  const { data: sequencia } = useSequencia(widgets.sequencia);
  const { data: xp } = useXp();

  return (
    <div className="alu-shell">
      {/* A barra de topo do celular tem TRÊS coisas, e é a lista literal do
          desenho (docs/24 §7): sequência, XP e avatar. A saudação NÃO mora
          aqui — quem cumprimenta é o `<h1>` da própria tela, e repetir o nome
          aqui gastava a primeira dobra, que é do herói. O selo à esquerda é só
          a âncora de marca, que no desktop é o topo do rail. */}
      <header className="alu-topo">
        <span className="alu-marca" role="img" aria-label="Colégio Ari de Sá" />

        <span className="alu-topo__indicadores">
          {widgets.sequencia && (
            <span className="alu-topo__indicador alu-topo__indicador--sequencia">
              <Chama tamanho={19} />
              {sequencia?.simulados ?? 0}
              <TarjaFonte chave="sequencia" ponto />
            </span>
          )}

          {widgets.xp && (
            <span className="alu-topo__indicador alu-topo__indicador--xp">
              <FichaXp tamanho={21} />
              {fmtInteiro(xp?.total ?? 0)}
              <TarjaFonte chave="xp" ponto />
            </span>
          )}
        </span>

        <button type="button" className="alu-topo__conta" onClick={() => setConta('menu')} aria-label="Minha conta">
          <Avatar tipo="aluno" proprio nome={nome} className="alu-avatar" tamanho={34} />
        </button>
      </header>

      <div className="alu-corpo">
        <nav className="alu-rail" aria-label="Seções">
          <div className="alu-rail__topo">
            <span className="alu-marca alu-marca--grande" role="img" aria-label="Colégio Ari de Sá" />
            <span className="alu-rail__marca-sub">Área do estudante</span>
          </div>

          <div className="alu-rail__nav">
            {destinos.map((d) => (
              <NavLink
                key={d.para}
                to={d.para}
                end={d.fim}
                className={({ isActive }) => `alu-rail__item${isActive ? ' is-ativo' : ''}`}
              >
                <Icone nome={d.icone} tamanho={20} />
                {d.rotulo}
              </NavLink>
            ))}
          </div>

          <div className="alu-rail__rodape">
            <Avatar tipo="aluno" proprio nome={nome} className="alu-avatar" tamanho={34} />
            <span className="alu-rail__nome">{primeiro || 'Aluno'}</span>
            <button
              type="button"
              className="alu-folha__botao-icone"
              onClick={() => setConta('menu')}
              aria-label="Minha conta"
            >
              <Icone nome="engrenagem" tamanho={18} />
            </button>
          </div>
        </nav>

        <main className="alu-centro">
          <Routes>
            {/* Cada grupo de rotas existe só com a capacidade dele: quem não tem a
                aba e digita o endereço cai na tela de entrada, e não numa tela que
                monta para dar 403 (docs/38 §1.1). */}
            {sessao.tem('aluno.hoje') ? (
              <Route path="/" element={<Hoje nome={primeiro} />} />
            ) : (
              <Route path="/" element={<Navigate to={inicio} replace />} />
            )}
            <Route path="/estudar" element={<Estudar />} />
            <Route path="/estudar/estatisticas" element={<EstudarEstatisticas />} />
            <Route path="/estudar/horario" element={<EstudarHorario />} />
            {/* O banco do aluno é só do Ari de Sá desde 11/12 (docs/47 §5.1). */}
            {sessao.tem('aluno.banco') && (
              <>
                <Route path="/estudar/banco" element={<EstudarBanco />} />
                <Route path="/estudar/progresso" element={<EstudarProgresso />} />
                <Route path="/estudar/listas" element={<EstudarListas />} />
                <Route path="/estudar/listas/:id" element={<EstudarLista />} />
              </>
            )}
            {/* A antiga "O que mais cai" rodava em mock e mostrava "você acerta
                X%" — a métrica que o desenho de 02/09 tirou de Estatísticas. A
                tela saiu; o caminho fica, porque pode estar em link salvo. */}
            <Route
              path="/estudar/assuntos"
              element={<Navigate to="/estudar/estatisticas" replace />}
            />
            {sessao.tem('aluno.provas') && (
              <>
                <Route path="/provas" element={<Provas />} />
                <Route path="/provas/:id" element={<ProvaFicha />} />
                <Route path="/provas/:id/extrato" element={<ExtratoXpTela />} />
                {/* Os caminhos antigos do casco do aluno seguem valendo: estão em
                    link salvo e no e-mail de lembrete da Sprint 1. */}
                <Route path="/simulados" element={<Navigate to="/provas" replace />} />
                <Route path="/simulados/:id" element={<RedirecionaSimulado />} />
              </>
            )}
            {sessao.tem('aluno.aulas') && <Route path="/aulas" element={<Aulas />} />}
            {sessao.tem('aluno.notas') && <Route path="/notas" element={<Notas />} />}
            {sessao.tem('aluno.jornada') && (
              <>
                <Route path="/jornada" element={<Jornada />} />
                <Route path="/liga" element={<LigaTela />} />
              </>
            )}
            {/* Dentro do casco, e NÃO na barra de quatro destinos: um garfo ao
                lado de "Jornada" diria que comer e estudar pesam igual no
                produto (docs/38 §4). Chega-se aqui pelo card em Hoje. */}
            {sessao.tem('aluno.cantina') && (
              <>
                <Route path="/cantina" element={<CantinaDoAluno />} />
                {/* O código da retirada presencial (docs/40 §6). Fica DENTRO do
                    casco, e não em tela cheia como o treino: quem está na fila da
                    cantina precisa da barra de volta a um toque, e o QR não pede a
                    atenção exclusiva que uma sessão de questões pede. */}
                <Route path="/cantina/retirada/:cardapioId" element={<RetiradaDoAluno />} />
              </>
            )}
            <Route path="/banco/*" element={<Navigate to="/estudar" replace />} />
            <Route path="*" element={<Navigate to={inicio} replace />} />
          </Routes>
        </main>

        {(widgets.sequencia || widgets.xp || widgets.proximoSimulado || widgets.liga) && (
          <ColunaLateral widgets={widgets} />
        )}
      </div>

      {/* Com um destino só, a barra não navega para lugar nenhum — e desenhada
          para quatro, deixava uma aba solitária num canto (docs/47 §5.3). Com
          dois (o aluno SAS desde a aba Aulas), as colunas se dividem entre eles:
          `.alu-barra` conta os itens, não assume quatro. */}
      {destinos.length > 1 && (
        <nav className="alu-barra" aria-label="Seções">
          {destinos.map((d) => (
            <NavLink
              key={d.para}
              to={d.para}
              end={d.fim}
              className={({ isActive }) => `alu-barra__item${isActive ? ' is-ativo' : ''}`}
            >
              {({ isActive }) => (
                <>
                  <Icone
                    nome={d.icone}
                    tamanho={22}
                    cor={isActive ? 'var(--alu-dado)' : 'currentColor'}
                  />
                  {d.rotulo}
                </>
              )}
            </NavLink>
          ))}
        </nav>
      )}

      {/* Fechado na visualização: a conversa de um menor com o assistente é
          dele, e o servidor recusa o chat a esse token (docs/49). Sem o botão,
          a tela não oferece o que não vai abrir. */}
      {sessao.tem('aluno.tio_leo') && !visualizacao && <TioLeoComLimite />}

      {conta === 'menu' && <FolhaDaConta visualizacao={visualizacao} onFechar={() => setConta('fechada')} />}
    </div>
  );
}

/**
 * O Tio Léo isolado: um erro de render dentro dele — um cartão, a conversa, a
 * folha — derrubava a área do aluno INTEIRA, e com ela a tela que o aluno
 * estava usando. A coordenação já isola o chat do mesmo jeito (`ChatComLimite`,
 * AppCoordenacao.tsx); cada cartão tem ainda o próprio limite
 * (`ArtefatoAluno.tsx`), e este é o último.
 *
 * O que fica no lugar é o mesmo botão flutuante, e tocá-lo REINICIA o Tio Léo:
 * trocar a `key` remonta o limite e tudo o que está dentro, sem recarregar a
 * página — e sem tirar o aluno da tela em que ele está.
 */
function TioLeoComLimite() {
  const [tentativa, setTentativa] = useState(0);

  return (
    <LimiteDeErro
      key={tentativa}
      fallback={() => (
        <button
          type="button"
          className="alu-fab"
          title="O Tio Léo travou. Toque para reiniciar."
          onClick={() => setTentativa((n) => n + 1)}
        >
          <Icone nome="faisca" tamanho={26} />
          <span className="alu-so-leitor">O Tio Léo travou — toque para reiniciar</span>
        </button>
      )}
    >
      <FabTioLeo />
    </LimiteDeErro>
  );
}

/** `/simulados/:id` do casco antigo agora é `/provas/:id`. */
function RedirecionaSimulado() {
  const id = window.location.pathname.split('/').pop();
  return <Navigate to={`/provas/${id}`} replace />;
}

/**
 * A coluna direita do desktop: sequência, XP, contagem regressiva e liga.
 *
 * Some no celular por CSS, e não por JavaScript: os mesmos números já estão no
 * topo e nos blocos da Hoje, e montar dois componentes para escolher um em
 * runtime custaria uma consulta a mais sem nada em troca.
 */
function ColunaLateral({ widgets }: { widgets: ReturnType<typeof widgetsDaSessao> }) {
  // Cada widget só consulta o que vai mostrar: a sequência e o próximo simulado
  // são rotas do Ari de Sá, e o aluno SAS levaria 403 de graça (docs/47 §5.3).
  const { data: sequencia } = useSequencia(widgets.sequencia);
  const { data: xp } = useXp();
  const { data: proximo } = useProximoSimulado(widgets.proximoSimulado);
  const { data: liga } = useLiga();

  return (
    <aside className="alu-lateral" aria-label="Seu progresso">
      {widgets.sequencia && (
        <div className="alu-widget">
          <TarjaFonte chave="sequencia" />
          <div className="alu-widget__linha">
            <Chama tamanho={30} />
            <span className="alu-magnitude alu-widget__numero">{sequencia?.simulados ?? 0}</span>
          </div>
          <span className="alu-widget__rotulo alu-widget__rotulo--sequencia">Sequência</span>
          {sequencia && <Corrente elos={sequencia.corrente} tamanho={22} />}
          <p className="alu-widget__sub">simulados sem faltar</p>
        </div>
      )}

      {widgets.xp && (
        <div className="alu-widget">
          <TarjaFonte chave="xp" />
          <div className="alu-widget__linha">
            <FichaXp tamanho={30} />
            <span className="alu-magnitude alu-widget__numero">{fmtInteiro(xp?.total ?? 0)}</span>
          </div>
          <span className="alu-widget__rotulo alu-widget__rotulo--xp">XP</span>
          {xp && <p className="alu-widget__sub">+{fmtInteiro(xp.ciclo)} neste ciclo</p>}
        </div>
      )}

      {/* Mesma regra do bloco da Hoje: sem simulado marcado, o widget SOME
          (docs/36 §1.2). A coluna já sabe encolher — a Liga logo abaixo usa o
          mesmo `&&` desde sempre. */}
      {widgets.proximoSimulado && proximo && (
        <div className="alu-widget">
          <TarjaFonte chave="proximoSimulado" />
          <span className="alu-olho">Próximo simulado</span>
          <ContagemRegressiva proximo={proximo} compacta />
        </div>
      )}

      {widgets.liga && liga && (
        <div className="alu-widget">
          <TarjaFonte chave="liga" />
          <span className="alu-olho">{liga.nome}</span>
          <p className="alu-widget__sub">
            {liga.posicoes.find((p) => p.euMesmo)?.posicao ?? '—'}º de {liga.participantes}
          </p>
          <NavLink className="alu-tecla alu-tecla--valor alu-tecla--pequena" to="/liga">
            Ver
          </NavLink>
        </div>
      )}
    </aside>
  );
}

// ─── Conta ───────────────────────────────────────────────────────────────

function FolhaDaConta({ visualizacao, onFechar }: { visualizacao: boolean; onFechar: () => void }) {
  const { tema, trocar } = useTema();

  // "meio" e não mais "espiada" (34dvh) desde a seção de avisos (docs/45 §6.3):
  // com tema + avisos, o "Sair da conta" ficava abaixo da dobra a 390px — a
  // folha rolava, mas a saída deixava de estar à vista.
  return (
    <Folha aberta titulo="Minha conta" altura="meio" onFechar={onFechar}>
      {/* DOIS temas, e só dois (docs/24 §7.2).

          `<fieldset>` com rádios de VERDADE, e não dois botões com
          `role="radio"`: o rádio nativo já traz a navegação por seta, o
          anúncio "1 de 2" e o agrupamento pelo `<legend>`, que a versão com
          ARIA teria de reimplementar à mão — e implementar mal. O input fica
          escondido só visualmente; quem desenha o segmento é o `<label>`. */}
      <fieldset className="alu-conta__campo alu-tema-campo">
        <legend className="alu-conta__rotulo">Tema</legend>
        <div className="alu-tema">
          {(
            [
              { valor: 'dia', rotulo: 'Dia', icone: 'sol' },
              { valor: 'noite', rotulo: 'Noite', icone: 'lua' },
            ] as const
          ).map((op) => (
            <label
              key={op.valor}
              className={`alu-tema__opcao${tema === op.valor ? ' is-ativa' : ''}`}
            >
              <input
                className="alu-so-leitor"
                type="radio"
                name="alu-tema"
                value={op.valor}
                checked={tema === op.valor}
                onChange={() => trocar(op.valor)}
              />
              <Icone nome={op.icone} tamanho={18} />
              {op.rotulo}
            </label>
          ))}
        </div>
      </fieldset>

      {/* Some sozinha quando o servidor não tem chave VAPID (docs/45 §6.3). Na
          visualização, some sempre: o aparelho é o da coordenação. */}
      {!visualizacao && <AvisosNoAparelho casco="aluno" />}

      {/* Não há "Trocar senha" aqui desde 04/09 (docs/35 §11.5): o aluno entra
          só pelo Canvas, e `POST /me/senha` saiu junto. A folha continuava
          aceitando os três campos e respondia "Senha atual incorreta" para
          todo aluno que nunca teve hash — e, para os poucos com hash antigo,
          era pior: dizia "Senha alterada." e gravava uma credencial que não
          autentica em lugar nenhum. A senha que dá acesso é a do Canvas, e o SAS
          não a lê nem a escreve. */}
      {/* Na visualização, "Sair da conta" seria sair da conta da COORDENAÇÃO e
          ainda desligar os avisos deste aparelho, que são dela. A saída aqui é
          a do botão do canto, a mesma. */}
      {visualizacao ? (
        <button type="button" className="alu-conta__linha" onClick={sairDaVisualizacao}>
          <Icone nome="sair" tamanho={18} />
          Sair da visualização
        </button>
      ) : (
        <button type="button" className="alu-conta__linha" onClick={sair}>
          <Icone nome="sair" tamanho={18} />
          Sair da conta
        </button>
      )}
    </Folha>
  );
}
