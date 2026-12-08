-- 0087 · As aulas ao vivo dos alunos SAS e quem entrou em cada uma (docs/47 §11)
--
-- O aluno SAS só tem aula online, em salas BigBlueButton dentro dos cursos do
-- Canvas. O Canvas não tem relatório de presença, mas cada sala guarda quem
-- entrou (`attendees`) e quem foi chamado e não entrou (`invitees`). Esta
-- migration dá lugar a esse dado no banco. Quem enche as tabelas é
-- `scripts/carregar_presenca_aulas_sas.py`, numa CARGA ÚNICA: decisão de
-- 08/12/2026, junto com "só gravar", sem tela por enquanto.
--
-- Três decisões de forma, e o porquê de cada uma:
--
--   * Uma linha por AULA, e não por sala do Canvas. Às vezes o professor abre
--     uma segunda sala para a mesma aula (a primeira travou, ou ele criou duas
--     sem querer), e os alunos se dividem entre elas. Contar cada sala como uma
--     aula dobraria a aula e partiria a presença. A sala que dá o nome à aula é
--     `canvas_conferencia_id`; as outras ficam em `salas_juntadas`.
--
--   * Presença é "entrou" ou "não entrou", com uma linha para cada aluno SAS
--     que a sala chamou. O Canvas não diz quanto tempo o aluno ficou: quem
--     entrou por um minuto conta igual a quem ficou a aula inteira. Aluno que
--     não tem linha numa aula não estava matriculado no curso quando a sala foi
--     criada; não é falta.
--
--   * `para_quem` diz para quem a aula foi dada, e não é a turma do aluno.
--     No 1º semestre cada turma tinha os seus cursos, e a aula é de uma turma.
--     No 2º semestre as turmas foram juntadas numa sala só, e a aula é das
--     duas. A turma do aluno continua em `aluno.turma_sas`, que é o que vale
--     (docs/47 §6.12): um aluno que o Canvas punha nos cursos da Turma 1 e a
--     planilha põe na Turma 2 tem presença em aula `turma_1`.
--
-- Nenhum GRANT ao `sas_leitura`: o MCP da coordenação não lê estas tabelas.
--
-- ⚠️ Depois de aplicar: `docker compose restart postgrest`. Sem o PostgREST
-- reler o schema, as tabelas novas voltam 404 (CLAUDE.md, armadilha 1).

BEGIN;

CREATE TABLE aula_ao_vivo_sas (
    id                     uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    canvas_conferencia_id  text NOT NULL UNIQUE,
    salas_juntadas         text[] NOT NULL DEFAULT '{}',
    canvas_curso_id        text NOT NULL,
    titulo                 text NOT NULL,
    materia                text,
    tipo                   text NOT NULL,
    para_quem              text NOT NULL,
    iniciada_em            timestamptz NOT NULL,
    encerrada_em           timestamptz,
    entraram_de_fora       integer NOT NULL DEFAULT 0,
    carregada_em           timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT aula_ao_vivo_sas_tipo_valido CHECK (
        tipo IN ('aula', 'tira_duvidas', 'resolucao_de_simulado', 'laboratorio_de_redacao')
    ),
    CONSTRAINT aula_ao_vivo_sas_para_quem_valido CHECK (
        para_quem IN ('turma_1', 'turma_2', 'as_duas_turmas', 'um_aluno')
    ),
    CONSTRAINT aula_ao_vivo_sas_materia_valida CHECK (
        materia IS NULL OR materia IN ('Matemática', 'Física', 'Química', 'Inglês', 'Redação')
    ),
    CONSTRAINT aula_ao_vivo_sas_entraram_de_fora_nao_negativo CHECK (entraram_de_fora >= 0)
);

CREATE INDEX idx_aula_ao_vivo_sas_iniciada_em ON aula_ao_vivo_sas (iniciada_em);

COMMENT ON TABLE aula_ao_vivo_sas IS
    'Aulas ao vivo (BigBlueButton, no Canvas) dos alunos SAS, uma linha por aula (docs/47 §11). Salas de teste em que nenhum aluno SAS entrou não entram. Carga única de scripts/carregar_presenca_aulas_sas.py.';
COMMENT ON COLUMN aula_ao_vivo_sas.canvas_conferencia_id IS
    'id da sala (conferência) no Canvas que dá o nome à aula: a que teve mais alunos SAS. É a chave da carga: rodar de novo atualiza a mesma linha.';
COMMENT ON COLUMN aula_ao_vivo_sas.salas_juntadas IS
    'Outras salas do Canvas que eram a MESMA aula: mesmo curso, mesmo dia e mesmo título, ou juntadas à mão quando o título diferia (o script diz quais e por quê). A presença da aula soma as salas.';
COMMENT ON COLUMN aula_ao_vivo_sas.materia IS
    'Matéria do curso; no curso Preparatório (581), que tem todas, vem do título. Nulo quando o título não diz.';
COMMENT ON COLUMN aula_ao_vivo_sas.tipo IS
    'Pelo título da sala: tira_duvidas, resolucao_de_simulado, laboratorio_de_redacao (sessão de um aluno só) ou aula.';
COMMENT ON COLUMN aula_ao_vivo_sas.para_quem IS
    'Para quem a aula foi dada: turma_1 ou turma_2 (1º semestre, um curso por turma), as_duas_turmas (2º semestre e curso Preparatório, sala única) ou um_aluno (laboratório de redação). Não é a turma do aluno: essa é aluno.turma_sas.';
COMMENT ON COLUMN aula_ao_vivo_sas.entraram_de_fora IS
    'Quantas contas entraram e não são aluno SAS: professor, monitora, e quem fez o 1º semestre e não está na planilha da coordenação.';

CREATE TABLE presenca_aula_ao_vivo_sas (
    aula_id   uuid NOT NULL REFERENCES aula_ao_vivo_sas(id) ON DELETE CASCADE,
    aluno_id  uuid NOT NULL REFERENCES aluno(id),
    entrou    boolean NOT NULL,
    PRIMARY KEY (aula_id, aluno_id)
);

-- A PK já serve a leitura por aula; a frequência de um aluno lê pelo aluno.
CREATE INDEX idx_presenca_aula_ao_vivo_sas_aluno ON presenca_aula_ao_vivo_sas (aluno_id);

COMMENT ON TABLE presenca_aula_ao_vivo_sas IS
    'Uma linha para cada aluno SAS que a sala chamou: entrou ou não entrou (docs/47 §11). Sem duração: o Canvas não a dá. Só aluno com populacao = sas, garantido pela carga.';
COMMENT ON COLUMN presenca_aula_ao_vivo_sas.entrou IS
    'Verdadeiro se o aluno entrou em alguma sala da aula, por qualquer tempo. Falso se a sala o chamou e ele não entrou.';

COMMIT;
