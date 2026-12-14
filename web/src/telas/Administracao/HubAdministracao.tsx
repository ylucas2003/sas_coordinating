import { useMemo } from 'react';

import { CartaoDeCampo, EloQuieto, GrupoDeCampos } from '../../componentes/ui/Campo';
import { ILUSTRACOES_DA_ADMINISTRACAO as ILUSTRACAO } from '../../dados/ilustracoes';
import {
  useAlunos, useAuditoria, useConexoesDeIa, useCoordenadores, useDisponibilidadeDoMcp,
  usePainelGravacoes, useSimuladosProduzidos,
} from '../../hooks/consultas';
import { useCandidatos } from '../../hooks/captacao';
import { useCalendarioNaCoordenacao } from '../../hooks/cantina';
import { isoDoDia } from '../../dominio/cantina';
import { useParametroDeImportancia } from '../../hooks/banco';
import * as sessao from '../../servicos/sessao';
import { resumoAndamento, situacaoDe } from '../../dominio/gravacoes';
import { resumoDasConexoes, vazioDasConexoes } from '../../dominio/conexoesDeIa';
import { resumoDoAcervo } from '../../dominio/simuladosProduzidos';
import { CartaoEntrarComoAluno } from '../EntrarComoAluno/EntrarComoAluno';

// ADMINISTRAÇÃO — os bastidores, em quatro grupos.
//
// Era QUATRO ABAS de ferramentas sem relação nenhuma entre si: contas,
// auditoria, integrações e calibração empilhadas num seletor, que é
// literalmente o desenho que a aba Estudar do aluno substituiu por cards. Foi
// a primeira tela a migrar porque é o caso mais limpo do brief — e porque é
// ela que ensina o padrão ao resto do código.
//
// ── Os grupos (14/12/2026) ────────────────────────────────────────────────
// Os quatro campos viraram onze numa grade só, e a grade virou lista de
// compras: ninguém achava nada de longe. Agora são quatro fileiras com nome —
//
//   PESSOAS     quem entra e com que olhos: contas, cadastro no Canvas, ver
//               como aluno
//   ROTINA      o que precisa funcionar todo dia: cantina, aulas gravadas e o
//               programa do estúdio que as grava
//   SEGURANÇA   quem lê e quem mexeu: conexões de IA e auditoria
//   DECISÕES    o que se escolhe: o peso da prova antiga, que simulado aplicar
//               e quem convidar
//
// — e cada card ganhou uma ilustração (no S3: `dados/ilustracoes.ts`; três cores
// e um arquivo para os dois temas, o porquê está na prop `imagem` do card).
//
// ── A regra de nome, para o próximo card não bagunçar de novo ──────────────
//   OLHO    o nome da área como se fala no corredor, e ÚNICO no hub. Eram dois
//           "Canvas" (o cadastro e as gravações) e um "Contas" igual ao da
//           cantina.
//   TÍTULO  PERGUNTA quando o card vigia alguma coisa (tem dado vivo, C2);
//           VERBO no infinitivo quando é ferramenta (subtítulo fixo). A
//           pergunta diz "olhe aqui", o verbo diz "vá fazer" — e a diferença
//           fica visível de longe.
//
// A divisão é por PERGUNTA (C1), e a pergunta tem de ser a que a tela de
// destino RESPONDE. "O Canvas está de pé?" não era: a tela de Integrações é
// Canvas → YouTube, as gravações das aulas, e quem tinha problema com nota
// vinda do Canvas clicava ali e não achava nada. Virou "As aulas chegaram ao
// YouTube?".
//
// ⚠️ O subtítulo das aulas gravadas é o que mais justifica a regra C2: hoje, para
// descobrir que uma aula travou, é preciso ENTRAR na aba. Com o dado vivo no
// card, a falha aparece na tela de entrada — que é onde uma falha precisa
// aparecer.
//
// ⚠️ O quinto campo é a CANTINA, e o subtítulo dele é o exemplo mais literal
// da C2: a falha que importa — "o cardápio de amanhã ainda não foi lançado", às
// 18h de hoje — aparece na tela de ENTRADA, que é onde uma falha precisa
// aparecer. Sem isso, para descobrir que a cantina esqueceu o dia seguinte
// seria preciso entrar, escolher o mês e procurar (docs/38 §6).
//
// ⚠️ E ele aponta para o HUB da cantina (`/cantina`), não para uma das telas de
// lá. É este card que impede o hub de ficar órfão — o que já aconteceu uma vez
// nesta parte do produto, quando o card passou a apontar direto para o
// calendário e a tela de contas só era alcançável digitando a URL (f96e961).
// O caminho existe nos dois sentidos: o chevron do hub volta para cá.
//
// ⚠️ A rota `/administracao` era a tela de Contas e passa a ser este hub;
// Contas mudou para `/administracao/contas`. Quem tiver o link antigo salvo
// cai aqui, a um clique de distância, em vez de num 404.

