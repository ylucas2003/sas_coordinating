# 49 · Entrar como um aluno

> **Estado (04/12/2026): no branch `feat/entrar-como-aluno`, fora de produção.**
> Sem migration. Verificado em stack descartável (§7); o que não foi verificado
> está em §7.3.

A coordenação abre a plataforma **como um aluno a vê**, para conferir o que ele
vê, e volta com um clique. Nas duas coordenações: a do Ari de Sá entra só como
aluno do Ari de Sá, e a SAS, só como aluno SAS.

## 1 · O pedido e as decisões

O pedido, de 04/12/2026, na íntegra:

> na aba de administracao quero que tenha um card para "Entrar como um aluno".
> ao clicar nesse card, abre a lista de alunos com filtros pertinentes e barra
> de pesquisa. ao escolher o nome do aluno, entra na plataforma como se fosse
> aquele aluno, com um botao no canto inferior esquerdo para sair da
> visualizacao de aluno. claro que o coordenador sas, so pode acessar contas de
> alunos sas, e igualmente com o ari

| Decisão | Origem |
|---|---|
| Card "Entrar como um aluno" na Administração, que abre a lista com filtros e busca | Pedido explícito |
| Escolher o aluno abre a plataforma como ele, com botão no canto inferior esquerdo para sair | Pedido explícito |
| Coordenação SAS só entra como aluno SAS; a do Ari de Sá, só como aluno do Ari de Sá | Pedido explícito |
| **A Administração da coordenação SAS deixa de ser vazia**: ganha este card, e só ele. Muda a decisão de 01/12 ([docs/47 §1](47-alunos-sas.md)) | Consequência do pedido |
| **Só leitura.** Nada do que a coordenação clicar é gravado em nome do aluno (§3) | Padrão escolhido pelo Claude, a confirmar |
| **Tio Léo fechado.** A coordenação não lê as conversas do aluno com o assistente (§3.2) | Padrão escolhido pelo Claude, a confirmar |
| **Uma hora** de validade, contra as 8 h da sessão normal | Padrão escolhido pelo Claude, a confirmar |
| **Toda entrada vai para a auditoria** (`visualizacao_aluno`), com a coordenação como autora (§5) | Padrão escolhido pelo Claude, a confirmar |
| Os dois papéis do Ari de Sá (coordenador e administrador) e a coordenação SAS podem entrar | Padrão escolhido pelo Claude, a confirmar |
| Só alunos ativos; no Ari de Sá, só os das séries com acesso aberto (hoje o 3º e o cursinho), pela mesma regra do login pelo Canvas | Padrão escolhido pelo Claude, a confirmar |

O que "a confirmar" quer dizer: são escolhas razoáveis que o pedido não fixou, e
cada uma é uma linha para mudar (§6).

## 2 · Como funciona

1. **A lista** (`GET /visualizacao/alunos`). O servidor decide a população pela
   sessão que pergunta: a tela não filtra população nenhuma, porque um filtro lá
   seria a segunda cópia de uma regra de acesso. Filtros: turma (a section do
   Canvas no Ari de Sá; Turma 1/Turma 2 no SAS) e "Na plataforma" (já entrou /
   nunca entrou). A busca ignora acento e casa cada palavra com nome ou
   matrícula.
2. **A porta** (`POST /visualizacao/alunos/{id}`). Relê tudo, porque a lista é
   conforto e quem decide é o `POST`: a conta da coordenação segue ativa (403), o
   aluno existe, está ativo e é da mesma população (404, sem dizer qual dos três
   falhou), e a série do aluno do Ari de Sá tem acesso aberto (409). Grava a
   auditoria e devolve um token de aluno.
3. **O token** é o de aluno de sempre (`tipo` `aluno` ou `aluno_sas`, o mesmo
   `aluno_id`), para que cada tela e cada rota respondam exatamente o que
   responderiam a ele. A diferença é a reivindicação `visualizacao`, com o tipo,
   o id e o nome de quem está olhando. Uma hora de validade.
4. **No front**, a sessão da coordenação inteira (todas as chaves do
   `sessionStorage`) é guardada em `sas_visualizacao` e a do aluno é aberta por
   cima (`dominio/visualizacao.ts`). Entrar recarrega a página (o casco do aluno é
   outro pedaço do bundle, e o cache da coordenação não pode sobrar).
5. **Sair**: o botão fixo no canto inferior esquerdo, ou "Sair da visualização"
   na folha da conta. Devolve a sessão guardada e volta para a lista. Se o token
   vencer no meio, o primeiro 401 faz a mesma coisa sozinho (`servicos/http.ts`).

É por aba: o `sessionStorage` é da aba, e as outras abas seguem na coordenação.

