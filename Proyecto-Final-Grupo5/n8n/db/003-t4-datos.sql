\set ON_ERROR_STOP on

-- Se aplica al inicializar un volumen o al actualizar un volumen anterior a T4.
-- Se puede correr más de una vez: no duplica festivos ni cambia plazos.
BEGIN;

INSERT INTO jaleco.festivos (holiday_date, holiday_name)
VALUES
    ('2026-11-02', 'Todos los Santos'),
    ('2026-12-08', 'Inmaculada Concepción'),
    ('2026-12-25', 'Navidad')
ON CONFLICT (holiday_date) DO NOTHING;

-- Solo agrega la cita que muestra el dictamen; no cambia plazos ni condiciones.
UPDATE jaleco.politicas
SET rule = rule || '{"source":"Ley 1480 de 2011, artículos 7 a 11"}'::jsonb
WHERE policy_id = 'GARANTIA_JALECO' AND version = 1 AND NOT rule ? 'source';

UPDATE jaleco.politicas
SET rule = rule || '{"source":"Política comercial ficticia de Jaleco"}'::jsonb
WHERE policy_id = 'INCOMPLETO_JALECO' AND version = 1 AND NOT rule ? 'source';

COMMIT;
