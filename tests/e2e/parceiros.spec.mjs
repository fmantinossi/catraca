import { execFileSync } from 'node:child_process';
import { expect, test } from '@playwright/test';

const KEY = process.env.PARTNER_API_KEY || 'catraca-parceiro-dev';
const EVENTS = '/api/partner/events';
const APPROVED = '4000000000000001';
const APPROVED_LATE = '4000000000000003';
const DECLINED = '4000000000000002';

// Contexto HTTP sem os cookies do navegador, como um sistema externo.
let api;
let name;

const fact = (scope, term) => scope.locator(`dt:text-is("${term}") + dd`);
const publicUrl = (manageUrl) => manageUrl.replace('/organizador', '');
const eventId = (manageUrl) => manageUrl.split('/').at(-1);

async function login(page, email) {
  await page.goto('/entrar');
  await page.getByLabel('E-mail').fill(email);
  await page.getByLabel('Senha').fill('catraca123');
  await page.getByRole('button', { name: 'Entrar' }).click();
  await expect(page.getByRole('button', { name: 'Sair' })).toBeVisible();
}

// Cria um rascunho de R$ 100,00 e devolve o endereço da gestão. Exige sessão de organizador.
async function createDraft(page, capacity) {
  await page.goto('/organizador');
  await page.getByRole('link', { name: 'Novo evento' }).click();
  await page.getByLabel('Nome').fill(name);
  await page.getByLabel('Início').fill('2090-05-10T21:30');
  await page.getByLabel('Local', { exact: true }).fill('Bar do Zé');
  await page.getByLabel('Lotação').fill(capacity);
  await page.getByLabel('Preço').fill('100,00');
  await page.getByRole('button', { name: 'Criar rascunho' }).click();
  await expect(fact(page, 'Estado')).toHaveText('Rascunho');
  return page.url();
}

async function publish(page, capacity) {
  const manageUrl = await createDraft(page, capacity);
  await page.getByRole('button', { name: 'Publicar' }).click();
  await expect(fact(page, 'Estado')).toHaveText('Publicado');
  return manageUrl;
}

async function listed(id) {
  const response = await api.get(EVENTS);
  expect(response.status()).toBe(200);
  return (await response.json()).find((event) => event.id === id);
}

const purchase = (id, cardNumber) =>
  api.post(`${EVENTS}/${id}/purchases`, { data: { buyerEmail: 'ana@example.com', cardNumber } });

async function expectError(response, status, error) {
  expect(response.status()).toBe(status);
  expect(await response.json()).toEqual({ error });
}

async function expectTicketSoon(ticketId, status) {
  await expect(async () => {
    const ticket = await (await api.get(`/api/partner/tickets/${ticketId}`)).json();
    expect(ticket.status).toBe(status);
  }).toPass({ timeout: 6_000, intervals: [200] });
}

test.beforeEach(async ({ page, playwright, baseURL }) => {
  name = `Show ${crypto.randomUUID()}`;
  api = await playwright.request.newContext({ baseURL, extraHTTPHeaders: { 'X-Api-Key': KEY } });
  await login(page, 'organizador.a@catraca.test');
});

test.afterEach(() => api.dispose());

test('publicar e editar na gestão aparecem na API', async ({ page }) => {
  const id = eventId(await createDraft(page, '2'));
  expect(await listed(id)).toBeUndefined();
  await expectError(await purchase(id, APPROVED), 404, 'event_not_available');

  await page.getByRole('button', { name: 'Publicar' }).click();
  await expect(fact(page, 'Estado')).toHaveText('Publicado');
  const startsAt = '2090-05-10T21:30:00-03:00';
  expect(await listed(id)).toEqual({ id, name, startsAt, priceCents: 10_000, availableSeats: 2 });

  await page.getByLabel('Lotação').fill('3');
  await page.getByLabel('Preço').fill('150,00');
  await page.getByRole('button', { name: 'Salvar' }).click();
  await expect(fact(page, 'Lotação')).toHaveText('3');
  expect(await listed(id)).toEqual({ id, name, startsAt, priceCents: 15_000, availableSeats: 3 });
});

