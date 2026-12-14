# 51 · Simulados produzidos

> **Estado (14/12/2026): EM PRODUÇÃO desde 14/12** (PR #150, deploy do merge
> `eb681ce` com `--migrar`, 0092 aplicada), **com a carga gravada no mesmo
> dia**: 13 simulados, 130 questões, 39 arquivos. Verificado em testes, numa
> stack descartável e no browser (§7.1 e §7.2) e em produção sem login (§7.4).
> O que não foi verificado está em §7.3.

Os simulados que a coordenação monta e aprova pelo pipeline de `livros-rag/`
(ver `livros-rag/README.md`, §Simulados, fora do git) ganham um lugar
no SAS: um card na Administração da coordenação do Ari de Sá, que abre o acervo
com a prova, a resolução, a fonte LaTeX e os tópicos de cada questão.

Até aqui eles existiam **só num computador**, em `livros-rag/simulados/`, pasta
fora do git, sem Time Machine e sem sincronização com nuvem (levantamento de
14/12/2026). Desde a carga de 14/12, o servidor tem uma segunda cópia (§9).

## 1 · O pedido e as decisões

O pedido, de 14/12/2026, na íntegra, logo depois da pergunta "está guardado os
simulados que nós produzimos aqui?":

> quero criar um card a mais para os coordenadores ari em administração. lá a
> gente vai guardar esses simulados de maneira bonitinha

| Decisão | Origem |
|---|---|
| Um card na Administração da coordenação do Ari de Sá | Pedido explícito |
| **Simulado novo entra só pela carga** (`scripts/carregar_simulados_produzidos.py`). A tela só mostra e baixa | Escolha do usuário, 14/12 |
| Guarda **prova, resolução, fonte LaTeX (.zip) e os tópicos de cada questão** | Escolha do usuário, 14/12 |
| "Quando foi aplicado" **não** entra | Oferecido, não escolhido |
| A coluna de fonte do `fontes.md` (livro e número de cada questão) não vai para o banco nem para a tela. Vai só dentro do .zip, que é o backup | A regra de 07/10 (o PDF não cita livro), estendida à tela |
| Os dois papéis do Ari de Sá (coordenador e administrador) veem; coordenação SAS, observador, aluno e cantina não | Padrão escolhido pelo Claude, a confirmar |
| A prova e a resolução **abrem no navegador**, numa aba nova; o LaTeX baixa | Padrão escolhido pelo Claude |
| Tabela própria, e não `simulado` | `simulado` é a prova aplicada no Canvas, com nota; esta é a prova pronta, antes de ser aplicada |

## 2 · A tela

**O card** (Administração, logo depois de Calibração): olho "Simulados",
pergunta "Que simulados já temos prontos?", e o subtítulo vivo, "13 simulados ·
5 de Matemática, 8 de Física". Vazio, diz "Nenhum simulado produzido carregado
ainda."

**A tela** (`/administracao/simulados-produzidos`) tem uma seção por matéria e
um caderno por simulado. Cada caderno mostra:

- o número grande, como na capa da prova;
- "ITA · 2ª fase" e, nos difíceis, a marca "Difícil";
- a base estatística e a data de aprovação;
- o **sumário**: as questões, com os tópicos de cada uma;
- três ações: "Abrir prova" e "Abrir resolução" (aba nova) e "Baixar LaTeX"
  (.zip).

**O destaque por tópico** é a peça que trabalha. Escolher um tópico acende as
questões em que ele cai em **todos** os cadernos e apaga os cadernos que não o
têm. Uma barra fixa diz quantas são ("16 questões em 8 simulados", para
Magnetismo). Esc ou "Limpar destaque" desfaz. Responde à pergunta de quem
escolhe o que aplicar ("qual ainda não cobrou Óptica?") sem abrir PDF nenhum.

A chave do destaque é o tópico **sem o assunto entre parênteses**: "Física
Quântica (Bohr)" e "Física Quântica (Compton)" acendem juntos. Duas grafias
diferentes do mesmo tópico, porém, são duas chaves (§9).

