-- Passo 5: cria a tabela de sessões do gestor (autenticação por token opaco).
-- Conecte-se ao banco "cmms_test". Em qualquer outro banco, a trava abaixo
-- interrompe a execução. Tudo roda em uma transação: se algo falhar, nada fica.
-- Só o hash do token é guardado (token_hash); o token em si vai apenas no cookie.

BEGIN;

DO $$
BEGIN
    IF current_database() <> 'cmms_test' THEN
        RAISE EXCEPTION 'Banco errado: %. Conecte-se a cmms_test.', current_database();
    END IF;
END
$$;

CREATE TABLE public.sessions (
    id           INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id      INTEGER NOT NULL,
    token_hash   VARCHAR(64) NOT NULL,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    last_seen_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    expires_at   TIMESTAMPTZ NOT NULL,
    CONSTRAINT uq_sessions_token_hash UNIQUE (token_hash),
    CONSTRAINT fk_sessions_user FOREIGN KEY (user_id)
        REFERENCES public.users (id) ON DELETE CASCADE,
    CONSTRAINT ck_sessions_expires_after_created CHECK (expires_at > created_at)
);

CREATE INDEX idx_sessions_user ON public.sessions (user_id);

COMMIT;