## 3 · Só leitura

### 3.1 · A trava

Um middleware (`app/visualizacao.py`) recusa com **403** todo método que não seja
`GET`, `HEAD` ou `OPTIONS` quando o token traz a reivindicação `visualizacao`. A
mensagem do servidor aparece na tela onde o aluno clicou: *"Você está vendo a
plataforma como o aluno, só para leitura. Para fazer alguma coisa, saia da
visualização."*

É pelo **método**, e não por uma lista de rotas: uma lista de "rotas que gravam"
envelhece no primeiro endpoint novo, e o erro seria gravar em silêncio. Rota nova
nasce trancada sem saber que a visualização existe.

O motivo de ser só leitura: uma resposta dada pela coordenação entraria na
estatística do aluno como se fosse dele, e um pedido de cantina viraria comida
de verdade.

### 3.2 · O inverso: leitura que grava

O levantamento rota por rota, em 04/12, achou duas:

| Rota | O que faz | Na visualização |
|---|---|---|
| `GET /me/insight` | Gera o texto do LLM e guarda no cache | **Aberta.** É o texto que o aluno leria, e o cache é dele de qualquer jeito. Custa uma chamada ao LLM se o cache estiver vazio |
| Tio Léo (`/chat/*`) | Lê as conversas do aluno com o assistente | **Fechado**, e não por gravar: a conversa de um menor com o assistente é dele, não é tela da plataforma. A recusa mora em `chat/ferramentas.py::sessao_do_token`, por onde toda rota do chat passa, e não no middleware, porque o caminho que chega lá muda com o `--root-path` |

### 3.3 · O que o casco do aluno esconde

Não é segurança (a trava é do servidor), é não mostrar o que não funciona:

- o botão do Tio Léo;
- os avisos no aparelho (push), que nem consultam a configuração;
- o portão do onboarding de vestibular: o aluno que nunca escolheu vestibular
  cairia numa tela de escolha que a coordenação não pode gravar;
- "Sair da conta" vira "Sair da visualização".

## 4 · Quem aparece na lista

| | Ari de Sá | SAS |
|---|---|---|
| População | `sem_alunos_sas` | `populacao = 'sas'` |
| Ativo | sim | sim |
| Turma | matrícula numa turma ativa | `turma_sas` preenchida |
| Série | só as de `series_com_acesso` (hoje 3º e cursinho) | — |
| Rótulo do filtro | a section do Canvas ("3o ITA A") | "Turma 1", "Turma 2" |
| Foto | sim | não (a rota de foto da coordenação é do Ari de Sá) |

O "já entrou" lê a cauda de 5.000 `login_ok` da trilha, como a coluna "Último
login" da Administração: quem só entrou antes disso aparece como "nunca", e o
erro é de filtro de conforto, não de acesso.

## 5 · Auditoria

Cada entrada grava `visualizacao_aluno`, canal `acesso`:

- **autor**: a coordenação (`coordenador` ou `coordenador_sas`), com o nome no
  detalhe;
- **recurso**: `aluno/<id>`; o nome do aluno não vai para o detalhe;
- `detalhe.aluno_tipo` diz a população do aluno, e a tela de Auditoria usa isso
  para não fazer link de aluno SAS para a ficha do Ari de Sá.

**Não** grava `login_ok` com o aluno como autor, nem mexe no `ultimo_login_em`
dele: uma olhada da coordenação faria o aluno parecer ativo.

Aparece na linha do tempo padrão da Auditoria ("entrou como aluno (só
leitura)"), e não junto dos logins: não altera nada, mas é alguém abrindo a
conta de um menor, e é o que se quer achar sem pedir. Fica fora da view
`trilha_de_alteracoes` (0074), que é a que o assistente e o MCP leem: o canal
`acesso` não está lá.

A coordenação SAS ganhou nome na Auditoria (`auditoria.nomes_dos_atores`). Até
aqui ela só gravava `login_ok`, que fica escondido por padrão, e este é o
primeiro evento dela na linha do tempo padrão.

### 5.1 · A senha de quem olha (docs/48)

A visualização é token de aluno, e a geração de sessão do [docs/48 §3](48-plano-senha-e-recuperacao.md)
só confere token de coordenação. Por isso a reivindicação `visualizacao` leva o
`ger` da conta de quem olha, e `sessoes_validas.conferir` confere essa conta a
cada requisição da visualização: **trocar a senha ou desativar a conta da
coordenação encerra também a visualização aberta** (401), sem esperar a hora
acabar. No front, o 401 devolve a sessão guardada da coordenação, que também já
caiu, e o segundo 401 leva ao login.

Reivindicação com formato que a porta não escreve (sem tipo de coordenação) é
recusada, e não ignorada. Feito em 04/12/2026, no merge com o PR #139.

