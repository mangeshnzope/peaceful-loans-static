#!/usr/bin/env python3
"""Execution data for the dashboard: comments, connection requests, post tags, targets.

  python3 -I execution.py tag <post_id> "Creator Chart"|"Peaceful-Loans"
  python3 -I execution.py comments            # stdin: "ct,pt,views;ct,pt,views;..." (seconds in base36)
  python3 -I execution.py pending             # stdin: JSON {"total":N,"by_week":{"2026-11-30":100,...}}
  python3 -I execution.py archive Invitations.csv Connections.csv   # exact weekly sent/accepted from LinkedIn's data export
  python3 -I execution.py targets 2026-12 6 9 14 21 32 64
  python3 -I execution.py confirm-tags         # remove the "provisional" note once the tags are agreed
  python3 -I execution.py show

Comments: capture_comments.js output (post and comment times come from LinkedIn's own IDs, which encode
the creation time). Only counts, times and views are stored; no names.
Connection requests: LinkedIn's Sent page lists only invites still pending, so weekly "sent" from that page is a
floor (accepted invites disappear). The data export (Invitations.csv + Connections.csv) is exact; run `archive`
whenever you have one. Export times are US Pacific (UTC-8) and are converted to IST here.
Standard library only.
"""
import csv, json, sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "creator-chart/data/creator_chart_dashboard_data.json"
IST = timezone(timedelta(hours=5, minutes=30))
TAGS = ("Creator Chart", "Peaceful-Loans")


def load():
    return json.loads(DATA.read_text())


def save(data):
    DATA.write_text(json.dumps(data, indent=1, ensure_ascii=True))  # same layout as ingest.py


def ex(data):
    e = data.setdefault("execution", {})
    e.setdefault("note", "Execution inputs read from LinkedIn: comments by Mangesh on other people's posts "
                         "(top-level, times from LinkedIn's IDs), connection requests, posts by tag. Counts only, no names.")
    e.setdefault("comments", [])
    e.setdefault("invites", {"weeks": []})
    return e


def monday(d):
    return d - timedelta(days=d.weekday())


def tag(pid, name):
    assert name in TAGS, f"tag must be one of {TAGS}"
    data = load()
    post = next(p for p in data["posts"] if p["post_id"] == pid)
    post["created_by"] = name
    save(data)
    print(pid, "->", name)


def comments(raw):
    data = load()
    e = ex(data)
    have = {c["t"]: c for c in e["comments"]}
    added = 0
    for it in raw.strip().split(";"):
        if not it:
            continue
        c, p, v = it.split(",")
        t = datetime.fromtimestamp(int(c, 36), IST).isoformat(timespec="seconds")
        pt = datetime.fromtimestamp(int(p, 36), IST).isoformat(timespec="seconds")
        row = {"t": t, "post_t": pt, "views": int(v) if v else None}
        if t not in have:
            added += 1
        have[t] = row  # newest read wins (views grow)
    e["comments"] = sorted(have.values(), key=lambda c: c["t"])
    e["comments_read_at"] = datetime.now(IST).isoformat(timespec="seconds")
    save(data)
    print(f"comments: {added} new, {len(e['comments'])} total")


def pending(raw):
    obj = json.loads(raw)
    data = load()
    e = ex(data)
    e["invites"]["pending"] = {"captured_at": datetime.now(IST).isoformat(timespec="seconds"),
                               "total": int(obj["total"]), "by_week": obj["by_week"]}
    save(data)
    print("pending:", e["invites"]["pending"])


def archive(inv_path, con_path):
    inv = [r for r in csv.DictReader(open(inv_path, encoding="utf-8-sig")) if r["Direction"] == "OUTGOING"]
    raw = open(con_path, encoding="utf-8-sig").read().split("\n")
    i = next(k for k, l in enumerate(raw) if l.startswith("First Name"))
    con = list(csv.DictReader(raw[i:]))
    norm = lambda u: u.lower().rstrip("/").split("?")[0]
    conn = {norm(r["URL"]): datetime.strptime(r["Connected On"].strip(), "%d %b %Y").date() for r in con if r["Connected On"].strip()}
    weeks = {}
    last = None
    for r in inv:
        t = datetime.strptime(r["Sent At"].strip(), "%m/%d/%y, %I:%M %p") + timedelta(hours=13, minutes=30)  # Pacific -> IST
        last = max(last, t) if last else t
        w = weeks.setdefault(monday(t.date()), [0, 0])
        w[0] += 1
        c = conn.get(norm(r["inviteeProfileUrl"]))
        if c and c >= t.date():
            w[1] += 1
    data = load()
    e = ex(data)
    e["invites"]["weeks"] = [{"week_start": str(k), "sent": v[0], "accepted": v[1]}
                             for k, v in sorted(weeks.items()) if k >= date(2026, 10, 26)]
    e["invites"]["exact_through"] = last.isoformat(timespec="minutes")
    e["invites"]["source"] = "LinkedIn data export (Invitations + Connections)"
    save(data)
    print("archive weeks:", e["invites"]["weeks"], "through", e["invites"]["exact_through"])


def targets(month, levels):
    data = load()
    e = ex(data)
    e["targets"] = {"month": month, "unit": "clicks a week on Creator Chart posts", "levels": [int(x) for x in levels]}
    save(data)
    print("targets", e["targets"])


def show():
    e = ex(load())
    wk = {}
    for c in e["comments"]:
        d = datetime.fromisoformat(c["t"]).date()
        wk[monday(d)] = wk.get(monday(d), 0) + 1
    print("comments per week:", {str(k): v for k, v in sorted(wk.items())})
    print("invites:", json.dumps(e["invites"])[:600])
    print("targets:", e.get("targets"))


def main():
    a = sys.argv[1:]
    if not a:
        print(__doc__)
        return
    if a[0] == "tag":
        tag(a[1], a[2])
    elif a[0] == "comments":
        comments(sys.stdin.read())
    elif a[0] == "pending":
        pending(sys.stdin.read())
    elif a[0] == "archive":
        archive(a[1], a[2])
    elif a[0] == "targets":
        targets(a[1], a[2:])
    elif a[0] == "confirm-tags":
        data = load()
        ex(data).pop("tags_note", None)
        save(data)
        print("tags confirmed (provisional note removed)")
    elif a[0] == "show":
        show()
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
