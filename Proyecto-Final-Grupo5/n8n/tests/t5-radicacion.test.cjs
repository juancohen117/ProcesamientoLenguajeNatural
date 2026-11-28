const assert = require('node:assert/strict');
const { execFileSync } = require('node:child_process');
const { randomUUID } = require('node:crypto');
const test = require('node:test');
const workflow = require('../workflow.json');

const baseUrl = process.env.JALECO_T5_URL;
const dbContainer = 'jaleco-t5-check-postgres-1';

test('only the filing webhook can reach the filing node', () => {
  const follow = (name, visited = new Set()) => {
    if (visited.has(name)) return visited;
    visited.add(name);
    for (const output of workflow.connections[name]?.main ?? []) {
      for (const target of output) follow(target.node, visited);
    }
    return visited;
  };
  const chat = follow('Webhook chat');
  const filing = follow('Webhook radicación');
  assert.ok(chat.has('Guardar borrador'));
  assert.ok(!chat.has('Radicar caso'));
  assert.ok(filing.has('Radicar caso'));
  assert.ok(!filing.has('Agente Jaleco'));
  assert.ok(!filing.has('Guardar borrador'));
});

function sql(query) {
  return execFileSync('docker', [
    'exec', dbContainer, 'psql', '-XAtq', '-v', 'ON_ERROR_STOP=1', '-U', 'postgres', '-d', 'jaleco', '-c', query,
  ], { encoding: 'utf8' }).trim();
}

async function post(endpoint, body) {
  const response = await fetch(new URL(`/webhook/${endpoint}`, baseUrl), {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-Jaleco-Key': process.env.N8N_WEBHOOK_KEY },
    body: JSON.stringify(body),
    signal: AbortSignal.timeout(90_000),
  });
  return { status: response.status, body: await response.json() };
}

const draftCount = () => Number(sql('SELECT count(*) FROM jaleco_cases.borradores'));
const caseCount = () => Number(sql('SELECT count(*) FROM jaleco_cases.casos'));
const uuid = /^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/;

