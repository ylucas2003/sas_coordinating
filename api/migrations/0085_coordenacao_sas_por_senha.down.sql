-- Reverte a 0085: a conta SAS volta a ter Canvas no lugar de e-mail e senha (0084).
--
-- ⚠️ Só desce se NENHUMA conta tiver e-mail e senha, pelo motivo simétrico ao da
-- subida: a 0084 não tem onde guardá-los, e a conta ficaria sem porta.
-- Desative e apague essas contas à mão antes, e volte a API para a versão
-- anterior: a de agora procura conta SAS por e-mail. As contas só com Canvas
-- que a subida apagou não voltam.

BEGIN;

DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM usuario_coordenacao_sas WHERE email IS NOT NULL) THEN
        RAISE EXCEPTION 'usuario_coordenacao_sas tem conta com e-mail e senha: na 0084 ela ficaria sem porta (docs/47 §10)';
    END IF;
END
$$;

DROP INDEX IF EXISTS idx_usuario_coordenacao_sas_email;
ALTER TABLE usuario_coordenacao_sas DROP CONSTRAINT usuario_coordenacao_sas_tem_porta;
ALTER TABLE usuario_coordenacao_sas DROP COLUMN senha_hash;
ALTER TABLE usuario_coordenacao_sas DROP COLUMN email;

ALTER TABLE usuario_coordenacao_sas ADD COLUMN canvas_user_id text;
ALTER TABLE usuario_coordenacao_sas ADD CONSTRAINT usuario_coordenacao_sas_tem_porta
    CHECK (canvas_user_id IS NOT NULL OR usuario_coordenacao_id IS NOT NULL);
CREATE UNIQUE INDEX idx_usuario_coordenacao_sas_canvas
    ON usuario_coordenacao_sas (canvas_user_id) WHERE canvas_user_id IS NOT NULL;

COMMENT ON TABLE usuario_coordenacao_sas IS
    'Contas da coordenação SAS (docs/47 §5.4 e §10). Tabela própria para nenhuma rotina da coordenação do Ari de Sá — lembretes, lista de contas, MCP — enxergá-las. Entra pelo Canvas (canvas_user_id) ou pela senha de uma conta do Ari de Sá da mesma pessoa (usuario_coordenacao_id), que então escolhe o lado. Quem cria: scripts/criar_coordenador_sas.py.';
COMMENT ON COLUMN usuario_coordenacao_sas.canvas_user_id IS
    'A conta do Canvas que abre esta sessão pelo botão do Canvas (routes/auth_canvas.py). Nulo = não entra pelo Canvas.';
COMMENT ON COLUMN usuario_coordenacao_sas.usuario_coordenacao_id IS
    'A conta do Ari de Sá da MESMA pessoa. Quem entra por ela com e-mail e senha escolhe entre os dois lados (POST /auth/escolher). O lado do Ari de Sá nunca abre pelo Canvas (docs/35 §11.6).';

COMMIT;
