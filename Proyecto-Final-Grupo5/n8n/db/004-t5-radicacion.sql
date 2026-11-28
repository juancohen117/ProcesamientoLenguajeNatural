\set ON_ERROR_STOP on
\getenv draft_password JALECO_DRAFT_PASSWORD
\getenv filing_password JALECO_FILING_PASSWORD

BEGIN;

SELECT 'CREATE ROLE ' || quote_ident(role_name) || ' NOLOGIN'
FROM (VALUES ('jaleco_case_owner'), ('jaleco_draft'), ('jaleco_filer')) AS required_roles(role_name)
WHERE NOT EXISTS (SELECT 1 FROM pg_catalog.pg_roles WHERE rolname = role_name)
\gexec

ALTER ROLE jaleco_draft LOGIN PASSWORD :'draft_password';
ALTER ROLE jaleco_filer LOGIN PASSWORD :'filing_password';
CREATE SCHEMA IF NOT EXISTS jaleco_cases AUTHORIZATION jaleco_case_owner;

SET LOCAL ROLE jaleco_case_owner;
REVOKE ALL ON SCHEMA jaleco_cases FROM PUBLIC;

CREATE TABLE IF NOT EXISTS jaleco_cases.borradores (
    draft_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id uuid NOT NULL,
    assessment jsonb NOT NULL CHECK (jsonb_typeof(assessment) = 'object'),
    evidence jsonb NOT NULL CHECK (jsonb_typeof(evidence) = 'array'),
    created_at timestamptz NOT NULL,
    expires_at timestamptz NOT NULL CHECK (expires_at > created_at)
);

CREATE TABLE IF NOT EXISTS jaleco_cases.casos (
    case_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    draft_id uuid NOT NULL UNIQUE REFERENCES jaleco_cases.borradores (draft_id),
    created_at timestamptz NOT NULL
);

CREATE OR REPLACE FUNCTION jaleco_cases.preparar_borrador(p_session_id uuid, p_assessment jsonb, p_evidence jsonb)
RETURNS uuid
LANGUAGE sql VOLATILE SECURITY DEFINER
SET search_path = pg_catalog, pg_temp
AS $function$
    INSERT INTO jaleco_cases.borradores (session_id, assessment, evidence, created_at, expires_at)
    VALUES (p_session_id, p_assessment, p_evidence, statement_timestamp(), statement_timestamp() + interval '30 minutes')
    RETURNING draft_id;
$function$;

CREATE OR REPLACE FUNCTION jaleco_cases.radicar_caso(p_session_id uuid, p_draft_id uuid)
RETURNS jsonb
LANGUAGE plpgsql VOLATILE SECURITY DEFINER
SET search_path = pg_catalog, pg_temp
AS $function$
DECLARE
    draft jaleco_cases.borradores%ROWTYPE;
    filed jaleco_cases.casos%ROWTYPE;
    outcome text := 'existing';
    filing_time timestamptz;
BEGIN
    SELECT d.* INTO draft
    FROM jaleco_cases.borradores AS d
    WHERE d.draft_id = p_draft_id AND d.session_id = p_session_id
    FOR UPDATE;

    IF NOT FOUND THEN
        RETURN jsonb_build_object('result', 'unavailable');
    END IF;

    SELECT c.* INTO filed FROM jaleco_cases.casos AS c WHERE c.draft_id = draft.draft_id;
    IF NOT FOUND THEN
        filing_time := clock_timestamp();
        IF draft.expires_at <= filing_time THEN
            RETURN jsonb_build_object('result', 'unavailable');
        END IF;

        INSERT INTO jaleco_cases.casos (draft_id, created_at)
        VALUES (draft.draft_id, filing_time)
        RETURNING * INTO filed;
        outcome := 'created';
    END IF;

    RETURN jsonb_build_object(
        'result', outcome,
        'case', jsonb_build_object(
            'caseId', filed.case_id,
            'orderId', draft.assessment->>'orderId',
            'category', draft.assessment->>'category',
            'decision', draft.assessment->>'decision',
            'createdAt', to_char(filed.created_at AT TIME ZONE 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS.MS"Z"')
        )
    );
END;
$function$;

REVOKE ALL ON FUNCTION jaleco_cases.preparar_borrador(uuid, jsonb, jsonb) FROM PUBLIC;
REVOKE ALL ON FUNCTION jaleco_cases.radicar_caso(uuid, uuid) FROM PUBLIC;
GRANT USAGE ON SCHEMA jaleco_cases TO jaleco_draft, jaleco_filer;
GRANT EXECUTE ON FUNCTION jaleco_cases.preparar_borrador(uuid, jsonb, jsonb) TO jaleco_draft;
GRANT EXECUTE ON FUNCTION jaleco_cases.radicar_caso(uuid, uuid) TO jaleco_filer;

COMMIT;
