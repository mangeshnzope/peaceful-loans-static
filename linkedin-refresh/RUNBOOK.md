# LinkedIn TG refresh: runbook (slow, small runs)

Goal: keep `creator-chart/data/creator_chart_dashboard_data.json` current, then publish with `publish.py`.
TG = seniority Manager, Director, VP, Owner, CXO, Partner. Total impressions are stored as `impressions_total`
(allowed since 16 Nov 2026); reach (`members_reached`) and `sv` stay out.

## Pacing rules (LinkedIn can restrict accounts that look automated)
- Do the minimum: a handful of exports per run, never a burst.
- Wait at least 60 seconds between LinkedIn page loads or exports (use several waits); no extra browsing.
- No retry loops. One retry at most; on any warning, captcha, login, "unusual activity" or error page: STOP, push nothing, report.
- Never click the profile's "Visit my website" button (clicks are counted in analytics).

## Weekly task: Monday 8 AM (full re-read, 2.5-3 hours; email goes out Monday so the team has the week to act)
1. Export the previous full Mon-Sun week, the month to date, and each of its 7 days (custom ranges). Save under `~/Downloads/Linkedin analysis/{weekly,monthly,daily}/`.
2. `ingest.py daily <file> --write` for each day, `ingest.py weekly`, `ingest.py monthly`, then `ingest.py buttons <weekly file> --write`.
3. `publish.py --check`, then `publish.py --push "Weekly TG dashboard refresh"`.
3b. Artifact: `python3 -I linkedin-refresh/build_artifact.py`, then Artifact tool: read, then publish `linkedin-refresh/out/linkedin-tg-reach.html` to https://claude.ai/artifact/UTmFubhq9qBzGGbdHiwZ3b (same data and design as the website page, embedded). Done every week whether or not the team email is held.
3c. Email commentary: `weekly_report.py --html` now adds "The week in plain words" (3-4 lines about the week) and a "New insight this week" blob. The insight rotates: `insight_log.json` records which kind of insight went out, and the generator picks the least recently used kind that has something real to say (10+ posts, same rule as the dashboard) and never repeats last week's text. A group that newly reaches 10 posts jumps the queue as "New verdict". After the team email is SENT, run `python3 -I linkedin-refresh/weekly_report.py --html --record >/dev/null` once to log it, then commit and push `insight_log.json` (a test email must not use `--record`). The email chart is clicks per WEEK (latest 8 Mon-Sun weeks), matching the weekly target; the email carries exactly one insight.
4. Email (only if the push succeeded). Gate: `weekly_report.py --coverage` must print `ok` (90%+ of posts have button data). If it prints `hold`, email only mangesh@peaceful-loans.com a short "report held" note and do NOT email the team.
   Then: `python3 -I linkedin-refresh/weekly_report.py --html` -> send via Gmail To tanya@creatorchart.in and rishita@creatorchart.in, CC ananya.rakhecha@peaceful-loans.com and mangesh@peaceful-loans.com (the HTML has a button to the Button clicks tab; subject starts with "Premium button clicks"; the email shows ONLY button clicks, no impressions, TG share or reach: the team should not chase vanity metrics). One email per run, nothing extra in it.

## Execution capture (every weekly run, after the per-post re-read)
The dashboard's Execution tab needs three inputs that LinkedIn's analytics exports do not contain. Read them from the
signed-in LinkedIn pages with `javascript_tool` (one tab, light scrolling, no clicking on people, no sending anything).
LinkedIn's activity pages scroll inside `<main>`, not the window, and post/comment/invitation IDs encode their creation
time (`ms = BigInt(id) >> 22n`), so times are exact.

