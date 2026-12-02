# 47 — Alunos SAS

> **Estado em 02/12/2026:** a fundação está **em produção desde 02/12** (PR #132, merge
> `fb4474e`, deploy com a migration 0083): sessão, rotas e telas. Ainda **não há nenhum
> aluno nem coordenador SAS cadastrado** — os 2.202 alunos estão como `ari_de_sa` e
> `usuario_coordenacao_sas` está vazia —, porque a origem das duas listas ainda vai ser
> dita (§6.3). Para quem já usa a plataforma, nada mudou. As
> decisões ficam no §1. A regra de não mostrar mock está no §4, as telas no §5, o que
> falta perguntar no §6 e o registro do que foi dito no §7. O que o código faz está no
> §8, e a arquitetura para ligar uma função de um lado no outro, no §9.

## 1 · Decisões

| Decisão | Por quê | Quem |
|---|---|---|
| A plataforma vai atender uma segunda população, os **alunos SAS**, **separada** das turmas do Colégio Ari de Sá | Pedido explícito | Usuário, 01/12 |
| A estrutura é parecida com a do Ari de Sá: há alunos e há coordenadores desses alunos | Pedido explícito | Usuário, 01/12 |
| **A identidade visual é a mesma.** O aluno SAS usa a mesma identidade visual do aluno Ari de Sá, e o coordenador SAS a mesma da coordenação | Pedido explícito | Usuário, 01/12 |
| **Nada que for mock aparece para o aluno SAS.** O exemplo dado é o XP (§4) | Pedido explícito | Usuário, 01/12 |
| **A aba Estudar é igual**, com os mesmos quatro cards e a mesma estrutura (§5.1) | Pedido explícito | Usuário, 01/12 |
| **O aluno SAS não tem acesso ao Tio Léo**, o agente de IA (§5.2) | Pedido explícito | Usuário, 01/12 |
| **Hoje, Provas e Jornada não têm nada para o aluno SAS, por enquanto** (§5.3) | Pedido explícito | Usuário, 01/12 |
| **O coordenador SAS tem a mesma divisão em blocos do coordenador Ari de Sá, com dois blocos: Turma 1 e Turma 2** (§5.4) | Pedido explícito | Usuário, 01/12 |
| **Os dois blocos têm Painel, Alunos e Provas. Painel e Provas ficam vazios, e Alunos tem só a lista de alunos** (§5.4) | Pedido explícito | Usuário, 01/12 |
| **Fora dos blocos, o coordenador SAS tem Banco, igual ao do Ari de Sá, e Administração, vazia** (§5.4) | Pedido explícito | Usuário, 01/12 |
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

### 5.1 · Aluno: a Estudar é igual

São os mesmos quatro cards, na mesma ordem e com o mesmo desenho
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

O número do card Banco de questões e o texto "do ITA e do IME" dependem do banco que o aluno
SAS vai usar (§6.6).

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

Fora dos blocos:

| Aba | Coordenador SAS |
|---|---|
| Banco | **Igual ao do Ari de Sá**: questões, estatísticas e "Minha lista" ([web/src/telas/Banco/](../web/src/telas/Banco/)) |
| Administração | **Vazia** |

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

### 6.4 · Como o aluno SAS entra na plataforma?

Pelo Canvas, como o aluno Ari de Sá, ou por outro meio?

### 6.5 · Quem são os coordenadores SAS?

Algum coordenador vê as duas populações? Quem administra os acessos de cada lado? Hoje os
papéis são três ([docs/19](19-roadmap.md)). A Administração do coordenador SAS fica vazia
(§5.4), então quem cria e remove o acesso dos coordenadores e dos alunos SAS precisa ser
outra pessoa: o administrador da plataforma, por exemplo.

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

### 6.12 · De onde vem a Turma de cada aluno?

É uma section do Canvas, um curso, uma planilha ou uma escolha do coordenador?

### 6.13 · O coordenador SAS tem o assistente de IA da coordenação?

A decisão do §5.2 é só sobre o aluno.

### 6.14 · O que entra na lista de alunos da coordenação SAS?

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

## 8 · O que o código faz

PR #132, em produção desde 02/12/2026 (§8.7).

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
  não é de `usuario_coordenacao`, o login procura em `usuario_coordenacao_sas`. Um e-mail é
  de um lado só, e se estiver nos dois vale o do Ari de Sá.
- Os lugares que tinham `else` e foram consertados: foto de perfil, dono da lista de
  questões (`routes/banco.py::_dono`, que dava ao não-aluno o lado da coordenação) e o
  estudo anexado às questões.

### 8.3 · Telas

- **Aluno SAS**: o MESMO casco do aluno do Ari de Sá, lendo o catálogo de capacidades
  (§9). Menu só com Estudar, `/` leva a `/estudar`, sem coluna lateral, sem indicadores no
  topo do celular, sem barra inferior no celular (com um destino só ela não navega), sem
  Tio Léo, sem cantina e sem onboarding de vestibular. O link "Revisar
  os N erros" some, e o treino só abre pela origem `lista`. O resumo do treino volta para a
  Estudar e não mostra "O que isto mudou", que fala da fila mockada e de XP.
- **Coordenador SAS**: casco próprio (`cascos/AppCoordenacaoSas.tsx`) com as classes do
  casco do Ari de Sá. Rail com Turma 1 e Turma 2 (Painel, Alunos, Provas), Banco e
  Administração. Painel, Provas e Administração dizem que estão vazios. Alunos é uma tabela
  de uma coluna, nome e inicial, sem link. A entrada é `/turma-1/alunos`, e todo endereço
  do Ari de Sá cai lá.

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

### 8.5 · Como criar, enquanto a origem das listas não chega

Não há tela para isso, e a Administração do SAS está vazia por decisão. Para testar:

```sql
-- um aluno vira SAS, na Turma 1 (entra pelo Canvas, com a conta que já tem)
UPDATE aluno SET populacao = 'sas', turma_sas = 1 WHERE id = '…';

-- uma conta da coordenação SAS (o hash é o de app/auth.py::hash_senha)
INSERT INTO usuario_coordenacao_sas (email, nome, senha_hash) VALUES ('…', '…', 'pbkdf2_sha256$…');
```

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

## 9 · Arquitetura: capacidades por população

O pedido (§7, 01/12) é aproveitar o código e ligar uma função de um lado no outro quando
fizer sentido. São quatro peças, e as três primeiras já estão no branch.

### 9.1 · Um catálogo só

`api/app/capacidades.py` e a cópia `web/src/dominio/capacidades.ts` dizem, numa tabela, o
que cada população tem:

| Capacidade | Ari de Sá | SAS |
|---|---|---|
| `aluno.estudar` | sim | sim |
| `aluno.hoje`, `aluno.provas`, `aluno.jornada` | sim | — |
| `aluno.tio_leo`, `aluno.mock`, `aluno.cantina` | sim | — |
| `coordenacao.alunos`, `coordenacao.banco` | sim | sim |
| `coordenacao.painel`, `coordenacao.provas`, `coordenacao.administracao`, `coordenacao.assistente` | sim | — |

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
4. Atualizar `test_o_aluno_sas_tem_so_a_aba_estudar` e o §1 deste documento: ligar é
   decisão de produto.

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

