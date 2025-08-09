from string import Template

APM_QUERY_TEMPLATE = Template("""
SELECT
  toStartOfInterval(t.eventDateTime, INTERVAL $interval_seconds SECOND) AS date,
  t.accountId,
  t.appId,
  $txn_select
  '$metric' AS metric,
  sum(t.$metric) AS value
FROM apm.transactions AS t
INNER JOIN (
  SELECT DISTINCT accountId, appId
  FROM apm.transactions
  WHERE
    accountId = '$account_id'
    AND eventDateTime >= '$start_date'
    AND eventDateTime <= '$end_date'
) AS active_apps
ON t.accountId = active_apps.accountId AND t.appId = active_apps.appId
WHERE
  t.accountId = '$account_id'
  AND t.eventDateTime >= '$start_date'
  AND t.eventDateTime <= '$end_date'
GROUP BY
  date, t.accountId, t.appId$txn_group_by
ORDER BY date ASC
""")

