"""257. 휴장일 — config/market.json 한 파일 (앱 src · 서버 api · 이 파이프라인 · daily.yml 이 모두 같은 파일을 읽음)
   from mktcal import KR_HOL, US_HOL, is_open_day
"""
import json, os
_P = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "config", "market.json")
_C = json.load(open(_P, encoding="utf-8"))
KR_HOL = set(_C.get("kr", {}))
US_HOL = set(_C.get("us", {}))
US_EARLY = set(_C.get("usEarly", {}))      # 316. 미국 조기 폐장일 (13:00 ET)
NAMES = {**_C.get("us", {}), **_C.get("kr", {})}
_hm = lambda x: int(x[:2]) * 60 + int(x[3:5])
KR_LATE = {d: (_hm(v[0]), _hm(v[1]), v[2] if len(v) > 2 else "") for d, v in (_C.get("krLate") or {}).items()}   # 331. 한국 늦게 여는 날


def kr_hours(ymd):
    """331. 그날 한국 정규장 (개장 분, 마감 분) — 보통 (540, 930) = 09:00~15:30 · 새해 첫 거래일·수능일은 config/market.json krLate"""
    x = KR_LATE.get(ymd)
    return (x[0], x[1]) if x else (540, 930)
LAST_YEAR = int(_C.get("lastYear") or 0)


def is_open_day(m, ymd):
    """ymd = 'YYYY-MM-DD' (🇺🇸 은 뉴욕 날짜) — 주말·휴장일이면 False"""
    from datetime import date
    d = date.fromisoformat(ymd)
    return d.weekday() < 5 and ymd not in (KR_HOL if m == "kr" else US_HOL)
