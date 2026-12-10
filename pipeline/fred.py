"""FRED에서 공포지수(VIX, CBOE Volatility Index)를 받아 월평균으로 저장한다 → data/fred/vix.json

API 키 없음 (fredgraph.csv 공개 다운로드). 출처: Federal Reserve Bank of St. Louis, FRED, series VIXCLS.
실행: python pipeline/fred.py
"""
import csv
import datetime as dt
import io
import json
import urllib.request
from pathlib import Path

URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id=VIXCLS"
# FRED가 응답하지 않을 때 쓰는 CBOE 공식 일별 VIX 파일 (DATE,OPEN,HIGH,LOW,CLOSE, 날짜는 MM/DD/YYYY)
CBOE = "https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv"
DST = Path(__file__).resolve().parent.parent / "data" / "fred" / "vix.json"


def monthly_avg(text: str) -> dict:
    by = {}
    rows = csv.reader(io.StringIO(text))
    next(rows, None)
    for row in rows:
        if len(row) < 2:
            continue
        try:
            v = float(row[1])
        except ValueError:
            continue  # 휴장일은 '.' 또는 빈칸
        by.setdefault(row[0][:4] + row[0][5:7], []).append(v)
    return {m: round(sum(v) / len(v), 2) for m, v in sorted(by.items())}


def cboe_monthly(text: str) -> dict:
    by = {}
    rows = csv.reader(io.StringIO(text))
    next(rows, None)
    for row in rows:
        try:
            mm, _, yy = row[0].split("/")
            v = float(row[4])
        except (ValueError, IndexError):
            continue
        by.setdefault(yy + mm.zfill(2), []).append(v)
    return {m: round(sum(v) / len(v), 2) for m, v in sorted(by.items())}


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (moneyflow-toss data pipeline)"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read().decode("utf-8")


def main():
    src = "FRED, CBOE Volatility Index: VIX (VIXCLS)"
    try:
        months = monthly_avg(get(URL))
    except Exception as e:
        print(f"FRED 실패({e}), CBOE 파일로 대신 받아요")
        months, src = cboe_monthly(get(CBOE)), "Cboe Global Markets, VIX_History.csv (종가)"
    DST.parent.mkdir(parents=True, exist_ok=True)
    DST.write_text(json.dumps({"source": src, "url": URL if src.startswith("FRED") else CBOE,
                               "retrieved": dt.date.today().isoformat(), "unit": "월평균 지수 포인트",
                               "months": months}, ensure_ascii=False), encoding="utf-8")
    print(f"[완료] VIX 월평균 {min(months)}–{max(months)} ({len(months)}개월)")


if __name__ == "__main__":
    main()
