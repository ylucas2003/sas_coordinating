// Tipos do domínio do SAS.
//
// Espelham os schemas Pydantic em `api/app/schemas/domain.py` — quando um
// campo mudar lá, muda aqui. Substituem o bloco `@typedef` em JSDoc que vivia
// em `js/services/api.js`.
//
// Documentação dos campos: `docs/05-data-and-stats.md`.

// A refeição vem de `tipos/cantina.ts` em vez de ser redeclarada aqui: o aluno
// da coordenação carrega os DIREITOS dele (docs/39 · fase 4, decisão 4), e duas
// definições de 'almoco' | 'janta' divergiriam no dia em que aparecesse a
// terceira refeição.
import type { Refeicao } from './cantina';

import type { SerieDoBloco } from '../dominio/blocos';

export type Modalidade = 'presencial' | 'online';
export type Vestibular = 'ITA' | 'IME' | 'AFA' | 'EsPCEx' | 'EFOMM';
/** Apenas os 2 vestibulares no escopo do MVP. */
export type VestibularAlvo = 'ITA' | 'IME';
export type Perfil = 'ancora' | 'misterio' | 'regular';
export type Tendencia = 'subindo' | 'estavel' | 'caindo';
export type Zona = 'top' | 'cinzenta' | 'risco';
export type Severidade = 'vermelho' | 'ambar' | 'verde' | 'cinza';
export type TipoSimulado = 'fase_1' | 'fase_2';

export type CategoriaAlerta =
  | 'QUEDA_RENDIMENTO'
  | 'SUBIDA_ATIPICA'
  | 'PROVA_MAL_CALIBRADA'
  | 'MATERIA_EM_RISCO'
  | 'DIFERENCA_ENTRE_SEDES'
  | 'PANORAMA_CICLO'
  | 'ZONA_TRANSICAO';

/** Um bloco do rail: a série e o que o cabeçalho dele mostra (docs/44 §4). */
export interface BlocoDaCoordenacao {
  serie: SerieDoBloco;
  alunos: number;
  alertas: number;
}

export interface Sede {
  id: string;
  nome: string;
  modalidade: Modalidade;
}

export interface Turma {
  id: string;
  nome: string;
  sedeId: string;
  anoLetivo: number;
  /** O bloco da coordenação (docs/44 §3). Ausente = 3º: ver `dominio/blocos.ts::daSerie`. */
  serie?: SerieDoBloco;
}

export interface Materia {
  id: string;
  codigo: string;
  nome: string;
}

export interface MateriaResumo {
  codigo: string;
  nome: string;
}

/**
 * As três matérias que o grupo de média abre — e só elas (docs/19 §4.1): são
 * as que têm taxonomia de edital. Uma coluna de Português diria um número sem
 * dizer onde estudar, que é a pergunta que justifica abrir o grupo.
 *
 * Está aqui, e não em cada tela, porque a lista de alunos e a ficha têm de
 * abrir as MESMAS três — e porque a tela é obrigada a dizer quais cobre.
 */
export const MATERIAS_DO_DETALHAMENTO = ['matematica', 'fisica', 'quimica'] as const;
export type MateriaDetalhada = (typeof MATERIAS_DO_DETALHAMENTO)[number];

/**
 * Uma média e as três matérias em que ela abre.
 *
 * Espelha `api/app/routes/alunos.py::MediaDoGrupo` — e não `schemas/domain.py`,
 * porque as médias são da COORDENAÇÃO: o `Aluno` do schema é o contrato que o
 * chat, os lembretes e a área do aluno também constroem, sem estes campos.
 *
 * ⚠️ **`null` quer dizer NÃO SEI, e nunca vira 0 no desenho.** Zero é uma nota
 * que alguém tirou; a célula que imprime 0,0 para quem não fez prova nenhuma
 * manda o coordenador procurar um aluno que não existe. É o estado de chegada
 * de todo aluno novo, e a célula tem de degradar para o traço.
 */
