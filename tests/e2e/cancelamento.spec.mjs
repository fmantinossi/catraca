import { expect, test } from '@playwright/test';

const ORGANIZER = 'organizador.a@catraca.test';
let name;

const fact = (scope, term) => scope.locator(`dt:text-is("${term}") + dd`);

async function register(page) {
  await page.goto('/cadastro');
  await page.getByLabel('Nome').fill('Bia Lima');
  await page.getByLabel('E-mail').fill(`bia-${crypto.randomUUID()}@x.test`);
  await page.getByLabel('Senha').fill('segredo123');
  await page.getByRole('button', { name: 'Criar conta' }).click();
  await expect(page.getByText('Bia Lima')).toBeVisible();
}

// Publica um evento e devolve o endereço da gestão.
async function publish(page) {
  await page.goto('/entrar');
  await page.getByLabel('E-mail').fill(ORGANIZER);
  await page.getByLabel('Senha').fill('catraca123');
  await page.getByRole('button', { name: 'Entrar' }).click();
  await page.getByRole('link', { name: 'Novo evento' }).click();
  await page.getByLabel('Nome').fill(name);
  await page.getByLabel('Início').fill('2090-05-10T21:30');
  await page.getByLabel('Local', { exact: true }).fill('Bar do Zé');
  await page.getByLabel('Lotação').fill('5');
  await page.getByLabel('Preço').fill('100,00');
  await page.getByRole('button', { name: 'Criar rascunho' }).click();
  await expect(page.getByText('Cancelar evento')).toHaveCount(0);
  await page.getByRole('button', { name: 'Publicar' }).click();
  await expect(fact(page, 'Estado')).toHaveText('Publicado');
  return page.url();
}

const publicUrl = (manageUrl) => manageUrl.replace('/organizador', '');

async function buy(page, manageUrl, card) {
  await page.goto(publicUrl(manageUrl));
  await page.getByLabel('Número do cartão').fill(card);
  await page.getByRole('button', { name: 'Comprar' }).click();
  await expect(page).toHaveURL(/\/meus-ingressos$/);
}

// Status dos ingressos do evento, do mais novo para o mais antigo.
const statuses = (page) => fact(page.getByRole('article').filter({ hasText: name }), 'Status');

async function cancel(page) {
  await page.getByText('Cancelar evento').click();
  await page.getByRole('button', { name: 'Confirmar cancelamento' }).click();
  await expect(page.getByRole('heading', { name: 'Cancelamento' })).toBeVisible();
  await expect(page.getByText('Evento cancelado', { exact: true })).toHaveCount(1);
}

test.beforeEach(() => {
  name = `Show ${crypto.randomUUID()}`;
});

test('cancelar exige confirmação e encerra a gestão, sem JavaScript', async ({ browser }) => {
  const page = await (await browser.newContext({ javaScriptEnabled: false })).newPage();
  const manageUrl = await publish(page);

  await expect(page.getByRole('button', { name: 'Confirmar cancelamento' })).toBeHidden();
  await cancel(page);

  await expect(page).toHaveURL(manageUrl);
  await expect(fact(page, 'Estado')).toHaveText('Cancelado');
  await expect(page.locator('main form')).toHaveCount(0);
  await expect(page.getByText('Cancelar evento')).toHaveCount(0);
});

test('o cancelamento chega à vitrine e aos ingressos do participante', async ({
  page,
  browser,
}) => {
  const organizer = await (await browser.newContext()).newPage();
  const manageUrl = await publish(organizer);
  await register(page);
  await buy(page, manageUrl, '4000000000000001');
  await expect(async () => {
    await page.reload();
    await expect(statuses(page)).toHaveText(['confirmado'], { timeout: 100 });
  }).toPass({ timeout: 6_000, intervals: [200] });
  await buy(page, manageUrl, '4000000000000003');
  await expect(statuses(page)).toHaveText(['pendente', 'confirmado']);
  await page.goto('/');
  await expect(page.getByText(name)).toBeVisible();

  await cancel(organizer);

  await page.reload();
  await expect(page.getByRole('heading', { level: 1 })).toBeVisible();
  await expect(page.getByText(name)).toHaveCount(0);
  expect((await page.goto(publicUrl(manageUrl))).status()).toBe(404);
  const purchase = await page.request.post(`${publicUrl(manageUrl)}/comprar`, {
    form: { card_number: '4000000000000001' },
    maxRedirects: 0,
  });
  expect(purchase.status()).toBe(404);
  await page.goto('/meus-ingressos');
  await expect(statuses(page)).toHaveText(['cancelado', 'estornado']);
});
