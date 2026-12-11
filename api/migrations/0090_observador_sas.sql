-- 0090 · O observador SAS: o ponto focal da escola parceira (docs/47 §15)
--
-- Os alunos SAS vêm de escolas parceiras, e cada escola tem uma pessoa que
-- acompanha os alunos que pôs no programa. É o terceiro perfil do SAS, e o Ari
-- de Sá não tem. A fonte é a planilha "Relação Escola X Alunos" (Estudante,
-- Escola, Email), carregada por `scripts/carregar_observadores_sas.py`.
--
-- Quatro peças, e o porquê de cada forma:
--
--   * `escola_sas` + `aluno.escola_sas_id`: a escola é um dado do ALUNO, uma
--     por aluno. Serve ao seletor do observador e ao filtro da coordenação
--     (docs/47 §15.6). O CHECK recusa escola em aluno do Ari de Sá, pelo mesmo
--     motivo do de `turma_sas` (0083): seria vazamento entre populações.
--
--   * `usuario_observador_sas`: tabela PRÓPRIA, e não `usuario_coordenacao_sas`
--     com um papel. Tudo o que lê a tabela da coordenação SAS — o login, a
--     senha, a escolha de lado — passaria a incluir gente de fora do SAS.
--     A sessão é um TIPO novo (`observador_sas`), que nenhuma rota existente
--     aceita (app/auth.py). O nome nasce vazio: a planilha não o tem, e o
--     observador o preenche no primeiro acesso (docs/47 §15.5).
--
--   * `observador_sas_aluno`: a relação é entre observador e ALUNO, e não entre
--     observador e escola. Decisão do usuário (11/12/2026): o observador vê só
--     os alunos das linhas da planilha que têm o e-mail dele (docs/47 §15.3).
--
--   * `pedido_nova_senha.usuario_observador_sas_id`: o observador usa o
--     "esqueci minha senha" como a coordenação (docs/48), e o pedido continua
--     apontando para UMA conta só, agora entre três.
--
-- Nenhum GRANT ao `sas_leitura`: o MCP da coordenação do Ari de Sá não lê nada
-- do SAS (como 0087–0089), e `aluno.escola_sas_id` fica fora da lista de
-- colunas dele.
--
-- ⚠️ Depois de aplicar: `docker compose restart postgrest`. Sem o PostgREST
-- reler o schema, as tabelas novas voltam 404 (CLAUDE.md, armadilha 1).

BEGIN;

CREATE TABLE escola_sas (
    id         uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    nome       text NOT NULL CHECK (btrim(nome) <> ''),
    criado_em  timestamptz NOT NULL DEFAULT now()
);

-- A carga acha a escola pelo nome, como a planilha a escreve; sem acento e sem
-- caixa é trabalho do script, que normaliza antes de comparar. Aqui só não
-- deixa a mesma grafia virar duas escolas.
CREATE UNIQUE INDEX idx_escola_sas_nome ON escola_sas (lower(nome));

COMMENT ON TABLE escola_sas IS
    'As escolas parceiras de onde vêm os alunos SAS (docs/47 §15). Fonte: a planilha "Relação Escola X Alunos", pela carga dos observadores. Nomes parecidos continuam escolas separadas: a planilha manda (§15.2).';

ALTER TABLE aluno ADD COLUMN escola_sas_id uuid REFERENCES escola_sas(id);

ALTER TABLE aluno
    ADD CONSTRAINT aluno_escola_sas_valida CHECK (escola_sas_id IS NULL OR populacao = 'sas');

CREATE INDEX idx_aluno_por_escola_sas ON aluno (escola_sas_id) WHERE escola_sas_id IS NOT NULL;

COMMENT ON COLUMN aluno.escola_sas_id IS
    'A escola parceira do aluno SAS (docs/47 §15). Só existe para população sas, e é o banco que recusa o resto.';

CREATE TABLE usuario_observador_sas (
    id                         uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    email                      text NOT NULL,
    nome                       text,
    senha_hash                 text NOT NULL,
    ativo                      boolean NOT NULL DEFAULT true,
    foto_perfil_storage        text,
    foto_perfil_atualizada_em  timestamptz,
    geracao_da_sessao          text,
    criado_em                  timestamptz NOT NULL DEFAULT now(),
    ultimo_login_em            timestamptz,
    -- Vazio é "ainda não preencheu", e não texto em branco: o primeiro acesso
    -- pergunta enquanto for nulo (docs/47 §15.5).
    CONSTRAINT usuario_observador_sas_nome_preenchido CHECK (nome IS NULL OR btrim(nome) <> '')
);

-- Case-insensitive, pelo motivo da 0021: o login normaliza para minúsculas.
CREATE UNIQUE INDEX idx_usuario_observador_sas_email ON usuario_observador_sas (lower(email));

COMMENT ON TABLE usuario_observador_sas IS
    'Contas dos observadores SAS, o ponto focal de cada escola parceira (docs/47 §15). Tabela própria para nada da coordenação — Ari de Sá ou SAS — enxergá-las. Entra pela mesma /auth/login, que procura aqui depois das duas coordenações. Quem cria: scripts/carregar_observadores_sas.py.';
COMMENT ON COLUMN usuario_observador_sas.email IS
    'E-mail de login, em minúsculas. Não pode ser e-mail de coordenação: o login procura lá primeiro, e esta conta nunca seria achada. A carga recusa.';
COMMENT ON COLUMN usuario_observador_sas.nome IS
    'Nulo até o primeiro acesso: a planilha não tem o nome, e o próprio observador o preenche (docs/47 §15.5).';
COMMENT ON COLUMN usuario_observador_sas.senha_hash IS
    'pbkdf2_sha256, o mesmo formato da coordenação (app/auth.py::hash_senha). A senha inicial é sorteada pela carga e entregue por alguém (docs/47 §15.5).';
COMMENT ON COLUMN usuario_observador_sas.geracao_da_sessao IS
    'O mesmo de usuario_coordenacao.geracao_da_sessao (0086): trocar a senha encerra as outras sessões.';

CREATE TABLE observador_sas_aluno (
    observador_id  uuid NOT NULL REFERENCES usuario_observador_sas(id) ON DELETE CASCADE,
    aluno_id       uuid NOT NULL REFERENCES aluno(id) ON DELETE CASCADE,
    criado_em      timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (observador_id, aluno_id)
);

CREATE INDEX idx_observador_sas_aluno_por_aluno ON observador_sas_aluno (aluno_id);

COMMENT ON TABLE observador_sas_aluno IS
    'Que aluno cada observador vê: as linhas da planilha com o e-mail dele (docs/47 §15.3). É daqui, e só daqui, que as rotas do observador tiram os alunos — nunca de um parâmetro.';

ALTER TABLE pedido_nova_senha
    ADD COLUMN usuario_observador_sas_id uuid REFERENCES usuario_observador_sas(id) ON DELETE CASCADE;

ALTER TABLE pedido_nova_senha DROP CONSTRAINT pedido_nova_senha_uma_conta;
ALTER TABLE pedido_nova_senha ADD CONSTRAINT pedido_nova_senha_uma_conta
    CHECK (num_nonnulls(usuario_coordenacao_id, usuario_coordenacao_sas_id, usuario_observador_sas_id) = 1);

CREATE INDEX idx_pedido_nova_senha_observador_sas
    ON pedido_nova_senha (usuario_observador_sas_id) WHERE usuario_observador_sas_id IS NOT NULL;

COMMIT;