/** Dias sem entrar a partir dos quais a conta merece ser mencionada. */
const DIAS_PARA_MENCIONAR = 30;

function diasDesde(iso: string | null): number | null {
  if (!iso) return null;
  const quando = new Date(iso).getTime();
  if (Number.isNaN(quando)) return null;
  return Math.floor((Date.now() - quando) / 86_400_000);
}

// Os quatro resumos são HOOKS, e por isso levam o prefixo `use` em vez do
// `usar` que a convenção de português pediria: `use` é contrato do React — é
// o que o linter e o compilador usam para saber que a regra dos hooks se
// aplica —, não preferência de idioma. O mesmo já vale para `useTituloDaTela`
// e `useTema`.

/**
 * "cardápio de amanhã não lançado · 87 alunos com direito"
 *
 * A ordem das duas metades não é estética: a PENDÊNCIA vem primeiro quando
 * existe, porque é a única coisa aqui sobre a qual alguém age hoje. Quando não
 * há pendência, o card relata o estado e fica quieto — é o que separa um hub
 * de um menu.
 */
function useResumoDaCantina() {
  // ⚠️ `useAlunos()`, e **não** `useDireitos()`. Os dois sabem quantos alunos
  // têm direito; só um deles traz junto a RESTRIÇÃO ALIMENTAR de cada um, que
  // é dado de saúde de menor (docs/38 §2.6). Puxar o painel de direitos para
  // ter uma contagem carregaria o dado mais sensível do produto numa tela que
  // não o mostra — e ele passaria a viajar em toda visita à Administração.
  const { data: alunos, isLoading: carregandoAlunos, isError: erroAlunos } = useAlunos();
  // Só amanhã, e não o mês: a pergunta do card é sobre o próximo dia letivo.
  const amanha = useMemo(() => {
    const d = new Date();
    d.setDate(d.getDate() + 1);
    return isoDoDia(d);
  }, []);
  const { data: dias, isLoading: carregandoDias, isError: erroDias } = useCalendarioNaCoordenacao(amanha, amanha);

  const comDireito = useMemo(() => {
    // `Aluno.direitos` é opcional, e "não veio" não é "ninguém tem": sem o
    // campo em nenhuma linha, a metade do direito simplesmente não aparece.
    if (!alunos?.some((a) => a.direitos != null)) return null;
    return alunos.filter((a) => a.ativo && a.direitos?.length).length;
  }, [alunos]);

  const texto = useMemo(() => {
    if (!comDireito && !dias) return null;
    const partes: string[] = [];
    // "Publicado" é aberto OU fechado: os dois são cardápio que existe para o
    // aluno. Rascunho não conta — ele não aparece para ninguém.
    const publicados = (dias ?? []).filter(
      (d) => d.estado === 'aberto' || d.estado === 'fechado' || d.estado === 'sem-refeicao',
    ).length;
    if (dias && publicados === 0) partes.push('cardápio de amanhã não lançado');
    if (comDireito) partes.push(`${comDireito} ${comDireito === 1 ? 'aluno' : 'alunos'} com direito`);
    return partes.length ? partes.join(' · ') : null;
  }, [comDireito, dias]);

  // Falha de consulta NÃO vira "0": um número errado é pior que nenhum.
  return {
    texto: erroAlunos || erroDias ? null : texto,
    carregando: carregandoAlunos || carregandoDias,
  };
}

