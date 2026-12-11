async page => {
  await page.getByRole('button', { name: 'Train models' }).click();
  await page.getByText('ROC AUC, logistic regression').waitFor({ timeout: 90000 });
  await page.getByText('Why was this row flagged?').waitFor({ timeout: 30000 });
  return 'train ok';
}
