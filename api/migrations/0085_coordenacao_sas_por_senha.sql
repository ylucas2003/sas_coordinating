-- 0085 · A coordenação SAS volta a entrar com e-mail e senha, como a do Ari de Sá
-- (docs/47 §10).
--
-- A 0084 (04/12/2026) pôs a coordenação SAS no Canvas. Foi um entendimento
-- errado do pedido: no mesmo dia o usuário corrigiu, "coordenação SAS é igual
-- do Ari. Entra com e-mail e senha". O que a 0084 trouxe e continua valendo é
-- a conta LIGADA (`usuario_coordenacao_id`): o Leonardo, que é dos dois lados,
-- entra pela senha do Ari de Sá e escolhe o lado.
--
-- A conta SAS passa a ter uma de duas portas:
--   * `email` + `senha_hash`: entra pela tela de e-mail e senha da coordenação,
--     a mesma do Ari de Sá (`/auth/login` procura aqui quando o e-mail não é de
--     `usuario_coordenacao`);
--   * `usuario_coordenacao_id`: é a MESMA pessoa de uma conta do Ari de Sá.
--
-- Sai `canvas_user_id`: nenhuma porta da coordenação o lê mais.
--
-- ⚠️ As contas só com Canvas são APAGADAS. Em 04/12/2026 havia uma, a da
-- Juliana, criada no mesmo dia e nunca usada; ela é recriada com e-mail e senha
-- pelo `scripts/criar_coordenador_sas.py`. Conta só com Canvas que JÁ entrou
-- (`ultimo_login_em`) faz a migration parar: aí apagar é decisão de pessoa,
-- porque a trilha de auditoria aponta para o id dela.

BEGIN;

DO $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM usuario_coordenacao_sas
        WHERE usuario_coordenacao_id IS NULL AND ultimo_login_em IS NOT NULL
    ) THEN
        RAISE EXCEPTION 'usuario_coordenacao_sas tem conta só com Canvas que já entrou: a 0085 a apagaria (docs/47 §10)';
    END IF;
END
$$;

DELETE FROM usuario_coordenacao_sas WHERE usuario_coordenacao_id IS NULL;

ALTER TABLE usuario_coordenacao_sas DROP CONSTRAINT usuario_coordenacao_sas_tem_porta;
DROP INDEX IF EXISTS idx_usuario_coordenacao_sas_canvas;
ALTER TABLE usuario_coordenacao_sas DROP COLUMN canvas_user_id;

ALTER TABLE usuario_coordenacao_sas ADD COLUMN email text;
ALTER TABLE usuario_coordenacao_sas ADD COLUMN senha_hash text;

ALTER TABLE usuario_coordenacao_sas ADD CONSTRAINT usuario_coordenacao_sas_tem_porta
    CHECK ((email IS NOT NULL AND senha_hash IS NOT NULL) OR usuario_coordenacao_id IS NOT NULL);

-- Um e-mail, uma conta: o login procura por ele.
CREATE UNIQUE INDEX idx_usuario_coordenacao_sas_email
    ON usuario_coordenacao_sas (lower(email)) WHERE email IS NOT NULL;

COMMENT ON TABLE usuario_coordenacao_sas IS
    'Contas da coordenação SAS (docs/47 §5.4 e §10). Tabela própria para nenhuma rotina da coordenação do Ari de Sá — lembretes, lista de contas, MCP — enxergá-las. Entra com e-mail e senha (email, senha_hash), pela mesma tela da coordenação do Ari de Sá, ou pela senha de uma conta do Ari de Sá da mesma pessoa (usuario_coordenacao_id), que então escolhe o lado. Quem cria: scripts/criar_coordenador_sas.py.';
COMMENT ON COLUMN usuario_coordenacao_sas.email IS
    'E-mail de login, em minúsculas. Não pode ser e-mail de usuario_coordenacao: o login procura lá primeiro, e esta conta nunca seria achada.';
COMMENT ON COLUMN usuario_coordenacao_sas.senha_hash IS
    'pbkdf2_sha256, o mesmo formato de usuario_coordenacao (app/auth.py::hash_senha).';
COMMENT ON COLUMN usuario_coordenacao_sas.usuario_coordenacao_id IS
    'A conta do Ari de Sá da MESMA pessoa. Quem entra por ela com e-mail e senha escolhe entre os dois lados (POST /auth/escolher). Conta ligada não tem e-mail nem senha próprios.';

COMMIT;