1. **Comments by Mangesh on other people's posts.** Open `https://www.linkedin.com/in/mangeshzope/recent-activity/comments/`, wait 10 s, then run the loader (repeat it in a fresh tab if it stalls below 70 blocks), wait about 60 s, then the extractor. Pipe the result into `python3 -I linkedin-refresh/execution.py comments`.
   ```js
   // loader
   window.__seg=()=>document.querySelector('main').innerText.split(/\nFeed post\n/).slice(1).map(s=>{const a=s.replace(/\s+/g,' ');const m=a.match(/commented (.*?) • /);const g=a.match(/(\d+(?:mo|w|d|h|m))\s*•/);return [m?m[1]:'?',g?g[1]:'?']});
   window.__done=false;window.__go=async()=>{const m=document.querySelector('main');let still=0,prev=0;for(let i=0;i<40;i++){m.scrollTo(0,m.scrollHeight);await new Promise(r=>setTimeout(r,5000));const s=window.__seg();if(s.length===prev){if(++still>=3)break}else{still=0;prev=s.length}const no=s.filter(x=>x[0]!=='Mangesh Zope');if(no.length&&/mo/.test(no[no.length-1][1]))break}window.__done=true};window.__go();
   // extractor: one "commentTime,postTime,views" per top-level comment on someone else's post (seconds, base36)
   (()=>{const segs=document.querySelector('main').innerText.split(/\nFeed post\n/).slice(1);const bs=[...document.querySelectorAll('button')].filter(b=>/control menu for post/i.test(b.getAttribute('aria-label')||''));const out=[],seen=new Set();bs.forEach((b,i)=>{const x=(segs[i]||'').replace(/\s+/g,' ');const m=x.match(/commented (.*?) • /);if((m?m[1]:'?')==='Mangesh Zope')return;let f=b[Object.keys(b).find(k=>k.startsWith('__reactFiber$'))],d=0,pid,cid;while(f&&d<80&&!cid){try{const s=JSON.stringify(f.memoizedProps,(k,v)=>typeof v==='function'?undefined:(v&&v.nodeType?undefined:v))||'';const mm=s.match(/urn:li:comment:\((?:activity|ugcPost|share):(\d+),(\d+)\)/);if(mm){pid=mm[1];cid=mm[2]}}catch(e){}f=f.return;d++}if(!cid||seen.has(cid))return;seen.add(cid);const imp=((x.match(/Mangesh Zope • You .*?([\d,]+) impressions/)||x.match(/([\d,]+) impressions/)||[])[1]||'').replace(/,/g,'');const t=id=>Math.floor(Number(BigInt(id)>>22n)/1000).toString(36);out.push(t(cid)+','+t(pid)+','+imp)});return out.join(';')})()
   ```
   A block whose post author is "Mangesh Zope" is a reply on our own post and is skipped. Replies under other people's comments are not counted.
2. **Connection requests (Sent page).** Open `https://www.linkedin.com/mynetwork/invitation-manager/sent/`, wait 8 s, run the loader, wait until `window.__done` is true (about 60 s), then read `window.__inv()` and pipe `{"total":<total>,"by_week":<wk>}` into `python3 -I linkedin-refresh/execution.py pending`. The page lists only requests still pending (accepted ones disappear), so weekly "sent" from here is a minimum. For exact sent/accepted per week use LinkedIn's data export: `execution.py archive Invitations.csv Connections.csv` (Settings > Data privacy > Get a copy of your data, larger archive; about a day).
   ```js
   window.__inv=()=>{const els=[...document.querySelectorAll('*')].filter(e=>e.children.length===0&&(e.textContent||'').trim()==='Withdraw');const ids=new Set();for(const e of els){let p=e;while(p&&!Object.keys(p).some(x=>x.startsWith('__reactFiber$')))p=p.parentElement;if(!p)continue;let f=p[Object.keys(p).find(x=>x.startsWith('__reactFiber$'))],d=0;while(f&&d<60){try{const s=JSON.stringify(f.memoizedProps,(k,v)=>typeof v==='function'?undefined:(v&&v.nodeType?undefined:v))||'';const m=s.match(/"invitationId":"(\d{15,})"/);if(m){ids.add(m[1]);break}}catch(x){}f=f.return;d++}}const IST=19800000,DAY=86400000,wk={};let oldest=Infinity;ids.forEach(id=>{const t=Number(BigInt(id)>>22n);oldest=Math.min(oldest,t);const l=t+IST;const dow=(new Date(l).getUTCDay()+6)%7;const mon=new Date(Math.floor(l/DAY)*DAY-dow*DAY).toISOString().slice(0,10);wk[mon]=(wk[mon]||0)+1});const hdr=(document.querySelector('main').innerText.match(/People\s+(\d+)/)||[])[1];return {loaded:ids.size,total:hdr?+hdr:null,oldest,wk}};
   // set __cut to Monday 00:00 IST of the oldest week you need (UTC ms), then:
   window.__cut=Date.UTC(2026,10,29,18,30);window.__done=false;window.__run=async()=>{const m=document.querySelector('main');let still=0,prev=0;for(let i=0;i<60;i++){m.scrollTo(0,m.scrollHeight);await new Promise(r=>setTimeout(r,4000));const r=window.__inv();if(r.loaded===prev){if(++still>=4)break}else{still=0;prev=r.loaded}if(r.oldest<window.__cut)break}window.__done=true};window.__run();
   ```