/** "3 coordenadores · 1 sem entrar há 40 dias" */
function useResumoDeContas() {
  const { data: coordenadores, isLoading, isError } = useCoordenadores();
  const texto = useMemo(() => {
    if (!coordenadores) return null;
    const ativos = coordenadores.filter((c) => c.ativo);
    if (ativos.length === 0) return null;
    const partes = [`${ativos.length} ${ativos.length === 1 ? 'conta ativa' : 'contas ativas'}`];
    // Nunca ter entrado e ter parado de entrar são coisas diferentes, e as duas
    // interessam — mas a segunda é a que costuma indicar conta esquecida.
    const parados = ativos.filter((c) => {
      const d = diasDesde(c.ultimo_login_em);
      return d != null && d >= DIAS_PARA_MENCIONAR;
    });
    const nunca = ativos.filter((c) => !c.ultimo_login_em);
    if (parados.length) {
      const pior = Math.max(...parados.map((c) => diasDesde(c.ultimo_login_em) ?? 0));
      partes.push(`${parados.length} sem entrar há ${pior} dias`);
    } else if (nunca.length) {
      partes.push(`${nunca.length} ${nunca.length === 1 ? 'nunca entrou' : 'nunca entraram'}`);
    }
    return partes.join(' · ');
  }, [coordenadores]);
  // Falha de consulta NÃO vira "0 contas": um número errado é pior que nenhum.
  return { texto: isError ? null : texto, carregando: isLoading };
}

/** "34 eventos hoje · 2 alterações de nota" */
function useResumoDeAuditoria() {
  // Meia-noite local: o calendário escolar é em data local, não em instante UTC.
  const desde = useMemo(() => {
    const d = new Date();
    d.setHours(0, 0, 0, 0);
    return d.toISOString();
  }, []);
  const { data, isLoading, isError } = useAuditoria({ desde, limite: 200 });
  const texto = useMemo(() => {
    if (!data) return null;
    const eventos = data.eventos ?? [];
    if (eventos.length === 0) return null;
    const notas = eventos.filter((e) => e.canal === 'nota').length;
    const partes = [`${eventos.length} ${eventos.length === 1 ? 'evento hoje' : 'eventos hoje'}`];
    if (notas) partes.push(`${notas} ${notas === 1 ? 'alteração de nota' : 'alterações de nota'}`);
    return partes.join(' · ');
  }, [data]);
  return { texto: isError ? null : texto, carregando: isLoading };
}

/** "2 aulas com erro" · o erro vem antes do andamento. */
function useResumoDeIntegracoes() {
  const { data, isLoading, isError } = usePainelGravacoes();
  const texto = useMemo(() => {
    if (!data) return null;
    const aulas = data.aulas ?? [];
    if (aulas.length === 0) return null;
    const comErro = aulas.filter((a) => situacaoDe(a) === 'erro').length;
    // O erro antes do andamento, pelo mesmo motivo da tela de Integrações: uma
    // aula travada é o que a coordenação precisa ver do corredor, mesmo com a
    // fila andando.
    if (comErro) return `${comErro} ${comErro === 1 ? 'aula com erro' : 'aulas com erro'}`;
    const andamento = resumoAndamento(aulas);
    if (andamento) return andamento;
    const publicadas = aulas.filter((a) => situacaoDe(a) === 'publicado').length;
    return `${publicadas} ${publicadas === 1 ? 'aula no canal' : 'aulas no canal'}`;
  }, [data]);
  return { texto: isError ? null : texto, carregando: isLoading };
}

/** "meia-vida 1,5 ano · reordena o que o aluno vê" */
function useResumoDeCalibracao() {
  const { data, isLoading, isError } = useParametroDeImportancia();
  const texto = useMemo(() => {
    if (!data) return null;
    const anos = data.meiaVidaAnos;
    const rotulo = `${anos.toFixed(1).replace('.', ',')} ${anos === 1 ? 'ano' : 'anos'}`;
    return `meia-vida ${rotulo} · reordena o que o aluno vê`;
  }, [data]);
  return { texto: isError ? null : texto, carregando: isLoading };
}

