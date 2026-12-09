-- Reverte a 0088. As notas carregadas se perdem, mas continuam nas planilhas
-- da plataforma de provas (fora do git): rodar a carga de novo depois de
-- reaplicar a 0088 refaz tudo. Sem as tabelas, a rota `GET /me/notas` volta
-- erro, e a aba Notas do aluno SAS mostra a mensagem de erro.

BEGIN;

DROP TABLE IF EXISTS resultado_materia_simulado_sas;
DROP TABLE IF EXISTS resultado_simulado_sas;
DROP TABLE IF EXISTS simulado_sas;

COMMIT;
