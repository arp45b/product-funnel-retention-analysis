-- Weekly retention split by whether the user ever invited a teammate
WITH cohort AS (
  SELECT u.user_id, u.signup_date,
         EXISTS (SELECT 1 FROM events e WHERE e.user_id = u.user_id
                 AND e.event = 'teammate_invited') AS invited
  FROM users u
),
activity AS (
  SELECT c.invited,
         FLOOR(EXTRACT(EPOCH FROM (e.timestamp - c.signup_date)) / 604800) AS week,
         COUNT(DISTINCT e.user_id) AS active_users
  FROM events e JOIN cohort c USING (user_id)
  WHERE e.event = 'session'
  GROUP BY 1, 2
)
SELECT a.invited, a.week, a.active_users,
       ROUND(a.active_users::numeric / t.cohort_size, 3) AS retention
FROM activity a
JOIN (SELECT invited, COUNT(*) AS cohort_size FROM cohort GROUP BY 1) t USING (invited)
ORDER BY a.invited, a.week;
