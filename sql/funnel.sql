-- Strict sequential funnel: signup -> profile -> first project -> retained (14+ days)
WITH s AS (SELECT user_id, MIN(timestamp) AS signup_ts FROM events WHERE event = 'signup' GROUP BY 1),
p AS (SELECT DISTINCT user_id FROM events WHERE event = 'profile_completed'),
pr AS (SELECT DISTINCT user_id FROM events WHERE event = 'project_created'),
r AS (
  SELECT DISTINCT e.user_id FROM events e JOIN s USING (user_id)
  WHERE e.event = 'session' AND e.timestamp >= s.signup_ts + INTERVAL '14 days'
)
SELECT
  COUNT(DISTINCT s.user_id)                                              AS signed_up,
  COUNT(DISTINCT p.user_id)                                              AS profile_completed,
  COUNT(DISTINCT CASE WHEN pr.user_id IS NOT NULL THEN p.user_id END)    AS project_created,
  COUNT(DISTINCT CASE WHEN pr.user_id IS NOT NULL AND r.user_id IS NOT NULL
                      THEN p.user_id END)                                AS retained_14d
FROM s
LEFT JOIN p  USING (user_id)
LEFT JOIN pr USING (user_id)
LEFT JOIN r  USING (user_id);
