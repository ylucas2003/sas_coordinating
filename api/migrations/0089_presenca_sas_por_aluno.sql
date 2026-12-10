-- 0089 · A presença nas aulas ao vivo agregada por aluno, para a coordenação SAS
--
-- A coordenação SAS ganhou frequência por aluno, por semana e por mês (docs/47
-- §14). Ela lê a presença da TURMA inteira, e não a de um aluno: são ~28 mil das
-- ~57 mil linhas de `presenca_aula_ao_vivo_sas` (0087) por turma. O docs/47
-- §11.4 já dizia que uma tela que lesse isto deveria ler agregado, e não as
-- linhas: o projeto não pagina (CLAUDE.md, armadilha 2), e 28 mil objetos JSON
-- por requisição é o volume que aquela armadilha descreve.
--
-- Uma linha por aluno SAS, com as aulas em que ele entrou e as em que foi chamado
-- e não entrou. Aula sem linha de presença do aluno não aparece em nenhum dos
-- dois arrays: ele não estava no curso quando a sala foi criada, e isso não é
-- falta (0087).
--
-- Três decisões:
--
--   * VIEW comum, e não materializada. A presença só muda quando a carga roda
--     (hoje, carga única), e um refresh a mais seria uma coisa a lembrar sem
--     ganho medido: o agregado de 57 mil linhas com o índice de `aluno_id` é
--     coisa de dezenas de milissegundos.
--   * A turma vem da linha do aluno (`aluno.turma_sas`), e não da aula
--     (`para_quem`). A presença vale para a turma do aluno (docs/47 §11.4): o
--     aluno que o Canvas punha nos cursos da Turma 1 e a planilha põe na Turma 2
--     conta na Turma 2.
--   * Filtra `populacao = 'sas'` aqui também. A carga só grava aluno SAS, mas o
--     filtro de população é a segunda camada de toda leitura da coordenação SAS
--     (routes/coordenacao_sas.py).
--
-- Nenhum GRANT ao `sas_leitura`, como as tabelas da 0087: o MCP da coordenação
-- não lê presença.
--
-- ⚠️ Depois de aplicar: `docker compose restart postgrest`. Sem o PostgREST
-- reler o schema, a view volta 404 (CLAUDE.md, armadilha 1).

BEGIN;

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

COMMIT;
