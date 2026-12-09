-- 0088 · As notas dos alunos SAS nos simulados de 2026 (docs/47 §13)
--
-- O aluno SAS não faz prova no Canvas. Os simulados de 2026 foram aplicados
-- numa plataforma de provas de fora, e as notas chegaram como planilhas
-- exportadas de lá (uma por versão de prova). Quem enche as tabelas é
-- `scripts/carregar_notas_sas.py`, a partir dessas planilhas, numa CARGA
-- ÚNICA. As respostas da coordenação SAS sobre as planilhas, de 08 e
-- 09/12/2026, estão no docs/47 §13.1.
--
-- Quatro decisões de forma, e o porquê de cada uma:
--
--   * Tabelas PRÓPRIAS, e não `simulado` e `nota`. Aquelas são do Ari de Sá e
--     são lidas sem filtro de população pelas estatísticas da coordenação
--     (docs/47 §8.4, §9.3): uma nota SAS ali entraria na média de turma do
--     Ari de Sá sem erro nenhum.
--
--   * "Faltou" é uma LINHA, e "não estava matriculado" é a FALTA de linha. A
--     planilha lista todo aluno da turma da prova, com nota ou com "Não
--     entregue"; quem entrou no programa depois do simulado não está nela.
--     Por isso o aluno que entrou em setembro não tem linha nos simulados de
--     abril a junho, e a tela diz "desde que entrou", e não "faltou".
--
--   * A nota é a da PLATAFORMA, e não acertos ÷ questões. No 4º e no 5º
--     simulados as questões de Inglês não valem todas o mesmo, e a nota da
--     plataforma difere da conta por acertos em até 0,1 por matéria. A nota
--     que o aluno viu lá é a que vale aqui; os acertos vêm ao lado, inteiros.
--
--   * Uma versão por simulado. Quando a coordenação reaplicou uma prova (a
--     "[Nova]" da plataforma, com o mesmo gabarito), as versões são juntadas
--     pela carga, e quem fez as duas fica com a nova (decisão da coordenação
--     SAS, 08/12/2026). `versoes` diz quantas foram juntadas.
--
-- Nenhum GRANT ao `sas_leitura`: o MCP da coordenação não lê estas tabelas.
--
-- ⚠️ Depois de aplicar: `docker compose restart postgrest`. Sem o PostgREST
-- reler o schema, as tabelas novas voltam 404 (CLAUDE.md, armadilha 1).

BEGIN;

CREATE TABLE simulado_sas (
    id                  uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    ano                 smallint NOT NULL,
    numero              smallint NOT NULL,
    nome_na_plataforma  text NOT NULL,
    versoes             smallint NOT NULL DEFAULT 1,
    aplicado_de         date NOT NULL,
    aplicado_ate        date NOT NULL,
    questoes            smallint NOT NULL,
    carregado_em        timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT simulado_sas_numero_do_ano UNIQUE (ano, numero),
    CONSTRAINT simulado_sas_numero_positivo CHECK (numero > 0),
    CONSTRAINT simulado_sas_versoes_positivo CHECK (versoes > 0),
    CONSTRAINT simulado_sas_periodo_em_ordem CHECK (aplicado_de <= aplicado_ate),
    CONSTRAINT simulado_sas_questoes_positivo CHECK (questoes > 0)
);

COMMENT ON TABLE simulado_sas IS
    'Simulados dos alunos SAS, aplicados numa plataforma de provas de fora do Canvas (docs/47 §13). Um por número e ano; as versões reaplicadas ("[Nova]") são juntadas pela carga. Carga única de scripts/carregar_notas_sas.py.';
COMMENT ON COLUMN simulado_sas.numero IS
    'O número do simulado no ano, como a plataforma o chama ("5° Simulado - ITA"). É a chave da carga, com o ano: rodar de novo atualiza a mesma linha.';
COMMENT ON COLUMN simulado_sas.nome_na_plataforma IS
    'O nome da atividade na planilha da versão original, para achar a prova na plataforma.';
COMMENT ON COLUMN simulado_sas.versoes IS
    'Quantas versões da prova a carga juntou. Mais de uma quando a coordenação reaplicou a mesma prova a quem não conseguiu fazer.';
