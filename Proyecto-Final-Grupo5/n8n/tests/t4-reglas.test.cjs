const { execFileSync } = require('node:child_process');
const { resolve } = require('node:path');
const assert = require('node:assert/strict');
const test = require('node:test');
const workflow = require('../workflow.json');

const nodo = name => workflow.nodes.find(node => node.name === name);
const MARCA = '// ==== Nodo de n8n';

// Carga la parte pura de "Evaluar solicitud" (todo lo que está antes de la marca).
function cargarMotor() {
  const code = nodo('Evaluar solicitud').parameters.jsCode;
  const corte = code.indexOf(MARCA);
  assert.ok(corte > 0, 'Evaluar solicitud debe separar la función pura del nodo con la marca');
  return new Function(`${code.slice(0, corte)}\nreturn { evaluar, redactar, fechaBogota };`)();
}
const { evaluar, redactar, fechaBogota } = cargarMotor();

function runCode(name, item, earlierNodes = {}) {
  const run = new Function('$input', '$', nodo(name).parameters.jsCode);
  return run({ first: () => ({ json: item }) }, ref => ({ first: () => ({ json: earlierNodes[ref] }) }))[0].json;
}

const hoyBogota = () => new Intl.DateTimeFormat('en-CA', {
  timeZone: 'America/Bogota', year: 'numeric', month: '2-digit', day: '2-digit',
}).format(new Date());

// Seed de init.sql. JS-900 y JS-901 son sintéticos y solo existen en esta prueba.
const PEDIDOS = {
  'JS-101': {"orderId": "JS-101", "sku": "BAL-01", "productName": "Balón de entrenamiento", "channel": "online", "deliveredOn": "2026-11-13", "warrantyMonths": 12, "requiresSerial": false},
  'JS-102': {"orderId": "JS-102", "sku": "CRO-02", "productName": "Cronómetro deportivo", "channel": "online", "deliveredOn": "2026-11-12", "warrantyMonths": 12, "requiresSerial": true},
  'JS-103': {"orderId": "JS-103", "sku": "CAM-M", "productName": "Camiseta de entrenamiento M", "channel": "tienda", "deliveredOn": "2026-11-14", "warrantyMonths": 6, "requiresSerial": false},
  'JS-104': {"orderId": "JS-104", "sku": "KIT-04", "productName": "Kit de bandas elásticas", "channel": "online", "deliveredOn": "2026-11-17", "warrantyMonths": 12, "requiresSerial": false},
  'JS-900': {"orderId": "JS-900", "sku": "SIN-00", "productName": "Pedido sintético anterior a la política", "channel": "online", "deliveredOn": "2025-12-20", "warrantyMonths": 12, "requiresSerial": false},
  'JS-901': {"orderId": "JS-901", "sku": "SIN-01", "productName": "Pedido sintético de fin de mes", "channel": "online", "deliveredOn": "2026-08-31", "warrantyMonths": 6, "requiresSerial": false},
};
const POLITICAS = [
  {"policyId": "RETRACTO_CO", "version": 1, "category": "retracto", "effectiveFrom": "2026-01-01", "rule": {"mode": "deadline", "channel": "online", "startField": "deliveredOn", "window": {"value": 5, "unit": "business_days"}, "source": "Ley 1480 de 2011, artículo 47"}},
  {"policyId": "CAMBIO_JALECO", "version": 1, "category": "cambio_talla", "effectiveFrom": "2026-01-01", "rule": {"mode": "deadline", "startField": "deliveredOn", "window": {"value": 30, "unit": "calendar_days"}, "source": "Política comercial ficticia de Jaleco"}},
  {"policyId": "GARANTIA_JALECO", "version": 1, "category": "defecto", "effectiveFrom": "2026-01-01", "rule": {"mode": "order_warranty", "startField": "deliveredOn", "warrantyField": "warrantyMonths", "serialField": "requiresSerial", "source": "Ley 1480 de 2011, artículos 7 a 11"}},
  {"policyId": "INCOMPLETO_JALECO", "version": 1, "category": "pedido_incompleto", "effectiveFrom": "2026-01-01", "rule": {"mode": "human_review", "source": "Política comercial ficticia de Jaleco"}},
];
const FESTIVOS = [
  { holidayDate: '2026-11-02', holidayName: 'Todos los Santos' },
  { holidayDate: '2026-11-16', holidayName: 'Independencia de Cartagena' },
  { holidayDate: '2026-12-08', holidayName: 'Inmaculada Concepción' },
  { holidayDate: '2026-12-25', holidayName: 'Navidad' },
];