/**
 * "26.521 candidatos · 178 com 4+ conquistas"
 *
 * Duas chamadas de `por_pagina: 1`: o número vem do `count="exact"` do
 * PostgREST, um HEAD barato — nenhuma delas baixa candidato nenhum
 * (`routes/captacao.py::listar_candidatos`). O segundo número só aparece
 * quando existe: "0 com 4+ conquistas" ainda não fez sentido no primeiro dia
 * de uma fonte nova.
 */
function useResumoDeCaptacao() {
  const { data: todos, isLoading: carregandoTodos, isError: erroTodos } =
    useCandidatos({ por_pagina: 1 });
  const { data: fortes, isLoading: carregandoFortes, isError: erroFortes } =
    useCandidatos({ conquistas_min: 4, por_pagina: 1 });
  const texto = useMemo(() => {
    if (!todos) return null;
    const partes = [`${todos.total.toLocaleString('pt-BR')} candidatos`];
    if (fortes && fortes.total > 0) partes.push(`${fortes.total.toLocaleString('pt-BR')} com 4+ conquistas`);
    return partes.join(' · ');
  }, [todos, fortes]);
  return {
    texto: erroTodos || erroFortes ? null : texto,
    carregando: carregandoTodos || carregandoFortes,
  };
}

/**
 * "2 ativas · última usada hoje" — e "servidor desligado" na frente, quando
 * for o caso (docs/43 §5.3).
 *
 * A frase é de `dominio/conexoesDeIa.ts::resumoDasConexoes`, com teste. Aqui só
 * se decide o que entra nela: `habilitado` nulo é "não sei" (a disponibilidade
 * falhou ou não chegou), e aí o card não afirma que o servidor está desligado.
 *
 * Espera as DUAS consultas no esqueleto: "servidor desligado" chega por outra
 * consulta, e uma frase que ganha o prefixo meio segundo depois de aparecer
 * faz o card pular. Sem `useMemo`: a conta é de dezenas de linhas, e "hoje"
 * depende da hora em que se olha.
 */
function useResumoDeConexoesDeIa() {
  const conexoes = useConexoesDeIa();
  const disponibilidade = useDisponibilidadeDoMcp();
  const habilitado = disponibilidade.data?.habilitado ?? null;
  return {
    // Falha de consulta NÃO vira "nenhuma conectada" — ver `vazioDasConexoes`.
    texto: conexoes.isError ? null : resumoDasConexoes(conexoes.data, habilitado, new Date()),
    carregando: conexoes.isLoading || disponibilidade.isLoading,
    falhou: conexoes.isError,
  };
}

/**
 * "13 simulados · 5 de Matemática, 8 de Física" (docs/51).
 *
 * A mesma consulta da tela de destino, e não uma contagem à parte: são treze
 * linhas, e o cache do React Query faz a tela abrir já preenchida depois do
 * clique no card.
 */
function useResumoDosSimuladosProduzidos() {
  const { data, isLoading, isError } = useSimuladosProduzidos();
  // Falha de consulta NÃO vira "nenhum simulado": um número errado é pior que nenhum.
  return { texto: isError ? null : resumoDoAcervo(data?.simulados), carregando: isLoading };
}