export interface MediaDoGrupo {
  /**
   * Como a coluna se chama NESTA carga: `'2026'`, `'1º Ciclo · ITA'`. Vem do
   * servidor porque foi ele quem escolheu o ciclo — o primeiro e o último são
   * os mesmos para todo mundo, e só entre os que já aconteceram. `null` = nenhum
   * ciclo do ano começou ainda, e não há o que nomear.
   */
  referencia: string | null;
  /** Todas as matérias do recorte, inclusive as que não ganham coluna. */
  geral: number | null;
  matematica: number | null;
  fisica: number | null;
  quimica: number | null;
}

/**
 * Os três grupos de média da lista de varredura, na ordem em que ela os lê:
 * o ano inteiro, o primeiro ciclo e o último.
 *
 * O primeiro e o último ciclo são o MESMO para todas as linhas — usar "o último
 * ciclo de cada aluno" faria a ordenação comparar provas diferentes entre linhas
 * vizinhas, que é a mentira gráfica que a R6 existe para impedir.
 */
export interface MediasDoAluno {
  ano: MediaDoGrupo;
  primeiroCiclo: MediaDoGrupo;
  ultimoCiclo: MediaDoGrupo;
}

export interface Aluno {
  id: string;
  nome: string;
  /** O bloco da coordenação, o da turma ativa. Só a coordenação recebe. */
  serie?: SerieDoBloco;
  turmaId: string;
  sedeId: string;
  vestibularesAlvo: Vestibular[];
  ativo: boolean;
  /** E-mail do Canvas — valida o primeiro acesso. */
  email: string | null;
  perfil: Perfil;
  tendencia: Tendencia;
  zona: Zona;
  media: number | null;
  sparkline: number[];
  /** `foto_perfil_storage IS NOT NULL` — não expõe a key, só se existe. */
  temFoto: boolean;
  /**
   * As três médias, prontas do servidor (docs/39 · fase 4). A tela NÃO as
   * deriva: derivá-las custaria baixar as notas dos 900 a cada carregamento.
   *
   * Opcional porque nem todo `Aluno` vem de `GET /alunos` — `GET /alunos` e
   * `GET /alunos/:id` sempre mandam, e `undefined` aqui quer dizer "este aluno
   * não veio de lá", não "sem nota". Sem nota é a estrutura presente com
   * `null` em cada número.
   */
  medias?: MediasDoAluno;
  /**
   * O que este aluno tem direito de pedir na cantina — a coluna de almoço/janta
   * da lista. Vazio = nenhum direito, que é estado comum e não erro.
   *
   * ⚠️ **A restrição alimentar não vem por aqui, e não deve ser pedida junto.**
   * É dado de saúde de menor, a categoria mais sensível da LGPD, e a decisão de
   * produto é que ela vive na tela de direitos da cantina, com o texto sob
   * clique (docs/38 §2.6). Uma coluna a mais na lista de 900 seria exatamente o
   * vazamento que aquela decisão evitou.
   *
   * Opcional pelo mesmo motivo de `medias`: `undefined` = o aluno não veio das
   * rotas de coordenação. Lista vazia = veio, e não tem direito nenhum.
   */
  direitos?: Refeicao[];
}

export interface Ciclo {
  id: string;
  nome: string;
  /** O bloco da coordenação (docs/44 §3). */
  serie?: SerieDoBloco;
  /** O número do ciclo dentro do ano — `4` em "Ciclo 4 · ITA · 2026". */
  ordem: number;
  anoLetivo: number;
  vestibularAlvo: VestibularAlvo | null;
  periodoInicio: string;
  periodoFim: string;
  simuladoIds: string[];
  /**
   * `null` = o ciclo veio do Canvas e não há o que enviar. `divergente` = o
   * coordenador escolheu não criar o grupo lá, e o retry nunca reenvia
   * sozinho (docs/18 §2.5). A rota não devolvia isto até a Sprint 4, e por
   * isso nenhuma tela conseguia mostrar que o ciclo estava assim.
   */
  canvasEstado: EstadoCanvas | null;
  canvasErro: string | null;
}