Desenho: segue o [brief](brief-claude-design-coordenacao.md) e o
[docs/39](39-plano-refatoracao-design.md). Cor é papel: o destaque é `--sas-dado`
cheio, que é o papel da seleção. **Sem cor de matéria**: as `--sas-materia-*`
são da aba Aulas do aluno SAS e só de lá, e aqui a matéria se separa pela seção.
Padrão de campo (C1–C5). Tema claro e escuro, e 390 px sem rolagem lateral.

## 3 · De onde vêm os dados

Os simulados moram em `livros-rag/simulados/`, fora do git:

```
livros-rag/simulados/
├── catalogo.json                         o que entra, e o que não está em arquivo
├── definitivos/ita-2fase-fisica-08/       Física
│   ├── prova.pdf · resolucao.pdf          o que a coordenação abre
│   ├── *.tex · figuras · estilo-ita.sty   viram o .zip
│   └── fontes.md                          tópicos (tabela | Q | Tópicos | Fonte | Adaptação |)
└── matematica/definitivos/ita-2fase-matematica-01/   Matemática, mesma forma
```

**`catalogo.json` decide quais simulados sobem.** Uma pasta de `definitivos/`
fora dele não entra, e o empacotamento avisa. Ele guarda o que não está em
arquivo nenhum: data de aprovação, nível (`padrao` ou `dificil`) e base
estatística, como se lê na tela. Os valores dos 13 foram tirados do README de
`livros-rag/` (datas de aprovação: 08 a 12 em 07/10, 13 a 15 e a Matemática em
08/10) e do cabeçalho de cada `fontes.md` (base e nível).

**Os tópicos** saem da tabela do `fontes.md`, separados por ";". A carga para se
a tabela não existe, pula uma questão ou deixa uma questão sem tópico.

**O .zip** leva os `.tex`, as figuras, o `estilo-ita.sty` e o `fontes.md`, sem os
PDFs da raiz e sem arquivo auxiliar do LaTeX (`.aux`, `.log`, ...). As entradas
têm data fixa, então empacotar duas vezes dá os mesmos bytes. Conferido: o
`pdflatex` compila a Física 08 e a Matemática 05 a partir do .zip extraído.

## 4 · Banco, arquivos e rota

**Migration 0092** (com `.down.sql`):

- `simulado_produzido`: um por simulado. `identificador` é o nome da pasta
  (`ita-2fase-fisica-08`), único. Vestibular, fase, matéria e número também são
  únicos juntos. CHECKs em tudo que tem domínio fechado.
- `simulado_produzido_questao`: os tópicos de cada questão (`text[]`), em
  cascata com o simulado.
- Sem GRANT para `sas_leitura`: o assistente e o MCP não leem estas tabelas.

A 0091 está reservada para o branch da gravação (`feat/gravacao-no-site`, cujo
docs/50 ainda não está no `main`). O runner aplica em ordem e não liga
para o buraco, então a 0092 pode subir antes da 0091.

**Arquivos**: no Storage, em `simulados-produzidos/<identificador>/`, com três
nomes fixos: `prova.pdf`, `resolucao.pdf` e `fonte-latex.zip`
(`ARQUIVOS_DE_SIMULADO_PRODUZIDO` em `app/storage.py`).

**Links**: o mesmo download por token de `/arquivos/download`, com validade de
duas horas. O token da prova e da resolução leva `no_navegador`, e a rota
responde `Content-Disposition: inline`: o navegador mostra em vez de salvar. O do
.zip continua `attachment`. O nome que o navegador mostra é legível
(`ita-2fase-fisica-08-prova.pdf`, `...-latex.zip`).

**Rota**: `GET /simulados-produzidos`, atrás de `get_current_coordenador` (os dois
papéis do Ari de Sá). O teste que varre todas as rotas com o token do observador
SAS a cobre sem mudança.

## 5 · Como acrescentar um simulado

1. A pasta aprovada vai para `definitivos/` (Física) ou
   `matematica/definitivos/`, com `prova.pdf`, `resolucao.pdf`, os `.tex` e o
   `fontes.md` com a tabela de tópicos. O nome segue `ita-2fase-fisica-16`.
2. Uma linha nova no `catalogo.json`, com a pasta, a data, o nível e a base.
3. Empacotar, no computador que tem a pasta (a partir de `api/`):

   ```sh
   ./.venv/bin/python -m scripts.carregar_simulados_produzidos \
       --empacotar ../livros-rag/simulados > simulados.json
   ```

   O relatório vai para o stderr: um simulado por linha, e o aviso das pastas
   fora do catálogo.