test('compra na vitrine reduz as vagas da API', async ({
  page,
  browser,
}) => {
  const manageUrl = await publish(page, '2');
  const id = eventId(manageUrl);
  const participant = await (await browser.newContext()).newPage();
  await login(participant, 'participante@catraca.test');

  await participant.goto(publicUrl(manageUrl));
  await participant.getByLabel('Número do cartão').fill(APPROVED);
  await participant.getByRole('button', { name: 'Comprar' }).click();
  await expect(participant).toHaveURL(/\/meus-ingressos$/);

  expect((await listed(id)).availableSeats).toBe(1);
});

test('compra pela API esgota a vitrine', async ({ page, browser }) => {
  const manageUrl = await publish(page, '1');
  const id = eventId(manageUrl);

  const response = await purchase(id, APPROVED_LATE);

  expect(response.status()).toBe(202);
  const bought = await response.json();
  expect(bought).toEqual({
    ticketId: expect.any(String),
    code: expect.stringMatching(/^[A-HJKMNP-Z2-9]{8}$/),
    status: 'pending',
  });
  expect(await (await api.get(`/api/partner/tickets/${bought.ticketId}`)).json()).toEqual({
    ...bought,
    eventId: id,
    checkedIn: false,
  });
  expect((await listed(id)).availableSeats).toBe(0);
  await expectError(await purchase(id, APPROVED), 409, 'sold_out');
  const visitor = await (await browser.newContext()).newPage();
  await visitor.goto(publicUrl(manageUrl));
  await expect(visitor.getByText('Ingressos esgotados')).toBeVisible();
});

test('a recusa do cartão devolve a vaga, e a aprovação a mantém', async ({ page }) => {
  const id = eventId(await publish(page, '1'));

  const declined = await (await purchase(id, DECLINED)).json();
  expect((await listed(id)).availableSeats).toBe(0);
  await expectTicketSoon(declined.ticketId, 'declined');
  expect((await listed(id)).availableSeats).toBe(1);

  const approved = await (await purchase(id, APPROVED)).json();
  await expectTicketSoon(approved.ticketId, 'confirmed');
  expect((await listed(id)).availableSeats).toBe(0);
});

test('sem a chave, nada é revelado; os erros são sempre JSON', async ({ request }) => {
  for (const headers of [{}, { 'X-Api-Key': 'errada' }]) {
    await expectError(await request.get(EVENTS, { headers }), 401, 'unauthorized');
    await expectError(
      await request.post(`${EVENTS}/abc/purchases`, { headers, data: '{' }),
      401,
      'unauthorized',
    );
    await expectError(
      await request.get('/api/partner/tickets/abc', { headers }),
      401,
      'unauthorized',
    );
  }
  await expectError(await api.post(`${EVENTS}/abc/purchases`), 422, 'invalid_request');
  await expectError(await purchase('abc', APPROVED), 404, 'event_not_available');
  await expectError(await api.get('/api/partner/tickets/abc'), 404, 'ticket_not_found');
});

test('30 compras simultâneas vendem exatamente a lotação', async ({ page, baseURL }) => {
  test.setTimeout(180_000);
  for (let round = 1; round <= 10; round += 1) {
    name = `Rajada ${round} ${crypto.randomUUID()}`;
    const id = eventId(await publish(page, '5'));
    const body = JSON.stringify({ buyerEmail: 'ana@example.com', cardNumber: APPROVED });
    const curl = ['curl', '-s', '-o', '/dev/null', '-w', '%{http_code}\\n', '-X', 'POST'];
    const headers = ['-H', `X-Api-Key: ${KEY}`, '-H', 'Content-Type: application/json'];
    const output = execFileSync(
      'xargs',
      ['-P', '30', '-I{}', ...curl, ...headers, '-d', body, `${baseURL}${EVENTS}/${id}/purchases`],
      { input: Array.from({ length: 30 }, (_, i) => `${i}\n`).join(''), encoding: 'utf8' },
    );

    const statuses = output.trim().split('\n').sort();
    expect(statuses).toEqual([...Array(5).fill('202'), ...Array(25).fill('409')]);
    expect((await listed(id)).availableSeats).toBe(0);
  }
});