export interface Simulado {
  id: string;
  /** O bloco da coordenação, herdado do ciclo (docs/44 §3). */
  serie?: SerieDoBloco;
  /** Nome original vindo do Canvas — preservado para debug e para a ficha. */
  nome: string;
  /** "P38", "P22". */
  rotuloCurto: string | null;
  tipo: TipoSimulado | null;
  /** `null` nas provas agregadas. */
  materia: MateriaResumo | null;
  dataAplicacao: string;
  cicloId: string;
  cicloOrdem: number | null;
  vestibularAlvo: VestibularAlvo | null;
  notaMaxima: number;
  anulado: boolean;
  /**
   * `false` = a prova saiu dos agregados porque o zero dela é prática de
   * lançamento, não desempenho (docs/32 §1.2). As notas individuais continuam
   * visíveis, com a ressalva.
   */
  notaConfiavel: boolean;
  motivoNotaNaoConfiavel: string | null;
  origem: 'canvas' | 'sas';
  /**
   * Sincronização SAS→Canvas (só relevante em `origem: 'sas'`). 'pendente' e
   * 'falhou' significam que o Assignment ainda não existe ou não reflete o
   * SAS — a UI mostra o limbo, e `canvasErro` carrega o motivo da última falha.
   */
  canvasEstado: EstadoCanvas;
  canvasErro: string | null;
  media: number | null;
  mediana: number | null;
  desvioPadrao: number | null;
  nPresentes: number | null;
}

export interface Alerta {
  id: string;
  categoria: CategoriaAlerta;
  /** Sobre quem é o alerta — `aluno`, `simulado`, `turma`, `sede`, `ciclo`. */
  entidadeTipo: string;
  entidadeId: string;
  severidade: Severidade;
  tagLabel: string;
  titulo: string;
  subtitulo: string;
  tempoRelativo: string;
  href: string;
  sparkline: number[];
}

/**
 * Quem está logado, guardado no sessionStorage (docs/35 §11).
 *
 * São TRÊS papéis e duas portas: o aluno entra só pelo Canvas, a coordenação
 * só por e-mail + senha, e o administrador é uma conta de coordenação que pode
 * mais — criar login e alterar nota pelo painel.
 *
 * ⚠️ No JWT o administrador continua com `tipo: "coordenador"` e um claim
 * `papel` separado; é o front que junta os dois num valor só, porque aqui a
 * pergunta é sempre "o que esta pessoa vê". Ver `servicos/sessao.ts` e o ⚠️ de
 * `api/app/auth.py`.
 */
/**
 * O que a sessão VÊ — não é o `tipo` cru do token.
 *
 * 'administrador' não existe como `tipo` no servidor (lá ele é
 * `tipo: "coordenador"` + `papel: "administrador"`, docs/35 §11.3). Aqui ele é
 * um valor próprio porque a única pergunta do front é "o que esta pessoa vê", e
 * aí administrador e coordenador não são a mesma resposta. A tradução mora só
 * em `servicos/sessao.ts`.
 *
 * 'cantina' É um tipo de verdade no servidor (docs/38 §1), e 'aluno_sas' e
 * 'coordenador_sas' também (docs/47): a segunda população da plataforma, com
 * sessão própria para toda rota do Ari de Sá a recusar por construção. O que
 * cada tipo vê sai de `dominio/capacidades.ts`.
 */
export type TipoSessao =
  | 'aluno'
  | 'coordenador'
  | 'administrador'
  | 'cantina'
  | 'aluno_sas'
  | 'coordenador_sas'
  | 'observador_sas';

