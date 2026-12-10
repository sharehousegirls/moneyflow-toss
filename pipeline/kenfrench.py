"""Ken French Data Library에서 업종·스타일 포트폴리오의 연간 수익률을 받아 JSON으로 저장한다.

- API 키가 필요 없다. GitHub Actions에서 월 1회 실행된다 (.github/workflows/data.yml).
- 출처: Kenneth R. French Data Library (https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html)
  데이터를 쓰는 화면에는 출처를 표기한다.

실행:  python pipeline/kenfrench.py            # 전체 데이터셋
       python pipeline/kenfrench.py --only ind12
"""
from __future__ import annotations

import argparse
import datetime as dt
import io
import json
import re
import sys
import urllib.request
import zipfile
from pathlib import Path

BASE = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/"
OUT = Path(__file__).resolve().parent.parent / "data" / "kenfrench"

# key: (zip 파일명, 설명, 어떤 투자자 원칙에 쓰는지)
DATASETS = {
    "ind12": ("12_Industry_Portfolios_CSV.zip", "12개 업종 포트폴리오", "업종 탭 기본 목록"),
    "ind49": ("49_Industry_Portfolios_CSV.zip", "49개 업종 포트폴리오", "업종 탭 상세 목록"),
    "size": ("Portfolios_Formed_on_ME_CSV.zip", "기업 규모(시가총액)별 포트폴리오", "린치(소형주)"),
    "value": ("Portfolios_Formed_on_BE-ME_CSV.zip", "장부가/시가(가치주 지표)별 포트폴리오", "그레이엄·버핏(가치주)"),
    "momentum": ("10_Portfolios_Prior_12_2_CSV.zip", "직전 12개월 수익률(모멘텀)별 포트폴리오", "리버모어·오닐(추세)"),
    "factors": ("F-F_Research_Data_Factors_CSV.zip", "시장·규모·가치 팩터", "기준선·검증"),
}

MISSING = {-99.99, -999.0, -99.0}


def parse_csv(text: str) -> dict:
    """Ken French CSV 텍스트에서 '연간' 구간만 뽑는다.

    파일은 [제목줄] → [,헤더,...] → [연도/연월, 값, ...] 묶음이 여러 개 이어진 형태다.
    연도가 4자리인 행만 연간 데이터로 본다. 수익률은 % 단위라 100으로 나누고,
    'BE / ME'처럼 비율인 구간(제목에 BE가 들어감)은 그대로 둔다.
    반환: {제목: {"columns": [...], "years": {"1927": [0.01, ...]}}}
    """
    sections: dict = {}
    title, header = "", None
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        cells = [c.strip() for c in line.split(",")]
        first = cells[0]
        if re.fullmatch(r"\d{4}|\d{6}", first):
            if header is None or len(first) != 4:
                continue  # 월별 행은 건너뜀
            scale = 1 if re.search(r"\bBE\b", title) else 100
            vals = []
            for c in cells[1 : len(header) + 1]:
                try:
                    v = float(c)
                    vals.append(None if v in MISSING else round(v / scale, 6))
                except ValueError:
                    vals.append(None)
            sec = sections.setdefault(title or "Annual", {"columns": header, "years": {}})
            sec["years"][first] = vals
        elif first == "" and len(cells) > 1:
            header = [c for c in cells[1:] if c != ""]
        else:
            title, header = re.sub(r"\s+", " ", line.strip(", ")), None
    return {k: v for k, v in sections.items() if v["years"]}


def fetch(zip_name: str) -> str:
    req = urllib.request.Request(BASE + zip_name, headers={"User-Agent": "moneyflow-toss data pipeline"})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read()
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        name = next(n for n in z.namelist() if n.lower().endswith(".csv"))
        return z.read(name).decode("latin-1")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", choices=sorted(DATASETS))
    args = ap.parse_args(argv)
    OUT.mkdir(parents=True, exist_ok=True)
    today = dt.date.today().isoformat()
    failed = []
    for key in args.only or DATASETS:
        zip_name, desc, use = DATASETS[key]
        try:
            sections = parse_csv(fetch(zip_name))
        except Exception as e:  # 한 데이터셋이 실패해도 나머지는 계속
            print(f"[실패] {key} ({zip_name}): {e}", file=sys.stderr)
            failed.append(key)
            continue
        doc = {
            "source": "Kenneth R. French Data Library",
            "url": BASE + zip_name,
            "retrieved": today,
            "description": desc,
            "used_for": use,
            "unit": "annual return (0.1 = 10%), calendar year",
            "sections": sections,
        }
        path = OUT / f"{key}.json"
        path.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
        years = [y for s in sections.values() for y in s["years"]]
        print(f"[완료] {key}: 구간 {len(sections)}개, {min(years)}–{max(years)} → {path.name}")
    return 1 if failed and len(failed) == len(args.only or DATASETS) else 0


if __name__ == "__main__":
    sys.exit(main())
