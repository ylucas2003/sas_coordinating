-- Reverte a 0086. Os pedidos de senha nova abertos se perdem (vencem em 15 min
-- de qualquer jeito) e a geração da sessão some: todo token volta a valer até o
-- `exp`, como antes. Volte a API para a versão anterior junto: a de agora lê a
-- geração no guard de toda rota da coordenação.

BEGIN;

DROP TABLE IF EXISTS pedido_nova_senha;

ALTER TABLE usuario_coordenacao_sas DROP COLUMN IF EXISTS geracao_da_sessao;
ALTER TABLE usuario_coordenacao DROP COLUMN IF EXISTS geracao_da_sessao;

COMMIT;