// ─── Respostas de estatística ────────────────────────────────────────────
// Formatos devolvidos pelas rotas de análise. Não são entidades do banco:
// são recortes calculados pelo stats engine (ver api/app/stats/).

export interface RespostaHistograma {
  largura_bin: number;
  maximo: number;
  contagens: number[];
  media?: number | null;
  mediana?: number | null;
  nAusentes?: number | null;
}

/** Linha de quebra por matéria ou por sede na ficha do simulado. */
export interface QuebraSimulado {
  simuladoId?: string;
  materia?: string;
  sede?: string;
  media: number | null;
  mediana: number | null;
  desvioPadrao: number | null;
  nPresentes: number | null;
}

/** Nota individual de um aluno num simulado. */
export interface NotaSimulado {
  alunoId: string | null;
  nome: string;
  /** Já em escala 0-10. */
  pontuacao: number | null;
  presente: boolean;
}

/** Estatísticas de um recorte (ciclo inteiro, matéria, fase). */
export interface StatsRecorte {
  n: number;
  media: number | null;
  mediana: number | null;
  desvioPadrao: number | null;
  iqr?: number | null;
  amplitude?: number | null;
  moda?: number | null;
  p10?: number | null;
  p25?: number | null;
  p75?: number | null;
  p90?: number | null;
  skewness?: number | null;
  curtose?: number | null;
  bimodal?: boolean;
  pctAprovados?: number | null;
  pctZonaCritica?: number | null;
  pctExcelencia?: number | null;
}

export interface BlocoFase {
  stats: StatsRecorte;
  histograma: RespostaHistograma | null;
  /** Corte usado neste bloco, vindo da régua — nunca de um número no TSX. */
  corte?: number | null;
}

/** Insights do LLM: leitura acessível e leitura técnica do mesmo recorte. */
export interface Insights {
  pratico?: string[] | null;
  tecnico?: string[] | null;
}

export interface RecorteMateria {
  materia: MateriaResumo;
  /**
   * A régua em uso elimina sozinho quem falha nesta matéria (inglês do ITA na
   * F1, redação do IME). Era `eliminatoriaF1`, deduzido no front de "é ITA e é
   * inglês" — agora quem diz é o critério, e vale para as duas fases.
   */
  eliminatoria?: boolean;
  /** Mínimo que a régua exige nesta matéria, em 0–10. */
  corte?: number | null;
  fase1: BlocoFase | null;
  fase2: BlocoFase | null;
  deltaF1F2?: { media?: number | null; pctAprovados?: number | null } | null;
  insights?: Insights | null;
}

/** Resposta de GET /ciclos/{id}/estatisticas. */
export interface EstatisticasCiclo {
  resumo?: {
    media?: number | null;
    pctAprovados?: number | null;
    pctZonaCritica?: number | null;
    pctExcelencia?: number | null;
    delta?: {
      media?: number | null;
      pctAprovados?: number | null;
      pctExcelencia?: number | null;
    } | null;
  } | null;
  cicloAnterior?: { nome: string } | null;
  evolucaoTemporal?: Array<{
    simuladoId?: string;
    nome: string;
    rotuloCurto?: string | null;
    data?: string | null;
    media: number;
    fase?: TipoSimulado | null;
    cicloAnteriorMedia?: number | null;
    nPresentes?: number | null;
  }> | null;
  conjunta?: {
    stats: StatsRecorte;
    histograma: RespostaHistograma | null;
    corte?: number | null;
    anterior?: { histograma: RespostaHistograma | null } | null;
    insights?: Insights | null;
  } | null;
  porMateria?: RecorteMateria[] | null;
  /** A régua que produziu todos os cortes deste payload. */
  criterio?: CriterioClassificacao | null;
}

/** Um ponto da trajetória do aluno (GET /alunos/{id}/trajetoria). */
export interface PontoTrajetoria {
  simuladoId: string | null;
  /** Já em escala 0-10. */
  pontuacao: number | null;
}

