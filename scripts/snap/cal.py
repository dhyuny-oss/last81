"""335. 일정 — FOMC · 한은 금통위 · 옵션 만기 · 휴장·조기 폐장·늦은 개장 · 실적 발표 (모두 한국 날짜·한국 시각)
   입력  config/events.json (FOMC·금통위·주요 기업) · config/market.json (휴장일 등) · stocks 의 earn/earnE/earnTs (snap.extras)
   출력  public/data/calendar.json — 앱(src/Calendar.jsx)과 텔레그램(notify.py '내일 일정')이 같은 파일을 읽음
   실적은 일정 기간 안의 모든 종목을 담고, 무엇을 보여 줄지(주요 기업 + 내 보유·관심)는 읽는 쪽이 고릅니다.
"""
from snap.common import *  # noqa
from datetime import date as _date, datetime as _dt, time as _time

CAL_DAYS = 60            # 오늘부터 며칠까지
_EV_PATH = os.path.join(SCRIPTS_DIR, "..", "config", "events.json")


def _zones():
    from zoneinfo import ZoneInfo
    return ZoneInfo("Asia/Seoul"), ZoneInfo("America/New_York")


def _hhmm(d):
    return d.strftime("%H:%M")


def _nth_weekday(y, m, wd, n):
    """그 달 n번째 요일 (wd: 월=0 … 금=4)"""
    d = _date(y, m, 1)
    d += timedelta(days=(wd - d.weekday()) % 7)
    return d + timedelta(weeks=n - 1)


def _back_to_open(d, hol):
    """휴장·주말이면 앞 거래일로 (만기일이 휴일이면 하루 앞당김)"""
    while d.weekday() >= 5 or d.isoformat() in hol:
        d -= timedelta(days=1)
    return d


