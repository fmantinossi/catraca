import { expect, test } from '@playwright/test';

const ORGANIZER = 'organizador.a@catraca.test';
const INVALID = 'Ingresso inválido para este evento';
const NOT_CONFIRMED = 'Ingresso não confirmado';
const USED = 'Ingresso já utilizado';
const ADMITTED = 'Entrada liberada';

const fact = (scope, term) => scope.locator(`dt:text-is("${term}") + dd`);
const section = (page) => page.getByRole('region', { name: 'Check-in' });
const newPage = async (browser) => (await browser.newContext()).newPage();

async function login(page) {
  await page.goto('/entrar');
  await page.getByLabel('E-mail').fill(ORGANIZER);
  await page.getByLabel('Senha').fill('catraca123');
  await page.getByRole('button', { name: 'Entrar' }).click();
  await expect(page.getByRole('button', { name: 'Sair' })).toBeVisible();
}

async function register(page) {
  await page.goto('/cadastro');
  await page.getByLabel('Nome').fill('Bia Lima');
  await page.getByLabel('E-mail').fill(`bia-${crypto.randomUUID()}@x.test`);
  await page.getByLabel('Senha').fill('segredo123');
  await page.getByRole('button', { name: 'Criar conta' }).click();
  await expect(page.getByText('Bia Lima')).toBeVisible();
}

async function publish(page) {
  const name = `Show ${crypto.randomUUID()}`;
  await page.goto('/organizador');
  await page.getByRole('link', { name: 'Novo evento' }).click();
  await page.getByLabel('Nome').fill(name);
  await page.getByLabel('Início').fill('2090-05-10T21:30');
  await page.getByLabel('Local', { exact: true }).fill('Bar do Zé');
  await page.getByLabel('Lotação').fill('5');
  await page.getByLabel('Preço').fill('100,00');
  await page.getByRole('button', { name: 'Criar rascunho' }).click();
  await page.getByRole('button', { name: 'Publicar' }).click();
  await expect(fact(page, 'Estado')).toHaveText('Publicado');
  return { name, url: page.url() };
}

// Compra na vitrine e devolve o código do ingresso.
async function buy(page, event, card) {
  await page.goto(event.url.replace('/organizador', ''));
  await page.getByLabel('Número do cartão').fill(card);
  await page.getByRole('button', { name: 'Comprar' }).click();
  await expect(page).toHaveURL(/\/meus-ingressos$/);
  return fact(page.getByRole('article').filter({ hasText: event.name }), 'Código').textContent();
}

async function expectStatusSoon(page, event, status) {
  const ticket = page.getByRole('article').filter({ hasText: event.name });
  await expect(async () => {
    await page.reload();
    await expect(fact(ticket, 'Status')).toHaveText(status, { timeout: 100 });
  }).toPass({ timeout: 6_000, intervals: [200] });
}

async function checkIn(page, code, message) {
  await section(page).getByLabel('Código do ingresso').fill(code);
  await section(page).getByRole('button', { name: 'Fazer check-in' }).click();
  await expect(section(page).getByText(message, { exact: true })).toBeInViewport();
}

test('o ingresso entra uma vez, e recarregar não lê o código de novo', async ({ page, browser }) => {
  const buyer = await newPage(browser);
  await register(buyer);
  await login(page);
  const event = await publish(page);

  const code = await buy(buyer, event, '4000000000000001');
  await checkIn(page, code, NOT_CONFIRMED);
  await expectStatusSoon(buyer, event, 'confirmado');
  await checkIn(page, code, ADMITTED);
  await expect(section(page).getByLabel('Código do ingresso')).toHaveValue('');
  await expect(section(page).getByLabel('Código do ingresso')).toBeFocused();

  await page.reload();
  await expect(page).toHaveURL(event.url);
  await expect(page.getByRole('heading', { name: event.name })).toBeVisible();
  await expect(page.getByText(ADMITTED)).toHaveCount(0);
  await expect(page.getByText(USED)).toHaveCount(0);

  await checkIn(page, code, USED);
  await checkIn(page, `  ${code.toLowerCase()} `, USED);
});

test('ingresso recusado, de outro evento ou inexistente não entra', async ({ page, browser }) => {
  const buyer = await newPage(browser);
  await register(buyer);
  await login(page);
  const other = await publish(page);
  const event = await publish(page);
  const foreign = await buy(buyer, other, '4000000000000001');
  await expectStatusSoon(buyer, other, 'confirmado');
  const declined = await buy(buyer, event, '4000000000000002');
  await expectStatusSoon(buyer, event, 'recusado');

  await checkIn(page, declined, NOT_CONFIRMED);
  for (const code of [foreign, 'ZZZZZZZZ', '', '   ']) {
    // Página limpa: a mensagem precisa ser desta leitura, e não da anterior.
    await page.goto(event.url);
    await expect(page.getByText(INVALID)).toHaveCount(0);
    await checkIn(page, code, INVALID);
  }

  await page.goto(other.url);
  await checkIn(page, foreign, ADMITTED);
});
