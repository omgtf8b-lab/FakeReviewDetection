// Descriptive counts from stored review evidence; never creates account IDs.
const validRating = value => typeof value === 'number' && Number.isFinite(value) && value >= 1 && value <= 5;
const round = value => Math.round(value * 100) / 100;

export function summarizeReviews(rows) {
  if (!Array.isArray(rows) || !rows.length) return null;
  const accounts = new Map();
  let ratingSum = 0, ratedReviews = 0, flaggedReviews = 0, positiveReviews = 0, missingIds = 0;
  for (const row of rows) {
    const flagged = !!row.signals?.length || row.assessment_group === 'suspected_spam';
    if (flagged) flaggedReviews += 1;
    const rated = validRating(row.rating);
    if (rated) { ratingSum += row.rating; ratedReviews += 1; if (row.rating >= 4) positiveReviews += 1; }
    const id = row.author_id == null ? '' : String(row.author_id).trim();
    if (!id || id.startsWith('seed-') || /^(unknown|null|none|hidden|undefined|n\/a|0)$/i.test(id)) { missingIds += 1; continue; }
    const account = accounts.get(id) || { sum:0, ratings:0, flagged:false };
    account.flagged ||= flagged;
    if (rated) { account.sum += row.rating; account.ratings += 1; }
    accounts.set(id, account);
  }
  const ratedAccounts = [...accounts.values()].filter(account => account.ratings > 0);
  const highIds = ratedAccounts.filter(account => account.sum / account.ratings >= 4).length;
  const lowIds = ratedAccounts.filter(account => account.sum / account.ratings <= 2).length;
  const flaggedIds = [...accounts.values()].filter(account => account.flagged).length;
  return { totalReviews:rows.length, flaggedReviews, positiveReviews,
    flaggedPercent:round(100 * flaggedReviews / rows.length),
    averageStars:ratedReviews ? round(ratingSum / ratedReviews) : null, ratedReviews,
    uniqueIds:accounts.size, ratedIds:ratedAccounts.length, highIds, lowIds,
    averageStarsById:ratedAccounts.length ? round(ratedAccounts.reduce((sum,account) => sum + account.sum / account.ratings, 0) / ratedAccounts.length) : null,
    flaggedIds, flaggedIdPercent:accounts.size ? round(100 * flaggedIds / accounts.size) : null, missingIds };
}
