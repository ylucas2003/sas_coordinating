-- 0086 · Senha da coordenação: a geração da sessão, que encerra sessões ao
-- trocar a senha, e o pedido de senha nova por e-mail (docs/48).
--
-- Duas coisas, que só fazem sentido juntas:
--
--   * `geracao_da_sessao` nas duas tabelas de conta da coordenação. A sessão é
--     um JWT de 8 h sem estado, então trocar a senha não tirava ninguém de
--     dentro. Agora toda troca sorteia uma geração nova, o token leva a geração
--     em que nasceu (claim `ger`), e `get_current_user` recusa o token de
--     geração velha (docs/48 §3). Nulo = a senha nunca foi trocada depois desta
--     migration, e todo token sem `ger` vale, como antes.
--
--     Geração, e não um carimbo de horário: o carimbo foi a primeira versão, e
--     a stack de verdade mostrou que um token emitido no MESMO segundo da troca
--     sobrevivia a ela, porque o `iat` do JWT é inteiro (docs/48 §3.3).
--     Igualdade não tem empate nem relógio.
--
--   * `pedido_nova_senha`: o "esqueci minha senha". Cada pedido leva DUAS
--     chaves, o link e o código de 6 dígitos, na mesma mensagem; usar uma
--     gasta o pedido e cancela a outra (docs/48 §5.3).
--
-- A cantina fica de fora por decisão de 04/12/2026 (docs/48 §1).

BEGIN;

ALTER TABLE usuario_coordenacao ADD COLUMN geracao_da_sessao text;
ALTER TABLE usuario_coordenacao_sas ADD COLUMN geracao_da_sessao text;

COMMENT ON COLUMN usuario_coordenacao.geracao_da_sessao IS
    'Sorteada a cada troca ou redefinição de senha (docs/48 §3). O token de sessão leva a geração em que nasceu (claim ger), e só vale se ela for a de agora. Nulo = nenhuma troca registrada; vale o token sem ger.';
COMMENT ON COLUMN usuario_coordenacao_sas.geracao_da_sessao IS
    'O mesmo de usuario_coordenacao.geracao_da_sessao. Na conta LIGADA (usuario_coordenacao_id), quem a sorteia é a troca da senha da conta do Ari de Sá, que é a senha desta pessoa nos dois lados.';

CREATE TABLE pedido_nova_senha (
    id                          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    usuario_coordenacao_id      uuid REFERENCES usuario_coordenacao(id) ON DELETE CASCADE,
    usuario_coordenacao_sas_id  uuid REFERENCES usuario_coordenacao_sas(id) ON DELETE CASCADE,
    hash_ficha                  text NOT NULL,
    hash_codigo                 text NOT NULL,
    tentativas                  integer NOT NULL DEFAULT 0,
    criado_em                   timestamptz NOT NULL DEFAULT now(),
    expira_em                   timestamptz NOT NULL,
    usado_em                    timestamptz,
    cancelado_em                timestamptz,
    -- Uma conta e só uma: as duas FKs, em vez de um par "tipo + id", são o que
    -- faz o banco garantir que a conta existe.
    CONSTRAINT pedido_nova_senha_uma_conta
        CHECK (num_nonnulls(usuario_coordenacao_id, usuario_coordenacao_sas_id) = 1),
    -- O mesmo número de `nova_senha.TENTATIVAS_POR_CODIGO`.
    CONSTRAINT pedido_nova_senha_tentativas CHECK (tentativas BETWEEN 0 AND 5)
);

CREATE UNIQUE INDEX idx_pedido_nova_senha_ficha ON pedido_nova_senha (hash_ficha);
CREATE INDEX idx_pedido_nova_senha_coordenacao
    ON pedido_nova_senha (usuario_coordenacao_id) WHERE usuario_coordenacao_id IS NOT NULL;
CREATE INDEX idx_pedido_nova_senha_coordenacao_sas
    ON pedido_nova_senha (usuario_coordenacao_sas_id) WHERE usuario_coordenacao_sas_id IS NOT NULL;
CREATE INDEX idx_pedido_nova_senha_criado_em ON pedido_nova_senha (criado_em);

COMMENT ON TABLE pedido_nova_senha IS
    'Pedidos de "esqueci minha senha" da coordenação (docs/48 §5). Só nasce linha para conta que existe e está ativa; o e-mail digitado não fica aqui. Pedido novo cancela os abertos da conta; pedidos com mais de 7 dias são apagados a cada pedido novo, e o histórico fica em evento_auditoria.';
COMMENT ON COLUMN pedido_nova_senha.hash_ficha IS
    'sha256 da ficha do link (32 bytes de secrets). Com essa entropia, hash sem chave basta.';
COMMENT ON COLUMN pedido_nova_senha.hash_codigo IS
    'HMAC do código de 6 dígitos preso ao id do pedido, com chave derivada da JWT_SECRET_KEY (app/nova_senha.py): o código só tem um milhão de valores, e sem a chave quem lesse o banco não o acha.';
COMMENT ON COLUMN pedido_nova_senha.tentativas IS
    'Tentativas de código gastas, num UPDATE condicional na contagem lida. Chegou a 5, o pedido não aceita mais código (o link continua valendo até vencer).';

COMMIT;