/** Vizinho no kNN de perfis semelhantes. */
export interface AlunoSimilar {
  alunoId: string;
  nome: string;
  distancia: number;
  perfil: Perfil | null;
  tendencia: Tendencia | null;
  zona: Zona | null;
  media: number | null;
}

// ─── Classificação por critério ──────────────────────────────────────────
// O servidor é dono da régua (docs/18 §1.2). O front recebe veredito, motivo,
// cor e posição prontos e só desenha — nenhuma regra de corte vive aqui.

/**
 * Estado de um objeto em relação ao Canvas. `divergente` = o coordenador
 * escolheu não enviar; o retry automático nunca o toca (docs/18 §2.5).
 */
export type EstadoCanvas = 'sincronizado' | 'pendente' | 'falhou' | 'divergente';

export type TomNota = 'verde' | 'ambar' | 'vermelho';

export interface PredicadoCriterio {
  materia: string | null;
  operador: string;
  minimo: number | { acertos: number; de: number };
  eliminatorio: boolean;
  entraNaMedia: boolean;
  peso: number;
  fonte: string;
}

export interface CriterioClassificacao {
  slug: string;
  nome: string;
  descricao: string;
  fase: 1 | 2 | null;
  combinador: 'todos' | 'algum';
  desempate: string[];
  predicados: PredicadoCriterio[];
  /**
   * Mínimo por matéria, já resolvido pelo servidor — inclusive o que vem do
   * predicado "qualquer disciplina". Existe para desenhar a linha de corte sem
   * percorrer `predicados` no front, que seria a regra de corte em TypeScript.
   */
  cortes?: Record<string, number>;
  /** Mínimo do predicado "qualquer disciplina", quando a régua tem um. */
  corteGenerico?: number | null;
  /** Mínimo que a régua exige da média geral. */
  corteMedia?: number | null;
  /** Matérias em que falhar reprova sozinho, sem consultar o combinador. */
  eliminatorias?: string[];
  /** `false` = criada pela coordenação; ausente ou `true` = vem do arquivo. */
  embutido?: boolean;
}

export interface AlunoClassificado {
  alunoId: string;
  nome: string;
  turmaId: string | null;
  posicao: number;
  aprovado: boolean;
  /** "Química 3,2 — mínimo 4,0 (ITA §4.6.6.5)". `null` quando aprovado. */
  motivo: string | null;
  media: number | null;
  notas: Record<string, { nota: number; tom: TomNota }>;
}

export interface ClassificacaoCiclo {
  criterio: CriterioClassificacao;
  fase: 1 | 2 | null;
  total: number;
  cortados: number;
  alunos: AlunoClassificado[];
}

// ─── Auditoria ───────────────────────────────────────────────────────────

// `mcp`: as conexões de IA (docs/43 §5.3). A leitura de cada tool fica fora
// da linha do tempo padrão, como os logins (app/auditoria.py).
export type CanalAuditoria = 'acesso' | 'nota' | 'simulado' | 'ciclo' | 'canvas' | 'criterio' | 'mcp';

export interface EventoAuditoria {
  id: number;
  ocorrido_em: string;
  acao: string;
  canal: CanalAuditoria | null;
  ator_tipo: 'coordenador' | 'aluno' | null;
  ator_id: string | null;
  ator_nome: string | null;
  ator_tem_foto: boolean;
  recurso: string | null;
  ip: string | null;
  detalhe: Record<string, unknown> | null;
  request_id: string | null;
}

export interface PaginaAuditoria {
  eventos: EventoAuditoria[];
  canais: CanalAuditoria[];
  proximo_antes_de_id: number | null;
}

// ─── Administração ───────────────────────────────────────────────────────

/**
 * O que uma conta de coordenação pode a mais (migration 0045). NÃO é o mesmo
 * que `TipoSessao` — ver o ⚠️ de `servicos/sessao.ts`.
 */
export type PapelCoordenacao = 'coordenador' | 'administrador';