def build_calendar(stocks, now=None):
    from mktcal import KR_HOL, US_HOL, US_EARLY, KR_LATE, NAMES, kr_hours
    KST_Z, NY = _zones()
    now = now or _dt.now(KST_Z)
    d0 = now.date()
    d1 = d0 + timedelta(days=CAL_DAYS)
    try:
        ev = json.load(open(_EV_PATH, encoding="utf-8"))
    except Exception as e:
        print("  ⚠️ 일정: config/events.json 읽기 실패 —", e)
        ev = {}
    MJ = {t: (m, nm) for m in ("us", "kr") for t, nm in ((ev.get("major") or {}).get(m) or {}).items()}
    major = set(MJ)
    out = []
    add = lambda **x: out.append({k: v for k, v in x.items() if v not in (None, "", False)})
    inwin = lambda d: d0 <= d <= d1

    # FOMC — 뉴욕 14:00 발표 → 한국 시각 (다음 날 새벽 04:00 · 서머타임 03:00)
    for ymd, note in (ev.get("fomc") or {}).items():
        at = _dt.combine(_date.fromisoformat(ymd), _time(14, 0), NY).astimezone(KST_Z)
        if not inwin(at.date()): continue
        if note:
            add(d=at.date().isoformat(), k="fomc", m="us", n="FOMC", sub=note)
        else:
            pc = (at + timedelta(minutes=30))
            add(d=at.date().isoformat(), t=_hhmm(at), k="fomc", m="us", n="FOMC 금리 결정", sub=f"의장 회견 {_hhmm(pc)} · 미국 {int(ymd[5:7])}/{int(ymd[8:])} 오후 2시")
    # 한은 금통위 — 보통 오전 10시쯤 발표
    for ymd, note in (ev.get("bok") or {}).items():
        d = _date.fromisoformat(ymd)
        if not inwin(d): continue
        add(d=ymd, t="10:00", ap=1, k="bok", m="kr", n="한은 금리 결정", sub=note or "오전 10시쯤 발표 · 총재 간담회 11시쯤")
    # 옵션 만기 — 🇺🇸 셋째 금요일(그날 밤 미국 장) · 🇰🇷 둘째 목요일 · 3·6·9·12월은 동시 만기 · 휴일이면 앞 거래일
    y, m = d0.year, d0.month
    for _ in range(4):
        q = m in (3, 6, 9, 12)
        us = _back_to_open(_nth_weekday(y, m, 4, 3), US_HOL)
        if inwin(us):
            cl = _dt.combine(us, _time(13 if us.isoformat() in US_EARLY else 16, 0), NY).astimezone(KST_Z)
            add(d=us.isoformat(), k="opex", m="us", n="옵션 만기" + (" · 동시 만기" if q else ""),
                sub=f"미국 장 마감 = 한국 {('다음 날 ' if cl.date() > us else '')}{_hhmm(cl)}", q=q)
        kr = _back_to_open(_nth_weekday(y, m, 3, 2), KR_HOL)
        if inwin(kr):
            c = kr_hours(kr.isoformat())[1]
            add(d=kr.isoformat(), t=f"{(c - 10) // 60:02d}:{(c - 10) % 60:02d}", k="opex", m="kr", n="옵션 만기" + (" · 동시 만기" if q else ""),
                sub=f"{(c - 10) // 60}:{(c - 10) % 60:02d} 종가 단일가 · {c // 60}:{c % 60:02d} 마감" + (" · 주식·지수 선물·옵션" if q else ""), q=q)
        m += 1
        if m > 12: y, m = y + 1, 1
    # 휴장 · 조기 폐장 · 늦은 개장 (config/market.json)
    for ymd in sorted(KR_HOL):
        if inwin(_date.fromisoformat(ymd)) and _date.fromisoformat(ymd).weekday() < 5:
            add(d=ymd, k="hol", m="kr", n="한국 휴장", sub=NAMES.get(ymd))
    for ymd in sorted(US_HOL):
        if inwin(_date.fromisoformat(ymd)) and _date.fromisoformat(ymd).weekday() < 5:
            add(d=ymd, k="hol", m="us", n="미국 휴장", sub=NAMES.get(ymd))
    for ymd in sorted(US_EARLY):
        d = _date.fromisoformat(ymd)
        if not inwin(d): continue
        cl = _dt.combine(d, _time(13, 0), NY).astimezone(KST_Z)
        add(d=ymd, k="early", m="us", n="미국 조기 폐장", sub=f"13:00 ET = 한국 다음 날 {_hhmm(cl)}")
    for ymd, (o, c, why) in sorted(KR_LATE.items()):
        if inwin(_date.fromisoformat(ymd)):
            add(d=ymd, t=f"{o // 60:02d}:{o % 60:02d}", k="late", m="kr", n="한국 늦게 개장", sub=why)
    # 실적 — 확정된 🇺🇸 은 한국 시각·장 전/장 후, 나머지는 그 시장 날짜만
    #   종목풀 밖 주요 기업은 실적 캐시(snap.extras 가 따로 받아 둠)에서
    src = dict(stocks)
    try:
        cache = (json.load(open(f"{OUT_DIR}/earnings.json", encoding="utf-8")).get("e") or {})
    except Exception:
        cache = {}
    for t, (m_, nm) in MJ.items():
        x = cache.get(t)
        if t in src or not x or x[0] < d0.isoformat(): continue
        src[t] = {"m": m_, "n": nm, "earn": x[0], "earnE": x[1] or None,
                  "earnTs": (x[2] if len(x) > 2 and m_ == "us" and not x[1] else None)}
    for t, s in src.items():
        e = s.get("earn")
        if not e: continue
        row = dict(k="earn", m=s.get("m"), tk=t, n=(MJ[t][1] if t in MJ else s.get("n")) or t, est=bool(s.get("earnE")), maj=t in major)
        ts = s.get("earnTs")
        if ts and not s.get("earnE"):
            ny = _dt.fromtimestamp(ts, NY)
            if (ny.hour, ny.minute) != (0, 0):                       # 00:00 은 시각을 모르는 자리값
                kt = ny.astimezone(KST_Z)
                mm = ny.hour * 60 + ny.minute
                row.update(d=kt.date().isoformat(), t=_hhmm(kt), sub="장 전" if mm < 570 else "장 후" if mm >= 960 else "장중")
        row.setdefault("d", e)
        if inwin(_date.fromisoformat(row["d"])):
            add(**row)
    ORDER = {"hol": 0, "late": 1, "early": 2, "fomc": 3, "bok": 4, "opex": 5, "earn": 6}
    out.sort(key=lambda x: (x["d"], x.get("t") or "99", ORDER.get(x["k"], 9), not x.get("maj"), x.get("n", "")))
    cal = {"asOf": now.strftime("%Y-%m-%d %H:%M"), "from": d0.isoformat(), "to": d1.isoformat(),
           "major": sorted(major), "lastYear": ev.get("lastYear"), "ev": out}
    print(f"  📅 일정: {len(out)}건 (실적 {sum(1 for x in out if x['k'] == 'earn')} · {d0}~{d1})")
    return cal


__all__ = [n for n in dir() if not n.startswith("__")]
