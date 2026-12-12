async page => {
  // Switch the sidebar to uploads and add a tiny made-up CSV with a ; delimiter.
  await page.getByRole('radio').filter({ hasText: 'Upload CSVs' }).click();
  const csv = 'site;date;result\nSite A;2026-01-02;Positive\nSite B;2026-01-03;Negative\nSite A;2026-01-09;Negative\n';
  await page.locator('input[type="file"]').setInputFiles({
    name: 'clinic_tests.csv', mimeType: 'text/csv', buffer: Buffer.from(csv),
  });
  // The sidebar's active-table picker shows the new table, whatever page is open.
  await page.getByText('clinic_tests').first().waitFor({ timeout: 30000 });
  // Back to the first data source (Trial data when present, else the sample).
  await page.getByRole('radio').first().click();
  await page.waitForTimeout(1500);
  return 'upload ok';
}