export interface UsuarioCoordenacao {
  id: string;
  email: string;
  nome: string;
  ativo: boolean;
  criado_em?: string;
  ultimo_login_em: string | null;
  papel: PapelCoordenacao;
  temFoto: boolean;
}

export interface AcessoAluno {
  id: string;
  nome: string;
  matricula: string | null;
  email: string | null;
  /** Tem `canvas_user_id`. Desde 04/09 é o que decide se o aluno consegue entrar. */
  temCanvas: boolean;
  /**
   * Histórico: tinha senha no SAS antes de a senha de aluno acabar. Congelado
   * em 04/09 e nunca mais muda — não use para decidir nada (docs/35 §11.5).
   */
  primeiroAcessoFeito: boolean;
  temFoto: boolean;
  ultimoLoginEm: string | null;
}

export interface PainelAcessos {
  total: number;
  /** Quantos conseguem entrar hoje. O resto está de fora até o Canvas ligar. */
  comCanvas: number;
  /** Fóssil do tempo da senha de aluno — ver `AcessoAluno.primeiroAcessoFeito`. */
  comAcesso: number;
  alunos: AcessoAluno[];
}

// ─── Conexões de IA · o MCP da coordenação (docs/43 §5.3) ────────────────
//
// Espelham as rotas `/mcp/*` e `/oauth/pedidos/*` da API. A forma é a do
// contrato de 24/10, escrito antes do backend, e a do de 26/10 (os e-mails da
// IA e a aprovação por código): mudou lá, mude aqui.

/**
 * `pessoal` é o token que a tela de Conexões de IA emite (Fase 2); `oauth` é a
 * conexão que um conector (claude.ai, ChatGPT) abre pelo consentimento
 * (Fase 3). As duas moram na mesma lista porque as duas leem o SAS do mesmo
 * jeito, e se revogam pela mesma rota. No OAuth, o refresh mora em outra
 * tabela, e quem corta a RENOVAÇÃO de uma conexão revogada é o `/oauth/token`.
 * Ver `dominio/conexoesDeIa.ts::REVOGACAO_OAUTH_CORTA_RENOVACAO`.
 */
export type OrigemDaConexaoDeIa = 'pessoal' | 'oauth';

export interface ConexaoDeIa {
  id: string;
  nome: string;
  /** O começo do token, para reconhecer qual é qual. O token inteiro NUNCA volta. */
  prefixo: string;
  origem: OrigemDaConexaoDeIa;
  /**
   * O nome do app, quando a origem é `oauth`; `null` no token pessoal. É o que
   * o PRÓPRIO app declarou no cadastro dinâmico: não é conferido, e a tela o
   * passa por `dominio/conexoesDeIa.ts::nomeDoApp` antes de mostrar.
   */
  cliente: string | null;
  criadaEm: string;
  ultimoUsoEm: string | null;
  /**
   * Quando a conexão acaba sozinha, e `null` quando não acaba. No token
   * pessoal, é a validade dele. Na conexão OAuth, é o fim da CONCESSÃO: 30 dias
   * contados da aprovação, herdados por cada refresh. Não é a validade de 1 h
   * do acesso em uso, que o app renova sozinho até essa data (contrato de
   * 26/10, `dominio/conexoesDeIa.ts::situacaoDaConexao`).
   */
  expiraEm: string | null;
  revogadaEm: string | null;
  dono: { id: string; nome: string };
}

/**
 * A resposta da criação — a ÚNICA em que o token aparece. O servidor guarda só
 * o sha256 dele; quem perder, revoga e cria outro.
 */
export interface ConexaoDeIaCriada extends ConexaoDeIa {
  token: string;
}