function dictamen(category, orderId, assessedOn) {
  return evaluar({ category, order: PEDIDOS[orderId], policies: POLITICAS, holidays: FESTIVOS, assessedOn, clock: 'fixed' });
}

// Resultados esperados de PLAN.md (R1-R12), calculados aparte con eval/oraculo_t4.py.
const oraculo = resolve(__dirname, '../../eval/oraculo_t4.py');
const CASOS = JSON.parse(execFileSync(process.env.PYTHON ?? 'python3', [oraculo, '--json'], {
  encoding: 'utf8',
})).map(({ id, input, expected }) => [id, input.category, input.orderId, input.assessedOn, expected]);

test('R1-R12 reproducen los resultados esperados del contrato', () => {
  for (const [id, category, orderId, assessedOn, esperado] of CASOS) {
    assert.deepEqual(dictamen(category, orderId, assessedOn).assessment, esperado, id);
  }
});

test('el texto visible sale del dictamen y coincide con el ejemplo del contrato', () => {
  const r1 = dictamen('retracto', 'JS-101', '2026-11-23');
  assert.equal(redactar(r1.assessment, PEDIDOS['JS-101'], r1.politica),
    'El pedido JS-101 (Balón de entrenamiento) se entregó el 2026-11-13. Para retracto aplica RETRACTO_CO v1 ' +
    '(Ley 1480 de 2011, artículo 47): 5 días hábiles, hasta el 2026-11-23, sin contar el festivo del 2026-11-16. ' +
    'Con fecha 2026-11-23, la solicitud es elegible de forma preliminar.');
  for (const [id, category, orderId, assessedOn] of CASOS) {
    const { assessment, politica } = dictamen(category, orderId, assessedOn);
    const texto = redactar(assessment, PEDIDOS[orderId], politica);
    assert.ok(texto.startsWith(`El pedido ${orderId} (`) && !texto.includes('undefined'), id);
  }
});

test('las invariantes del contrato se cumplen en 500 días de evaluación', () => {
  const inicio = Date.UTC(2026, 10, 1);
  for (const category of ['cambio_talla', 'defecto', 'pedido_incompleto', 'retracto']) {
    for (const orderId of Object.keys(PEDIDOS)) {
      for (let k = 0; k < 500; k += 1) {
        const assessedOn = new Date(inicio + k * 86400000).toISOString().slice(0, 10);
        const { assessment: a, festivos } = dictamen(category, orderId, assessedOn);
        const caso = `${category} ${orderId} ${assessedOn}`;
        const conPlazo = ['elegible_preliminar', 'fuera_de_plazo_preliminar', 'evidencia_pendiente'].includes(a.decision);
        assert.equal(a.deadline !== null, conPlazo, caso);
        assert.equal(a.term !== null, conPlazo, caso);
        assert.equal(a.missingEvidence.length > 0, a.decision === 'evidencia_pendiente', caso);
        assert.equal(a.policyId === null, a.reasonCode === 'sin_politica_vigente', caso);
        assert.deepEqual(festivos.map(f => f.holidayDate), a.holidaysApplied, caso);
        for (const fecha of a.holidaysApplied) {
          const dia = new Date(`${fecha}T00:00:00Z`).getUTCDay();
          assert.ok(a.term.unit === 'business_days' && dia > 0 && dia < 6, caso);
          assert.ok(fecha > a.referenceDate && fecha <= a.deadline, caso);
        }
      }
    }
  }
});

test('evalua segun la fecha civil de Bogota al cruzar medianoche', () => {
  assert.equal(fechaBogota(new Date('2026-11-24T04:59:59Z')), '2026-11-23');
  assert.equal(fechaBogota(new Date('2026-11-24T05:00:00Z')), '2026-11-24');
});

test('elige la politica vigente al entregar y exige cobertura del calendario', () => {
  const order = PEDIDOS['JS-101'];
  const v1 = POLITICAS[0];
  const v2 = { ...v1, version: 2, effectiveFrom: '2026-11-14' };
  const policies = [v2, v1];
  const input = { category: 'retracto', order, policies, holidays: FESTIVOS, assessedOn: '2026-11-23', clock: 'fixed' };
  assert.equal(evaluar(input).assessment.policyVersion, 1);
  assert.equal(evaluar({ ...input, order: { ...order, deliveredOn: '2026-11-14' } }).assessment.policyVersion, 2);
  const fuera = evaluar({ ...input, order: { ...order, deliveredOn: '2026-12-29' }, assessedOn: '2026-12-30' }).assessment;
  assert.equal(fuera.decision, 'revision_humana');
  assert.equal(fuera.reasonCode, 'datos_incompletos');
  assert.equal(fuera.deadline, null);
  assert.equal(fuera.term, null);
  assert.deepEqual(fuera.holidaysApplied, []);
});

