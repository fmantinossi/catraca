// Passos comuns aos roteiros que cruzam features.
import { expect } from '@playwright/test';

export const ORGANIZER_A = 'organizador.a@catraca.test';
export const ORGANIZER_B = 'organizador.b@catraca.test';
export const PARTICIPANT = 'participante@catraca.test';
export const EVENTS = '/api/partner/events';

// Final do cartão: 0001 aprova e 0002 recusa em 2 a 5 s; 0003 aprova e 0004 recusa em 30 a 40 s.
export const card = (lastFour) => `400000000000${lastFour}`;
export const fact = (scope, term) => scope.locator(`dt:text-is("${term}") + dd`);
export const publicUrl = (manageUrl) => manageUrl.replace('/organizador', '');
export const eventId = (manageUrl) => manageUrl.split('/').at(-1);
export const newPage = async (browser) => (await browser.newContext()).newPage();

// Contexto HTTP sem os cookies do navegador, como um sistema externo.
export const partnerApi = (playwright, baseURL) =>
  playwright.request.newContext({
    baseURL,
    extraHTTPHeaders: { 'X-Api-Key': process.env.PARTNER_API_KEY || 'catraca-parceiro-dev' },
  });

export async function login(page, email) {
  await page.goto('/entrar');
  await page.getByLabel('E-mail').fill(email);
  await page.getByLabel('Senha').fill('catraca123');
  await page.getByRole('button', { name: 'Entrar' }).click();
  await expect(page.getByRole('button', { name: 'Sair' })).toBeVisible();
}

export async function register(page) {
  await page.goto('/cadastro');
  await page.getByLabel('Nome').fill('Bia Lima');
  await page.getByLabel('E-mail').fill(`bia-${crypto.randomUUID()}@x.test`);
  await page.getByLabel('Senha').fill('segredo123');
  await page.getByRole('button', { name: 'Criar conta' }).click();
  await expect(page.getByText('Bia Lima')).toBeVisible();
}

export async function submitNewEvent(page, { name, startsAt = '2090-05-10T21:30', capacity, price }) {
  await page.goto('/organizador');
  await page.getByRole('link', { name: 'Novo evento' }).click();
  await page.getByLabel('Nome').fill(name);
  await page.getByLabel('Início').fill(startsAt);
  await page.getByLabel('Local', { exact: true }).fill('Bar do Zé');
  await page.getByLabel('Lotação').fill(String(capacity));
  await page.getByLabel('Preço').fill(price);
  await page.getByRole('button', { name: 'Criar rascunho' }).click();
}

// Cria um rascunho e devolve o endereço da gestão. Exige sessão de organizador.
export async function createDraft(page, event) {
  await submitNewEvent(page, event);
  await expect(fact(page, 'Estado')).toHaveText('Rascunho');
  return page.url();
}

export async function publish(page) {
  await page.getByRole('button', { name: 'Publicar' }).click();
  await expect(fact(page, 'Estado')).toHaveText('Publicado');
}

export async function edit(page, manageUrl, values) {
  await page.goto(manageUrl);
  for (const [label, value] of Object.entries(values)) {
    await page.getByLabel(label).fill(value);
  }
  await page.getByRole('button', { name: 'Salvar' }).click();
}

export async function cancel(page, manageUrl) {
  await page.goto(manageUrl);
  await page.getByText('Cancelar evento').click();
  await page.getByRole('button', { name: 'Confirmar cancelamento' }).click();
  await expect(fact(page, 'Estado')).toHaveText('Cancelado');
}

// Compra na vitrine. A resposta precisa vir antes de qualquer resposta do gateway (2 s ou mais),
// com o ingresso ainda pendente. Devolve o código e o instante da compra.
export async function buyOnStorefront(page, manageUrl, lastFour) {
  await page.goto(publicUrl(manageUrl));
  const name = await page.getByRole('heading', { level: 1 }).textContent();
  await page.getByLabel('Número do cartão').fill(card(lastFour));
  const at = Date.now();
  await page.getByRole('button', { name: 'Comprar' }).click();
  await expect(page).toHaveURL(/\/meus-ingressos$/, { timeout: 1_900 });
  const ticket = page.getByRole('article').filter({ hasText: name }).first();
  await expect(fact(ticket, 'Status')).toHaveText('pendente');
  const code = await fact(ticket, 'Código').textContent();
  expect(Date.now() - at).toBeLessThan(2_000);
  return { code, at };
}

export async function buyOnApi(api, manageUrl, lastFour) {
  const at = Date.now();
  const response = await requestPurchase(api, manageUrl, lastFour);
  expect(response.status()).toBe(202);
  const ticket = await response.json();
  expect(ticket).toEqual({
    ticketId: expect.any(String),
    code: expect.any(String),
    status: 'pending',
  });
  expect(Date.now() - at).toBeLessThan(2_000);
  return { ...ticket, at };
}

export const requestPurchase = (api, manageUrl, lastFour) =>
  api.post(`${EVENTS}/${eventId(manageUrl)}/purchases`, {
    data: { buyerEmail: 'ana@example.com', cardNumber: card(lastFour) },
  });

// Status de um ingresso em "Meus ingressos", na sessão de quem o comprou.
export async function statusOnStorefront(page, code) {
  await page.goto('/meus-ingressos');
  const ticket = page.getByRole('article').filter({ hasText: code });
  return fact(ticket, 'Status').textContent();
}

export async function statusOnApi(api, ticketId) {
  const response = await api.get(`/api/partner/tickets/${ticketId}`);
  expect(response.status()).toBe(200);
  return (await response.json()).status;
}

// Repete `read` até obter `expected`, no máximo `limit` ms depois de `since`. Sem folga.
export async function expectWithin(read, expected, since, limit) {
  let value;
  do {
    value = await read();
    expect(Date.now() - since, `ainda "${value}", à espera de "${expected}"`).toBeLessThan(limit);
    if (value !== expected) await new Promise((resolve) => setTimeout(resolve, 200));
  } while (value !== expected);
}

export const waitUntil = (instant) =>
  new Promise((resolve) => setTimeout(resolve, Math.max(0, instant - Date.now())));

// O evento na listagem da API, ou undefined.
export async function listed(api, manageUrl) {
  const response = await api.get(EVENTS);
  expect(response.status()).toBe(200);
  return (await response.json()).find((event) => event.id === eventId(manageUrl));
}

export async function expectError(response, status, error) {
  expect(response.status()).toBe(status);
  expect(await response.json()).toEqual({ error });
}

// Recarrega a gestão e confere os seis números, na ordem em que aparecem. A leitura é uma só.
export async function expectDashboard(page, manageUrl, values) {
  await page.goto(manageUrl);
  const dashboard = page.getByRole('region', { name: 'Painel' });
  const shown = {};
  for (const term of await dashboard.locator('dt').all()) {
    shown[await term.textContent()] = await term.locator('+ dd').textContent();
  }
  const labels = [
    'Confirmados',
    'Pendentes',
    'Check-ins',
    'Vagas disponíveis',
    'Receita',
    'Estornados',
  ];
  expect(shown).toEqual(Object.fromEntries(labels.map((label, i) => [label, values[i]])));
}

export async function checkIn(page, manageUrl, code, message) {
  await page.goto(manageUrl);
  const section = page.getByRole('region', { name: 'Check-in' });
  await section.getByLabel('Código do ingresso').fill(code);
  await section.getByRole('button', { name: 'Fazer check-in' }).click();
  await expect(page.locator('#check-in-answer')).toHaveText(message);
}
