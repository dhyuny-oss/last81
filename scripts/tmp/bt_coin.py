"""코인 급락 다음 날 주가 (임시 · 앱과 무관).
① 하루 급락: BTC 일봉(UTC 자정 마감 = 한국 오전 9시)이 -7%/-10% 이하인 날 D → 그다음 한국 장(코스피·코스닥)과 미국 장(나스닥100·S&P500)의 하루 수익 · 시가 갭 · 5거래일 수익
② 주말 급락: BTC 금요일 마감(토 09시 KST) → 일요일 마감(월 09시 KST) -5%/-10% 이하 → 월요일 코스피·코스닥(금 종가 대비 시가·종가) · 월요일 미국
비교 기준: 같은 기간 모든 날(①) · 모든 월요일(②)"""
import json, math, datetime as dt
import pandas as pd, numpy as np, yfinance as yf

TK = {"BTC": "BTC-USD", "코스피": "^KS11", "코스닥": "^KQ11", "나스닥100": "^NDX", "S&P500": "^GSPC"}
D = {}
for k, t in TK.items():
    for i in range(3):
        try:
            df = yf.download(t, start="2014-09-01", auto_adjust=False, progress=False)
            if isinstance(df.columns, pd.MultiIndex): df.columns = df.columns.get_level_values(0)
            df = df.dropna(subset=["Close"]); break
        except Exception as e: print("retry", t, e)
    df.index = pd.to_datetime(df.index).date
    D[k] = df; print(k, len(df), df.index[0], df.index[-1], flush=True)
btc = D["BTC"]["Close"]; br = btc.pct_change()

def stats(xs):
    xs = [x for x in xs if x is not None and not math.isnan(x)]
    if not xs: return None
    a = np.array(xs) * 100
    return {"n": len(a), "평균": round(float(a.mean()), 2), "중앙": round(float(np.median(a)), 2), "오른비율": round(float((a > 0).mean() * 100)), "최저": round(float(a.min()), 1), "최고": round(float(a.max()), 1)}

def after(name, day, k=1):
    """day(날짜) 보다 뒤의 첫 거래일: 하루 수익(종가/전날 종가), 시가 갭(시가/전날 종가), k일 수익"""
    df = D[name]; idx = [i for i, d in enumerate(df.index) if d > day]
    if not idx: return None
    i = idx[0]
    if i == 0 or i + k - 1 >= len(df): return None
    pc = float(df["Close"].iloc[i - 1])
    return {"d1": float(df["Close"].iloc[i]) / pc - 1, "gap": float(df["Open"].iloc[i]) / pc - 1, "d5": float(df["Close"].iloc[min(i + 4, len(df) - 1)]) / pc - 1, "date": str(df.index[i])}

out = {}
start = dt.date(2017, 1, 1)
days = [d for d in btc.index if d >= start]
for thr in (-0.07, -0.10):
    ev = [d for d in days if br.get(d, 0) <= thr]
    res = {"사건 수": len(ev), "사건": [(str(d), round(float(br[d]) * 100, 1)) for d in ev][-12:]}
    for m in ("코스피", "코스닥", "나스닥100", "S&P500"):
        a = [after(m, d) for d in ev]; a = [x for x in a if x]
        res[m] = {"다음날": stats([x["d1"] for x in a]), "시가갭": stats([x["gap"] for x in a]), "5일": stats([x["d5"] for x in a])}
    out[f"하루 급락 {int(thr*100)}%"] = res
# 기준: 모든 거래일
base = {}
for m in ("코스피", "코스닥", "나스닥100", "S&P500"):
    df = D[m][[d >= start for d in D[m].index]]
    c = df["Close"]; base[m] = {"하루": stats(list(c.pct_change().dropna())), "시가갭": stats(list((df["Open"] / c.shift(1) - 1).dropna())),
                                "5일": stats(list((c.shift(-4) / c.shift(1) - 1).dropna()))}
out["기준(모든 날)"] = base
# 주말
wk = []
for d in days:
    if d.weekday() == 6:                      # 일요일 (UTC) 마감 = 월 09시 KST
        f = d - dt.timedelta(days=2)
        if f in btc.index: wk.append((d, float(btc[d]) / float(btc[f]) - 1))
for thr in (-0.05, -0.10):
    ev = [(d, r) for d, r in wk if r <= thr]
    res = {"사건 수": len(ev), "사건": [(str(d), round(r * 100, 1)) for d, r in ev][-12:]}
    for m in ("코스피", "코스닥", "나스닥100", "S&P500"):
        a = [after(m, d) for d, _ in ev]; a = [x for x in a if x]
        res[m] = {"월요일": stats([x["d1"] for x in a]), "월 시가갭": stats([x["gap"] for x in a]), "5일": stats([x["d5"] for x in a])}
    out[f"주말 급락 {int(thr*100)}%"] = res
allm = [d for d, _ in wk]
out["기준(모든 월요일)"] = {m: {"월요일": stats([x["d1"] for x in [after(m, d) for d in allm] if x]), "월 시가갭": stats([x["gap"] for x in [after(m, d) for d in allm] if x])} for m in ("코스피", "코스닥", "나스닥100", "S&P500")}
# 주말 상승 쪽 대칭 (코인이 크게 오른 주말)
ev = [(d, r) for d, r in wk if r >= 0.05]
out["주말 급등 +5%"] = {"사건 수": len(ev), **{m: {"월요일": stats([x["d1"] for x in [after(m, d) for d, _ in ev] if x])} for m in ("코스피", "코스닥", "나스닥100")}}
# 상관: 주말 BTC 수익 vs 월요일 코스피
pairs = [(r, after("코스피", d)) for d, r in wk]; pairs = [(r, x["d1"]) for r, x in pairs if x]
out["상관(주말 BTC vs 월 코스피)"] = round(float(np.corrcoef([p[0] for p in pairs], [p[1] for p in pairs])[0, 1]), 3)
pairs = [(r, after("나스닥100", d)) for d, r in wk]; pairs = [(r, x["d1"]) for r, x in pairs if x]
out["상관(주말 BTC vs 월 나스닥100)"] = round(float(np.corrcoef([p[0] for p in pairs], [p[1] for p in pairs])[0, 1]), 3)
# 최근 3년만
s3 = dt.date(2023, 12, 1)
ev = [(d, r) for d, r in wk if r <= -0.05 and d >= s3]
out["주말 급락 -5% (최근 3년)"] = {"사건 수": len(ev), **{m: {"월요일": stats([x["d1"] for x in [after(m, d) for d, _ in ev] if x])} for m in ("코스피", "코스닥", "나스닥100")}}
json.dump(out, open("bt_coin.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps(out, ensure_ascii=False, indent=1))
