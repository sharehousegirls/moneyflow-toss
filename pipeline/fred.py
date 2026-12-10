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


def main():
    req = urllib.request.Request(URL, headers={"User-Agent": "moneyflow-toss data pipeline"})
    with urllib.request.urlopen(req, timeout=60) as r:
        months = monthly_avg(r.read().decode("utf-8"))
    DST.parent.mkdir(parents=True, exist_ok=True)
    DST.write_text(json.dumps({"source": "FRED, CBOE Volatility Index: VIX (VIXCLS)", "url": URL,
                               "retrieved": dt.date.today().isoformat(), "unit": "월평균 지수 포인트",
                               "months": months}, ensure_ascii=False), encoding="utf-8")
    print(f"[완료] VIX 월평균 {min(months)}–{max(months)} ({len(months)}개월)")


if __name__ == "__main__":
    main()
