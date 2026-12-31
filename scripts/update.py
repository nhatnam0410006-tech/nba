"""Nạp lịch và điểm từng hiệp NBA vào site/season.json.

Thứ tự nguồn (chỉ gọi nguồn sau khi nguồn trước lỗi hoặc còn thiếu trận):
  1. nba_api, phần live của NBA.com (cdn.nba.com). Không dùng stats.nba.com vì nơi đó chặn máy chủ đám mây.
  2. Bảng tỉ số ESPN, chỉ những ngày còn thiếu.
  3. SportsDataverse, cả mùa (CC BY 4.0).
Chỉ tải điểm của các trận chưa có, nên mỗi ngày chỉ khoảng chục lượt gọi.
Không bao giờ ước tính: trận có tổng các hiệp khác tỉ số chung cuộc được giữ ở danh sách chờ.
"""
import datetime as dt, io, json, os, re, subprocess, sys, time, urllib.request
from pathlib import Path

SITE = Path(os.environ.get("SITE", Path(__file__).resolve().parent.parent / "site"))
NOW = dt.datetime.fromisoformat(os.environ["NOW"]) if os.environ.get("NOW") else dt.datetime.now(dt.timezone.utc)
DAYS = 7
SDV = "https://github.com/sportsdataverse/sportsdataverse-data/releases/download/espn_nba_schedules/nba_schedule_{}.parquet"
ESPN = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard?dates={}"
ALIAS = dict(GS="GSW", NO="NOP", NY="NYK", SA="SAS", UTAH="UTA", WSH="WAS")
TEAMS = set("ATL BKN BOS CHA CHI CLE DAL DEN DET GSW HOU IND LAC LAL MEM MIA MIL MIN NOP NYK OKC ORL PHI PHX POR SAC SAS TOR UTA WAS".split())
KINDS = (2, 3, 5)  # mùa chính, playoffs, play-in
NBA_KIND = {"002": 2, "004": 3, "005": 5, "006": 2}  # đầu mã trận NBA; 006 là chung kết NBA Cup
DONE_AFTER = dt.timedelta(hours=3, minutes=30)  # sau giờ bắt đầu chừng này thì trận phải có kết quả


def warn(m): print("::warning::" + m)
def iso(t): return t.strftime("%Y-%m-%dT%H:%MZ")
def when(s): return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
def key(g): return (g[1], g[2], (when(g[0]) - dt.timedelta(hours=8)).date())  # ngày thi đấu ở Mỹ
def season_of(t): return t.year + 1 if t.month >= 9 else t.year


def get(url):
    fx = os.environ.get("FIXTURES")  # chỉ dùng khi thử nghiệm
    if fx: return (Path(fx) / re.sub(r"\W+", "_", url.rsplit("/", 1)[1])).read_bytes()
    q = urllib.request.Request(url, headers={"User-Agent": "nba-tung-hiep (personal, non-commercial)"})
    with urllib.request.urlopen(q, timeout=60) as r: return r.read()


def make(date, a, h, aq, hq, sa, sh, kind, neutral, done, state):
    """Trả về ('game'|'next'|None, dòng dữ liệu)."""
    a, h = ALIAS.get(a, a), ALIAS.get(h, h)
    if a not in TEAMS or h not in TEAMS or kind not in KINDS: return None, None
    date, n = iso(when(date)), int(bool(neutral))
    if done:
        if re.search("postpon|cancel", state, re.I): return None, None
        if len(aq) < 4 or len(aq) != len(hq) or sum(aq) != sa or sum(hq) != sh or sa == sh:
            warn(f"Bỏ qua {a}-{h} {date}: điểm từng hiệp không khớp {aq} {sa} / {hq} {sh}")
            return "next", [date, a, h, n]  # giữ ở danh sách chờ để app cảnh báo
        return "game", [date, a, h, aq, hq, kind, n]
    if re.search("postpon|cancel", state, re.I): return "off", [date, a, h, n]
    return "next", [date, a, h, n]


