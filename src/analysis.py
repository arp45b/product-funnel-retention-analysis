"""Funnel, retention and channel analysis. Writes charts + a summary to outputs/."""
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

users = pd.read_csv("data/users.csv", parse_dates=["signup_date"])
ev = pd.read_csv("data/events.csv", parse_dates=["timestamp"])
lines = []
def log(s=""):
    print(s); lines.append(s)

# ---------- 1. Funnel (strictly sequential) ----------
signup_map = users.set_index("user_id").signup_date
late_sessions = ev[(ev.event == "session")
                   & (ev.timestamp >= ev.user_id.map(signup_map) + pd.Timedelta(days=14))]
step_sets = [
    ("signup", set(users.user_id)),
    ("profile_completed", set(ev[ev.event == "profile_completed"].user_id)),
    ("project_created", set(ev[ev.event == "project_created"].user_id)),
    ("retained_week_2+", set(late_sessions.user_id)),
]
funnel_rows, prev = [], None
for name, ids in step_sets:
    prev = ids if prev is None else prev & ids   # must have completed every earlier step
    funnel_rows.append((name, len(prev)))
funnel = pd.Series(dict(funnel_rows))
step_conv = (funnel / funnel.shift(1)).round(3)
log("== FUNNEL ==")
for s in funnel.index:
    log(f"{s:20s} {funnel[s]:6,d}  ({funnel[s]/funnel.iloc[0]:.1%} of signups)"
        + ("" if s == "signup" else f"  step conv {step_conv[s]:.1%}"))

fig, ax = plt.subplots(figsize=(8, 4))
ax.barh(funnel.index[::-1], funnel.values[::-1], color="#3b6fb6")
for i, v in enumerate(funnel.values[::-1]):
    ax.text(v, i, f" {v:,} ({v/funnel.iloc[0]:.0%})", va="center")
ax.set_title("Product funnel: signup to retained user"); ax.set_xlim(0, funnel.iloc[0] * 1.2)
plt.tight_layout(); plt.savefig("outputs/funnel.png", dpi=150); plt.close()

# ---------- 2. Weekly retention by teammate invite ----------
inv = ev[ev.event == "teammate_invited"].groupby("user_id").timestamp.min()
users["invited"] = users.user_id.isin(inv.index)
s = ev[ev.event == "session"].merge(users[["user_id", "signup_date", "invited"]], on="user_id")
s["week"] = ((s.timestamp - s.signup_date).dt.days // 7)
act = s.groupby(["invited", "week"]).user_id.nunique().unstack(0).fillna(0)
sizes = users.groupby("invited").size()
ret = (act / sizes).loc[1:8]
log("\n== WEEKLY RETENTION (share of cohort active) ==")
log(ret.round(3).rename(columns={False: "no_invite", True: "invited"}).to_string())
w4 = ret.loc[4]
log(f"\nWeek-4 retention: invited {w4[True]:.1%} vs not invited {w4[False]:.1%} "
    f"({w4[True]/w4[False]:.1f}x)")

fig, ax = plt.subplots(figsize=(8, 4))
ax.plot(ret.index, ret[True] * 100, marker="o", label="Invited a teammate")
ax.plot(ret.index, ret[False] * 100, marker="o", label="Did not invite")
ax.set_xlabel("Weeks since signup"); ax.set_ylabel("% of cohort active")
ax.set_title("Retention by teammate-invite behaviour"); ax.legend(); ax.grid(alpha=.3)
plt.tight_layout(); plt.savefig("outputs/retention_by_invite.png", dpi=150); plt.close()

# ---------- 3. Channel quality ----------
retained = set(s[s.week >= 2].user_id)
users["retained"] = users.user_id.isin(retained)
ch = users.groupby("channel").agg(users=("user_id", "size"),
                                  invite_rate=("invited", "mean"),
                                  retained_w2=("retained", "mean")).round(3)
log("\n== CHANNEL QUALITY ==")
log(ch.sort_values("retained_w2", ascending=False).to_string())

fig, ax = plt.subplots(figsize=(7, 4))
c = ch.sort_values("retained_w2")
ax.barh(c.index, c.retained_w2 * 100, color="#2a9d8f")
ax.set_xlabel("% retained at week 2+"); ax.set_title("Retention by acquisition channel")
plt.tight_layout(); plt.savefig("outputs/channel_retention.png", dpi=150); plt.close()

# ---------- 4. Does inviting EARLY matter? (invite timing) ----------
first_inv = inv.rename("inv_ts").reset_index().merge(users[["user_id", "signup_date"]], on="user_id")
first_inv["days_to_invite"] = (first_inv.inv_ts - first_inv.signup_date).dt.days
first_inv["bucket"] = pd.cut(first_inv.days_to_invite, [-1, 1, 3, 7, 999],
                             labels=["0-1d", "2-3d", "4-7d", "8d+"])
first_inv["retained"] = first_inv.user_id.isin(retained)
log("\n== INVITE TIMING vs RETENTION ==")
log(first_inv.groupby("bucket", observed=True).retained.agg(["size", "mean"]).round(3).to_string())

open("outputs/summary.txt", "w").write("\n".join(lines))
