/** 210. 주문 창 열기 — 어느 화면에서든 같은 창(src/OrderSheet.jsx)이 그 자리에서 올라옵니다.
 *  openOrder({ t, side: "buy"|"sell", qty, m: "us"|"kr", px?, held?(보유 수량), tranche2?(2회차) }) */
export const openOrder = (d) => { try { window.dispatchEvent(new CustomEvent("order-open", { detail: d })); } catch {} };

/* 223. 다음 정규장이 열리는 날 — 예약 매도가 언제 나가는지 보여 줄 때 (서버 api/_lib/meritz.js nextOpenDay 와 같은 계산 · 같은 휴장일) */
import MKT_CAL from "../config/market.json";          // 257. 휴장일 한 파일
const HOL = { kr: new Set(Object.keys(MKT_CAL.kr)), us: new Set(Object.keys(MKT_CAL.us)) };
/** 331. 그날(YYYY-MM-DD, 한국 날짜) 한국 정규장 [개장 분, 마감 분] — 보통 [540, 930] · 새해 첫 거래일·수능일은 config/market.json krLate
 *  서버 api/_lib/meritz.js krHours · 파이프라인 scripts/mktcal.py kr_hours 와 같은 표 */
export function krHours(ymd) {
  const x = (MKT_CAL.krLate || {})[ymd];
  const hm = (v) => +String(v).slice(0, 2) * 60 + +String(v).slice(3, 5);
  return x ? [hm(x[0]), hm(x[1])] : [540, 930];
}
export const krLateOf = (ymd) => (MKT_CAL.krLate || {})[ymd]?.[2] || "";
const hhmm = (m) => `${String(m / 60 | 0).padStart(2, "0")}:${String(m % 60).padStart(2, "0")}`;
/** → { d: "2026-11-02", label: "11/2(월) 밤 개장 때" } · 🇺🇸 은 뉴욕 날짜(= 한국에서 그날 밤 개장) */
export function nextOpen(KR, now = Date.now()) {
  const kYmd = new Intl.DateTimeFormat("en-CA", { timeZone: "Asia/Seoul", year: "numeric", month: "2-digit", day: "2-digit" }).format(new Date(now));
  const z = KR ? "Asia/Seoul" : "America/New_York", open = KR ? krHours(kYmd)[0] : 570;   // 331
  const at = (ms) => Object.fromEntries(new Intl.DateTimeFormat("en-CA", { timeZone: z, year: "numeric", month: "2-digit", day: "2-digit", weekday: "short", hour: "2-digit", minute: "2-digit", hourCycle: "h23" })
    .formatToParts(new Date(ms)).map((x) => [x.type, x.value]));
  const p0 = at(now), before = +p0.hour * 60 + +p0.minute < open;
  const W = { Mon: "월", Tue: "화", Wed: "수", Thu: "목", Fri: "금" };
  for (let i = before ? 0 : 1; i < 15; i++) {
    const p = at(now + i * 86400000), d = `${p.year}-${p.month}-${p.day}`;
    if (p.weekday === "Sat" || p.weekday === "Sun" || HOL[KR ? "kr" : "us"].has(d)) continue;
    const md = `${+p.month}/${+p.day}(${W[p.weekday]})`;
    return { d, label: KR ? `${md} ${hhmm(krHours(d)[0])} 장 시작 때` : `${md} 밤 미국 장 시작 때` };
  }
  return { d: "", label: "다음 개장 때" };
}