export interface DisponibilidadeDoMcp {
  /** O servidor MCP está ligado neste ambiente. */
  habilitado: boolean;
  /**
   * Emitir token e aprovar conexão OAuth é só do administrador. Desde 26/10 o
   * padrão é `false` — coordenador e administrador conectam (decisão do dono,
   * docs/43) —, e `true` virou opção de configuração do servidor
   * (`MCP_EMISSAO_SO_ADMINISTRADOR`).
   */
  emissaoSoAdministrador: boolean;
  /** O endereço que a IA configura. `null` quando não há servidor para apontar. */
  urlDoServidor: string | null;
}

/**
 * Um e-mail da conta de IA de quem está na sessão (`GET /mcp/emails-ia`).
 *
 * É por ele que uma conexão do claude.ai ou do ChatGPT é aprovada: o
 * consentimento manda um código para este endereço, e quem o digita aprova
 * com o acesso da conta DONA do e-mail (decisão do dono de 26/10). Pode ser
 * outro que não o e-mail do SAS, e uma conta pode ter mais de um. O servidor
 * guarda em minúsculas e recusa com 409 o que outra conta já confirmou, ou o
 * que esta já tem.
 */
export interface EmailDaIa {
  id: string;
  email: string;
  criadoEm: string;
  /**
   * Quando quem cadastrou digitou, no card, o código que chegou ao e-mail.
   * `null` = aguardando: o e-mail ainda não recebe o código de aprovar nem
   * aprova nada (revisão de segurança de 26/10, `POST …/confirmar`).
   */
  confirmadoEm: string | null;
  /** A última aprovação feita por este e-mail; `null` se nenhuma ainda. */
  ultimoUsoEm: string | null;
}

/**
 * `POST /mcp/emails-ia/{id}/reenviar` — 202. Só volta `true`: o código que
 * não saiu é 503, e o e-mail continua aguardando.
 */
export interface CodigoDeConfirmacaoEnviado {
  enviado: boolean;
}

/** `POST /mcp/emails-ia/{id}/remover`. Nada é apagado: a linha ganha a data. */
export interface EmailDaIaRemovido {
  id: string;
  removidoEm: string;
}

/**
 * `POST /oauth/pedidos/{id}/codigo` — 202, e SEMPRE esta mesma resposta, com
 * e-mail cadastrado ou não: a tela não tem como saber, e não deve (nada de
 * enumerar e-mail pelo consentimento, que é rota pública).
 */
export interface CodigoDoPedidoPedido {
  enviado: boolean;
}

/**
 * O pedido de um app de IA que chegou pelo authorization server da API.
 *
 * Lido SEM sessão do SAS (`GET /oauth/pedidos/{id}`, rota pública desde
 * 26/10): quem aprova prova a posse do e-mail da IA, não um login.
 */
export interface PedidoDeConexao {
  id: string;
  cliente: {
    /** O nome que o PRÓPRIO app declarou no cadastro dinâmico — não é conferido. */
    nome: string;
    /** O host para onde o browser volta depois da resposta. */
    redirectHost: string;
  };
  expiraEm: string;
}

/**
 * Aprovar e recusar devolvem o mesmo: para onde mandar o browser. A aprovação
 * com código errado, vencido ou já sem tentativas volta 400, com uma
 * mensagem só — a tela não diz qual dos três foi.
 */
export interface RespostaAoPedidoDeConexao {
  redirecionarPara: string;
}

// ─── Integrações · gravação de aula (Canvas → YouTube → Canvas) ──────────
//
// Espelha `api/app/gravacoes_aula/consulta.py` (`_para_camel`). São dois
// eixos independentes de propósito: `status` é o pipeline do vídeo e
// `canvasEstado` é o embed na página da aula. Um vídeo pode estar publicado
// no canal e ainda não ter chegado ao Canvas.

/**
 * Pipeline do vídeo. `publicado` e `publicado_sem_confirmacao` são TERMINAIS:
 * reprocessar geraria segunda cópia no canal (api/CLAUDE.md).
 * `aguardando_gravacao` é a aula futura — a conferência existe no Canvas, mas
 * o BigBlueButton ainda não devolveu a gravação.
 */
