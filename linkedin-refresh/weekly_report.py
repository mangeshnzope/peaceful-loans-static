#!/usr/bin/env python3
"""Build the weekly email report from the dashboard data (standard library only).

  python3 -I weekly_report.py            # prints subject, then plain-text body
  python3 -I weekly_report.py --html     # prints subject, then HTML body

Shows TG numbers first; total impressions only where the data has them.
Never includes passwords. Links to the dashboard page.
"""
import json, sys
from datetime import date, timedelta
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "creator-chart/data/creator_chart_dashboard_data.json"
URL = "https://peaceful-loans.com/linkedin-analytics"
d = json.loads(DATA.read_text())
if "--coverage" in sys.argv:
    # Gate for the team email: send only when 90%+ of posts have button data.
    have = sum(1 for p in d["posts"] if p.get("custom_button_clicks") is not None)
    total_posts = len(d["posts"])
    print("ok" if have / total_posts >= 0.9 else "hold", have, total_posts)
    sys.exit(0)
A = list(d["posts"])  # every post, before the Creator Chart filter (used for the insights, which need the larger sample)
# Posts are tagged Creator Chart / Peaceful-Loans. The email reports Creator Chart posts only (the agreed measurement).
if any(p.get("created_by") for p in d["posts"]):
    d["posts"] = [p for p in d["posts"] if p.get("created_by") == "Creator Chart"]
D = lambda s: date.fromisoformat(s)
fd = lambda s: D(s).strftime("%-d %b")
n = lambda x: "–" if x is None else f"{round(x):,}"
pc = lambda x: "–" if x is None else f"{x:.1f}%"


def chg(a, b):
    return "" if not a or not b else f" ({(a - b) / b * 100:+.0f}% vs prior week)"


weeks = [w for w in d["weekly"] if (D(w["week_end"]) - D(w["week_start"])).days == 6 and w["tg_impressions"] is not None]
w, prev = weeks[-1], (weeks[-2] if len(weeks) > 1 else None)
era = [x for x in weeks if x["week_start"] >= "2026-08-17"]
posts = [p for p in d["posts"] if w["week_start"] <= p["published"] <= w["week_end"]]
top = sorted((p for p in posts if p["tg_impressions_lifetime"] is not None),
             key=lambda p: -p["tg_impressions_lifetime"])[:3]
btn = [p for p in posts if p.get("custom_button_clicks") is not None]
m = d["monthly"][-1]
gaps = sum(1 for p in d["posts"] if p.get("impressions_total") is None)

L = []
L.append(f"Week {fd(w['week_start'])} – {fd(w['week_end'])} {D(w['week_end']).year}")
L.append(f"TG impressions: {n(w['tg_impressions'])}{chg(w['tg_impressions'], prev and prev['tg_impressions'])}")
L.append(f"TG share of views: {pc(w['tg_share_pct'])}" +
         (f" (prior week {pc(prev['tg_share_pct'])})" if prev else ""))
if w.get("impressions_total") is not None:
    L.append(f"Total impressions: {n(w['impressions_total'])}")
L.append(f"Engagements: {n(w['engagements'])} · New followers: {n(w['new_followers'])} · Posts published: {w['posts_published']}")
if w.get("tg_people_reached_est"):
    L.append(f"Estimated TG people reached: {n(w['tg_people_reached_est'])} (TG frequency {w['tg_frequency_est']}x, goal 6x)")
if era:
    L.append(f"Creator Chart era average: {n(sum(x['tg_impressions'] for x in era) / len(era))} TG impressions a week over {len(era)} weeks")
L.append("")
L.append(f"Month to date ({fd(m['month_start'])} – {fd(m['month_end'])}): {n(m['tg_impressions'])} TG impressions at {pc(m['tg_share_pct'])}")
L.append("")
if top:
    L.append("Top posts this week by TG impressions (lifetime so far):")
    for p in top:
        L.append(f"  - {fd(p['published'])} {p['title'][:70]} · {n(p['tg_impressions_lifetime'])} TG ({pc(p['tg_share_pct'])})")
    L.append("")
allb = [p for p in d["posts"] if p.get("custom_button_clicks") is not None and p.get("impressions_total")]
tot_clicks = sum(p["custom_button_clicks"] for p in allb)
L.append("PREMIUM BUTTON ('Visit my website', opens peaceful-loans.com): clicks per post, lifetime so far")
if btn:
    L.append(f"  Posts published this week: {sum(p['custom_button_clicks'] for p in btn)} clicks "
             f"({len(btn)} of {len(posts)} posts have button data).")
else:
    L.append("  Posts published this week: no button data yet.")
