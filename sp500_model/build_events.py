"""
Turn the snapshot panel + S&P 500 additions into a choice dataset:
one row per (event, candidate), with `chosen` = 1 for the company S&P added.

Two sources of addition events:
  * Wikipedia (complete from 2011): exact effective dates and names.
  * Holdings-derived (before WIKI_START): a company that is NOT in the Vanguard 500 fund
    at one 500-fund report and IS at the next one, and was already trading (in the
    universe) before. The exact date is unknown, so the event is dated at the midpoint
    between the two reports and the snapshot is the earlier report date.

For an event dated d:
  snapshot  = latest universe snapshot at least 14 days before d (within 120 days)
  pool      = U.S. common stocks NOT in the S&P 500 at the snapshot, with estimated float
              market cap >= POOL_CUT x the S&P 500 minimum in force on d; minus anyone
              known to have joined the S&P 500 between the snapshot and d
  winner    = the pool company matching the added company (name match for Wikipedia events)
Spin-offs of S&P 500 members are skipped (added automatically). Simultaneous additions are
separate events, each with the other winners removed from its pool.

Outputs data/choice_rows.csv.gz and data/event_qc.csv.
"""
from __future__ import annotations

import difflib
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
sys.path.insert(0, str(ROOT.parent / "sp500_criteria"))
from sp500_rules import mcap_threshold_bn  # noqa: E402

from build_panel import name_key  # noqa: E402

POOL_CUT = 0.4   # x S&P 500 minimum; the float rule is 0.5, slack for estimation error
WIKI_START = pd.Timestamp("2011-01-01")
PENDING_DATE = __import__("os").environ.get("PENDING_DATE", "2026-11-18")
INELIGIBLE = re.compile(r"\bL\.?P\.?\b|\bLLC\b|royalty|\bunits?\b|tracking|\bETF\b|\bfund\b", re.I)


def sim(a: str, b: str) -> float:
    if not a or not b:
        return 0.0
    if a == b or a.startswith(b + " ") or b.startswith(a + " "):
        return 1.0
    return difflib.SequenceMatcher(None, a, b).ratio()


def asof_lag(p: pd.DataFrame, col: str, days: int, tol: int) -> pd.Series:
    """Value of `col` for the same company about `days` earlier (nearest within `tol` days)."""
    left = p[["key", "period_end"]].assign(target=p.period_end - pd.Timedelta(days=days)).reset_index()
    right = p[["key", "period_end", col]].rename(columns={"period_end": "t_prev", col: "prev"})
    left = left.sort_values("target")
    right = right.sort_values("t_prev")
    m = pd.merge_asof(left, right, left_on="target", right_on="t_prev", by="key",
                      direction="nearest", tolerance=pd.Timedelta(days=tol))
    return m.set_index("index")["prev"].reindex(p.index)


def add_history_features(panel: pd.DataFrame) -> pd.DataFrame:
    """Time-series features per company (linked by name key across snapshots)."""
    p = panel.copy()
    p["log_mcap"] = np.log(p.est_float_mcap)
    p["growth_1q"] = p.log_mcap - asof_lag(p, "log_mcap", 91, 35)
    p["growth_4q"] = p.log_mcap - asof_lag(p, "log_mcap", 365, 60)
    first_seen = p.groupby("key").period_end.transform("min")
    prev_seen = p.sort_values("period_end").groupby("key").period_end.shift(1).reindex(p.index)
    p["new_name"] = (prev_seen.isna() | ((p.period_end - prev_seen).dt.days > 200)).astype(bool)
    p["years_listed"] = (p.period_end - first_seen).dt.days / 365.25
    p["quarters_listed"] = p.years_listed * 4      # kept for backward compatibility
    mid = p.in_mid400.astype(float).fillna(0) == 1
    first_mid = p.period_end.where(mid).groupby(p.key).transform("min")
    p["years_in_mid400"] = ((p.period_end - first_mid).dt.days / 365.25).where(mid, 0.0).fillna(0.0)
    p["q_in_mid400"] = p.years_in_mid400 * 4
    sp = p.in_sp500.astype(float).fillna(0) == 1
    first_sp = p.period_end.where(sp).groupby(p.key).transform("min")
    p["was_in_sp500"] = ((first_sp < p.period_end) & ~sp).astype(float)
    # "waiting list": years continuously above 50% of the S&P 500 minimum while not a member
    thr = p.period_end.map(lambda t: mcap_threshold_bn(t.date()) * 1e9)
    above = (p.est_float_mcap >= 0.5 * thr) & ~sp
    p = p.sort_values(["key", "period_end"])
    above = above.loc[p.index]
    run_id = (~above).groupby(p.key).cumsum()
    start = p.period_end.where(above).groupby([p.key, run_id]).transform("min")
    p["years_above_cut"] = ((p.period_end - start).dt.days / 365.25).where(above, 0.0).fillna(0.0)
    return p.sort_index()


