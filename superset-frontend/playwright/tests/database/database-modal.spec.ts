/**
 * Licensed to the Apache Software Foundation (ASF) under one
 * or more contributor license agreements.  See the NOTICE file
 * distributed with this work for additional information
 * regarding copyright ownership.  The ASF licenses this file
 * to you under the Apache License, Version 2.0 (the
 * "License"); you may not use this file except in compliance
 * with the License.  You may obtain a copy of the License at
 *
 *   http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing,
 * software distributed under the License is distributed on an
 * "AS IS" BASIS, WITHOUT WARRANTIES OR CONDITIONS OF ANY
 * KIND, either express or implied.  See the License for the
 * specific language governing permissions and limitations
 * under the License.
 */

import { testWithAssets as test, expect } from '../../helpers/fixtures';
import { gotoWithRetry } from '../../helpers/navigation';
import { waitForPost } from '../../helpers/api/intercepts';
import { URL } from '../../utils/urls';
import { TIMEOUT } from '../../utils/constants';

const DATABASE_API = 'api/v1/database/';
const VALIDATE_PARAMS_API = 'api/v1/database/validate_parameters/';

/**
 * Close the database modal if it is open.
 */
async function closeDatabaseModal(page: import('@playwright/test').Page) {
  const modal = page.getByTestId('database-modal');
  if (await modal.isVisible({ timeout: 1000 }).catch(() => false)) {
    await page.getByLabel('Close').last().click();
    await modal.waitFor({ state: 'hidden' });
  }
}

/**
 * Open the "Add database" modal and click the first preferred database engine.
 */
async function openModalAndSelectFirstEngine(
  page: import('@playwright/test').Page,
) {
  await closeDatabaseModal(page);
  await page.getByTestId('btn-create-database').click();
  await page.getByTestId('database-modal').waitFor({ state: 'visible' });
  await page.locator('.preferred > :nth-child(1)').click();
}

test('database modal dynamic form should show empty fields', async ({
  page,
}) => {
  await gotoWithRetry(page, URL.DATABASE_LIST);
  await openModalAndSelectFirstEngine(page);

  await expect(page.locator('input[name="host"]')).toHaveValue('');
  await expect(page.locator('input[name="port"]')).toHaveValue('');
  await expect(page.locator('input[name="database"]')).toHaveValue('');
  await expect(page.locator('input[name="username"]')).toHaveValue('');
  await expect(page.locator('input[name="password"]')).toHaveValue('');
  await expect(page.locator('input[name="database_name"]')).toHaveValue('');
});

test('database modal should show SQLAlchemy form', async ({ page }) => {
  await gotoWithRetry(page, URL.DATABASE_LIST);
  await openModalAndSelectFirstEngine(page);

  await page.getByTestId('sqla-connect-btn').click();

  await expect(page.getByTestId('database-name-input')).toBeVisible();
  await expect(page.getByTestId('sqlalchemy-uri-input')).toBeVisible();
});

test('database modal should show error for bad host', async ({ page }) => {
  test.setTimeout(TIMEOUT.SLOW_TEST);
  await gotoWithRetry(page, URL.DATABASE_LIST);
  await openModalAndSelectFirstEngine(page);

  await page.locator('input[name="host"]').fill('badhost');
  await page.locator('input[name="port"]').fill('5432');
  await page.locator('input[name="username"]').fill('testusername');
  await page.locator('input[name="database"]').fill('testdb');
  await page.locator('input[name="password"]').fill('testpass');

  // Click body to trigger validation
  await page.locator('body').click({ position: { x: 0, y: 0 } });

  // Wait for validation request
  await waitForPost(page, VALIDATE_PARAMS_API, {
    timeout: TIMEOUT.API_RESPONSE,
  });

  const submitBtn = page.getByTestId('btn-submit-connection');
  await expect(submitBtn).toBeEnabled();
  await submitBtn.click({ force: true });

  // Wait for create request to complete
  await waitForPost(page, DATABASE_API, {
    timeout: TIMEOUT.SLOW_TEST,
    pathMatch: true,
  });

  await expect(
    page.locator('.ant-form-item-explain-error', {
      hasText: "The hostname provided can't be resolved",
    }),
  ).toBeVisible({ timeout: TIMEOUT.API_RESPONSE });
});

test('database modal should show error for bad port', async ({ page }) => {
  test.setTimeout(TIMEOUT.SLOW_TEST);
  await gotoWithRetry(page, URL.DATABASE_LIST);
  await openModalAndSelectFirstEngine(page);

  await page.locator('input[name="host"]').fill('localhost');

  // Click body to trigger validation
  await page.locator('body').click({ position: { x: 0, y: 0 } });
  await waitForPost(page, VALIDATE_PARAMS_API, {
    timeout: TIMEOUT.API_RESPONSE,
  });

  await page.locator('input[name="port"]').fill('5430');
  await page.locator('input[name="database"]').fill('testdb');
  await page.locator('input[name="username"]').fill('testusername');

  await waitForPost(page, VALIDATE_PARAMS_API, {
    timeout: TIMEOUT.API_RESPONSE,
  });

  await page.locator('input[name="password"]').fill('testpass');
  await waitForPost(page, VALIDATE_PARAMS_API, {
    timeout: TIMEOUT.API_RESPONSE,
  });

  const submitBtn = page.getByTestId('btn-submit-connection');
  await expect(submitBtn).toBeEnabled();
  await submitBtn.click({ force: true });

  await waitForPost(page, VALIDATE_PARAMS_API, {
    timeout: TIMEOUT.API_RESPONSE,
  });

  // Click body and re-submit to trigger the create request (mirrors Cypress flow)
  await page.locator('body').click({ position: { x: 0, y: 0 } });
  await submitBtn.click({ force: true });

  await waitForPost(page, DATABASE_API, {
    timeout: TIMEOUT.SLOW_TEST,
    pathMatch: true,
  });

  await expect(
    page.locator('.ant-form-item-explain-error', {
      hasText: 'The port is closed',
    }),
  ).toBeVisible({ timeout: TIMEOUT.API_RESPONSE });
});
