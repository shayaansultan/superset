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

import { test, expect, type Page } from '@playwright/test';
import { gotoWithRetry } from '../../helpers/navigation';
import { waitForPost } from '../../helpers/api/intercepts';
import { URL } from '../../utils/urls';
import { TIMEOUT } from '../../utils/constants';

const DATABASE_MODAL_SELECTOR = '[data-test="database-modal"]';

async function closeModal(page: Page): Promise<void> {
  const modal = page.locator(DATABASE_MODAL_SELECTOR);
  if (await modal.isVisible()) {
    await modal.getByLabel('Close').first().click();
    await modal.waitFor({ state: 'hidden' });
  }
}

async function openCreateDatabaseModal(page: Page): Promise<void> {
  await closeModal(page);
  await page.getByTestId('btn-create-database').click();
  await page.locator(DATABASE_MODAL_SELECTOR).waitFor({ state: 'visible' });
}

async function selectFirstPreferredDatabase(page: Page): Promise<void> {
  await page.locator('.preferred > :nth-child(1)').click();
}

// Tests share page state (single visit to the database list) and must run serially.
// Uses test.describe only because Playwright's serial mode API requires it -
// (Deviation from "avoid describe" guideline is necessary for functional reasons)
test.describe('database modal', () => {
  test.describe.configure({ mode: 'serial' });

  test.beforeEach(async ({ page }) => {
    await gotoWithRetry(page, URL.DATABASE_LIST);
    await openCreateDatabaseModal(page);
  });

  test('should open dynamic form with empty fields', async ({ page }) => {
    await selectFirstPreferredDatabase(page);

    await expect(page.locator('input[name="host"]')).toHaveValue('');
    await expect(page.locator('input[name="port"]')).toHaveValue('');
    await expect(page.locator('input[name="database"]')).toHaveValue('');
    await expect(page.locator('input[name="username"]')).toHaveValue('');
    await expect(page.locator('input[name="password"]')).toHaveValue('');
    await expect(page.locator('input[name="database_name"]')).toHaveValue('');
  });

  test('should open sqlalchemy form', async ({ page }) => {
    await selectFirstPreferredDatabase(page);
    await page.getByTestId('sqla-connect-btn').click();

    await expect(page.getByTestId('database-name-input')).toBeVisible();
    await expect(page.getByTestId('sqlalchemy-uri-input')).toBeVisible();
  });

  test('should show error alert on dynamic form for bad host', async ({
    page,
  }) => {
    test.setTimeout(TIMEOUT.SLOW_TEST);

    await selectFirstPreferredDatabase(page);

    await page.locator('input[name="host"]').fill('badhost');
    await page.locator('input[name="port"]').fill('5432');
    await page.locator('input[name="username"]').fill('testusername');
    await page.locator('input[name="database"]').fill('testdb');
    await page.locator('input[name="password"]').fill('testpass');

    // Trigger blur to allow parameter validation
    await page.locator('body').click({ position: { x: 0, y: 0 } });

    const submitBtn = page.getByTestId('btn-submit-connection');
    await expect(submitBtn).toBeEnabled({ timeout: TIMEOUT.API_RESPONSE });

    // Set up intercept before triggering the request
    const createPromise = waitForPost(page, 'api/v1/database', {
      pathMatch: true,
      timeout: TIMEOUT.SLOW_TEST,
    });
    await submitBtn.click({ force: true });
    await createPromise;

    await expect(
      page.locator('.ant-form-item-explain-error', {
        hasText: "The hostname provided can't be resolved",
      }),
    ).toBeVisible({ timeout: TIMEOUT.API_RESPONSE });
  });

  test('should show error alert on dynamic form for bad port', async ({
    page,
  }) => {
    test.setTimeout(TIMEOUT.SLOW_TEST);

    await selectFirstPreferredDatabase(page);

    await page.locator('input[name="host"]').fill('localhost');

    // Trigger blur to kick off initial validation
    await page.locator('body').click({ position: { x: 0, y: 0 } });

    await page.locator('input[name="port"]').fill('5430');
    await page.locator('input[name="database"]').fill('testdb');
    await page.locator('input[name="username"]').fill('testusername');
    await page.locator('input[name="password"]').fill('testpass');

    const submitBtn = page.getByTestId('btn-submit-connection');
    await expect(submitBtn).toBeEnabled({ timeout: TIMEOUT.API_RESPONSE });

    // Set up intercept before triggering the request
    const createPromise = waitForPost(page, 'api/v1/database', {
      pathMatch: true,
      timeout: TIMEOUT.SLOW_TEST,
    });
    await submitBtn.click({ force: true });
    await createPromise;

    await expect(
      page.locator('.ant-form-item-explain-error', {
        hasText: 'The port is closed',
      }),
    ).toBeVisible({ timeout: TIMEOUT.API_RESPONSE });
  });
});