def nba(path):
    """Gọi cdn.nba.com qua nba_api."""
    if os.environ.get("FIXTURES"): return json.loads(get("x/" + path.rsplit("/", 1)[1]))
    from nba_api.live.nba.library.http import NBALiveHTTP
    class Http(NBALiveHTTP): base_url = "https://cdn.nba.com/static/json/{endpoint}"
    for i in range(3):
        try: return Http().send_api_request(endpoint=path, parameters={}, timeout=30).get_dict()
        except Exception:
            if i == 2: raise
            time.sleep(3 * (i + 1))


def from_nba(games):
    """Lịch cả mùa, kèm điểm từng hiệp của những trận đã xong mà ta chưa có (hoặc tỉ số đã được sửa)."""
    todo = fails = 0
    for d in nba("staticData/scheduleLeagueV2.json")["leagueSchedule"]["gameDates"]:
        for g in d["games"]:
            kind, A, H = NBA_KIND.get(g["gameId"][:3]), g["awayTeam"], g["homeTeam"]
            if not kind or A.get("teamTricode") not in TEAMS or H.get("teamTricode") not in TEAMS: continue
            a, h, t, state = A["teamTricode"], H["teamTricode"], g["gameDateTimeUTC"], g.get("gameStatusText") or ""
            sa, sh, n, aq, hq = int(A.get("score") or 0), int(H.get("score") or 0), g.get("isNeutral"), [], []
            done = g["gameStatus"] == 3
            state = "postponed" if re.search("ppd|postpon", state, re.I) else state
            if done and "postponed" != state:
                old = games.get(key([t, a, h]))
                if old and (sum(old[3]), sum(old[4])) == (sa, sh): continue
                if fails >= 3 or todo >= 150: done = False  # nguồn đang lỗi, để nguồn dự phòng lo
                else:
                    todo += 1
                    try:
                        b = nba(f"liveData/boxscore/boxscore_{g['gameId']}.json")["game"]
                        q = lambda s: [int(p["score"]) for p in sorted(b[s]["periods"], key=lambda p: p["period"])]
                        aq, hq = q("awayTeam"), q("homeTeam")
                    except Exception as e:
                        fails += 1; done = False; warn(f"nba_api {a}-{h}: {e!r}")
                    time.sleep(0 if os.environ.get("FIXTURES") else 0.6)
            yield make(t, a, h, aq, hq, sa, sh, kind, n, done, state)


def from_sdv(season):
    subprocess.run([sys.executable, "-m", "pip", "install", "--quiet", "pandas", "pyarrow"], check=not os.environ.get("FIXTURES"))
    import pandas as pd
    nums = lambda s: [int(float(x)) for x in re.findall(r"'value': ([\d.]+)", str(s))]
    for r in pd.read_parquet(io.BytesIO(get(SDV.format(season)))).itertuples():
        yield make(r.date, r.away_abbreviation, r.home_abbreviation, nums(r.away_linescores), nums(r.home_linescores),
                   int(r.away_score or 0), int(r.home_score or 0), int(r.season_type), r.neutral_site,
                   bool(r.status_type_completed), str(r.status_type_description))


def from_espn(day):
    for e in json.loads(get(ESPN.format(day.strftime("%Y%m%d")))).get("events", []):
        c = e["competitions"][0]
        s = {t["homeAway"]: t for t in c["competitors"]}
        q = {k: [int(x["value"]) for x in t.get("linescores", [])] for k, t in s.items()}
        st = c["status"]["type"]
        yield make(e["date"], s["away"]["team"]["abbreviation"], s["home"]["team"]["abbreviation"], q["away"], q["home"],
                   int(s["away"].get("score") or 0), int(s["home"].get("score") or 0), int(e["season"]["type"]),
                   c.get("neutralSite"), bool(st["completed"]), st.get("description", "") + st.get("name", ""))


def output(line):
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as f: f.write(line + "\n")


def dump(rows): return "[\n" + ",\n".join(json.dumps(r, separators=(",", ":")) for r in rows) + "\n]"


