-- Desfaz a 0089: só a view. As tabelas da 0087 não são tocadas.

BEGIN;

DROP VIEW IF EXISTS v_presenca_aula_ao_vivo_sas_por_aluno;

COMMIT;
