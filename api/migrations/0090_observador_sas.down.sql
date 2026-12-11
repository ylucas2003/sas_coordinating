-- Reverte a 0090.
--
-- ⚠️ NÃO DESÇA SÓ ESTA MIGRATION com a API do observador no ar. O login procura
-- em `usuario_observador_sas` quando o e-mail não é de nenhuma coordenação, e
-- tabela ausente é 404 do PostgREST, não lista vazia. Ordem obrigatória: a API
-- volta para a versão anterior, e só então este `down`.
--
-- DESTRUTIVO: apaga as contas dos observadores, quem vê quem, as escolas e a
-- escola de cada aluno SAS. Os pedidos de senha nova dos observadores somem
-- junto (o histórico fica em evento_auditoria).

BEGIN;

DELETE FROM pedido_nova_senha WHERE usuario_observador_sas_id IS NOT NULL;
ALTER TABLE pedido_nova_senha DROP CONSTRAINT pedido_nova_senha_uma_conta;
ALTER TABLE pedido_nova_senha ADD CONSTRAINT pedido_nova_senha_uma_conta
    CHECK (num_nonnulls(usuario_coordenacao_id, usuario_coordenacao_sas_id) = 1);
DROP INDEX IF EXISTS idx_pedido_nova_senha_observador_sas;
ALTER TABLE pedido_nova_senha DROP COLUMN IF EXISTS usuario_observador_sas_id;

DROP TABLE IF EXISTS observador_sas_aluno;
DROP TABLE IF EXISTS usuario_observador_sas;

DROP INDEX IF EXISTS idx_aluno_por_escola_sas;
ALTER TABLE aluno DROP CONSTRAINT IF EXISTS aluno_escola_sas_valida;
ALTER TABLE aluno DROP COLUMN IF EXISTS escola_sas_id;

DROP TABLE IF EXISTS escola_sas;

COMMIT;
