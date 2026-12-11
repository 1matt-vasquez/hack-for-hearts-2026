async page => {
  // Wait for Streamlit to finish running the script, then fail on any error box.
  await page.waitForTimeout(1500);
  await page.locator('[data-testid="stStatusWidget"]').waitFor({ state: 'hidden', timeout: 60000 }).catch(() => {});
  await page.locator('h1').first().waitFor({ timeout: 30000 });
  const errors = await page.locator('[data-testid="stException"]').count();
  const text = await page.locator('body').innerText();
  if (errors > 0 || text.includes('Traceback')) {
    throw new Error(`Streamlit error on ${page.url()}`);
  }
  return `ok ${page.url()}`;
}
