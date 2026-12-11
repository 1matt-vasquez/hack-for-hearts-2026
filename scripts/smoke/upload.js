async page => {
  // Switch the sidebar to uploads and add a tiny made-up CSV with a ; delimiter.
  await page.getByRole('radio').filter({ hasText: 'Upload CSVs' }).click();
  const csv = 'site;date;result\nSite A;2026-01-02;Positive\nSite B;2026-01-03;Negative\nSite A;2026-01-09;Negative\n';
  await page.locator('input[type="file"]').setInputFiles({
    name: 'clinic_tests.csv', mimeType: 'text/csv', buffer: Buffer.from(csv),
  });
  await page.getByText('clinic_tests').first().waitFor({ timeout: 30000 });
  await page.getByText('Table clinic_tests').first().waitFor({ timeout: 30000 });
  // Back to the sample data for the rest of the run.
  await page.getByRole('radio').filter({ hasText: 'Sample (synthetic)' }).click();
  await page.waitForTimeout(1500);
  return 'upload ok';
}