export function HubAdministracao() {
  const cantina = useResumoDaCantina();
  const contas = useResumoDeContas();
  const auditoria = useResumoDeAuditoria();
  const integracoes = useResumoDeIntegracoes();
  const calibracao = useResumoDeCalibracao();
  const simuladosProduzidos = useResumoDosSimuladosProduzidos();
  const captacao = useResumoDeCaptacao();
  const conexoesDeIa = useResumoDeConexoesDeIa();

  return (
    <div className="tela">
      <div className="tela-cabecalho">
        <div>
          <h1 className="tela-titulo">Administração</h1>
          <p className="tela-subtitulo">
            Os bastidores: pessoas, rotina, segurança e decisões.
          </p>
        </div>
      </div>

      <div className="campo-grupos">
        <GrupoDeCampos titulo="Pessoas">
          {/* "Contas da coordenação", e não só "Contas": a cantina também tem
              contas (a porta de administrador do hub dela), e dois olhos iguais
              no mesmo hub mandam a pessoa para a tela errada. */}
          <CartaoDeCampo
            olho="Contas da coordenação"
            titulo="Quem tem acesso?"
            para="/administracao/contas"
            imagem={ILUSTRACAO.contas}
            carregando={contas.carregando}
            subtitulo={contas.texto}
            vazio="Nenhuma conta de coordenação cadastrada ainda."
          />

          {/* CADASTRO NO CANVAS (docs/46) — criar a conta do ALUNO no Canvas e
              matricular nos cursos da série. Logo depois de "Quem tem acesso?"
              porque é a outra metade da mesma pergunta: lá, quem entra no SAS;
              aqui, quem existe no Canvas. Só administrador vê, como o Estúdio,
              e a tela se guarda sozinha. Subtítulo fixo de propósito — e por
              isso o título é VERBO, não pergunta: o dado vivo dele (os lotes
              enviados) custaria duas chamadas ao Canvas a cada visita ao hub.
              O título não repete "no Canvas" porque o olho já diz: os dois
              juntos davam três linhas e uma fileira mais alta que as outras. */}
          {sessao.ehAdministrador() && (
            <CartaoDeCampo
              olho="Cadastro no Canvas"
              titulo="Cadastrar alunos"
              para="/administracao/cadastro-canvas"
              imagem={ILUSTRACAO.cadastroCanvas}
              subtitulo="Um por vez ou por planilha · conta e matrícula nos cursos da série"
              vazio=""
            />
          )}

          {/* ENTRAR COMO UM ALUNO (docs/49) — a plataforma do jeito que um aluno
              a vê, só leitura. De TODA a coordenação: é ferramenta de
              conferência, e cada entrada vai para a auditoria. O card é o mesmo
              do hub da coordenação SAS, e a ilustração vem com ele. */}
          <CartaoEntrarComoAluno />
        </GrupoDeCampos>

        <GrupoDeCampos titulo="Rotina">
          {/* Vai para o HUB da cantina, e não direto para o calendário: de lá
              saem as três portas (cardápios, direitos e — só para administrador —
              as contas). Apontar para uma delas foi o que deixou as outras duas
              alcançáveis só pela URL, e é o motivo de o hub existir. */}
          <CartaoDeCampo
            olho="Cantina"
            titulo="A cantina está em dia?"
            para="/cantina"
            imagem={ILUSTRACAO.cantina}
            carregando={cantina.carregando}
            subtitulo={cantina.texto}
            vazio="Nenhuma cantina cadastrada ainda."
          />

          {/* Era "Integrações · O Canvas está de pé?", e a tela não responde
              isso: ela é Canvas → YouTube, as gravações das aulas. O olho também
              deixou de ser "Integrações", que é palavra de quem programa. */}
          <CartaoDeCampo
            olho="Aulas gravadas"
            titulo="As aulas chegaram ao YouTube?"
            para="/integracoes"
            imagem={ILUSTRACAO.aulasGravadas}
            carregando={integracoes.carregando}
            subtitulo={integracoes.texto}
            vazio="Nenhuma aula sincronizada ainda."
          />

          {/* ESTÚDIO — a Troca de Telas Automática, o AutoSwift OBS (repositório
              `obs`), que troca a cena do OBS conforme o professor se move na
              sala. Mora ao lado das aulas gravadas porque é o programa que as
              grava. O card leva a uma tela com o DOWNLOAD e o TUTORIAL
              (`TrocaDeTelas.tsx`), e não direto ao arquivo: sem o passo a passo,
              o erro mais comum do programa ("Failed to load Python DLL", de quem
              roda de dentro do zip) é o primeiro que a pessoa vê. Só
              administrador vê o card, e a tela se guarda sozinha. */}
          {sessao.ehAdministrador() && (
            <CartaoDeCampo
              olho="Estúdio"
              titulo="Baixar a troca de telas"
              para="/administracao/troca-de-telas"
              imagem={ILUSTRACAO.estudio}
              subtitulo="Programa para Windows · download e passo a passo"
              vazio=""
            />
          )}
        </GrupoDeCampos>

        <GrupoDeCampos titulo="Segurança">
          {/* CONEXÕES DE IA — o MCP da coordenação (docs/43 §5.3). Ao lado da
              auditoria porque as duas respondem a mesma desconfiança: que IA lê
              o SAS, em nome de quem; e quem mexeu no quê. O card é de TODA a
              coordenação — cada um vê e revoga as conexões em nome dele, e o
              administrador vê todas; quem pode criar, a tela de destino diz. */}
          <CartaoDeCampo
            olho="Conexões de IA"
            titulo="Que IA lê o SAS?"
            para="/administracao/conexoes-de-ia"
            imagem={ILUSTRACAO.conexoesDeIa}
            carregando={conexoesDeIa.carregando}
            subtitulo={conexoesDeIa.texto}
            vazio={vazioDasConexoes(conexoesDeIa.falhou, sessao.ehAdministrador())}
          />

          {/* "Quem mexeu em quê?", e não "O que aconteceu": a auditoria responde
              AUTORIA, e "o que aconteceu" serviria de título a qualquer card. */}
          <CartaoDeCampo
            olho="Auditoria"
            titulo="Quem mexeu em quê?"
            para="/auditoria"
            imagem={ILUSTRACAO.auditoria}
            carregando={auditoria.carregando}
            subtitulo={auditoria.texto}
            vazio="Nenhum evento hoje. O registro guarda tudo desde o começo."
          />
        </GrupoDeCampos>

        <GrupoDeCampos titulo="Decisões">
          {/* "Quanto vale a prova antiga?" é exatamente o que a meia-vida regula
              — e o card e a tela diziam coisas diferentes ("Quanto vale cada
              assunto" × "Quanto o passado ainda conta"). O olho diz que é do
              BANCO, porque reordena o que o aluno vê lá. */}
          <CartaoDeCampo
            olho="Calibração do banco"
            titulo="Quanto vale a prova antiga?"
            para="/calibracao"
            imagem={ILUSTRACAO.calibracao}
            carregando={calibracao.carregando}
            subtitulo={calibracao.texto}
            vazio="O índice de importância ainda não foi ajustado."
          />

          {/* SIMULADOS PRODUZIDOS (docs/51) — as provas que a coordenação montou
              e aprovou, prontas para aplicar. Logo depois da Calibração porque as
              duas são sobre o CONTEÚDO, e não sobre gente ou sistema; e em
              Decisões porque é daqui que a coordenação escolhe o que aplicar,
              pelos tópicos. De toda a coordenação do Ari: é leitura. */}
          <CartaoDeCampo
            olho="Simulados"
            titulo="Que simulados já temos prontos?"
            para="/administracao/simulados-produzidos"
            imagem={ILUSTRACAO.simulados}
            carregando={simuladosProduzidos.carregando}
            subtitulo={simuladosProduzidos.texto}
            vazio="Nenhum simulado produzido carregado ainda."
          />

          {/* CAPTAÇÃO — gente de FORA do colégio, achada cruzando resultado
              público de olimpíada/vestibular (docs/41). Não é `/alunos`: quem
              aparece aqui nunca colocou os pés na escola. */}
          <CartaoDeCampo
            olho="Captação"
            titulo="Quem merece um convite?"
            para="/administracao/captacao"
            imagem={ILUSTRACAO.captacao}
            carregando={captacao.carregando}
            subtitulo={captacao.texto}
            vazio="Nenhum candidato externo cruzado ainda."
          />
        </GrupoDeCampos>
      </div>

      {/*
        C5 · O elo quieto. A importação por planilha foi aposentada em
        03/09/2026 (docs/32 §2.4), mas a rota continua existindo para explicar
        o que mudou. Ela é elo quieto e NUNCA um quinto card: oferecer o card
        seria oferecer um caminho de escrita que o produto não tem mais.

        `semContagem` porque aqui o elo leva a uma explicação, não a uma lista
        — não há o que contar, e a regra de sumir quando vazio não se aplica.
      */}
      <div className="campo-elos">
        <EloQuieto
          para="/importar"
          texto="Importação por planilha"
          contagem={null}
          semContagem
        />
        <span className="campo-elo-nota">aposentada — a rota explica o que mudou</span>
      </div>
    </div>
  );
}