3. **Tags.** Every post is tagged `Creator Chart` or `Peaceful-Loans` (field `created_by`). New posts arrive untagged and show as "Untagged" until tagged. Rule agreed with Creator Chart: a post is theirs if it goes through their Wednesday/Saturday approval emails or they write it as a topical/PR post; everything else is Peaceful-Loans. Set with `python3 -I linkedin-refresh/execution.py tag <post_id> "Creator Chart"` (or `"Peaceful-Loans"`). Tags currently carry a "provisional" note; remove it with `execution.py confirm-tags` once agreed. Never guess a tag: leave a post untagged if you cannot tell.
4. `verify.py` lists untagged posts and warns if comments or the Sent page were not captured in the last 8 days.

## Task 2: post backfill (about 14:17): at most 5 per-post exports, 60-90 s apart
1. `python3 -I linkedin-refresh/next_posts.py 5` lists the posts that still need an export.
2. For each, open its analytics URL, click Export, Confirm; move the file to `~/Downloads/Linkedin analysis/posts/`.
3. `ingest.py post <file> --write` for each, then `publish.py --check` and `--push`.
Stops by itself when the list is empty.

## Not automated
New posts' types and image types, the 90-day windows, company page, newsletter, engagement.

## Manual refresh (Refresh button on the artifact)
- An editor/owner clicks "Refresh all data" on the artifact. The page saves refresh/request = status "requested" in the artifact's shared db.
- Task `linkedin-refresh-poller` runs at :07 every hour 07:00-22:59. It reads that note; if status is not "requested" it stops at once (no LinkedIn access).
- If requested: refuses when the last refresh finished under 12 hours ago, else sets "running", exports yesterday's missing days + current week + month, runs ingest, publish.py --push, rebuilds and republishes the artifact, then sets "done" (or "failed" with the reason). No team email on manual refreshes.
- The page shows the status to everyone and disables the button while a refresh is running or within 12 hours of the last one.
- The website and artifact both show "Refreshed <time> IST" (meta.refreshed_at, stamped by publish.py --push).

## Accuracy rules (owner requirement: 100% accurate, every week)
- The weekly task re-reads EVERY post from LinkedIn each run (`next_posts.py --all`, about 85 per-post exports, 2.5-3 hours). No sampling.
- New posts are found from LinkedIn's exports (`ingest.py buttons` on the weekly and month-to-date files) and labelled by reading their text (`ingest.py classify`).
- `verify.py` is the gate. `publish.py --push` runs it and refuses to publish on any failure; the weekly task also runs `verify.py --fresh-hours 8` to prove every post was re-read in this run.
  Checks: no duplicate/invalid posts, no blank clicks or views, clicks <= views, every post in LinkedIn's newest exports is in the data, every post re-read recently, no duplicate weekly/monthly/daily rows.
- Group posts (urn:li:groupPost) are not profile posts, have no analytics page, and are excluded.
- A manual refresh (artifact button) adds new posts and the latest days only; it does NOT re-read old posts.
- Each publish saves a dated snapshot of every post's lifetime clicks (`creator-chart/data/click_snapshots.json`). LinkedIn does not date clicks; the difference between two snapshots is the only exact count of clicks made in between.
