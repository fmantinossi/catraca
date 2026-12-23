// O produto inteiro, do rascunho ao cancelamento e à rajada, com os atrasos padrão do gateway.
// Dois eventos correm juntos: enquanto a recusa lenta do primeiro não chega, o segundo é
// vendido e cancelado. Cada verificação tem o próprio prazo, contado do instante da ação.
import { expect, test } from '@playwright/test';
import {
  EVENTS,
  ORGANIZER_A,
  ORGANIZER_B,
  PARTICIPANT,
  buyOnApi,
  buyOnStorefront,
  cancel,
  card,
  checkIn,
  createDraft,
  edit,
  eventId,
  expectDashboard,
  expectError,
  expectWithin,
  fact,
  listed,
  login,
  newPage,
  partnerApi,
  publicUrl,
  publish,
  register,
  requestPurchase,
  statusOnApi,
  statusOnStorefront,
  submitNewEvent,
  waitUntil,
} from './support.mjs';

const TAG = crypto.randomUUID();
const MAIN = `Principal ${TAG}`;
const DOOMED = `Cancelado ${TAG}`;

// Ontem, no formato do campo, em São Paulo.
const yesterday = () =>
  new Date(Date.now() - 24 * 60 * 60 * 1000)
    .toLocaleString('sv-SE', {
      timeZone: 'America/Sao_Paulo',
      dateStyle: 'short',
      timeStyle: 'short',
    })
    .replace(' ', 'T');