def main():
    old = json.loads((SITE / "season.json").read_text())
    age = NOW - when(old["updated"])
    if "--auto" in sys.argv and age < dt.timedelta(hours=6) and not any(when(g[0]) < NOW - DONE_AFTER for g in old["next"]):
        print("Dữ liệu đã đủ, bỏ qua lượt này."); return output("changed=false")
    season = season_of(NOW)
    old_season = season_of(when(old["games"][0][0])) if old["games"] else season
    hist = None
    if old_season != season:  # sang mùa mới: chuyển mùa cũ vào lịch sử đối đầu
        hist = json.loads((SITE / "history.json").read_text())
        have = {key(g) for g in hist}
        hist = sorted(hist + [g for g in old["games"] if key(g) not in have], key=lambda g: g[0])
        old = {"games": [], "next": []}
    games, nxt = {key(g): g for g in old["games"]}, {key(g): g for g in old["next"]}
    before = len(games)

    def merge(items, src):
        for kind, g in items:
            if not kind: continue
            k = key(g)
            if kind == "game":
                if k in games and games[k][3:5] != g[3:5]: warn(f"{src} sửa điểm {g[1]}-{g[2]} {g[0]}: {games[k][3:5]} -> {g[3:5]}")
                games[k] = g; nxt.pop(k, None)
            elif kind == "off": nxt.pop(k, None)
            elif k not in games: nxt[k] = g

    late = lambda: [g for g in nxt.values() if when(g[0]) < NOW - DONE_AFTER]
    today = (NOW - dt.timedelta(hours=5)).date()
    used = []
    try: rows = [r for r in from_nba(games) if r[0]]
    except Exception as e: warn(f"nba_api lỗi, dùng nguồn dự phòng: {e!r}")
    else:
        if any(season_of(when(g[0])) == season for _, g in rows):
            nxt.clear(); merge(rows, "nba_api"); used.append("nba_api")
        else: warn("nba_api chưa có lịch mùa này.")

    days = {today + dt.timedelta(days=i) for i in range(-DAYS, DAYS + 1)} if not used else {key(g)[2] for g in late()}
    ok = 0
    for day in sorted(days)[-30:]:
        try: rows = list(from_espn(day))
        except Exception as e: warn(f"ESPN {day} lỗi: {e!r}")
        else:
            if not used or "ESPN" == used[0]:
                for k in [k for k in nxt if k[2] == day]: del nxt[k]
            merge(rows, "ESPN"); ok += 1
    if ok: used.append("ESPN")

    if late() or not used or (used[0] != "nba_api" and (ok < len(days) or age > dt.timedelta(days=6))):
        try: rows = list(from_sdv(season))
        except Exception as e: warn(f"SportsDataverse lỗi: {e!r}")
        else: merge(rows, "SportsDataverse"); used.append("SportsDataverse")
    if not used: sys.exit("Mọi nguồn đều lỗi, giữ nguyên dữ liệu cũ.")

    end = iso(NOW + dt.timedelta(days=DAYS + 1)); start = iso(NOW - dt.timedelta(days=DAYS))
    out_next = sorted((g for g in nxt.values() if start < g[0] < end), key=lambda g: g[0])
    out = sorted(games.values(), key=lambda g: g[0])
    if len(out) < before: sys.exit(f"Số trận giảm từ {before} xuống {len(out)}, không ghi đè.")
    wait = [g for g in out_next if when(g[0]) < NOW - DONE_AFTER]
    for g in wait: warn(f"Chưa có kết quả {g[1]}-{g[2]} {g[0]}")
    if hist is not None: (SITE / "history.json").write_text(dump(hist))
    (SITE / "season.json").write_text('{"updated":"%s",\n"next":%s,\n"games":%s}\n' % (iso(NOW), dump(out_next), dump(out)))
    print(f"Mùa {season}: {len(out)} trận ({len(out)-before:+d}), {len(out_next)-len(wait)} trận sắp tới, {len(wait)} trận chờ kết quả. Nguồn: {', '.join(used)}.")
    output("changed=true")


if __name__ == "__main__": main()
