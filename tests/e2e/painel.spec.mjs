// Painel com os estados da compra e com o cancelamento de quem já entrou, nos atrasos padrão.
import { expect, test } from '@playwright/test';
import {
  ORGANIZER_A,
  buyOnApi,
  buyOnStorefront,
  cancel,
  checkIn,
  createDraft,
  edit,
  expectDashboard,
  expectError,
  expectWithin,
  listed,
  login,
  newPage,
  partnerApi,
  publish,
  register,
  requestPurchase,
  statusOnApi,
  statusOnStorefront,
  waitUntil,
} from './support.mjs';

test.describe.configure({ mode: 'parallel' });
test.setTimeout(90_000);

let api;
let name;

test.beforeEach(async ({ page, playwright, baseURL }) => {
  name = `Painel ${crypto.randomUUID()}`;
  api = await partnerApi(playwright, baseURL);
  await login(page, ORGANIZER_A);
});

test.afterEach(() => api.dispose());

test('sem vendas, em rascunho e publicado; a lotação editada muda as vagas', async ({ page }) => {
  const manageUrl = await createDraft(page, { name, capacity: 5, price: '100,00' });
  await expectDashboard(page, manageUrl, ['0', '0', '0', '5', 'R$ 0,00', '0']);
  await publish(page);
  await expectDashboard(page, manageUrl, ['0', '0', '0', '5', 'R$ 0,00', '0']);

  const { ticketId, at } = await buyOnApi(api, manageUrl, '0001');
  await expectWithin(() => statusOnApi(api, ticketId), 'confirmed', at, 5_000);
  await expectDashboard(page, manageUrl, ['1', '0', '0', '4', 'R$ 100,00', '0']);
  await edit(page, manageUrl, { Lotação: '8' });
  await expectDashboard(page, manageUrl, ['1', '0', '0', '7', 'R$ 100,00', '0']);
});

test('compra pendente, confirmada e recusada na vitrine', async ({ page, browser }) => {
  const manageUrl = await createDraft(page, { name, capacity: 3, price: '10,00' });
  await publish(page);
  const buyer = await newPage(browser);
  await register(buyer);

  const approved = await buyOnStorefront(buyer, manageUrl, '0003');
  const declined = await buyOnStorefront(buyer, manageUrl, '0002');
  await expectDashboard(page, manageUrl, ['0', '2', '0', '1', 'R$ 0,00', '0']);
  // O gateway leva ao menos 2 s: a leitura acima foi feita com os dois pendentes.
  expect(Date.now() - declined.at).toBeLessThan(2_000);

  await expectWithin(() => statusOnStorefront(buyer, declined.code), 'recusado', declined.at, 5_000);
  await expectDashboard(page, manageUrl, ['0', '1', '0', '2', 'R$ 0,00', '0']);
  await waitUntil(approved.at + 29_000);
  expect(await statusOnStorefront(buyer, approved.code)).toBe('pendente');
  await expectWithin(
    () => statusOnStorefront(buyer, approved.code),
    'confirmado',
    approved.at,
    40_000,
  );
  await expectDashboard(page, manageUrl, ['1', '0', '0', '2', 'R$ 10,00', '0']);
});

test('cancelar zera o painel, inclusive de quem já entrou', async ({ page }) => {
  const manageUrl = await createDraft(page, { name, capacity: 5, price: '100,00' });
  await publish(page);
  const late = await buyOnApi(api, manageUrl, '0003');
  const [entered, absent] = [
    await buyOnApi(api, manageUrl, '0001'),
    await buyOnApi(api, manageUrl, '0001'),
  ];
  for (const { ticketId, at } of [entered, absent]) {
    await expectWithin(() => statusOnApi(api, ticketId), 'confirmed', at, 5_000);
  }
  await checkIn(page, manageUrl, entered.code, 'Entrada liberada');
  await expectDashboard(page, manageUrl, ['2', '1', '1', '2', 'R$ 200,00', '0']);

  await cancel(page, manageUrl);
  expect(Date.now() - late.at).toBeLessThan(30_000);

  for (const instant of [0, late.at + 45_000]) {
    await waitUntil(instant);
    await expectDashboard(page, manageUrl, ['0', '0', '0', '0', 'R$ 0,00', '2']);
    expect(await statusOnApi(api, late.ticketId)).toBe('cancelled');
    expect(await statusOnApi(api, entered.ticketId)).toBe('refunded');
    expect(await statusOnApi(api, absent.ticketId)).toBe('refunded');
    expect(await listed(api, manageUrl)).toBeUndefined();
    await expectError(await requestPurchase(api, manageUrl, '0001'), 404, 'event_not_available');
    await expect(page.getByRole('region', { name: 'Check-in' })).toContainText('Evento cancelado');
    await expect(page.getByLabel('Código do ingresso')).toHaveCount(0);
    const answer = await page.request.post(`${manageUrl}/check-in`, {
      form: { code: absent.code },
    });
    expect(answer.status()).toBe(409);
    expect(await answer.text()).toContain('<strong>Evento cancelado</strong>');
  }
});