test('fluxo completo', async ({ page, browser, playwright, request, baseURL }) => {
  test.setTimeout(150_000);
  const api = await partnerApi(playwright, baseURL);
  const visitor = await newPage(browser);
  const buyer = await newPage(browser);
  await login(page, ORGANIZER_A);
  let main;
  let declinedLate;
  let mainTickets;

  await test.step('rascunho fica fora da vitrine e da API; data de ontem é rejeitada', async () => {
    main = await createDraft(page, { name: MAIN, capacity: 2, price: '100,00' });
    await visitor.goto('/');
    await expect(visitor.getByRole('heading', { level: 1 })).toBeVisible();
    await expect(visitor.getByText(MAIN)).toHaveCount(0);
    expect((await visitor.goto(publicUrl(main))).status()).toBe(404);
    expect(await listed(api, main)).toBeUndefined();
    await expectError(await requestPurchase(api, main, '0001'), 404, 'event_not_available');

    const late = `Ontem ${TAG}`;
    await submitNewEvent(page, { name: late, startsAt: yesterday(), capacity: 2, price: '100,00' });
    await expect(page.getByText('A data de início precisa estar no futuro')).toBeVisible();
    await page.goto('/organizador');
    await expect(page.getByText(MAIN)).toBeVisible();
    await expect(page.getByText(late)).toHaveCount(0);
  });

  await test.step('publicar põe o evento à venda nos dois canais', async () => {
    await page.goto(main);
    await publish(page);
    await visitor.goto('/');
    await expect(visitor.getByText(MAIN)).toBeVisible();
    expect(await listed(api, main)).toEqual({
      id: eventId(main),
      name: MAIN,
      startsAt: '2090-05-10T21:30:00-03:00',
      priceCents: 10_000,
      availableSeats: 2,
    });
  });

  await test.step('conta nova compra e vê o ingresso pendente e depois confirmado', async () => {
    await register(buyer);
    const bought = await buyOnStorefront(buyer, main, '0001');
    await expectWithin(() => statusOnStorefront(buyer, bought.code), 'confirmado', bought.at, 5_000);
    mainTickets = { storefront: bought };
  });

  await test.step('compra pendente da API ocupa a última vaga', async () => {
    declinedLate = await buyOnApi(api, main, '0004');
    expect((await listed(api, main)).availableSeats).toBe(0);
    await expectError(await requestPurchase(api, main, '0001'), 409, 'sold_out');
    await visitor.goto(publicUrl(main));
    await expect(visitor.getByText('Ingressos esgotados')).toBeVisible();
    await buyer.goto(publicUrl(main));
    await expect(buyer.getByText('Ingressos esgotados')).toBeVisible();
    await expect(buyer.getByLabel('Número do cartão')).toHaveCount(0);
    await expectDashboard(page, main, ['1', '1', '0', '0', 'R$ 100,00', '0']);
  });

  const { doomed, pending, confirmed } = await test.step(
    'evento cancelado antes de 30 s: estornado e cancelado em até 10 s',
    async () => {
      const doomed = await createDraft(page, { name: DOOMED, capacity: 5, price: '80,00' });
      await publish(page);
      const pending = await buyOnStorefront(buyer, doomed, '0003');
      const confirmed = await buyOnStorefront(buyer, doomed, '0001');
      const read = (ticket) => () => statusOnStorefront(buyer, ticket.code);
      await expectWithin(read(confirmed), 'confirmado', confirmed.at, 5_000);
      await expectDashboard(page, doomed, ['1', '1', '0', '3', 'R$ 80,00', '0']);

      const cancelledAt = Date.now();
      await cancel(page, doomed);
      expect(Date.now() - pending.at, 'cancelado antes da resposta lenta').toBeLessThan(30_000);

      await expectWithin(read(confirmed), 'estornado', cancelledAt, 10_000);
      await expectWithin(read(pending), 'cancelado', cancelledAt, 10_000);
      return { doomed, pending, confirmed };
    },
  );

  await test.step('recusa lenta: pendente antes de 30 s; 45 s depois, a vaga voltou', async () => {
    expect(await statusOnApi(api, declinedLate.ticketId)).toBe('pending');
    expect(Date.now() - declinedLate.at, 'leitura antes de 30 s').toBeLessThan(30_000);

    await waitUntil(declinedLate.at + 45_000);
    expect(await statusOnApi(api, declinedLate.ticketId)).toBe('declined');
    expect((await listed(api, main)).availableSeats).toBe(1);
  });

  await test.step('a vaga devolvida é vendida; a lotação respeita as ocupadas', async () => {
    const second = await buyOnApi(api, main, '0001');
    await expectWithin(() => statusOnApi(api, second.ticketId), 'confirmed', second.at, 5_000);

    await edit(page, main, { Lotação: '1' });
    await expect(
      page.getByText('A lotação não pode ficar menor que as vagas ocupadas'),
    ).toBeVisible();
    await expect(fact(page, 'Lotação')).toHaveText('2');
    await edit(page, main, { Preço: '150,00', Lotação: '3' });
    await expect(fact(page, 'Lotação')).toHaveText('3');
    await expect(fact(page, 'Preço')).toHaveText('R$ 150,00');

    const third = await buyOnApi(api, main, '0001');
    await expectWithin(() => statusOnApi(api, third.ticketId), 'confirmed', third.at, 5_000);
    mainTickets = { ...mainTickets, second, third };
  });

  await test.step('painel soma os dois canais, cada compra ao preço da época', async () => {
    await expectDashboard(page, main, ['3', '0', '0', '0', 'R$ 350,00', '0']);
  });

  await test.step('45 s depois da compra, nada mudou no evento cancelado', async () => {
    await waitUntil(pending.at + 45_000);
    expect(await statusOnStorefront(buyer, confirmed.code)).toBe('estornado');
    expect(await statusOnStorefront(buyer, pending.code)).toBe('cancelado');
    await expectDashboard(page, doomed, ['0', '0', '0', '0', 'R$ 0,00', '1']);
    await visitor.goto('/');
    await expect(visitor.getByText(MAIN)).toBeVisible();
    await expect(visitor.getByText(DOOMED)).toHaveCount(0);
    expect(await listed(api, doomed)).toBeUndefined();
    await expectError(await requestPurchase(api, doomed, '0001'), 404, 'event_not_available');
  });

  await test.step('as cinco mensagens do check-in', async () => {
    const { storefront, second } = mainTickets;
    await checkIn(page, main, confirmed.code, 'Ingresso inválido para este evento');
    await checkIn(page, main, 'ZZZZZZZZ', 'Ingresso inválido para este evento');
    await checkIn(page, main, declinedLate.code, 'Ingresso não confirmado');
    await expectDashboard(page, main, ['3', '0', '0', '0', 'R$ 350,00', '0']);
    await checkIn(page, main, storefront.code, 'Entrada liberada');
    await expectDashboard(page, main, ['3', '0', '1', '0', 'R$ 350,00', '0']);
    await checkIn(page, main, storefront.code, 'Ingresso já utilizado');
    await expectDashboard(page, main, ['3', '0', '1', '0', 'R$ 350,00', '0']);
    await checkIn(page, main, second.code, 'Entrada liberada');
    await expectDashboard(page, main, ['3', '0', '2', '0', 'R$ 350,00', '0']);

    await page.goto(doomed);
    const section = page.getByRole('region', { name: 'Check-in' });
    await expect(section.getByText('Evento cancelado', { exact: true })).toBeVisible();
    await expect(section.getByLabel('Código do ingresso')).toHaveCount(0);
  });

  await test.step('só o dono vê a gestão', async () => {
    const other = await newPage(browser);
    await login(other, ORGANIZER_B);
    await other.goto('/organizador');
    await expect(other.getByRole('heading', { level: 1 })).toBeVisible();
    await expect(other.getByText(TAG)).toHaveCount(0);
    const participant = await newPage(browser);
    await login(participant, PARTICIPANT);
    for (const [who, status] of [
      [other, 404],
      [participant, 403],
    ]) {
      const response = await who.goto(main);
      expect(response.status()).toBe(status);
      const body = await response.text();
      expect(body).not.toContain(TAG);
      expect(body).not.toMatch(
        /Painel|Confirmados|Pendentes|Check-ins|Vagas|Receita|350,00|Estornados/,
      );
    }
    expect((await participant.goto('/organizador')).status()).toBe(403);
    for (const path of ['/organizador', main]) {
      const response = await visitor.request.get(path, { maxRedirects: 0 });
      expect([response.status(), response.headers().location]).toEqual([303, '/entrar']);
    }
  });

  await test.step('duas rodadas de 30 compras simultâneas em lotação 5', async () => {
    for (let round = 1; round <= 2; round += 1) {
      const name = `Rajada ${round} ${TAG}`;
      const burst = await createDraft(page, { name, capacity: 5, price: '100,00' });
      await publish(page);
      const at = Date.now();
      const responses = await Promise.all(
        Array.from({ length: 30 }, () => requestPurchase(api, burst, '0001')),
      );
      const statuses = responses.map((response) => response.status()).sort();
      expect(statuses).toEqual([...Array(5).fill(202), ...Array(25).fill(409)]);
      for (const response of responses.filter((candidate) => candidate.status() === 409)) {
        expect(await response.json()).toEqual({ error: 'sold_out' });
      }
      await waitUntil(at + 6_000);
      await expectDashboard(page, burst, ['5', '0', '0', '0', 'R$ 500,00', '0']);
    }
  });

  await test.step('erros da API', async () => {
    const purchase = (id, data) => api.post(`${EVENTS}/${id}/purchases`, { data });
    const valid = { buyerEmail: 'ana@example.com', cardNumber: card('0001') };
    for (const headers of [{}, { 'X-Api-Key': 'errada' }]) {
      await expectError(await request.get(EVENTS, { headers }), 401, 'unauthorized');
      const url = `${EVENTS}/${eventId(main)}/purchases`;
      await expectError(await request.post(url, { headers, data: valid }), 401, 'unauthorized');
      const ticket = `/api/partner/tickets/${declinedLate.ticketId}`;
      await expectError(await request.get(ticket, { headers }), 401, 'unauthorized');
    }
    for (const data of [{}, { ...valid, buyerEmail: 'ana' }, { ...valid, cardNumber: '123' }]) {
      await expectError(await purchase(eventId(main), data), 422, 'invalid_request');
    }
    const missing = crypto.randomUUID();
    await expectError(await purchase(missing, valid), 404, 'event_not_available');
    await expectError(await api.get(`/api/partner/tickets/${missing}`), 404, 'ticket_not_found');
  });
  await api.dispose();
});
