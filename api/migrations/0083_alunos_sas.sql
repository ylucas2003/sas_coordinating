-- 0083 · Os alunos SAS e os coordenadores deles (docs/47)
--
-- A plataforma passa a ter DUAS populações: as turmas ITA/IME do Colégio Ari de
-- Sá, que são tudo o que existia até aqui, e os alunos SAS — separados, com a
-- mesma identidade visual e uma área muito menor (docs/47 §1).
--
-- Duas decisões de forma, e o porquê de cada uma:
--
--   * O aluno SAS mora em `aluno`, com uma coluna que diz a população. Não numa
--     tabela própria: banco de questões, listas, estudo e horário de estudos
--     são presos a `aluno(id)` por chave estrangeira (0029, 0069), e são
--     justamente o que o aluno SAS usa (a aba Estudar, docs/47 §5.1).
--     O preço é que toda leitura de `aluno` que NÃO passa por matrícula vê as
--     duas populações — docs/47 §8 diz quais são e o que já foi fechado.
--
--   * O coordenador SAS mora numa tabela PRÓPRIA, e não em
--     `usuario_coordenacao` com um papel ou uma coluna. Tudo o que lê aquela
--     tabela (os lembretes por e-mail, a lista de contas da Administração, o
--     MCP) passaria a incluir quem não pode ver aluno do Ari de Sá. Tabela
--     separada fecha isso por construção, como a cantina fechou (0047).
--
-- A sessão de cada um é um TIPO novo (`aluno_sas`, `coordenador_sas`), e não
-- um papel: toda rota existente recusa tipo desconhecido, e só o que foi aberto
-- de propósito aceita os novos (app/auth.py).
--
-- "Turma 1" e "Turma 2" são o nome que a coordenação SAS usa. Não confundir com
-- a tabela `turma`, que é a section do Canvas, um nível abaixo do bloco
-- (docs/47 §5.4).
--
-- ⚠️ Depois de aplicar: `docker compose restart postgrest`. Sem o PostgREST
-- reler o schema, a coluna e a tabela novas voltam 404 (CLAUDE.md, armadilha 1).

BEGIN;

ALTER TABLE aluno
    ADD COLUMN IF NOT EXISTS populacao text NOT NULL DEFAULT 'ari_de_sa';

ALTER TABLE aluno
    ADD CONSTRAINT aluno_populacao_valida CHECK (populacao IN ('ari_de_sa', 'sas'));

ALTER TABLE aluno
    ADD COLUMN IF NOT EXISTS turma_sas smallint;

-- A turma SAS só existe para aluno SAS. Um aluno do Ari de Sá com `turma_sas`
-- preenchida apareceria na lista da coordenação SAS — é vazamento entre as
-- populações, e por isso é o banco que recusa, não a tela.
ALTER TABLE aluno
    ADD CONSTRAINT aluno_turma_sas_valida CHECK (
        turma_sas IS NULL OR (turma_sas IN (1, 2) AND populacao = 'sas')
    );

COMMENT ON COLUMN aluno.populacao IS
    'De que população o aluno é: ari_de_sa (as turmas ITA/IME do Colégio Ari de Sá) ou sas (os alunos SAS, docs/47). Decide o tipo da sessão no login: aluno ou aluno_sas.';
COMMENT ON COLUMN aluno.turma_sas IS
    'Turma 1 ou Turma 2 da coordenação SAS (docs/47 §5.4). Só para populacao = sas. Não é a tabela turma, que é a section do Canvas.';

CREATE INDEX IF NOT EXISTS idx_aluno_sas_por_turma
    ON aluno (turma_sas, nome)
    WHERE populacao = 'sas';

-- O MCP da coordenação roda com o papel `sas_leitura`, que lê `aluno` COLUNA A
-- COLUNA (0071, 0075). A busca por nome e por matrícula e a lista de direitos da
-- cantina passam a filtrar `populacao` para tirar o aluno SAS
-- (app/populacao.py) — e filtro também é leitura: sem este GRANT, as três
-- cairiam em 42501 dentro do MCP. Só a coluna da população: `turma_sas` não
-- tem leitor lá.
GRANT SELECT (populacao) ON aluno TO sas_leitura;


CREATE TABLE IF NOT EXISTS usuario_coordenacao_sas (
    id                         uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    email                      text NOT NULL,
    nome                       text NOT NULL,
    senha_hash                 text NOT NULL,
    ativo                      boolean NOT NULL DEFAULT true,
    foto_perfil_storage        text,
    foto_perfil_atualizada_em  timestamptz,
    criado_em                  timestamptz NOT NULL DEFAULT now(),
    ultimo_login_em            timestamptz
);

-- Case-insensitive, pelo motivo da 0021: `Ana@` e `ana@` não podem ser duas
-- contas, e o login normaliza para minúsculas antes de consultar.
CREATE UNIQUE INDEX IF NOT EXISTS idx_usuario_coordenacao_sas_email
    ON usuario_coordenacao_sas (lower(email));

COMMENT ON TABLE usuario_coordenacao_sas IS
    'Contas da coordenação SAS (docs/47 §5.4). Tabela própria para nenhuma rotina da coordenação do Ari de Sá — lembretes, lista de contas, MCP — enxergá-las. O login é a mesma /auth/login, que procura aqui quando o e-mail não é de usuario_coordenacao.';
COMMENT ON COLUMN usuario_coordenacao_sas.senha_hash IS
    'pbkdf2_sha256, o mesmo formato de usuario_coordenacao (app/auth.py::hash_senha).';

COMMIT;
