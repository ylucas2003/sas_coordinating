-- Reverte a 0092. As linhas se perdem, mas os arquivos continuam no Storage
-- (`simulados-produzidos/`) e na pasta de origem (livros-rag/simulados/):
-- rodar a carga de novo depois de reaplicar a 0092 refaz tudo. Sem as
-- tabelas, `GET /simulados-produzidos` volta erro, e o card da Administração
-- mostra a frase de vazio.

BEGIN;

DROP TABLE IF EXISTS simulado_produzido_questao;
DROP TABLE IF EXISTS simulado_produzido;

COMMIT;