export type StatusGravacao =
  | 'aguardando_gravacao'
  | 'pendente'
  | 'baixando'
  | 'baixado'
  | 'compondo'
  | 'composto'
  | 'publicando'
  | 'publicado'
  | 'publicado_sem_confirmacao'
  | 'erro';

/**
 * Embed do vídeo na página da aula. `ambiguo` e `conflito` são recusas
 * deliberadas de escrever: duas páginas na mesma data, ou uma página que já
 * tem outro vídeo. `ignorado` é curso com `publicarNoCanvas` desligado.
 */
export type EstadoCanvasGravacao =
  | 'pendente'
  | 'publicado'
  | 'falhou'
  | 'ambiguo'
  | 'conflito'
  | 'ignorado';

export interface GravacaoAula {
  id: string;
  cursoId: string;
  conferenciaId: number;
  /** Título como o professor escreveu no Canvas — cru, sem padronização. */
  titulo: string;
  /** Nulo enquanto a conferência está agendada e ainda não começou. */
  iniciadaEm: string | null;
  duracaoMinutos: number | null;
  status: StatusGravacao;
  tentativas: number;
  youtubeVideoId: string | null;
  /** Título com que o vídeo foi ao canal — é o que o iframe do Canvas usa. */
  youtubeTitulo: string | null;
  youtubeUrl: string | null;
  erroDetalhe: string | null;
  canvasEstado: EstadoCanvasGravacao;
  canvasUrl: string | null;
  /**
   * Módulo em que a página foi pendurada. Nulo com o vídeo já publicado
   * significa página criada e FORA de módulo: ela existe, mas o aluno não
   * acha, porque é por módulo que ele navega no Canvas.
   */
  canvasModulo: string | null;
  canvasErro: string | null;
  atualizadoEm: string | null;
}

export interface CursoGravacao {
  cursoId: string;
  nome: string;
  ativo: boolean;
  /** Interruptor da escrita no Canvas — nasce desligado, curso a curso. */
  publicarNoCanvas: boolean;
  /** Módulo que recebe a página quando o assunto não decide sozinho. */
  canvasModuloId: string | null;
}

export interface PainelGravacoes {
  cursos: CursoGravacao[];
  aulas: GravacaoAula[];
}


// ─── Envio em lote ao Canvas (docs/32 §4) ─────────────────────────────────

/** Uma nota que o SAS editou e o Canvas ainda não tem. */
export interface NotaDivergente {
  alunoId: string;
  simuladoId: string;
  aluno: string;
  simulado: string;
  noSas: number | null;
  noCanvas: number | null;
}

/**
 * O que subiria se o coordenador mandasse o ciclo inteiro.
 *
 * É o que alimenta o diálogo de confirmação: a regra de 21/08 — "nada sobe ao
 * Canvas sem alguém clicar" — aplicada ao lote quer dizer que ele vê a lista
 * ANTES de mandar.
 */
export interface PendenciasCanvas {
  cicloId: string;
  nome: string | null;
  grupo: { pendente: boolean; estado: string | null; erro: string | null };
  simulados: Array<{ id: string; nome: string; estado: string | null; erro: string | null }>;
  notas: NotaDivergente[];
  /** Quantas notas ficaram além do teto do lote. Nunca truncar em silêncio. */
  notasAlemDoTeto: number;
  total: number;
}

/** Resultado POR ITEM. Sucesso parcial é o caso normal. */
export interface ResultadoLoteCanvas {
  itens: Array<{
    tipo: 'ciclo' | 'simulado' | 'nota';
    id: string;
    rotulo: string;
    ok: boolean;
    erro: string | null;
  }>;
  total: number;
  enviados: number;
  falhas: number;
  /** Preenchido quando o lote parou no meio — hoje, só se o grupo falhar. */
  interrompido: string | null;
  notasAlemDoTeto?: number;
}
