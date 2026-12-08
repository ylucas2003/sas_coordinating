-- Reverte a 0087. A presença carregada se perde, mas continua no Canvas
-- enquanto os cursos existirem: rodar a carga de novo depois de reaplicar a
-- 0087 refaz tudo. Nada na API lê estas tabelas.

BEGIN;

DROP TABLE IF EXISTS presenca_aula_ao_vivo_sas;
DROP TABLE IF EXISTS aula_ao_vivo_sas;

COMMIT;