L.append(f"  All posts with button data: {tot_clicks} clicks across {len(allb)} of {len(d['posts'])} posts "
         f"(the button exists from 28 Oct 2026; older posts are being filled in).")
L.append("")


def rate(ps):
    imp = sum(p["impressions_total"] for p in ps)
    return sum(p["custom_button_clicks"] for p in ps) / imp * 1000 if imp else 0


def groups(key):
    g = {}
    for p in allb:
        g.setdefault(p.get(key) or "Unknown", []).append(p)
    return g


L.append("WHAT WORKED AND WHAT DID NOT (getting people to click the button)")
if len(allb) < 8:
    L.append(f"  Early read only: {len(allb)} posts have button data, too few for conclusions. Treat as a hint, not a result.")
ranked = sorted(allb, key=lambda p: -p["custom_button_clicks"] / p["impressions_total"])
worked = [p for p in ranked if p["custom_button_clicks"] > 0][:3]
if worked:
    L.append("  Worked (most clicks per 1,000 total impressions):")
    for p in worked:
        L.append(f"    - {fd(p['published'])} [{p['type']}] {p['title'][:55]}: {p['custom_button_clicks']} click{'s' if p['custom_button_clicks'] != 1 else ''} on "
                 f"{n(p['impressions_total'])} impressions ({rate([p]):.1f} per 1,000)")
failed = sorted((p for p in allb if p["custom_button_clicks"] == 0), key=lambda p: -p["impressions_total"])[:3]
if failed:
    L.append("  Did not work (no clicks despite reach):")
    for p in failed:
        L.append(f"    - {fd(p['published'])} [{p['type']}] {p['title'][:55]}: 0 clicks on {n(p['impressions_total'])} impressions")
for key, label in (("type", "post type"), ("image_type", "image")):
    gs = {k: v for k, v in groups(key).items() if len(v) >= 2}
    if len(gs) >= 2:
        order = sorted(gs.items(), key=lambda kv: -rate(kv[1]))
        L.append(f"  By {label} (groups with 2+ posts): " + "; ".join(
            f"{k} {rate(v):.1f} per 1,000 ({len(v)} posts)" for k, v in order))
L.append("")
L.append(f"Dashboard: {URL}")
if gaps:
    L.append(f"Note: {gaps} older posts are still waiting for their total-impressions / button data (slow backfill in progress).")

