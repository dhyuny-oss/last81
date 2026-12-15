/* 335. 📅 일정 — FOMC · 한은 금통위 · 옵션 만기 · 휴장·조기 폐장·늦은 개장 · 실적 (모두 한국 날짜·한국 시각)
 * 데이터: /data/calendar.json (scripts/snap/cal.py — 텔레그램 '내일 일정'과 같은 파일)
 * 실적은 주요 기업(config/events.json major) + 내 보유·관심 종목만 보여 줌
 * 빼려면: 이 파일 + src/TabToday.jsx 의 <CalCard …/> 한 줄 */
import React, { useEffect, useMemo, useState } from "react";
import { C, Card, FS, MONO, ONE, getJson, kstDay, linkBtn } from "./core.jsx";

const FLAG = { us: "🇺🇸", kr: "🇰🇷" };
const ICON = { fomc: "🏛", bok: "🏛", opex: "🎯", hol: "⛔", early: "⏱", late: "⏰", earn: "📊" };
const W = ["일", "월", "화", "수", "목", "금", "토"];
const dayLbl = (d, today) => {
  const diff = Math.round((Date.parse(d) - Date.parse(today)) / 86400000);
  const md = `${+d.slice(5, 7)}/${+d.slice(8, 10)}(${W[new Date(d + "T00:00:00Z").getUTCDay()]})`;
  return diff === 0 ? `오늘 · ${md}` : diff === 1 ? `내일 · ${md}` : md;
};
const addDays = (d, n) => new Date(Date.parse(d) + n * 86400000).toISOString().slice(0, 10);

function Row({ x, mine, now }) {
  const me = x.k === "earn" && mine.has(String(x.tk).toUpperCase());
  const past = x.t && x.d === now.d && x.t < now.hm;
  const tone = x.k === "hol" ? C.red : x.k === "fomc" || x.k === "bok" ? C.gold : x.k === "opex" ? C.cyan : me ? C.emerald : C.text;
  return (
    <div style={{ padding: "4px 0", opacity: past ? 0.45 : 1 }}>
      <div style={{ minWidth: 0 }}>
        <div style={{ fontSize: FS.sm, color: tone, fontWeight: me || x.k !== "earn" ? 700 : 500, ...ONE }}>
          {x.t && <span style={{ fontFamily: MONO, fontSize: FS.xs, color: C.text, marginRight: 6 }}>{x.ap ? "~" : ""}{x.t}</span>}
          {ICON[x.k] || "·"} {FLAG[x.m] || ""} {x.k === "earn" ? `${x.n} 실적` : x.n}
          {me && <span style={{ fontSize: 10.5, color: C.emerald, marginLeft: 4 }}>내 종목</span>}
          {x.k === "earn" && x.sub && <span style={{ fontSize: 10.5, color: C.dim, fontWeight: 500, marginLeft: 4 }}>{x.sub}</span>}
          {x.est && <span style={{ fontSize: 10.5, color: C.muted, fontWeight: 500, marginLeft: 4 }}>예상일</span>}
        </div>
        {x.k !== "earn" && x.sub && <div style={{ fontSize: 10.5, color: C.muted, paddingLeft: 2, ...ONE }}>{x.sub}</div>}
      </div>
    </div>);
}

/** 오늘 탭 카드 — 접힌 상태: 2주 안 5줄 · 펼치면 60일 전부 */
export function CalCard({ pos = [], watch = [], brokerOnly = [] }) {
  const [cal, setCal] = useState(null);
  const [open, setOpen] = useState(false);
  useEffect(() => { getJson("/data/calendar.json?t=" + Date.now()).then(setCal).catch(() => setCal({ ev: [] })); }, []);
  const mine = useMemo(() => new Set([...(pos || []).map(p => p.t), ...(watch || []), ...(brokerOnly || [])].map(t => String(t).toUpperCase())), [pos, watch, brokerOnly]);
  const today = kstDay();
  const kst = new Date(Date.now() + 9 * 3600000), now = { d: today, hm: kst.toISOString().slice(11, 16) };
  const ev = useMemo(() => (cal?.ev || []).filter(x => x.d >= today && (x.k !== "earn" || x.maj || mine.has(String(x.tk).toUpperCase()))), [cal, mine, today]);
  if (!cal) return null;
  const soon = ev.filter(x => x.d <= addDays(today, 13));
  const shown = open ? ev : soon.slice(0, 5);
  const byDay = shown.reduce((a, x) => { (a[x.d] = a[x.d] || []).push(x); return a; }, {});
  const yr = +today.slice(0, 4), needNext = +today.slice(5, 7) === 12 && (cal.lastYear || 0) <= yr;
  return (
    <Card style={{ padding: "6px 12px 4px", margin: "8px 0" }}>
      <button onClick={() => setOpen(v => !v)} style={{ all: "unset", cursor: "pointer", display: "flex", width: "100%", alignItems: "baseline", gap: 6, padding: "4px 0" }}>
        <b style={{ fontSize: FS.md }}>📅 일정</b>
        <span style={{ fontSize: 10.5, color: C.muted }}>한국 시각 · 2주 안 {soon.length}건</span>
        <span style={{ marginLeft: "auto", fontSize: FS.xs, color: C.dim }}>{open ? "접기 ▴" : `전체 ${ev.length}건 ▾`}</span>
      </button>
      {!shown.length && <div style={{ fontSize: FS.xs, color: C.muted, padding: "4px 0 6px" }}>2주 안에 큰 일정이 없습니다</div>}
      {Object.entries(byDay).map(([d, xs]) => (
        <div key={d} style={{ borderTop: `1px solid ${C.border}`, padding: "3px 0" }}>
          <div style={{ fontSize: 10.5, color: d === today ? C.cyan : C.dim, fontWeight: 700, paddingTop: 2 }}>{dayLbl(d, today)}</div>
          {xs.map((x, i) => <Row key={d + i} x={x} mine={mine} now={now} />)}
        </div>))}
      {!open && soon.length > shown.length && <button onClick={() => setOpen(true)} style={{ ...linkBtn, fontSize: FS.xs, minHeight: 30 }}>2주 안 {soon.length - shown.length}건 더 ›</button>}
      {open && <div style={{ fontSize: 10.5, color: C.muted, lineHeight: 1.55, padding: "4px 0 6px", borderTop: `1px solid ${C.border}` }}>
        실적은 주요 기업 + 내 보유·관심만 · '예상일'은 회사가 아직 확정 안 한 날짜(시각 없음) · 미국 실적 시각은 확정된 것만 · 🇰🇷 실적은 날짜만
        · 🇺🇸 옵션 만기는 그날 밤 미국 장 · FOMC 는 미국 오후 2시 = 한국 다음 날 새벽 · 금통위 시각은 보통 그 무렵
        {cal.asOf && ` · ${cal.asOf.slice(5).replace("-", "/")} 기준`}</div>}
      {needNext && <div style={{ fontSize: 10.5, color: C.gold, padding: "0 0 6px" }}>⚠ {yr + 1}년 FOMC·금통위 날짜가 아직 없습니다 — config/events.json (휴장일과 같이)</div>}
    </Card>);
}
