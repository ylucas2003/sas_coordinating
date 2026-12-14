-- 0091 · A gravação assistida dentro do SAS, e quem assistiu (docs/50)
--
-- O aluno SAS passa a assistir à gravação da aula na folha da aula, num player
-- do próprio navegador que lê o arquivo do S3, e o SAS mede quanto ele viu. A
-- aula separa "assistiu ao vivo" (a presença do Canvas, 0087) de "assistiu à
-- gravação" (decisão do usuário, 11/12/2026).
--
-- Três peças, e o porquê de cada forma:
--
--   * `aula_gravacao.duracao_video_segundos`: a duração do ARQUIVO, medida pelo
--     servidor com `ffprobe` (o pipeline, ao compor; e
--     `scripts/medir_duracao_gravacoes.py`, para os já publicados). É o
--     denominador do percentual, e nunca vem do navegador. O
--     `duracao_minutos` que já existe é o da SALA no Canvas, não o do vídeo.
--
--   * `progresso_gravacao_aula`: UMA linha por aluno e aula, com os trechos já
--     juntados, e não uma linha por envio. O navegador manda os trechos a cada
--     30 s; uma linha por envio cresceria a cada meio minuto de cada aluno, e o
--     projeto não pagina (CLAUDE.md, armadilha 2). A chave é a AULA
--     (`aula_ao_vivo_sas`), e não a gravação: a presença é por aula, e a
--     gravação pode ter vindo de uma sala juntada (docs/47 §12.3).
--     `assistida_em` é o RESULTADO da regra, gravado por quem a aplica
--     (`app/gravacao_assistida.py`): a view abaixo só lê. Trocar o limiar
--     exige recalcular por script, e não editar SQL — a regra mora num lugar só.
--     `saldo_segundos` é o balde que limita o ganho a 2x o tempo real
--     (docs/50 §4.2).
--
--   * A view da presença por aluno (0089) ganha `gravacao_em`: aula → instante
--     em que a gravação passou a contar, só para as aulas em que o aluno NÃO
--     entrou ao vivo (o ao vivo vence, docs/50 §5.2). Continua uma linha por
--     aluno: é o agregado que a coordenação e o observador leem.
--
-- Nenhum GRANT ao `sas_leitura`, como a 0087 e a 0089: o MCP da coordenação não
-- lê presença. O `sas_service` (a API) recebe acesso pelo ALTER DEFAULT
-- PRIVILEGES de infra/postgres/init/01-papeis.sh.
--
-- ⚠️ Depois de aplicar: `docker compose restart postgrest` (CLAUDE.md,
-- armadilha 1). Sem isso a tabela e a coluna nova da view voltam 404.

BEGIN;

ALTER TABLE aula_gravacao
  ADD COLUMN duracao_video_segundos integer
    CHECK (duracao_video_segundos IS NULL OR duracao_video_segundos > 0);

COMMENT ON COLUMN aula_gravacao.duracao_video_segundos IS
  'Duração do ARQUIVO composto, em segundos, medida pelo ffprobe no servidor (docs/50 §6.2). Nula até ser medida: sem ela o player toca, mas o progresso não é registrado. Não confundir com duracao_minutos, que é a da sala no Canvas.';

CREATE TABLE progresso_gravacao_aula (
  aluno_id uuid NOT NULL REFERENCES aluno(id) ON DELETE CASCADE,
  aula_id uuid NOT NULL REFERENCES aula_ao_vivo_sas(id) ON DELETE CASCADE,
  trechos jsonb NOT NULL DEFAULT '[]'::jsonb,
  segundos_assistidos integer NOT NULL DEFAULT 0 CHECK (segundos_assistidos >= 0),
  ultima_posicao_segundos integer NOT NULL DEFAULT 0 CHECK (ultima_posicao_segundos >= 0),
  saldo_segundos real NOT NULL DEFAULT 0 CHECK (saldo_segundos >= 0),
  primeiro_envio_em timestamptz NOT NULL DEFAULT now(),
  ultimo_envio_em timestamptz NOT NULL DEFAULT now(),
  assistida_em timestamptz,
  PRIMARY KEY (aluno_id, aula_id)
);

COMMENT ON TABLE progresso_gravacao_aula IS
  'Quanto da gravação de cada aula o aluno SAS assistiu no SAS (docs/50). Uma linha por aluno e aula, com os trechos já juntados. Quem escreve é POST /me/aulas/{aula_id}/progresso; a regra é app/gravacao_assistida.py.';
COMMENT ON COLUMN progresso_gravacao_aula.trechos IS
  'Lista de [início, fim] em segundos do vídeo, já juntados e sem sobreposição: o que tocou de verdade, com a aba visível, o som ligado e no máximo 2x.';
COMMENT ON COLUMN progresso_gravacao_aula.saldo_segundos IS
  'O balde do orçamento (docs/50 §4.2): enche 2 s por segundo de relógio desde ultimo_envio_em, até 120 s, e cada segundo novo de vídeo gasta 1 s. É o que impede ganhar mais que 2x o tempo real, por mais envios que se faça.';
COMMENT ON COLUMN progresso_gravacao_aula.assistida_em IS
  'O instante em que os segundos assistidos cruzaram o limiar (80% do vídeo) e a gravação passou a contar na presença. Nulo enquanto não cruzou. Uma vez gravado, não volta a nulo.';

CREATE OR REPLACE VIEW v_presenca_aula_ao_vivo_sas_por_aluno AS
SELECT
    p.aluno_id,
    a.turma_sas,
    COALESCE(array_agg(p.aula_id ORDER BY p.aula_id) FILTER (WHERE p.entrou), '{}') AS entrou_em,
    COALESCE(array_agg(p.aula_id ORDER BY p.aula_id) FILTER (WHERE NOT p.entrou), '{}') AS nao_entrou_em,
    COALESCE(
        jsonb_object_agg(p.aula_id, g.assistida_em) FILTER (WHERE NOT p.entrou AND g.assistida_em IS NOT NULL),
        '{}'::jsonb
    ) AS gravacao_em
FROM presenca_aula_ao_vivo_sas p
JOIN aluno a ON a.id = p.aluno_id
LEFT JOIN progresso_gravacao_aula g ON g.aluno_id = p.aluno_id AND g.aula_id = p.aula_id
WHERE a.populacao = 'sas'
GROUP BY p.aluno_id, a.turma_sas;

COMMENT ON VIEW v_presenca_aula_ao_vivo_sas_por_aluno IS
    'A presença de cada aluno SAS nas aulas ao vivo, em dois arrays de aula_id: entrou_em e nao_entrou_em (docs/47 §14), e gravacao_em, aula_id → instante em que a gravação passou a contar, só entre as de nao_entrou_em (docs/50). Aula fora dos dois arrays = o aluno não foi chamado para ela. A turma é a do aluno (aluno.turma_sas), não a da aula. Fonte de GET /coordenacao-sas/frequencia e do observador.';

COMMIT;
