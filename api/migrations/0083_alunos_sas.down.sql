-- Reverte a 0083.
--
-- ⚠️ NÃO DESÇA SÓ ESTA MIGRATION com a API de docs/47 no ar. O login pelo
-- Canvas lê `aluno.populacao` (com retry para a coluna ausente), mas a porta da
-- coordenação procura em `usuario_coordenacao_sas` quando o e-mail não é do Ari
-- de Sá, e tabela ausente é 404 do PostgREST, não lista vazia. Ordem
-- obrigatória: a API volta para a versão anterior, e só então este `down`.
--
-- DESTRUTIVO: apaga as contas da coordenação SAS e esquece quem é aluno SAS e
-- em que turma está. Os alunos continuam em `aluno` e passam a ser tratados
-- como do Ari de Sá no próximo login — a mesma área, com mock e Tio Léo.

BEGIN;

DROP TABLE IF EXISTS usuario_coordenacao_sas;

-- O DROP COLUMN já levaria o privilégio junto; o REVOKE fica escrito para o par
-- de cada GRANT ser legível sem saber disso.
REVOKE SELECT (populacao) ON aluno FROM sas_leitura;

DROP INDEX IF EXISTS idx_aluno_sas_por_turma;
ALTER TABLE aluno DROP CONSTRAINT IF EXISTS aluno_turma_sas_valida;
ALTER TABLE aluno DROP COLUMN IF EXISTS turma_sas;
ALTER TABLE aluno DROP CONSTRAINT IF EXISTS aluno_populacao_valida;
ALTER TABLE aluno DROP COLUMN IF EXISTS populacao;

COMMIT;
