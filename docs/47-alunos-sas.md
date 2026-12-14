# 47 — Alunos SAS

> **Estado em 04/12/2026:** a fundação está **em produção desde 02/12** (PR #132, merge
> `fb4474e`, migration 0083), e **os 283 alunos SAS estão em produção desde 04/12** (PR
> #134, §8.8): 130 na Turma 1 e 153 na Turma 2, ao lado dos 2.202 do Ari de Sá. Em 09/12
> entrou uma aluna que faltava na planilha da coordenação, e a Turma 2 passou a 154. **A
> coordenação SAS entra como a do Ari de Sá, com e-mail e senha, e o Leonardo, que é
> coordenador dos dois lados, escolhe o lado ao entrar** (§10). As contas são a da
> Juliana (e-mail e senha próprios) e a do Leonardo (ligada à conta dele do Ari de Sá).
> Para quem só tem um lado, nada mudou. As
> decisões ficam no §1. A regra de não mostrar mock está no §4, as telas no §5, o que
> falta perguntar no §6 e o registro do que foi dito no §7. O que o código faz está no
> §8, a arquitetura para ligar uma função de um lado no outro no §9, e a porta da
> coordenação SAS (e-mail e senha, e escolha de lado) no §10.
>
> **Em 08/12/2026:** as aulas ao vivo dos alunos SAS e quem entrou em cada uma ganharam
> lugar no banco (§11, migration 0087, PR #141), e o aluno SAS ganhou a **aba Aulas**
> (§12), o calendário dessas aulas com a presença dele. **As duas estão em produção desde
> 09/12**: a carga gravou 273 aulas e 56.718 linhas de presença, e a aba (PR #142) foi
> para o ar no mesmo dia. Em 09/12 veio também a **aba Notas** (§13, PR #143, 0088 e
> carga), em produção desde então.
>
> **Em 10/12/2026:** a coordenação SAS ganhou frequência e simulados (§14):
> Painel, Alunos, Aulas (aba nova), Provas e a ficha do aluno, a partir do desenho
> "Coordenação SAS" do Claude Design. Migration **0089** (uma view), PR #144, **em
> produção desde 10/12** e mergeado em 11/12. No mesmo dia o usuário decidiu
> que **Desafiar, Acompanhar e Intervir são só para notas** (§14.6): a frequência tem
> faixas com nome de faixa, e a recomendação de cada aluno é a faixa da nota do **último
> simulado** que ele fez.
>
> **Em 11/12/2026:** o usuário abriu a camada do **observador** (§15), o ponto focal de
> cada escola parceira, que acompanha os alunos que a escola pôs no programa. As escolas e
> os observadores vêm da planilha "Relação Escola X Alunos": 94 escolas e 94 e-mails de
> observador, e os 284 alunos casam pelo nome. O observador vê só os alunos das linhas
> dele, uma escola por vez, com Painel, Alunos, Aulas e Provas. O desenho foi para o main
> pelo PR #145, e **a implementação veio no mesmo dia** (§15.7): migration **0090**, um
> tipo de sessão novo, quatro rotas, a carga e as telas da coordenação servindo as duas
> pontas. A coordenação ganhou a coluna e o filtro de escola. **Em produção desde 11/12**
> (PR #147): o deploy aplicou a 0090, e a carga gravou 94 escolas, a escola dos 284 alunos
> e 88 contas de observador (§15.10). As senhas ainda não foram entregues, e nenhum
> observador entrou.

## 1 · Decisões

| Decisão | Por quê | Quem |
|---|---|---|
| A plataforma vai atender uma segunda população, os **alunos SAS**, **separada** das turmas do Colégio Ari de Sá | Pedido explícito | Usuário, 01/12 |
| A estrutura é parecida com a do Ari de Sá: há alunos e há coordenadores desses alunos | Pedido explícito | Usuário, 01/12 |
| **A identidade visual é a mesma.** O aluno SAS usa a mesma identidade visual do aluno Ari de Sá, e o coordenador SAS a mesma da coordenação | Pedido explícito | Usuário, 01/12 |
| **Nada que for mock aparece para o aluno SAS.** O exemplo dado é o XP (§4) | Pedido explícito | Usuário, 01/12 |
| ~~**A aba Estudar é igual**, com os mesmos quatro cards e a mesma estrutura~~ (§5.1). Valeu até 11/12 (linha abaixo) | Pedido explícito | Usuário, 01/12 |
| **A aba Estudar do aluno SAS tem só Estatísticas e Horário de estudos.** Banco de questões e Meu progresso saem, e com eles as listas, o treino, a questão em tela cheia e o "Ver as questões" das Estatísticas (§5.1) | Pedido explícito | Usuário, 11/12 |
| **O aluno SAS não tem acesso ao Tio Léo**, o agente de IA (§5.2) | Pedido explícito | Usuário, 01/12 |
| **Hoje, Provas e Jornada não têm nada para o aluno SAS, por enquanto** (§5.3) | Pedido explícito | Usuário, 01/12 |
| **O coordenador SAS tem a mesma divisão em blocos do coordenador Ari de Sá, com dois blocos: Turma 1 e Turma 2** (§5.4) | Pedido explícito | Usuário, 01/12 |
| ~~Os dois blocos têm Painel, Alunos e Provas. Painel e Provas ficam vazios, e Alunos tem só a lista de alunos~~ (§5.4). Valeu até o desenho de 10/12 (§14) | Pedido explícito | Usuário, 01/12 |
| **Fora dos blocos, o coordenador SAS tem Banco, igual ao do Ari de Sá, e Administração, vazia** (§5.4) | Pedido explícito | Usuário, 01/12 |
| **A Administração SAS deixa de ser vazia: tem um card, "Entrar como um aluno"**, e a coordenação SAS só entra como aluno SAS ([docs/49](49-entrar-como-aluno.md)) | Pedido explícito | Usuário, 04/12 |
| **Juliana Garcia é a coordenadora SAS** (§6.5) | Dito pelo usuário | Usuário, 02/12 |
| **Quem é aluno SAS, e em que turma, vem só da planilha da coordenação** ("Programa ITA _ IME - Turmas"). A section e os cursos de turma do Canvas não decidem (§6.12) | Dito pelo usuário | Usuário, 03/12 |
| ~~A coordenação SAS entra pelo Canvas~~. Foi um entendimento errado do pedido, desfeito no mesmo dia (§10.1) | — | Claude, 04/12 |
| **A coordenação SAS é igual à do Ari de Sá: entra com e-mail e senha**, pela mesma tela (§10) | Correção explícita | Usuário, 04/12 |
| **A Juliana entra com o e-mail pessoal dela (`ju***@icloud.com`)** e a senha que o usuário definiu (§10.5) | Escolhido pelo usuário | Usuário, 04/12 |
| **O Leonardo Bruno é coordenador do Ari de Sá e do SAS, e ao entrar escolhe para qual dos dois vai** (§10) | Pedido explícito | Usuário, 04/12 |
| A coordenação do Ari de Sá continua entrando **só por senha**, inclusive o Leonardo: a escolha aparece depois da senha (§10.2) | Mantém a decisão de 04/09 (docs/35 §11.6) | Claude, 04/12 |
| **A presença nas aulas ao vivo vai para o banco, sem tela por enquanto** (§11) | Escolhido pelo usuário | Usuário, 08/12 |
| **É uma carga única:** aula dada depois da carga não entra sozinha (§11.5) | Escolhido pelo usuário | Usuário, 08/12 |
| **O aluno SAS ganha uma aba Aulas**, só dele: o calendário das aulas ao vivo, com a presença (§12). O aluno do Ari de Sá não tem | Pedido explícito | Usuário, 08/12 |
| **Aula em que o aluno entrou leva um check verde**, no celular e no desktop (§12.5) | Pedido explícito | Usuário, 08/12 |
| O desenho é o do projeto "Aulas SAS" no Claude Design, que o usuário montou e mandou implementar; os desvios estão no §12.4 | Pedido explícito | Usuário, 08/12 |
| **O tira-dúvidas aparece no calendário e fica fora da conta da presença** (§12.2) | Veio do desenho | Usuário, 08/12 |
| A aba mostra **só aulas que já aconteceram**: o Canvas não tem aula futura (§12.4) | Não há fonte | Claude, 08/12 |
| **"Sua presença" é a do mês aberto no calendário, em percentual**, e não o "X de Y" do período inteiro (§12.2) | Pedido explícito | Usuário, 11/12 |
| A frequência da coordenação SAS (§14) continua sendo a do período inteiro: o pedido de 11/12 foi sobre a faixa do aluno | Não foi pedido | Claude, 11/12 |
| **A visão do coordenador SAS serve 2026 e 2027** (§14.1, §14.8) | Pedido explícito | Usuário, 09/12 |
| **Faixas de frequência 0–50, 50–70 e 70–100, e o mínimo é 50%** (§14.1) | Pedido explícito | Usuário, 09/12 |
| ~~A recomendação (Intervir, Acompanhar, Desafiar) é por aluno e sai só da frequência nas aulas: as três faixas são as três recomendações~~. Desfeita em 10/12 (linha abaixo) | Pedido explícito | Usuário, 09/12 |
| **Desafiar, Acompanhar e Intervir são só para notas.** A frequência não usa essas palavras: as faixas dela se chamam "abaixo de 50%", "de 50% a 69%" e "70% ou mais" (§14.6) | Correção explícita | Usuário, 10/12 |
| **A recomendação de cada aluno na coordenação é a faixa da nota do último simulado** (7,0 e 5,0, a régua da aba Notas). Lido como o último que ele **fez**, que é o que a capa da aba Notas dele abre (§14.6) | Escolhido pelo usuário | Usuário, 10/12 |
| **Listas de atividades e classificação por assunto ficam fora, por enquanto; ao vivo × gravada fica para decidir** (§14.1) | Pedido explícito | Usuário, 09/12 |
| **A aula distingue "assistiu ao vivo" de "assistiu à gravação"**, com a gravação vista dentro da folha da aula. Em produção desde 14/12, PR #155 ([docs/50 §12](50-plano-gravacao-no-site.md)); as propostas de lá entraram como padrão | Pedido explícito | Usuário, 11/12 |
| O desenho da coordenação é o "Coordenação SAS" do Claude Design, que o usuário montou e mandou implementar; os desvios estão no §14.5 | Pedido explícito | Usuário, 10/12 |
| **O SAS ganha um terceiro perfil, o observador**: o ponto focal de cada escola parceira, que acompanha os alunos dela. O Ari de Sá não tem (§15) | Pedido explícito | Usuário, 11/12 |
| **A escola de cada aluno e os observadores vêm da planilha "Relação Escola X Alunos"** (Estudante, Escola, Email), como a turma vem da planilha das turmas (§15.2) | Pedido explícito | Usuário, 11/12 |
| **Uma escola pode ter mais de um observador** (§15.3) | Dito pelo usuário | Usuário, 11/12 |
| **O observador vê só os alunos das linhas da planilha que têm o e-mail dele**, e não a escola inteira (§15.3) | Escolhido pelo usuário | Usuário, 11/12 |
| As linhas do Colégio Pódion sem e-mail são do mesmo observador das outras linhas da escola (§15.2) | Correção do usuário | Usuário, 11/12 |
| **Quem cuida de várias escolas vê uma escola por vez**, num seletor, como a coordenação escolhe a turma (§15.4) | Escolhido pelo usuário | Usuário, 11/12 |
| **O observador tem Painel, Alunos, Aulas e Provas, e nada mais**: sem Banco, sem "Entrar como um aluno", sem Administração e sem assistente (§15.4) | Escolhido pelo usuário | Usuário, 11/12 |
| **Ele vê a média de todos os alunos SAS como referência, só o número**, sem nome de aluno ou de escola de fora (§15.4) | Escolhido pelo usuário | Usuário, 11/12 |
| **A senha inicial é gerada e entregue por alguém** (o usuário ou a Juliana), e não por convite (§15.5) | Escolhido pelo usuário | Usuário, 11/12 |
| **O observador troca a própria senha e usa o "esqueci minha senha"**, como a coordenação ([docs/48](48-plano-senha-e-recuperacao.md)) (§15.5) | Escolhido pelo usuário | Usuário, 11/12 |
| **O nome do observador ele mesmo preenche, no primeiro acesso** (§15.5) | Pedido explícito | Usuário, 11/12 |
| **A coordenação SAS ganha um filtro por escola** nas telas que já tem (§15.6) | Escolhido pelo usuário | Usuário, 11/12 |
| **O primeiro acesso do observador pede o nome, e a foto é opcional**; a troca de senha não é obrigatória (§15.5) | Escolhido pelo usuário | Usuário, 11/12 |
| **A turma aparece para o observador como coluna e filtro**, porque os alunos de uma escola estão nas duas turmas (§15.4, §15.7) | Escolhido pelo usuário | Usuário, 11/12 |
| **Toda entrada do observador vai para a auditoria** (§15.5) | Escolhido pelo usuário | Usuário, 11/12 |
| **A coordenação SAS entra como um observador, como entra como um aluno**: só leitura, uma hora, auditado, sem contar como acesso dele (§15.11) | Pedido explícito | Usuário, 11/12 |
| O resto do que os alunos SAS e os coordenadores deles vão ter será definido aos poucos | Ainda não foi definido | Usuário, 01/12 |

"Mesma identidade visual" significa os mesmos papéis de cor `--sas-*` (`papeis.css`), a
mesma tipografia, os mesmos componentes e a mesma régua
([brief-claude-design-coordenacao.md](brief-claude-design-coordenacao.md)). Uma tela só é
igual quando isso foi dito, e por enquanto foi dito da Estudar do aluno e do Banco da
coordenação (§5).

## 2 · Vocabulário

A partir daqui, "SAS" tem dois sentidos no projeto:

- **A plataforma.** É o repositório `sas`, o domínio `portalsas.online`, os tokens `--sas-*`
  e o próprio nome do produto. Vale para as duas populações. O prompt do Tio Léo já usa o
  nome nesse sentido: "XP, liga, esquadrilha, conquistas e extrato de pontos NÃO existem no
  SAS" ([api/app/chat/prompt_aluno.py:29](../api/app/chat/prompt_aluno.py#L29)).
- **Os alunos SAS.** É a população nova, assunto deste documento.

"Ari de Sá" é a população que já está na plataforma: as turmas ITA/IME do Colégio Ari de
Sá, que são 3º ano e cursinho, 1º ano e 2º ano
([docs/44](44-plano-turmas-1o-2o-ano.md)).

"Tio Léo" também tem dois sentidos:

- **O agente de IA**, o chat mentor do aluno. É dele que trata a decisão do §5.2.
- **A régua pedagógica do colégio**, que aparece como "Tio Leo" ao lado das réguas de ITA
  e de IME (por exemplo, "Na régua Tio Leo, a média que conta é…" na Hoje). Ela não é o
  agente, e o §5.2 não a tira. Se ela vale para o aluno SAS é uma pergunta à parte (§6.2).

**Proposta, ainda sem aprovação:** nenhum nome novo de código ou de schema usa `sas`
sozinho para se referir à população nova. Quem chegar depois vai ler `escola = 'sas'` ou
`eh_sas` como "da plataforma". O nome da dimensão e dos valores fica para depois da
resposta ao §6.1.

## 3 · O que a plataforma assume hoje

Hoje tudo parte da premissa de que existe uma escola só. Os pontos abaixo dependem dessa
premissa. Eles foram levantados para orientar as perguntas do §6, e não decidem nada.

- **As turmas vêm do Canvas do Ari de Sá.** O modelo conhece a série por meio de
  `curso_canvas (ano_letivo_id, serie, canvas_course_id)` (migration 0078,
  [docs/44 §3](44-plano-turmas-1o-2o-ano.md)). Não existe escola nem rede acima da série.
- **O aluno entra pelo Canvas** ([docs/44 §2](44-plano-turmas-1o-2o-ano.md)). Um aluno SAS
  que não esteja nesse Canvas vai precisar de outra forma de entrar.
- **Existem dois tipos de sessão, aluno e coordenação.** Se o aluno SAS ou o coordenador
  SAS virarem um tipo de sessão novo, em vez de aluno ou coordenador com escopo, os três
  pontos de quebra de [docs/38 §1.1](38-plano-cantina.md) passam a valer. Eles são
  pré-requisito, não faxina.
- **Os dados são de menores de idade (LGPD).** Hoje nenhum coordenador vê uma população
  que não é a sua, porque só existe uma. Com duas, cruzar as populações exige uma decisão
  explícita.
- **As réguas são ITA e IME** ([docs/44 §1](44-plano-turmas-1o-2o-ano.md)). Não se sabe se
  o aluno SAS mira o mesmo alvo.

## 4 · Nada de mock para o aluno SAS

Para o aluno Ari de Sá nada muda. O mock continua na tela, com a tarja MOCK, que aparece em
produção desde 04/09 ([docs/35 §10](35-plano-correcoes.md)).

### 4.1 · O que conta como mock

O inventário da área do aluno classifica cada fonte de dado em um de três estados: `real`,
`sem-rota` e `mock`. O inventário é
[web/src/dados/aluno/registro.ts](../web/src/dados/aluno/registro.ts), e o
[docs/30](30-estado-da-implementacao.md) é gerado a partir dele. Para o aluno, `sem-rota`
também é número inventado, e a própria tarja diz isso: "número de exemplo: o dado existe no
servidor e ainda não chega nesta tela". **Por isso a regra vale para os dois estados: o
aluno SAS só vê fonte `real`.**

### 4.2 · O que sai hoje

No `main` de 01/12 são 11 fontes, 10 `mock` e 1 `sem-rota`:

| Fonte | Estado | Onde aparece | No aluno SAS |
|---|---|---|---|
| `xp` | mock | casco (topo e coluna direita), Extrato de XP, Liga | Sai do topo e da coluna direita |
| `extratoXp` | mock | Extrato de XP, Tio Léo (artefato) | A tela Extrato de XP sai, junto com a rota e o link. O Tio Léo inteiro sai (§5.2) |
| `liga` | mock | Liga, Jornada, casco (coluna direita) | A tela Liga sai, e o widget sai da coluna direita |
| `esquadrilha`, `conquistas`, `depoimentos` | mock | Jornada | Saem junto com a Jornada inteira (§5.3) |
| `acertoPorAssunto` | mock | Resumo do treino | O bloco sai do resumo |
| `escolhaDaFilaDeTreino` | mock | Sessão de treino | Ver §4.3 |
| `importanciaDoAssunto` | mock | Sessão de treino (origem `assunto`) | Ver §4.3 |
| `ganchoDeRetorno` | mock | Login | Ver §4.3 |
| `meusErros` | sem-rota | Estudar (o link "Revisar os N erros"), Sessão de treino (origem `erros`) | O link e a origem `erros` saem até a rota existir (§5.1) |

### 4.3 · Onde não basta esconder

- **A fila de treino.** As questões são reais. O que é mock é o critério que escolhe e
  ordena as questões (`escolhaDaFilaDeTreino`) e, no treino por assunto, o fixture
  `ASSUNTOS` (`importanciaDoAssunto`). Esconder o critério deixa a sessão sem ordem, então
  o aluno SAS precisa de um critério real. O docs/30 já registra dois candidatos: a matéria
  mais distante do corte, e o índice de importância real que `/banco/estatisticas` devolve.
  A decidir.
- **O login.** O gancho de retorno aparece antes do login, quando o servidor ainda não sabe
  se a pessoa é aluno SAS ou aluno Ari de Sá. Se a porta for a mesma (§6.7), há dois
  caminhos: o gancho sai para todos, ou a população passa a ser conhecida antes do login,
  com outro domínio ou outra rota.
- **O que fica no lugar do que sai (proposta).** Nada: nem zero, nem "em breve", nem
  cadeado. Zero também é número inventado, e "em breve" promete algo que ninguém decidiu
  fazer.

### 4.4 · Como a regra entra no código (proposta)

- A decisão lê `estadoDaFonte` do `registro.ts`, a mesma linha que a tarja lê, e nunca uma
  lista separada do que "o SAS não vê". Assim, uma fonte que vira `real` passa a aparecer
  sozinha para o aluno SAS. Uma fonte nova já nasce escondida, porque o `costura.test.ts`
  obriga todo hook a ter registro.
- A regra falha fechada. Se não dá para saber a população do aluno, a tela trata o aluno
  como SAS e esconde. Esconder um mock de um aluno Ari de Sá custa menos do que mostrar um
  mock a um aluno SAS.
- O Tio Léo fica fora desta regra porque o aluno SAS não o tem (§5.2). Para o aluno Ari de
  Sá, ele já cumpre a regra: o prompt do aluno proíbe falar de XP, liga, esquadrilha,
  conquistas e extrato, e os roteiros do aluno repetem a proibição (conferido em 01/12).
- Coordenação: nenhuma tela da coordenação usa mock hoje. Uma busca por "mock" em
  `web/src/telas/` fora de `telas/Aluno/` acha só um comentário, em `AlunoFicha.tsx`
  (01/12). A regra foi dita para o aluno. Se valer também para o coordenador SAS, hoje não
  há nada a esconder.

## 5 · Tela por tela

### 5.1 · Aluno: a Estudar, com dois cards

**Desde 11/12 o aluno SAS vê só Estatísticas e Horário de estudos.** Banco de questões e
Meu progresso saíram a pedido do usuário. Eles são a capacidade `aluno.banco`, só do Ari de
Sá (§9.1), e com eles saem tudo o que é o banco do lado do aluno:

- as rotas `/estudar/banco`, `/estudar/progresso` e `/estudar/listas`, a questão em tela
  cheia (`/questao/:id`) e o treino (`/treino/*`). Quem digita o endereço volta para
  `/estudar`;
- nas Estatísticas, o botão "Ver as questões deste assunto" e o toque na coluna do gráfico,
  que levavam ao Banco. A ficha do assunto continua lá, sem a ida ao Banco;
- no servidor, `GET /banco/estudo`, `PUT /banco/estudo/{id}` e `GET /banco/progresso`, que
  são o dado pessoal do aluno no acervo, passam a exigir `aluno.banco` e recusam o SAS com
  403. As rotas de questão e de lista (`/banco/questoes`, `/banco/listas`) continuam no
  `get_current_user`, porque a coordenação também as usa.

Com dois cards, a grade 2×2 do desktop vira uma linha só.

Até 11/12 eram os mesmos quatro cards do Ari de Sá, na mesma ordem e com o mesmo desenho
([web/src/telas/Aluno/Estudar.tsx](../web/src/telas/Aluno/Estudar.tsx)):

| Sobretítulo | Card | O que mostra | Fonte |
|---|---|---|---|
| MATERIAL | Banco de questões | Quantas questões de prova do ITA e do IME existem | `progressoDoBanco` (real) |
| DIAGNÓSTICO | Estatísticas | "O que mais cai em cada assunto, ano a ano" | Texto fixo, sem dado |
| VOCÊ | Meu progresso | Quantas questões o aluno marcou, do total | `progressoDoBanco` (real) |
| QUANDO | Horário de estudos | O próximo bloco da semana que o aluno montou | `horarioEstudos` (real) |

Os quatro cards são reais, então não entram em conflito com o §4. Na mesma tela, porém,
duas coisas saem para o aluno SAS por causa do §4:

- **O link "Revisar os N erros dos seus simulados"**, embaixo dos cards. A contagem é mock
  (`meusErros`, `sem-rota`), e o próprio código diz isso
  ([Estudar.tsx:128-132](../web/src/telas/Aluno/Estudar.tsx#L128-L132)). O link volta
  quando existir `GET /me/erros`. Ele não é um dos quatro cards, mas fica na mesma tela.
- **A coluna direita inteira.** A coluna é do casco
  ([CascoAluno.tsx](../web/src/telas/Aluno/CascoAluno.tsx)), não da aba, e aparece em
  todas as telas. XP e Liga saem pelo §4. Sequência e Próximo simulado são reais, mas falam
  de prova e saem pelo §5.3. Sem nenhum widget, a coluna não aparece.

~~O número do card Banco de questões e o texto "do ITA e do IME" dependem do banco que o
aluno SAS vai usar (§6.6).~~ O card saiu em 11/12.

### 5.2 · Aluno: sem Tio Léo

O agente de IA não existe para o aluno SAS. Para o aluno Ari de Sá, nada muda.

- **Na tela.** A única entrada do Tio Léo na área do aluno é o botão flutuante do casco, no
  canto inferior direito de todas as telas (`FabTioLeo`, montado por `TioLeoComLimite` em
  [CascoAluno.tsx:216](../web/src/telas/Aluno/CascoAluno.tsx#L216)). Uma busca em
  `web/src/telas/Aluno/` não encontrou outra forma de abri-lo (01/12). Para o aluno SAS, o
  botão não é montado, e a folha da conversa e os cartões vão junto.
- **No servidor (proposta).** Esconder o botão não basta. As rotas do chat
  ([api/app/chat/rotas.py](../api/app/chat/rotas.py)) precisam recusar a sessão de um aluno
  SAS com 403. Com o botão escondido e a rota aberta, qualquer pessoa com o token chega ao
  agente, e cada mensagem é uma chamada paga à OpenAI. O projeto já teve uma
  vulnerabilidade desse tipo, com uma sessão que não devia chegando ao chat
  ([docs/38 §1.1](38-plano-cantina.md)).
- **Na dúvida, sem Tio Léo.** Como no §4.4, se não dá para saber a população do aluno, ele
  não vê o agente.
- **O MCP não é outro caminho até o agente:** só a coordenação conecta uma IA à plataforma
  ([docs/43](43-plano-ferramentas-e-mcp.md), "Quem conecta uma IA ao MCP").
- **O que é IA mas não é o agente.** A Hoje mostra o `insight`, uma lista de tópicos gerada
  por IA sobre o ciclo mais recente (`GET /me/insight`). Ele não é o Tio Léo, e a decisão
  não diz se sai junto (§6.10). Como o `insight` fica na Hoje, hoje ele sai pelo §5.3. A
  pergunta só volta quando a Hoje tiver alguma coisa.

### 5.3 · Aluno: Hoje, Provas e Jornada vazias, por enquanto

As três abas não têm nada para o aluno SAS. "Por enquanto" quer dizer que elas voltam
quando o usuário disser o que entra nelas, e então ganham uma subseção aqui. O resto desta
subseção é proposta: é o que "não tem nada" exige da tela para não sobrar buraco.

- **As abas não aparecem no menu.** Uma aba vazia promete o que não tem, o mesmo motivo do
  "nada no lugar" do §4.3. Hoje o menu é uma lista fixa de quatro destinos, `DESTINOS` em
  [CascoAluno.tsx:53-58](../web/src/telas/Aluno/CascoAluno.tsx#L53-L58). Para o aluno SAS
  ele tem um destino só, Estudar. Como as abas voltam, a lista passa a depender da população
  em vez de perder itens.
- **Estudar vira a tela inicial.** A Hoje é a rota `/`, onde o aluno cai depois do login.
  Para o aluno SAS, `/` leva a `/estudar`.
- **Os endereços diretos também levam a `/estudar`.** Não basta tirar a aba do menu: o aluno
  que digita `/provas`, `/jornada`, `/liga` ou `/cantina`, ou abre um link antigo, não pode
  cair numa tela que não é dele.
- **A coluna direita sai inteira** (§5.1). Sequência ("simulados sem faltar") e Próximo
  simulado são dados de prova. Sem a aba Provas, a Sequência mostraria "0", porque o widget
  desenha `?? 0`, e esse zero não diz nada ao aluno. O Próximo simulado já some sozinho sem
  dado. Os indicadores de Sequência e XP da barra de topo do celular saem pelo mesmo motivo.
- **Vão junto com a Hoje:** a missão do dia, que é o destaque da Hoje
  ([docs/24 §7.1](24-jornada-do-aluno.md)); o card da cantina, que é a única forma de chegar
  à cantina; e o `insight` (§5.2).
- **O aviso push da missão do dia não vai para o aluno SAS.** O cron dispara às 15h20
  ([docs/45](45-plano-notificacao-push.md)), e para o aluno SAS o aviso apontaria para uma
  missão que não existe.

### 5.4 · Coordenação: blocos Turma 1 e Turma 2

Hoje o menu do coordenador Ari de Sá tem um bloco por série: "3º e cursinho", "1º ano" e
"2º ano". Cada bloco tem Painel, Alunos e Provas e pode ser recolhido, e Banco e
Administração ficam fora dos blocos ([docs/44 §1](44-plano-turmas-1o-2o-ano.md)). O
coordenador SAS tem a mesma divisão, com dois blocos: **Turma 1** e **Turma 2**. Cada um
tem as mesmas três abas:

| Aba | Coordenador Ari de Sá | Coordenador SAS |
|---|---|---|
| Painel | Painel com três cartões e a faixa de decisão | **Vazia** |
| Alunos | Quatro cartões de recorte, filtros (recorte, busca, turma, sede) e uma tabela com médias, trajetória, zona, tendência, perfil e direitos. Cada linha abre a ficha do aluno ([Alunos.tsx](../web/src/telas/Alunos/Alunos.tsx)) | **Só a lista de alunos** |
| Provas | As provas do bloco | **Vazia** |

> **Desde 10/12 (§14)** a tabela acima é histórica do lado SAS: Painel, Alunos e Provas
> têm frequência e simulados, e entra uma quarta aba, **Aulas**.

Fora dos blocos:

| Aba | Coordenador SAS |
|---|---|
| Banco | **Igual ao do Ari de Sá**: questões, estatísticas e "Minha lista" ([web/src/telas/Banco/](../web/src/telas/Banco/)) |
| Administração | **Um card: Entrar como um aluno** ([docs/49](49-entrar-como-aluno.md)). Era vazia até 04/12 |

O Banco igual não leva dado de aluno do Ari de Sá ao coordenador SAS (conferido em 01/12).
A tela mostra a questão e as estatísticas dos vestibulares, não o desempenho de aluno. As
listas pertencem a quem está logado, porque o dono sai do JWT, e saem em PDF ou Word, sem ir
para aluno nenhum.

Diferente da área do aluno (§5.3), aqui as abas vazias aparecem no menu, porque foi o que o
usuário pediu. Propostas:

- **Aba vazia diz que está vazia.** Ela mostra o título e uma frase dizendo que ainda não há
  nada nela. Uma página em branco parece defeito, e cartão ou número zerado é número
  inventado (§4).
- **"Só a lista".** Ficam o nome e a foto de cada aluno. Saem os cartões de recorte, os
  filtros que dependem de nota e as colunas de desempenho, porque o SAS ainda não tem prova
  que as alimente. O que mais fica (busca, matrícula, e-mail, a ficha ao clicar) é o §6.14.

A divisão esbarra em quatro pontos do código atual:

1. **O bloco é um número de série fixo, de 1 a 3, gravado em três tabelas.**
   `curso_canvas.serie`, `ciclo.serie` e `turma.serie_do_curso` têm `CHECK (… IN (1, 2,
   3))` ([api/migrations/0078](../api/migrations/0078_serie_do_curso_e_do_ciclo.sql)), e o
   front repete a regra em `SerieDoBloco = 1 | 2 | 3`
   ([web/src/dominio/blocos.ts](../web/src/dominio/blocos.ts)). Gravar a Turma 1 do SAS
   como série 1 faria o sistema ler essa turma como o 1º ano do Ari de Sá, e ela entraria
   no bloco errado sem erro nenhum. O bloco tem de deixar de ser "a série" e passar a ser
   uma coisa própria, que caiba nas duas populações. Como fazer isso depende do §6.1.
2. **Endereço sem prefixo é o bloco do 3º.** Com `SERIE_PADRAO = 3`, `/alunos`, `/provas` e
   as fichas sem prefixo caem em "3º e cursinho". Para o coordenador SAS, nenhum endereço
   pode cair num bloco do Ari de Sá.
3. **"Turma" já é o nome de outra coisa no schema.** A tabela `turma` é a section do Canvas
   ("3o ITA AD", "PB", "Escolas Parceiras SAS"), um nível abaixo do bloco. A Turma 1 do SAS
   fica no nível do bloco. **Proposta:** a tela diz "Turma 1" e "Turma 2", como o usuário
   disse, e o código e o schema usam o nome do nível do bloco (hoje `serie`), nunca `turma`.
4. **O assistente da coordenação conhece três blocos.** O prompt diz "três blocos que NÃO
   se misturam" ([api/app/chat/prompt.py:18](../api/app/chat/prompt.py#L18)). Se o
   coordenador SAS tiver o assistente (§6.13), o prompt precisa saber em que bloco ele está.

## 6 · Perguntas em aberto

### 6.1 · O que quer dizer "separado"?

Há duas leituras, e todo o resto depende de qual delas vale:

- **Instância separada.** Outro banco e outro deploy, com o mesmo código. Os dados não se
  misturam por construção, mas tudo que é compartilhado (banco de questões, acervo,
  taxonomia) teria de ser copiado ou sincronizado, e cada deploy passa a ser dois.
- **A mesma instância com uma dimensão nova** (escola, rede ou programa) que separa dados e
  acesso. O que é comum continua compartilhado de graça. Em compensação, cada consulta e
  cada rota precisam respeitar o escopo, e um filtro esquecido mostra a um coordenador os
  alunos da outra população.

Se os dados nunca podem se misturar, por contrato ou porque os donos são diferentes, a
primeira leitura é a mais forte. Se o banco de questões e o acervo forem os mesmos, a
segunda custa menos.

**Implementado em 01/12 pela segunda leitura** (§8), porque o Banco é o mesmo dos dois
lados. A confirmar com o usuário: se a resposta for "outra instância", o que foi feito
continua valendo dentro dela, e só a coluna `populacao` perde o sentido.

### 6.2 · Quem são os alunos SAS?

São escolas parceiras da rede, uma turma própria ou outra coisa? Quantos alunos, de que
séries, com que alvo (ITA/IME ou outro vestibular)? E a régua do colégio ("Tio Leo", §2)
vale para eles?

**Uma pista que já está no banco:** o curso de simulados do 3º (577) tem uma section
chamada **"Escolas Parceiras SAS"**. No banco local de 01/12 ela tem 180 alunos em 2026; o
de produção pode ter outro número. Hoje esses alunos estão no bloco "3º e cursinho": a
coordenação do Ari de Sá os vê, eles entram nas médias, nos percentis e nos histogramas
das provas, entram na plataforma pelo Canvas e veem a área do aluno Ari de Sá, com mock e
com Tio Léo. **Os alunos SAS são esses?** Se forem, separar quer dizer tirá-los do bloco e
das estatísticas do Ari de Sá, e o login pelo Canvas (§6.4) já funciona.

### 6.3 · De onde vêm os dados deles?

Do mesmo Canvas, em outros cursos? De outra instância do Canvas? De planilha, ou de outro
sistema?

**Resposta parcial (03/12):** a lista de alunos e a turma de cada um vêm **só da planilha
da coordenação** (§6.12). A conta de cada aluno, por onde ele entra (§8.2), está no mesmo
Canvas do Ari de Sá. Falta dizer de onde virão as notas e as provas, quando existirem.

### 6.4 · Como o aluno SAS entra na plataforma?

Pelo Canvas, como o aluno Ari de Sá, ou por outro meio?

**Resposta (03/12): pelo Canvas.** Os 283 alunos da planilha têm conta no mesmo Canvas do
Ari de Sá, com senha do próprio Canvas e o CPF como login (conferido pelo dígito
verificador). O login do SAS acha o aluno pelo `canvas_user_id` (§8.2), e é por ele que a
carga casa cada aluno (§8.8). Três dos 283 nunca entraram no Canvas: vão estar cadastrados,
mas só entram quando tiverem acesso lá.

### 6.5 · Quem são os coordenadores SAS?

Algum coordenador vê as duas populações? Quem administra os acessos de cada lado? Hoje os
papéis são três ([docs/19](19-roadmap.md)). A Administração do coordenador SAS não
administra acesso (§5.4; desde 04/12 ela só tem o "Entrar como um aluno"), então quem cria e remove o acesso dos coordenadores e dos alunos SAS precisa ser
outra pessoa: o administrador da plataforma, por exemplo.

**Resposta parcial (02/12):** a coordenadora SAS é a **Juliana Garcia**. Falta dizer se há
outros. Disso saem duas consequências para o código:

- **A conta dela vai em `usuario_coordenacao_sas`** (§8.1), e não em `aluno`. Se o e-mail
  dela também estiver em `usuario_coordenacao`, ela entra como coordenadora do Ari de Sá,
  porque, quando o e-mail está nos dois lados, vale o do Ari de Sá (§8.2). No banco local
  ela não está em nenhuma das duas tabelas. Produção não foi consultada.
- **No Canvas, ela aparece como aluna.** A conta dela (`user_id` 6145) é monitora
  (`TaEnrollment`) em todos os cursos SAS, os do 1º semestre ("2026 SAS ITA/IME …
  (TURMA 1)" e "(TURMA 2)") e os do 2º ("… (2º SEMESTRE)"), e também tem **matrícula de
  aluno** (`StudentEnrollment`) no 581 e no 691–693. Uma lista de alunos SAS montada só por
  `StudentEnrollment` a inclui. A importação tem de excluí-la, por uma lista explícita ou
  recusando quem também tem `TaEnrollment` ou `TeacherEnrollment` ativo nos cursos SAS.

**Em 03/12** a lista de 03/12 já a separa dos alunos (§8.8). Ficava faltando dizer qual
e-mail ela usaria para entrar, já que a conta do Canvas dela tem dois.

**Resposta (04/12): o e-mail pessoal dela (`ju***@icloud.com`)**, com e-mail e senha como a
coordenação do Ari de Sá (§10). Há um segundo coordenador SAS, o **Leonardo Bruno**, que
também é coordenador do Ari de Sá: a conta SAS dele é ligada à do Ari de Sá, e ele escolhe
o lado ao entrar (§10.2). Quem cria e desativa essas contas continua sendo quem administra a
plataforma, por script (§10.5).

### 6.6 · O que é comum e o que é de cada lado?

Os itens a considerar são banco de questões, acervo, lembretes por e-mail, notificação
push, horário de estudos e cantina. A cantina é física, do colégio, e provavelmente não se
aplica. O Tio Léo já está decidido: o aluno SAS não o tem (§5.2). O Banco é igual para o
aluno SAS (a Estudar, §5.1) e para o coordenador SAS (§5.4), o que sugere um banco de
questões comum. Isso pesa a favor da segunda leitura do §6.1. Falta confirmar se o
conteúdo também é o mesmo.

### 6.7 · O endereço é o mesmo?

O aluno SAS entra em `portalsas.online` ou em outro domínio? A resposta decide também o
gancho do login (§4.3).

### 6.8 · A marca é a mesma?

A identidade visual é igual (§1), mas o canto da tela mostra o logo do Colégio Ari de Sá e
"Área do estudante", e a aba do navegador mostra "SAS · Colégio Ari de Sá". O aluno SAS vê
essa marca ou outra?

### 6.9 · Qual critério real ordena a fila de treino do aluno SAS?

Ver §4.3.

### 6.10 · O insight de IA da Hoje também sai?

O aluno SAS não tem o Tio Léo (§5.2). Os tópicos gerados por IA sobre o ciclo, na Hoje,
são outra peça: um texto pronto, sem conversa. Eles saem junto?

### 6.11 · O que separa a Turma 1 da Turma 2?

É a série, o turno, a escola parceira ou outra coisa? As duas fazem as mesmas provas? No
Ari de Sá, o 1º e o 2º ano nunca aparecem juntos porque fazem provas diferentes.

**O que as aulas mostram (04/12, §11.2), sem responder a pergunta inteira:** no 1º
semestre cada turma tinha os seus cursos no Canvas, com o mesmo professor e a mesma
sequência de conteúdo em horários diferentes (Matemática da Turma 1 às 15h50, da Turma 2
às 17h30, nos mesmos dias). No 2º semestre as turmas foram juntadas: uma sala por aula,
para as duas. O conteúdo, então, é o mesmo; o motivo da separação continua em aberto.

### 6.12 · De onde vem a Turma de cada aluno?

É uma section do Canvas, um curso, uma planilha ou uma escolha do coordenador?

**Resposta (03/12): só a planilha da coordenação vale.** A planilha "Programa ITA _ IME -
Turmas" tem duas colunas, estudante e turma: são 283 alunos, 130 na Turma 1 e 153 na Turma
2. Ela decide quem é aluno SAS e em que turma ele está. O Canvas entra só com a conta do
aluno, que é por onde ele faz login (§8.2).

A planilha foi conferida em 03/12 contra os cursos do Canvas com publicação automática de
aula (581 e 691–693, [docs/19](19-roadmap.md)), que têm 292 contas com matrícula de aluno.
O que a decisão muda:

- **8 contas com matrícula de aluno ficam de fora**, porque não estão na planilha. Sete
  não têm atividade nos cursos do 2º semestre desde agosto ou antes. Uma entrou em 25/08 e
  segue ativa. Além delas, a coordenadora também tem matrícula de aluno (§6.5).
  **Em 09/12 a coordenadora confirmou que essa conta ativa é de uma aluna da Turma 2**,
  que entrou no programa em setembro e só faltou na planilha. Ela entrou pela carga
  (§8.8).
- **A turma do Canvas não vale.** A section do 581 ("TURMA 1" ou "TURMA 2") e os cursos do
  1º semestre, um por turma e matéria, concordam com a planilha em quase todos os alunos,
  mas não em dois: um que o Canvas deixa sem turma e um que o Canvas põe na Turma 1 e a
  planilha na Turma 2. Nos dois, vale a planilha. Os cursos do 2º semestre têm uma
  section só e não dizem turma nenhuma.
- **A planilha não tem id nem e-mail**, então o casamento com a conta do Canvas é pelo
  nome. Sem acento, maiúscula e espaço extra, 282 nomes batem exatamente. Um aluno tem nome
  diferente nas duas fontes, e o par foi feito à mão, porque não existe no Canvas conta com
  o nome da planilha. A importação vai precisar de um jeito de registrar pares assim, ou a
  planilha precisa trazer o SIS id ou o id do Canvas.
- **Eles não são os alunos da section "Escolas Parceiras SAS" (§6.2).** Nenhuma das 292
  contas está na tabela `aluno` do banco local, e aqueles estão. Se isso se confirmar em
  produção, o aviso do §8.4 não vale para eles.

Na conta do Canvas desses alunos, o e-mail costuma ser o da coordenação de uma escola,
repetido em várias contas da mesma escola. Pode ser uma pista para a §6.2 e a §6.11.

A exportação do Canvas com a planilha aplicada (nome, e-mail, turma e o que o Canvas
dizia) fica em `exportacoes/`, fora do git e do deploy pelo `.gitignore`, porque são dados
de menores. `exportacoes/aplicar_planilha.py` refaz o casamento.

### 6.13 · O coordenador SAS tem o assistente de IA da coordenação?

A decisão do §5.2 é só sobre o aluno.

### 6.14 · O que entra na lista de alunos da coordenação SAS?

> **Respondida pelo desenho de 10/12 (§14.2):** busca por nome, frequência, faixa de
> frequência, última aula e simulados, e a linha abre a ficha.

Além do nome e da foto: tem busca por nome? Mostra matrícula, e-mail ou data de entrada?
Clicar num aluno abre a ficha dele? Se abrir, a ficha de hoje é quase toda desempenho, e
sem prova ela também ficaria vazia.

## 7 · Registro

Tudo o que o usuário disser sobre o assunto, na ordem em que foi dito.

| Data | O que foi dito |
|---|---|
| 01/12/2026 | Abertura. Hoje a plataforma tem 1º, 2º e 3º ano e cursinho, e apesar do nome *portalsas*, essas turmas são do Ari de Sá. O usuário quer fazer, separadamente mas com estrutura parecida, os **alunos SAS**. O que esses alunos e os coordenadores deles vão ter será contado aos poucos. Desde já, o front (a estrutura visual) é o mesmo: a identidade visual do aluno Ari de Sá e do aluno SAS é igual, e a dos coordenadores também. O objetivo declarado é ajustar a infraestrutura para suportar mais complexidade. |
| 01/12/2026 | Para os alunos SAS, nada que for mock deve aparecer. Para os alunos Ari de Sá, uma parte do XP, por exemplo, é mockada, e esse é um exemplo do que não deve aparecer para os alunos SAS. |
| 01/12/2026 | Para os alunos SAS, a aba Estudar é exatamente igual, com os mesmos 4 cards e a mesma estrutura. O usuário mostrou uma captura da `/estudar` em produção: Banco de questões, Estatísticas, Meu progresso e Horário de estudos, com Sequência, XP (MOCK) e Liga (MOCK) na coluna direita. |
| 01/12/2026 | Os alunos SAS não terão acesso ao Tio Léo, o "agente de IA". |
| 01/12/2026 | Para os alunos SAS, as abas Hoje, Provas e Jornada não têm nada, por enquanto. |
| 01/12/2026 | O coordenador SAS vai ter, como os coordenadores do Ari de Sá, a divisão por turma, com Turma 1 e Turma 2. No Ari de Sá a divisão é outra: 1º, 2º e 3º ano mais cursinho. |
| 01/12/2026 | A Turma 1 e a Turma 2 têm as abas Painel (que fica vazia), Alunos (que tem só a lista de alunos) e Provas (que fica vazia). |
| 01/12/2026 | Além disso, a coordenação SAS tem a aba Banco, igual à do Ari de Sá, e a aba Administração, que fica vazia. |
| 01/12/2026 | O usuário vai dizer de onde vêm a lista de alunos e a de coordenadores, o que responde às perguntas §6.3, §6.4, §6.5 e §6.12. |
| 01/12/2026 | O usuário pediu para implementar o front e o back, e não só o doc. |
| 01/12/2026 | O usuário pediu para pensar, em paralelo, a melhor infra para aproveitar o código e ser fácil ativar funções de um lado no outro quando for pertinente (§9). |
| 02/12/2026 | A Juliana Garcia é a coordenadora SAS. Ela tinha aparecido na lista de alunos dos cursos SAS do Canvas, porque a conta dela tem matrícula de aluno nesses cursos, além de monitora (§6.5). |
| 03/12/2026 | O usuário pediu para comparar a exportação do Canvas com a planilha "Programa ITA _ IME - Turmas", como conferência, e depois decidiu: "obedeça somente a planilha". |
| 03/12/2026 | A lista de pessoas do SAS é `exportacoes/acessos-alunos-sas-2026-12-03.json` (fora do git): os 283 alunos da planilha, já casados com a conta do Canvas, e a coordenadora (§8.8). |
| 04/12/2026 | Perguntado qual e-mail a Juliana usa, o usuário respondeu que quer ver comigo para **o login ser pelo Canvas, igual é o do aluno SAS**. Autorizou subir a carga ("pode subir!!!"). |
| 04/12/2026 | "O leonardobruno é coordenador dos dois, então assim que ele logar na plataforma, deve aparecer para ele se ele quer ir para o Ari ou para o SAS" (§10). |
| 04/12/2026 | Perguntado qual a senha da Juliana, e respondido que ela entrava pelo Canvas: "não não. Coordenação SAS é igual do Ari. Entra com e-mail e senha" (§10.1). O e-mail é o e-mail pessoal dela (`ju***@icloud.com`), e a senha foi o usuário quem deu. |
| 04/12/2026 | "Na aba de administração quero que tenha um card para 'Entrar como um aluno' […] claro que o coordenador sas só pode acessar contas de alunos sas, e igualmente com o ari." A Administração SAS deixa de ser vazia ([docs/49](49-entrar-como-aluno.md)). |
| 04/12/2026 | "Para os alunos SAS, ele só tem aula online no Canvas": o usuário pediu os cursos onde as aulas são dadas e perguntou se o Canvas tem relatório de presença. Depois pediu para catalogar as aulas em aulas da Turma 1 e da Turma 2 (§11.1, §11.2). |
| 08/12/2026 | "Quero alimentar o nosso banco com esses dados." Escolheu **só gravar**, sem tela, e **carga única** (§11). |
| 08/12/2026 | Depois do merge e do deploy do #141, pediu ideias para uma aba **só do SAS** com o calendário das aulas, passadas e futuras, e a presença. Das ideias, escolheu a primeira, com um **check verde** na aula assistida, e pediu a versão de celular. Montou o desenho no Claude Design e mandou implementar (§12). A carga em produção **não** foi autorizada. |
| 09/12/2026 | A Juliana confirmou que a conta ativa que estava fora da planilha (§6.12) é de uma aluna da Turma 2, que entrou em setembro. O usuário autorizou gravá-la ("pode gravar"), §8.8. |
| 09/12/2026 | Pediu uma aba **Notas** só do SAS, com os cinco simulados das planilhas (§6). Montou o desenho no Claude Design ("Notas v2") e mandou implementar (§13). Depois autorizou ("rode tudo") a migration e a carga em produção, que rodaram no mesmo dia, antes do merge (§13.6). |
| 09/12/2026 | Trouxe o "Perfil do Gestor - SAS", os requisitos da coordenação (§14.1). Sobre ele: serve "para ambos" os anos (2026 e 2027); "essas são as faixas de Freq: 0-50, 50-70, 70-100"; listas de atividades, "vamos ignorar isso por enquanto"; a recomendação é por aluno; a classificação por assunto fica fora por enquanto; ao vivo × gravada "vai ser decidido ainda". Depois: "intervir por enquanto é só para frequência em aula", o mínimo é 50%, e as três faixas são as três recomendações. |
| 10/12/2026 | Pediu prompts para ver a coordenação em gerador de imagem e, com as imagens, montou o desenho "Coordenação SAS" no Claude Design. "Baixei o mockup em downloads. Veja lá e implemente" (§14). |
| 10/12/2026 | Mostrada a colisão das três palavras (§14.6): "Desafiar / Acompanhar / Intervir deve ser usado somente para notas! Ajuste todas as docs e código sobre isso. Desafiar / Acompanhar / Intervir é só para notas!!!!!" |
| 10/12/2026 | Perguntado de qual nota sai a recomendação por aluno (último simulado, média dos que fez, por matéria): "último simulado" (§14.6). |
| 11/12/2026 | "Quero organizar com vc mais uma camada do projeto SAS. Lembrando que isso não servirá para o Ari, só para o SAS." Colou o documento de requisitos inteiro (perfis do aluno, do observador e do gestor) e disse: "a camada que eu quero pensar é a do observador" (§15.1). |
| 11/12/2026 | "Olhe para a planilha 'Relação Escola X Alunos' para ver a lista de escolas e observadores de cada escola." Sobre quantos observadores: "acho que é um observador por escola, mas isso é coincidência", e depois: "uma escola pode ter mais de um observador" (§15.2, §15.3). |
| 11/12/2026 | "O do Pódion acabou desvinculando da planilha, se puder incluir": as linhas do Colégio Pódion sem e-mail são do mesmo observador das outras (§15.2). |
| 11/12/2026 | Perguntado se, numa escola com mais de um observador, todos olham para os mesmos alunos: o observador vê **só as linhas dele**. A senha, **alguém entrega**. As telas: **Painel, Alunos, Aulas e Provas**. A coordenação ganha o **filtro por escola** (§15.3 a §15.6). |
| 11/12/2026 | Os três pares de e-mails parecidos (§15.3): "vou perguntar à Juliana". O observador troca a senha e usa o "esqueci minha senha"; vê a média de todos os alunos SAS, só o número; quem cuida de várias escolas vê **uma por vez**. O nome: "no onboarding, o observador preenche isso". Além das quatro telas, nada (§15.4, §15.5). |
| 11/12/2026 | Com uma captura da aba Aulas ("44 de 161"): "essa barra superior deve conter os dados somente daquele respectivo mês e deve ser percentual e não absoluto" (§12.2). |
| 11/12/2026 | Com uma captura da aba Estudar: "para os alunos do SAS, retire da aba Estudar esses cards de banco de questões e meu progresso" (§5.1). |
| 11/12/2026 | Com o desenho no main (PR #145): "merjei. implemente". Perguntado sobre o que o §15.8 deixava em aberto: o primeiro acesso pede "nome e foto (opcional)", sem trocar a senha; a turma aparece "como coluna e filtro"; a entrada vai para a auditoria (§15.5, §15.7). |
| 11/12/2026 | Com o observador em produção: "assim como tem para o aluno, o coordenador deve conseguir ver como observador também" (§15.11). |
| 11/12/2026 | Com uma captura da folha de uma aula: "quero fazer um plano de implementacao para possibilitar o aluno sas assistir a aula direto na pagina sas", e "atribuir de maneira justa ao aluno se ele assistiu ou nao a aula". Decidiu: "quero fazer essa diferenciacao entre assistido ao vivo e assistido gravado". Pediu um teste de carga do envio de progresso, que rodou em stack descartável ([docs/50 §9](50-plano-gravacao-no-site.md)). Depois, "implemente": fases 1 a 3 em branch, fora de produção ([docs/50 §12](50-plano-gravacao-no-site.md)). |
| 14/12/2026 | Pediu que a regra da gravação fosse explicada "de maneira simples" (docs/50 §4–§5). Com o PR #155 aprovado: "merjei. suba o deploy". Depois, "sim, abre o PR de docs". Vendo a folha pela visualização: "retire esse aviso para o aluno" (a frase da meta e a da visualização) e "tira a do topo também" ([docs/50 §1](50-plano-gravacao-no-site.md)). Depois, "ja merja e suba o deploy": o PR #157 em produção no mesmo dia ([docs/50 §12.6](50-plano-gravacao-no-site.md)). |

## 8 · O que o código faz

PR #132, em produção desde 02/12/2026 (§8.7). A carga dos alunos (§8.8) é o PR #134, em
produção desde 04/12. A porta da coordenação SAS mudou em 04/12 (PR #135, em produção
desde 04/12) e está no §10.

### 8.1 · Banco (migration 0083)

- `aluno.populacao` (`ari_de_sa` ou `sas`, padrão `ari_de_sa`) e `aluno.turma_sas` (1 ou 2,
  só para `sas`, com CHECK). O aluno SAS mora em `aluno` porque banco de questões, listas,
  estudo e horário são presos a `aluno(id)`.
- `usuario_coordenacao_sas`, tabela própria das contas da coordenação SAS. Própria para os
  lembretes, a lista de contas e o MCP do Ari de Sá nunca as lerem.
- `GRANT SELECT (populacao) ON aluno TO sas_leitura`: o MCP filtra por ela (§8.4).

### 8.2 · Sessão

- Dois tipos novos, `aluno_sas` e `coordenador_sas`. Toda rota existente os recusa, porque
  os guards de lá conferem o tipo (`get_current_aluno`, `get_current_coordenador`). Chat e
  push já eram fail-closed e recusam sozinhos.
- O aluno SAS entra pelo Canvas, como o do Ari de Sá. O tipo sai de `aluno.populacao` no
  login, e numa base sem a 0083 todo aluno entra como do Ari de Sá.
- O coordenador SAS entra pela mesma tela de e-mail e senha da coordenação. Quando o e-mail
  não é de `usuario_coordenacao`, o login procura em `usuario_coordenacao_sas`; se estiver
  nos dois, vale o do Ari de Sá, e por isso os scripts recusam criar a segunda. Quem é dos
  dois lados tem a conta SAS ligada à do Ari de Sá e escolhe ao entrar (§10). Por algumas
  horas de 04/12 a coordenação SAS entrou pelo Canvas (0084); a 0085 desfez isso.
- Os lugares que tinham `else` e foram consertados: foto de perfil, dono da lista de
  questões (`routes/banco.py::_dono`, que dava ao não-aluno o lado da coordenação) e o
  estudo anexado às questões.

### 8.3 · Telas

- **Aluno SAS**: o MESMO casco do aluno do Ari de Sá, lendo o catálogo de capacidades
  (§9). Menu com Estudar e, desde 08/12, Aulas (§12); `/` leva a `/estudar`, sem coluna
  lateral, sem indicadores no topo do celular, sem Tio Léo, sem cantina e sem onboarding de
  vestibular. Até 08/12 não havia barra inferior no celular (com um destino só ela não
  navega); com Aulas ela aparece, com dois destinos de meia largura. O link "Revisar
  os N erros" some, e o treino só abre pela origem `lista`. O resumo do treino volta para a
  Estudar e não mostra "O que isto mudou", que fala da fila mockada e de XP.
- **Coordenador SAS**: casco próprio (`cascos/AppCoordenacaoSas.tsx`) com as classes do
  casco do Ari de Sá. Rail com Turma 1 e Turma 2 (Painel, Alunos, Provas), Banco e
  Administração. Painel e Provas dizem que estão vazios, e a Administração tem um card só,
  Entrar como um aluno ([docs/49](49-entrar-como-aluno.md)). Alunos é uma tabela
  de uma coluna, nome e inicial, sem link. A entrada é `/turma-1/alunos`, e todo endereço
  do Ari de Sá cai lá. **Desde 10/12 (§14)** o rail tem também Aulas em cada turma, as
  quatro abas têm conteúdo, cada aluno tem ficha, e a entrada passa a ser
  `/turma-1/painel`.

### 8.4 · O que a coordenação do Ari de Sá deixa de ver

O aluno SAS mora em `aluno`, então as leituras que listam aluno SEM passar por matrícula
recebem `sem_alunos_sas` (`app/populacao.py`):

| Leitura | Onde |
|---|---|
| Lista de alunos da coordenação | `routes/alunos.py` |
| Acesso dos alunos (Administração) | `routes/administracao.py` |
| Direitos e resumo da cantina | `cantina_leitura.py` |
| Planilha de direitos da cantina | `cantina_relatorio.py` |
| Alunos ativos da classificação | `stats/classificacao.py` |
| Busca por nome e por matrícula (assistente e MCP) | `chat/tools/lookup.py` |

As outras leituras de `aluno` chegam pelo id de uma nota, de uma matrícula ou da
sessão, e o aluno SAS não tem nenhum dos três no Ari de Sá. ⚠️ Se os alunos SAS forem os
da section "Escolas Parceiras SAS" (§6.2), eles TÊM matrícula numa turma do Ari de Sá, e a
regra de cima deixa de bastar: a separação passa pela matrícula também.

### 8.5 · Como criar

Não há tela para isso: a Administração do SAS não administra acesso, por decisão. São dois scripts,
rodados no servidor por quem administra a plataforma (§8.8):

- **alunos**: `scripts/carregar_alunos_sas.py`, a partir da lista da coordenação;
- **coordenação**: `scripts/criar_coordenador_sas.py`, uma conta por pessoa, com a porta
  dela: e-mail e senha próprios, ou a conta do Ari de Sá da mesma pessoa (§10.5).

Converter um aluno do Ari de Sá em SAS (`UPDATE aluno SET populacao = 'sas' …`) não é
caminho: a carga recusa, porque isso muda tudo o que ele vê e o tira das listas do Ari de
Sá. Se acontecer, é decisão de pessoa, feita à mão.

### 8.6 · O que foi verificado

- `pytest` (3555 passaram), `ruff`, `vitest` (1113), `tsc` e Biome sem aviso novo.
- `tests/test_alunos_sas.py` tranca os guards, os `else`, o login dos dois lados, a lista
  por turma e a busca do assistente. `tests/test_capacidades.py` compara o catálogo do
  front com o do back.
- **Browser, em 01/12**, numa stack descartável com todas as migrations até a 0083 e dados
  de teste (Postgres e PostgREST em portas próprias, API e Vite do branch):
  - **pela API**: o coordenador SAS leva 403 em `/alunos`, `/ciclos`, `/blocos`,
    `/administracao/*`, `/chat` e `/push`, e 200 no banco e nas rotas dele. O coordenador do
    Ari leva 403 nas rotas do SAS. O aluno SAS só tem 200 no banco, no progresso, nas
    listas, no horário, na foto e na missão do dia (que é igual para todos e sem dado de
    aluno); `/me`, `/me/simulados`, `/me/jogo`, `/me/agenda`, `/me/insight`, `/me/cantina`,
    `/chat` e `/push` dão 403;
  - **aluno SAS**, desktop e celular: só Estudar, nenhuma chamada recusada e nenhum erro no
    console. `/provas`, `/jornada`, `/liga`, `/cantina`, `/treino/prioridade` e
    `/treino/erros` caem na Estudar. O treino por lista abre sem tarja, e o resumo volta para
    a Estudar sem o bloco "O que isto mudou";
  - **aluno do Ari de Sá** no mesmo casco: Hoje, as quatro abas, a coluna com Sequência, XP
    e Liga (com as tarjas MOCK) e o botão do Tio Léo, como antes;
  - **coordenador SAS**, entrando pelo formulário de login de verdade: as duas turmas com a
    contagem, a lista por turma, as abas vazias com a frase, o Banco com as questões e todo
    endereço do Ari de Sá caindo na lista. No celular, seletor de turma no topo e barra
    inferior, como no Ari de Sá.
  - Achados e consertados na verificação: a rota da lista respondia 422 para toda turma (o
    parâmetro era `Literal[1, 2]` e a query chega como texto; o teste que chamava a função
    direto não via, e agora há um pela camada HTTP), o cabeçalho da tabela saía centrado e
    alto, e a barra inferior do aluno SAS tinha uma aba só.
  - Não verificado: o login do aluno SAS pelo Canvas de verdade (a sessão foi aberta com um
    token assinado na mão) e o tema escuro.

### 8.7 · O deploy (02/12/2026)

- `./infra/vps/deploy.sh --migrar` de um clone limpo no merge `fb4474e`, com os portões
  verdes (ruff, pytest, typecheck, biome, vitest). O ensaio do rsync bateu com o `git diff`
  do merge: 21 arquivos novos, 30 alterados, nada apagado.
- Provado em produção, só com leitura: `0083_alunos_sas` aplicada; `/api/coordenacao-sas/*`
  passou de 404 para 401 (existe e exige sessão); o PostgREST enxerga
  `usuario_coordenacao_sas`; o `sas_leitura` lê `aluno.populacao`; o pedaço
  `AppCoordenacaoSas` está no bundle; o smoke test inteiro verde.
- Não exercitado autenticado em produção: não há conta SAS, e não se grava dado de aluno lá
  para testar. O que foi exercitado autenticado é o §8.6, na stack descartável.

### 8.8 · A carga (03/12/2026)

A lista vem de `exportacoes/` (fora do git e do deploy, porque são dados de menores), em
três passos que já existiam ali: `exportar_alunos_canvas.py` tira do Canvas os alunos dos
cursos SAS, `aplicar_planilha.py` casa cada um com a planilha (§6.12) e
`gerar_acessos.py` grava `acessos-alunos-sas-AAAA-MM-DD.json`, com os 283 alunos e a
coordenação.

**Alunos: `scripts/carregar_alunos_sas.py`.**

- A chave é o `canvas_user_id`, porque é por ele que o login acha o aluno (§8.2).
- Sem `--aplicar`, só ensaia: diz quantos entram, mudam, ficam e saem, por turma. A saída
  não tem nome.
- Aluno novo entra com `populacao = 'sas'` e a turma. Aluno SAS que já existe recebe o
  nome e a turma da planilha, e é reativado se estava inativo. Aluno SAS que sai da lista
  vira `ativo = false`, e a linha fica.
- Se um `canvas_user_id` da lista já é de aluno do Ari de Sá, a carga **para inteira** antes
  de gravar (§8.5).
- Os novos entram num INSERT só: ou todos, ou nenhum. Rodar de novo não muda nada.
- **A matrícula é `sas-canvas-<canvas_user_id>`, e não o SIS id.** No Ari de Sá o SIS id é
  o RA. Nos alunos SAS é o CPF, e gravá-lo traria o CPF de menores para uma base que não
  tem CPF nenhum, sem nada que o leia.
- **O que vai para o servidor é a lista reduzida** (`--reduzir`): nome, turma e
  `canvas_user_id`. A exportação tem CPF, e-mail e histórico de acesso, e nada disso sai da
  máquina. A lista chega ao container por stdin, sem arquivo lá.
- A carga não cria matrícula em turma (`matricula_turma`), não escreve no Canvas e não
  grava e-mail.

**Coordenação.** Em 03/12 era `scripts/criar_coordenador.py --sas`, por e-mail e senha.
Ninguém chegou a ser criado assim. Desde 04/12 é `scripts/criar_coordenador_sas.py` (§10.5).

**O sync do Canvas não busca e-mail de aluno SAS.** `_preencher_emails_incremental`
completava o e-mail de todo aluno ativo com `canvas_user_id`, uma chamada ao Canvas por
aluno. Sem o filtro, gastaria a cota de cada rodada com os 283 e gravaria um e-mail que
costuma ser o da coordenação da escola, e que nada do lado SAS lê.

**Como rodar em produção** (da raiz, com a lista reduzida em mãos):

```sh
python -m scripts.carregar_alunos_sas --reduzir exportacoes/acessos-alunos-sas-AAAA-MM-DD.json > lista.json   # em api/
ssh <vps> 'cd /opt/sas/infra/vps && docker compose exec -T api python -m scripts.carregar_alunos_sas --entrada -' < lista.json            # ensaio
ssh <vps> 'cd /opt/sas/infra/vps && docker compose exec -T api python -m scripts.carregar_alunos_sas --entrada - --aplicar' < lista.json  # grava
```

Aqui o stdin do `ssh` É a lista, de propósito. É o contrário da armadilha 6 do
`CLAUDE.md`, em que o `compose run` engolia o script do deploy.

**Verificado em 03/12**, numa stack descartável com todas as migrations e a lista real:

- 283 novos no ensaio e na gravação, 130 na Turma 1 e 153 na Turma 2. Na segunda rodada,
  283 inalterados;
- tirando um aluno da lista, ele é desativado; com a lista inteira de volta, reativado;
- um `canvas_user_id` da lista posto num aluno do Ari de Sá faz a carga parar sem gravar
  nada, e o aluno do Ari de Sá de teste nunca foi tocado;
- nenhuma matrícula fora do formato `sas-canvas-<id>`, nenhum e-mail gravado;
- conta da coordenação SAS criada pelo script, login pelo `/auth/login` com
  `tipo: coordenador_sas`, `/coordenacao-sas/turmas` dando 130 e 153, a lista de cada turma
  com `id`, `nome` e `temFoto`, e `/alunos` do Ari de Sá dando 403;
- o login pelo Canvas (`_sessao_para`, hoje `_lados_do_canvas`) abre `aluno_sas` para um
  aluno da lista e `aluno` para o do Ari de Sá.

Não verificado: o login pelo Canvas de ponta a ponta, que depende de um aluno real entrar.

**Em produção, 04/12**, depois do deploy do merge `c73f06c` (PR #134): a lista reduzida
foi pelo stdin do `ssh`, como acima, e não ficou arquivo no servidor. O ensaio deu 283 novos
(130 e 153), igual ao da stack descartável; a gravação gravou os 283; o segundo ensaio deu
283 inalterados. Conferido só com leitura: 2.202 alunos `ari_de_sa`, 130 e 153 `sas`,
nenhuma linha SAS sem turma ou com matrícula fora do formato, e `usuario_coordenacao_sas`
vazia.

**Em produção, 09/12: uma aluna a mais.** A conta ativa fora da planilha (§6.12) é de uma
aluna da Turma 2, confirmada pela coordenadora. A lista foi a de 03/12 reduzida, com ela
acrescentada à mão, e ficou em `exportacoes/lista-alunos-sas-reduzida-2026-12-09.json`
(fora do git). O ensaio deu 1 novo, 283 inalterados e nenhum desativado; a gravação
gravou 1; o segundo ensaio deu 284 inalterados. Conferido só com leitura: 130 e 154 `sas`,
todos ativos, e a matrícula dela no formato `sas-canvas-<id>`.

⚠️ **A lista de 03/12 não serve mais para carga.** A carga desativa quem não está na lista
que recebe, e essa aluna não está nem na de 03/12 nem na planilha da coordenação. Toda
carga daqui em diante parte da lista de 09/12, ou de uma planilha nova que já a tenha.

## 9 · Arquitetura: capacidades por população

O pedido (§7, 01/12) é aproveitar o código e ligar uma função de um lado no outro quando
fizer sentido. São quatro peças, e as três primeiras já estão no branch.

### 9.1 · Um catálogo só

`api/app/capacidades.py` e a cópia `web/src/dominio/capacidades.ts` dizem, numa tabela, o
que cada população tem:

| Capacidade | Ari de Sá | SAS |
|---|---|---|
| `aluno.estudar` (Estatísticas e Horário de estudos) | sim | sim |
| `aluno.banco` (Banco, Meu progresso, listas, treino; 11/12, §5.1) | sim | — |
| `aluno.hoje`, `aluno.provas`, `aluno.jornada` | sim | — |
| `aluno.tio_leo`, `aluno.mock`, `aluno.cantina` | sim | — |
| `coordenacao.alunos`, `coordenacao.banco` | sim | sim |
| `coordenacao.painel`, `coordenacao.provas`, `coordenacao.administracao`, `coordenacao.assistente` | sim | — |
| `coordenacao.entrar_como_aluno` ([docs/49](49-entrar-como-aluno.md), 04/12) | sim | sim |

No backend, a rota declara a capacidade (`Depends(exigir_capacidade("aluno.estudar"))`).
No front, menu, coluna, Tio Léo e mock perguntam `sessao.tem(...)`. Nenhum dos dois
pergunta "é do Ari de Sá?". `tests/test_capacidades.py` reprova se as duas cópias
divergirem.

### 9.2 · O tipo de sessão continua separado

O catálogo abre, e o tipo `aluno_sas`/`coordenador_sas` garante que o resto nasce fechado.
Esquecer algo significa a função não aparecer, nunca vazar.

### 9.3 · Ligar não é o mesmo que funcionar

- **No aluno**, quase toda rota filtra pelo `aluno_id` do token, então ligar costuma ser o
  catálogo mais a troca do guard da rota de `get_current_aluno` para a capacidade. A aba
  Provas do aluno SAS mostraria as provas dele, quando existirem.
- **Na coordenação**, as telas leem "todos os alunos do bloco", e as consultas não sabem de
  população. Ligar `coordenacao.painel` para o SAS sem antes dar escopo a elas mostraria o
  Ari de Sá ao coordenador SAS. `tests/test_capacidades.py` tranca essas quatro
  capacidades fora do SAS até a peça 9.4.

### 9.4 · O bloco vira entidade (a fazer, pede autorização)

Hoje o bloco é `serie IN (1, 2, 3)` em três tabelas e em `SerieDoBloco` no front (§5.4).
A proposta é uma tabela `bloco (id, populacao, rotulo, ordem)`, com "3º e cursinho", "1º
ano" e "2º ano" do Ari de Sá e "Turma 1" e "Turma 2" do SAS, e `curso_canvas`, `ciclo`,
`turma` e `aluno` apontando para ela. Com isso:

- a coordenação passa a ter um casco só, que lê os blocos da sessão, e
  `AppCoordenacaoSas` e `dominio/turmasSas.ts` se fundem ao casco e ao `blocos.ts`;
- Painel, Alunos e Provas do SAS passam a ser as telas do Ari de Sá, filtradas pelo bloco, e
  ligar `coordenacao.painel` para o SAS vira de novo uma linha do catálogo.

É a refatoração grande: toca toda a coordenação, o sync e o chat (o prompt conhece "três
blocos"). Fica para uma etapa própria.

### 9.5 · Como ligar uma função para o SAS

1. Acrescentar `sas` na linha da capacidade, nos dois catálogos.
2. Trocar o guard das rotas dela para `exigir_capacidade(...)`, se ainda for
   `get_current_aluno`.
3. Conferir se as consultas daquelas rotas filtram pelo `aluno_id` da sessão (aluno) ou
   pelo bloco (coordenação). Se lerem "todos", a função ainda não pode ser ligada.
4. Atualizar `test_o_aluno_sas_tem_estudar_e_aulas` (era `..._so_a_aba_estudar` até 08/12)
   e o §1 deste documento: ligar é decisão de produto.

O caminho inverso também existe desde 08/12: **função que é só do SAS**. A linha da
capacidade leva só `sas` (`_SO_SAS` no Python, `SO_SAS` no TS), e o guard é o mesmo
`exigir_capacidade(...)`. A primeira é `aluno.aulas` (§12); o aluno do Ari de Sá leva 403
na rota e não vê o destino no menu.

## 10 · A porta da coordenação SAS: e-mail e senha, e escolha de lado (04/12/2026)

PRs #135 (migration 0084) e o da 0085, os dois de 04/12.

### 10.1 · O pedido, e o entendimento errado

Dois pedidos de 04/12 (§7):

- **O Leonardo Bruno é coordenador do Ari de Sá e do SAS, e ao entrar escolhe para qual dos
  dois vai.**
- Sobre a Juliana, a frase foi "quero ver com você para o login ser pelo Canvas, igual é o
  SAS". Eu entendi que a coordenação SAS entraria pelo Canvas, como o aluno SAS, e foi isso
  que o PR #135 fez (0084): a conta SAS ganhou `canvas_user_id` e perdeu e-mail e senha.
  Ficou em produção algumas horas, com a conta da Juliana pelo Canvas 6145, que ninguém
  usou.
- Perguntado qual era a senha da Juliana, o usuário corrigiu: **"coordenação SAS é igual
  do Ari. Entra com e-mail e senha"**. A 0085 desfez a porta do Canvas.

O que o PR #135 trouxe e continua valendo: a conta ligada, a ficha de escolha, a tela
`/login/escolher` e o `sessoes.py`.

### 10.2 · As portas

| Porta | Quem entra | O que ela oferece |
|---|---|---|
| **Senha** (`/auth/login`) | coordenação do Ari de Sá e coordenação SAS | e-mail do Ari de Sá: a sessão de lá, ou a escolha se houver conta SAS **ligada**; e-mail que não é do Ari de Sá: a coordenação SAS com esse e-mail |
| **Canvas** (`/auth/canvas/*`) | só aluno (do Ari de Sá ou SAS) | o aluno, pela `populacao` |
| **Escolha** (`/auth/escolher`) | quem recebeu uma ficha da porta da senha | a sessão do lado escolhido |

- A coordenação, dos dois lados, **nunca entra pelo Canvas** (docs/35 §11.6). É a porta que
  continua aberta quando o Canvas cai.
- O e-mail do Ari de Sá é procurado primeiro e decide sozinho. Conta do Ari de Sá
  desativada não vira tentativa no lado SAS.
- Uma conta SAS com o MESMO e-mail de uma do Ari de Sá nunca seria achada. Por isso
  `criar_coordenador_sas.py` recusa e-mail do Ari de Sá, e `criar_coordenador.py` recusa
  criar conta do Ari de Sá com e-mail que já é da SAS. (A tela de Administração do Ari de
  Sá não confere isso.)

### 10.3 · A ficha de escolha

Quem tem conta SAS ligada **não recebe sessão** da senha. Recebe uma ficha: um JWT com
`tipo: "escolha"`, os lados (tipo e id de cada conta), a porta (`via`) e o nome, válido por
10 minutos (`api/app/sessoes.py`).

- **A ficha não é sessão, e isso não depende de ninguém lembrar.** `get_current_user` recusa
  todo `tipo` fora de `TIPOS_DE_SESSAO`, então nenhuma rota, de hoje ou futura, a aceita.
- `POST /auth/escolher` **relê a conta escolhida no banco**. Desativada nos 10 minutos entre a
  senha e o clique, ela não entra (`login_falhou`, motivo `inativo_na_escolha`).
- Ficha vencida, adulterada, ou lado fora dela: uma resposta só, 401 "A escolha expirou.
  Entre de novo."
- A auditoria do login é a do lado escolhido, com `via` e `escolheu: true`. Quem recebe a
  ficha e não escolhe não deixa `login_ok`.

Toda sessão nasce de `abrir_sessao` (o mesmo `sessoes.py`), seja pela senha, pelo Canvas
ou pela escolha.

### 10.4 · O banco (0084 e 0085)

`usuario_coordenacao_sas`, depois da 0085, tem UMA de duas portas (CHECK):

- `email` + `senha_hash`: e-mail e senha próprios (o e-mail é único, sem diferença de
  maiúscula);
- `usuario_coordenacao_id`: a conta do Ari de Sá da mesma pessoa (única).

A 0085 **apaga as contas só com Canvas** que nunca entraram: em produção, a da Juliana pelo
Canvas, criada no mesmo dia. Conta só com Canvas que já entrou faz a migration parar. A
`.down.sql` para se alguma conta tiver e-mail e senha.

Numa base sem a 0085, a procura por e-mail volta erro do PostgREST, que vira "Credenciais
inválidas" (401), e não 500. Nenhum login do Ari de Sá cai por causa do lado SAS.

### 10.5 · Como criar as contas

`scripts/criar_coordenador_sas.py`, no servidor, por quem administra a plataforma:

```sh
python -m scripts.criar_coordenador_sas --listar
python -m scripts.criar_coordenador_sas --email ana@escola.com --nome "Ana"              # senha sorteada, num arquivo
echo 'a senha' | python -m scripts.criar_coordenador_sas --email ana@escola.com --nome "Ana" --senha -
python -m scripts.criar_coordenador_sas --ligar-a leonardobruno@aridesa.com.br
python -m scripts.criar_coordenador_sas --email ana@escola.com --desativar
```

- A conta existente é atualizada e mantém o `id`, que é para onde a auditoria aponta. Rodar
  de novo com `--email` troca o nome e a senha.
- `--senha -` lê do stdin: na linha de comando, a senha apareceria na lista de processos do
  servidor. A senha tem pelo menos 12 caracteres, a régua de `criar_coordenador.py`.
- `--ligar-a` precisa ser e-mail de conta do Ari de Sá; o nome vem de lá quando `--nome`
  falta. Conta ligada não tem senha própria.

**As contas de 04/12:** a do Leonardo, ligada a `leonardobruno@aridesa.com.br` (criada com
o PR #135 e mantida pela 0085), e a da Juliana, com o e-mail pessoal dela (`ju***@icloud.com`) e a senha
que o usuário definiu, criada depois da 0085. A conta do Ari de Sá do Leonardo foi conferida
em produção só com leitura: esse e-mail, ativa, administrador, nome "Leonardo Bruno". (O
docs/35 §0.4 diz que em produção o e-mail era `.com` e o nome "Coordenação ITM": já não é.)

### 10.6 · As telas

- A coordenação SAS usa a aba "Sou da coordenação" do `/login`, o mesmo formulário do Ari
  de Sá. Quem decide o casco é o `tipo` da sessão.
- `/login/escolher` (`telas/Login/EscolherLado.tsx`): a mesma porta do login, com outro
  painel. "Para onde você quer ir?", o primeiro nome e um botão por lado ("Ari de Sá" e
  "SAS"). A ajuda diz quais lados a conta abre.
- A ficha espera o clique em `sessionStorage`, numa chave separada da sessão
  (`servicos/escolhaPendente.ts`): sobrevive a recarregar a página, e `autenticado()`
  continua falso enquanto ela existir.
- Depois de escolher: o link de onde a pessoa veio (`?proximo=`) só vale para o Ari de Sá; o
  SAS vai para a raiz do casco dele.
- Trocar de lado depois de entrar é sair e entrar de novo.

### 10.7 · O que foi verificado

**PR #135 (0084), 04/12**, numa stack descartável e no browser: a 0084 sobe, desce e para
com conta na tabela; a ficha não abre rota (`/alunos` 401 com a ficha, 200 com a sessão);
o login da conta ligada cai em `/login/escolher`, "SAS" abre o casco SAS e "Ari de Sá" o do
Ari de Sá como administrador, no endereço de onde a pessoa veio; a escolha sobrevive a
recarregar; ficha recusada mostra "A escolha expirou"; no celular, a mesma tela abaixo da
capa; a auditoria tem um `login_ok` por escolha, com `via` e `escolheu`. Achado e consertado:
a ajuda da escolha era fixa. Deploy (merge `ebb3746`): `POST /api/auth/escolher` passou de 404
para 422; a conta do Leonardo achava a conta SAS ligada.

**A 0085** está no §10.8.

### 10.8 · A volta para e-mail e senha (0085)

- `pytest`, `ruff`, `vitest`, `tsc` e Biome. `tests/test_escolha_de_lado.py` cobre a
  coordenação SAS por e-mail e senha (sessão, senha errada auditada, conta desativada,
  e-mail desconhecido, e-mail do Ari de Sá decidindo sozinho, base sem a migration dando
  401 e não 500), a escolha do Leonardo, o Canvas abrindo só o aluno e os dois scripts.
- `pytest` 3609 passaram; `vitest` 1124.
- **Stack descartável, 04/12**, montada no estado de produção (até a 0084, com uma conta só
  com Canvas e uma ligada):
  - a 0085 para quando a conta só com Canvas já entrou; sem login, apaga essa conta,
    mantém a ligada, tira `canvas_user_id` e põe `email` e `senha_hash`;
  - a `.down.sql` para quando há conta com e-mail e senha;
  - o script cria a conta com a senha lida do stdin, recusa e-mail do Ari de Sá e recusa
    `--email` junto com `--ligar-a`; o script do Ari de Sá recusa e-mail que já é da SAS;
  - pela API: a conta SAS por e-mail e senha recebe `coordenador_sas` (200 nas rotas dela,
    403 em `/alunos`); senha errada e e-mail desconhecido dão "Credenciais inválidas"; a
    conta ligada recebe a ficha; a conta só do Ari de Sá entra direto;
  - **browser**: pela aba "Sou da coordenação", a conta SAS cai no casco SAS, e a ligada em
    "Para onde você quer ir?" com "Ari de Sá" e "SAS".
- **Deploy, 04/12** (PR #137, merge `8cfe4e1`, `--migrar`, de um clone limpo): o ensaio do
  rsync bateu com o PR (2 novos, 16 alterados, nada apagado). Antes, `--listar` mostrou que
  nenhuma das duas contas tinha entrado. `0085_coordenacao_sas_por_senha` aplicada, o
  PostgREST reiniciado, smoke test verde.
- **A conta da Juliana**, criada depois do deploy com a senha pelo stdin. A 0085 tinha
  apagado a conta dela pelo Canvas. Conferido só com leitura, pelas funções do login: o
  e-mail não é de conta do Ari de Sá, a conta SAS é achada, está ativa e a senha confere.
  A do Leonardo continua ligada.
- **Não exercitado em produção:** nenhum dos dois entrou ainda. O primeiro login de cada
  um é a prova de ponta a ponta (`ultimo_login_em` no `--listar`).

## 11 · Aulas ao vivo e presença (08/12/2026)

O aluno SAS só tem aula online, em salas BigBlueButton dentro dos cursos do Canvas. Em
04/12 o usuário perguntou onde essas aulas acontecem e se o Canvas tem relatório de
presença; em 08/12 pediu para pôr esses dados no banco, **só gravando** (sem tela) e numa
**carga única** (§1). PR #141, **em produção desde 08/12** (a 0087 aplicada); **a carga
gravou em produção em 09/12**: 273 aulas, 56.718 linhas e 283 alunos, e a segunda rodada
achou as 273 já no banco. A tela que lê estas tabelas veio depois, no §12.

### 11.1 · De onde vem a presença

- **Relatório pronto, não existe.** A ferramenta de chamada do Canvas (Roll Call,
  "Attendance") está instalada e tem aba nos cursos de matéria, mas não há assignment
  "Roll Call Attendance" em nenhum deles: nunca foi usada. Os relatórios da conta (último
  acesso, User Course Access Log, zero atividade) medem acesso, não aula.
- **O dado existe na sala.** `GET /courses/:id/conferences` devolve, para cada sala:
  `attendees`, quem **entrou**; `invitees`, quem foi chamado e **não entrou** (os dois são
  disjuntos, e não "os convidados"); e `users`, a união dos dois, que é a turma da sala.
  Conferido nas 284 salas de 2026.
- **Só "entrou ou não".** Não há hora de entrada nem tempo de permanência: quem entrou por
  um minuto conta como presente. Quem viu a gravação depois não aparece em lugar nenhum
  (a gravação vai para o YouTube como não listada, [docs/19](19-roadmap.md)).

### 11.2 · Os cursos

Os 283 alunos da planilha estão matriculados em dez cursos:

| Para quem | Cursos | Período |
|---|---|---|
| Turma 1 | 582 Matemática, 583 Física, 584 Química "(TURMA 1)" | mar → jun |
| Turma 2 | 588 Matemática, 589 Física, 590 Química "(TURMA 2)" | mar → jun |
| As duas turmas | 691 Matemática, 692 Física, 693 Química "(2º SEMESTRE)" | ago → nov |
| As duas turmas | 581 "SAS Preparatório ITA/IME 2026": resoluções de simulado, Inglês, Redação, laboratórios de redação individuais | abr → set |

**O 2º semestre não se separa por turma.** Cada aula é uma sala só, no mesmo horário, e as
duas turmas são chamadas e entram nela em proporção parecida; o curso tem uma section só, e
no 581 o próprio título diz "Turma 1 e 2". A aula é das duas. O que se separa é a
presença, pela turma do aluno (`aluno.turma_sas`). Os cursos do 1º semestre tinham, cada
um, cerca de 92 contas que não estão na planilha (quem saiu do programa): a presença delas
não entra (§11.3).

### 11.3 · O que vira aula

`scripts/carregar_presenca_aulas_sas.py` (o topo do arquivo tem a regra inteira):

- **Uma aula por grupo de salas** do mesmo curso, do mesmo dia (no fuso de Fortaleza) e
  com o mesmo título. O professor às vezes abre uma segunda sala, e os alunos se dividem;
  a presença da aula soma as salas. O dia é o de início, e não a data do título: título
  reaproveitado em outro dia é outra aula.
- **Duas salas juntadas à mão** (`SALAS_JUNTADAS_A_MAO`), porque o título diferia: a
  "AINDA NÃO DISPONÍVEL" do 589 em 09/03, aberta 3 minutos antes da Aula 01, e a sala
  vazia das 10h da resolução de Inglês do Simulado 02, no 581 em 23/05. Se a sala de
  destino sumir do Canvas, a carga para.
- **Fica fora:** sala que não chamou nenhum aluno SAS, sala com título de teste em que
  nenhum aluno SAS entrou, sala nunca aberta e sala sem hora de fim. Com aluno dentro, título
  de teste não tira a sala ("Teste de Raízes Racionais" é aula).
- **Aula vazia continua aula.** Um tira-dúvidas em que ninguém entrou fica, com todo mundo
  `entrou = false`. Uma dúvida que ficou: a "Introdução à Cinemática" do 583 em 09/03, sem
  nenhum aluno SAS e com 5 contas de fora, pode ter sido teste do professor; ficou como aula.
- **Só aluno SAS ganha presença**, achado pelo `canvas_user_id` entre os de
  `populacao = 'sas'`. Professor, monitora, conta do Ari de Sá e quem não está na planilha
  contam só em `entraram_de_fora`.

### 11.4 · O banco (0087)

- **`aula_ao_vivo_sas`**: uma linha por aula. `canvas_conferencia_id` é a sala que dá o
  nome (a de mais alunos; sala juntada à mão nunca dá o nome) e a chave da carga;
  `salas_juntadas` são as outras. `tipo` (`aula`, `tira_duvidas`, `resolucao_de_simulado`,
  `laboratorio_de_redacao`) vem do título; `materia` vem do curso, e no 581 do título.
- **`para_quem`** é para quem a aula foi dada (`turma_1`, `turma_2`, `as_duas_turmas`,
  `um_aluno`), e **não é a turma do aluno**. Quem vale para a turma é `aluno.turma_sas`
  (§6.12): o aluno que o Canvas punha nos cursos da Turma 1 e a planilha põe na Turma 2 tem
  presença em aulas `turma_1`.
- **`presenca_aula_ao_vivo_sas`**: uma linha para cada aluno SAS que a sala chamou, com
  `entrou`. Aluno sem linha numa aula não estava no curso quando a sala foi criada: não é
  falta.
- Sem GRANT ao `sas_leitura`: o MCP da coordenação não lê estas tabelas.
- **Volume:** ~57 mil linhas de presença. Não existe paginação no projeto (CLAUDE.md,
  armadilha 2): uma tela que um dia leia isto deve ler agregado (uma view), e não as linhas.

### 11.5 · A carga

Carga única: nada roda sozinho, e aula dada depois da carga não entra. Rodar de novo
atualiza as mesmas linhas, sem duplicar; linha que a carga não reconhece fica como está, e a
saída diz quantas são. A saída só tem contagens: o título do laboratório de redação traz o
nome do aluno, e o stdout do servidor é log.

Roda dentro do container da API, que tem o token do Canvas e o PostgREST, depois do deploy
com `--migrar` (que aplica a 0087 e reinicia o PostgREST):

```sh
ssh <vps> 'cd /opt/sas/infra/vps && docker compose exec -T api python -m scripts.carregar_presenca_aulas_sas'            # ensaio
ssh <vps> 'cd /opt/sas/infra/vps && docker compose exec -T api python -m scripts.carregar_presenca_aulas_sas --aplicar'  # grava
```

### 11.6 · O que foi verificado

- `pytest` 3720 passaram, `ruff` limpo.
- `tests/test_carga_presenca_aulas_sas.py` (25 testes, dados inventados): o que vira aula,
  a junção por título e à mão, o dia no fuso da escola, `para_quem`, só aluno SAS com
  presença, ensaio sem escrita, segunda rodada sem mudança, parada sem aluno SAS no banco,
  saída sem título nem nome.
- **Stack descartável, 08/12** (Postgres e PostgREST em portas próprias, todas as migrations
  até a 0087, os 283 alunos pela carga do §8.8, as salas lidas do Canvas de verdade, só GET):
  - ensaio, gravação e segunda gravação: 284 salas lidas, 5 fora (4 sem aluno SAS chamado, 1
    teste), 6 juntadas, **273 aulas** (64 da Turma 1, 65 da Turma 2, 136 das duas, 8 de um
    aluno) e **56.718 linhas de presença**, 11.843 com `entrou`. Na segunda rodada, "novas: 0,
    já no banco: 273", e `carregada_em` não mudou;
  - em SQL: nenhuma presença de aluno que não seja SAS, `salas_juntadas` gravado como
    `text[]`, e um aluno da Turma 2 com presença em aula `turma_1` (o de §6.12);
  - nas aulas do 2º semestre (691–693, só `aula`), **16,0% de presença na Turma 1 e 18,3%
    na Turma 2**;
  - a `.down.sql` apaga as duas tabelas, e a 0087 volta limpa.
- **Não verificado:** a carga em produção.

## 12 · A aba Aulas do aluno SAS (08/12/2026)

Depois do §11, o usuário pediu uma aba **só do SAS** com o calendário das aulas ao vivo e
a presença do aluno nelas, com um check verde na aula assistida, no celular e no desktop
(§1, §7). O desenho veio pronto do Claude Design (projeto "Aulas SAS": `Aulas
Desktop.dc.html` a 1440×900 e `Aulas Celular.dc.html` a 390×844; o `aulas-data.js` de lá é
dado inventado). PR #142, **em produção desde 09/12** (merge `7686b9d`, sem migration).

### 12.1 · O que a tela mostra

- **"Sua presença em {mês}"**: desde 11/12, a presença **do mês aberto no calendário**, em
  percentual ("26% das aulas"), uma barra por matéria com o percentual dela (Matemática,
  Física, Química, Inglês, Redação, e "Outras" para aula sem matéria) e, à parte,
  "Tira-dúvidas: X% de presença". Trocar de mês troca a faixa. Mês sem aula diz "Sem
  aulas". No celular é recolhível; no desktop fica aberta, ao lado do total. Até 11/12 era
  "X de Y aulas" do período inteiro.
- **O calendário do mês**, com anterior, próximo, "Hoje" e a nota "Só aulas que já
  aconteceram". No **desktop** cada dia é uma célula com uma ficha por aula (hora, matéria,
  tipo curto e o check). No **celular** cada aula é um ponto (até três por dia), e o dia
  escolhido abre a lista dele abaixo da grade; o check só aparece na lista e na folha.
- **A folha da aula** (`Folha`: de baixo no celular, painel à direita no desktop): matéria,
  título do Canvas, dia, horário, tipo, "Você entrou" ou "Você não entrou", e "Assistir
  gravação" (YouTube, em nova aba) ou "Esta aula não tem gravação publicada."
  **Desde 14/12** o link do YouTube saiu: a gravação toca na própria folha, e a aula
  pode ficar "Viu a gravação" ([docs/50](50-plano-gravacao-no-site.md)).
- **Mês vazio** diz por quê: "Nenhuma aula em {mês}", com atalho para o mês da última (ou
  da primeira) aula. Sem aula nenhuma: "Você ainda não tem aulas aqui".
- **Teclado**: a grade segue o padrão de grade de datas da APG (`<table role="grid">`):
  setas, Home/End, PageUp/PageDown trocam de dia e de mês, uma célula só fica no Tab, Enter
  na ficha abre a folha, Esc fecha e o foco volta para a ficha.

### 12.2 · A conta da presença

- **"Entrou", sobre "foi chamado".** A aula do aluno é a que tem linha de presença dele
  (§11.4). Sem linha, ele não estava no curso quando a sala foi criada: a aula não aparece
  e não conta como falta. O laboratório de redação de outro aluno nunca aparece, e o
  título dele leva o nome de quem foi atendido.
- **Desde 14/12, a conta é "assistiu"**: entrou ao vivo OU viu 80% da gravação no SAS.
  As duas contam na faixa, e a tela diz "X ao vivo · Y pela gravação"
  ([docs/50 §5](50-plano-gravacao-no-site.md)).
- **O tira-dúvidas fica fora da conta** (veio do desenho): é opcional, e contá-lo puniria
  quem não precisou de ajuda. Ele aparece no calendário e tem contagem própria.
- **Só aula encerrada conta.** Aula sem hora de fim não entra na conta.
- **Quem conta é o servidor** (`resumir_presenca`), e o front só desenha. Uma regra só,
  para a tela e para o que vier depois (Tio Léo, coordenação).
- **A faixa é a conta do mês, em percentual** (pedido de 11/12). `GET /me/aulas` devolve,
  além de `presenca` (o período inteiro), `presencaPorMes`: a mesma conta por mês, com
  chave `'2026-11'`. O mês é o do **fuso da escola** (`mes_da_escola`), o mesmo em que o
  calendário põe a aula no dia: a aula das 21h30 do dia 30 já é dia 1º em UTC e, contada
  pelo UTC, cairia no mês seguinte. O percentual sai no front (`percentual`), arredondado
  ao inteiro, e nunca diz "100%" para quem faltou a uma aula nem "0%" para quem entrou em
  uma: nesses casos ele para em 99 e em 1.
- **"Não entrou" é neutro, nunca cor de alerta**: círculo vazado na cor da matéria. A aba é
  um registro do aluno, e não uma cobrança.

### 12.3 · De onde vem

- **`GET /me/aulas`** (`routes/aulas_ao_vivo.py`, regra em `app/aulas_ao_vivo.py`), guard
  `exigir_capacidade("aluno.aulas")`. A capacidade é **só do SAS** (§9.5): o aluno do Ari
  de Sá leva 403 e não vê o destino. A visualização da coordenação SAS ([docs/49](49-entrar-como-aluno.md))
  é sessão `aluno_sas` e vê a aba; a leitura é GET e passa pela trava.
- **Volume:** lê as linhas de presença **do aluno** (~200 por aluno nos dados do §11.6, e
  não as 57 mil) e as `aula_ao_vivo_sas` inteiras (273), filtrando em memória, em vez de
  um `in_` com 200 ids na URL. O alerta do §11.4 era sobre ler as linhas de todos, e isto
  não lê; uma view só faria falta numa tela da coordenação.
- **Gravação:** `aula_gravacao` com status `publicado` ou `publicado_sem_confirmacao` e
  `youtube_video_id`, casada por curso e conferência, a principal **ou** uma das juntadas
  (o professor pode ter gravado na sala que a carga não escolheu como principal). Link
  `https://youtu.be/{id}`.
- **Fuso da escola** (America/Fortaleza) para o dia e a hora, como na carga (§11.3).
- Front: `telas/Aluno/Aulas.tsx`, regra em `dominio/aulasAoVivo.ts` (testada sem DOM),
  `hooks/aulasAoVivo.ts`, `styles/aluno-aulas.css`. Destino `/aulas` no `CascoAluno`,
  depois de Estudar. Fonte `aulasAoVivo` no `registro.ts` (docs/30 regerado).

### 12.4 · Onde a tela se afasta do desenho

| No desenho | Na tela | Por quê |
|---|---|---|
| Barra de presença com um segmento por aula | Barra contínua | Com dezenas de aulas por matéria, um segmento por aula vira risco de 1 px |
| Camada de aulas futuras | "Só aulas que já aconteceram"; dia futuro diz que o calendário mostra o que já aconteceu | O Canvas cria a sala quando a aula começa (§11.1): não há aula futura para mostrar |
| Tokens novos de texto suave, tecla neutra e tecla de ação | Os que já existem (`--alu-texto-2`, `alu-tecla`, `alu-tecla--fantasma`, `--alu-acao` nos links) | O mesmo papel já tinha nome; dois nomes para uma cor só envelhecem separados |
| Destino ativo como pílula preenchida | O sublinhado do casco | É o casco de todas as abas; mudar só aqui faria a Estudar parecer de outro app |
| Painel de detalhe desenhado para esta tela | A `Folha` do casco: de baixo no celular, painel não modal no desktop | É a peça que o aluno já conhece, com Esc e volta de foco prontos |

### 12.5 · Cor

- **Uma cor por matéria**, `--sas-materia-{matematica,fisica,quimica,ingles,redacao}`, com
  hex próprio no dia e na noite (`paleta.css`), nos quatro blocos de `papeis.css`,
  congelada no bloco de impressão de `documento.css` e com alias `--alu-materia-*`. A cor
  diz **qual matéria**, e não como o aluno vai.
- **`--sas-presenca` é o único verde da interface, e só no check.** É exceção pedida à
  regra de [docs/37](37-plano-refatoracao-visual-coordenacao.md) (não existe verde na
  interface). Não vale para nada além do "você entrou".

### 12.6 · O que foi verificado

- `pytest` 3731 passaram (34 pulados), `ruff` limpo; `vitest` 1168, `tsc` limpo, Biome sem
  achado nos arquivos novos.
- `tests/test_aulas_ao_vivo.py` (9, dados inventados): só aula para a qual o aluno foi
  chamado, aluno sem aula, tira-dúvidas fora da conta, ordem das matérias, gravação por
  sala juntada, gravação não publicada não vira link, gravação de outro curso não casa, aula
  em andamento fora da conta, e a camada HTTP. Em `test_capacidades.py` e
  `test_alunos_sas.py`: a capacidade é só do SAS, e a rota usa o guard dela.
  `dominio/aulasAoVivo.test.ts` (20): fuso, grade do mês, teclas, nomes, mensagens do mês.
- **Stack descartável, 08/12**, com dado **inventado** (100 aulas, um aluno com 49 de 84 e
  outro sem nenhuma): API com 401 sem token e 403 para o aluno do Ari de Sá; no browser,
  desktop 1440×900 e celular 390×844, nos dois temas: presença aberta e fechada, ficha e
  folha de quem entrou e de quem não entrou (link `_blank` com `noopener noreferrer`),
  teclado de ponta a ponta (setas atravessando o mês, PageUp, Tab até a ficha, Esc com volta
  do foco), o aluno sem aula, sem rolagem horizontal no celular, a barra inferior com dois
  destinos, e nenhum erro no console.
- Achado e consertado: o título da mensagem do mês herdava a entrelinha do corpo.
- **Não verificado:** a tela com os dados reais (a carga não rodou em produção, e a stack
  do §11.6 foi desmontada); os estados de carregando e de erro no browser (só no código); o
  Safari de verdade; a visualização da coordenação abrindo a aba (só pela leitura do
  código).

### 12.7 · O que falta

1. **A carga em produção** (§11.5), que precisa de autorização. Sem ela, todo aluno SAS vê
   "Você ainda não tem aulas aqui": a carga tem de rodar antes do deploy da aba, ou junto.
2. **A aba fica parada na data da carga.** Aula nova só entra rodando a carga de novo (ela
   não duplica). Se a aba for para ficar, a carga vira rotina no cron, e isso é decisão do
   usuário (§1 diz "carga única").
3. **Aula futura não tem fonte.** Só com um cronograma de fora do Canvas (a coordenação
   SAS) ou com os professores criando evento no calendário do curso.
4. **Gravação só existe nos cursos que o pipeline vigia**; as aulas do 1º semestre vão
   aparecer sem gravação.

## 13 · A aba Notas do aluno SAS (09/12/2026)

Os cinco simulados ITA que a coordenação SAS aplicou em outra plataforma (§6), mostrados
ao aluno: a nota do último, o ano em gráfico ou tabela, e o que olhar. Desenho "Notas v2"
do Claude Design. Capacidade `aluno.notas`, **só do SAS** (§9).

### 13.1 · As regras que vêm da Juliana

- Só os **cinco simulados ITA**; o Canvas do Ari de Sá **não** entra.
- As versões **[Nova]** juntam-se à original: quem fez as duas fica com a [Nova].
- A turma "Teste interno" sai; nome que não está entre os alunos SAS é ignorado.
- **Faltou** = estava em "Notas Finais" de alguma versão e não em "Desempenho".
  **Sem linha** = ainda não estava no programa: a tela diz "desde que entrou".
- **Mês sem simulado** é mês letivo sem prova: julho ("férias em julho") e agosto, sem
  motivo dado. Está em `MOTIVO_DO_MES_SEM_SIMULADO` (`api/app/notas_sas.py`).

### 13.2 · A nota é a da plataforma

A nota mostrada é a da plataforma ("Nota Peso/10 Geral Final" e "Nota Peso/10" por
matéria), não acertos ÷ questões. Nos simulados 4 e 5 o Inglês tem peso, e as duas
diferem em até 0,1. A **faixa** sai da nota, em décimos: ≥ 7,0 Desafiar, ≥ 5,0
Acompanhar, abaixo Intervir. Os **acertos** ("9 de 12") e a % de acertos saem da contagem.

### 13.3 · O banco (0088) e a carga

- `simulado_sas` (ano, número, nome na plataforma, versões, janela de aplicação,
  questões), `resultado_simulado_sas` (situação `fez`/`faltou`; nota só quando fez) e
  `resultado_materia_simulado_sas` (acertos, questões e nota por matéria, nas quatro
  matérias). Os CHECKs travam a coerência; o `.down.sql` apaga as três.
- `api/scripts/carregar_notas_sas.py` funciona em dois passos:
  - **`--reduzir`, local:** lê as planilhas, casa os nomes e devolve um JSON só com
    `canvas_user_id` e números. Nome de aluno não sai da máquina.
  - **`--entrada -`, no servidor:** lê o JSON pelo stdin. Por padrão é ensaio; grava só com
    `--aplicar`. Qualquer incoerência (id desconhecido, matéria faltando, nota fora de 0–10)
    **para sem gravar nada**. Rodar de novo não duplica.
- A carga reduzida de 09/12 está fora do git em `exportacoes/`:

  | Simulado | Fez | Faltou | Observação |
  |---|---|---|---|
  | 1º | 258 | 3 | |
  | 2º | 262 | 20 | |
  | 3º | 217 | 65 | duas versões; um aluno fez as duas |
  | 4º | 156 | 127 | duas versões |
  | 5º | 92 | 191 | |

  Um aluno da lista não tem linha em nenhum.

### 13.4 · Onde a tela se afasta do desenho

| No desenho | Na tela | Por quê |
|---|---|---|
| Nota e faixa calculadas dos acertos | Nota da plataforma; faixa pela nota | §13.2: é a nota que o aluno vê na plataforma |
| Regras das faixas em % de acertos | "nota 7,0 ou mais", "de 5,0 a 6,9", "abaixo de 5,0" | Mesma razão |
| "Mais subiu" sempre | "Manteve" ou "Caiu menos" quando nada subiu | O desenho só previa ano em alta |
| Popover das faixas no desktop | A `Folha` do casco | Como no §12.4 |
| "Faltou" em azul-claro | Cinza de referência, tracejado | Azul diz nota; falta não é nota |
| Painel de controle do protótipo, Google Fonts | Fora | Era do protótipo; LGPD (CLAUDE.md, armadilha 7) |
| Resumo genérico | Casos de fez todos, faltou a todos, e "desde que entrou" | O desenho não cobria |

**Cor:** papel novo `--sas-dado-meio` (#d3e1fa no dia, #1e3c8a na noite), para a etiqueta
Acompanhar. Está nos quatro blocos de `papeis.css`, congelado na impressão
(`documento.css`), com alias `--alu-dado-meio`. O texto azul da tela usa uma mistura local
com o texto, para passar AA.

### 13.5 · O que foi verificado

- **Checagens:**
  - `pytest`: 3766 passaram (34 pulados); `ruff` limpo.
  - `vitest`: 1185; `tsc` limpo; Biome sem achado nos arquivos novos.
- **Testes novos, todos com dados inventados:**
  - `test_notas_sas.py`, `test_carga_notas_sas.py`: leitura de cada planilha, junção de
    versões, nome repetido, carga estragada que para, rodar duas vezes, a rota e o guard.
  - `dominio/notasSas.test.ts`: faixas, destaques, pílula e lacunas.
- **No browser, 09/12**, com API de mentira e cinco perfis inventados (ano cheio, novato,
  faltou a tudo, sem simulado, erro):
  - desktop 1440×900 e celular 390×844, nos dois temas;
  - gráfico e tabela, e a folha das faixas;
  - nenhum erro de console além dos 404 da API de mentira.
- **Achado e consertado:**
  - no celular, o rótulo "70%" caía embaixo do último ponto;
  - com faltas seguidas, os "faltou" se encostavam. Abaixo de ~52 px por coluna, o rótulo
    sai; ficam o círculo e a legenda.
- **Não verificado:**
  - a tela com os dados reais (migration e carga não rodaram);
  - Safari de verdade;
  - a coordenação abrindo a aba pelo "entrar como aluno".

### 13.6 · O que falta

1. **Feito em 09/12, antes do merge:** migration 0088 e carga em produção. O banco
   conferido tem 5 simulados, 1391 resultados (985 "fez") e 3940 linhas de matéria, de
   283 alunos. Como rodou: os dois `.sql` e o script foram montados num `migrate` avulso
   a partir de uma pasta temporária, fora de `/opt/sas`, que depois foi apagada; o
   `/opt/sas` não mudou. A carga precisou de `-e POSTGREST_URL=http://postgrest:3000`,
   porque o `migrate` não tem essa variável. **O deploy deste branch vai sem `--migrar`.**
   Até o deploy, a aba não existe em produção; os dados já estão lá.
2. **Pergunta para a Juliana:** a aluna que entrou em setembro (§6.12) aparece como
   **faltou** no 4º simulado (03–08/09), porque a plataforma a listou como "Não entregue".
   Se ela ainda não estava matriculada, deveria ficar sem linha ("desde que entrou").
3. **Simulado novo** só entra rodando a carga de novo, com a planilha nova.


## 14 · A coordenação SAS: frequência e simulados (10/12/2026)

Os blocos Turma 1 e Turma 2 deixam de ser vazios (§5.4). Painel, Alunos, **Aulas** (aba
nova) e Provas leem a presença nas aulas ao vivo (§11) e os simulados (§13), e cada aluno
ganha uma ficha. O desenho é o "Coordenação SAS" do Claude Design. Duas capacidades novas,
**só do SAS** (§9): `coordenacao.aulas` e `coordenacao.notas`. PR #144, **em produção
desde 10/12** (0089 aplicada, deploy antes do merge) e mergeado em 11/12 (`a4ce142`).

### 14.1 · O pedido e as decisões

O pedido veio do documento "Perfil do Gestor - SAS" (§7, 09/12). Ele pede:

- separação por turma e uma lista nominal buscável;
- engajamento nas aulas por dia, semana, mês e intervalo, com filtro de quem não cumpriu o
  mínimo;
- consumo das listas de atividades;
- participação e nota nos simulados, com a visão histórica;
- a recomendação Intervir, Acompanhar ou Desafiar (hoje só para notas, §14.6);
- se der, ao vivo × gravada.

As decisões do usuário, de 09/12 e 10/12:

| Decisão | O que entrou |
|---|---|
| Serve **2026 e 2027** | Só 2026 (§14.8): o banco não tem dimensão de ano |
| **Faixas de frequência: 0–50, 50–70, 70–100.** 50 e 70 caem na faixa de cima | `frequenciaSas.ts` |
| **O mínimo é 50%** | A linha de ouro de toda barra, e o filtro "Só quem está abaixo do mínimo" |
| ~~A recomendação é por aluno e sai SÓ da frequência~~ (09/12), desfeita em 10/12 | — |
| **Desafiar, Acompanhar e Intervir são só para notas** (10/12) | As faixas de frequência têm nome de faixa (`faixaDeFrequencia()`, `FAIXAS_DE_FREQUENCIA`); as três palavras só aparecem ao lado de uma nota (§14.6) |
| **A recomendação por aluno é a faixa da nota do último simulado** (10/12) | `notasDoAluno().recomendacao`, no Painel, na lista de Alunos e na ficha (§14.6) |
| **Listas de atividades: fora**, por enquanto | — |
| **Classificação por assunto: fora**, por enquanto | — |
| ~~**Ao vivo × gravada: a decidir**~~. **Decidido em 11/12: a aula distingue "assistiu ao vivo" de "assistiu à gravação"** | Em produção desde 14/12 (PR #155): [docs/50 §12](50-plano-gravacao-no-site.md) |

A conta da frequência é a da aba Aulas do aluno (§12.2): o tira-dúvidas e a aula que não
terminou ficam fora (`entra_na_conta`, em `api/app/aulas_ao_vivo.py`, usado pelas duas). A
faixa sai da fração exata (`entrou × 2 < total`), e não do arredondamento: 49,6% continua
abaixo do mínimo. A porcentagem mostrada fica presa à faixa, e a tela nunca diz "50%" ao
lado de "abaixo do mínimo".

### 14.2 · As telas

| Tela | Endereço | O que mostra |
|---|---|---|
| Painel | `/turma-N/painel` (a entrada) | Três cartões, um por pergunta: quantos estão abaixo do mínimo no último mês com aula, contra o mês anterior; quantos fizeram o último simulado, contra o anterior; e como a turma se divide na recomendação (Intervir, Acompanhar, Desafiar, pela nota do último simulado de cada um), uma faixa clicável para cada, e quantos ainda não fizeram nenhum. Embaixo, "Abaixo do mínimo agora": os sete piores do mês |
| Alunos | `/turma-N/alunos` | A lista nominal: busca, período (ano todo ou um mês), faixa de frequência, recomendação (com "Sem simulado"), matéria e ordenação (inclusive "recomendação, Intervir primeiro"). Colunas: frequência (barra, %, k de n, distância do mínimo), última aula, simulados feitos, média, último simulado e recomendação. A linha abre a ficha. Período e matéria recortam só a frequência: a recomendação é do último simulado |
| Aulas | `/turma-N/aulas` | A grade aluno × aula, agrupada por dia, semana ou mês, com período em datas, matéria e "Só quem está abaixo do mínimo". A célula é cheia (50% ou mais), vazada (abaixo), hachurada (sem aula) ou tracejada (não foi chamado). A dica de cada célula lista as aulas |
| Provas | `/turma-N/provas` | Os simulados do ano: a média da turma contra a média das duas turmas, em linha, e a participação embaixo de cada um (fizeram ÷ listados). Uma tabela com os mesmos números |
| Um simulado | `/turma-N/provas/5` | Acertos por matéria, média da turma, e quem fez, da menor nota para a maior, com a **faixa da nota** ao lado (Desafiar, Acompanhar, Intervir, na régua da aba Notas do aluno: 7,0 e 5,0). É o único lugar da coordenação SAS com essas palavras |
| Ficha | `/turma-N/alunos/<id>` | Frequência no período (o único número grande da tela), a faixa semana a semana, as matérias contra a média da turma, os simulados (gráfico e tabela), a recomendação (de qual simulado ela vem, e a que simulados faltou depois), a faixa de frequência e o motivo, a última aula assistida e o período |

O endereço é a fonte do estado: filtros, período e ordenação moram na query, e os links do
Painel já levam o mês ("Ver em Aulas" abre o mês com o filtro do mínimo ligado). Trocar de
turma mantém a aba e o simulado, mas não o aluno.

A semana começa na segunda e é numerada a partir da primeira semana da turma no ano (S1,
S2…). O número não muda quando o período muda.

### 14.3 · O banco (0089) e as rotas

- **0089** cria a view `v_presenca_aula_ao_vivo_sas_por_aluno`: uma linha por aluno SAS,
  com a lista de aulas em que entrou e a de aulas em que foi chamado e não entrou. A
  coordenação lê a turma inteira, cerca de 28 mil linhas de `presenca_aula_ao_vivo_sas`,
  e o projeto não pagina (CLAUDE.md, armadilha 2). Por isso o agregado é feito no banco.
  É uma view comum: a presença só muda quando a carga roda. O `.down.sql` apaga a view.
- **`GET /coordenacao-sas/frequencia?turma=N`** (`coordenacao.aulas`) devolve:
  - as aulas da turma, cada uma com `naConta`;
  - para cada aluno ativo, uma letra por aula: `1` entrou, `0` não entrou, `-` não foi
    chamado.

  "Não foi chamado" não é falta (§11.4). O front recorta por período e matéria.
- **`GET /coordenacao-sas/simulados?turma=N`** (`coordenacao.notas`) devolve:
  - os simulados do ano, com a média das duas turmas;
  - o resultado de cada aluno da turma: fez, com a nota e as matérias, ou faltou.

  Quem não estava listado num simulado não aparece nele. A média das duas turmas conta
  só aluno SAS ativo, e falta não é zero.
- O guard das duas é a capacidade, que já exige a sessão de coordenador SAS. `/turmas`
  continua; **`/coordenacao-sas/alunos` ficou sem uso no front** (a lista vem de
  `/frequencia`) e pode sair.

### 14.4 · A cor

Segue a régua da coordenação ([brief](brief-claude-design-coordenacao.md), docs/37), sem
verde:

- acima do mínimo é preenchido, abaixo é vazado, e a intensidade carrega a distância;
- a linha do mínimo (50%) é ouro e está em toda barra;
- vermelho só no rótulo da distância ("−7 p.p.");
- a comparação (média das duas turmas, média da turma na matéria) é cinza;
- o pior vem primeiro.

A pílula da faixa da nota usa a mesma pilha do medidor da aba Notas: cheio é Desafiar,
meio-tom é Acompanhar, vazado é Intervir. As faixas de frequência não têm pílula: a barra
e a distância bastam.

No gráfico, a série é azul com traço de 3px e ponto de 7px, e a referência é cinza com
traço de 2px e ponto de 4px. A diferença de espessura é a segunda codificação, porque o
cinza fica abaixo de 3:1 no fundo claro. Os mesmos números estão na tabela logo abaixo.

### 14.5 · Onde a tela se afasta do desenho

| No desenho | Na tela | Por quê |
|---|---|---|
| Número grande em vários cartões | Um só por tela: o "abaixo do mínimo" no Painel e a % na ficha | Regra do padrão de campo (docs/37) |
| Filtros que recolhem (a `BarraFiltros` do projeto) | `FaixaDeFiltros`, sempre aberta, com as classes da `BarraFiltros` | Recolhida, ela escondia a busca e o "Agrupar por" ao abrir a tela, e a busca é o requisito |
| Calendário próprio e modo "Intervalo" | `RangeDatas` do projeto, ao lado de Dia, Semana e Mês | O período em datas já é o intervalo |
| Agosto a novembro, o período inventado do protótipo | Os meses que têm aula (março a novembro em 2026), e "Ano todo" | O período vem do dado: mês sem aula seria um filtro vazio |
| Participação sobre o tamanho da turma | Sobre os listados no simulado (fez + faltou) | Quem entrou depois não estava listado (§13.1) |
| Recomendação Intervir, Acompanhar e Desafiar pela frequência, em pílula na lista, na grade, na ficha e no Painel | Recomendação pela nota do último simulado que o aluno fez, no Painel, na lista e na ficha; faixas de frequência com nome de faixa e sem pílula, e a grade de Aulas sem recomendação | Decisões do usuário em 10/12 (§14.6) |
| Pílula Acompanhar em azul-claro | Azul meio (`--sas-dado-meio`), com o texto padrão | Sobre o azul-claro o texto teria de ser escuro nos dois temas, e não há papel de texto assim; decidir tema na tela é proibido (`papeis.css`) |
| Painel em novembro, fixo | O último mês com aula, calculado | Fixo, o Painel envelhece; e o mês corrente daria zero em dezembro, que não tem aula |
| Tamanhos de pílula do protótipo | Os do projeto | Mesma identidade visual (§1) |
| Gráfico encolhido no celular | Largura mínima de 560px, rolagem de lado e abertura no último simulado | Em 320px o eixo e os rótulos se encavalavam |
| Painel de controle do protótipo, Google Fonts | Fora | Era do protótipo; LGPD (CLAUDE.md, armadilha 7) |

### 14.6 · Desafiar, Acompanhar e Intervir são só para notas

A primeira versão da coordenação (10/12) usava as três palavras **pela frequência nas
aulas**, como decidido em 09/12, e a aba Notas do aluno (§13.2) já as usava **pela nota do
simulado** (7,0 e 5,0). Eram duas réguas com o mesmo nome: um aluno podia ver "Desafiar" na
aba Notas dele enquanto a coordenação o marcava "Intervir". Mostrada a colisão, o usuário
decidiu no mesmo dia: **Desafiar, Acompanhar e Intervir são só para notas** (§7).

Como ficou:

- **A frequência tem faixas, não recomendação.** `FaixaDeFrequencia` é `abaixo`
  (menos de 50%), `entre` (de 50% a 69%) e `acima` (70% ou mais), com os nomes "Abaixo de
  50%", "De 50% a 69%" e "70% ou mais", e os curtos "< 50%", "50–69%" e "≥ 70%" na faixa
  do Painel. Os cortes e o mínimo não mudaram. O endereço usa `?freq=abaixo|entre|acima`
  (era `?rec=`), e as classes usam os mesmos nomes (`csas-barra__valor--abaixo`,
  `csas-abaixo`, que era `csas-intervir`).
- **As três palavras só aparecem ao lado de uma nota**, com a régua da aba Notas, lida do
  mesmo código (`dominio/notasSas.ts`, `FAIXAS` e `faixaDosDecimos`): Desafiar 7,0 ou mais,
  Acompanhar de 5,0 a 6,9, Intervir abaixo de 5,0. `PilulaDaFaixaDaNota` é a única peça
  que diz essas palavras. Aparecem em dois papéis:
  - **a faixa da nota de um simulado**, na coluna "Faixa da nota" da página de cada
    simulado;
  - **a recomendação do aluno**, no Painel, na lista de Alunos e na ficha.
- **Um teste trava a regra:** `frequenciaSas.test.ts` falha se algum nome de faixa de
  frequência contiver uma das três palavras.
- **A recomendação de cada aluno é a faixa da nota do último simulado** (decisão de
  10/12). Ela está em `notasDoAluno().recomendacao` (`dominio/simuladosSas.ts`), com teste:
  - "último" é o último que o aluno **fez**, que é o simulado que a capa da aba Notas dele
    abre (`analisarNotas().ultimoFeito`). Assim aluno e coordenação veem a mesma palavra;
  - quem faltou ao mais recente fica com a faixa do último que fez. A ficha diz de qual
    simulado ela vem e a quais faltou depois ("Depois dele, faltou ao 4º e ao 5º"), e a
    lista mostra o número do simulado ao lado da nota;
  - quem não fez nenhum fica **sem recomendação**. O Painel conta essas pessoas à parte,
    e a lista tem o filtro "Sem simulado";
  - a recomendação não muda com o período nem com a matéria escolhidos na lista: esses
    recortam a frequência.

### 14.7 · O que foi verificado

- **Checagens:**
  - `pytest`: 3780 passaram (34 pulados); `ruff` limpo.
  - `vitest`: 1212 passaram; `tsc` limpo; Biome sem achado nos arquivos novos (os 29 avisos
    do lint são os do `main`).
- **Testes novos, todos com dados inventados:**
  - `test_coordenacao_sas.py`: só alunos ativos da turma, aulas só da turma, as letras de
    presença, tira-dúvidas e aula não encerrada fora da conta, a média das duas turmas, a
    falta que não é zero, a rota e os guards;
  - `frequenciaSas.test.ts`, `simuladosSas.test.ts`, `turmasSas.test.ts`: faixas nas
    bordas, recortes, colunas por dia, semana e mês, dicas e endereços; que nenhuma faixa
    de frequência usa as palavras da nota; e a recomendação pelo último simulado feito,
    fora de ordem, nas bordas de 5,0 e 7,0 e para quem só faltou (§14.6).
- **0089** foi e voltou (down e up) num Postgres descartável.
- **No browser, 10/12**, numa stack descartável (Postgres, PostgREST, API e Vite) com 284
  alunos e cerca de 150 aulas por turma, todos inventados:
  - as dez telas em 1440×900 e 390×844, nos dois temas, sem erro de console e sem vazar
    de lado;
  - as duas rotas respondem em menos de 100 ms, com cerca de 53 KB (frequência) e 139 KB
    (simulados);
  - a grade por dia monta 15.733 células em cerca de 750 ms;
  - as dicas da grade e do gráfico conferidas;
  - depois das decisões do §14.6, o texto e os atributos de nove telas varridos. Desafiar,
    Acompanhar e Intervir aparecem no cartão Recomendação do Painel, no filtro e na coluna
    da lista, na ficha e na página do simulado, sempre como faixa de nota. Não aparecem
    na aba Aulas, em Provas, nem em nenhum texto de frequência.
- **Achado e consertado:**
  - a `BarraFiltros` recolhida escondia a busca (§14.5);
  - a coluna Média da lista cortava em 1440;
  - no celular, o texto de leitor de tela das tabelas (`.csas-oculto`, absoluto) escapava
    da caixa que rola, e o Chrome afastava o zoom da página inteira. A caixa ganhou
    `position: relative`;
  - o gráfico espremido no celular (§14.5).
- **Não verificado:**
  - os dados reais (a stack é descartável e os nomes são inventados);
  - Safari de verdade;
  - leitor de tela.

### 14.8 · O que falta

1. ~~**Deploy com `--migrar`** (0089).~~ Feito em 10/12, por clone limpo, antes do merge.
2. **2027.** A decisão é servir 2026 e 2027, mas `aluno.turma_sas` não tem ano, a carga
   desativa quem sai da lista, e as cargas de presença e de notas são únicas. Antes de
   2027 é preciso ter o ano no banco e cargas que rodem de novo.
3. **`/coordenacao-sas/alunos`** pode sair (§14.3).
4. Listas de atividades e assuntos continuam fora (§14.1). Ao vivo × gravada está
   em produção desde 14/12, PR #155 ([docs/50 §12](50-plano-gravacao-no-site.md)).

## 15 · O observador: o ponto focal da escola (11/12/2026)

Os alunos SAS vêm de escolas parceiras, e cada escola tem uma pessoa que acompanha os
alunos que pôs no programa: o **observador**. É o terceiro perfil do SAS, ao lado do aluno
e da coordenação, e o Ari de Sá não tem. **Em produção desde 11/12**, com a carga gravada:
o código está no §15.7, o que foi verificado no §15.9 e como foi ao ar no §15.10.

### 15.1 · O pedido

O documento de requisitos que o usuário colou em 11/12 tem três perfis. O do gestor é o
§14. O do aluno pede o calendário com as gravações, a presença ao longo do mês e a nota
com a recomendação, e as abas Aulas (§12) e Notas (§13) já cobrem quase tudo. Falta uma
coisa só: saber **se o aluno assistiu à gravação**. A aba dá o link do YouTube, mas o
YouTube não diz quem assistiu, e essa é a pendência de "ao vivo × gravada" (§14.1). O
plano para resolvê-la, com o vídeo dentro da folha da aula, é o [docs/50](50-plano-gravacao-no-site.md),
em produção desde 14/12.

O perfil do observador pede:

- a lista de alunos da escola;
- a frequência dos alunos mês a mês e dia a dia;
- a participação no simulado;
- a nota nos simulados, com a recomendação.

Tudo isso já existe nas telas da coordenação (§14). O que o observador acrescenta é o
**recorte**: ele não vê uma turma, vê os alunos dele.

### 15.2 · A planilha

"Relação Escola X Alunos" tem três colunas (Estudante, Escola, Email) e 284 linhas, uma por
aluno. Fica fora do git pela regra `/*.xlsx` da raiz no `.gitignore`, porque tem nome de menor.

- **Os 284 alunos SAS casam pelo nome, todos**, sem acento e sem diferença de caixa, como
  no §6.12. Entram aí o aluno com grafia diferente no Canvas, pelo par do `APELIDOS`, e a
  aluna que entrou em setembro.
- **São 94 escolas.** 30 têm um aluno só, e a maior tem 13. **Escola não é turma:** 38
  escolas têm alunos nas duas turmas.
- **A coluna Email é o observador.** São 94 e-mails, 22 deles de gmail ou hotmail. Em 263
  dos 283 alunos comparáveis, é o mesmo e-mail da conta do aluno no Canvas: a escola
  cadastrou os alunos com o e-mail do ponto focal. Isso não colide com nada, porque o aluno
  SAS entra pelo Canvas e a plataforma não guarda o e-mail dele (§8.8).
- **Nomes parecidos continuam escolas separadas**, porque a planilha manda: duas escolas da
  mesma marca em cidades diferentes, uma escola e a sua "Júnior", uma escola e a sua "II",
  cinco unidades de uma mesma rede. Como o observador vê as linhas dele (§15.3), juntar ou
  separar não muda o que ninguém vê, só o seletor (§15.4).

As correções entram numa tabela da carga, com o motivo de cada uma, como o `APELIDOS` do
§6.12. **A planilha não é editada.**

| Linhas | O que a planilha diz | O que vale | Quem |
|---|---|---|---|
| 7 do Colégio Pódion | Email vazio | O e-mail das outras 6 linhas da escola ("acabou desvinculando da planilha") | Usuário, 11/12 |
| 1 de uma escola | O domínio termina em `.comm` | `.com`, que é o que está na conta do aluno no Canvas | Claude, 11/12, **a confirmar** |
| 2 do Liessin | Dois e-mails na mesma célula, separados por `;` | Dois observadores, cada um com as duas linhas | Leitura da planilha |

### 15.3 · Quem vê quem

**O observador vê só os alunos das linhas que têm o e-mail dele** (usuário, 11/12). A
relação é entre observador e aluno, e não entre observador e escola. A escola é um dado do
aluno (uma por aluno) e serve para o seletor e para o filtro da coordenação.

Pela planilha, isso dá:

- **Liessin:** os dois observadores veem os mesmos dois alunos.
- **Colégio Pódion:** um observador, 13 alunos (com a correção do §15.2).
- **Uma rede com cinco unidades:** um observador, 18 alunos em cinco escolas.
- **Aluno novo** só aparece para o observador quando entra na planilha com o e-mail dele. A
  carga segue a planilha, como a das turmas (§6.12).

**Os três pares.** No Colégio Trinus (4 + 1 alunos), no Colégio COPE Anápolis (1 + 1) e no
Colégio da Luz (1 + 1), os alunos estão divididos entre dois e-mails que parecem ser da
mesma pessoa: o mesmo nome com outra grafia, ou o endereço da escola e um gmail. No COPE, a
conta do Canvas do aluno marcado com um e-mail tem o outro. Se for a mesma pessoa, ela teria
duas contas, cada uma com metade dos alunos. **O usuário vai perguntar à Juliana.** Até a
resposta, esses 6 e-mails ficam fora da carga, e os 9 alunos dessas escolas ficam sem
observador. As outras 88 contas seguem.

### 15.4 · O que o observador vê

| Tela | O que muda em relação ao §14.2 |
|---|---|
| Painel | Os mesmos três cartões, sobre os alunos dele naquela escola |
| Alunos | A lista dos alunos dele, e a linha abre a ficha |
| Aulas | A grade aluno × aula, por dia, semana e mês |
| Provas | Os simulados: quem fez, a nota e a faixa da nota |

- **Uma escola por vez** (usuário, 11/12). Quem tem alunos em mais de uma escola escolhe a
  escola num seletor, como a coordenação escolhe a turma. Quem tem uma escola só não vê
  seletor, só o nome dela.
- **A turma aparece como coluna e filtro** (usuário, 11/12) em Alunos e Aulas, onde a
  coordenação tem a escola. Os alunos de uma escola estão nas duas turmas (§15.2), e a
  ficha mostra a turma no subtítulo.
- **A referência é a média de todos os alunos SAS, só o número** (usuário, 11/12). Onde a
  coordenação vê "a turma contra as duas turmas", o observador vê os alunos dele contra o
  programa inteiro. Nunca aparece nome de aluno ou de escola de fora.
- **As regras são as do §14:** as faixas de frequência com nome de faixa, o mínimo de 50%,
  Desafiar, Acompanhar e Intervir só ao lado de nota (§14.6), e a recomendação de cada aluno
  saindo do último simulado que ele fez.
- **E nada mais** (usuário, 11/12): sem Banco, sem "Entrar como um aluno", sem
  Administração e sem assistente. O observador é gente de fora do SAS olhando dado de
  menor, então o que não foi pedido fica fechado.

### 15.5 · A porta: senha entregue, nome no primeiro acesso

- **Entra pela mesma tela, com e-mail e senha.** `/auth/login` procura o e-mail na
  coordenação do Ari de Sá e depois na SAS (§10.2), e passa a procurar também entre os
  observadores. Um e-mail que já é de coordenação não vira observador: a carga recusa, como
  os scripts das coordenações recusam o e-mail do outro lado (§10.5).
- **A senha inicial é gerada e entregue por alguém** (usuário, 11/12). A carga sorteia uma
  senha por observador e grava e-mail, senha e escolas num CSV com permissão 600, no
  diretório de `SAS_SAIDA_SENHA` (sem ela, o temporário do contêiner), para o usuário ou a
  Juliana entregar. A senha não vai para o stdout, para log nem para documento. O arquivo
  é provado gravável **antes** de o banco ser tocado, como no `criar_coordenador.py`: uma
  senha sorteada que não chegasse ao arquivo ficaria perdida como hash.
- **Ele troca a própria senha e usa o "esqueci minha senha"** (usuário, 11/12): as fases 1
  e 2 do [docs/48](48-plano-senha-e-recuperacao.md) valem também para o observador, com a
  geração de sessão do docs/48 §3.
- **No primeiro acesso, ele preenche o nome, e a foto é opcional** (usuário, 11/12: "no
  onboarding, o observador preenche isso"; depois, "nome e foto (opcional)"). A tela é a
  mesma porta do login, com "Como você quer ser chamado?". Depois do nome vem o lembrete
  de foto que a coordenação já tem, que se dispensa com "Agora não". A planilha não tem
  nome, e até o primeiro acesso a conta aparece pelo e-mail.
- **Não há troca de senha obrigatória** no primeiro acesso (usuário, 11/12). O "Trocar
  senha" fica no rail, como o da coordenação.
- **Toda entrada do observador vai para a auditoria** (usuário, 11/12): `login_ok` e
  `login_falhou`, como a coordenação, e `nome_definido` quando ele preenche o nome.

### 15.6 · A coordenação ganha a escola

A coordenação SAS ganha um filtro por escola nas telas Alunos e Aulas, e a escola vira
coluna na lista (usuário, 11/12). Ela continua vendo as duas turmas inteiras, de todas as
escolas. A escola entra pela mesma carga dos observadores.

Com quatro escolas ou menos, o filtro é de pílulas, como os outros. Com mais, e cada turma
tem dezenas, vira uma lista de seleção. A célula corta o nome longo com reticências, e o
nome inteiro fica no `title`. **Custo conhecido:** com a coluna nova, a lista de Alunos
passa da largura de uma tela de 1440 px, e a Recomendação só aparece rolando a tabela para
o lado. A coluna do nome fica parada. No observador, a coluna é a Turma, que é curta, e
sobram uns 60 px.

### 15.7 · Como está no código

**Banco: migration 0090** (`0090_observador_sas.sql`, com `.down.sql`). Depois dela,
`docker compose restart postgrest` (CLAUDE.md, armadilha 1).

- `escola_sas (id, nome)`, com o nome único sem caixa.
- `aluno.escola_sas_id`, e um CHECK que só deixa aluno SAS ter escola.
- `usuario_observador_sas`: e-mail único sem caixa, nome vazio até o primeiro acesso, senha,
  ativo, foto, geração de sessão e último login, no molde de `usuario_coordenacao_sas`.
- `observador_sas_aluno (observador_id, aluno_id)`: as linhas da planilha, apagadas em
  cascata com o observador ou o aluno.
- `pedido_nova_senha` ganha `usuario_observador_sas_id`, e o CHECK passa a exigir
  exatamente uma das três contas.

**Sessão.** O tipo novo é `observador_sas`, em `TIPOS_DE_SESSAO`, e o docs/38 §1.1 manda
conferir todo lugar que divide o mundo em "aluno" e "o resto". Entraram `sessoes.py`
(abertura com auditoria e último login, e `reemitir_token`, que troca o nome sem esticar o
prazo), `sessoes_validas.py` (a geração e o ativo), `senha_da_conta.py`,
`esqueci_senha.py`, `conta.py`, `foto_perfil.py` e `auditoria.py`. No login, um e-mail que
não é de coordenação nenhuma é procurado entre os observadores.

**A varredura** é a defesa que a lista acima não dá. Um teste chama **todas as rotas da
API** com um token de observador e exige 401 ou 403, menos as públicas e as do alcance
declarado dele (`ALCANCE_DO_OBSERVADOR` em `tests/test_observador_sas.py`):

- as cinco rotas `/observador-sas/*`;
- `/me/foto` (ver, trocar, tirar);
- `/conta/senha` (ver, trocar);
- `/push/configuracao`, que só diz se o push está ligado.

Rota nova que o observador alcance sem estar nessa lista quebra o teste. Ela já achou uma:
**`/missao/hoje` respondia ao observador**, porque só pedia "alguém logado". Hoje a missão e
o Banco inteiro passam pelo `recusar_observador_sas` (`auth.py`), com 403. O chat e o push
recusam dentro da rota, depois de validar o corpo: estão no `RECUSA_DEPOIS_DO_CORPO`, e
um teste à parte prova o 403 com um corpo válido.

**Capacidades.** O lado é próprio, `observador`, e não `coordenacao` com a população SAS.
Pelo `LADO_DO_TIPO`, o lado da coordenação abriria para ele toda capacidade
`coordenacao.*` do SAS, Banco e "Entrar como um aluno" inclusive. São duas capacidades,
`observador.aulas` e `observador.notas`, o par de `coordenacao.aulas` e
`coordenacao.notas`. As quatro telas que o §15.7 da proposta listava saem dessas duas: o
Painel, os Alunos, as Aulas e a ficha leem a frequência, e as Provas leem os simulados.

**Rotas** (`routes/observador_sas.py`):

| Rota | O que devolve |
|---|---|
| `GET /observador-sas/escolas` | As escolas dele, com quantos alunos dele em cada uma |
| `GET /observador-sas/frequencia?escola=` | A frequência dos alunos dele naquela escola, com a turma de cada um e a presença do programa em cada aula |
| `GET /observador-sas/simulados?escola=` | Os simulados dos alunos dele naquela escola, com a média do programa |
| `GET /observador-sas/perfil` | Nome e e-mail |
| `PUT /observador-sas/perfil` | Grava o nome (2 a 120 caracteres, com uma letra), audita e devolve um token novo com o nome |

- **O conjunto de alunos sai do token**, pelo `observador_sas_aluno`, e nunca de parâmetro.
  A escola só estreita dentro dele. Escola que não é dele dá 404 "Escola não encontrada.",
  a mesma resposta da escola que não existe, para não confirmar a existência de nenhuma.
- Aluno desativado e escola sem aluno ativo dele somem.
- **A presença do programa** numa aula é Σ entraram ÷ Σ chamados, somando todos os alunos
  SAS ativos. Num período, soma as aulas do período. Sai só como contagem: nenhum id nem
  nome de fora.
- **A média do programa** nos simulados é a mesma média das duas turmas que a coordenação
  vê (§14), sobre todos os alunos SAS.
- A regra é a de `app/coordenacao_sas.py`: `_montar_frequencia` e `_montar_simulados`
  passaram a receber um conjunto de alunos, e a turma é um caso dele.

**Telas.** Não há tela nova de dado: as seis da coordenação (Painel, Alunos, Aulas, Provas,
simulado e ficha) leem um **recorte** (`telas/CoordenacaoSas/recorte.tsx`), que é uma
turma na coordenação e uma escola no observador. O recorte traz:

- o nome e os caminhos;
- as consultas;
- a referência, "duas turmas" ou "programa";
- a **dimensão**, a coluna e o filtro que a lista ganha: Escola na coordenação, Turma no
  observador;
- as frases, como "seus alunos" contra "a turma" e "média do programa" contra "média das
  duas turmas".

O casco é `cascos/AppObservadorSas.tsx`, com endereços `/escola/<id>/<tela>`
(`dominio/escolasSas.ts`). Ele tem:

- o rail com um bloco por escola, a atual aberta e as outras levando ao Painel delas;
- "Observador" sob a marca, no lugar de "Coordenação";
- a topbar "<nome> · observador SAS";
- no celular, o seletor de escola quando há duas ou mais.

Endereço da coordenação (`/turma-1/...`, `/banco`, `/administracao/...`) ou de escola que
não é dele volta ao Painel da primeira escola dele.

**Carga** (`api/scripts/carregar_observadores_sas.py`, 17 testes em
`tests/test_carga_observadores_sas.py`). Tem duas metades, como a dos alunos (§8.8),
porque a planilha tem nome de menor e nenhum id.

1. **`--reduzir`, na máquina de quem carrega.** Casa cada nome da planilha com a lista
   reduzida dos alunos SAS de 09/12, que tem o `canvas_user_id`. Imprime um JSON **sem nome
   de aluno**, só com escolas, `canvas_user_id` e e-mails de observador. As correções do
   §15.2 são **regras**, e não e-mails escritos no código, porque o repositório é público:
   - linha sem e-mail numa escola de um e-mail só herda esse e-mail;
   - `.comm` vira `.com`;
   - célula com dois e-mails dá dois observadores.

   **`--adiar-escola NOME`** (repetível) tira os observadores de uma escola sem tirar a
   escola dos alunos. É assim que os três pares do §15.3 ficam de fora, e o nome vem pela
   linha de comando, nunca do código. Linha que não casa para a carga e cita o número da
   linha, nunca o nome.
2. **`--entrada -`, no servidor.** Ensaio por padrão, e `--aplicar` para gravar. Para sem
   escrever nada se um `canvas_user_id` não é de aluno SAS, ou se um e-mail já é de conta
   da coordenação. Nesse caso, o e-mail aparece mascarado. No mais:
   - cria as escolas e grava a escola de cada aluno;
   - cria as contas novas com a senha sorteada (§15.5);
   - reativa quem voltou à planilha;
   - desativa quem saiu, que perde os vínculos e cai da sessão em até um minuto;
   - acerta os vínculos.

   Rodar de novo com a mesma entrada não muda nada.

```sh
# Local (a partir de api/):
python -m scripts.carregar_observadores_sas --reduzir "../Relação Escola X Alunos.xlsx" \
    --lista exportacoes/lista-alunos-sas-reduzida-AAAA-MM-DD.json \
    --adiar-escola "<escola>" --adiar-escola "<escola>" --adiar-escola "<escola>" > observadores.json
# No servidor, pelo stdin:
python -m scripts.carregar_observadores_sas --entrada - < observadores.json            # ensaio
python -m scripts.carregar_observadores_sas --entrada - --aplicar < observadores.json  # grava
```

Com a planilha de 11/12 e os três pares adiados, a redução dá:

- 284 linhas, 94 escolas e 88 observadores;
- 277 vínculos: 275 alunos, mais 2 pelo segundo observador do Liessin;
- nenhum aluno de escola não adiada sem observador;
- 9 alunos nas escolas adiadas;
- um observador com mais de uma escola;
- o único `.comm` da planilha saindo como `.com`.

### 15.8 · Em aberto

1. **Os três pares** do §15.3: uma pessoa ou duas, e, se for uma, qual e-mail. O usuário vai
   perguntar à Juliana. Quando ela responder, a carga roda de novo sem o `--adiar-escola`
   da escola resolvida, com a planilha corrigida se for o caso.
2. **O `.comm`** do §15.2. A carga já troca por `.com`, que é o e-mail da conta do aluno no
   Canvas, e falta a Juliana confirmar.
3. **2027:** a escola e a ligação com o observador precisam de ano, pelo mesmo motivo do
   §14.8.
4. **Quem mantém a planilha.** Aluno novo, observador novo ou troca de observador só
   entram rodando a carga de novo, com a planilha atualizada.
5. **Como as senhas chegam aos 88.** A carga gerou o arquivo, que está com o usuário, fora
   do repositório (§15.10). Quem manda, e por qual canal, não foi decidido, e ninguém
   recebeu ainda.
6. **A entrada do observador não foi exercitada em produção** (§15.10). A primeira entrada
   de verdade é a prova, e o nome preenchido aparece na conta.

Fechadas em 11/12: o primeiro acesso não pede troca de senha, a turma aparece como coluna e
filtro, e a entrada vai para a auditoria (§15.5).

### 15.9 · Como foi verificado (11/12)

- **API:** 26 testes em `tests/test_observador_sas.py` e 17 na carga. A suíte inteira passa,
  e o ruff está limpo. Os testes cobrem:
  - a entrada e a auditoria, e a recusa de senha errada e de conta desativada;
  - o recorte por escola, e a referência sem nome de fora;
  - o 404 igual para escola alheia e inexistente;
  - o perfil, e a sessão antiga que cai com a troca de senha;
  - o "esqueci minha senha";
  - a varredura do §15.7.
- **Front:** typecheck e lint limpos, 1.223 testes. Os novos são
  `escolasSas.test.ts`, `recorte.test.ts` e a presença do programa em
  `frequenciaSas.test.ts`.
- **Banco descartável:** um Postgres e um PostgREST num compose à parte, com dados
  inventados (24 alunos, 5 escolas, 5 observadores). A cadeia de migrations rodou do zero
  até a 0090. O `down` da 0090 desfez tudo e devolveu o CHECK antigo, e o `up` de novo
  aplicou. A carga de verdade rodou nele, e uma segunda vez não mudou nada.
- **Browser** (Chrome headless, porque o MCP estava preso por outra sessão), pelo
  observador:
  - primeiro acesso e lembrete de foto;
  - o rail com as duas escolas dele, sem Banco nem Administração;
  - a presença do programa no Painel, conferida com a mesma conta feita em SQL (56%);
  - a coluna Turma e o filtro;
  - a ficha com "presença do programa" e "média do programa";
  - Provas com a coluna "Programa";
  - a troca de escola pelo rail;
  - `/turma-1/painel`, `/banco`, "Entrar como um aluno" e escola alheia voltando ao Painel
    dele;
  - no celular, nenhum transbordo e o seletor de escola.

  Ele só chamou `/observador-sas/*`, sem erro no console.
- **Browser, pela coordenação:**
  - a coluna e o filtro de Escola em Alunos e Aulas, de pílulas e, com cinco escolas, de
    lista;
  - a ficha e as Provas com "média da turma" e "Duas turmas", como antes;
  - nenhuma frase do observador vazando;
  - `/escola/...` voltando à turma.

### 15.10 · Em produção (11/12)

As duas etapas foram autorizadas pelo usuário separadamente, o deploy primeiro e a carga
depois.

**Deploy.** O PR #147 (merge `917424c`) subiu com `deploy.sh --migrar` a partir de um clone
limpo nesse commit. O ensaio do rsync mostrou exatamente os arquivos do PR (17 novos e 36
alterados) e nada apagado no servidor. O deploy aplicou só a 0090, reiniciou o PostgREST, e
o teste de saúde passou antes e depois. O teste de saúde é genérico, então a prova da
funcionalidade foi feita à parte:

- `/api/observador-sas/escolas` e `/perfil` sem token passaram de 404 a 401;
- o PostgREST enxerga as três tabelas novas e `aluno.escola_sas_id`;
- o pedaço `AppObservadorSas` está no bundle publicado.

**Carga.**

1. A redução local, com os três `--adiar-escola` e a lista reduzida de 09/12, deu 94
   escolas, 88 observadores e 277 vínculos. O JSON não tem nenhum nome de aluno.
2. O ensaio no servidor não achou e-mail de coordenação nem aluno fora do SAS.
3. A gravação usou `--aplicar` com `SAS_SAIDA_SENHA` numa pasta temporária **do contêiner
   da API que já estava rodando** (`docker compose exec`). Com `docker compose run --rm`,
   o arquivo de senhas sumiria junto com o contêiner.
4. O arquivo foi copiado para a máquina do usuário, fora do repositório e com permissão
   600, sem passar por log. Depois, foi apagado do contêiner.

Depois da carga, o banco tem:

- 94 escolas;
- os 284 alunos SAS ativos com escola;
- 88 observadores ativos, nenhum com nome, porque ninguém entrou ainda;
- 277 vínculos.

Um segundo ensaio com a mesma entrada não muda nada.

**Não exercitado:** a entrada de um observador em produção. Entrar com uma conta de verdade
gravaria na auditoria uma entrada que não foi da pessoa, e marcaria o último login dela.

**Para rodar de novo** (a resposta da Juliana, um aluno novo ou um observador novo), a
sequência é a mesma. Observador que já existe mantém a senha, e só as contas novas saem no
arquivo.

### 15.11 · A coordenação SAS vendo como o observador (11/12)

**O pedido** (11/12/2026): "assim como tem para o aluno, o coordenador deve conseguir ver
como observador também". É o "Entrar como um aluno" do [docs/49](49-entrar-como-aluno.md),
com o observador do outro lado. **Implementado em 11/12, fora de produção.**

| Decisão | Origem |
|---|---|
| Um card "Entrar como um observador" na Administração da coordenação SAS, ao lado do do aluno, que abre a lista com busca | Pedido explícito, lido pelo molde do docs/49 |
| **Só a coordenação SAS**, porque o observador só existe no SAS | Consequência do pedido |
| **Só leitura, uma hora, e cada entrada na auditoria**, como a do aluno | Padrão do docs/49, a confirmar |
| **Não conta como acesso dele**: nada de `login_ok` do observador nem `ultimo_login_em`, porque o "já entrou" da lista e a primeira entrada de verdade (§15.8) leem isso | Padrão do docs/49, a confirmar |
| A coordenação entra mesmo em quem ainda não deu nome, que hoje são todos: o primeiro acesso não aparece, e a conta aparece pelo e-mail | Escolhido pelo Claude, a confirmar |

**Como funciona.** O desenho é o do docs/49 §2, rota por rota:

1. **A lista**, `GET /visualizacao/observadores`, traz os observadores ativos com
   nome (ou nada, até o primeiro acesso), e-mail, as escolas dos alunos ativos de cada um,
   quantos alunos são e se ele já entrou. A busca da tela casa nome, e-mail ou escola.
2. **A porta**, `POST /visualizacao/observadores/{id}`, relê a conta da coordenação (403
   se foi desativada) e o observador (desligado e inexistente dão o mesmo 404). Grava
   `visualizacao_observador` na auditoria, com a coordenação como autora e
   `observador_sas/<id>` como recurso.
3. **O token** é o do observador, montado pela mesma função do login dele
   (`sessoes._reivindicacoes_do_observador`), com a reivindicação `visualizacao` de quem
   olha. Cada rota responde o que responderia a ele, e `sessoes_validas.conferir` confere
   as duas contas: a troca de senha ou a desativação de qualquer uma das duas encerra a
   visualização.
4. **A trava de só leitura** é a do docs/49 §3.1, pelo método, e a frase diz "como o
   observador".
5. **No front**, a sessão da coordenação fica guardada como no docs/49. O casco do
   observador, quando está em visualização:
   - não pergunta o nome nem oferece a foto;
   - troca a conta do rodapé do rail por "Vendo como … · só leitura / Sair da
     visualização";
   - no celular, mostra esse botão flutuando logo acima da barra inferior;
   - diz o mesmo na topbar.

   Sair, ou a hora vencer, volta para a lista.

**A varredura** do §15.7 ganhou uma irmã: com o token da visualização, toda rota da API
alcança exatamente as **leituras** do `ALCANCE_DO_OBSERVADOR`. Toda escrita leva o 403 da
trava antes de a rota rodar.

**Verificado em 11/12.**

- 11 testes novos em `tests/test_observador_sas.py`, mais a capacidade nos dois
  catálogos.
- Front: 4 testes da busca da lista.
- Suíte inteira da API: 3840 passando. Front: 1231.
- Pelo browser, numa stack descartável com dados inventados:
  - Ju achou o card e a lista;
  - a busca por escola funcionou;
  - entrar como uma observadora sem nome abriu o Painel dela, sem primeiro acesso nem
    lembrete de foto, com "Vendo como <e-mail> · só leitura";
  - a tela só chamou `/observador-sas/*`;
  - uma escrita direta com o token deu 403;
  - no celular, o botão ficou acima da barra, sem transbordo;
  - sair voltou à lista;
  - um observador com nome apareceu pelo nome;
  - o "Entrar como um aluno" seguiu funcionando.
- No banco, as duas entradas ficaram na auditoria com a Ju como autora. Nenhum
  `login_ok` de observador foi gravado, e o nome e o último login da observadora
  continuaram vazios.