def derived_events(panel: pd.DataFrame, before: pd.Timestamp) -> pd.DataFrame:
    """Additions inferred from consecutive Vanguard 500 fund reports (pre-Wikipedia era)."""
    rep = panel.dropna(subset=["in_sp500_asof"])
    reports = sorted(pd.to_datetime(rep.in_sp500_asof.unique()))
    members = {pd.Timestamp(d): set(g.key[g.in_sp500 == True])            # noqa: E712
               for d, g in rep.groupby(pd.to_datetime(rep.in_sp500_asof))}
    out = []
    for a, b in zip(reports[:-1], reports[1:]):
        if b >= before or (b - a).days > 120:
            continue
        new = members[b] - members[a]
        for k in sorted(new):
            mid = (a + (b - a) / 2).normalize()
            out.append({"event_date": mid, "added_ticker": k.replace(" ", "_")[:20], "added_name": k,
                        "removed_ticker": None, "removed_name": None, "reason": "", "reason_type": "derived",
                        "derived": True, "report_before": a, "report_after": b})
    return pd.DataFrame(out)


def main() -> None:
    panel = pd.read_csv(DATA / "panel.csv.gz", parse_dates=["period_end"], dtype={"cusip": str},
                        low_memory=False)
    panel["in_sp500_asof"] = pd.to_datetime(panel["in_sp500_asof"])
    panel = add_history_features(panel)
    periods = np.array(sorted(panel.period_end.unique()))

    wiki = pd.read_csv(DATA / "sp500_events.csv", parse_dates=["event_date"])
    wiki = wiki[wiki.event_date >= WIKI_START].assign(derived=False)
    der = derived_events(panel, WIKI_START)
    ev = pd.concat([der, wiki], ignore_index=True)
    ev = ev[ev.event_date >= pd.Timestamp(periods[0]) + pd.Timedelta(days=15)]
    # a "pending" opening as of PENDING_DATE: the live candidate pool to score (no winner)
    pend = pd.Timestamp(PENDING_DATE)
    ev = pd.concat([ev, pd.DataFrame([{"event_date": pend, "added_ticker": "PENDING", "added_name": None,
                                       "reason": "", "reason_type": "pending", "derived": False}])],
                   ignore_index=True)
    print(f"events: {len(der)} holdings-derived (before {WIKI_START.date()}), {len(wiki)} Wikipedia",
          file=sys.stderr)

    # names of every Wikipedia addition, to drop companies that joined between snapshot and event
    all_adds = pd.read_csv(DATA / "sp500_events.csv", parse_dates=["event_date"])
    all_adds["key"] = all_adds.added_name.fillna("").map(name_key)

    rows, qc = [], []
    for (d, is_der), day in ev.groupby(["event_date", "derived"]):
        if is_der:
            snap = pd.Timestamp(day.report_before.iloc[0])
            snaps = periods[periods <= snap]
            snap = snaps[-1] if len(snaps) else None
        elif day.reason_type.iloc[0] == "pending":
            snaps = periods[periods <= d]
            snap = snaps[-1] if len(snaps) else None
        else:
            snaps = periods[periods < d - pd.Timedelta(days=14)]
            snap = snaps[-1] if len(snaps) else None
        if snap is None or (d - snap).days > 120:
            for _, e in day.iterrows():
                qc.append({"event_date": d, "added": e.added_name, "status": "no_snapshot"})
            continue
        thr = mcap_threshold_bn(d.date()) * 1e9
        cur = panel[panel.period_end == snap]
        # who is in the S&P 500 at the first 500-fund report on/after d
        later = panel[(panel.in_sp500_asof >= d)]
        first_rep = later.in_sp500_asof.min()
        joined = set(later.key[(later.in_sp500_asof == first_rep) & (later.in_sp500 == True)])  # noqa: E712
        # anyone flagged in the 500 at a report strictly between snapshot and d joined already
        mid = panel[(panel.in_sp500_asof > cur.in_sp500_asof.max())
                    & (panel.in_sp500_asof < d - pd.Timedelta(days=10))]
        joined_before = set(mid.key[mid.in_sp500 == True])                     # noqa: E712
        # membership is known as of the 500 fund's last report <= snapshot; drop anyone added since
        known_asof = cur.in_sp500_asof.max()
        since = known_asof if pd.notna(known_asof) else snap
        earlier_adds = all_adds[(all_adds.event_date > since) & (all_adds.event_date < d)].key.tolist()
        pool = cur[(cur.in_sp500 != True)                                     # noqa: E712
                   & (cur.inv_country.fillna("US") == "US")
                   & (cur.est_float_mcap >= POOL_CUT * thr)
                   & ~cur.name.fillna("").str.contains(INELIGIBLE)
                   & ~cur.key.isin(joined_before)].copy()
        if earlier_adds:
            drop = pool.key.map(lambda x: max(sim(x, k) for k in earlier_adds) >= 0.9)
            pool = pool[~drop]
        # likely renames / re-organisations of current members (same-ish name, similar size)
        # compare with members as of the 500 fund's last report (old names may be gone by now)
        ref = panel[(panel.period_end == known_asof)] if pd.notna(known_asof) else cur
        ref = ref if len(ref) else cur
        mem = ref[ref.in_sp500 == True][["key", "est_float_mcap"]]                  # noqa: E712
        big = (pool.est_float_mcap >= thr) & pool.new_name
        if big.any() and len(mem):
            mem_s = mem.assign(s=mem.key.str.replace(" ", ""))

            def is_rename(k, m):
                ks = k.replace(" ", "")
                c = mem_s[(mem_s.est_float_mcap / m).between(0.6, 1.6)]
                return bool(c.s.map(lambda x: len(x) >= 5 and (ks.startswith(x) or x.startswith(ks)
                                                                or difflib.SequenceMatcher(None, ks, x).ratio() >= 0.85)).any())
            ren = pool[big].apply(lambda r: is_rename(r.key, r.est_float_mcap), axis=1)
            pool = pool.drop(index=ren[ren].index)
        if day.reason_type.iloc[0] == "pending":
            pe = pool.copy()
            pe["chosen"] = 0
            pe["event_id"] = f"PENDING_{d.date()}"
            pe["event_date"] = d
            pe["reason_type"] = "pending"
            pe["derived"] = False
            pe["threshold"] = thr
            pe["snapshot_age_days"] = (d - snap).days
            pe["removed_name"] = None
            rows.append(pe)
            qc.append({"event_date": d, "added": "PENDING", "status": "pending", "pool_size": len(pe)})
            continue
        winners = {}
        for i, e in day.iterrows():
            if not is_der and e.reason_type == "spinoff" and "spin" in str(e.reason).lower() \
                    and name_key(str(e.added_name)).split(" ")[0] in str(e.reason).lower():
                qc.append({"event_date": d, "added": e.added_name, "status": "spinoff_skipped"})
                continue
            k = e.added_name if is_der else name_key(str(e.added_name))
            if is_der:
                hit = pool.index[pool.key == k]
                if len(hit):
                    winners[i] = hit[0]
                    continue
            else:
                cand = pool[pool.key.isin(joined)]
                scores = cand.key.map(lambda x: sim(k, x))
                if len(scores) and scores.max() >= 0.75:
                    winners[i] = scores.idxmax()
                    continue
            allk = cur.key.map(lambda x: sim(k, x))
            if len(allk) and allk.max() >= 0.75:
                r = cur.loc[allk.idxmax()]
                why = ("already_in_sp500_fund" if r.in_sp500 == True else      # noqa: E712
                       "below_pool_cut" if r.est_float_mcap < POOL_CUT * thr else
                       "not_us_or_ineligible" if r.name and (INELIGIBLE.search(str(r.name)) or
                                                             str(r.inv_country) not in ("US", "nan")) else
                       "not_joined_by_next_report")
                qc.append({"event_date": d, "added": e.added_name, "status": why, "derived": is_der,
                           "est_mcap_bn": r.est_float_mcap / 1e9, "thr_bn": thr / 1e9})
            else:
                qc.append({"event_date": d, "added": e.added_name, "status": "not_in_panel", "derived": is_der})
        for i, w in winners.items():
            e = day.loc[i]
            others = [v for j, v in winners.items() if j != i]
            pe = pool.drop(index=others).copy()
            pe["chosen"] = (pe.index == w).astype(int)
            pe["event_id"] = f"{d.date()}_{e.added_ticker}"
            pe["event_date"] = d
            pe["reason_type"] = e.reason_type
            pe["derived"] = is_der
            pe["threshold"] = thr
            pe["snapshot_age_days"] = (d - snap).days
            pe["removed_name"] = e.removed_name
            rows.append(pe)
            qc.append({"event_date": d, "added": e.added_name, "status": "ok", "derived": is_der,
                       "pool_size": len(pe), "matched_name": pool.loc[w, "name"]})
    out = pd.concat(rows, ignore_index=True)
    out.to_csv(DATA / "choice_rows.csv.gz", index=False)
    q = pd.DataFrame(qc)
    q.to_csv(DATA / "event_qc.csv", index=False)
    print(q.groupby(["derived", "status"]).size().to_string(), file=sys.stderr)
    print(f"events: {out.event_id.nunique()}, rows: {len(out)}, "
          f"median pool: {out.groupby('event_id').size().median():.0f}, "
          f"median snapshot age: {out.groupby('event_id').snapshot_age_days.first().median():.0f} days",
          file=sys.stderr)


if __name__ == "__main__":
    main()
