# 19 — Roadmap · o que foi feito, o que falta, o que vem

> **Este é o documento de estado.** Os outros (`10`, `11`–`13`, `18`, `23`)
> contam *por que* e *como*; este diz só *onde estamos*. Quando divergirem,
> corrija aqui primeiro — é o que se lê antes de qualquer sprint.
>
> Atualizado em **09/09/2026**. O deploy de 24/08 juntou o redesenho do
> casco, a SPRINT FOTO e o acervo histórico do banco de questões — ver §9.8
> de [23-banco-questoes-historico.md](23-banco-questoes-historico.md) pra
> como isso quase saiu errado (checkout desatualizado, importador sem
> acesso aos JSONs dentro do container). Em 29/08 entraram os Sprints 6 e 7
> e o polimento avulso, vindos do brainstorming daquela manhã:
> [24-jornada-do-aluno.md](24-jornada-do-aluno.md) (aluno) e
> [25-leitura-da-coordenacao.md](25-leitura-da-coordenacao.md) (coordenação).
> Em **30/08** a área do aluno saiu do papel: o front inteiro foi escrito.
> ⚠️ **Para o estado dela, leia [30-estado-da-implementacao.md](30-estado-da-implementacao.md)**
> — as tabelas de lá são GERADAS do código (`web/src/dados/aluno/registro.ts`)
> e `npm test` falha se envelhecerem. Este documento resume; aquele não mente.
> Ainda em **30/08**, a publicação automática de aulas saiu de "escrito, não
> em produção" para a §1, depois de conferida no VPS (crontab instalado,
> `AWS_*`/`YOUTUBE_*` preenchidos, migrations `0034`–`0036` aplicadas, 7 aulas
> no canal). Com isso a antiga **§1.5 deixou de existir**.
>
> Em **05/09** entraram a cantina ([38](38-plano-cantina.md)), o
> promover/rebaixar pela tela e a **refatoração de design da coordenação**
> ([39](39-plano-refatoracao-design.md), fases 0 a 5); em **07/09**, a retirada
> presencial ([40 §1 a §11](40-plano-retirada-presencial.md)) e a coordenação e
> a cantina no celular ([21 §13](21-plano-mobile.md)). ⚠️ **Tudo isso está em
> produção** — este parágrafo dizia "ainda sem deploy" até 09/09, e a correção
> veio de um print da tela, não de um documento. Os blocos estão no fim da §3.
>
> ⚠️ O que **não** está em produção é a fase 2 da cantina
> ([40 §12](40-plano-retirada-presencial.md)), planejada em 09/09 e sem uma
> linha de código.
>
> Em **15/09** começou a captação externa
> ([41](41-plano-captacao-externa.md)) — hoje em produção, com 10 provas e
> busca nos dois sentidos (nome → conquistas e, desde 07/10, conquista →
> nomes; ver o bloco no fim da §3).
>
> Em **05/11** foi planejada a entrada de 1º e 2º ano ([44](44-plano-turmas-1o-2o-ano.md)):
> decisões de produto fechadas e etapa 1 em branch, sem nada em produção.

---

## 1 · Em produção hoje (`portalsas.online`)

