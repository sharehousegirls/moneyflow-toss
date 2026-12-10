"""EDGAR 선별 로직 테스트 (네트워크 없이). 실행: python tests/test_edgar.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import edgar  # noqa: E402

Y = 2025
YEARS = range(Y - 10, Y + 1)


def make():
    d = {k: {y: {} for y in YEARS} for k in edgar.METRICS}
    # 1: 버핏형 우량주 — 높은 ROE, 높은 마진, 낮은 부채, 대형
    for y in YEARS:
        d["eq"][y][1] = 100e9; d["liab"][y][1] = 50e9; d["ni"][y][1] = 20e9 + (y - 2015) * 1e9
        d["rev"][y][1] = 100e9; d["opi"][y][1] = 30e9; d["eps"][y][1] = 2.0; d["flt"][y][1] = 400e9
    # 2: 그레이엄형 — 싸고 튼튼, 10년 흑자·배당, 이익 성장
    for y in YEARS:
        d["eq"][y][2] = 10e9; d["liab"][y][2] = 4e9; d["ni"][y][2] = 1e9; d["rev"][y][2] = 8e9
        d["ca"][y][2] = 6e9
        d["cl"][y][2] = 2e9; d["div"][y][2] = 3e8; d["flt"][y][2] = 12e9; d["opi"][y][2] = 1.2e9
        d["eps"][y][2] = 1.0 + (y - 2015) * 0.1
    # 3: 린치형 — EPS 연 20% 성장, PER 낮음
    for i, y in enumerate(YEARS):
        d["eps"][y][3] = 1.0 * 1.2 ** i; d["eq"][y][3] = 5e9; d["liab"][y][3] = 2e9
        d["ni"][y][3] = 0.5e9 * 1.2 ** i; d["flt"][y][3] = 6e9
    # 4: 오닐형 — EPS 3년 연속 30%+, ROE 높음
    for i, y in enumerate(YEARS):
        d["eps"][y][4] = 1.0 * 1.35 ** i; d["eq"][y][4] = 2e9; d["liab"][y][4] = 3e9
        d["ni"][y][4] = 0.5e9; d["flt"][y][4] = 20e9
    # 5: 적자 기업 — 어디에도 안 들어가야 함
    for y in YEARS:
        d["eq"][y][5] = 1e9; d["ni"][y][5] = -1e8; d["flt"][y][5] = 1e9; d["eps"][y][5] = -0.5
    return d


def test_screen():
    uni = {i: (f"T{i}", f"Co{i}") for i in range(1, 6)}
    r = edgar.screen(make(), Y, uni)
    names = {k: [x["t"] for x in v["items"]] for k, v in r.items()}
    assert names["buffett"] == ["T1"], names
    assert "T2" in names["graham"] and "T1" not in names["graham"], names
    assert "T3" in names["lynch"], names
    assert names["oneil"] == ["T4"], names
    assert all("T5" not in v for v in names.values())


def test_collect_and_fill_liabilities():
    calls = []

    def fake(url):
        calls.append(url)
        if "LiabilitiesAndStockholdersEquity" in url:
            return {"data": [{"cik": 9, "val": 300, "entityName": "X"}]}
        if "/StockholdersEquity/" in url:
            return {"data": [{"cik": 9, "val": 100, "entityName": "X"}]}
        return None

    d, names = edgar.collect([2025], fetch=fake)
    assert d["liab"][2025][9] == 200
    assert any("CY2025Q4I" in u for u in calls) and any("dei/EntityPublicFloat" in u and "CY2025Q2I" in u for u in calls)


if __name__ == "__main__":
    test_screen()
    test_collect_and_fill_liabilities()
    print("OK")
