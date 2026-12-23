import { expect, test } from '@playwright/test';

const A = 'organizador.a@catraca.test';
const B = 'organizador.b@catraca.test';
const MANAGE_URL = /\/organizador\/eventos\/[0-9a-f-]{36}$/;
let name;

// Valor de <input type="datetime-local"> daqui a `days` dias, às 21:30.
function start(days) {
  const date = new Date(Date.now() + days * 86_400_000);
  return `${date.toLocaleDateString('sv-SE', { timeZone: 'America/Sao_Paulo' })}T21:30`;
}

// "2030-01-10T21:30" como a interface mostra: "10/01/2030 às 21:30".
function shown(value) {
  const [year, month, day] = value.slice(0, 10).split('-');
  return `${day}/${month}/${year} às ${value.slice(11)}`;
}

async function login(page, email) {
  await page.goto('/entrar');
  await page.getByLabel('E-mail').fill(email);
  await page.getByLabel('Senha').fill('catraca123');
  await page.getByRole('button', { name: 'Entrar' }).click();
  await expect(page.getByRole('heading', { name: 'Área do organizador' })).toBeVisible();
}

async function fill(page, { title = name, startsAt = start(30), venue = 'Bar do Zé', capacity = '2', price = '100,00' } = {}) {
  await page.getByLabel('Nome').fill(title);
  await page.getByLabel('Início').fill(startsAt);
  await page.getByLabel('Local', { exact: true }).fill(venue);
  await page.getByLabel('Lotação').fill(capacity);
  await page.getByLabel('Preço').fill(price);
}

async function create(page, values) {
  await page.goto('/organizador');
  await page.getByRole('link', { name: 'Novo evento' }).click();
  await fill(page, values);
  await page.getByRole('button', { name: 'Criar rascunho' }).click();
}

const fact = (page, term) => page.locator(`dt:text-is("${term}") + dd`);

test.beforeEach(() => {
  name = `Show ${crypto.randomUUID()}`;
});

test('rascunho só chega à vitrine depois de publicado', async ({ page, browser }) => {
  const visitor = await (await browser.newContext()).newPage();
  const startsAt = start(30);
  await login(page, A);
  await create(page, { startsAt });

  await expect(page).toHaveURL(MANAGE_URL);
  await expect(page.getByRole('heading', { name })).toBeVisible();
  await expect(fact(page, 'Estado')).toHaveText('Rascunho');
  await expect(fact(page, 'Início')).toHaveText(shown(startsAt));
  await expect(fact(page, 'Local')).toHaveText('Bar do Zé');
  await expect(fact(page, 'Lotação')).toHaveText('2');
  await expect(fact(page, 'Preço')).toHaveText('R$ 100,00');

  const publicUrl = page.url().replace('/organizador', '');
  await visitor.goto('/');
  await expect(visitor.getByText(name)).toHaveCount(0);
  expect((await visitor.goto(publicUrl)).status()).toBe(404);

  await page.getByRole('button', { name: 'Publicar' }).click();
  await expect(fact(page, 'Estado')).toHaveText('Publicado');
  await expect(page.getByRole('button', { name: 'Publicar' })).toHaveCount(0);

  await visitor.goto('/');
  const card = visitor.getByRole('article').filter({ hasText: name });
  await expect(card).toContainText(shown(startsAt));
  await expect(card).toContainText('Bar do Zé');
  await expect(card).toContainText('R$ 100,00');
  await card.getByRole('link', { name }).click();
  await expect(visitor.getByRole('heading', { name })).toBeVisible();
});

test('início no passado é recusado e o resto do formulário continua', async ({ page }) => {
  await login(page, A);
  await create(page, { startsAt: start(-1), price: '1.234,56' });

  await expect(page.getByText('A data de início precisa estar no futuro')).toBeVisible();
  await expect(page.getByLabel('Nome')).toHaveValue(name);
  await expect(page.getByLabel('Início')).toHaveValue(start(-1));
  await expect(page.getByLabel('Local', { exact: true })).toHaveValue('Bar do Zé');
  await expect(page.getByLabel('Lotação')).toHaveValue('2');
  await expect(page.getByLabel('Preço')).toHaveValue('1.234,56');
  await page.goto('/organizador');
  await expect(page.getByText(name)).toHaveCount(0);
});

test('editar muda os dados; salvar sem mudar mantém o horário', async ({ page }) => {
  const startsAt = start(45);
  await login(page, A);
  await create(page);

  await fill(page, { title: `${name} 2`, startsAt, venue: 'Sala 2', capacity: '9', price: '50' });
  for (let saves = 0; saves < 2; saves += 1) {
    const saved = page.waitForResponse((response) => MANAGE_URL.test(response.url()));
    await page.getByRole('button', { name: 'Salvar' }).click();
    expect((await saved).status()).toBe(200);
    await page.reload();

    await expect(page.getByRole('heading', { name: `${name} 2` })).toBeVisible();
    await expect(fact(page, 'Início')).toHaveText(shown(startsAt));
    await expect(fact(page, 'Local')).toHaveText('Sala 2');
    await expect(fact(page, 'Lotação')).toHaveText('9');
    await expect(fact(page, 'Preço')).toHaveText('R$ 50,00');
  }
});

test('cada organizador só vê os próprios eventos', async ({ page, browser }) => {
  const other = await (await browser.newContext()).newPage();
  await login(page, A);
  await create(page, { title: `${name} de A` });
  await login(other, B);
  await create(other, { title: `${name} de B` });
  expect((await other.goto(page.url())).status()).toBe(404);

  await page.goto('/organizador');
  await other.goto('/organizador');

  await expect(page.getByText(`${name} de A`)).toBeVisible();
  await expect(page.getByText(`${name} de B`)).toHaveCount(0);
  await expect(other.getByText(`${name} de B`)).toBeVisible();
  await expect(other.getByText(`${name} de A`)).toHaveCount(0);
});