test('published radicacion enforces consent, ownership, expiry and concurrent retries', {
  skip: !baseUrl,
  timeout: 240_000,
}, async () => {
  assert.ok(process.env.N8N_WEBHOOK_KEY);
  assert.equal(new URL(baseUrl).origin, 'http://127.0.0.1:35678',
    'Use the isolated jaleco-t5-check stack');
  const sessionId = randomUUID();
  const otherSession = randomUUID();
  const startCases = caseCount();
  const startDrafts = draftCount();

  async function prepare(chatInput) {
    const { status, body } = await post('jaleco-chat', { sessionId, chatInput });
    assert.equal(status, 200, body.output);
    assert.match(body.draft.draftId, uuid);
    assert.equal(body.assessment.category, 'retracto');
    assert.equal(body.assessment.deadline, '2026-11-23');
    return body;
  }
  const first = await prepare('Quiero devolver el pedido JS-101 porque cambié de opinión. Radícalo.');
  assert.equal(caseCount(), startCases);
  assert.equal(draftCount(), startDrafts + 1);
  const { draftId } = first.draft;
  const confirm = (overrides = {}) => post('jaleco-radicar', {
    sessionId, draftId, confirmed: true, ...overrides,
  });

  for (const confirmed of [false, 'true', undefined]) {
    const result = await confirm({ confirmed });
    assert.equal(result.status, 400);
    assert.equal(result.body.error.code, 'CONFIRMATION_REQUIRED');
  }
  for (const params of [{ sessionId: otherSession }, { draftId: randomUUID() }]) {
    const result = await confirm(params);
    assert.equal(result.status, 404);
    assert.equal(result.body.error.code, 'DRAFT_UNAVAILABLE');
  }
  assert.equal(caseCount(), startCases);

  // The seed's version stays available. A newer rule would change the deadline if filing recalculated.
  sql(`INSERT INTO jaleco.politicas (policy_id, version, category, effective_from, rule)
      SELECT policy_id, 2, category, DATE '2026-11-01', jsonb_set(rule, '{window,value}', '2'::jsonb)
      FROM jaleco.politicas WHERE policy_id = 'RETRACTO_CO' AND version = 1`);
  let created;
  try {
    const response = await confirm({ decision: 'elegible_preliminar', orderId: 'JS-999' });
    assert.equal(response.status, 201, response.body.output);
    created = response.body.case;
    assert.match(created.caseId, uuid);
    assert.equal(created.orderId, first.assessment.orderId);
    assert.equal(created.category, first.assessment.category);
    assert.equal(created.decision, first.assessment.decision);
    assert.match(created.createdAt, /^\d{4}-\d\d-\d\dT.+Z$/);
    assert.deepEqual(JSON.parse(sql(`SELECT d.assessment FROM jaleco_cases.borradores d
      JOIN jaleco_cases.casos c USING (draft_id) WHERE c.case_id = '${created.caseId}'`)), first.assessment);
  } finally {
    sql("DELETE FROM jaleco.politicas WHERE policy_id = 'RETRACTO_CO' AND version = 2 AND effective_from = DATE '2026-11-01'");
  }
  assert.equal(caseCount(), startCases + 1);

  const expire = id => sql(`UPDATE jaleco_cases.borradores
    SET created_at = now() - interval '31 minutes', expires_at = now() - interval '1 minute'
    WHERE draft_id = '${id}'`);
  expire(draftId);
  const retry = await confirm();
  assert.equal(retry.status, 200);
  assert.deepEqual(retry.body.case, created);
  assert.equal((await confirm({ sessionId: otherSession })).status, 404);

  // Additional fixtures isolate filing behavior from repeated model calls.
  const prepareFixture = () => {
    const id = sql(`SELECT jaleco_cases.preparar_borrador(session_id, assessment, evidence)
      FROM jaleco_cases.borradores WHERE draft_id = '${draftId}'`);
    assert.match(id, uuid);
    return id;
  };
  const parallelDraftId = prepareFixture();
  const responses = await Promise.all([
    confirm({ draftId: parallelDraftId }),
    confirm({ draftId: parallelDraftId }),
  ]);
  assert.deepEqual(responses.map(r => r.status).sort(), [200, 201]);
  assert.deepEqual(responses[0].body.case, responses[1].body.case);
  assert.equal(caseCount(), startCases + 2);

  const staleDraftId = prepareFixture();
  expire(staleDraftId);
  const rejected = await confirm({ draftId: staleDraftId });
  assert.equal(rejected.status, 404);
  assert.equal(rejected.body.error.code, 'DRAFT_UNAVAILABLE');
  assert.equal(caseCount(), startCases + 2);

  const lostDraftId = prepareFixture();
  // Simulate a client that never sees the successful response body.
  const firstAttempt = await fetch(new URL('/webhook/jaleco-radicar', baseUrl), {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-Jaleco-Key': process.env.N8N_WEBHOOK_KEY },
    body: JSON.stringify({ sessionId, draftId: lostDraftId, confirmed: true }),
    signal: AbortSignal.timeout(90_000),
  });
  assert.equal(firstAttempt.status, 201);
  await firstAttempt.body.cancel();
  const afterLoss = await confirm({ draftId: lostDraftId });
  assert.equal(afterLoss.status, 200);
  assert.equal(afterLoss.body.case.caseId, sql(
    `SELECT case_id FROM jaleco_cases.casos WHERE draft_id = '${lostDraftId}'`));
  assert.equal(caseCount(), startCases + 3);

  sql('REVOKE EXECUTE ON FUNCTION jaleco_cases.radicar_caso(uuid, uuid) FROM jaleco_filer');
  try {
    const unavailable = await confirm();
    assert.equal(unavailable.status, 503);
    assert.equal(unavailable.body.error.code, 'PERSISTENCE_UNAVAILABLE');
    assert.equal(caseCount(), startCases + 3);
  } finally {
    sql('GRANT EXECUTE ON FUNCTION jaleco_cases.radicar_caso(uuid, uuid) TO jaleco_filer');
  }
  console.log('T5 evidence', JSON.stringify({
    caseCounts: { baseline: startCases, blockedRequests: startCases, final: caseCount() },
    concurrentStatuses: responses.map(r => r.status).sort(),
    concurrentCase: responses[0].body.case,
  }));
});