4. Carregar no servidor: primeiro o ensaio, depois com `--aplicar` (§8, passo
   3). O pacote leva **todos** os simulados do catálogo, então rodar de novo
   atualiza os que já estão lá, pelo identificador, e acrescenta o novo.

**Corrigir** uma resolução é o mesmo caminho: recompilar o PDF, empacotar e
carregar. Os arquivos no Storage são substituídos.

**Tirar** um simulado não tem caminho: a carga nunca apaga. Um simulado que está
no banco e não está no pacote fica onde está, e a saída lista quais são.

A carga **para sem escrever nada** quando: falta arquivo; um PDF não começa com
`%PDF-`; o nome da pasta não segue o padrão; o catálogo repete um simulado ou
tem nível ou data inválidos; ou o banco já tem **outro** simulado com o mesmo
vestibular, fase, matéria e número.

## 6 · Os arquivos

| Onde | O quê |
|---|---|
| `api/migrations/0092_simulados_produzidos{,.down}.sql` | As duas tabelas |
| `api/app/storage.py` | `abrir_no_navegador`, `token_abre_no_navegador`, `salvar_arquivo_de_simulado_produzido` |
| `api/app/routes/arquivos.py` | `inline` ou `attachment`, pelo token |
| `api/app/simulados_produzidos.py` · `schemas/` · `routes/` | A leitura e a rota |
| `api/scripts/carregar_simulados_produzidos.py` | Empacotar e carregar |
| `api/tests/test_simulados_produzidos.py` · `test_carga_simulados_produzidos.py` | 38 testes |
| `web/src/dominio/simuladosProduzidos.ts` (+ `.test.ts`) | O resumo do card, o agrupamento, a chave do destaque |
| `web/src/telas/Administracao/SimuladosProduzidos.tsx` · `web/styles/simulados-produzidos.css` | A tela |
| `HubAdministracao.tsx` · `AppCoordenacao.tsx` · `migalhas.tsx` · `consultas.ts` · `api.ts` | O card, a rota, a migalha, o hook |
| `livros-rag/simulados/catalogo.json` (fora do git) | O que entra |

## 7 · Verificação

### 7.1 · Testes

- Backend: 38 testes novos (leitura, ordem, tokens `inline`/`attachment`, rota
  nos dois modos de storage, acesso pelos dois papéis, recusa aos outros,
  empacotamento, .zip determinístico, ensaio que não escreve, rodar duas vezes
  sem duplicar, conflito de número que para antes de gravar). A bateria
  inteira passa.
- Front: os testes do domínio (`simuladosProduzidos.test.ts`), typecheck e
  Biome nos arquivos novos.

### 7.2 · Stack descartável e browser (14/12)

Uma stack própria do compose, com portas e projeto separados, banco do zero:

- Todas as migrations até a 0092 aplicadas. `migrate down` tira as duas
  tabelas, e `up` as recria.
- O empacotamento dos 13 simulados reais: 5,8 MB de pacote, tópicos lidos sem
  erro.
- A carga: o ensaio listou 13 "novo"; `--aplicar` gravou 13 simulados e 39
  arquivos; rodar de novo deu 13 "atualiza" e continuou com 13 linhas, 130
  questões e 39 arquivos.
- Download pela API: o PDF volta com `application/pdf`, `inline`, nome legível
  e os mesmos bytes do original; o .zip, `attachment`; token adulterado, 403.
- Browser (Chrome): o card com "13 simulados · 5 de Matemática, 8 de Física"; a
  tela; o destaque (Magnetismo: 16 questões em 8 simulados; Física Quântica: 11
  em 8); a barra fixa; desktop claro, 390 px e tema escuro, sem rolagem lateral.
  O nome acessível de um tópico é só o tópico (o "·" separador ficou fora do
  botão).
- O PDF servido com os cabeçalhos de segurança exatos de produção (CSP e
  `nosniff`) abre no visualizador do Chrome.

### 7.3 · O que não foi verificado

- **Safari e iPhone**: abrir o PDF `inline` numa aba nova. O Chrome abre; o
  Safari não foi testado.
