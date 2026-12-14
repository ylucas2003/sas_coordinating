-- Desfaz a 0091: a view volta à forma da 0089, e saem a tabela de progresso e a
-- duração do vídeo. `CREATE OR REPLACE VIEW` não tira coluna, por isso o DROP.

BEGIN;

DROP VIEW IF EXISTS v_presenca_aula_ao_vivo_sas_por_aluno;

CREATE VIEW v_presenca_aula_ao_vivo_sas_por_aluno AS
SELECT
    p.aluno_id,
    a.turma_sas,
    COALESCE(array_agg(p.aula_id ORDER BY p.aula_id) FILTER (WHERE p.entrou), '{}') AS entrou_em,
    COALESCE(array_agg(p.aula_id ORDER BY p.aula_id) FILTER (WHERE NOT p.entrou), '{}') AS nao_entrou_em
FROM presenca_aula_ao_vivo_sas p
JOIN aluno a ON a.id = p.aluno_id
WHERE a.populacao = 'sas'
GROUP BY p.aluno_id, a.turma_sas;

COMMENT ON VIEW v_presenca_aula_ao_vivo_sas_por_aluno IS
    'A presença de cada aluno SAS nas aulas ao vivo, em dois arrays de aula_id: entrou_em e nao_entrou_em (docs/47 §14). Aula fora dos dois = o aluno não foi chamado para ela. A turma é a do aluno (aluno.turma_sas), não a da aula. Fonte de GET /coordenacao-sas/frequencia.';

DROP TABLE IF EXISTS progresso_gravacao_aula;

ALTER TABLE aula_gravacao DROP COLUMN IF EXISTS duracao_video_segundos;

COMMIT;
