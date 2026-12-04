-- Reverte a 0084: a conta SAS volta a ter e-mail e senha (0083).
--
-- ⚠️ Só desce com a tabela VAZIA, pelo motivo simétrico ao da subida: uma conta
-- pelo Canvas ou ligada ao Ari de Sá não tem e-mail nem senha para a 0083
-- conferir, e ficaria sem porta. Desative e apague as contas à mão antes, e
-- volte a API para a versão anterior: a de agora lê `canvas_user_id` e
-- `usuario_coordenacao_id`, que somem aqui.

BEGIN;

DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM usuario_coordenacao_sas) THEN
        RAISE EXCEPTION 'usuario_coordenacao_sas tem contas: sem e-mail e senha, elas ficariam sem porta na 0083 (docs/47 §10)';
    END IF;
END
$$;

DROP INDEX IF EXISTS idx_usuario_coordenacao_sas_ligada;
DROP INDEX IF EXISTS idx_usuario_coordenacao_sas_canvas;
ALTER TABLE usuario_coordenacao_sas DROP CONSTRAINT IF EXISTS usuario_coordenacao_sas_tem_porta;
ALTER TABLE usuario_coordenacao_sas DROP COLUMN IF EXISTS usuario_coordenacao_id;
ALTER TABLE usuario_coordenacao_sas DROP COLUMN IF EXISTS canvas_user_id;

ALTER TABLE usuario_coordenacao_sas ADD COLUMN email text NOT NULL;
ALTER TABLE usuario_coordenacao_sas ADD COLUMN senha_hash text NOT NULL;
CREATE UNIQUE INDEX IF NOT EXISTS idx_usuario_coordenacao_sas_email
    ON usuario_coordenacao_sas (lower(email));

COMMENT ON TABLE usuario_coordenacao_sas IS
    'Contas da coordenação SAS (docs/47 §5.4). Tabela própria para nenhuma rotina da coordenação do Ari de Sá — lembretes, lista de contas, MCP — enxergá-las. O login é a mesma /auth/login, que procura aqui quando o e-mail não é de usuario_coordenacao.';
COMMENT ON COLUMN usuario_coordenacao_sas.senha_hash IS
    'pbkdf2_sha256, o mesmo formato de usuario_coordenacao (app/auth.py::hash_senha).';

COMMIT;