- **A tela logada em produção.** Não há conta de teste, e o deploy não entra
  como ninguém: o que se provou lá foi a rota, os dados e os downloads (§7.4).

### 7.4 · Em produção (14/12)

- **Antes do deploy:** o rsync em ensaio, comparando conteúdo, ia enviar
  exatamente os 23 arquivos do PR, sem apagar nada no servidor. O smoke test
  (`deploy.sh --verificar`) estava verde, e `GET /api/simulados-produzidos`
  dava 404.
- **O deploy** (`deploy.sh --migrar`, de um clone limpo no merge): portões
  verdes, 0092 aplicada (a única pendente), PostgREST reiniciado, smoke test
  verde. A mesma rota sem token passou a dar **401**.
- **A carga**, pelo pacote em stdin: o ensaio listou 13 "novo" e nenhum
  conflito; `--aplicar` gravou 13 simulados e 39 arquivos. No banco, 13 linhas
  e 130 questões; no Storage, 39 arquivos.
- **Os downloads**, pelos links que a rota monta, baixados de fora pelo
  endereço público:
  - a prova da Física 08 vem com `application/pdf` e `inline`, e tem os
    mesmos bytes do original;
  - o .zip vem com `attachment` e 9 arquivos dentro;
  - um token adulterado dá 403.
- **O front:** o card e a rota estão no pedaço `AppCoordenacao` servido pelo
  site.

## 8 · Subida para produção

**Feita em 14/12, nesta ordem** (o que se conferiu em cada passo está no §7.4).
Fica como registro; para acrescentar um simulado, o caminho é o §5.

1. Merge do PR #150.
2. Deploy de um clone limpo no commit do merge, **com `--migrar`** (aplica a
   0092; o deploy já reinicia o PostgREST depois):

   ```sh
   ./infra/vps/deploy.sh --migrar
   ```

3. A carga, do computador que tem a pasta (o pacote vai por stdin, nenhum
   arquivo fica no container):

   ```sh
   ssh <vps> 'cd /opt/sas/infra/vps && docker compose exec -T api python -m \
       scripts.carregar_simulados_produzidos --entrada -' < simulados.json            # ensaio
   ssh <vps> 'cd /opt/sas/infra/vps && docker compose exec -T api python -m \
       scripts.carregar_simulados_produzidos --entrada - --aplicar' < simulados.json  # grava
   ```

4. Conferir no site: o card com 13, uma prova abrindo, um .zip baixando.

## 9 · Aberto

- ✅ **Grafias diferentes do mesmo tópico (resolvido em 14/12).** O destaque
  tratava como tópicos diferentes, e cada lado acendia só a sua parte. Eram
  quatro lugares, todos no `fontes.md`:
  - Física 08, Q7: "Quântica" (nas outras, "Física Quântica");
  - Física 14, Q10, e Física 15, Q10: "Relatividade" (na 12 e na 13,
    "Relatividade Restrita");
  - Matemática 05, Q9: "Matrizes" (nas outras, "Matrizes e Determinantes").

  Os quatro foram corrigidos no `fontes.md` e a carga rodou de novo em produção
  no mesmo dia: 13 "atualiza", nenhum novo, e os tópicos distintos caíram de 28
  para 25. A carga não normaliza de propósito, para o banco dizer o que o
  arquivo diz; a regra de escrever o tópico sempre igual está no README de
  `livros-rag/`.
- **Backup.** Depois da carga, o servidor tem uma cópia da prova, da resolução e
  da fonte de cada simulado. Mas nenhum script de `infra/vps/` faz backup de
  `/opt/sas/dados/storage`, e a pasta original continua só no computador. São
  duas cópias, e nenhuma é backup.
- Quem vê: os dois papéis do Ari de Sá. A coordenação SAS fica de fora (§1).
- **O lugar no hub.** Em 14/12 foi aprovada, e ainda não implementada, a
  reorganização da Administração em quatro grupos (Pessoas, Rotina, Segurança,
  Decisões), com imagem em vez de glifo. Ela conta dez cards, e este é o 11º:
  falta dizer em que grupo entra e fazer a imagem dele. Hoje ele fica logo
  depois de Calibração, com glifo SVG. O nome já segue a regra combinada: olho
  único no hub ("Simulados") e título em pergunta, porque o subtítulo é dado
  vivo.