subject = f"Premium button clicks: week of {fd(w['week_start'])} – {fd(w['week_end'])}"
print("SUBJECT:", subject)
print()
if "--html" in sys.argv:
    import html
    esc = html.escape
    # Button-clicks-only email. Mobile-first, email-safe (bgcolor attrs, background-color, table bars).
    BLUE, RED, AMBER = "#1A4CC8", "#E84118", "#FFB800"
    INK, BODY, GROUND, HAIR, MUTED = "#1a1a1a", "#4a4a4a", "#fbfaf7", "#e5e7eb", "#6b7280"
    BAR = "#9DB4EE"
    SERIF = "Georgia,Times New Roman,serif"
    SANS = "Inter,-apple-system,Segoe UI,Helvetica,Arial,sans-serif"
    LOGO = "https://peaceful-loans.com/assets/logo-horizontal.png"
    LINK = f"{URL}#clicks"
    clk = lambda p: p["custom_button_clicks"]
    s_ = lambda x: "" if x == 1 else "s"

    allc = [p for p in d["posts"] if p.get("custom_button_clicks") is not None]
    ncl = len(allc)
    npost = len(d["posts"])
    tot = sum(clk(p) for p in allc)
    wk = [p for p in posts if p.get("custom_button_clicks") is not None]
    wk_clicks = sum(clk(p) for p in wk)
    avg_post = lambda ps: sum(clk(p) for p in ps) / len(ps) if ps else 0

    # last week's posts, only if every one of them has button data
    pw = [p for p in d["posts"] if prev and prev["week_start"] <= p["published"] <= prev["week_end"]]
    pw_ok = bool(pw) and all(p.get("custom_button_clicks") is not None for p in pw)
    pw_clicks = sum(clk(p) for p in pw) if pw_ok else None

    def chip(txt, color, bg, arrow):
        return (f"<table role='presentation' cellpadding='0' cellspacing='0'><tr><td bgcolor='{bg}' "
                f"style='background-color:{bg};border-radius:999px;padding:4px 11px;font-size:13px;font-weight:bold;color:{color};white-space:nowrap'>"
                f"{arrow}&nbsp;{txt}</td></tr></table>")

    if wk:
        headline = f"{wk_clicks} click{s_(wk_clicks)} on the button from this week's Creator Chart posts."
    else:
        headline = "No button data for this week's posts yet."

    def card(title_, big, sub, pad="16px"):
        return (f"<table role='presentation' width='100%' cellpadding='0' cellspacing='0'><tr>"
                f"<td bgcolor='#ffffff' style='background-color:#ffffff;border:1px solid {HAIR};border-radius:8px;padding:{pad}'>"
                f"<div style='font-size:12px;font-weight:bold;letter-spacing:1px;text-transform:uppercase;color:{MUTED}'>{title_}</div>"
                f"<div style='font-family:{SERIF};font-size:34px;font-weight:bold;line-height:40px;padding:6px 0 8px;color:{INK}'>{big}</div>"
                f"{sub}</td></tr></table>")

    if pw_clicks is None:
        vs = f"<div style='font-size:13px;color:{MUTED}'>{len(wk)} of {len(posts)} posts have data</div>"
    elif wk_clicks >= pw_clicks:
        vs = chip(f"{wk_clicks - pw_clicks} vs last week's Creator Chart posts ({pw_clicks})", BLUE, "#EAF0FD", "&#9650;")
    else:
        vs = chip(f"{pw_clicks - wk_clicks} vs last week's Creator Chart posts ({pw_clicks})", RED, "#FDECE8", "&#9660;")
    c1 = card("Button clicks, Creator Chart posts this week", str(wk_clicks), vs)
    c2 = card("Clicks per post", f"{avg_post(wk):.1f}" if wk else "–", f"<div style='font-size:13px;color:{MUTED}'>this week's posts</div>", pad="14px")
    c3 = card("Creator Chart posts so far", str(tot), f"<div style='font-size:13px;color:{MUTED}'>on {ncl} posts</div>", pad="14px")

    # bars: Creator Chart button clicks per week (Mon-Sun), latest 8 weeks, to match the weekly target
    from datetime import timedelta as _tdb
    _wk = {}
    for p in allc:
        k_ = (D(p["published"]) - _tdb(days=D(p["published"]).weekday())).isoformat()
        _wk[k_] = _wk.get(k_, 0) + clk(p)
    _base = D(w["week_start"])
    latest = [((_base - _tdb(days=7 * j)).isoformat()) for j in range(7, -1, -1)]
    vals = [_wk.get(k_, 0) for k_ in latest]
    mx = max(vals + [1])
    bars = ""
    for i, (k_, v) in enumerate(zip(latest, vals)):
        h = max(3, round(v / mx * 90))
        last = i == len(latest) - 1
        col = BLUE if last else BAR
        bars += (f"<td valign='bottom' align='center' style='padding:0 2px'>"
                 f"<div style='font-size:12px;color:{INK if last else MUTED};font-weight:{'bold' if last else 'normal'};padding-bottom:3px'>{v}</div>"
                 f"<table role='presentation' width='100%' cellpadding='0' cellspacing='0'><tr><td bgcolor='{col if v else HAIR}' height='{h}' style='background-color:{col if v else HAIR};height:{h}px;line-height:{h}px;font-size:{h}px'>&nbsp;</td></tr></table>"
                 f"<div style='font-size:10px;color:{MUTED};padding-top:4px'>{fd(k_).replace(' ', '&nbsp;')}</div></td>")

    def bucket(p):
        t = (p.get("time") or "").upper()
        try:
            hh = int(t.split(":")[0]) % 12 + (12 if "PM" in t else 0)
        except ValueError:
            return None
        return "mornings" if hh < 12 else "afternoons" if hh < 17 else "evenings"

    FMT = {"Media (ugcPost)": "image/video posts", "Text/share": "text posts"}
    DIMS = [("post type", lambda p: p.get("type")),
            ("image", lambda p: p.get("image_type") or "No image"),
            ("format", lambda p: FMT.get(p.get("format"), p.get("format"))),
            ("posting day", lambda p: p.get("weekday")),
            ("posting time", bucket)]

    _dt = D(d["meta"]["data_to"])
    allset = [p for p in A if p.get("custom_button_clicks") is not None and D(p["published"]) <= _dt - timedelta(days=7)]

    def pattern_insights():
        """Same rule as the dashboard: 10+ posts, 1.25x the average to do more, 0.6x or less to do less,
        and a 'do more' group must still beat the average without its single best post."""
        more, less = [], []
        b_all = avg_post(allset)
        for label, fn in DIMS:
            g = {}
            for p in allset:
                g.setdefault(fn(p), []).append(p)
            for a, v in g.items():
                if not a or a == "Unclassified" or len(v) < 10:
                    continue
                r = avg_post(v)
                rob = (sum(clk(p) for p in v) - max(clk(p) for p in v)) / (len(v) - 1)
                item = dict(label=label, name=a, v=v, r=r, x=(r / b_all if b_all else 0))
                if b_all and r >= 1.25 * b_all and rob >= b_all:
                    more.append(item)
                elif b_all and r <= 0.6 * b_all:
                    less.append(item)
        return sorted(more, key=lambda c: -c["x"])[:2], sorted(less, key=lambda c: c["x"])[:2]

    pats_more, pats_less = [], []
    pats = []
    left_days = -(-(npost - len([p for p in d["posts"] if p.get("custom_button_clicks") is not None])) // 5)

    def pat_line(txt, sub, color):
        return (f"<div style='padding:9px 0;border-top:1px solid {HAIR};font-size:14px;line-height:20px;color:{BODY}'>"
                f"<b style='color:{color}'>{txt}</b><br>{sub}</div>")

    more_html = "".join(pat_line(esc(str(c["name"])), f"{c['r']:.1f} clicks per post &middot; {len(c['v'])} posts &middot; {c['x']:.1f}x the average &middot; by {c['label']}, all posts", BLUE) for c in pats_more)
    less_html = "".join(pat_line(esc(str(c["name"])), f"{c['r']:.1f} clicks per post &middot; {len(c['v'])} posts &middot; {c['x']:.1f}x the average &middot; by {c['label']}, all posts", RED) for c in pats_less)
    early_html = pat_line("Too early to call a pattern",
                          f"No kind of post has 10 posts yet on both sides of a comparison. We only call a pattern once there are 10+ posts of each kind.", MUTED)

    def ex(p, color):
        return (f"<div style='padding:9px 0;border-top:1px solid {HAIR};font-size:14px;line-height:20px;color:{BODY}'>"
                f"<b style='color:{color}'>{clk(p)} click{s_(clk(p))}</b><br>"
                f"&ldquo;{esc(p['title'][:58])}&hellip;&rdquo;<br>"
                f"<span style='font-size:12px;color:{MUTED}'>{esc(p['type'])} &middot; {fd(p['published'])}</span></div>")

    by_clicks = sorted(allc, key=lambda p: (-clk(p), p["published"]), reverse=False)
    top3 = [p for p in by_clicks if clk(p) > 0][:3]
    rest = [p for p in allc if p not in top3]
    worst3 = sorted(rest, key=lambda p: (clk(p), p["published"]))[:3]
    w_html = "".join(ex(p, BLUE) for p in top3) or f"<div style='font-size:14px;color:{MUTED};border-top:1px solid {HAIR};padding-top:9px'>None yet</div>"
    f_html = "".join(ex(p, RED) for p in worst3) or f"<div style='font-size:14px;color:{MUTED};border-top:1px solid {HAIR};padding-top:9px'>None yet</div>"

    def box(inner):
        return (f"<table role='presentation' width='100%' cellpadding='0' cellspacing='0'><tr>"
                f"<td bgcolor='#ffffff' style='background-color:#ffffff;border:1px solid {HAIR};border-radius:8px;padding:16px'>{inner}</td></tr></table>")

    def title(t, color, arrow):
        return f"<div style='font-family:{SERIF};font-size:18px;font-weight:bold;color:{INK};padding-bottom:6px'><span style='color:{color}'>{arrow}</span> {t}</div>"

    gap = "<tr><td height='12' style='height:12px;line-height:12px;font-size:12px'>&nbsp;</td></tr>"
    if pats:
        pat_boxes = ""
        if pats_more:
            pat_boxes += f"<tr><td>{box(title('Do more of this', BLUE, '&#9650;') + more_html)}</td></tr>{gap}"
        if pats_less:
            pat_boxes += f"<tr><td>{box(title('Do less of this', RED, '&#9660;') + less_html)}</td></tr>{gap}"
    else:
        pat_boxes = ""


    # ---------- commentary + a new insight every week ----------
    import hashlib
    from datetime import timedelta as _td
    LOG = Path(__file__).resolve().parent / "insight_log.json"
    try:
        ilog = json.loads(LOG.read_text())
    except Exception:
        ilog = {"weeks": []}
    MIN_N = 10
    data_to = D(d["meta"]["data_to"])
    settled = [p for p in A if p.get("custom_button_clicks") is not None and D(p["published"]) <= data_to - _td(days=7)]
    avg_ = lambda ps: sum(clk(p) for p in ps) / len(ps) if ps else 0
    base = avg_(settled)
    hit_ = lambda ps: sum(1 for p in ps if clk(p) > 0) / len(ps) * 100 if ps else 0
    ATTR = {"post type": lambda p: p.get("type"),
            "image": lambda p: p.get("image_type"),
            "posting day": lambda p: p.get("weekday"),
            "posting time": bucket}
    def grp(fn, ps):
        g = {}
        for p in ps:
            k = fn(p)
            if k and k != "Unclassified":
                g.setdefault(k, []).append(p)
        return g
    def big(label, ps=None):
        g = grp(ATTR[label], settled if ps is None else ps)
        return {k: v for k, v in g.items() if len(v) >= MIN_N}
    pl = lambda n_, w_: w_ if n_ == 1 else w_ + "s"

    def f_best(label):
        def f():
            g = big(label)
            if len(g) < 2:
                return None
            k, v = max(g.items(), key=lambda kv: avg_(kv[1]))
            r = avg_(v)
            rob = (sum(clk(p) for p in v) - max(clk(p) for p in v)) / (len(v) - 1)  # without its single best post
            if base <= 0 or r < 1.25 * base or rob < base:
                return None
            return dict(key=f"{label}:{k}:best", head=f"{str(k)[:1].upper() + str(k)[1:]} {'are' if label == 'posting time' else 'is'} our strongest {label}", body=f"{r:.1f} button clicks per post, {r / base:.1f}x our average of {base:.1f}. {hit_(v):.0f}% of these posts earned at least one click.", proof=f"{len(v)} posts, {sum(clk(p) for p in v)} clicks. Worth doing more of.", impact=abs((r - base) * len(v)))
        return f
    def f_worst(label):
        def f():
            g = big(label)
            if len(g) < 2:
                return None
            k, v = min(g.items(), key=lambda kv: avg_(kv[1]))
            r = avg_(v)
            if base <= 0 or r > 0.6 * base:
                return None
            return dict(key=f"{label}:{k}:worst", head=f"{str(k)[:1].upper() + str(k)[1:]} {'are' if label == 'posting time' else 'is'} not pulling their weight" if label == "posting time" else f"{str(k)[:1].upper() + str(k)[1:]} is not pulling its weight", body=f"{r:.1f} clicks per post against an average of {base:.1f}. Only {hit_(v):.0f}% of these posts earned any click. Try a new angle before making more.", proof=f"{len(v)} posts, {sum(clk(p) for p in v)} clicks ({label}).", impact=abs((r - base) * len(v)))
        return f
    def f_image():
        g = big("image")
        if len(g) < 2:
            return None
        o = sorted(g.items(), key=lambda kv: -avg_(kv[1]))
        (bk, bv), (wk_, wv) = o[0], o[-1]
        if avg_(bv) <= 0 or avg_(bv) < 1.5 * avg_(wv):
            return None
        return dict(key=f"image:{bk}>{wk_}", head=f"{bk} beats {wk_} on clicks", body=f"{bk}: {avg_(bv):.1f} clicks per post over {len(bv)} posts. {wk_}: {avg_(wv):.1f} over {len(wv)} posts.", proof="These posts differ in other ways too, so read it as a strong signal, not proof.", impact=abs(avg_(bv) - avg_(wv)) * min(len(bv), len(wv)))
    def f_hit():
        if len(settled) < MIN_N:
            return None
        z = [p for p in settled if clk(p) == 0]
        win = [p for p in settled if clk(p) > 0]
        return dict(key="hit", head=f"{len(z) / len(settled) * 100:.0f}% of posts earn no clicks at all", body=f"Of {len(settled)} settled posts, {len(win)} earned at least one click. When a post does get clicks, it averages {avg_(win):.1f}. Reach alone is not the problem, the ask is.", proof="Posts from the last 7 days are left out until their clicks settle.", impact=len(z) * base * 0.4)
    def f_conc():
        if len(settled) < MIN_N:
            return None
        top3 = sorted(settled, key=lambda p: -clk(p))[:3]
        tc, ac = sum(clk(p) for p in top3), sum(clk(p) for p in settled)
        if not ac:
            return None
        return dict(key="concentration", head=f"3 posts brought {tc / ac * 100:.0f}% of all clicks", body=f"{tc} of {ac} clicks came from 3 of {len(settled)} posts. Big winners are rare, which is why every experiment needs {MIN_N} posts before we judge it.", proof="Lifetime clicks, settled posts only.", impact=tc * 0.3)
    def f_owner():
        cc = [p for p in settled if p.get("created_by") == "Creator Chart"]
        pl_ = [p for p in settled if p.get("created_by") == "Peaceful-Loans"]
        if len(cc) < MIN_N or len(pl_) < MIN_N:
            return None
        return dict(key="owner", head=(f"Peaceful-Loans posts earn {avg_(pl_) / avg_(cc):.1f}x the clicks of Creator Chart posts" if avg_(pl_) >= avg_(cc) and avg_(cc) else f"Creator Chart posts earn {avg_(cc) / avg_(pl_):.1f}x the clicks of Peaceful-Loans posts" if avg_(pl_) else "Creator Chart posts against Peaceful-Loans posts"), body=f"Creator Chart: {avg_(cc):.1f} clicks per post over {len(cc)} posts. Peaceful-Loans: {avg_(pl_):.1f} over {len(pl_)} posts.", proof="Both sets are tracked every week.", impact=abs(avg_(cc) - avg_(pl_)) * min(len(cc), len(pl_)))
    def f_tail():
        try:
            snaps = json.loads((DATA.parent / "click_snapshots.json").read_text())
        except Exception:
            return None
        if len(snaps) < 2:
            return None
        new = snaps[-1]
        old = next((x for x in reversed(snaps[:-1]) if (D(new["taken_at"][:10]) - D(x["taken_at"][:10])).days >= 5), None)
        if not old:
            return None
        pub = {p["post_id"]: p["published"] for p in A}
        gain = sum(max(0, c - old["clicks"].get(i, 0)) for i, c in new["clicks"].items() if i in old["clicks"] and i in pub and D(pub[i]) <= D(old["taken_at"][:10]) - _td(days=14))
        if gain < 1:
            return None
        return dict(key="tail", head=f"Old posts are still earning: {gain} click{'s' if gain != 1 else ''}", body=f"Between {fd(old['taken_at'][:10])} and {fd(new['taken_at'][:10])}, posts more than two weeks old gained {gain} more button click{'s' if gain != 1 else ''}. A good post keeps working long after the day it goes out.", proof="Exact difference between two weekly readings of the same posts.", impact=gain)
    def f_building():
        best = None
        for label in ATTR:
            for k, v in grp(ATTR[label], settled).items():
                if 6 <= len(v) < MIN_N and (best is None or len(v) > len(best[2])):
                    best = (label, k, v)
        if not best:
            return None
        label, k, v = best
        left = MIN_N - len(v)
        return dict(key=f"building:{label}:{k}", head=f"{k} is {left} {pl(left, 'post')} away from a verdict", body=f"{len(v)} posts so far at {avg_(v):.1f} clicks each, against an average of {base:.1f}. We do not call it until there are {MIN_N}.", proof=f"{label}. Every extra post of this kind sharpens the answer.", impact=0.5)
    def f_crossed():
        old_set = [p for p in settled if D(p["published"]) <= data_to - _td(days=14)]
        for label in ATTR:
            now, was = grp(ATTR[label], settled), grp(ATTR[label], old_set)
            for k, v in now.items():
                if len(v) >= MIN_N and len(was.get(k, [])) < MIN_N:
                    r = avg_(v)
                    call = "double down" if base and r >= 1.25 * base else "stop or change" if base and r <= 0.6 * base else "keep, no clear edge"
                    return dict(key=f"crossed:{label}:{k}", head=f"New verdict: {k} now has {MIN_N} posts", body=f"{r:.1f} clicks per post over {len(v)} posts, against an average of {base:.1f}. Our call: {call}.", proof=f"First time this {label} has enough posts to judge.", priority=True, impact=abs((r - base) * len(v)) + 5)
        return None

    FAMS = [("type_best", f_best("post type")), ("type_worst", f_worst("post type")), ("image", f_image),
            ("day_best", f_best("posting day")), ("day_worst", f_worst("posting day")), ("time", f_best("posting time")),
            ("hit", f_hit), ("concentration", f_conc), ("owner", f_owner), ("tail", f_tail),
            ("building", f_building), ("image_best", f_best("image")), ("image_worst", f_worst("image"))]
    used = [x for x in ilog["weeks"] if x.get("week_start") != w["week_start"]]  # re-running the same week must not use up another slot
    last_used = {}
    for i_, r_ in enumerate(used):
        last_used[r_["family"]] = i_
    cands = []
    cr = f_crossed()
    recent_fam = {x["family"] for x in used[-3:]}   # not the same kind of insight as the last 3 weeks
    seen_keys = {x["key"] for x in used[-6:]}
    seen_hash = {x["hash"] for x in used[-6:]}
    for i_, (fam, fn) in enumerate(FAMS):
        r_ = fn()
        if r_:
            r_["family"] = fam
            r_["hash"] = hashlib.md5((r_["head"] + r_["body"]).encode()).hexdigest()[:10]
            cands.append(r_)
    if cr:
        cr["family"] = "crossed"; cr["hash"] = hashlib.md5((cr["head"] + cr["body"]).encode()).hexdigest()[:10]
        cands.append(cr)
    # the single most impactful insight: biggest gap against the average, in clicks, among ones not used lately
    elig = [c for c in cands if c["family"] not in recent_fam and c["key"] not in seen_keys and c["hash"] not in seen_hash]
    if not elig:
        elig = [c for c in cands if c["hash"] not in seen_hash]
    chosen = max(elig, key=lambda c: c["impact"]) if elig else None
    if "--record" in sys.argv and chosen:
        ilog["weeks"] = used + [dict(week_start=w["week_start"], family=chosen["family"], key=chosen["key"], hash=chosen["hash"])]
        LOG.write_text(json.dumps(ilog, indent=1) + "\n")

    # commentary: three or four plain lines about this week
    cc_wk = {}
    for p in d["posts"]:
        if p.get("custom_button_clicks") is not None:
            ws_ = (D(p["published"]) - _td(days=D(p["published"]).weekday())).isoformat()
            cc_wk[ws_] = cc_wk.get(ws_, 0) + clk(p)
    def wsum(k):
        base_ = D(w["week_start"])
        return sum(cc_wk.get((base_ - _td(days=7 * j)).isoformat(), 0) for j in range(k, k + 4)) / 4
    a4, b4 = wsum(0), wsum(4)
    bul = []
    if wk:
        vs_ = "" if pw_clicks is None else (f", {'up' if wk_clicks >= pw_clicks else 'down'} {abs(wk_clicks - pw_clicks)} on last week" if wk_clicks != pw_clicks else ", level with last week")
        topw = max(wk, key=clk)
        drv = f" &ldquo;{esc(topw['title'][:45])}&hellip;&rdquo; ({esc(topw['type'])}) brought {clk(topw)} of them." if wk_clicks and clk(topw) else " No post earned a click."
        bul.append(f"<b>{wk_clicks} button click{s_(wk_clicks)}</b> from {len(wk)} Creator Chart post{s_(len(wk))} this week{vs_}.{drv}")
    if b4 > 0:
        bul.append(f"The last 4 weeks average <b>{a4:.1f}</b> clicks a week, against {b4:.1f} in the 4 weeks before ({(a4 - b4) / b4 * 100:+.0f}%).")
    T_ = (d.get("execution") or {}).get("targets")
    if T_ and T_.get("levels"):
        hit_n = sum(1 for v in T_["levels"] if a4 >= v)
        mname = date.fromisoformat(T_["month"] + "-01").strftime("%B")
        bul.append(f"{mname} targets: {'Target ' + str(hit_n) + ' reached' if hit_n else 'still below Target 1'} on the 4-week average.")
    comm_card = ""
    if bul:
        comm_card = box(title("The week in plain words", BLUE, "&#9679;") + "".join(
            f"<div style='padding:7px 0;border-top:1px solid {HAIR};font-size:14px;line-height:21px;color:{BODY}'>{b_}</div>" for b_ in bul))
    ins_card = ""
    if chosen:
        ins_card = (f"<table role='presentation' width='100%' cellpadding='0' cellspacing='0'><tr>"
                    f"<td bgcolor='#FFF6DD' style='background-color:#FFF6DD;border:1px solid {AMBER};border-radius:8px;padding:16px'>"
                    f"<div style='font-size:11px;font-weight:bold;letter-spacing:2px;text-transform:uppercase;color:#8a6100'>&#9733; New insight this week</div>"
                    f"<div style='font-family:{SERIF};font-size:21px;line-height:27px;font-weight:bold;color:{INK};padding:6px 0 6px'>{esc(chosen['head'])}</div>"
                    f"<div style='font-size:14px;line-height:21px;color:{BODY}'>{esc(chosen['body'])}</div>"
                    f"<div style='font-size:12px;color:{MUTED};padding-top:8px'>{esc(chosen['proof'])} A different angle every week.</div>"
                    f"</td></tr></table>")

    page = f"""<!doctype html><html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>
<meta name='color-scheme' content='light dark'><meta name='supported-color-schemes' content='light dark'></head>
<body bgcolor='{GROUND}' style='margin:0;padding:0;background-color:{GROUND};font-family:{SANS};color:{BODY}'>
<table role='presentation' width='100%' cellpadding='0' cellspacing='0' bgcolor='{GROUND}' style='background-color:{GROUND}'><tr><td align='center' style='padding:0 0 28px'>
<table role='presentation' width='100%' cellpadding='0' cellspacing='0' style='max-width:600px'>
<tr><td bgcolor='#ffffff' style='background-color:#ffffff;padding:16px'>
  <table role='presentation' width='100%' cellpadding='0' cellspacing='0'><tr>
    <td align='left'><a href='https://peaceful-loans.com/'><img src='{LOGO}' alt='Peaceful-Loans' width='140' height='33' style='display:block;border:0;width:140px;height:auto;max-width:100%;color:{BLUE};font-weight:bold;font-size:16px'></a></td>
    <td align='right' style='font-size:11px;font-weight:bold;color:{MUTED};letter-spacing:1px;text-transform:uppercase'>Weekly report</td>
  </tr></table>
</td></tr>
<tr><td style='padding:0'>
  <table role='presentation' width='100%' cellpadding='0' cellspacing='0'><tr>
    <td bgcolor='{BLUE}' height='4' width='34%' style='background-color:{BLUE};height:4px;line-height:4px;font-size:4px'>&nbsp;</td><td bgcolor='{RED}' height='4' width='33%' style='background-color:{RED};height:4px;line-height:4px;font-size:4px'>&nbsp;</td><td bgcolor='{AMBER}' height='4' width='33%' style='background-color:{AMBER};height:4px;line-height:4px;font-size:4px'>&nbsp;</td>
  </tr></table>
</td></tr>
<tr><td style='padding:26px 16px 14px'>
  <div style='font-size:12px;font-weight:bold;letter-spacing:2px;text-transform:uppercase;color:{BLUE}'>Premium button &middot; {fd(w['week_start'])} &ndash; {fd(w['week_end'])} {D(w['week_end']).year}</div>
  <div style='font-family:{SERIF};font-size:32px;line-height:38px;font-weight:bold;color:{INK};padding-top:8px'>{headline}</div>
  <div style='font-size:15px;line-height:22px;color:{BODY};padding-top:8px'>People who clicked <b>Visit my website</b>, and the posts that earn those clicks.</div>
</td></tr>
<tr><td style='padding:0 16px'>
  <table role='presentation' width='100%' cellpadding='0' cellspacing='0'>
    <tr><td>{c1}</td></tr>{gap}
    <tr><td><table role='presentation' width='100%' cellpadding='0' cellspacing='0'><tr>
      <td width='50%' valign='top' style='padding-right:6px'>{c2}</td>
      <td width='50%' valign='top' style='padding-left:6px'>{c3}</td></tr></table></td></tr>
    {gap}
    {"<tr><td>" + comm_card + "</td></tr>" + gap if comm_card else ""}
    {"<tr><td>" + ins_card + "</td></tr>" + gap if ins_card else ""}
    <tr><td>{box(f"<div style='font-size:12px;font-weight:bold;letter-spacing:1px;text-transform:uppercase;color:{MUTED};padding-bottom:12px'>Button clicks per week, Creator Chart posts (week starting)</div><table role='presentation' width='100%' cellpadding='0' cellspacing='0'><tr>{bars}</tr></table>")}</td></tr>
    {gap}
    {pat_boxes}
    <tr><td>{box(title('Top 3 posts for clicks', BLUE, '&#9650;') + w_html)}</td></tr>
    {gap}
    <tr><td>{box(title('Bottom 3', RED, '&#9660;') + f_html)}</td></tr>
    <tr><td style='font-size:12px;color:{MUTED};padding-top:10px;text-align:center'>Based on {ncl} of {npost} posts with button data. Clicks are lifetime, credited to the post being viewed.</td></tr>
  </table>
</td></tr>
<tr><td align='center' style='padding:26px 16px 6px'>
  <table role='presentation' width='100%' cellpadding='0' cellspacing='0'><tr>
    <td bgcolor='{BLUE}' align='center' style='background-color:{BLUE};border-radius:6px'>
      <a href='{LINK}' style='display:block;padding:16px 20px;font-family:{SANS};font-size:17px;font-weight:bold;color:#ffffff;text-decoration:none'>Read the full report &rarr;</a>
    </td></tr></table>
</td></tr>
<tr><td align='center' style='padding:12px 16px 0;font-size:13px;line-height:20px;color:{MUTED}'>
  <a href='{LINK}' style='color:{BLUE};text-decoration:underline'>peaceful-loans.com/linkedin-analytics</a><br>
  Password protected &middot; ask Mangesh for access
</td></tr>
<tr><td align='center' style='padding:22px 16px 0'>
  <div style='border-top:1px solid {HAIR};padding-top:14px;font-family:{SERIF};font-size:13px;font-style:italic;color:{MUTED}'>Peaceful-Loans &middot; We work for you and not for the bank.</div>
</td></tr>
</table></td></tr></table></body></html>"""
    print(page)
else:
    print("\n".join(L))
