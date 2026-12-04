-- 0084 · A coordenação SAS entra pelo Canvas, e quem é dos dois lados escolhe
-- (docs/47 §10).
--
-- Na 0083 a conta SAS tinha e-mail e senha. Em 04/12/2026 o usuário pediu que
-- a coordenação SAS entrasse pelo Canvas, como o aluno SAS, e contou que o
-- Leonardo Bruno é coordenador dos dois lados: ao entrar, ele escolhe se vai
-- para o Ari de Sá ou para o SAS.
--
-- A conta SAS passa a ter duas portas possíveis, e precisa de pelo menos uma:
--   * `canvas_user_id`: entra pelo botão do Canvas;
--   * `usuario_coordenacao_id`: é a MESMA pessoa de uma conta da coordenação do
--     Ari de Sá. Entra pela senha de lá e escolhe o lado.
--
-- Saem e-mail e senha: nenhuma das duas portas os lê, e uma senha guardada que
-- nenhuma porta confere é só mais um segredo para vazar.
--
-- ⚠️ A tabela tem de estar VAZIA. Uma conta da 0083 tem só e-mail e senha, e
-- perderia a única porta. Em 04/12/2026 estava vazia em produção, e o bloco
-- abaixo falha fechado se deixar de estar.

BEGIN;

DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM usuario_coordenacao_sas) THEN
        RAISE EXCEPTION 'usuario_coordenacao_sas tem contas: a 0084 tiraria a senha delas sem dar outra porta (docs/47 §10)';
    END IF;
END
$$;

DROP INDEX IF EXISTS idx_usuario_coordenacao_sas_email;
ALTER TABLE usuario_coordenacao_sas DROP COLUMN email;
ALTER TABLE usuario_coordenacao_sas DROP COLUMN senha_hash;

ALTER TABLE usuario_coordenacao_sas ADD COLUMN canvas_user_id text;
ALTER TABLE usuario_coordenacao_sas
    ADD COLUMN usuario_coordenacao_id uuid REFERENCES usuario_coordenacao(id);

ALTER TABLE usuario_coordenacao_sas ADD CONSTRAINT usuario_coordenacao_sas_tem_porta
    CHECK (canvas_user_id IS NOT NULL OR usuario_coordenacao_id IS NOT NULL);

-- Uma conta por porta: dois coordenadores SAS com o mesmo Canvas, ou duas contas
-- SAS da mesma pessoa do Ari de Sá, fariam o login escolher uma ao acaso.
CREATE UNIQUE INDEX idx_usuario_coordenacao_sas_canvas
    ON usuario_coordenacao_sas (canvas_user_id) WHERE canvas_user_id IS NOT NULL;
CREATE UNIQUE INDEX idx_usuario_coordenacao_sas_ligada
    ON usuario_coordenacao_sas (usuario_coordenacao_id) WHERE usuario_coordenacao_id IS NOT NULL;

COMMENT ON TABLE usuario_coordenacao_sas IS
    'Contas da coordenação SAS (docs/47 §5.4 e §10). Tabela própria para nenhuma rotina da coordenação do Ari de Sá — lembretes, lista de contas, MCP — enxergá-las. Entra pelo Canvas (canvas_user_id) ou pela senha de uma conta do Ari de Sá da mesma pessoa (usuario_coordenacao_id), que então escolhe o lado. Quem cria: scripts/criar_coordenador_sas.py.';
COMMENT ON COLUMN usuario_coordenacao_sas.canvas_user_id IS
    'A conta do Canvas que abre esta sessão pelo botão do Canvas (routes/auth_canvas.py). Nulo = não entra pelo Canvas.';
COMMENT ON COLUMN usuario_coordenacao_sas.usuario_coordenacao_id IS
    'A conta do Ari de Sá da MESMA pessoa. Quem entra por ela com e-mail e senha escolhe entre os dois lados (POST /auth/escolher). O lado do Ari de Sá nunca abre pelo Canvas (docs/35 §11.6).';

COMMIT;
