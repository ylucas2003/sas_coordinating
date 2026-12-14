-- 0092 · Os simulados que a coordenação PRODUZ (docs/51)
--
-- São as provas que a coordenação monta: hoje, os simulados no modelo da
-- 2ª fase do ITA, de Física e de Matemática, feitos a partir dos livros
-- (`livros-rag/simulados/`, fora do git). Antes desta migration eles só
-- existiam numa pasta de um computador, sem cópia em lugar nenhum.
--
-- Três decisões de forma:
--
--   * Tabela PRÓPRIA, e não `simulado`. `simulado` é a prova APLICADA, com
--     Assignment no Canvas e nota de aluno, e é lida pelas estatísticas da
--     coordenação. Um simulado produzido é uma prova PRONTA, sem aluno
--     nenhum: na tabela de lá ele viraria um simulado sem nota, que as telas
--     de ciclo leriam como prova que ninguém fez.
--
--   * Entra SÓ por carga (`scripts/carregar_simulados_produzidos.py`),
--     decisão de 14/12/2026. A tela é de leitura e download: não há rota que
--     escreva aqui.
--
--   * Os arquivos moram no Storage, e a linha guarda só a chave de cada um:
--     a prova e a resolução em PDF, e a fonte LaTeX num .zip (o .tex, as
--     figuras, o estilo e o `fontes.md`), que é o backup do que se edita.
--
-- Por que 0092 e não 0091: a 0091 é a da gravação assistida (docs/50), num
-- branch ainda fora do main. O runner aplica toda migration pendente, e o
-- buraco na numeração não o atrapalha.
--
-- Nenhum GRANT ao `sas_leitura`: o MCP da coordenação não lê estas tabelas.
--
-- ⚠️ Depois de aplicar: `docker compose restart postgrest`. Sem o PostgREST
-- reler o schema, as tabelas novas voltam 404 (CLAUDE.md, armadilha 1).

BEGIN;

CREATE TABLE simulado_produzido (
    id                   uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    identificador        text NOT NULL,
    vestibular           text NOT NULL,
    fase                 smallint NOT NULL,
    materia              text NOT NULL,
    numero               smallint NOT NULL,
    nivel                text NOT NULL DEFAULT 'padrao',
    base_estatistica     text NOT NULL,
    aprovado_em          date NOT NULL,
    prova_storage        text NOT NULL,
    resolucao_storage    text NOT NULL,
    fonte_latex_storage  text NOT NULL,
    carregado_em         timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT simulado_produzido_identificador_unico UNIQUE (identificador),
    CONSTRAINT simulado_produzido_numero_unico UNIQUE (vestibular, fase, materia, numero),
    CONSTRAINT simulado_produzido_identificador_valido CHECK (
        identificador ~ '^[a-z0-9]+(-[a-z0-9]+)*$'
    ),
    CONSTRAINT simulado_produzido_vestibular_valido CHECK (vestibular IN ('ITA', 'IME')),
    CONSTRAINT simulado_produzido_fase_valida CHECK (fase IN (1, 2)),
    CONSTRAINT simulado_produzido_materia_valida CHECK (
        materia IN ('Matemática', 'Física', 'Química', 'Inglês', 'Português')
    ),
    CONSTRAINT simulado_produzido_numero_positivo CHECK (numero > 0),
    CONSTRAINT simulado_produzido_nivel_valido CHECK (nivel IN ('padrao', 'dificil'))
);

COMMENT ON TABLE simulado_produzido IS
    'Simulados que a coordenação montou, prontos para aplicar (docs/51). Não é `simulado`, que é a prova aplicada no Canvas, com nota. Carga de scripts/carregar_simulados_produzidos.py; a tela só lê.';
COMMENT ON COLUMN simulado_produzido.identificador IS
    'O nome da pasta de origem em livros-rag/simulados/ ("ita-2fase-fisica-08"). É a chave da carga: rodar de novo atualiza a mesma linha.';
COMMENT ON COLUMN simulado_produzido.numero IS
    'O número do simulado na série da matéria, como a pasta o chama. Não recomeça por ano: a Física começou no 08 porque os 01 a 07 foram descartados.';
COMMENT ON COLUMN simulado_produzido.nivel IS
    'padrao: no nível da prova de referência. dificil: montado de propósito acima dela, ainda dentro do escopo do vestibular.';
COMMENT ON COLUMN simulado_produzido.base_estatistica IS
    'As provas cuja distribuição de tópicos o simulado reproduz, como se lê na tela ("ITA 2025", "ITA 2023 a 2025").';
COMMENT ON COLUMN simulado_produzido.aprovado_em IS
    'O dia em que o simulado foi aprovado e foi para definitivos/.';
COMMENT ON COLUMN simulado_produzido.prova_storage IS
    'Chave do PDF da prova no Storage (app/storage.py).';
COMMENT ON COLUMN simulado_produzido.resolucao_storage IS
    'Chave do PDF da resolução no Storage.';
COMMENT ON COLUMN simulado_produzido.fonte_latex_storage IS
    'Chave do .zip com a fonte LaTeX no Storage: os .tex, as figuras, o estilo-ita.sty e o fontes.md (que cita o livro de cada questão; o PDF não cita).';

CREATE TABLE simulado_produzido_questao (
    simulado_produzido_id  uuid NOT NULL REFERENCES simulado_produzido(id) ON DELETE CASCADE,
    numero                 smallint NOT NULL,
    topicos                text[] NOT NULL,
    PRIMARY KEY (simulado_produzido_id, numero),
    CONSTRAINT simulado_produzido_questao_numero_positivo CHECK (numero > 0),
    CONSTRAINT simulado_produzido_questao_tem_topico CHECK (cardinality(topicos) > 0)
);

COMMENT ON TABLE simulado_produzido_questao IS
    'Os tópicos de cada questão de um simulado produzido, lidos da tabela do fontes.md. Só os tópicos: a fonte (o livro) fica no .zip, e não na tela.';
COMMENT ON COLUMN simulado_produzido_questao.topicos IS
    'Na ordem do fontes.md, com o assunto entre parênteses quando ele o dá: {"Física Quântica (corpo negro)"}.';

COMMIT;