COMMENT ON COLUMN simulado_sas.aplicado_de IS
    'Primeiro dia em que a prova abriu, em qualquer versão. O mês dele é o mês do simulado na tela do aluno.';
COMMENT ON COLUMN simulado_sas.aplicado_ate IS
    'Último dia em que a prova ficou aberta, em qualquer versão.';
COMMENT ON COLUMN simulado_sas.questoes IS
    'Questões da prova inteira (48 em 2026: 12 de Matemática, Física, Química e Inglês).';

CREATE TABLE resultado_simulado_sas (
    simulado_id  uuid NOT NULL REFERENCES simulado_sas(id) ON DELETE CASCADE,
    aluno_id     uuid NOT NULL REFERENCES aluno(id),
    situacao     text NOT NULL,
    nota         numeric(3,1),
    PRIMARY KEY (simulado_id, aluno_id),
    CONSTRAINT resultado_simulado_sas_situacao_valida CHECK (situacao IN ('fez', 'faltou')),
    -- Quem faltou não tem nota, e quem fez sempre tem: um zero de quem não
    -- abriu a prova é a confusão que `nota.computavel` resolve no Ari de Sá.
    CONSTRAINT resultado_simulado_sas_nota_so_de_quem_fez CHECK (
        (situacao = 'fez' AND nota IS NOT NULL) OR (situacao = 'faltou' AND nota IS NULL)
    ),
    CONSTRAINT resultado_simulado_sas_nota_de_0_a_10 CHECK (nota BETWEEN 0 AND 10)
);

-- A PK já serve a leitura por simulado; a aba Notas lê pelo aluno.
CREATE INDEX idx_resultado_simulado_sas_aluno ON resultado_simulado_sas (aluno_id);

COMMENT ON TABLE resultado_simulado_sas IS
    'Uma linha para cada aluno SAS que a plataforma listou no simulado: fez, com a nota, ou faltou (docs/47 §13). Sem linha, o aluno não estava no programa quando a prova foi aplicada. Só aluno com populacao = sas, garantido pela carga.';
COMMENT ON COLUMN resultado_simulado_sas.situacao IS
    'fez: entregou a prova, em qualquer versão. faltou: estava na lista da prova e não entregou ("Não entregue" ou "Não Iniciado" na planilha).';
COMMENT ON COLUMN resultado_simulado_sas.nota IS
    'A nota geral da plataforma, de 0 a 10 ("Nota Peso/10 Geral Final"). Nula se faltou.';

CREATE TABLE resultado_materia_simulado_sas (
    simulado_id  uuid NOT NULL,
    aluno_id     uuid NOT NULL,
    materia      text NOT NULL,
    acertos      smallint NOT NULL,
    questoes     smallint NOT NULL,
    nota         numeric(3,1) NOT NULL,
    PRIMARY KEY (simulado_id, aluno_id, materia),
    FOREIGN KEY (simulado_id, aluno_id)
        REFERENCES resultado_simulado_sas(simulado_id, aluno_id) ON DELETE CASCADE,
    CONSTRAINT resultado_materia_simulado_sas_materia_valida CHECK (
        materia IN ('Matemática', 'Física', 'Química', 'Inglês')
    ),
    CONSTRAINT resultado_materia_simulado_sas_acertos_cabem CHECK (
        questoes > 0 AND acertos BETWEEN 0 AND questoes
    ),
    CONSTRAINT resultado_materia_simulado_sas_nota_de_0_a_10 CHECK (nota BETWEEN 0 AND 10)
);

COMMENT ON TABLE resultado_materia_simulado_sas IS
    'Acertos e nota de cada matéria, só de quem fez o simulado (docs/47 §13). A plataforma chama Inglês de "Língua Inglesa".';
COMMENT ON COLUMN resultado_materia_simulado_sas.acertos IS
    'Questões certas na matéria. A prova é de múltipla escolha: a plataforma não deu crédito parcial em 2026, e a carga para se der.';
COMMENT ON COLUMN resultado_materia_simulado_sas.nota IS
    'A nota da matéria na plataforma, de 0 a 10 ("Nota Peso/10"). Pode diferir de acertos ÷ questões quando as questões têm peso diferente (Inglês no 4º e no 5º simulados de 2026).';

COMMIT;
