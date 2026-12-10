-- Passo 6: coluna "active" em technicians (desativar em vez de excluir).
-- Mesmo padrão de machines, subsets e technical_functions.
-- Conecte-se ao banco "cmms_test". Em qualquer outro banco, a trava abaixo
-- interrompe a execução. Tudo roda em uma transação: se algo falhar, nada fica.

BEGIN;

DO $$
BEGIN
    IF current_database() <> 'cmms_test' THEN
        RAISE EXCEPTION 'Banco errado: %. Conecte-se a cmms_test.', current_database();
    END IF;
END
$$;

ALTER TABLE public.technicians
    ADD COLUMN active BOOLEAN NOT NULL DEFAULT TRUE;

COMMIT;
