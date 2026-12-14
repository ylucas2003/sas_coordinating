# 50 · A gravação da aula dentro do SAS, e quem assistiu

> **Estado (14/12/2026): fases 1 a 3 EM PRODUÇÃO desde 14/12 (PR #155), com
> as durações medidas (§12.5).** A folha sem frase de meta nem de promessa
> (§1) está em produção desde 14/12, PR #157 (§12.6). Verificadas com testes e no
> browser, em stack descartável (§12). A migration é a 0091. Ficaram de fora a
> correção à mão (§5.7) e a fase 4. As propostas do §11 entraram como padrão:
> S3, 80%, gravação nas faixas e sem prazo. Responde à pendência "ao vivo × gravada" do
> [docs/47 §14.1 e §15.1](47-alunos-sas.md).

Hoje o aluno SAS abre a aula na aba Aulas e o botão "Assistir gravação" leva
para o YouTube, em outra aba. O SAS não fica sabendo se ele assistiu. Este plano
põe o vídeo **dentro da folha da aula**, mede **quanto dele o aluno viu** e
separa, para o aluno e para a coordenação, **quem assistiu ao vivo** de **quem
assistiu à gravação**.

## 1 · O pedido e as decisões

O pedido, de 11/12/2026, em três mensagens:

> quero fazer um plano de implementacao para possibilitar o aluno sas assistir a
> aula direto na pagina sas

> quero ver com vc como poderiamos fazer para atribuir de maneira justa ao aluno
> se ele assistiu ou nao a aula

> quero fazer essa diferenciacao entre assistido ao vivo e assistido gravado

| Decisão | Origem |
|---|---|
| **A aula distingue "assistiu ao vivo" de "assistiu à gravação"**, para o aluno e para a coordenação | Pedido explícito, 11/12 |
| O vídeo é o arquivo que o pipeline já guarda no S3, tocado no player do próprio navegador, e não o player do YouTube embutido (§3) | Proposta do Claude, a confirmar |
| A medida é a soma dos trechos do vídeo que tocaram de verdade, sem contar duas vezes nem contar o que foi pulado (§4) | Proposta do Claude, a confirmar |
| **"Assistiu à gravação" é ter visto 80% ou mais do vídeo** (§5.3) | Proposta do Claude, a confirmar |
| A presença da aula é ao vivo **ou** gravação, e é ela que entra nas faixas de 50% e 70% ([47 §14.1](47-alunos-sas.md)) | Proposta do Claude, a confirmar |
| Sem prazo: a gravação conta no mês da aula, e a coordenação vê quando foi assistida (§5.4) | Proposta do Claude, a confirmar |
| A coordenação pode marcar à mão, com motivo e auditoria (§5.7) | Proposta do Claude, a confirmar |
| O tira-dúvidas continua fora da conta, com ou sem gravação | Herdado de [47 §12.2](47-alunos-sas.md) |
| Na visualização da coordenação ([docs/49](49-entrar-como-aluno.md)), o vídeo toca e o progresso **não** é gravado | Consequência da trava de [49 §3.1](49-entrar-como-aluno.md) |
| **Sem frase de meta nem de promessa na folha**: saíram "Assistindo à gravação aqui, a aula conta na sua presença" (topo), "Assistindo 72 min dos 90 min (80%)…" (antes do primeiro minuto) e o aviso próprio da visualização. A barra com a marca do limiar fica. Em produção desde 14/12, PR #157 (§12.6) | Pedido explícito, 14/12 |

## 2 · O que existe hoje

- **A aba Aulas** ([47 §12](47-alunos-sas.md)): calendário das aulas ao vivo,
  presença do aluno e uma folha por aula. A folha tem "Assistir gravação", um
  link `https://youtu.be/{id}` em nova aba, em dois lugares de
  `web/src/telas/Aluno/Aulas.tsx`: a lista do dia no celular e a folha.
- **A presença ao vivo é só "entrou ou não"** ([47 §11.1](47-alunos-sas.md)): o
  BigBlueButton não dá hora de entrada nem permanência, e quem entrou por um
  minuto conta. A presença nas aulas do 2º semestre foi de **16% a 18%**
  ([47 §11.6](47-alunos-sas.md)): a gravação deve ser o caminho de muita gente.
- **O pipeline de gravação** ([docs/19](19-roadmap.md), Sprint Aulas): baixa do
  BigBlueButton, compõe com ffmpeg (1920×1080, x264 `veryfast` CRF 23, AAC
  128k; `api/app/gravacoes_aula/compositor.py`), guarda no **S3 privado** em
  `aulas/{curso}/{conferencia}.mp4` (`armazenamento_s3.py`), publica no
  YouTube como não listado e cria a página da aula no Canvas (691, 692, 693; o
  581 não tem página). `aula_gravacao` guarda `s3_bucket`, `s3_chave_composto`
  e `duracao_minutos`, que é a da sala, e não a do vídeo.
- **Só há gravação nos cursos que o pipeline vigia** (581, 691, 692, 693), e só
  desde 29/08. O 1º semestre não tem ([47 §12.7](47-alunos-sas.md)).
- **As aulas de 2026 acabaram**: os cursos do 2º semestre foram de agosto a
  novembro ([47 §11.2](47-alunos-sas.md)). O ganho imediato é a revisão; o
  grande é 2027, que depende de duas coisas fora deste plano: a carga de presença
  virar rotina ([47 §12.7](47-alunos-sas.md), item 2) e o banco ganhar ano
  ([47 §14.8](47-alunos-sas.md)).
- **A coordenação SAS e o observador leem a presença pelas mesmas funções**
  (`api/app/coordenacao_sas.py`), com uma marca por aula: `"1"` entrou, `"0"` não
  entrou, `"-"` não foi chamado. A view `v_presenca_aula_ao_vivo_sas_por_aluno`
  (0089) entrega os arrays `entrou_em` e `nao_entrou_em`.
- **O CSP do nginx** (`infra/vps/nginx.conf`) tem `default-src 'self'` e nenhum
  `media-src`: hoje o navegador recusaria um vídeo vindo do S3.

## 3 · De onde vem o vídeo

As duas opções medem o progresso. A diferença está no resto:

| | Arquivo do S3 no player do navegador | Player do YouTube embutido |
|---|---|---|
| **Quem entra no navegador do aluno** | A AWS, operadora já contratada, que serve as imagens do banco (`img-src` do CSP). Sem script e sem cookie | O Google: script, iframe e cookie. `youtube-nocookie.com` só adia o cookie até o play. Contraria a armadilha 7 do CLAUDE.md (menores de idade) |
| **CSP** | `media-src` com o endereço do bucket | `frame-src` e `script-src` com o YouTube |
| **Fugir da medida** | O link assinado vence em horas | O id do vídeo está na página e abre direto no youtube.com |
| **Qualidade que se adapta à rede** | Não: um arquivo só, 1080p, até a fase 4 (§10) | Sim |
| **Custo** | Banda de saída da AWS, todo mês (§8) | Nenhum |
| **Peso no VPS** | Nenhum: o vídeo vai do S3 para o aluno | Nenhum |

**Proposta: o S3.** É o único caminho que não põe o Google no navegador de
menores de idade e que deixa o SAS ser o único lugar onde a gravação passa. O
preço é real: **custa dinheiro todo mês** e, sem uma versão mais leve, o aluno
com internet fraca vai esperar mais o vídeo carregar do que esperaria no
YouTube.

## 4 · Como se mede quanto o aluno viu

### 4.1 · No navegador

1. O player avisa a posição do vídeo umas quatro vezes por segundo (`timeupdate`).
2. **Andou pouco, de 600 s para 601 s em 1 s de relógio?** O vídeo tocou, e o
   trecho entre as duas posições foi assistido. **Pulou, de 600 s para 2400 s de
   uma vez?** O aluno arrastou a barra: o salto não conta, e a contagem
   recomeça no ponto novo. O limite entre os dois é 2× o tempo decorrido, mais
   uma tolerância.
3. **Um trecho só conta** se o vídeo está tocando, a aba está visível (ou o
   vídeo está em janela flutuante, `pictureInPictureElement`), o som do player
   está ligado e a velocidade é de no máximo 2x. O seletor de velocidade da tela
   para em 2x.
4. **Envio**: os trechos novos vão a cada 30 s, com sorteio entre 25 e 35 s para
   os alunos não se alinharem, e também na pausa, no fim do vídeo e quando a
   página some (`visibilitychange` para `hidden`, e `pagehide`). O envio usa
   `fetch` com `keepalive: true`. **Não usar `sendBeacon`**: ele não manda
   cabeçalho `Authorization`, e a API autentica pelo Bearer.
5. **Sem rede**, os trechos ficam no `localStorage`, por aluno e aula, e vão no
   envio seguinte.
6. **Continuar de onde parou**: o servidor devolve a última posição, e o player
   começa nela.

Um exemplo, numa aula de 100 minutos:

| Quando | O que o aluno fez | Trechos guardados |
|---|---|---|
| Segunda | Viu de 0 a 20 min | 0–20 |
| Segunda | Pulou para 50 min e viu até 60 | 0–20, 50–60 |
| Terça | Voltou para 15 min e viu até 35 | 0–35, 50–60 |

O trecho de 15 a 20 min não conta de novo, e o que foi pulado não conta. Total:
35 + 10 = 45 min, ou seja, **45%**.

### 4.2 · No servidor

`POST /me/aulas/{aula_id}/progresso`, com `{"trechos": [[início, fim], …]}`
(no máximo 200 por envio):

1. **Confere** que o aluno foi chamado para a aula (tem linha em
   `presenca_aula_ao_vivo_sas`) e que a aula tem gravação publicada, com duração.
2. **Corta** cada trecho para dentro de `[0, duração]`. A duração é a do
   arquivo, medida pelo servidor com `ffprobe`, nunca a que o navegador informa.
3. **Junta** com os trechos já guardados. Dois trechos a menos de 1 s um do
   outro viram um só.
4. **Orçamento, um balde de saldo**: o balde enche 2 s a cada segundo de relógio,
   até um teto de 120 s, e começa cheio. Cada segundo novo de vídeo gasta 1 s do
   balde, e o que passar do saldo é descartado, sem erro. No longo prazo, ninguém
   ganha mais que 2x o tempo real, por mais que envie. Um envio forjado dizendo
   "vi a aula inteira" ganha no máximo dois minutos, e forjar 80% da aula exige
   manter envios durante pelo menos o tempo de assisti-la a 2x.

   ⚠️ O balde, e não uma folga por envio: "2 × o tempo desde o último envio +
   60 s" soma a folga **a cada envio**, e com um envio por segundo deixaria passar
   62 s de vídeo por segundo.
5. **Grava** uma linha por aluno e aula (§6.1) e, quando a soma cruza o limiar,
   o instante em que cruzou (`assistida_em`).

A regra mora em Python, num lugar só (`app/gravacao_assistida.py`), em funções
puras e testadas, como o `entra_na_conta` de `app/aulas_ao_vivo.py`. O banco
guarda o **resultado** (`assistida_em`), e as views só leem esse resultado:
trocar o limiar exige recalcular as linhas com um script, e não editar SQL.

O protótipo do §9 implementa os passos 1 a 5, mas com a folga por envio do aviso
acima. Para medir carga, isso não muda nada (o custo é o mesmo); para a regra, a
versão de verdade usa o balde.

### 4.3 · O que a medida não sabe

Se o aluno está prestando atenção. Ela garante que o vídeo tocou com som, numa
aba visível e numa velocidade razoável, e não que havia alguém olhando. É o
mesmo limite de qualquer plataforma de curso: é um sinal de que ele assistiu, e
não uma prova.

## 5 · A regra justa

### 5.1 · O que "justo" quer dizer aqui

1. **A gravação só soma.** Nenhum aluno fica com a frequência menor do que tem
   hoje.
2. **O aluno conhece a regra e vê o próprio progresso**, inclusive quanto falta
   para contar.
3. **Mede o conteúdo visto**, e não o tempo de tela nem até onde a barra foi
   arrastada.
4. **Não cobra o que a escola não entregou**: aula sem gravação, falha técnica e
   o período anterior à medição não viram falta.

### 5.2 · Os estados da aula

| Estado | Quando | O que o aluno lê | Conta na presença |
|---|---|---|---|
| **Ao vivo** | Entrou na sala | "Você entrou ao vivo" | Sim |
| **Gravação** | Não entrou e viu 80% ou mais | "Você assistiu à gravação em 03/12" | Sim |
| **Gravação em parte** | Não entrou e viu menos de 80% | "Você assistiu 62% · faltam 17 min para contar" | Não |
| **Não assistiu** | Nem um nem outro | "Você não entrou", neutro, como hoje ([47 §12.2](47-alunos-sas.md)) | Não |
| **Ao vivo, e reviu** | Entrou e depois viu parte da gravação | "Você entrou ao vivo" e "reviu 40% da gravação" | Sim, como ao vivo |

- **O ao vivo vence.** Quem entrou e também reviu conta como ao vivo, e a
  coordenação vê os dois: quem revê é um sinal útil.
- **Aula sem gravação** fica só com o ao vivo, como hoje. Nunca aparece
  "faltou à gravação".

### 5.3 · Por que 80%, e a diferença com o ao vivo

- **A folga de 20%** cobre a espera do começo da sala, o intervalo e o fim. Numa
  aula de 111 min (17h27 às 19h18), 80% são 89 min de vídeo, ou 45 min reais
  a 2x.
- **A diferença com o ao vivo**: ao vivo, um minuto basta; pela gravação, 80%.
  Isso não foi escolhido: a presença ao vivo é frouxa porque o BigBlueButton não
  dá a duração (47 §11.1). A proposta é aceitar a diferença e escrevê-la na
  tela da coordenação. A alternativa é baixar o limiar, por exemplo para 50%.

### 5.4 · Sem prazo

A gravação conta quando o aluno chega ao limiar, e conta **no mês da aula**, no
fuso da escola (`mes_da_escola`, `app/aulas_ao_vivo.py`). A consequência: a
frequência de um mês passado pode subir depois. Por isso a coordenação vê **a
data** em que cada gravação foi assistida, e o aluno também.

A alternativa é um prazo (por exemplo, até 14 dias depois da publicação). Ele
mede melhor o acompanhamento em dia, mas pune quem revê para a prova.

### 5.5 · Antes da medição

Quem viu a gravação no YouTube antes do deploy não é conhecido. Como a presença
combinada só soma, nada vira falta. Qualquer aula antiga pode ser assistida no
SAS depois do deploy, e conta. A coordenação lê **"gravação medida desde
DD/MM/2026"** ao lado do número, para não comparar meses medidos com meses não
medidos sem saber.

### 5.6 · Dois caminhos para a mesma aula

A página da aula no Canvas (691 a 693) também embute o vídeo do YouTube, e o
link não listado continua valendo. **Quem assistir por lá não é contado.**

| Opção | O que custa |
|---|---|
| (a) A folha avisa: "só conta assistindo aqui" | Nada. O aluno que já tem o hábito do Canvas fica de fora até ler o aviso |
| (b) A página do Canvas troca o vídeo por um link para o SAS | Escreve no Canvas (pede autorização), muda `pagina_canvas.py` e as páginas já publicadas |

**Proposta:** (a) na fase 2 e (b) para 2027.

### 5.7 · Correção à mão

O aluno que assistiu e a medida falhou (aparelho sem `keepalive`, aba fechada
sem rede) pede à coordenação, que marca "assistiu à gravação" com motivo. A
marca vai para a auditoria e fica visível como marcada pela coordenação. Fase 3.

## 6 · O que muda no código

### 6.1 · Banco

A próxima migration livre (hoje a **0091**: a 0090 é a do observador), com o par
`.down.sql`:

- `aula_gravacao.duracao_video_segundos integer`, preenchida pelo `ffprobe`.
- **`progresso_gravacao_aula`**, uma linha por aluno e aula:
  - chave `(aluno_id, aula_id)`, com `aula_id` apontando para
    `aula_ao_vivo_sas`. É a aula, e não a gravação, porque a presença é por aula
    e a gravação pode ter vindo de uma sala juntada (47 §12.3);
  - `trechos jsonb` (já juntados), `segundos_assistidos integer`,
    `ultima_posicao_segundos integer`;
  - `saldo_segundos`, o balde do §4.2, que enche a partir de `ultimo_envio_em`;
  - `primeiro_envio_em`, `ultimo_envio_em`, `assistida_em` (nulo até cruzar o
    limiar);
  - na fase 3, `marcada_por` e `motivo` (§5.7).
- **A view da presença** (0089) ganha o array `gravacao_em`: as aulas com
  `assistida_em` e sem `entrou`. Continua uma linha por aluno, o agregado que a
  armadilha 2 do CLAUDE.md pede.
- **Sem GRANT ao `sas_leitura`**, como a 0087 e a 0089: o MCP da coordenação não
  lê presença.
- **Volume**: no pior caso, 284 alunos × ~200 aulas ≈ 57 mil linhas, a mesma
  ordem da presença. O aluno lê só as linhas dele, e a coordenação lê a view.
- Depois de aplicar, `docker compose restart postgrest` (armadilha 1).

### 6.2 · Pipeline de gravação

- `compositor.py`: `-movflags +faststart`, que põe o índice do mp4 no começo
  do arquivo. Sem ele o vídeo toca, mas o navegador precisa buscar o índice no
  fim do arquivo antes de começar.
- No fim da composição, a duração pelo `ffprobe`, gravada em
  `duracao_video_segundos`.
- **Script de uma vez** para os vídeos já no S3:
  - a duração pelo `ffprobe` direto na URL assinada, que lê só o cabeçalho e o
    índice;
  - o remux com faststart (`-c copy`, sem recodificar) é opcional: baixa e sobe
    cada arquivo, um por vez, por causa dos 100 GB de disco do VPS.

### 6.3 · API

- **`GET /me/aulas`** (`app/aulas_ao_vivo.py`):
  - cada aula troca `gravacaoUrl` por `gravacao`: `disponivel`,
    `duracaoSegundos`, `segundosAssistidos`, `assistidaEm`;
  - o resumo (`resumir_presenca`, `presenca_por_mes`) passa de "entrou" para
    "assistiu", com `aoVivo` e `gravacao` à parte;
  - uma leitura a mais: as linhas de progresso do aluno (~200).
- **`GET /me/aulas/{aula_id}/video`**:
  - devolve a URL assinada do S3 (validade de 4 h), a duração, os trechos e a
    última posição;
  - confere a presença como o `POST`;
  - é `GET` e funciona na visualização, então a coordenação vê o vídeo.
- **`POST /me/aulas/{aula_id}/progresso`** (§4.2):
  - a trava da visualização devolve 403, e o front nem tenta enviar
    (`emVisualizacao`, `web/src/dominio/visualizacao.ts`);
  - as rotas novas são `def`, e não `async def`, como manda o api/CLAUDE.md para
    I/O síncrono no PostgREST: rodam num conjunto de threads, e foi isso que o
    §9 mediu.
- **Capacidade `aluno.aulas`** (só SAS) nas duas rotas novas.
- **`armazenamento_s3.py`** ganha a URL assinada (`generate_presigned_url` do
  boto3). Ela herda a permissão de quem assina: a chave precisa de
  `s3:GetObject` (§7).
- **Coordenação e observador** (`app/coordenacao_sas.py`):
  - uma quarta marca por aula, `"g"` (pela gravação), ao lado de `"1"`, `"0"` e
    `"-"`;
  - `_presenca_por_aluno` lê `gravacao_em`;
  - `_presenca_do_programa`, a referência do observador, conta ao vivo e
    gravação;
  - como o observador lê pelas mesmas funções, ganha tudo junto.

### 6.4 · Front

- **A folha da aula** (`telas/Aluno/Aulas.tsx`, nos dois lugares):
  - o player no lugar do link: `<video controls playsinline preload="metadata">`,
    com velocidade até 2x;
  - se o link vencer no meio (`error`), pede um novo e volta à mesma posição.
- **O rastreio** num hook (`hooks/progressoDaGravacao.ts`), com a regra pura e
  testada sem DOM em `dominio/gravacaoAssistida.ts`: o trecho conta? como
  juntar? o que enviar?
- **Os estados do §5.2** na ficha do calendário e na folha. Hoje o check verde
  de quem entrou é o único verde da interface (47 §12.2). A marca da gravação
  precisa ser outra, e é decisão de desenho (Claude Design ou a skill
  `frontend-design`), não deste plano.
- **"Sua presença"**: o percentual combinado e "X ao vivo · Y pela gravação".
- **A fonte `aulasAoVivo`** de `web/src/dados/aluno/registro.ts` muda: regerar o
  docs/30, ou o `npm test` quebra.
- **Coordenação**:
  - a célula da grade de Aulas (cheia, vazada, hachurada, tracejada;
    47 §14.2) passa a separar ao vivo de gravação, e a dica diz "pela gravação
    em DD/MM";
  - a ficha mostra "ao vivo X · gravação Y";
  - `dominio/frequenciaSas.ts` soma `"1"` e `"g"`;
  - "gravação medida desde DD/MM" (§5.5).

### 6.5 · nginx

O CSP de `infra/vps/nginx.conf` ganha `media-src 'self'
https://<bucket>.s3.<região>.amazonaws.com`. O CSP já sumiu em silêncio uma
vez, porque um `add_header` dentro de um `location` anula os herdados do
`server` ([docs/15 §9.3](15-plano-hospedagem-vps.md)): conferir com `curl -I`
depois do deploy.

## 7 · Antes de escrever código (fase 0)

1. **O tamanho real dos vídeos** (`aws s3 ls --summarize --recursive` no
   prefixo `aulas/`). É ele que decide o custo (§8) e se a versão leve entra já
   na fase 1.
2. **A região do bucket.** O `.env.example` diz `us-east-1`. A URL assinada tem
   de sair na região do bucket.
3. **A chave da API tem `s3:GetObject`?** Até hoje ela só precisava gravar.
4. **O preço da banda na conta**, que é paga desde outubro: S3 direto ou
   CloudFront, e as franquias que valem para ela.
5. **Uma prova no navegador**: uma URL assinada de um vídeo real tocando, com
   seek, no Chrome do desktop e no do celular. O Safari do iPhone não dá para
   verificar daqui: o MCP `mobile` não enxerga aparelho sem o Xcode (CLAUDE.md).
6. **Retenção.** Nada no código expira os vídeos do bucket: vídeo de menor de
   idade guardado sem prazo. Proposta: até o fim do ano seguinte ao da aula.

## 8 · Custo

A banda de saída do S3 custa US$ 0,09 por GB no preço de tabela de `us-east-1`
(a conferir na conta, §7.4). A conta:

> GB por mês = alunos que assistem × gravações por semana × 4,3 × tamanho do vídeo

Ordem de grandeza, com 284 alunos e cinco gravações inteiras por semana, que é
a semana inteira de aulas do 2º semestre (em setembro, uma aula por dia útil,
fora os tira-dúvidas): o aluno que assiste a tudo pela gravação. Os tamanhos
são estimados, ainda não medidos:

| Tamanho do vídeo | 30% dos alunos assistem | Todos assistem |
|---|---|---|
| 0,5 GB (uma versão leve, 720p) | ~0,9 TB, ~US$ 80/mês | ~3,1 TB, ~US$ 275/mês |
| 1,5 GB (o 1080p de hoje, se for desse tamanho) | ~2,7 TB, ~US$ 250/mês | ~9,2 TB, ~US$ 825/mês |

O que pesa é o **tamanho do arquivo**. A aula é quase toda tela compartilhada e
comprime bem, então uma versão de 720p com taxa mais baixa é a primeira
alavanca. O CloudFront é a segunda: tem franquia mensal e servidores no Brasil.
O YouTube custa zero, e essa é a troca que a decisão do §3 aceita.

## 9 · O teste de carga (11/12/2026)

A dúvida era se o envio de progresso sobrecarregaria o servidor com muitos
alunos assistindo ao mesmo tempo.

**Como foi feito:**

- uma stack descartável com o código do `main` (e6e44ad), num projeto Docker
  próprio e sem nenhuma porta publicada;
- a API com o comando de produção (`UVICORN_WORKERS=1`, sem `--reload`), presa a
  1 núcleo, e o banco e o PostgREST dividindo outro, como no KVM 2;
- 450 alunos inventados, 273 aulas, ~90 mil linhas de presença, 209 gravações e
  ~41 mil linhas de progresso já existentes;
- **a rota na versão ingênua**, com cinco idas ao PostgREST por envio;
- o gerador dentro da rede, como o nginx em produção, com cada aluno enviando no
  seu ritmo, sem esperar a resposta anterior;
- uma sonda abrindo a aba Aulas (`GET /me/aulas`) a cada segundo, para medir o
  efeito sobre quem usa outra parte do site.

| Cenário | Envios/s | Resposta (mediana / 95%) | Erros | CPU da API | Aba Aulas ao mesmo tempo (mediana) |
|---|---|---|---|---|---|
| Sem carga | 0 | — | — | 1% | 24 ms |
| 142 alunos, a cada 30 s | 4,7 | 14 / 21 ms | 0 | 4% | 17 ms |
| **450 alunos, a cada 30 s** | **15** | **12 / 24 ms** | **0** | **8%** | 15 ms |
| 142 alunos, a cada 1 s | 142 | 6 / 15 ms | 0 | 38% | 8 ms |
| 100 envios/s | 100 | 6 / 18 ms | 0 | 27% | 8 ms |
| 200 envios/s pedidos | 156 chegaram | 238 ms / 17 s | 9 | picos de 104% | 95% abaixo de 6 s |

**O que se conclui:**

- **O teto fica entre 100 e ~150 envios por segundo.** Acima disso tudo fica
  lento, inclusive a aba Aulas de quem não está assistindo. Nessa faixa o
  gerador também saturou, então o número exato ali é incerto.
- **A necessidade é de 15 envios por segundo** (450 alunos a cada 30 s), de 7 a
  10 vezes abaixo do teto.
- Enviar a cada segundo também passou aqui (38% de um núcleo), mas chegaria
  perto do limite no VPS. Fica o envio a cada 30 s.

**O que o teste não cobriu:**

- **o processador do VPS**: o teste rodou num Apple M5, e o núcleo do VPS deve
  ser cerca de 2x mais lento (estimativa). A folga cairia para 3 a 5 vezes;
- o nginx e o HTTPS na frente da API;
- o resto do uso real ao mesmo tempo, como o chat e a cantina.

Os scripts (gerador, bateria, dados e rota-protótipo) ficaram fora do
repositório. Na fase 2, o teste se repete com a rota de verdade.

## 10 · Fases

| Fase | O que entrega | O que tem |
|---|---|---|
| **0 · Verificar** | As respostas do §7 | Sem código |
| **1 · Assistir no SAS** | O aluno assiste sem sair da folha da aula. Ainda não mede | `-movflags +faststart` e duração no pipeline, o script de uma vez, `GET …/video`, o player, o CSP |
| **2 · Medir** | O aluno vê quanto assistiu e o estado "pela gravação" | A migration, `POST …/progresso`, o rastreio no front, `GET /me/aulas` com a presença combinada, o aviso "só conta aqui" (§5.6), o teste de carga de novo |
| **3 · Coordenação e observador** | A coordenação separa ao vivo de gravação na grade, na lista e na ficha | A marca `"g"`, a view com `gravacao_em`, "medida desde", a correção à mão (§5.7) |
| **4 · Opcional** | Menos custo e menos Google | A versão leve (720p) ou HLS, o CloudFront, a página do Canvas apontando para o SAS, parar de publicar no YouTube (menos cópias de vídeo de menor fora da escola) |

**Como cada fase se prova:**

- `pytest` nas regras puras;
- `npm test`, `lint` e `typecheck`;
- o browser pelo MCP `chrome`, em 1440×900 e em 390×844;
- na fase 2, o teste de carga do §9 com a rota de verdade.

## 11 · Em aberto

1. **De onde vem o vídeo**: S3 (proposta) ou YouTube embutido (§3).
2. **O limiar**: 80% (proposta) ou outro, por causa da diferença com o ao vivo
   (§5.3).
3. **A gravação entra nas faixas de 50% e 70%** (proposta) ou fica como número
   à parte. Talvez seja pergunta para a Juliana ou para o gestor.
4. **Prazo**: sem prazo (proposta) ou X dias depois da publicação (§5.4).
5. **A página do Canvas** (§5.6).
6. **A correção à mão** pela coordenação (§5.7).
7. **Retenção** dos vídeos no bucket (§7.6).
8. **A versão leve** já na fase 1, se os vídeos forem grandes (§7.1, §8).
9. **Parar de publicar no YouTube** quando o SAS for o caminho (fase 4).
10. **Para 2027**: a carga de presença como rotina e o ano no banco, que não são
    deste plano, mas sem eles não há aula nova para assistir.

## 12 · O que foi feito (11/12/2026)

Fases 1 a 3 do §10, num branch só, porque a fase 1 sozinha punha o vídeo na
folha sem medir nada. Quando esta seção foi escrita, nada estava em produção:
o deploy está no §12.5, e o ajuste da folha no §12.6.

### 12.1 · Fase 0: o que se mediu antes

- **O bucket `sas-gravacoes-aula` fica em `us-east-1`**, como diz o
  `.env.example`. Ele tem 70 objetos, 21,3 GB, **0,30 GB por vídeo em média**: o
  1080p de hoje já é menor que a "versão leve" que o §8 supunha.
- **O custo cai.** Com 284 alunos e cinco gravações por semana, dá ~1,8 TB e
  ~US$ 165/mês se todos assistirem a tudo, e ~US$ 50/mês se forem 30%. A versão
  leve (fase 4) deixa de ser urgente.
- **Não conferido**: se a chave da API no VPS tem `s3:GetObject` (§7.3), o
  preço da banda na conta (§7.4) e a retenção (§7.6). O primeiro é passo do
  deploy (§12.4).

### 12.2 · O que entrou, e onde o feito difere do plano

- **Banco (0091)**:
  - `aula_gravacao.duracao_video_segundos`;
  - `progresso_gravacao_aula`, como o §6.1, sem `marcada_por`/`motivo`, porque
    a correção à mão ficou de fora;
  - a view `v_presenca_aula_ao_vivo_sas_por_aluno` ganha `gravacao_em`, um
    **objeto** `{aula_id: assistida_em}` e não um array, para a dica da
    coordenação dizer "pela gravação, em DD/MM".
  - O `.down.sql` devolve a view da 0089. O up → down → up foi testado.
- **Pipeline**:
  - `compositor.py` passa a compor com `-movflags +faststart`;
  - `medir_duracao` (ffprobe) roda depois do upload, e uma falha nele não
    derruba a publicação;
  - `scripts/medir_duracao_gravacoes.py` mede os vídeos que já estão no bucket.
    Ele é dry-run por padrão e só grava com `--aplicar`;
  - o remux com faststart dos vídeos antigos não foi feito, porque toca sem ele
    (§6.2).
- **API** (`app/aulas_ao_vivo.py`, `app/gravacao_assistida.py`, rotas em
  `routes/aulas_ao_vivo.py`):
  - `GET /me/aulas` troca `gravacaoUrl` (YouTube) por `situacao` e `gravacao`
    (ou nulo);
  - a contagem do mês passa a ser `{entrou, gravacao, assistiu, total}`;
  - `GET /me/aulas/{id}/video` devolve um link assinado SigV4 de 4 h;
  - `POST /me/aulas/{id}/progresso` responde 409 se a duração não foi medida e
    404 se a aula não é do aluno ou não tem gravação.
  - **Só conta o vídeo do S3**: o link do YouTube sumiu da área do aluno SAS
    (§5.6).
- **Coordenação e observador** (`app/coordenacao_sas.py`):
  - a marca `"g"`;
  - cada aluno leva `gravacoes` (índice da aula → data);
  - a resposta traz `gravacaoMedidaDesde`, o primeiro envio de progresso de
    qualquer aluno;
  - se a base ainda não tem a 0091, a leitura cai na view antiga em vez de
    quebrar.
- **Front, aluno** (`dominio/gravacaoAssistida.ts`,
  `hooks/progressoDaGravacao.ts`, `telas/Aluno/PlayerDaGravacao.tsx`):
  - **A marca** (a decisão de desenho que o §6.4 deixou aberta): o verde
    continua sendo "conta", e o glifo diz como, **check** para ao vivo e
    **play** para gravação. No ponto de 10 px do celular, a gravação é o
    **ponto cheio com o miolo furado**, o mesmo desenho da célula cheia com
    gravação na grade da coordenação. A primeira versão, um anel com miolo, lia
    como "não entrou" no aparelho e foi trocada.
  - Sem a duração medida, a gravação toca, mas a folha diz que ainda não conta
    e não mostra a regra do que conta.
  - A folha aberta acompanha a lista: quando a gravação cruza o limiar, a
    situação da folha muda junto com o calendário.
- **Front, coordenação**:
  - na grade, a célula com gravação ganha miolo: claro na célula cheia, na cor
    do dado na vazada;
  - a dica diz "pela gravação, em DD/MM", e as linhas dizem "· N pela gravação";
  - a linha "Gravação no SAS medida desde DD/MM";
  - em `dominio/frequenciaSas.ts`, `entrou` virou `assistiu`.
- **nginx**: `media-src 'self' https://sas-gravacoes-aula.s3.amazonaws.com`.

### 12.3 · Como foi verificado

- **Testes**:
  - `pytest`: 3865 passaram (34 pulados), com 24 testes novos em
    `test_gravacao_assistida.py` (união, balde, o ataque do envio a cada
    segundo, 1x/1,5x/2x sem perda, limiar, 404/409, validação, SigV4 offline)
    e 4 em `test_compositor_gravacao.py` (um deles com mp4 real e ffprobe);
  - `vitest`: 1256 passaram;
  - `typecheck` e `ruff` limpos; o `lint` sem aviso nos arquivos do branch.
- **Browser** (MCP `chrome`), numa stack descartável com dados inventados:
  - **A stack**: Postgres + PostgREST + a API do branch, com a 0091 aplicada.
    No lugar do S3, um servidor local com `Range` que ignora a assinatura; o
    `minio` não baixou nesta máquina.
  - **Aluno**:
    - o vídeo tocou a 2x;
    - os envios periódicos voltaram 200, e os trechos gravados batem com o que
      tocou;
    - ao cruzar 80%, `assistida_em` foi gravado e o calendário, a faixa ("1 ao
      vivo · 2 pela gravação", 60%) e a própria folha mudaram sem recarregar;
    - a aula sem duração e a sem gravação mostram o texto certo;
    - conferido em 1440×900, em 390×844 e no tema noite.
  - **Coordenação SAS**: a grade por dia e por semana, a dica com a data, a
    ficha ("1 de 1 aula · 1 pela gravação", a última aula assistida) e a linha
    "medida desde".
  - **Visualização** ("entrar como aluno"): o `GET …/video` responde 200, e o
    `POST …/progresso` responde 403 e não grava nada.
- **Não verificado**:
  - **Com som ligado.** O Chrome do MCP não tem saída de áudio, e o vídeo com
    áudio não avança nele. A prova foi com uma cópia sem faixa de áudio. A
    regra "mudo não conta" está coberta por teste, não pelo browser.
  - **S3 de verdade e Safari do iPhone.** O primeiro se provou no deploy
    (§12.5). O segundo depende do Xcode (§7.5).
  - **O teste de carga com a rota de verdade** (§9). A rota faz as mesmas
    cinco idas ao PostgREST por envio da versão medida (presença, aula,
    gravação do curso, progresso, upsert), e o balde é conta sobre a linha
    lida, sem ida a mais.
  - **O observador**, só por teste. A tela é a mesma da coordenação.

### 12.4 · Para subir (feito em 14/12, §12.5)

1. **Conferir, em produção e só lendo**, que nenhuma gravação publicada ficou
   sem chave no S3. Uma assim perderia o link que o aluno tinha:
   `status in ('publicado','publicado_sem_confirmacao') and youtube_video_id is
   not null and s3_chave_composto is null` precisa dar zero.
2. `./infra/vps/deploy.sh --migrar`, por causa da 0091.
3. No VPS, `scripts/medir_duracao_gravacoes.py` primeiro sem flag (dry-run) e
   depois com `--aplicar`. Antes disso, nenhuma gravação conta.
4. Um link de `/me/aulas/{id}/video` aberto com `curl -I`. Um 200 prova o
   `s3:GetObject` da chave; um 403 pede a permissão na política do IAM.
5. `curl -I https://portalsas.online` e conferir o `media-src` no CSP (§6.5).
6. A "medida desde" da coordenação passa a ser o dia do deploy. O que foi visto
   no YouTube antes disso não aparece, e a linha diz isso.

### 12.5 · O deploy (14/12/2026)

O deploy foi feito de um clone limpo no merge do #155 (`8779b14`), com
`deploy.sh --migrar`. O rsync conferido em dry-run tinha exatamente os 11
arquivos novos e os 30 alterados do git, sem nada a apagar.

1. **Gravação sem chave no S3**: nenhuma. Das 68 gravações publicadas, todas
   têm `s3_chave_composto`, e ninguém perdeu o link.
2. **A 0091 foi aplicada**, e o PostgREST foi reiniciado pelo script. O smoke
   test passou inteiro, e os logs da API não têm erro.
3. **A duração**: `medir_duracao_gravacoes.py` mediu as 68 gravações no
   ensaio e gravou com `--aplicar`. Vão de 51 a 175 min, com média de 93.
4. **O `s3:GetObject` da chave está provado** pelo próprio passo 3: o
   `ffprobe` leu cada vídeo pelo link assinado. O CSP tem
   `media-src 'self' https://sas-gravacoes-aula.s3.amazonaws.com`.
5. **As rotas** `GET /me/aulas/{id}/video` e `POST …/progresso` dão 401 sem
   token. Uma rota inventada no mesmo caminho dá 404. O front tem "pela
   gravação" no pedaço do aluno (`AppAluno-*.js`) e no da coordenação SAS
   (`RailSas-*.js`).
6. **Progresso**: zero linhas no deploy. A "medida desde" da coordenação será
   o primeiro envio de verdade.

**O que o deploy não provou**: o fluxo com um aluno logado em produção (não há
conta de teste, e não se grava dado de aluno para testar), o som ligado e o
Safari do iPhone. Os três se provam com o primeiro uso real. O primeiro
`progresso_gravacao_aula` com `assistida_em` em produção fecha a prova.

### 12.6 · A folha sem frase de meta (PR #157, 14/12/2026)

Pedido do usuário no mesmo dia, vendo a folha pela visualização (§1). Saíram:

- **No topo**, "Assistindo à gravação aqui, a aula conta na sua presença.";
- **embaixo do player**, "Assistindo 72 min dos 90 min (80%), a aula conta na sua
  presença.", que aparecia antes do primeiro minuto. Até 1 min a linha fica vazia,
  e o elemento continua na página porque é a região `aria-live`. Depois disso
  aparece "Você viu X min de Y min. Faltam Z min…";
- **na visualização**, "Na visualização da coordenação, o que você assistir aqui não
  conta para o aluno." A coordenação vê a mesma nota de regra que o aluno, e a faixa
  de cima já diz "só leitura". A trava do §6.3 não mudou: o progresso continua sem
  ser enviado.

Ficaram a barra com a marca do limiar, a nota de regra do rodapé e as frases de quando
a aula já conta e de quando a gravação ainda não é medida.

**O deploy** foi de um clone limpo no merge `08566a7`, sem `--migrar`, porque não há
migration. O rsync em dry-run tinha exatamente os 10 arquivos alterados do git, sem
nada novo nem a apagar. Os portões e o smoke test passaram, o script disse "schema em
dia", e os logs da API não têm erro. O `AppAluno-*.js` servido não tem mais
"Assistindo", "(80%)" nem "Na visualização da coordenação", e tem o que ficou.

**Não verificado**: a folha no browser depois do ajuste. A stack descartável já tinha
sido desmontada, e a prova foi o pacote servido e os testes (`vitest` com os casos de
0 s, 59 s e 60 s).
