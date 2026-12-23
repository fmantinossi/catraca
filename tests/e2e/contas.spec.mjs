import { expect, test } from '@playwright/test';

const PASSWORD = 'segredo123';
let email;

async function register(page, { name = 'Ana Souza', address = email } = {}) {
  await page.goto('/cadastro');
  await page.getByLabel('Nome').fill(name);
  await page.getByLabel('E-mail').fill(address);
  await page.getByLabel('Senha').fill(PASSWORD);
  await page.getByRole('button', { name: 'Criar conta' }).click();
}

async function login(page, address, password) {
  await page.goto('/entrar');
  await page.getByLabel('E-mail').fill(address);
  await page.getByLabel('Senha').fill(password);
  await page.getByRole('button', { name: 'Entrar' }).click();
}

const logout = (page) => page.getByRole('button', { name: 'Sair' });

test.beforeEach(() => {
  email = `ana-${crypto.randomUUID()}@x.test`;
});

test('cadastro inicia a sessão; sair e entrar de novo funciona', async ({ page }) => {
  await register(page);
  await expect(page.getByText('Ana Souza')).toBeVisible();

  await logout(page).click();
  await expect(page.getByRole('link', { name: 'Entrar' })).toBeVisible();
  await expect(page.getByText('Ana Souza')).toHaveCount(0);

  await login(page, email, PASSWORD);
  await expect(page.getByText('Ana Souza')).toBeVisible();
});

test('e-mail repetido em outra caixa é rejeitado', async ({ page }) => {
  await register(page);
  await logout(page).click();

  await register(page, { name: 'Outra', address: email.toUpperCase() });

  await expect(page.getByText('E-mail já cadastrado')).toBeVisible();
  await expect(logout(page)).toHaveCount(0);
});

test('senha errada não inicia sessão', async ({ page, context }) => {
  await register(page);
  await logout(page).click();

  await login(page, email, 'errada123');

  await expect(page.getByText('E-mail ou senha inválidos')).toBeVisible();
  expect(await context.cookies()).toEqual([]);
});

test('organizador da seed cai na própria área', async ({ page }) => {
  await login(page, 'organizador.a@catraca.test', 'catraca123');

  await expect(page).toHaveURL(/\/organizador$/);
  await expect(page.getByRole('heading', { name: 'Área do organizador' })).toBeVisible();
});