Tudo abaixo está no `main` e no ar. Migrations aplicadas: **0001 → 0036**
(a `0037` e a `0038` existem, aplicadas só no banco local — ver a Sprint 5 em
[§3](#3--próximos-ciclos--proposta)).
Testes: **279** no backend, **233** no front. Banco de questões: **2.693**.

### Sprint 1 · Bloco A — o simulado nasce no SAS *(17–20/08)*

| Parte | O quê | Estado |
|---|---|---|
| P1 | Agendamento: simulado criado no SAS, Assignment no Canvas, `evento_agenda` | ✅ |
| P2 | Motor de lembretes + e-mail (SES), coordenador como 1º destinatário | ✅ |
| P3 | Lembrete de aluno — um e-mail por dia, na véspera | ✅ (etapas 1–12; ver [13](13-plano-p3-lembrete-aluno.md)) |
| P4 | Professores, requerimentos e cobrança por e-mail | ⏳ **não começou** |
| P5 | WhatsApp (Z-API) | ⏳ **não começou** — decisão em aberto, ver [§4](#4--decisões-em-aberto) |

### Sprint 2 · Critérios, Canvas sob controle, auditoria, identidade *(21–22/08)*

Origem: conversa com a coordenação em 21/08. Plano e decisões em [18](18-plano-sprint-2.md).

| Parte | O quê | Estado |
|---|---|---|
| P1 | Regra de corte vira dado, avaliada no servidor; Tio Leo · ITA F1/F2 · IME F1/F2 com artigo do edital; dois blocos + desempate | ✅ |
| P2 | Nada sobe ao Canvas sem o coordenador escolher; `divergente`; nota com `pontuacao_canvas` + `pontuacao_sas` | ✅ verificado contra o Canvas real |
| P3 | Auditoria por canal, só criações e alterações; tela `/auditoria` | ✅ |
| P4 | Login pelo Canvas (OAuth2), painel de administrador, logo do Ari, botão Sair; id do Canvas resolvido pelo e-mail | ✅ (SSO verificado como aluno; como coordenador fecha quando o Leo entrar) |

### Sprint Banco de questões · o acervo ITA·IME vira aba *(22–23/08)*

Furou a fila junto do mobile, por decisão direta. Plano e achados em
[22](22-plano-banco-questoes.md). PR #16, deploy em 23/08.

| Parte | O quê | Estado |
|---|---|---|
| P1 | O dado entra no SAS — `questao_vestibular` e a taxonomia dos editais (`0028`) | ✅ 934 questões, 65 tópicos, 351 assuntos |
| P2 | API: listagem filtrada e paginada, recorrência agregada no servidor | ✅ 13 rotas |
| P3 | A aba `/banco`, nos dois cascos | ✅ verificada a 390 e 360px |
| P4 | Estatísticas sem Chart.js | ✅ |
| P5 | Listas: montar, reordenar, exportar PDF e Word (`0029`) | ✅ |
| P6 | Estudo do aluno: resolvida, anotação, mensagem | ✅ |

**O Postgres é a fonte da verdade** ([22 §13](22-plano-banco-questoes.md)): os
934 JSONs não são versionados, e `scripts/exportar_banco_questoes.py` é a saída
— conferida em produção com zero divergência.

### Sprint Acervo histórico do banco de questões *(23–24/08)*

ITA 2008–2018 + IME 1996–2019 (lotes A+B; C+D — pré-2008/1996, majoritariamente
escaneados — ficaram de fora por decisão de escopo). Plano, achados e a
novela do deploy em [23-banco-questoes-historico.md](23-banco-questoes-historico.md).

| Parte | O quê | Estado |
|---|---|---|
| Extração + classificação + resolução (1ª passada) | 1444 questões, todas | ✅ |
| Correção com imagem (2ª passada) | 482 questões citando figura — 263 via OpenAI, 204 via Claude | ✅ 467/482 (15 pendentes, sem recorte baixado ainda) |
| Import em produção | `questao_vestibular`, migration `0031` | ✅ 24/08 — 2378 questões no total |

**O Postgres de produção passa a ter 2378 questões** (934 + 1444). Lotes C/D
(257 PDFs escaneados) seguem fora — [23-banco-questoes-historico.md §6](23-banco-questoes-historico.md#6--coisas-descobertas-que-mudam-a-forma-de-abordar-cd-no-futuro).

### Sprint Fase 1 do IME · 2007–2016 — o banco cresce 360 *(29/08)*

A prova objetiva do IME estava no repositório desde 22/08 e nunca foi
processada: [23 §3.1](23-banco-questoes-historico.md) a registrou como
"trabalho não começado, não uma lacuna medida". São doze cadernos, um por
biênio, **dez com texto nativo e gabarito oficial ao lado**. Plano, achados e
o que mudou no pipeline em [23 §23](23-banco-questoes-historico.md).

| Etapa | Estado |
|---|---|
| Recorte de imagem do IME (quebrado desde [23 §21.4](23-banco-questoes-historico.md)) | ✅ localiza por palavra; 1996 vai de 0 para 10/10, zero regressão nos biênios em produção |
| `processar_ime_objetiva` — 40 questões, três matérias num PDF, alternativas | ✅ conferida contra `ime_2018_fase1`: **40/40** em matéria, gabarito e letras |
| Gabarito do IME (quatro geometrias, uma delas rotacionada 90°) | ✅ duas leituras por coordenada que precisam concordar; zero divergência contra as 25 respostas já em produção |
| Extração e classificação por tópico do edital | ✅ 280 questões, 384 ligações, sem custo de API |
| **Conferência das 280 letras contra os PDFs renderizados** | ✅ achou 2 erros reais (2016 q25 e q27) — [23 §23.7](23-banco-questoes-historico.md) |
| Gabarito conferido vira trava versionada | ✅ `config/_gabaritos_ime_objetiva.json`; o extrator recusa o ano que divergir |
| Import em produção (1ª rodada) | ✅ 29/08 — 2.383 → **2.693**, 280/280 batendo com o gabarito conferido |
| 2009 e 2011: gabarito oficial achado em `Resultados/` | ✅ [23 §24](23-banco-questoes-historico.md) — conferido por parser, leitura à vista e pelas resoluções do Farias Brito |
| `_texto_poppler` — a prova de 2011 partia o próprio marcador | ✅ recurso opcional; sem o binário o ano é pulado, não quebra |
| Import local (2ª rodada) | ✅ **2.773**, 360/360 batendo com o gabarito oficial |
| Recorte de 2009 saía picado (folha A3 girada, 2-up) | ✅ [23 §25](23-banco-questoes-historico.md) — 24 recortes de <200px; agora 360/360 saudáveis, com guarda no extrator |

**Nove anos entraram** (2007–2009, 2011–2016), todos com gabarito definitivo da
banca. 2009 e 2011 quase ficaram de fora: o gabarito da objetiva não está em
`Provas_Anteriores/`, e sim em `Resultados/`, outra árvore do mesmo site do IME —
achado só depois de uma varredura em seis frentes ([23 §24](23-banco-questoes-historico.md)).
Ficam de fora 2010 e 2017, cadernos escaneados. Onze questões anuladas pela banca
entram sem letra.

**Deploy em 29/08.** Produção foi de 2.383 para **2.693 questões** — as 280 da
primeira rodada mais as 30 do IME 1996 do [§22](23-banco-questoes-historico.md),
que estavam represadas. **As 80 de 2009 e 2011 ainda não subiram**: o local está
em 2.773. Conferido por `psql` direto contra o gabarito versionado:
**280/280**. A `ESPERADO` do importador, parada nos 934 desde 22/08, foi
atualizada — toda importação desde 23/08 terminava com um alarme que ninguém
podia levar a sério ([23 §23.9](23-banco-questoes-historico.md)).

### Sprint Resolução legível · fórmula deixa de sair em código *(01/09)*

As 1.500 resoluções escritas do acervo iam para a tela como string: o cartão
fazia `<p>{md}</p>` e o aluno lia `$q=N\dfrac{\Delta\Phi}{R}$`. Estava
registrado como dívida em [22 §8, risco 5](22-plano-banco-questoes.md) — não era
esquecimento, era decisão adiada.

| Etapa | Estado |
|---|---|
| Medição antes de escrever: KaTeX contra as 13.881 fórmulas do acervo | ✅ 58 falhas em 33 questões — 0,4% |
| `dominio/markdown.ts` — analisador leve, fórmula extraída ANTES do Markdown | ✅ 9 testes; sem `react-markdown` (~40 pacotes para uma gramática que o corpus não usa) |
| `componentes/ui/Markdown.tsx` — KaTeX com macros de notação brasileira | ✅ `\sen`, `\tg`, `\arcsen`, `\Arg`, `\Ω`: sozinhas derrubam 24 das 58 falhas |
| Aplicado nos três cartões, no enunciado sem imagem e no chat do Tio Léo | ✅ o `Markdown` do chat virou o compartilhado; 4 avisos de lint a menos |
| **Bug de dados achado no caminho**: escape de JSON comeu a barra do LaTeX | ✅ migration `0039` — 20 questões, ITA 2008 F1 e IME 2013 F2 Mat |
| Guarda no importador para não voltar na próxima importação | ✅ `_resolucao_saneada`, 10 testes; a ordem (repor a barra ANTES de limpar C0) é o que o teste trava |
| Erro de LaTeX do próprio gerador, que só o renderizador revelou | ✅ migration `0040` — 16 fórmulas em 11 questões, todas trocas tipográficas |
| **Painel de fórmula deixa de depender de quem digitou** | ✅ `\dfrac`, somatório, integral e matriz viram bloco; `\tfrac` não |
| CSP de produção: KaTeX escreve 43 `style=""` por fórmula | ✅ `style-src-attr 'unsafe-inline'` — `<style>` e `<link>` seguem só de `'self'` |
| KaTeX em chunk próprio, para não rebaixar junto com o app a cada deploy | ✅ +77 kB gzip isolados; o app seguiu em 197 kB |

**As 13.882 fórmulas do acervo renderizam. Zero falhas, zero questões
afetadas** — eram 58 em 33. A rede de segurança (`throwOnError: false`, fórmula
inválida em vermelho legível em vez de cartão derrubado) continua lá, e agora
não tem o que pegar.

A última parte é a que muda mais a leitura e não estava no plano: **metade do
acervo escrevia a conta em `$$` e ganhava painel destacado; a outra metade
escrevia a MESMA conta entre `$` e ela sumia no meio da prosa.** Não é diferença
de conteúdo, é de quem digitou — e o aluno pagava, porque o passo da conta
ficava indistinguível da frase que o explica. A regra agora lê a intenção no
comando: `\dfrac` pede tamanho de display e promove; `\tfrac` pede tamanho de
linha e nunca promove; operador grande e matriz não cabem em linha nenhuma.
Promove 844 de 12.690 fórmulas de linha (6,7%) e dá painel a 402 resoluções sem
que ninguém reescreva nada.

A corrupção merece registro porque o modo de falha se repete: `resolucao_md`
volta do LLM dentro de string JSON, e `\text` sem barra escapada vira TAB
porque **é isso que a especificação do JSON manda**. Ficou meses invisível
justamente porque o texto ia cru para a tela — ninguém lê LaTeX cru, então
ninguém distinguia uma barra a menos do resto da notação. Só apareceu ao
renderizar.

### Sprint Aba Estudar · três campos, em dado real *(02/09)*

Implementação do desenho entregue pelo Claude Design (`sas-rea-do-aluno/`).
⚠️ **Estado: ESCRITA, fora de produção** — verificada no browser local a
390x844 nos dois temas, migrations `0041`/`0042` com `up`/`down`/`up` limpos.
Falta o deploy.

A aba Estudar deixa de ser duas metades e passa a ser **três campos**: Banco,
Estatísticas e Meu progresso. A decisão que destravou o sprint foi de desenho:
**Estatísticas passou a falar só do mundo** — recorrência por tópico do edital,
sem nenhuma métrica de acerto do aluno. Com isso a tela deixou de depender do
Sprint 6 (classificar as 1.031 questões de simulado) para existir.

| Parte | O quê | Estado |
|---|---|---|
| B1 | `questoesPorAno` em `/banco/estatisticas` — o denominador de "% da prova" | ✅ 10 testes |
| B2 | `fase` como parâmetro da mesma rota, ao lado de `vestibular` | ✅ |
| B3 | `colecao=recentes\|arquivo` em `/banco/questoes`, traduzida para `extraido_por` | ✅ 8 testes |
| B4 | `GET /banco/progresso` — agregado, com `get_current_aluno` | ✅ 12 testes |
| M1 | `0041` — `extraido_por` NOT NULL DEFAULT 'pipeline' | ✅ |
| M2 | `0042` — `alternativa_escolhida` + `acertou` em `questao_estudo_aluno` | ✅ 12 testes |
| F1 | Cartão em modo página: tarja fixa, "Ampliar" e a folha que explica | ✅ |
| F2 | Estudar → três campos | ✅ |
| F3 | Estatísticas: ranking, decompor, mapa do edital, ficha do assunto | ✅ |
| F4 | Meu progresso: vazio primeiro, depois matéria / assunto / ano | ✅ |
| — | "O que mais cai" (`EstudarAssuntos.tsx`) **apagada** | ✅ rodava em mock |

**Quatro fontes saíram do mock**: `estatisticasDoBanco` (era "ligada no papel,
sem tela"), `progressoDoBanco` (nova), `respostaNoTreino` (a resposta do treino
morria no `useState`) e a matéria de um código de tópico no Treino, que passou
a sair da taxonomia real em vez de um catálogo de cinco assuntos. O inventário
gerado ([30](30-estado-da-implementacao.md)) foi de 20 para 22 fontes ligadas.

**O que o dado real ensinou, e que o protótipo não podia saber:**

- O acervo do IME **pula 1997, 2000, 2001 e 2003**. A linha do gráfico se parte
  nesses anos em vez de interpolar, e a média móvel é de ANOS e não de posições
  no array — uma janela de três posições sobre [1996, 1998, 1999] mediria
  quatro anos e chamaria isso de "média de três".
- Em Matemática e Física a **maioria dos blocos do edital tem um tópico só**,
  com o mesmo nome. O mapa do edital suprime o cabeçalho redundante e funde os
  blocos de um item numa grade única — com a grade de três colunas fixas do
  desenho, o mapa ficava com duas colunas vazias por linha.
- `--alu-topo-altura` virou token: a tarja do modo página gruda abaixo da barra
  de topo, e com um `62px` cravado ela sumiria atrás dela num aparelho com
  notch, onde `safe-area-inset-top` chega a 47px.

**Fora do escopo, declarado:** a ponderação por recência de
[24 §4](24-jornada-do-aluno.md) (decisão de 02/09 — o ranking usa incidência
bruta), e `acertoPorAssunto`, que segue dependendo do Sprint 6.

### Sprint Redesenho do casco *(23/08)*

Rail de ícones no lugar da topbar de 7 abas, migalhas, faixa de filtros
horizontal, Ciclos+Simulados fundidos em `/provas`. Plano em
[23-plano-redesenho-casco.md](23-plano-redesenho-casco.md).

| Parte | O quê | Estado |
|---|---|---|
| P1 | Tokens — paleta do canvas, cinza azulado, âmbar separado em traço e texto | ✅ |
| P2 | Casco — rail, topbar com migalhas, barra inferior no celular | ✅ |
| P3 | Telas — `BarraFiltros`, `/provas`, abas de Administração | ✅ |
| P4 | Polimento tela a tela, com o browser aberto | ⏳ **não feito** — foi pro ar sem essa checagem |

> ⚠️ **Foi pro ar com um blocker conhecido não resolvido**: o sino da topbar
> aponta para `/painel#alertas`, e esse id não existe em `Painel.tsx` —
> confirmado ainda ausente em 24/08, na hora do deploy. Clicar no sino não dá
> erro, só não rola pra lugar nenhum. Documentado aqui antes desse deploy
> como "bloqueia o deploy" ([23-plano-redesenho-casco.md §8](23-plano-redesenho-casco.md#8--o-que-falta--p4)
> · item 3) e foi pro ar assim mesmo — decisão de escopo do usuário
> ("tudo que está na árvore hoje"), não descuido. Conserto pequeno: um
> `id="alertas"` em algum bloco de `Painel.tsx`.

### Sprint Foto de perfil *(23–24/08)*

"O rosto no cadastro" — pedir a foto no primeiro acesso, guardar no banco
(`foto_perfil`, migration `0032`), servir por rota autenticada da própria
API. Documentado em `docs/sprints.html · SPRINT FOTO` (sem doc próprio em
`docs/` ainda).

| Parte | O quê | Estado |
|---|---|---|
| P1 | Onde a foto mora — coluna `foto_perfil` em `aluno` e `usuario_coordenacao` | ✅ |
| P2 | Pedido no primeiro acesso, recorte por `<canvas>` | ✅ |
| P3 | Pedido reaparece pra quem já tinha conta e não tem foto | ✅ |
| P4 | Onde o rosto aparece — casco do aluno, topbar, `/alunos`, ficha, `/auditoria` | ✅ |
| P5 | Consentimento (andaime técnico), troca, remoção auditada | ✅ |

### Sprint Aulas · publicação automática no YouTube *(27–29/08)*

Substitui o processo manual em que um auxiliar de coordenação gravava a
própria tela durante a aula e subia o vídeo depois. Roda em
`api/app/gravacoes_aula/`, disparado pelo cron do VPS como o resto
(`/gravacoes-aula/verificar` e `/gravacoes-aula/processar`, de hora em hora).

| Etapa | Estado |
|---|---|
| Detectar aula nova com gravação no Canvas | ✅ testado contra o Canvas real |
| Baixar do BigBlueButton | ✅ aula real de 97 min, ~480 MB |
| Compor com o template da marca | ✅ ffmpeg, câmera + tela sobre o PNG |
| Guardar no S3 | ✅ bucket privado dedicado |
| Publicar no YouTube como *não listado* | ✅ 7 aulas no canal |
| Publicar a página da aula no Canvas, dentro do módulo da matéria | ✅ 7 páginas, `0035` e `0036` |
| Acompanhamento em `/integracoes/aulas` | ✅ |

**O achado que viabilizou tudo:** a documentação oficial e as ferramentas de
terceiros (`bbb-dl`) dizem que o plano de BigBlueButton do colégio não permite
baixar arquivo de vídeo. É meia-verdade — a página de replay é mesmo só um
player HTML5, mas **existem os arquivos brutos** por trás dela:
`{replay}/video/webcams.mp4` (câmera + áudio) e
`{replay}/deskshare/deskshare.mp4` (tela compartilhada, só se a aula usou).
A busca anterior falhava por procurar `.webm`, a convenção antiga do BBB.

**Retenção de ~7 dias**, medida cruzando idade da aula com presença de
gravação em três matérias: aula com ≤7 dias tem gravação, com ≥8 não tem.
É a janela em que o pipeline precisa rodar — daí o cron de hora em hora e
não diário.

**Decisões de LGPD** (são menores de idade na câmera e no chat):
- Vídeo publicado como **não listado**: o aluno abre pelo link sem precisar de
  conta Google, e a aula não aparece em busca, no canal nem em recomendações.
  *Privado* não serviria — o link não funciona para quem não foi convidado
  individualmente por e-mail, nem quando o vídeo é incorporado no Canvas.
- **Bucket S3 dedicado e privado** (`sas-gravacoes-aula`), com as quatro
  proteções de Block Public Access ligadas e criptografia padrão. Os buckets
  que já existiam na conta são todos públicos — reaproveitar um deles deixaria
  vídeo de aluno a uma edição de política de exposição.
- O token do YouTube tem só `youtube.upload` + `youtube.readonly`: **não pode
  apagar vídeo**. Pedido de eliminação por um responsável exige um humano no
  YouTube Studio. É o padrão mais seguro, mas a coordenação precisa saber.

**No ar desde 29/08, rodando sozinho.** As chaves `AWS_*`,
`S3_BUCKET_GRAVACOES` e `YOUTUBE_*` estão no `infra/vps/.env` do VPS e o
`crontab-sas` foi instalado com os dois jobs (`verificar` aos 20 de cada hora,
`processar` aos 25). Migrations `0034`–`0036` aplicadas em produção. Estado do
banco em 30/08: **4 cursos monitorados** (`581` Preparatório, `691` Matemática,
`692` Física, `693` Química), **7 aulas publicadas** no YouTube — todas as 7
com página criada no Canvas — e 7 em `aguardando_gravacao`, esperando o BBB
disponibilizar o arquivo. A imagem da API passou a incluir `ffmpeg` (~250 MB) —
o build de produção ficou maior.

**A pontinha virou problema e foi fechada (30/09, migration `0067`, no `main`,
ainda não em produção).** Muitas aulas acabavam publicadas e *fora de módulo*,
e por três caminhos: Matemática (`691`) não tinha módulo padrão, então toda
aula cujo assunto não casava ficava solta; um assunto presente em dois módulos
também ficava solto; e toda aula embutida numa página que **o professor** já
tinha criado nunca teve o módulo registrado, então a tela a mostrava como
"fora de módulo" mesmo quando ela estava pendurada. Como `publicado` é
terminal, nenhuma delas era revista.

Agora a ordem é **assunto → `canvas_modulo_id` → módulo genérico**. O genérico
se chama **"Outras aulas gravadas"**, é **publicado** (o aluno acha a aula) e
existe um por curso. O código o cria na primeira vez que faz falta, ou adota um
que alguém tenha criado à mão com esse nome, e grava o id em
`curso_monitorado_gravacao.canvas_modulo_generico_id`. A coordenação arrasta
dali para a trilha certa, e a dica do selo em `/integracoes/aulas` diz por que
a aula caiu ali. O padrão de 29/08 (`692`, `693` e `581`) continua valendo
antes do genérico: as conferências de Física e Química não têm assunto, e
trocar o padrão mandaria as duas matérias inteiras para o genérico. A varredura
ganhou uma segunda fase (`_rependurar`), que repassa até 20 aulas publicadas e
fora de módulo por rodada, começando pela mais nova. Quando a página já está
num módulo, ela só anota qual.

### Blocos B, C, D do [docs/10](10-problemas-e-visao.md) — o que já caiu no caminho

| Item | Estado | Onde |
|---|---|---|
| B.2 Write-back de notas no Canvas | ✅ refeito na Sprint 2 (com escolha do coordenador) | [18 §2.4](18-plano-sprint-2.md#24-nota-sempre-o-canvas--alterações-do-sas) |
| C.1 Componente único de filtro | ✅ | `BarraFiltros.tsx` — era `PainelFiltros.tsx` (lateral) até o redesenho de [23](23-plano-redesenho-casco.md) |
| C.4 Ordenação por cabeçalho | ✅ | `TabelaOrdenavel.tsx` |

---

## 2 · Pendências da Sprint 2 — *o que sobrou, sem código*

| | O quê | Quem |
|---|---|---|
| 1 | **Régua com o Leo** — ele olhar o Ciclo 4 · ITA · 2026 sob "Tio Leo" (316 de 407 cortados; os ~50 que passam na média com uma matéria < 4 **não** são cortados, por decisão dele) e confirmar | Yan → Leo |
| 2 | **SSO como coordenador** — fecha sozinho no primeiro "Entrar com o Canvas" do Leo; a conta dele em produção já está ligada ao Canvas `289`. Conferir em `/auditoria` (filtro "Entradas no sistema") | automático |
| 3 | **Limpar os escopos da Developer Key** — ficou com 582; o SAS usa um (`Usuários → Mostrar detalhes do usuário`). Funciona como está; é poder demais | Yan, 2 min |

---

## 3 · Próximos ciclos — proposta

Três sprints, **uma frente por sprint**. "Escolher, não empilhar" ([10 §2.10](10-problemas-e-visao.md#210-sprint-1--escopo-e-divisão-17082026)).

> ⚠️ **Furou a fila em 22/08:** mobile virou prioridade por decisão direta,
> antes de qualquer uma das frentes abaixo. Plano em
> [20-mobile.md](20-mobile.md) (decisão de rota e auditoria) e
> [21-plano-mobile.md](21-plano-mobile.md) (execução). Não renumerei o Sprint 3
> abaixo porque a ordem dele entre si não mudou, só a posição na fila — quando
> mobile for pro ar, esta nota sai e o trabalho entra na
> [§1](#1--em-produção-hoje-portalsasonline).
>
> **Estado do mobile:**
>
> | Parte | O quê | Estado |
> |---|---|---|
> | P1 | Fundação — toque, `100dvh`, peso do selo | ✅ 22/08 |
> | P2 | Login | ✅ 22/08 |
> | P3 | Área do aluno | ✅ 22/08 |
> | **P5** | **Coordenação — casco, tabelas e alvos de toque** | **✅ 07/09** |
> | **—** | **Cantina — casco próprio, calendário e "Ler código"** | **✅ 07/09** (não existia no plano original) |
> | P4 | PWA instalável | 🟡 na `main` (PR #128), fora de produção, junto com o push ([45 §4](45-plano-notificacao-push.md)) |
> | §6 | A trava automatizada de transbordo em `portoes_locais` | ⬜ |
>
> A P5 estava marcada como "a primeira a cair" e foi feita inteira, com a
> pergunta da §5.3 respondida como **trabalhar de verdade** (não só consultar):
> a tabela de 9 a 14 colunas vira cartão no celular. Os seis aprendizados que
> saíram disso — inclusive dois que valem para qualquer tela nova — estão em
> [21 §13](21-plano-mobile.md#13--estado-em-07092026--p5-feita-e-a-cantina-junto).

### Sprint 3 · Fechar o Bloco A — *4 partes*

O que a coordenação mais pediu (cobrar professor sem ser na mão) e que já tem infra pronta (motor, agenda, e-mail).

| Parte | O quê | Tamanho | Depende de |
|---|---|---|---|
| P1 | **Requerimento de questões** — tabela `requerimento` + máquina de estados ([10 §2.4](10-problemas-e-visao.md#24-aplicação-1--requerimento-de-questões-aos-professores)); professor entra na fila ao criar o simulado, sai ao entregar | G | decisão do WhatsApp |
| P2 | **Cobrança por e-mail** — o motor existente dispara pros professores (era a P4 da Sprint 1) | M | P1 |
| P3 | **Ausência ≠ zero (B.1)** — o 🔴 confirmado do docs/10: falta contando como zero deturpa toda média, e o corte da Sprint 2 depende de média certa | M | — |
| P4 | **WhatsApp (Z-API)** — era a P5 da Sprint 1 | G | decisão do WhatsApp |

**Pré-voo:** a decisão do WhatsApp ([§4](#4--decisões-em-aberto)). Sem ela, P1 se desenha errado.

### Sprint 4 · Dado e leitura — *4 partes*

> **Estado: EM PRODUÇÃO** *(03/09)*. Plano, medição contra produção e decisões
> em [32-plano-sprint-4.md](32-plano-sprint-4.md); o estado parte a parte está
> no §5.1 de lá. Subiu com a `0043`, o backfill (**123 notas** marcadas
> `todas_em_branco`) e `recalcular_metricas` sobre 255 simulados. Verificado:
> 2.756 zeros − 123 = 2.633 ainda na conta, e **zero** provas marcadas — o
> Problema B segue desligado, esperando o aval prova a prova.
>
> ⚠️ **O mecanismo do Problema B mudou em 04/09, depois do deploy.** A `0043`
> criou `simulado.nota_confiavel`, que tirava a prova inteira do agregado. Medir
> mostrou que excluir era **pior**: aquelas provas eram genuinamente difíceis
> (média de 2,7 a 4,4 entre quem as fez), e removê-las *inflava* a média do
> ciclo — 6,18 contra os 5,51 corretos no Ciclo 4 · ITA. A regra em vigor é
> `simulado.zero_e_ausencia` (migration **`0046`**): a prova **fica** no
> agregado e só as notas zeradas saem, uma a uma, por `nota.computavel`. O que
> autoriza é a contagem da prova irmã do mesmo dia — em seis das oito, o número
> de alunos acima de zero bate com quantos a irmã avaliou, dentro de 1% a 7%.
> `nota_confiavel` fica sem uso, para o caso de uma prova de fato inutilizável.

| Parte | O quê | Estado |
|---|---|---|
| P1 | B.3 Zero × ausência — `nota.computavel` derivada de evidência direta | ✅ escrita (Problema A). ⬜ Problema B — as oito provas de 2023 — espera o aval da coordenação |
| P2 | B.4 Precedência planilha × Canvas | ✅ escrita — virou **aposentar a planilha**: zero uploads em produção, em toda a vida do sistema |
| P3 | C.2 Split ano / vestibular / ciclo no Painel | ✅ escrita |
| ~~P4~~ | ~~C.3 Range de período em Ciclos~~ | ✅ **já estava feito** — `RangeDatas` + `intersectaPeriodo`. Saiu do sprint |
| P6 | Envio em lote ao Canvas (C5) | ✅ escrita — e fechou um buraco maior: `enviarCicloAoCanvas` existia na API e **nenhuma linha do front o chamava** |

> A antiga **P5** (unificar `thresholds.py` com `criterios.py`) **saiu daqui**:
> foi puxada para a Sprint 5 em 30/08, porque os gráficos em camadas dependem
> dela para não desenhar três leituras do mesmo corte errado. A numeração das
> outras não mudou, para não invalidar referência de fora.

> ⚠️ **Duas coisas mudam de número quando isto for para produção**, e valem
> aviso antes: o Problema A tira 122 células da conta (efeito pequeno, e
> individual), e o Problema B — se aprovado — move a média de oito provas de
> 2023 de ~1,1 para ~3,8, o que é grande e visível em qualquer comparação
> histórica. Segunda mudança seguida na mesma tela, depois da régua da Sprint 5.

### Sprint 5 · Assistente com contexto, régua do coordenador e gráficos — *5 partes*

⚠️ **Reescopada em 30/08** depois de um levantamento no código: duas das cinco
partes propostas já estavam feitas, no todo ou em parte, sem registro em
documento nenhum. Plano completo em
[31-plano-sprint-5.md](31-plano-sprint-5.md).

> **Estado: EM PRODUÇÃO.** *(Escrita em 30/08; conferido em 04/09 que as
> migrations `0037` e `0038` estão aplicadas em produção — o texto abaixo, que
> dizia "falta o deploy", ficou para trás.)* As cinco partes estão
> implementadas e testadas localmente — 279 testes na API, 233 no front,
> migrations `0037` e `0038` com `up`/`down`/`up` limpos, e o fluxo da P4
> exercitado contra os 319 alunos do Ciclo 1 · IME. Uma revisão adversarial de
> 13 agentes achou **23 defeitos**, todos consertados antes do PR — inclusive
> uma frase que dizia "subiu" para um aluno que caiu, e um preâmbulo de chat
> que deixava um aluno ler o nome de outro. **Falta o deploy** e a verificação
> visual a 360/390px. Com isto, a §1.5 deste documento — "não há mais nada
> escrito fora de produção" — deixa de valer até o próximo deploy.

| Parte | O quê | No levantamento de 30/08 (antes de escrever) | Hoje |
|---|---|---|---|
| — | ~~D.1 Painel não-modal~~ | ✅ **já estava feito** na migração React (`c1e0a5f`) | saiu do sprint |
| **P1** | Régua única: unificar `thresholds.py` com `criterios.py` (+ `0037`) | era Sprint 4 · P5, puxada para cá | ✅ escrita |
| **P2** | D.4 Consciência de rota (chat ↔ página, + `0038`) | ⏳ intocado | ✅ escrita |
| **P3** | D.3 As três lacunas de tool que sobraram | 🟡 5 das 6 já fechadas por `chat/tools/contexto.py`; D.2 (abertura) ✅ | ✅ escrita — 30 tools |
| **P4** | O coordenador cria a própria régua (A7) | ⚠️ faltava a tela **e** o leitor DB→`Criterio` **e** o CRUD versionado | ✅ escrita |
| **P5** | Gráficos em camadas: leigo → insight → estatística | ⏳ intocado | ✅ escrita |

### Sprint 6 · O assunto entra no simulado — *4 partes*

Origem: brainstorming do Yan em 29/08 ([24](24-jornada-do-aluno.md)). É a
**fundação** de tudo que o aluno passa a poder fazer depois — e a maior alavanca
de esforço/retorno do projeto: classificar **1.031 questões** faz **237.081
respostas já gravadas** passarem a dizer *em que assunto* cada aluno erra.

| Parte | O quê | Tamanho | Depende de |
|---|---|---|---|
| P1 | **`questao_topico`** — ligação N:N das questões de simulado com `topico_taxonomia`, espelhando `questao_vestibular_topico`. A coluna `questao.assunto` da `0015` **não** serve (texto livre, um assunto só) e vira dívida a remover ([24 §3.2](24-jornada-do-aluno.md)) | M | — |
| P2 | **Classificar as 1.031** — lote, fora de `api/`, com o `classificar.py` do banco apontado para o HTML do Quiz Statistics | G | P1 |
| P3 | **Índice de importância** — incidência normalizada por ano × **meia-vida de 5 anos, fixa para todos** (decidido 29/08), com a **tendência exposta separada** do índice ([24 §4](24-jornada-do-aluno.md)) | M | — (só o que já está no Postgres) |
| P4 | **Acerto por assunto** — o aluno e a coordenação passam a ver acerto por tópico do edital | M | P2 |

**Pré-voo: ~~nenhum~~ três decisões**, achadas ao medir o banco em 04/09 e
**todas fechadas no mesmo dia** ([34 §5](34-plano-sprint-6.md)): as 115
questões só-imagem vão de **OCR local** (a amostra mostrou que são a prova
impressa capturada, não diagrama — o `tesseract` já classifica); o índice é
calculado no **servidor**; e a meia-vida mora **no banco**, versionada e
editável pela coordenação, o que sobe a P3 de P para M. As duas decisões *da
proposta* seguem tomadas desde 29/08 — a
meia-vida (5 anos, fixa) e a cobertura (só Matemática, Física e Química; a tela
diz quais matérias cobre). Português, Inglês e Redação ficam de fora, e o
Inglês eliminatório segue acompanhado só pela nota — é o próximo candidato a
ganhar taxonomia, num sprint futuro.

> 📄 **Plano escrito em 04/09: [34-plano-sprint-6.md](34-plano-sprint-6.md).**
> O levantamento mudou três coisas da proposta acima — o alvo é **1.030**
> questões e não 1.031/1.624 (Inglês e Português não têm taxonomia: 594 itens e
> 34% das respostas ficam fora, medido pela primeira vez); a **P3 está metade
> pronta** e cai de M para P; e **11% das questões não têm enunciado em texto**,
> só imagem. Três decisões nasceram daí — o "pré-voo: nenhum" abaixo valia
> antes de medir.

> ✅ **É o próximo sprint** (decidido em 29/08). Furou a fila na frente do
> Sprint 3 e do polimento avulso por ser caminho crítico de tudo que vem
> depois — e porque a **P3 pode começar no mesmo dia**, sem esperar a
> classificação: ela só depende do que já está no Postgres.

### Sprint 7 · A jornada do aluno — *5 partes*

O pedido central do áudio: *"como a gente cria uma jornada para o aluno sair de
um D e ir para um A?"* Desenho em [24](24-jornada-do-aluno.md).

| Parte | O quê | Tamanho | Depende de |
|---|---|---|---|
| P1 | **Prioridade pessoal** — `importância × (1 − meu acerto)`, e o gráfico de quadrantes que é a P5 da Sprint 5 aplicada | M | Sprint 6 · P3 + P4 |
| P2 | **Onde estou / para onde vou** — zona atual, distância até o corte, meta do ciclo (`meta_aluno`), linha do tempo de zona | G | destravada: o aluno **vê** a zona, com a distância (29/08) |
| P3 | **Um próximo passo por vez** — o elemento maior da tela, acima do desempenho | M | P1 |
| P4 | **Tio Léo** — o nome, e 5 tools novas (importância, assuntos fracos, plano de revisão, questões do banco por tópico, minha zona) | M | P1. A colisão de nome com a régua foi **assumida de propósito** (29/08) |
| P5 | ~~**Consertar o streak**~~ ✅ **FEITO em 05/09** — `/me/streak` saiu e `/me/jogo` conta simulados sem faltar ([36 §2.3](36-plano-faixa-1-e-2.md)) | P | ✅ |

**Fora de escopo, de propósito:** o RAG dos livros de método de estudo. Exige
`pgvector`, decisão de direito de uso e infra que o projeto não tem — e as
tools da P4 entregam a maior parte do valor conversacional sem nada disso
([24 §5.2](24-jornada-do-aluno.md)).

### O que falta para o aluno usar — *fora do front*

Levantamento de 29/08 em [29-area-do-aluno-o-que-falta.md](29-area-do-aluno-o-que-falta.md).
Nada aqui é tela; tudo é o que impede as telas desenhadas de funcionarem.

| Bloco | O quê | Tamanho |
|---|---|---|
| **A** | ✅ **FEITO em 05/09** ([36](36-plano-faixa-1-e-2.md)), menos `/me/erros`: ela ficou para o Sprint 6 porque `questao.assunto` está 100% vazio e a rota nasceria prometendo "estude por assunto" sem saber o assunto | **M** |
| **B** | As regras que ninguém escreveu: simulado anulado e nota corrigida, virada de ano letivo, quem entra no meio, quem sai, e o `vestibular_alvo_aluno` que nunca foi lido | **M** |
| **C** | **Notificação** — 🟡 **a CAPACIDADE está na `main` (PR #128, 18/11), fora de produção**: PWA instalável, Web Push padrão sem SDK de fornecedor, "Avisos neste aparelho" no aluno e na coordenação. **O primeiro evento é a missão do dia** (19/11, branch `feat/push-missao-do-dia`, migration 0082, [docs/45 §16](45-plano-notificacao-push.md)): todo dia às 15h20, para o aluno com aparelho ativo que ainda não mexeu no assunto de hoje. Os próximos eventos seguem o contrato do §9. Falta o portão do iPhone (login do Canvas no app instalado, §4.1), aparelho real e ligar em produção (§15). Sequência, liga e contagem regressiva continuam sem gatilho | **G** |
| **D** | Confiança: a **origem da resolução** (o acervo histórico tem resolução gerada por LLM e o aluno vai achar que é do professor) e um canal de suporte | **M** |
| **E** | Onboarding do jogo e estados vazios de verdade | **M** |
| **F** | Trava de 360px, Safari real, testes de DOM | **M** |
| **G** | Backup do Postgres, caminho de eliminação da LGPD, teto de custo do chat | **M** |
| **H** | **Portão:** backtest do XP contra os 5 ciclos de 2026 antes de fixar número | **P** |

### Polimento da coordenação — *PR avulso, não é sprint*

Do mesmo brainstorming, lado coordenação ([25](25-leitura-da-coordenacao.md)).
Quase tudo que o áudio pediu **já estava planejado** (C.2, C.3, D.1, D.2–D.4);
o que é novo é pequeno e não depende de nada:

> **Estado: EM PRODUÇÃO** *(03/09)*. Plano, levantamento e estado
> item a item em [33-plano-polimento-coordenacao.md](33-plano-polimento-coordenacao.md).
> A verificação a 360px no browser achou quatro defeitos de layout na faixa de
> filtros e no dossiê, consertados antes e depois do merge (PRs #34 e #36).
> O levantamento achou **três coisas que mudaram o desenho da proposta**: a
> busca global já existia na topbar, o cartão de decisão estava escrito e
> desligado (`AlertCard` importado por ninguém, e o sino apontando para uma
> âncora inexistente), e o `/banco` só podia adotar a faixa **depois** de ela
> aprender a colapsar.

| O quê | Tamanho | Estado |
|---|---|---|
| Faixa de filtros colapsando quando passa de uma linha, com resumo do ativo, memorizado por superfície | P | ✅ escrito |
| Busca padronizada como grupo da `BarraFiltros` — são **oito** superfícies, não sete, e faltava em **cinco** | P | ✅ escrito |
| `/banco` adotar a `BarraFiltros` — nasceu com sidebar própria e reabriu a dívida que C.1 fechou | M | ✅ escrito |
| Explicar na tela o que é "criar acesso de coordenação" ([25 §3](25-leitura-da-coordenacao.md)) | P | ✅ escrito. O convite por e-mail segue travado na decisão de e-mail transacional |
| Cartão de decisão acima da tabela do Painel — "o que merece atenção hoje" | M | ✅ escrito — era ligar o que já existia |
| Dossiê de ciclo como artefato (texto + gráfico + tabela) | M | ✅ escrito, **com os gráficos** — nenhum dos dois exportadores sabia levar SVG |

### ✅ Sprint Cantina · o cardápio, o pedido e um terceiro tipo de sessão *(05/09)*

> **EM PRODUÇÃO** *(corrigido em 09/09 — este bloco dizia "fora de produção" e
> estava errado)*. As quatro fases foram escritas em 05/09 e verificadas fora
> do browser (530 testes no backend, 392 no front, portões limpos, smoke de 37
> passos), e subiram logo depois: os defeitos do [38 §3.3.1](38-plano-cantina.md)
> foram **achados no primeiro uso em produção**.
>
> ⚠️ **A verificação no browser continua não feita** — a lista do que nunca foi
> olhado está em [38 §10.2](38-plano-cantina.md), no molde do §6 do docs/37. O
> deploy aconteceu antes dela, não no lugar dela.

Frente **nova**, fora da fila do brainstorming de 29/08: alunos com direito a
alimentação escolhem o prato no painel; a cantina entra por porta própria
(`/login-cantina`), lança o cardápio num calendário e lê os pedidos do dia; a
coordenação administra os dois lados. Plano em
[38-plano-cantina.md](38-plano-cantina.md).

⚠️ **Não é um CRUD a mais.** É o primeiro TIPO de sessão novo desde que o
projeto existe, e [38 §1.1](38-plano-cantina.md) lista os **três** lugares
verificados onde "aluno ou todo o resto" deixa de ser verdade — um deles
(`routes/foto_perfil.py`) daria a uma sessão de cantina acesso de escrita a
`usuario_coordenacao`. Por isso a Fase 0 vai sozinha e com `/security-review`.

| Fase | O quê | Estado |
|---|---|---|
| **0** | O terceiro tipo de sessão: migration 0047, `get_current_cantina`, os três consertos fail-closed, `/login-cantina`, casco próprio | ✅ escrita |
| **1** | O cardápio: migration 0048, calendário de cinco estados, editor de blocos/opções/limites, publicar, copiar-de | ✅ escrita |
| **2** | O direito e o pedido: migration 0049, flag e concessão em lote, card em Hoje e tela `/cantina` do aluno | ✅ escrita |
| **3** | A leitura: duas views agregadas, contagem de produção, lista do balcão, campo no hub, leitura da coordenação | ✅ escrita |

O conserto de `routes/foto_perfil.py` é o item que mais vale ler no diff: até
05/09 ele devolvia a entidade de COORDENAÇÃO para todo tipo que não fosse
aluno, e a premissa ("só existem dois tipos") era verdadeira até deixar de
ser. `test_cantina.py` tranca os cinco guards para que nenhum deles volte a ser
um `else`.

> **Dez decisões fechadas em 05/09** ([38 §8.0](38-plano-cantina.md)): o
> **prazo do pedido é definido pela cantina**, não pelo sistema (regra padrão da
> casa + prazo por dia, absoluto); **quem não pediu não come**; **conceder o
> direito é só do administrador**, o que trouxe a concessão em lote para dentro
> do escopo; o direito é **flag pura**, sem vigência; **nada entra depois do
> prazo, nem pela cantina**; o aluno vê **todos os dias já publicados** (teto de
> 30); **não há lembrete**; almoço e janta são **cardápios diferentes**; a
> **restrição alimentar é registrada** (`aluno.restricao_alimentar`, preenchida
> pela coordenação, visível só à cantina); e o escopo é **só as turmas
> ITA/IME** — verificado no código, e não por suposição: `aluno` tem um único
> escritor, o sync só enxerga o curso `{ano} 3o ITA/IME Simulados`, e o SSO do
> Canvas não cria aluno nenhum. **Nada mais trava código.**
>
> ⚠️ As três últimas se somam a um preço registrado em [38 §7](38-plano-cantina.md):
> sem prato padrão, sem exceção no balcão e sem lembrete, **o aluno que esquecer
> fica sem almoço e o sistema não terá avisado**. Escolha de simplicidade
> consciente — e a primeira a revisitar se aparecer reclamação.
>
> [38 §9](38-plano-cantina.md) responde ao tempo real (cardápio aparecendo sem
> refresh): o caminho de SSE já está aberto de ponta a ponta neste projeto — o
> nginx e o parser do cliente existem por causa do chat, e `UVICORN_WORKERS=1`
> dispensa `LISTEN/NOTIFY` —, mas a recomendação é `refetchOnWindowFocus` +
> polling autodesligável no v1, porque o cardápio é publicado horas antes.

⚠️ `pedido_refeicao_item` é a primeira tabela que cresce por *dia × aluno ×
item* — 160 mil a 1,4 milhão de linhas no primeiro ano, num sistema **sem
paginação em lugar nenhum** (CLAUDE.md, armadilha 2). A contagem de produção
nasce como view agregada, não como soma em Python ([38 §2.4](38-plano-cantina.md)).

### ✅ Retirada presencial · pegar a refeição sem ter pedido *(07/09)*

> **EM PRODUÇÃO.** Nenhum documento registrava isso até 09/09 — o
> [40-plano-retirada-presencial.md](40-plano-retirada-presencial.md) ainda
> dizia "em implementação" e este roadmap não o citava em lugar nenhum. É a
> mesma orfandade que o docs/38 já tinha sofrido.

Um segundo jeito de comer, ao lado do pedido com antecedência: **chegar,
mostrar um QR Code gerado na hora, e a cantina lê**. Migrations `0051` e
`0052`, token assinado, máquina de estados por (cardápio, aluno), a tela
`/ao-vivo` com câmera, e cada cantina decidindo quais dos dois jeitos valem
para cada refeição. Plano e decisões nas §1 a §11 do docs/40.

### 🔨 Cantina · fase 2 — desempenho e os ajustes de uso *(09/09)*

> **PLANEJADA, nenhuma linha de código.** Doze frentes em
> [40 §12](40-plano-retirada-presencial.md). A fase que existia como "2" (a
> janela de horário) virou **3**, e o reconhecimento facial virou **4**.

⚠️ **A primeira frente não é de cantina.** O pedido foi *"o site está
demorando"*, e a medição de 09/09 achou quatro causas, nenhuma delas na
cantina: o cliente **síncrono** da OpenAI dentro de `async def` num processo de
uma thread só — que congela a API inteira enquanto o chat ou os insights rodam
—, o hub da cantina baixando **9,31 MB** de notas para escrever uma linha de
resumo, um N+1 em `cantina_do_aluno`, e o front inteiro num bundle de 306 KB
gzip sem um `lazy()` sequer. As outras onze frentes são de uso: nomes dos
cards, exportação em PDF e CSV com os campos do processo real da cozinha, a
lista de quem vai comer virando lista de trabalho, o recorte por cantina, senha
manual, um terceiro destino no casco da cantina, o QR girando a cada 10 s e o
tema claro deixando de depender da configuração do Chrome de quem abre, e o
relatório de custos — com a planilha saindo do servidor, em XLSX com gráficos.

⚠️ **E uma frente que não foi pedida: a segunda cantina.** Ao ler a planilha do
processo atual descobriu-se que "Food" é uma **cantina**, não um local de
consumo — e três premissas do código param de valer no dia em que ela for
cadastrada, nenhuma delas com erro: o aluno passa a ver dois almoços do mesmo
dia, o direito não sabe dizer de qual cantina ele come, e a trava de
`UNIQUE(cardápio, aluno)` deixa ele pedir nas duas. É o mesmo padrão do
`foto_perfil.py` no docs/38 §1.1.

**Total à frente: 7 sprints, 34 partes + as fases 2 a 4 da cantina**, mais o polimento avulso de 6 itens.

### 🔨 Captação externa · achar potencial aluno cruzando resultado de prova pública *(15/09)*

> **Em produção** (`/administracao/captacao`), atualizado em 07/10/2026. O
> estado fonte por fonte está no [41](41-plano-captacao-externa.md), que se
> lê de trás pra frente (§15–§20 são o modelo vigente). O que está aqui
> embaixo sobre "nome+escola" e "OBMEP 2022-2025" é o retrato de 15/09.
>
> - **10 provas**: OBMEP, OBM, OBF, OBI, OBQ, OBQ Jr (olimpíada) e ITA, IME,
>   EFOMM, Escola Naval (vestibular). OBA e AFA pesquisadas e descartadas.
>   166.034 conquistas, 101.268 nomes.
> - **Identidade**: 1 perfil por nome; separar homônimo é manual, arrastando
>   (41 §15–§17).
> - **Busca por conquista** (41 §20, migration `0068`): prova, resultado, ano
>   e público (Fundamental 2, Médio, Pré-vestibular). **Escrita e verificada
>   local, ainda não em produção** — o §20.6 tem a ordem do deploy.

Não é sobre os ~900 alunos que já estão no `aluno` — é sobre gente de fora,
pra achar quem convidar pro colégio. Três tabelas novas (`prova_externa`,
`conquista_externa`, `candidato_externo`), um pipeline fora da API em
`captacao-externa/` (raspa → JSON) e dois scripts em `api/scripts/` (importa →
resolve identidade por nome+escola). Primeira fonte, OBMEP 2022-2025, já
raspada e cruzada: **33.066 conquistas, 26.521 candidatos, 178 deles com
medalha nos 4 anos seguidos**. O documento completo, com o fluxo que se repete
a cada prova nova e as próximas fontes em ordem, está no [41](41-plano-captacao-externa.md).

### ✅ Horário de estudos · o quarto campo da aba Estudar *(24/10, em produção)* — [42](42-plano-horario-de-estudos.md)

O aluno monta a própria semana de estudo: blocos de dia, hora, duração e rótulo
livre, privados (a coordenação não vê). Ferramenta de planejamento, **sem XP,
sem sequência e sem "cumpri"** — tempo de estudo não é verificável
([26](26-mecanicas-do-jogo.md)). **Em produção desde 24/10** (PR #112; migration `0069`,
deploy com `--migrar`), verificado no browser a 360, 390 e 1440px, dia e noite. A estrutura da tela é a semana
empilhada (os sete dias numa lista só), escolhida entre quatro exploradas em
[prompts-design-horario-de-estudos.md](prompts-design-horario-de-estudos.md). A aba
Estudar passou de três cartões lado a lado para uma grade 2×2 no desktop, e a Hoje
ganhou uma linha. **Não verificado: Safari do iPhone** — ver o §9 do 42. Fora da
v1, de propósito: lembrete por e-mail, assunto sugerido e aderência.

**Exportar em PDF, PNG e Excel, no tema claro ou escuro, com a cara do site** — feito em
24/10 numa branch à parte (`feat/horario-de-estudos-exportar`), **ainda sem PR nem deploy**.
O PDF sai numa página A4 só (verificado até com 60 blocos) e o Excel vem da API
(`GET /me/horario-estudos/planilha`). Decisões, o que foi e o que NÃO foi verificado: §10 do 42.

### ✅ Ferramentas do assistente e MCP da coordenação *(24/10; MCP no ar desde 29/10)* — [43](43-plano-ferramentas-e-mcp.md)

> **Tudo em produção, e o MCP ligado desde 29/10.** As Fases 0 a 3 foram ao ar
> em 27/10 (PR #115): o chat novo do Tio Léo e do assistente, as migrations 0070
> a 0073 e as telas de Conexões de IA e `/conectar-ia`. O SES foi ligado em 28/10
> (remetente `nao-responda@portalsas.online`), e o `mcp` e o `postgrest_mcp`
> subiram em 29/10 (43 §9). A tela ganhou o passo a passo "Como conectar a sua
> IA" (PR #119). **Em 30/10 a coordenação decidiu que a IA lê no MCP tudo o que o
> coordenador lê** (43 §0.3): de 31 para 53 tools, com régua, rotinas, auditoria,
> cantina, captação e o banco de questões inteiro (43 §5.7). Nenhum conector real
> foi visto conectando ainda.
>
> Duas frentes com uma fundação comum: o Tio Léo e o assistente da coordenação lendo a
> plataforma inteira, cada um no seu escopo, e um MCP para a coordenação
> conectar a própria IA. Decidido em 24/10: quem conecta é a coordenação, e a
> ordem é fundação → assistente → MCP. **Em 26/10 o dono decidiu mais quatro
> coisas, já implementadas** (43 §0.1): o MCP devolve o **nome real** do aluno
> (a matrícula fica como opção — decisão dele, contra a recomendação do plano,
> e que pede a base legal do art. 14 da LGPD); **administrador e coordenador**
> conectam; a conexão OAuth do claude.ai e do ChatGPT é aprovada por um
> **código enviado ao e-mail da conta de IA**, cadastrado — e, desde a revisão
> de segurança da mesma tarde, confirmado — no card de Conexões de IA, sem
> sessão do SAS; e as duas notas contra o corte da área do aluno
> ficam, **cada uma com o nome do que é**. **Em 27/10 o dono decidiu o que o
> portão de LGPD pedia** (43 §0.2):
> - a base legal do art. 14: "os alunos já autorizaram". Falta anexar onde a
>   autorização está e de quem ela é: para menor de 18, ela tem de vir de um
>   dos pais ou do responsável;
> - a conta do provedor: a **pessoal de cada coordenador**;
> - o SES de produção: ligado em 28/10;
> - o piso de anonimato: fica de fora do MCP, que mostra o que as telas da
>   coordenação já mostram.
>
> ⚠️ O desenho do banco do MCP é o do 43 §5.2 reescrito
> em 26/10 — PostgREST e login próprios, sem JWT —, não o da primeira versão do
> plano.
>
> ⚠️ **Base e numeração**: o branch saiu do `f38b4dd` e, em 26/10, foi reposto
> em cima do `main` de então (`1bf281c`), que traz o horário de estudos (PRs
> #112 e #113, o bloco logo acima) com a migration `0069_bloco_horario_estudo`
> já aplicada em produção e um `docs/42` próprio. As quatro migrations daqui
> também nasceram 0069 a 0072, e a primeira seria pulada SEM ERRO pelo runner,
> que guarda só a versão: passaram a **0070 a 0073** no mesmo dia. Ainda em
> 26/10 o `main` ganhou o PR #114 (`fc461a2`, abaixo), e o branch foi movido
> para cima dele: `fc461a2` é a base quando este texto foi fechado. O plano
> daqui, que também nasceu 42, passou a **43** em 27/10: com dois 42, as ~240
> citações "docs/42 §x" do código não diriam de qual se tratava (as do horário
> seguem no 42 dele). Detalhes e a ordem do deploy no 43 §9.

| Fase | O quê | Estado em 27/10 |
|---|---|---|
| 0 | Registro único de tools (`chat/ferramentas.py`), despacho com escopo, prazo, validação de argumento, erro sem texto cru e compactação; testes de isolamento aluno × coordenação | ✅ em produção desde 27/10 |
| 1 | Os seis defeitos da revisão do Tio Léo; contexto do turno, tools em paralelo e streaming de verdade; 10 tools novas do aluno e 11 da coordenação (59 no registro); 8 roteiros; os cartões do Tio Léo gravados (migration 0070); o piso de anonimato no domínio (já no ar pelo PR #114, abaixo); os nomes das duas notas contra o corte (decisão de 26/10) | ✅ **em produção desde 27/10**. Antes, foi vista no browser numa stack descartável: a folha e os seis tipos de cartão (43 §4.5). Ninguém observou ainda o `gpt-4o-mini` escolhendo as tools novas |
| 2 | MCP por token pessoal: processo, `postgrest_mcp` e login `autenticador_mcp` próprios (0071, 0072), token opaco, auditoria de cada chamada, tela de Conexões de IA. Desde 26/10: **31 tools com o nome real** do aluno (29 com o pseudônimo, que virou opção) e **administrador e coordenador** conectando | 🔨 **provada de ponta a ponta em 27/10, no modo novo** (43 §8.1): pelo cliente oficial do SDK, as 31 tools saem com o nome real e um coordenador consulta com o próprio token. O banco e a tela estão em produção; o processo do MCP não está. O Claude Code de verdade não conectou |
| 3 | OAuth para os conectores do claude.ai e do ChatGPT: authorization server na API (0073), consentimento em `/conectar-ia` — desde 26/10 **página pública**, aprovada pelo **código enviado ao e-mail da conta de IA** (as tabelas `email_conta_ia_mcp` e `oauth_codigo_por_email_mcp`, também na 0073) | 🔨 **provada de ponta a ponta em 27/10** (43 §8.1). O `OAuthClientProvider` do SDK, imitando o cliente do claude.ai, foi aprovado pelo código no e-mail, sem sessão, e consultou; a renovação e a revogação também funcionaram. O código saiu no log de dev: **nenhum e-mail saiu pelo SES**. Nenhum cliente real conectou, porque os dois pedem produção |

Suítes do branch em 27/10: backend com 2623 passando e 31 pulados, e front
com 1025 testes, lint e typecheck verdes. Só falham os 3 de `test_canvas_publicacao.py`, que
falham também no `main`.

⚠️ **O portão do deploy está vermelho no `main`.** Esses 3 testes de
`api/tests/test_canvas_publicacao.py` reprovam o `pytest` dos portões locais do
`deploy.sh`. Por isso os deploys de 26/10 saíram com `--rapido` (que pula lint,
teste e typecheck), **depois de rodar as suítes à mão** e conferir que só eles
falham. Enquanto não forem consertados, todo deploy depende dessa conferência
manual (43 §9).

⚠️ **A aprovação OAuth depende do e-mail em produção.** O código sai pelo SES
do motor de lembretes, e o [15 §2](15-plano-hospedagem-vps.md) adiou o e-mail em
21/08. Sem SES configurado (e fora do sandbox), nenhuma conexão do claude.ai
ou do ChatGPT se aprova; o token pessoal segue funcionando. Se o SES de
produção está configurado hoje, o dono confere (43 §0.2); o `.env` não se lê.

**Prova de ponta a ponta de 27/10** ([43 §8.1](43-plano-ferramentas-e-mcp.md)),
sobre o código de produção, numa stack descartável e com escola sintética:

| Frente | Conferências |
|---|---|
| Token pessoal e as 31 tools | 162 de 167 |
| OAuth por código no e-mail | 148 de 148 |
| Pseudônimo, só-administrador e guard de boot | 169 de 171 |

O verificador reexecutou as três com o mesmo placar e deu 72 de 72 nas provas
próprias.

Três defeitos baixos foram achados e **consertados no PR #116**, em produção desde 27/10:
- uma conta desativada emitia token com o JWT de antes da desativação, e o
  token revivia se a conta fosse reativada;
- duas descrições de tool mandavam a IA usar uma tool que aquele MCP não tem.

O piso de anonimato não vale no MCP, por desenho, e o dono decidiu manter
assim.

**Revisão de segurança de 26/10** ([43 §5.6](43-plano-ferramentas-e-mcp.md)):
três lentes — o código por e-mail, o nome real e a exposição, a tela pública.
Um achado alto (a recusa sem sessão deixava o pedido recusado crescer sem teto
no banco) e três médios (o e-mail inteiro no log quando o SES recusa; o código
sem o "nunca repasse"; o e-mail da IA cadastrado sem prova de posse) foram
consertados, cada um com teste que falha antes. O cadastro passou a exigir a
**confirmação de posse**: o e-mail nasce aguardando e só aprova depois do
código que chega a ele. Ficaram de propósito a trava por e-mail (o teto que
segura o chute do código deixa quem sabe o e-mail esgotar os códigos do dia de
um coordenador) e "aprovar é ter a caixa de entrada" (consequência da decisão
3). Dois baixos seguem abertos, com caminho: a regra do só-administrador lida
de dois ambientes, e nenhum teto de tokens por conta.

**✅ Defeito de privacidade que estava EM PRODUÇÃO — corrigido em 26/10: o piso
de anonimato das rotas do aluno.** No código do `main` até ali, as rotas `/me`
mostravam números da turma em prova com poucas notas, e com duas pessoas na
prova "a média da turma" menos a própria nota era a nota do colega:

| Rota | O que saía sem piso |
|---|---|
| `GET /me/simulados` | `mediaGeral` de cada prova |
| `GET /me/simulado/{id}` | a média da turma, a do top e a do inferior 15%, a posição e o percentil |
| `GET /me/simulado/{id}/questoes` | o tempo médio da turma (`duracaoMediaSegundos`) |
| `GET /me/evolucao` | a série da turma |
| `GET /me/insight` | o `mediaTurma` do payload, que vai também à OpenAI |

O piso mora no domínio (`api/app/stats/aluno_dados.py`, `PISO_DE_ANONIMATO =
10`; o grupo de 15% só sai com 3 pessoas, o que pede 20 notas): abaixo dele
esses campos vêm `null`, e as telas dizem por quê ("turma pequena demais para
comparar"), em vez de sumir com o número. Foi a produção **sozinho**, a partir
do `main`, pelo **PR #114** (commit `3b9cb62`, merge `fc461a2`, sem migration;
só o piso — nada do resto do branch das fases), **mergeado e implantado em
26/10** a partir de um clone limpo no commit do merge. Comprovado no container
da API (`PISO_DE_ANONIMATO = 10` no código que roda) e no pedaço `AppAluno`
publicado, que traz os textos do piso. **Não verificado**: as rotas
autenticadas não foram exercitadas em produção — não há conta de aluno de
teste —, e não foi medido quantos simulados reais têm menos de 10 notas. O
limite que o piso não resolve — a diferença entre duas leituras da mesma prova
— é decisão de produto (43 §6).

**⚠️ Achado de LGPD no [08](08-integracao-canvas.md)**: o §4 dele trazia o nome
completo e a matrícula de um aluno real, usado como exemplo de inventário. Os
dois saíram do documento em 24/10, no branch das fases, e **saíram do `main`
com o PR #115 em 27/10** (o §4 do 08 em `ca4c68f` já não os traz).
**Continuam no histórico do git** desde o commit `feade09` (04/07/2026):
reescrever o histórico de um repositório já empurrado é decisão do dono.


### 🔨 Cadastro de aluno no Canvas pela tela *(25/11)* — [46](46-plano-cadastro-canvas.md)

> **No branch `feat/cadastro-canvas`, fora de produção, e sem nenhuma escrita
> real no Canvas ainda.** O administrador cria a conta do aluno no Canvas e o
> matricula nos cursos da série — um por vez (REST) ou por planilha (SIS
> Import). Decidido em 25/11: só administrador; **pacote da série** (no 3º são
> 19 cursos, com a sede no de Simulados; no 1º e no 2º, um curso); a senha o
> aluno cria pelo **e-mail do Canvas**, e nunca passa pelo SAS; só aluno nesta
> versão. Conta que já existe não é alterada, só ganha as matrículas que
> faltam. Sem migration.
>
> **Falta, nesta ordem** (46 §5): o ensaio no sandbox 694
> (`scripts/ensaio_cadastro_canvas.py`), que escreve no Canvas de produção e
> precisa de autorização; combinar com o Leo, que hoje sobe o mesmo SIS Import à
> mão; e o deploy.

### 🔨 Senha da coordenação · trocar a própria e recuperar por e-mail *(04/12, implementado, fora de produção)* — [48](48-plano-senha-e-recuperacao.md)

> **Fases 0, 1 e 2 implementadas, no PR #139, fora de produção.** Para
> coordenador e administrador do Ari de Sá e para a coordenação SAS; a cantina
> ficou de fora por enquanto, e a fase 3 (convite) não foi decidida.
>
> - **0** — trocar a senha (ou desativar a conta) derruba as outras sessões:
>   **geração da sessão** na conta (migration 0086) e claim `ger` no token.
>   Começou como carimbo de horário; a stack descartável mostrou que um token
>   do mesmo segundo sobrevivia (48 §3.2).
> - **1** — chave no rodapé dos dois rails, `POST /conta/senha`; quem troca
>   continua dentro com um token reemitido.
> - **2** — "Esqueci minha senha" na porta, link **e** código de 6 dígitos no
>   mesmo e-mail (`/auth/esqueci`, `/auth/redefinir`), e-mail em HTML sem
>   asset de fora.
>
> Provado em testes (3654 + 1140), num roteiro de 35 conferências numa stack
> descartável e no browser (48 §9.1). **Antes do deploy** (48 §8):
> `URL_DO_SITE=https://portalsas.online` no `.env` de produção (sem ela a API
> não sobe), configuration set do SES sem rastreio de abertura e clique, e
> `COORDENADOR_EMAIL` conferido (é o Reply-To). Falta provar um e-mail de
> verdade chegando no Ari de Sá e no iCloud.

### 🔨 Entrar como um aluno *(04/12)* — [49](49-entrar-como-aluno.md)

> **No branch `feat/entrar-como-aluno`, fora de produção.** Sem migration. Um
> card na Administração das duas coordenações abre a lista de alunos (filtros e
> busca), e escolher um abre a plataforma como ele a vê, com um botão no canto
> inferior esquerdo para voltar. A coordenação do Ari de Sá só entra como aluno
> do Ari de Sá, e a SAS só como aluno SAS: a regra mora no servidor, e a linha
> `coordenacao.entrar_como_aluno` do catálogo de capacidades diz quem entra.
> Padrões escolhidos sem o usuário, a confirmar (49 §1): **só leitura** (trava
> por método HTTP no servidor), **Tio Léo fechado**, **uma hora** de validade,
> toda entrada na **auditoria**. A Administração SAS deixa de ser vazia
> ([47 §1](47-alunos-sas.md)).

### ✅ Presença nas aulas ao vivo dos alunos SAS *(08/12; carga em produção desde 09/12)* — [47 §11](47-alunos-sas.md)

> **PR #141, em produção desde 08/12, e a carga gravou em 09/12** (273 aulas, 56.718
> linhas, 283 alunos). Migration 0087
> (`aula_ao_vivo_sas`, `presenca_aula_ao_vivo_sas`) e uma **carga única**,
> `scripts/carregar_presenca_aulas_sas.py`, que lê as salas BigBlueButton dos
> dez cursos SAS no Canvas e grava quem entrou em cada aula. Numa stack
> descartável com o Canvas de verdade deu 273 aulas e 56.718 linhas de
> presença. É carga única: aula nova só entra rodando de novo (47 §11.5).

### ✅ Aba Aulas do aluno SAS *(08/12; em produção desde 09/12)* — [47 §12](47-alunos-sas.md)

> **PR #142, em produção desde 09/12.** Sem migration: lê as
> tabelas da 0087 por `GET /me/aulas`, com a capacidade `aluno.aulas`, a
> primeira que é **só do SAS**. O calendário das aulas ao vivo com a presença
> do aluno (check verde em quem entrou, o único verde da interface), a conta
> por matéria com o tira-dúvidas à parte, e a gravação no YouTube. Desenho do
> Claude Design, desktop e celular, dois temas; os desvios estão em 47 §12.4.
> Sem aula futura (o Canvas não tem) e parada na data da carga
> enquanto ela for única (47 §12.7).

### ✅ Aba Notas do aluno SAS *(09/12, em produção)* — [47 §13](47-alunos-sas.md)

> **PR #143, em produção desde 09/12, com os dados.** Migration **0088** (três
> tabelas: simulado, resultado, resultado por matéria) e
> `scripts/carregar_notas_sas.py`: reduz as planilhas a ids e números na
> máquina local, e grava no servidor só com `--aplicar`. `GET /me/notas`, com a
> capacidade `aluno.notas`, só do SAS. A tela mostra os cinco simulados ITA de
> 2026: a nota da plataforma, a faixa (Desafiar, Acompanhar, Intervir), os
> destaques e o ano em gráfico ou tabela. Desenho "Notas v2" do Claude Design;
> os desvios estão em 47 §13.4. **Migration e carga já rodaram em produção
> (09/12, antes do merge)**: o deploy vai sem `--migrar`.

### ✅ Coordenação SAS: frequência e simulados *(10/12, em produção)* — [47 §14](47-alunos-sas.md)

> **PR #144, em produção desde 10/12** (0089 aplicada) **e mergeado em 11/12.** Os blocos Turma 1 e 2
> deixam de ser vazios: Painel, Alunos, **Aulas** (aba nova), Provas, a página de cada
> simulado e a ficha do aluno. A frequência nas aulas ao vivo tem três faixas (abaixo de
> 50%, de 50% a 69%, 70% ou mais), com nome de faixa: **Desafiar, Acompanhar e Intervir
> são só para notas** (decisão de 10/12, 47 §14.6). A recomendação de cada aluno é a
> faixa da nota do **último simulado que ele fez**, no Painel, na lista e na ficha.
> Migration **0089** (uma view que agrega a presença por aluno),
> `GET /coordenacao-sas/frequencia` e `/simulados`, e as capacidades
> `coordenacao.aulas` e `coordenacao.notas`, só do SAS. Desenho "Coordenação SAS" do
> Claude Design; os desvios estão em 47 §14.5. Fica aberto 2027 (o banco não tem
> ano, 47 §14.8).

### ✅ Observador SAS · o ponto focal da escola parceira *(11/12, em produção)* — [47 §15](47-alunos-sas.md)

> **PR #147, em produção desde 11/12** (0090 aplicada), **com a carga gravada no mesmo
> dia**: 94 escolas, a escola dos 284 alunos, 88 contas de observador e 277 vínculos (47
> §15.10). **As senhas ainda não foram entregues, e nenhum observador entrou.** Um terceiro perfil do SAS: a pessoa de cada escola
> parceira que acompanha os alunos que a escola pôs no programa. Escolas e observadores vêm
> da planilha "Relação Escola X Alunos" (94 escolas, 88 contas na primeira carga, os 284
> alunos casam pelo nome). O observador vê **só os alunos das linhas dele**, uma escola por
> vez, com Painel, Alunos, Aulas e Provas (e a ficha), contra a média do programa, e nada
> mais. A senha é sorteada pela carga e entregue por alguém. No primeiro acesso ele dá o
> nome, e a foto é opcional. A coordenação SAS ganhou a coluna e o filtro de escola.
>
> No código:
>
> - migration **0090**;
> - o tipo de sessão `observador_sas` com lado próprio (`observador.aulas`,
>   `observador.notas`);
> - `GET /observador-sas/{escolas,frequencia,simulados,perfil}` e o `PUT` do perfil;
> - a carga `carregar_observadores_sas.py` (redução local sem nome de aluno, gravação no
>   servidor);
> - as seis telas da coordenação lendo um **recorte**, turma ou escola.
>
> Um teste varre **todas as rotas** com o token do observador. Ele achou `/missao/hoje`
> aberta para o observador, e ela foi fechada (47 §15.7).
>
> **Ver como observador** (47 §15.11), pedido em 11/12: a coordenação SAS entra como um
> observador, como entra como um aluno (docs/49): só leitura, uma hora, auditado, sem contar
> como acesso dele. **Código pronto, fora de produção.** Sem migration.
>
> Aberto (47 §15.8):
>
> - três pares de e-mails que podem ser a mesma pessoa, com a Juliana: essas três escolas
>   entram sem observador;
> - o `.comm`;
> - o canal das senhas;
> - a primeira entrada de um observador, que é a prova de produção;
> - o ano, para 2027.

### ✅ Simulados produzidos · o acervo das provas que a coordenação monta *(14/12, em produção)* — [51](51-simulados-produzidos.md)

> **PR #150, em produção desde 14/12** (0092 aplicada), **com a carga gravada no mesmo
> dia**: 13 simulados, 130 questões e 39 arquivos (51 §7.4). Migration **0092**. Um card
> na Administração do Ari de Sá ("Que simulados já temos prontos?") abre os simulados
> aprovados do pipeline de `livros-rag/`: hoje 13, todos ITA 2ª fase (8 de Física, 5 de
> Matemática). Cada um com a prova e a resolução, que abrem no navegador, a fonte LaTeX
> num .zip e os tópicos de cada questão. Escolher um tópico destaca onde ele cai em todos
> os simulados. Simulado novo entra **só pela carga**
> (`scripts/carregar_simulados_produzidos.py`), a partir de `livros-rag/simulados/catalogo.json`;
> a tela só lê (decisão de 14/12). Verificado em stack descartável, no Chrome e, sem
> login, em produção. As grafias de quatro tópicos foram corrigidas e recarregadas no
> mesmo dia. Aberto: o Safari e a tela logada em produção (51 §7.3). O card já tem
> lugar: Decisões, com ilustração (PR #152, abaixo).

### ✅ Administração em quatro grupos, com ilustração *(14/12, em produção)* — [brief §7](brief-claude-design-coordenacao.md)

> **PR #152, em produção desde 14/12.** Sem migration:
> é só o front. Os onze cards do hub viraram quatro fileiras com nome — Pessoas, Rotina,
> Segurança, Decisões —, e cada um ganhou uma ilustração em três cores que serve aos
> dois temas. As imagens moram no S3 (`ita-por-assunto/imagens/interface/administracao/`,
> endereços em `web/src/dados/ilustracoes.ts`), não no repositório; prompts, tratamento
> e envio em [prompts-ilustracoes-administracao](prompts-ilustracoes-administracao.md).
> Nomes revistos pela regra "olho = área, título = pergunta se vigia, verbo se é
> ferramenta": "Integrações · O Canvas está de pé?" virou "Aulas gravadas · As aulas
> chegaram ao YouTube?", que é o que a tela responde. O card dos simulados produzidos
> (#150) entrou em Decisões, entre a Calibração e a Captação, fechando o que o 51 §9
> deixava em aberto. Verificado no Chrome a 1440 e 390, nos dois temas; em produção,
> sem login: os textos e o CSS novos no que o site serve, e a CSP liberando o bucket.
> Falta o Safari e a tela logada em produção.

### ✅ A gravação da aula dentro do SAS, e quem assistiu *(14/12, em produção)* — [50](50-plano-gravacao-no-site.md)

> **PR #155, em produção desde 14/12** (0091 aplicada), **com as durações medidas no
> mesmo dia**: as 68 gravações publicadas, de 51 a 175 min (50 §12.5). Fases 1 a 3.
> O aluno SAS assiste à gravação na folha da aula, em vez de ir para o YouTube, e o SAS
> mede quanto ele viu. **Decidido pelo usuário:** a aula distingue "assistiu ao vivo" de
> "assistiu à gravação", para o aluno e para a coordenação. É a pendência "ao vivo ×
> gravada" do 47 §14.1.
>
> - **O vídeo** é o arquivo do S3, com link assinado de 4 h. O YouTube embutido ficou
>   de fora (menores de idade, armadilha 7).
> - **A medida** soma os trechos que tocaram de verdade (aba visível, som ligado, até
>   2x). A partir de 80%, a aula conta, no mês dela.
> - **A presença combinada** entra nas faixas de 50% e 70%. São as propostas do 50 §11,
>   que entraram como padrão.
> - **Banco**: migration **0091**. Coordenação e observador ganham a marca "pela
>   gravação" e a linha "medida desde".
> - **Verificado** com `pytest`, `vitest` e no browser, em stack descartável (50 §12.3).
>   O S3 de verdade se provou no deploy. Não verificado: com som, Safari do iPhone e
>   carga com a rota final.
> - **Fase 0**: os vídeos têm 0,30 GB em média. Com isso a banda sai por ~US$ 165/mês se
>   todos assistirem a tudo, e ~US$ 50/mês se forem 30% (50 §12.1).
> - **Fora**: a correção à mão (50 §5.7) e a fase 4.
>
> **O deploy** (50 §12.5):
>
> - nenhuma gravação publicada estava sem chave no S3;
> - o `ffprobe` leu os 68 vídeos pelo link assinado, o que prova o `s3:GetObject` da
>   chave;
> - as rotas novas dão 401 sem token, e o CSP tem o `media-src` do bucket.
>
> **PR #157, em produção desde 14/12** (sem migration): a folha perdeu a frase da meta
> ("Assistindo 72 min dos 90 min (80%)…"), a promessa do topo e o aviso próprio da
> visualização, a pedido do usuário. A barra com a marca do limiar ficou (50 §12.6).
>
> **Aberto:** nenhum aluno tinha assistido no dia do deploy. O fluxo logado em produção,
> com som e no Safari, se prova com o primeiro uso real.

### ✅ As provas aplicadas em 2026 no banco de questões · ITA 2027 e IME 2026 *(14/12, em produção)* — [23 §23](23-banco-questoes-historico.md)

> **PR #159, em produção desde 14/12**, **com o import gravado no mesmo dia**: o banco foi
> de 4.050 para **4.186** questões. São 136: ITA 2027 1ª fase (36) e 2ª fase (30), IME
> CA 2026/2027 objetiva (40) e discursivas (30), tudo de fonte oficial. Todas têm
> recorte, tópico do edital e link para a resolução do Ari; as objetivas têm gabarito
> da banca, menos a q26 do ITA, que foi anulada. As estatísticas do banco já enxergam
> os anos novos. Sem migration.
>
> - **O ano no banco não é o mesmo para as duas bancas:** no ITA é o do vestibular, no
>   IME é o 1º ano do concurso. A prova aplicada em 2026 é `ita_2027` e `ime_2026`
>   (23 §23.1).
> - **O defeito que o PR fecha:** `resolucao.py` calculava o `reference_id` do Ari como
>   `ano - 2024`, e o ITA 2027 abriria a resolução do ITA 2024. Virou tabela lida nas
>   páginas. A 2ª fase do IME 2026 ganhou link; 2023–2025 ficaram sem, de propósito
>   (23 §23.3).
> - **Fora:** o grupo 5 de 30/10, que segue só no local (23 §23.5). O ITA 2026 e a
>   1ª fase do IME 2025 entraram em 15/12 (entrada abaixo).
> - **Aberto:** a tela logada em produção, com o botão de resolução abrindo o slide
>   certo.

### ✅ As provas aplicadas em 2025 no banco de questões · ITA 2026 e IME 2025 · 1ª fase *(15/12, em produção)* — [23 §24](23-banco-questoes-historico.md)

> **PR #161, em produção desde 15/12**, **com o import gravado no mesmo dia**: o banco
> foi de 4.186 para **4.292** questões. São 106: ITA 2026 1ª fase (36) e 2ª fase (30),
> IME CA 2025/2026 objetiva (40), de fonte oficial (a do IME pela captura do Wayback,
> porque o portal reaproveita o nome do arquivo). Tudo com recorte, tópico e link do
> Ari; a Q04 da Física da 2ª fase do ITA 2026 fica sem link porque o Ari não a tem, e a
> régua desconta o buraco. Sem migration.
>
> - **O recortador passou a medir pela tinta:** o ITA não tem camada de texto, e os
>   recortes levavam número de página, espaço de resposta e cabeçalho; uma primeira
>   correção cortou a q14 do ITA 2027 abaixo da figura (23 §24.3).
> - **25 objetivas do ITA fora do treino:** o OCR não leu as alternativas, e o treino
>   tira da fila questão sem alternativa. 15 eram do ITA 2027, que estava no ar desde
>   14/12. Transcritas da imagem e reimportadas com o ITA 2027 (23 §24.4 e §24.8).
> - **Recortes do ITA 2027 e do IME 2026 trocados no S3** pelos medidos pela tinta, nas
>   mesmas chaves; os antigos estão guardados fora do git (23 §24.8).
> - **Aberto:** a tela logada em produção — o treino oferecendo as 25 objetivas e o
>   botão de resolução abrindo o slide certo.
---

## 3.9 · A área do aluno · front escrito, backend pendente *(30/08)*

**Escrito, fora de produção.** Treze rotas novas no front, dois temas, sub-marca
própria. **Nenhuma rota da API mudou** — e essa é a característica do sprint.

O estado real, fonte por fonte, está em
[30-estado-da-implementacao.md](30-estado-da-implementacao.md), **gerado de
`web/src/dados/aluno/registro.ts`**. Resumo:

| | |
|---|---|
| **LIGADO** | 28 fontes — o endpoint existe e a tela consome |
| **DADO EXISTE, ROTA NÃO** | 1 — `meusErros`, segurada até o Sprint 6 |
| **MOCK PURO** | 11 — não existe nem dado |

Três rotas prontas e sem tela desde sempre ganharam uma ([29 §A.5](29-area-do-aluno-o-que-falta.md)):
`/me/trajetoria`, `/me/heatmap` e `/me/simulado/{id}/arquivo`.

### ✅ Faixa 1 e Faixa 2 entregues *(05/09)* — [36](36-plano-faixa-1-e-2.md)

Entraram `/me/agenda`, `/me/jogo`, `/me/zona`, `/me/meta`,
`/me/simulados?incluirFaltas` e o onboarding (`GET/PUT /me/vestibulares` +
tela + portão), que a decisão da régua obrigou: `vestibular_alvo_aluno` existe
desde a 0001 e nunca teve quem escrevesse nela. **`/me/streak` SAIU**, e o tool
`meu_streak` do Tio Léo foi repontado para `/me/jogo`. A fórmula do Tio Léo saiu
do mock sem dependência nova — o KaTeX já estava no projeto.

⚠️ **A medição do banco derrubou três premissas do docs/30** (§0 do 36):
`nota.presente` tem 58,7% de falta e mistura ausência com "esta prova nunca foi
minha"; `evento_agenda` tem 1 evento futuro no ano inteiro; e `questao.assunto`
está 100% vazio — por isso `/me/erros` **ficou de fora** e volta no Sprint 6.

**O que falta, em ordem de esforço:** o backtest do XP, que é portão → o
Sprint 6 → notificação → Liga e Esquadrilha.

**Buracos conhecidos** (lista inteira na última seção do docs/30): quatro telas
não foram vistas rodando; o mapa de calor nasce 98,3% vazio porque o eixo real é
simulado e não ciclo; o extrato ignora o `:id`; e em produção não existe marca
de placeholder — a tarja MOCK só aparece em desenvolvimento.


### ✅ Refatoração visual da coordenação *(05/09)* — [37](37-plano-refatoracao-visual-coordenacao.md)

O sistema de design que só a área do aluno tinha foi estendido à coordenação,
em dez PRs, e o **padrão de campo** chegou às telas que empilhavam perguntas
diferentes numa rolagem só.

O que mudou de propósito: o semáforo verde/âmbar/vermelho saiu da tela inteira
(preenchido é acima do corte, vazado é abaixo, a intensidade carrega a
distância, o vermelho fica só na etiqueta e na falha); toda tabela de aluno
abre por **distância do corte**, com o ordenador nomeado; Administração virou
quatro campos e a ficha de ciclo, três; o Painel ganhou a faixa de entrada e
perdeu dois estratos por fusão; a ficha do aluno ganhou coluna lateral de
320px com a barra de corte do aluno reusada; e **passou a existir tema
escuro**.

Duas URLs novas, com as antigas ainda válidas: `/administracao/contas` e
`/ciclos/:id/{calibracao,regua,comparacao}`.

⚠️ **Nada foi visto rodando no browser** — a verificação exigia login de
coordenação e não houve sessão. Contraste no tema escuro, layout a 390px e o
dossiê antes/depois **não foram verificados**. A lista inteira está no §6 do
[37](37-plano-refatoracao-visual-coordenacao.md), e ela é o que precisa
acontecer antes do deploy.

⚠️ **Três coisas ficaram pela metade, de propósito** (§7 do 37): a comparação
de ciclo por sede e por turma (falta recorte no endpoint), a tarja de
procedência unificada (um PR próprio, quatro componentes em dois produtos), e
o Banco, que continua construído duas vezes — só que agora **sem a razão que
justificava**, porque os dois cascos passaram a ler os mesmos papéis.

De brinde, o PR 0 zerou 96 erros de ruff e 8 do Biome que estavam na `main`, e
que faziam "portão verde" não significar nada.


### ✅ Promover e rebaixar pela tela *(05/09)*

> **ESCRITO, fora de produção.** Sem migration: a coluna `papel` é a da 0045.

Até aqui o papel de uma conta só mudava por `scripts/criar_coordenador.py
--papel`, num ssh para o VPS — o que na prática queria dizer que **rebaixar não
acontecia**, porque tirar acesso de alguém tem hora marcada e abrir terminal
não. Agora o administrador promove e rebaixa na linha da conta, em
`/administracao/contas`.

O que a decisão de 04/09 tinha de bom foi preservado de outro jeito: o poder
continua sendo só do administrador; a ação tem **rota própria**
(`PATCH /administracao/coordenadores/{id}/papel`, e não um campo no corpo de
"renomear", para um `{nome, papel}` mal montado não promover ninguém de lado);
e a tela pergunta antes, dizendo o que a pessoa ganha ou perde — não o nome do
papel.

Duas travas que não são detalhe:

1. **Ninguém muda o próprio papel** (422). É o que garante que sempre reste um
   administrador: quem chama já é um e sai continuando um. É a mesma trava que
   o `ativo` já tinha, pelo mesmo motivo.
2. **Rebaixar vale na hora.** O `papel` viaja num token de 8 h, então o guard
   de administrador passou a **reler a tabela**
   (`auth.conta_ainda_e_administradora`). Sem isso, o rebaixado continuaria
   administrador até o token vencer — e, nessa janela, poderia criar OUTRA
   conta de administrador e desfazer a própria queda. A releitura é só nas 5
   rotas de administrador; as de coordenação seguem decidindo pelo token, de
   propósito, porque quem foi rebaixado **continua coordenador**. Conta
   desativada cai pela mesma porta.

Na auditoria é evento próprio, `papel_alterado`, com
`valor_antes`/`valor_depois` — o par que a tela já desenha como "antes →
depois". Sem ele, promover e rebaixar seriam duas linhas idênticas na trilha.

**Verificado:** 542 testes no backend (+12, em `test_papeis.py`), 392 no front,
portões limpos; contra a API de verdade, um token emitido como administrador
levando 403 na criação de conta **depois** do rebaixamento e 200 numa rota de
coordenação; e no browser a 1440×900 — botão, texto da confirmação, tabela
atualizando sozinha e a linha da auditoria nas duas direções.
**Não verificado:** 390px, a tela na sessão de um coordenador **não**
administrador (a coluna de ações inteira some — código, não olho), e o deploy.

### 🔨 Refatoração de design da coordenação *(05/09)* — [39](39-plano-refatoracao-design.md)

> **ESCRITO, fora de produção**, na branch `refactor/design-coordenacao`. Sem
> migration; o backend ganhou duas coisas (`POST /alertas/{id}/reabrir` e as
> médias por ciclo e por matéria em `GET /alunos`).

A prancheta do Claude Design (projeto `a8bf25f7`, 21 telas nos dois temas)
virou código. É a continuação do [37](37-plano-refatoracao-visual-coordenacao.md),
e o que muda de forma é grande:

- **Fase 0** — `tokens.css` morreu e a coordenação passou a ler `--sas-*`
  direto, 1.067 ocorrências em 34 arquivos. O que não era cor (raio, largura do
  rail, `--font-family`) foi para `styles/forma.css`, fora da pilha de tema.
- **Fase 1** — o kit: `TarjaProcedencia` no lugar de dois selos, sparkline em
  escala fixa 0–10 com o corte desenhado, histograma com média e mediana em
  cinza, rail de **252px fixo** (não abre mais no hover), e a topbar sem
  **busca global e sem sino**.
- **Fase 2** — o Painel virou **hub de três portas** mais a faixa de decisão.
  Saíram os filtros, os 4 KPIs, a busca e a tabela de 900 linhas; a tabela
  desceu para a ficha de ciclo. Resolver um alerta ganhou **desfazer**.
- **Fase 3** — `/provas` virou hub com `/provas/ciclos` e `/provas/simulados`;
  `CicloRegua.tsx` foi **apagada** e as colunas Situação e Distância entraram
  na tabela do ciclo; a ficha de nota perdeu `toneNota` e `tonePosicao`, os
  últimos ternários de cor por número mágico do produto.
- **Fase 4** — a lista de alunos ganhou grupos de média expansíveis, a coluna
  de direitos de refeição, os quatro cards de recorte com contagem viva, e a
  ficha ganhou **revisão em sequência** ("aluno 4 de 23", anterior/próximo).
- **Fase 5** — `/cantina` virou hub, o dia ganhou rota própria (`/cantina/:data`,
  no front — o backend não precisou de rota nova) e `Cantina.tsx` se dividiu em
  `/cantina/direitos` e `/cantina/acesso`.

**O que NÃO está feito, e importa antes da PR** (§6 do 39, com caminho e linha):

1. A **escala 0–10 da ficha de nota** e o estado **primeiro dia** do Painel
   têm ~35 classes de CSS que não existem — as duas peças renderizam sem forma.
2. As **duas listas** de `/provas` não foram refeitas: o CSS e o domínio delas
   estão escritos e marcados como "não ligado".
3. O card do Painel diz `N cortados` e a ficha para onde ele leva diz
   `Acima do corte X%` — **duas definições de corte, a um clique**.
4. ⚠️ **Nada foi visto rodando no browser, e os quatro geradores de documento
   não foram exercitados** depois do rename de token. É a terceira vez seguida
   que este portão fica aberto (docs/37 §6, docs/38 §10.2).

A fase 6 — o tour de seis passos — está sendo escrita em paralelo.

## 4 · Decisões em aberto

| Decisão | Trava | Quem decide |
|---|---|---|
| **WhatsApp é só lembrete, ou canal completo** (professor anexa o arquivo no WhatsApp e o sistema relaciona ao simulado)? | Sprint 3 inteira: P1 e P4 se desenham diferente | Yan + coordenação |
| Frequência da cobrança de professores (diária? a cada 3 dias?) | Sprint 3 · P2 | coordenação |
| Regra de "zero = provável ausência" — **metade fechada em 03/09**: o Problema A (não marcou nada) está em produção, derivado de evidência direta. Falta só o aval das **8 provas de 2023** do Problema B, prova a prova ([32 §1](32-plano-sprint-4.md)) | Sprint 3 · P3 | coordenação |
| **Busca é da tela ou global (`⌘K`)?** | Polimento | Yan + coordenação |
| **Papéis dentro da coordenação** — *parcialmente fechada.* Existem dois papéis desde 04/09 ([35 §11](35-plano-correcoes.md)): criar conta e alterar nota pelo painel são do administrador, e desde 05/09 promover/rebaixar também. Segue aberto se **ler a auditoria** deve ser dele — hoje `/auditoria` é de qualquer coordenador | Polimento | coordenação |
| **Servidor MCP do SAS para uso fora da plataforma?** Expõe dado de menor a cliente fora da nossa infra — *parcialmente fechada.* Em 24/10: a coordenação conecta. Em 26/10 o dono decidiu o nome real do aluno (contra a recomendação de matrícula), administrador e coordenador conectando, e a aprovação OAuth por código no e-mail da conta de IA ([43 §0.1](43-plano-ferramentas-e-mcp.md)). Em 27/10 decidiu a base legal do art. 14 ("os alunos já autorizaram"; falta anexar onde a autorização está e de quem ela é) e a conta pessoal de cada coordenador ([43 §0.2](43-plano-ferramentas-e-mcp.md)). O MCP está ligado desde 29/10, e em 30/10 a coordenação decidiu que ele lê tudo o que ela lê, inclusive a restrição alimentar e o link dos vídeos ([43 §0.3](43-plano-ferramentas-e-mcp.md)). Segue aberto: anexar onde a autorização está e de quem ela é, e rever a restrição alimentar, que é dado de saúde de menor (LGPD art. 11) | conector real ([43 §5.4](43-plano-ferramentas-e-mcp.md)) | Yan + LGPD |
| **Parecer de LGPD sobre a Esquadrilha** — um menor compartilhando desempenho com outro, por escolha própria | Esquadrilha | Yan + LGPD |
| **Temporada:** o que zera na virada do ano letivo (XP, liga, esquadrilha) | Sprint 7 | Yan + coordenação |
| **Simulado anulado e nota corrigida:** estorna XP? A liga já fechada muda? | arquitetura do XP | Yan |

### 4.1 · Fechadas em 29/08

| Decisão | Resposta | Destravou |
|---|---|---|
| Qual é o próximo sprint | **Sprint 6 — o assunto entra no simulado** | a fila inteira |
| O aluno vê a própria zona? | **Sim, e com a distância até a próxima** — o rótulo nunca aparece sem a distância e sem a régua que o produziu | Sprint 7 · P2 |
| "Tio Léo" vs. a régua "Tio Leo" | **Assumir a colisão** — é a mesma pessoa. Convenção interna: *"a régua do Tio Leo"* para o critério, *"o Tio Léo"* para o bot | Sprint 7 · P4 |
| Meia-vida do índice de importância | **5 anos, fixa para todos.** Parâmetro num lugar só, não constante espalhada | Sprint 6 · P3 |
| Português, Inglês e Redação na análise por assunto | **Fora.** Cobre só Mat/Fís/Quím, e **a tela é obrigada a dizer quais matérias cobre** — um plano de revisão que ignora Inglês em silêncio é pior que nenhum | Sprint 6 · P2 |
| O que a gamificação pode premiar | **Só o verificável** — sequência de simulados sem faltar, XP a partir da nota e da régua de corte, progresso contra si mesmo na tabela. Especificação em [26](26-mecanicas-do-jogo.md) | Sprint 7 |

---

## 5 · Dívida técnica — *PR avulso, qualquer hora*

| O quê | Por quê | Tamanho |
|---|---|---|
| **Backup do Postgres** | [14 §7](14-plano-producao.md) dispensou backup contínuo porque "o Canvas é o arquivo". O banco de questões é o primeiro dado que ele **não** restaura — e as imagens só existem no S3. Duas cópias únicas | M |
| Renomear `get_supabase()` → `get_postgrest()`, `supabase_client.py` e as 33 anotações `Client` → `ClienteDados` | o nome mente desde 13/08; e é o que destrava o mypy como gate (72 dos 109 erros são isso) | M, mecânico |
| `ShellAluno` redireciona o logout para `/login.html` (rota não existe; é `/login`) | resquício da migração React | P |
| `web/dist/` versionado? conferir `.gitignore` | — | P |
| README.md ainda descreve Vercel/Supabase/8 migrations | mente desde 13/08 | P — corrigido parcialmente em 22/08 |

---

## 6 · Como manter este documento

- Terminou uma parte: marca ✅ na tabela e a data.
- Abriu sprint: move a proposta de [§3](#3--próximos-ciclos--proposta) para [§1](#1--em-produção-hoje-portalsasonline) quando for pro ar, não antes.
- Decisão tomada: sai de [§4](#4--decisões-em-aberto) e entra como nota na parte que destravou.
- Não duplicar o *porquê*: isso mora nos planos (`11`–`13`, `18`). Aqui é só estado.
