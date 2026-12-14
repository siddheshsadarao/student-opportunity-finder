/** Rank category, provider and employer rounds before pagination. */
export function balancedFeedCte(where) {
  return `WITH employer_rounds AS (
    SELECT o.id, o.category_id, o.deadline,
      CASE WHEN o.is_external THEN o.source ELSE '__manual__' END AS provider,
      ROW_NUMBER() OVER (
        PARTITION BY o.category_id, CASE WHEN o.is_external THEN o.source ELSE '__manual__' END, LOWER(o.organization)
        ORDER BY o.deadline ASC NULLS LAST, o.id DESC
      ) AS employer_round
    FROM opportunities o JOIN categories c ON c.id=o.category_id ${where}
  ), provider_rounds AS (
    SELECT *, ROW_NUMBER() OVER (
      PARTITION BY category_id, provider
      ORDER BY employer_round, deadline ASC NULLS LAST, id DESC
    ) AS provider_round FROM employer_rounds
  ), feed_rounds AS (
    SELECT *, ROW_NUMBER() OVER (
      PARTITION BY category_id
      ORDER BY provider_round, employer_round, deadline ASC NULLS LAST, id DESC
    ) AS category_round FROM provider_rounds
  )`;
}

export const balancedFeedOrder = 'feed.category_round, feed.provider_round, feed.employer_round, o.deadline ASC NULLS LAST, o.id DESC';
