# TASKS · Group 5 deliverables

For each completed task, record the commit, date, command or test steps, and observed result in `evidencias/`. Acceptance criteria are in [SPEC.md](SPEC.md).

| Status | Task | Criteria | Completion evidence |
| --- | --- | --- | --- |
| Completed in Juan's environment | T0 · Reference environment setup | Prerequisite for CA-08 | [Docker status](evidencias/T0_docker_ps.txt), [HTTP 200](evidencias/T0_status200.txt), and [credentials](evidencias/T0_credenciales.png). The request tested the course workflow. |
| Baseline ready | T1 · Repository structure and contract | CA-01–08 | [Local verification](evidencias/T1_estructura.md) of the delivery tree, baseline contract, Streamlit client, and presentation with its source file. |
| Completed locally | T2 · Reproducible environment and data | CA-03, CA-08 setup | [T2 verification](evidencias/T2_entorno_datos.md) records the pinned versions, seeded data, a live order lookup from Streamlit, and a repeat run on clean volumes. |
| Completed locally | T3 · Agent and sessions | CA-01–03 | [T3 verification](evidencias/T3_agente_sesiones.md) records session isolation, order lookups, and error handling. The [T4 verification](evidencias/T4_reglas_evidencia.md) records the live OpenRouter development suite and A/A/B run. The held-out CA-01 evaluation remains part of T6. |
| Completed locally | T4 · Rules and evidence | CA-03, CA-04 | [T4 verification](evidencias/T4_reglas_evidencia.md) records R1–R12, PostgreSQL migration and permissions, authenticated webhooks, and Streamlit verification with OpenRouter. |
| Completed locally | T5 · Case filing and retries | CA-05–07 | [T5 verification](evidencias/T5_radicacion.md) records consent, session ownership, expiration, concurrent retries, the immutable assessment, and the [receipt](evidencias/T5_constancia.pdf) generated from the stored case. |
| In progress | T6 · Evaluation and final presentation | CA-01–08 | [CA-01](evidencias/T6_ca01_metricas.md) reached macro-F1 1.000 on 32 classifiable cases and deferred 6 of 8 ambiguous cases. [Technical rehearsal and diagnosis](evidencias/T6_verificacion_demo.md) validate grounding, consent, filing and the Bogotá-time receipt. The [pilot protocol](evidencias/T6_piloto.md) and [demo script](evidencias/T6_guion_demo.md) are ready. Pending the final presentation, eight human pilot runs, the timed oral rehearsal and confirmation of the speaking assignments. |

T2 and client development can proceed in parallel using the T1 contract. T3–T5 integrate a withdrawal case that spans a public holiday before expanding coverage. T6 uses evidence collected from the integrated system.
