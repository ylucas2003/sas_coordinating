# 48 — Senha da coordenação: trocar a própria e recuperar por e-mail

> **Estado em 04/12/2026: fases 0, 1 e 2 implementadas, fora de produção e sem
> commit** (worktree `sas-senha`, ramo `docs/plano-senha-e-recuperacao`). A 3
> (convite) não foi decidida e não foi feita. O que a implementação mudou no
> plano está marcado *(implementado)*; o que mudou de verdade é o §3.2: a
> primeira versão (carimbo de horário) tinha um furo que só a stack de verdade
> mostrou. O que falta para o deploy está no §8; o que foi provado, no §9.1.

Hoje ninguém da coordenação troca a própria senha, e quem a esquece depende do
administrador. Este documento cobre as duas coisas para a coordenação do Ari de
Sá (coordenador e administrador) e para a coordenação SAS:

1. **trocar a própria senha**, com o login feito;
2. **esqueci minha senha**: recuperar por e-mail, com um link **e** um código
   de 6 dígitos na mesma mensagem.

---

## 0 · O que existe hoje

Lido no `main` em 04/12/2026 (`3176a4b`, depois do PR #138).

- **A senha só muda pelas mãos de outra pessoa.** O administrador redefine a
  de outra conta em `/administracao/contas` → "Nova senha"
  (`POST /administracao/coordenadores/{id}/redefinir-senha`, sorteada ou
  digitada, devolvida uma vez), ou alguém roda `scripts/criar_coordenador.py
  --senha` no servidor. A tela de login diz "Esqueceu a senha? Peça ao
  administrador do SAS para redefinir" (`telas/Login/Login.tsx`).
- **A coordenação SAS entra com e-mail e senha desde 04/12** (0085, PRs #137 e
  #138; docs/47 §10). `/auth/login` procura o e-mail primeiro em
  `usuario_coordenacao` e, se não achar, em `usuario_coordenacao_sas`. A conta
  SAS **ligada** (`usuario_coordenacao_id`, a do Leonardo) não tem e-mail nem
  senha próprios: entra pela senha do Ari de Sá e escolhe o lado. A Juliana
  entra com o e-mail pessoal dela (docs/47 §1). O lado SAS **não tem papel de
  administrador nem tela de contas**: só o `scripts/criar_coordenador_sas.py`
  redefine a senha dela.
- **A sessão é um JWT de 8 h sem estado** (`app/auth.py::criar_token`). As 39
  rotas da coordenação decidem só pelo token; só as de administrador
  (`conta_ainda_e_administradora`) e as que criam credencial do MCP
  (`conta_pode_conectar_ia`) releem a tabela. Consequência: **trocar a senha ou
  desativar a conta não tira ninguém de dentro**, e quem estava logado continua
  por até 8 h.
- **O envio de e-mail está pronto.** SES em produção desde 28/10, remetente
  `nao-responda@portalsas.online`, DKIM e DMARC no domínio. `enviar_email`
  (`app/lembretes/email.py`) manda **só texto**.
- **O padrão de código por e-mail já existe e foi revisado** (docs/43, as
  conexões de IA; `app/mcp/emails_ia.py` e `routes/oauth_mcp.py`): 6 dígitos de
  `secrets`, HMAC com chave derivada da `JWT_SECRET_KEY`, 10 min, 5 tentativas
  gastas num UPDATE condicional, tetos em memória por IP e por e-mail, e a
  resposta igual e no mesmo tempo exista ou não a conta (o trabalho roda em
  `BackgroundTasks`, depois da resposta). Este plano reusa a forma inteira.
- **A régua da senha mora num lugar só**: `app/senha_definida.py::validar`
  (mínimo de 12, sem as óbvias, sem o e-mail dentro, pelo menos 5 caracteres
  diferentes), espelhada no front por `componentes/ui/EscolhaDeSenha.tsx`.

---

## 1 · As decisões (04/12/2026)

| Pergunta | Decisão | Quem |
|---|---|---|
| O que é "redefinição de senha" | **Trocar a própria senha, com o login feito.** O administrador redefinir a dos outros já existe e fica como está | Usuário |
| Quem entra | **Coordenador e administrador do Ari de Sá, e a coordenação SAS** | Usuário |
| Cantina | **Fica de fora por enquanto** (pergunta "o e-mail da conta da cantina é uma caixa que alguém lê?" fica sem resposta até ela voltar) | Usuário |
| Link ou código no e-mail | **Os dois na mesma mensagem**: "clique no botão ou digite estes 6 dígitos". Usar um cancela o outro | Usuário |
| Trocar a senha derruba quem está logado | **Sim, automaticamente, sem perguntar.** Trocar logado derruba as OUTRAS sessões e mantém a de quem trocou; recuperar por e-mail derruba todas | Usuário delegou ("faça o que achar melhor"); motivo no §3.1 |
| E-mail da Juliana | O pessoal dela, já cadastrado (docs/47 §1) | Outra sessão, 04/12 |

---

## 2 · Quem está dentro, e de qual senha se trata

| Sessão | Conta | A senha que troca e recupera |
|---|---|---|
| `coordenador`, papel coordenador ou administrador | `usuario_coordenacao` | a dela |
| `coordenador_sas` com e-mail e senha próprios (Juliana) | `usuario_coordenacao_sas` | a dela |
| `coordenador_sas` ligada (Leonardo no lado SAS) | `usuario_coordenacao_sas` → `usuario_coordenacao_id` | **a da conta do Ari de Sá**, que é a única que ele tem; a tela diz que é a mesma senha dos dois lados |
| `cantina` | — | fora (§1) |
| `aluno`, `aluno_sas` | — | não têm senha no SAS: entram pelo Canvas (docs/35 §11.5) |

A busca por e-mail segue **a mesma ordem do login**: `usuario_coordenacao`
primeiro, `usuario_coordenacao_sas` depois. Se o esqueci procurasse em outra
ordem, um e-mail que estivesse nas duas tabelas redefiniria uma conta e o login
abriria a outra. O `criar_coordenador_sas.py` já recusa e-mail do Ari de Sá,
mas a ordem igual é o que garante.

---

## 3 · Fase 0 — Encerrar sessões: a geração da sessão

### 3.1 · Por quê, e o que se costuma fazer

- O OWASP ASVS 4.0.3, item 3.3.3 (nível 2), pede que, depois de trocar a
  senha, inclusive pela recuperação, o sistema permita encerrar as outras
  sessões; a versão comentada diz que o sistema as encerra.
- O Django faz isso por padrão: a sessão guarda uma marca derivada do hash da
  senha, e trocar a senha mata as outras no próximo acesso, mantendo a de quem
  trocou (`update_session_auth_hash`).

Num JWT sem estado como o do SAS, os dois caminhos usuais são token curto com
renovação revogável (mudaria o login inteiro) ou **uma marca na conta** que o
token tem de acompanhar. A marca cabe aqui sem mudar o login. Sem perguntar
porque as contas são poucas, de gente que entra pelo
computador do trabalho, e a pergunta "sair dos outros aparelhos?" seria
respondida "sim" por quem desconfia de vazamento e ignorada por todo o resto.

### 3.2 · O que muda *(implementado)*

- **Migration 0086** (`api/migrations/0086_senha_da_coordenacao.sql`, com par
  `.down.sql`): `geracao_da_sessao text` em `usuario_coordenacao` e em
  `usuario_coordenacao_sas`, e a tabela `pedido_nova_senha` da fase 2 (§5.3).
  Nula = a conta não trocou a senha desde o deploy. `docker compose restart
  postgrest` depois (CLAUDE.md, armadilha 1).
- **A geração**: 64 bits sorteados (`secrets.token_hex(8)`) a cada troca de
  senha. Todo token de coordenação nasce com a geração da conta no claim `ger`
  (`app/sessoes.py::abrir_sessao`, a única fábrica de sessão), e **só vale o
  token cuja geração é a de agora**. Token sem `ger` vale enquanto a conta não
  tiver geração: é o token emitido antes do deploy, e cai na primeira troca.
- **`get_current_user` confere a conta** quando o `tipo` é `coordenador` ou
  `coordenador_sas` (`app/sessoes_validas.py::conferir`): recusa com 401 se a
  conta sumiu, está desativada ou mudou de geração.
- **Cache em memória de 60 s** por (tipo, id), esvaziado por inteiro por quem
  escreve (trocar, redefinir, desativar, os scripts de conta). Funciona porque
  `UVICORN_WORKERS=1`; com dois workers o outro atrasaria até 60 s, o que
  enfraquece mas não quebra (não é uma invariante nova como a da cantina).
- **Erro ao ler a conta devolve 503, não 401.** O front trata 401 como "sessão
  encerrada" e manda para o login (`servicos/http.ts::seNaoAutorizado`); um
  soluço do PostgREST deslogaria a coordenação inteira.
- **Quem sorteia geração nova**: um lugar só, `app/senha_da_conta.py`
  (`trocar_geracao` e `gravar_senha_nova`), por onde passam
  - trocar a própria senha (fase 1) e recuperar por e-mail (fase 2);
  - o "Nova senha" do administrador, o `criar_coordenador.py` e o
    `criar_coordenador_sas.py`. Isto **muda o comportamento de hoje**: a pessoa
    cuja senha o administrador trocou é deslogada, e o diálogo diz isso;
  - desativar a conta não sorteia geração: a leitura de `ativo` já resolve, e a
    desativação passa a valer na hora (o cache é esvaziado) em vez de em até 8 h.
- **O Leonardo**: a senha dele é a da conta do Ari de Sá, e a sessão SAS dele é
  da conta ligada. Trocar a senha do Ari grava **a mesma geração** nas duas
  linhas (a do Ari e toda conta SAS com `usuario_coordenacao_id` apontando para
  ela). Assim o leitor continua sendo uma consulta por tipo, e o token
  reemitido para a sessão SAS dele nasce certo sem reler nada.
- **A ficha de escolha de lado** (`tipo: "escolha"`, 10 min) leva a geração de
  cada lado; `POST /auth/escolher` recusa a ficha de geração velha (auditoria
  `login_falhou`, motivo `senha_trocada_na_escolha`).

#### Por que geração, e não carimbo de horário

O plano dizia **carimbo**: `sessoes_validas_desde timestamptz` na conta, `iat`
em todo token, e recusar o token com `iat` anterior ao carimbo. Foi o que se
implementou primeiro, e passou nos testes com o banco falso. **A stack de
verdade (Postgres 16 + PostgREST) mostrou o furo**: o `iat` é inteiro, o carimbo
era truncado para o segundo, e um token emitido no MESMO segundo da troca
empatava com ele e sobrevivia — inclusive a ficha de escolha, que vale 10
minutos. Recusar o empate derrubaria o token reemitido para quem trocou, que
nasce no mesmo segundo. Igualdade de geração não tem empate nem relógio, e é o
desenho do Django (§3.1) adaptado a token sem estado. O `iat` saiu de
`criar_token` junto.

### 3.3 · O que não muda

- **O papel continua vindo do token** nas rotas de coordenação. Rebaixar segue
  valendo na hora só nas rotas de administrador, como hoje.
- **As conexões de IA (MCP) não usam o JWT de sessão.** Têm credencial própria
  (docs/43) e continuam valendo depois da troca de senha. Ver §7.

---

## 4 · Fase 1 — Trocar a própria senha

### 4.1 · Backend

- **`POST /conta/senha`**, num router novo (`routes/conta.py`), **fora de
  `/auth/` de propósito**: em `/auth/` o front não trata 401 como sessão
  encerrada (`seNaoAutorizado`), e esta rota é de quem já está logado.
- Corpo `{ senha_atual, senha_nova }`. Aceita `tipo` `coordenador` (os dois
  papéis) e `coordenador_sas`; recusa o resto com 403.
- Acha a conta da senha pela tabela do §2 (conta SAS ligada → a do Ari de Sá).
- **Limite de tentativas** igual ao do login (5 a cada 15 min), chaveado pela
  conta: a rota diz se uma senha é a atual, e sem limite viraria um jeito de
  adivinhar a senha com uma sessão roubada. *(Implementado com o
  `TetoPorIp` de `routes/oauth_mcp.py`, chaveado por `tabela:id`; o
  `_limitar_tentativas` do login ficou onde estava.)*
- **Senha atual errada → 400** "A senha atual não confere." (não 401, pelo
  motivo do primeiro item). Auditoria `troca_de_senha_recusada`.
- `senha_nova` passa por `senha_definida.validar(senha_nova, email=…)`; igual à
  atual → 422 "A senha nova é igual à atual."
- Grava `senha_hash` e a geração nova (§3.2), apaga o cache, e **devolve um
  token novo** com os mesmos claims, o mesmo `exp` do atual e o `ger` novo. O front
  troca o token guardado, e quem trocou continua dentro. Não estende a sessão
  além das 8 h que ela já tinha.
- Auditoria `senha_trocada`, canal `acesso`.
- **E-mail de aviso**, depois da resposta (`BackgroundTasks`): "A senha da sua
  conta no SAS foi trocada em 04/12/2026 às 15h32. Se foi você, não precisa
  fazer nada. Se não foi, use 'Esqueci minha senha' em portalsas.online/login e
  avise o administrador." Sem link nem código. Se o envio falhar, fica no log:
  a troca já aconteceu e não volta atrás.

### 4.2 · Front

- **Um botão com ícone de chave no rodapé do rail**, ao lado do sino e do Sair,
  abrindo um `Dialogo`, como o "Avisos neste aparelho". São **dois rails**:
  `componentes/layout/Rail.tsx::Conta` e `telas/CoordenacaoSas/RailSas.tsx`,
  que tem cópia própria do rodapé. O botão vai nos dois (ou o rodapé vira um
  componente só, se a mudança ficar pequena).
- Campos: senha atual e senha nova, com "mostrar". Sem campo "repita a senha":
  com o "mostrar", ele só cria um terceiro jeito de errar. A regra da senha nova
  é a do `EscolhaDeSenha`, sem o "Gerar uma" (quem escolhe a própria senha não
  sorteia); o componente ganha um modo só-definir ou a parte do campo sai dele.
- `autocomplete="current-password"` e `"new-password"`, e um campo de usuário
  escondido com o e-mail (`autocomplete="username"`), para o gerenciador de
  senhas guardar a nova na conta certa.
- Na conta SAS ligada, o diálogo diz: "Esta é a senha da sua conta do Ari de
  Sá. Ela vale para os dois lados."
- Depois de salvar: "Senha trocada. Se você estava logado em outro aparelho,
  vai precisar entrar de novo lá."

---

## 5 · Fase 2 — Esqueci minha senha

### 5.1 · Como funciona para quem usa

1. Na tela de login, "Esqueci minha senha" leva a `/login/esqueci`.
2. A pessoa digita o e-mail. A tela responde sempre a mesma coisa: "Se houver
   uma conta com esse e-mail, mandamos um link e um código. Vale por 15
   minutos."
3. A mesma tela mostra o campo do código e o da senha nova. Quem tem o e-mail
   no celular e o SAS no computador digita o código ali mesmo.
4. Ou a pessoa clica no botão do e-mail, que abre `/login/redefinir`, só com o
   campo da senha nova.
5. Salvou: volta ao login com "Senha trocada. Entre com a nova." O link não faz
   login direto: o Leonardo ainda precisa escolher o lado, e um link que abre
   sessão seria mais uma porta a proteger.

### 5.2 · O e-mail

- **Assunto** "Redefinir a senha do SAS", sem o código: o assunto aparece na
  tela bloqueada do celular.
- **Corpo**, em HTML e em texto (a mesma mensagem nas duas partes):
  - "Recebemos um pedido para redefinir a senha da conta {e-mail} no SAS.";
  - o botão "Criar senha nova", e o endereço escrito por extenso logo abaixo,
    para o leitor de e-mail que bloqueia botão;
  - "Ou digite este código na tela em que você pediu: 123 456";
  - "Vale por 15 minutos. Usar o botão ou o código cancela o outro.";
  - "Nunca repasse este código: o SAS nunca pede que você o diga a ninguém.";
  - "Se não foi você, ignore este e-mail. Sua senha atual continua valendo."
- **O HTML não carrega nada de fora**: sem imagem, sem fonte, estilo só inline
  (CLAUDE.md, armadilha 7, a regra de LGPD).
- `enviar_email` ganha `corpo_html: str | None`, que vira `Body.Html` ao lado do
  `Body.Text`.

### 5.3 · O pedido no banco

Migration (a próxima livre depois da fase 0): tabela `pedido_nova_senha`.

| Coluna | Para quê |
|---|---|
| `id uuid` | chave; entra no HMAC do código |
| `usuario_coordenacao_id uuid` → `usuario_coordenacao`, `ON DELETE CASCADE` | a conta do Ari de Sá, ou nulo |
| `usuario_coordenacao_sas_id uuid` → `usuario_coordenacao_sas`, `ON DELETE CASCADE` | a conta SAS, ou nulo; CHECK `num_nonnulls(...) = 1` |
| `hash_ficha text UNIQUE` | sha256 da ficha do link (32 bytes de `secrets`; com essa entropia, sha256 puro basta) |
| `hash_codigo text` | HMAC do código preso ao `id` do pedido, com chave derivada da `JWT_SECRET_KEY` e raiz própria (`sas/senha/codigo-por-email/v1`), como em `emails_ia.chave_dos_hashes`: o código só tem um milhão de valores, e sem a chave quem lesse o banco não o acha |
| `tentativas int` CHECK 0–5 | gastas no UPDATE condicional, como em `_conferir_codigo` |
| `criado_em`, `expira_em` (15 min) | |
| `usado_em`, `cancelado_em` | uso único; pedir de novo cancela os abertos da conta |

Duas FKs em vez de um par "tipo + id" porque assim o banco garante que a conta
existe. Pedidos com mais de 7 dias são apagados a cada pedido novo; o histórico
fica na auditoria.

### 5.4 · As rotas

Todas em `/auth/`, porque não há sessão (o 401 de lá não desloga ninguém, e
aqui não há quem deslogar).

- **`POST /auth/esqueci`** `{ email }` → **202** `{ "enviado": true }`, sempre.
  - Tetos em memória, contados para qualquer e-mail digitado (exista ou não):
    por IP (10 por hora) e por e-mail (5 por dia, chaveado pelo sha256 do
    e-mail). Passou do teto → 429, que não diz nada sobre a conta existir.
  - Depois da resposta (`BackgroundTasks`): procura a conta na ordem do §2,
    ativa e com `senha_hash`. Achou: cancela os pedidos abertos dela, cria o
    novo, manda o e-mail. Não achou: não manda nada.
  - Auditoria `nova_senha_pedida`, com o e-mail mascarado
    (`emails_ia.mascarar_email`) e se havia conta. Uma sequência de pedidos para
    e-mails inexistentes é o rastro de alguém testando quem tem conta.
- **`POST /auth/esqueci/situacao`** `{ ficha }` → `{ valida, email }`. *(O plano
  dizia `email_mascarado`; ficou o e-mail inteiro, porque quem tem a ficha já
  tem o e-mail na mão — a ficha chegou nele —, e o gerenciador de senhas
  precisa do endereço certo para guardar a nova.)*
  A tela do link pergunta antes de mostrar o campo, para dizer "este link venceu
  ou já foi usado, peça outro" em vez de deixar a pessoa digitar uma senha à
  toa. **Não gasta nada.** Teto por IP.
- **`POST /auth/redefinir`** com `{ ficha, senha_nova }` ou
  `{ email, codigo, senha_nova }`:
  1. acha o pedido (pela ficha, ou pela conta do e-mail → o pedido mais recente
     dela) e a conta;
  2. **valida a senha nova antes de tocar no código**: senha fraca não gasta
     tentativa;
  3. no caminho do código, gasta a tentativa (UPDATE condicional) e compara o
     HMAC com `hmac.compare_digest`;
  4. marca `usado_em` com UPDATE condicional (`usado_em IS NULL`): é o que
     garante o uso único se dois cliques chegarem juntos;
  5. grava `senha_hash` e a geração nova (§3.2), cancela os outros pedidos da
     conta, apaga o cache;
  6. auditoria `senha_redefinida_por_email`, com `via: link | codigo`; e-mail de
     aviso do §4.1.
  - **5 códigos errados matam o código, não o pedido**: o link do mesmo e-mail
    continua valendo até vencer. Quem erra o código cinco vezes está digitando,
    e o link é o caminho que sobra; quem não tem o e-mail não tem o link.
  - Recusas genéricas: "Este link não vale mais. Peça outro." e "Código
    incorreto ou vencido." Teto por IP.

### 5.5 · O link

- `{URL_DO_SITE}/login/redefinir#ficha=…`. A ficha fica **depois do `#`**: o
  browser não manda o fragmento ao servidor, então ela não entra no log do
  nginx nem no Referer.
- **Abrir o link não gasta o pedido.** Antivírus de e-mail corporativo abrem os
  links da mensagem para inspecionar; se abrir gastasse, o link chegaria morto.
  Quem gasta é o "Salvar" (o POST). E, como o fragmento não vai ao servidor, o
  antivírus nem chega a apresentar a ficha.
- A página lê a ficha e a tira da barra de endereço com
  `history.replaceState`, para ela não ficar no histórico nem num print.
- **Configuração nova `URL_DO_SITE`** (ex.: `https://portalsas.online`). O
  `API_BASE_URL` de produção é `…/api`, e derivar o site cortando o sufixo é
  frágil. Em produção, `_validar_configuracao` recusa subir sem ela, sem https
  ou com localhost, como já faz com o CORS (CLAUDE.md, armadilha 3).

### 5.6 · Front

- `Login.tsx`: o texto "Esqueceu a senha? Peça ao administrador…" vira o link
  "Esqueci minha senha". O comentário que diz que não há "esqueci a senha" sai
  junto.
- `/login/esqueci` e `/login/redefinir`: páginas públicas, fora do casco, como
  `/login/escolher`.
- "Não chegou? Veja o spam. Você pode pedir de novo em 1 minuto." O botão de
  pedir de novo espera 60 s, para não estourar o teto por e-mail de quem clica
  várias vezes.

### 5.7 · O que fica como está

- O "Nova senha" do administrador continua, para quem perdeu acesso ao próprio
  e-mail. Para a Juliana, esse caminho é o script no servidor, porque o lado
  SAS não tem tela de contas.

---

## 6 · Fase 3 — Convite em vez de senha entregue *(não decidida)*

Com a fase 2 pronta, criar uma conta pode mandar o mesmo e-mail ("Criar sua
senha") em vez de devolver `senha_inicial` ao administrador. Ele deixa de saber
a senha de todo mundo e de repassá-la pelo canal do colégio. Seria o mesmo
pedido com validade maior (72 h) e texto de boas-vindas. Fica para o usuário
decidir depois das fases 0 a 2.

---

## 7 · Fora, de propósito

- **Cantina** (decisão de 04/12). O desenho serve para ela; falta saber se o
  e-mail de cada conta é uma caixa que alguém da cantina lê.
- **As conexões de IA não caem com a troca de senha.** São credenciais próprias,
  revogáveis em Administração › Conexões de IA (docs/43); derrubá-las a cada
  troca de rotina quebraria integrações legítimas. O e-mail de aviso do §4.1
  passa a dizer "As conexões de IA da sua conta continuam ativas; revise-as em
  Conexões de IA se desconfiar de algo".
- **Segundo fator e bloqueio por conta.** Continuam não existindo
  (`senha_definida.py` explica por que o mínimo é 12).
- **Conferir a senha contra bases de vazamento** (Have I Been Pwned e
  parecidos): é um serviço de terceiro recebendo dado a cada troca, contra a
  regra de LGPD do projeto.

---

## 8 · Armadilhas

1. **Rastreio do SES.** Antes da fase 2, conferir no console que o configuration
   set (`EMAIL_CONFIGURATION_SET`) não tem os eventos de abertura e clique
   ligados. Com e-mail só em texto isso nunca fez diferença; com HTML, o SES
   poria um pixel e faria o link passar por um domínio da AWS. Seria telemetria
   de terceiro (armadilha 7) e quebraria o link.
2. **`Reply-To`.** `enviar_email` põe `ReplyToAddresses` em
   `COORDENADOR_EMAIL`, e o default em `config.py` é o endereço antigo do
   Leonardo, sem o `.br`. Conferir o `.env` de produção.
3. **O 401 em `/auth/` não desloga** (`seNaoAutorizado`). Por isso a troca logada
   mora em `/conta/` e devolve 400 para senha atual errada.
4. **`URL_DO_SITE` no `.env` de produção** (`https://portalsas.online`). Sem
   ela a API **recusa subir** em produção (`_validar_configuracao`): o default é
   `http://localhost:8080`, que só vale em dev. Acrescentar ANTES do deploy.
5. **Dois rails** (`Rail.tsx` e `RailSas.tsx`): botão nos dois.
6. **Ordem da busca por e-mail** igual à do login (§2).
7. **Cache e tetos em memória** dependem de `UVICORN_WORKERS=1` para valer como
   escritos (CLAUDE.md, armadilha 5).
8. **O banco local não tem as senhas de produção.** Verificar com a conta
   `dev@local`, e com `EMAIL_DESTINATARIO_TESTE` preenchido para nenhum e-mail
   sair para fora.

---

## 9 · Como provar cada fase

- **Fase 0**: dois browsers logados na mesma conta; trocar a senha em um; o
  outro cai no login no próximo clique (em até 60 s), e o primeiro continua.
  Desativar uma conta derruba a sessão dela em até 60 s. PostgREST parado
  devolve 503 e não desloga ninguém.
- **Fase 1**: senha atual errada 5 vezes → 429; senha fraca → a mensagem da
  regra; o e-mail de aviso chega; o Leonardo no lado SAS troca a senha do Ari e
  entra com ela nos dois lados.
- **Fase 2**:
  - e-mail existente e inexistente dão a mesma resposta, no mesmo tempo;
  - o link funciona uma vez; aberto por um GET sem POST (o "antivírus"), ainda
    funciona; depois de usado, a tela diz que venceu;
  - o código: 5 erros matam o código (o link segue valendo); código certo
    depois de usar o link é recusado;
  - um e-mail de verdade chega numa caixa do Ari de Sá e numa do iCloud (a da
    Juliana é iCloud), fora do spam, com o botão funcionando.
- Tudo numa stack descartável, como no docs/47, e no browser antes do deploy.

### 9.1 · O que foi provado em 04/12/2026

- **Testes**: backend 3654 passaram (34 pulados), ruff limpo
  (`test_senha_da_coordenacao.py` são ~45 casos, pela camada HTTP); front 1140
  passaram, lint sem erro, typecheck limpo.
- **Stack descartável** (Postgres 16 + PostgREST v12.2.3, projeto compose
  `sas-senha-e2e`, separado do `sas`: o compose da raiz declara `name: sas`, e
  subir outro com ele sequestraria a stack de desenvolvimento). As 86
  migrations sobem; a 0086 desce e sobe limpa. Roteiro pela API com 35
  conferências, 0 falhas: a troca da fase 1 derruba a outra sessão e mantém a
  de quem trocou; link de uso único; código (com espaço no meio) na conta SAS;
  a conta ligada do Leonardo nos dois lados, com a ficha de escolha velha
  recusada; administrador desativando uma conta derruba a sessão na hora.
  **Foi este roteiro que achou o furo do carimbo (§3.2).**
- **Browser** (Chrome headless, 1440×900 e 390×844): "Esqueci minha senha" na
  porta; os dois passos do `/login/esqueci` com o código; o link em
  `/login/redefinir` sai da barra de endereço, mostra a conta, salva, e aberto
  de novo diz que venceu; o diálogo "Trocar senha" no rail troca, e a sessão
  continua depois de recarregar; sem rolagem lateral no celular. Nenhum erro de
  console da feature (os únicos 404 eram do calendário da cantina, porque a
  base descartável não tem cantina).
- **Achado no browser e consertado**: o campo de senha do `EscolhaDeSenha` (a
  "Nova senha" da administração, em produção) usava as classes `.input` e
  `.btn--fino`, que nenhuma folha define, e saía com a cara crua do navegador.
  O diálogo novo herdou isso. Os dois usam agora `.dialog__input` e o
  `.btn--ghost` na altura do campo (`campo.css`).
- **⚠️ A stack descartável estraga o `node_modules` do worktree.** O serviço
  `web` dela roda `npm ci` (Linux) no diretório montado e troca o symlink para
  o `node_modules` do checkout principal por um diretório com binários Linux;
  depois disso o `vitest` do Mac não sobe ("Cannot find native binding"). O
  checkout principal não foi tocado. Conserto: derrubar a stack, apagar o
  diretório do worktree e refazer o symlink.
- **Não provado**: e-mail de verdade numa caixa do Ari de Sá e numa do iCloud
  (precisa do SES de produção), e o Safari do iPhone.

### 9.2 · Visto e deixado de fora

- **`.btn--fino` em mais 8 lugares**: o "Cancelar" dos diálogos da cantina na
  administração (`Administracao/Cantina.tsx`, 4×), da captação (2×), do
  exportar da cantina, e do próprio "Nova senha" (`Contas.tsx`, cujo "Trocar"
  é um `.btn` sem variante). Botões sem fundo nem borda, que funcionam. Não é
  da senha; fica para uma varredura própria.
- **O "Mostrar" da porta** encosta na borda direita do campo de senha. Igual no
  `main`: não veio daqui.

---

## 10 · Registro

| Data | O quê |
|---|---|
| 04/12/2026 | Pedido do usuário: planejar, para coordenadores e administradores do Ari de Sá e do SAS, a troca de senha e depois o "esqueci minha senha" por e-mail. |
| 04/12/2026 | Decidido: "redefinição" é trocar a própria senha logado; link e código no mesmo e-mail; a cantina entrou e depois foi deixada de lado "por enquanto"; derrubar sessões ficou a meu critério, e escolhi o encerramento automático (§3.1). |
| 04/12/2026 | Pedido: "implemente tudo de uma vez". Fases 0, 1 e 2 implementadas; a 3 não, por não estar decidida. O carimbo de horário virou geração de sessão depois que a stack descartável mostrou o empate no mesmo segundo (§3.2). Provas no §9.1. Sem commit e fora de produção. |