## 6 · Onde mudar cada decisão

| Decisão | Onde |
|---|---|
| Quem pode entrar | a linha `coordenacao.entrar_como_aluno` do catálogo de capacidades ([docs/47 §9](47-alunos-sas.md)), nas duas cópias |
| Validade | `VALIDADE_DA_VISUALIZACAO` em `app/visualizacao.py` |
| Só leitura | `METODOS_DE_LEITURA` em `app/visualizacao.py` |
| Tio Léo | o começo de `sessao_do_token` em `app/chat/ferramentas.py` |
| Quem aparece na lista | `routes/visualizacao.py::_alunos_do_ari` e `_alunos_sas` |

## 7 · O que foi verificado

### 7.1 · Testes

`tests/test_visualizacao_aluno.py` (39): as duas portas e a recusa cruzada (404
sem auditoria), aluno inativo, série fechada (409), conta da coordenação
desativada (403), quem passa pela porta e o catálogo como dono dela, o token
(reivindicações, uma hora, tipo dentro de `TIPOS_DE_SESSAO`), a auditoria, as
duas listas, a matriz da trava, o middleware num app mínimo e no `create_app` de
verdade, a recusa do chat, e a geração de quem olha (senha trocada e conta
desativada encerram a visualização; reivindicação estranha é recusada). Mais um em `test_dominio_auditoria.py` (o nome da
coordenação SAS) e dez em `web/src/dominio/visualizacao.test.ts` (guardar e
devolver a sessão, destino externo, guarda adulterada, filtros e busca).

### 7.2 · Stack descartável e browser (04/12/2026)

Postgres e PostgREST em contêineres próprios, API e Vite do worktree, dados
fictícios (três contas de coordenação, quatro alunos do Ari de Sá, um deles do
1º ano, e dois SAS).

- **HTTP**: as listas saem por população, sem o 1º ano; entrar cruzado dá 404,
  1º ano dá 409; com o token da visualização, `GET` 200, `PUT` 403 com a
  mensagem, `/chat/threads` 403, abrir outra visualização 403; uma linha de
  auditoria por entrada.
- **Ari de Sá, no browser**: o card no hub para um coordenador comum; lista,
  busca sem acento e filtros; entrar abre o casco do aluno só com `GET`s (sem
  push, chat ou vestibulares), sem erro no console e sem o botão do Tio Léo;
  criar um bloco no horário de estudos mostra a mensagem do servidor e não grava;
  no celular (390 px), o botão fica acima da barra inferior e a lista vira
  cartões; sair volta para a lista; token vencido volta sozinho para a
  coordenação.
- **SAS, no browser**: o hub com o card só; a lista só com os dois alunos SAS,
  sem foto e sem menção ao Tio Léo; entrar abre o casco do aluno SAS (só
  Estudar, sem barra inferior, o botão no chão da tela, também no celular e no
  tema escuro); a folha da conta com "Sair da visualização"; sair volta para a
  lista.
- **Auditoria**: "Ju Teste entrou como aluno (só leitura)" com o nome resolvido,
  e sem link para o aluno SAS.

### 7.3 · O que NÃO foi verificado

- Nada em produção, nem com aluno real.
- Safari de verdade e iPhone (o MCP `mobile` não enxerga aparelho, [docs/20 §2](20-mobile.md)).
- As três telas cheias do aluno (treino, resumo e questão) na visualização: a
  reserva de 68 px para o botão está no CSS, mas não foi olhada.
- A lista com as ~900 linhas de produção: o teto de 300 linhas e a busca foram
  feitos para isso, mas o volume não foi medido.

## 8 · O que ficou, e não é desta entrega

- **O mesmo gesto para o observador SAS** veio em 11/12/2026 ([docs/47 §15.11](47-alunos-sas.md)):
  a coordenação SAS entra como o ponto focal de uma escola, com a mesma trava, a mesma
  hora e a mesma auditoria. A volta (`servicos/sessao.ts::voltarDaVisualizacao`) passou a
  ser uma só para os dois cascos.

- **A faixa de filtros nasceu fechada uma vez**, numa carga fria da URL direto
  (sem passar pelo card), com dois grupos que cabem numa linha. Recarregando, e
  chegando pelo card, abriu. É a medição do `BarraFiltros`, que congela quando a
  faixa fecha (comentário dele); acontece em qualquer tela que use a faixa. A
  busca desta tela fica fora da faixa justamente para não depender dela.
- **O aluno SAS tem reserva de barra inferior sem ter barra** (`.alu-corpo`); a
  visualização soma a dela por cima. Sobra espaço no fim da página, sem esconder
  nada.
