"""Generate a simulated product-events dataset for a workplace SaaS app.

The data is synthetic (fixed random seed) so the repo runs anywhere without
downloads. Behaviour is built in as assumptions, so findings describe the
simulation, not a real company. Swap in real data with the same schema
(users.csv, events.csv) and analysis.py will work unchanged.
"""
import numpy as np
import pandas as pd

rng = np.random.default_rng(42)
N_USERS = 12000
START = pd.Timestamp("2026-01-01")

channels = ["organic", "paid_search", "referral", "social"]
ch_p = [0.35, 0.30, 0.15, 0.20]
# channel quality: multiplier on step-completion odds
ch_q = {"organic": 1.0, "paid_search": 0.85, "referral": 1.25, "social": 0.7}

users, events = [], []
for uid in range(1, N_USERS + 1):
    signup = START + pd.Timedelta(days=int(rng.integers(0, 120)),
                                  minutes=int(rng.integers(0, 1440)))
    ch = rng.choice(channels, p=ch_p)
    plan = rng.choice(["free", "trial"], p=[0.7, 0.3])
    team_size = int(rng.choice([1, 2, 5, 10, 25, 50], p=[.25, .2, .25, .15, .1, .05]))
    users.append((uid, signup, ch, plan, team_size))
    q = ch_q[ch]
    events.append((uid, "signup", signup))

    t = signup
    if rng.random() < min(0.80 * q, 0.97):
        t += pd.Timedelta(minutes=int(rng.integers(2, 60)))
        events.append((uid, "profile_completed", t))
        # big leak: inviting a teammate
        invited = rng.random() < min(0.38 * q, 0.9)
        if invited:
            t_inv = t + pd.Timedelta(hours=int(rng.integers(1, 120)))
            events.append((uid, "teammate_invited", t_inv))
        # first project
        if rng.random() < (0.75 if invited else 0.45):
            t_proj = t + pd.Timedelta(hours=int(rng.integers(1, 96)))
            events.append((uid, "project_created", t_proj))
        # weekly activity: retention far higher for users who invited a teammate
        base = 0.62 if invited else 0.22
        alive = True
        for wk in range(1, 9):
            if not alive:
                break
            p = base * (0.88 ** (wk - 1))
            if rng.random() < p:
                ts = signup + pd.Timedelta(weeks=wk, hours=int(rng.integers(0, 150)))
                events.append((uid, "session", ts))
            else:
                alive = rng.random() < 0.35  # can lapse then return

pd.DataFrame(users, columns=["user_id", "signup_date", "channel", "plan", "team_size"]) \
    .to_csv("data/users.csv", index=False)
pd.DataFrame(events, columns=["user_id", "event", "timestamp"]) \
    .sort_values("timestamp").to_csv("data/events.csv", index=False)
print(f"users: {len(users):,}  events: {len(events):,}")
