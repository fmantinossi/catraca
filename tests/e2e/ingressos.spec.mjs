import { expect, test } from '@playwright/test';

const ORGANIZER = 'organizador.a@catraca.test';
const CODE = /^[A-HJKMNP-Z2-9]{8}$/;
let name;

const fact = (scope, term) => scope.locator(`dt:text-is("${term}") + dd`);

async function login(page, email) {
  await page.goto('/entrar');
  await page.getByLabel('E-mail').fill(email);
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

// Publica um evento de R$ 100,00 e devolve o endereço da gestão.
async function publish(page, capacity) {
  await login(page, ORGANIZER);
  await page.getByRole('link', { name: 'Novo evento' }).click();
  await page.getByLabel('Nome').fill(name);
  await page.getByLabel('Início').fill('2090-05-10T21:30');
  await page.getByLabel('Local', { exact: true }).fill('Bar do Zé');
  await page.getByLabel('Lotação').fill(capacity);
  await page.getByLabel('Preço').fill('100,00');
  await page.getByRole('button', { name: 'Criar rascunho' }).click();
  await page.getByRole('button', { name: 'Publicar' }).click();
  await expect(fact(page, 'Estado')).toHaveText('Publicado');
  return page.url();
}

const publicUrl = (manageUrl) => manageUrl.replace('/organizador', '');

async function buy(page, manageUrl, card) {
  await page.goto(publicUrl(manageUrl));
  await page.getByLabel('Número do cartão').fill(card);
  await page.getByRole('button', { name: 'Comprar' }).click();
}

const ticketCard = (page) => page.getByRole('article').filter({ hasText: name });

async function expectStatusSoon(page, status) {
  await expect(async () => {
    await page.reload();
    await expect(fact(ticketCard(page), 'Status')).toHaveText(status, { timeout: 100 });
  }).toPass({ timeout: 6_000, intervals: [200] });
}

test.beforeEach(() => {
  name = `Show ${crypto.randomUUID()}`;
});

test('a compra nasce pendente e é confirmada com o mesmo código', async ({ page, browser }) => {
  const manageUrl = await publish(await (await browser.newContext()).newPage(), '2');
  const other = await (await browser.newContext()).newPage();
  await register(page);
  await register(other);

  await buy(page, manageUrl, '4000000000000001');

  await expect(page).toHaveURL(/\/meus-ingressos$/);
  const ticket = ticketCard(page);
  await expect(fact(ticket, 'Status')).toHaveText('pendente');
  await expect(fact(ticket, 'Código')).toHaveText(CODE);
  const code = await fact(ticket, 'Código').textContent();

  await expectStatusSoon(page, 'confirmado');
  await expect(fact(ticket, 'Código')).toHaveText(code);
  await page.goto(publicUrl(manageUrl));
  await expect(fact(page, 'Vagas disponíveis')).toHaveText('1');

  await other.goto('/meus-ingressos');
  await expect(other.getByRole('heading', { name: 'Meus ingressos' })).toBeVisible();
  await expect(other.getByText(name)).toHaveCount(0);
  await expect(other.getByText(code)).toHaveCount(0);
});

test('sem vaga não há compra; a recusa do cartão devolve a vaga', async ({ page, browser }) => {
  const manageUrl = await publish(await (await browser.newContext()).newPage(), '1');
  const visitor = await (await browser.newContext()).newPage();
  await register(page);

  await buy(page, manageUrl, '4000000000000002');
  await expect(fact(ticketCard(page), 'Status')).toHaveText('pendente');
  await visitor.goto(publicUrl(manageUrl));
  await expect(visitor.getByText('Ingressos esgotados')).toBeVisible();
  await page.goto(publicUrl(manageUrl));
  await expect(page.getByText('Ingressos esgotados')).toBeVisible();
  await expect(page.getByLabel('Número do cartão')).toHaveCount(0);

  await page.goto('/meus-ingressos');
  await expectStatusSoon(page, 'recusado');
  await page.goto(publicUrl(manageUrl));
  await expect(fact(page, 'Vagas disponíveis')).toHaveText('1');
  await expect(page.getByLabel('Número do cartão')).toBeVisible();
});

test('cartão inválido é recusado na própria página', async ({ page, browser }) => {
  const manageUrl = await publish(await (await browser.newContext()).newPage(), '1');
  await register(page);

  await buy(page, manageUrl, '123');

  await expect(page.getByText('O cartão precisa ter 16 dígitos')).toBeVisible();
  await expect(page.getByRole('heading', { name })).toBeVisible();
  await expect(page.getByLabel('Número do cartão')).toHaveValue('');
  await expect(fact(page, 'Vagas disponíveis')).toHaveText('1');

  // Outra pessoa compra a última vaga com o formulário aberto nesta página.
  const other = await (await browser.newContext()).newPage();
  await register(other);
  await buy(other, manageUrl, '4000000000000003');
  await expect(other).toHaveURL(/\/meus-ingressos$/);
  await page.getByLabel('Número do cartão').fill('123');
  await page.getByRole('button', { name: 'Comprar' }).click();
  await expect(page.getByText('O cartão precisa ter 16 dígitos')).toBeVisible();
  await expect(page.getByText('Ingressos esgotados')).toBeVisible();
});

test('visitante é levado ao login', async ({ page, browser }) => {
  const manageUrl = await publish(await (await browser.newContext()).newPage(), '1');

  await page.goto(publicUrl(manageUrl));
  await page.getByRole('link', { name: 'Entre na sua conta' }).click();
  await expect(page).toHaveURL(/\/entrar$/);
  await page.goto('/meus-ingressos');
  await expect(page).toHaveURL(/\/entrar$/);
});

test('a lotação não fica abaixo dos ingressos vendidos', async ({ page, browser }) => {
  const organizer = await (await browser.newContext()).newPage();
  const manageUrl = await publish(organizer, '3');
  await register(page);
  for (let bought = 0; bought < 2; bought += 1) {
    await buy(page, manageUrl, '4000000000000001');
    await expect(page).toHaveURL(/\/meus-ingressos$/);
  }

  await organizer.getByLabel('Lotação').fill('1');
  await organizer.getByRole('button', { name: 'Salvar' }).click();
  await expect(
    organizer.getByText('A lotação não pode ficar menor que as vagas ocupadas'),
  ).toBeVisible();
  await expect(fact(organizer, 'Lotação')).toHaveText('3');

  await organizer.getByLabel('Lotação').fill('2');
  await organizer.getByRole('button', { name: 'Salvar' }).click();
  await expect(fact(organizer, 'Lotação')).toHaveText('2');
  await page.goto(publicUrl(manageUrl));
  await expect(page.getByText('Ingressos esgotados')).toBeVisible();
});