test('el nodo agrega el dictamen, la política y los festivos a la respuesta', () => {
  const order = PEDIDOS['JS-101'];
  const previo = {
    status: 200,
    body: { output: 'texto de T3', evidence: [{ source: 'pedidos', recordId: 'JS-101', data: order }], draft: null,
      classification: { category: 'retracto' }, assessment: null },
    evaluar: { category: 'retracto', order },
  };
  const fila = {
    politicas: POLITICAS.filter(p => p.category === 'retracto'),
    festivos: FESTIVOS.filter(f => f.holidayDate > order.deliveredOn),
  };
  const hoy = hoyBogota();
  const result = runCode('Evaluar solicitud', fila, { 'Formar respuesta verificada': previo });
  const esperado = evaluar({ category: 'retracto', order, policies: fila.politicas, holidays: fila.festivos, assessedOn: hoy, clock: 'system' });
  assert.equal(result.status, 200);
  assert.deepEqual(Object.keys(result.body), ['output', 'evidence', 'draft', 'classification', 'assessment']);
  assert.deepEqual(result.body.assessment, esperado.assessment);
  assert.equal(result.body.output, redactar(esperado.assessment, order, esperado.politica));
  assert.deepEqual(result.body.evidence.map(item => `${item.source}:${item.recordId}`),
    ['pedidos:JS-101', 'politicas:RETRACTO_CO@1', 'festivos:2026-11-16']);
  assert.equal(result.body.draft, null);
  assert.equal(Object.hasOwn(result.body, 'evaluar'), false);
});

test('sin datos de políticas la respuesta es 503 DATA_SOURCE_UNAVAILABLE', () => {
  const previo = { body: { evidence: [], classification: { category: 'retracto' } }, evaluar: { category: 'retracto', order: PEDIDOS['JS-101'] } };
  const result = runCode('Evaluar solicitud', { politicas: null, festivos: [] }, { 'Formar respuesta verificada': previo });
  assert.equal(result.status, 503);
  assert.equal(result.body.error.code, 'DATA_SOURCE_UNAVAILABLE');
  assert.equal(runCode('Responder falla de políticas', {}).body.error.code, 'DATA_SOURCE_UNAVAILABLE');
});

test('Formar respuesta verificada marca para evaluar solo las cuatro categorías', () => {
  const data = PEDIDOS['JS-101'];
  const agente = category => ({
    output: JSON.stringify({ category }),
    intermediateSteps: [{ action: { tool: 'consultar_pedido' }, observation: JSON.stringify([{ status: 'found', orderId: 'JS-101', data }]) }],
  });
  const contexto = { 'Resolver contexto del pedido': { orderId: 'JS-101', origin: 'current' } };
  const valido = runCode('Formar respuesta verificada', agente('retracto'), contexto);
  assert.deepEqual(valido.evaluar, { category: 'retracto', order: data });
  assert.equal(valido.body.assessment, null);
  const otro = runCode('Formar respuesta verificada', agente('sin_clasificar'), contexto);
  assert.equal(Object.hasOwn(otro, 'evaluar'), false);
  assert.equal(otro.body.assessment, null);
});

test('el cableado pasa por la lectura parametrizada y el motor, sin credenciales en el export', () => {
  const destinos = (desde, salida = 0) => (workflow.connections[desde]?.main?.[salida] ?? []).map(c => c.node);
  assert.deepEqual(destinos('Formar respuesta verificada'), ['¿Evaluar dictamen?']);
  assert.deepEqual(destinos('¿Evaluar dictamen?', 0), ['Leer política y festivos']);
  assert.deepEqual(destinos('¿Evaluar dictamen?', 1), ['Responder JSON']);
  assert.deepEqual(destinos('Leer política y festivos', 0), ['Evaluar solicitud']);
  assert.deepEqual(destinos('Leer política y festivos', 1), ['Responder falla de políticas']);
  assert.deepEqual(destinos('Evaluar solicitud'), ['¿Preparar borrador?']);
  assert.deepEqual(destinos('Responder falla de políticas'), ['Responder JSON']);
  const lectura = nodo('Leer política y festivos');
  assert.equal(lectura.onError, 'continueErrorOutput');
  assert.match(lectura.parameters.query, /WHERE category = \$1/);
  assert.match(lectura.parameters.query, /WHERE holiday_date > \$2::date/);
  assert.equal(lectura.parameters.options.queryReplacement, '={{ [$json.evaluar.category, $json.evaluar.order.deliveredOn] }}');
  assert.ok(workflow.nodes.every(node => !node.credentials));
});
