# moneyflow-toss

전설의 투자자(버핏·그레이엄·린치·달리오·리버모어·오닐)의 원칙을 실제 과거 시장 데이터에 적용해 대결시키는 모의투자 시뮬레이터. 웹으로 먼저 만들고 토스 미니앱(앱인토스)으로 옮긴다.

> 교육용 시뮬레이션이다. 특정 종목이나 상품의 매수·매도를 권유하지 않는다.

## 데이터 구조

| 층 | 기간 | 출처 | 키 | 파일 |
|---|---|---|---|---|
| 자산군 (주식·채권·금·부동산·현금) | 1928~ | Damodaran (NYU) | 불필요 | `data/assets_damodaran.json` |
| 업종·스타일 (업종, 규모, 가치, 모멘텀) | 1926~ | Ken French Data Library | 불필요 | `data/kenfrench/*.json` |
| 개별 종목 재무 | 2009~ | SEC EDGAR | 불필요 | 예정 |
| 개별 종목 주가 | 예정 | 무료 주가 API (FMP 등) | 필요 | 예정 — 원본은 저장소에 올리지 않음 |

모든 수익률은 연간, 달러 기준 명목 수익률이고 0.1 = 10%다.

## 파이프라인

- `pipeline/kenfrench.py` — Ken French 업종·스타일 포트폴리오의 연간 수익률(과 업종 장부가/시가)을 받아 `data/kenfrench/`에 저장
- `pipeline/build_app_data.py` — 웹 앱용 작은 파일 `web/data/ind12.json` 생성
- `.github/workflows/data.yml` — 매월 5일 자동 실행, 바뀐 데이터만 커밋. Actions 탭에서 수동 실행도 가능
- `.github/workflows/pages.yml` — `web/`을 GitHub Pages로 배포 (web 변경 시, 데이터 갱신 후 자동)
- `tests/test_kenfrench.py` — 네트워크 없이 파서 검사

## 웹 앱

`web/index.html` 한 파일 + `web/data/`. 세부 조정에서 자산군(1928~) 또는 업종(Ken French 12개, 1927~)을 투자자 기준으로 선별해 고를 수 있다. 종목 탭은 준비 중.

## 원칙

- 과거 시점의 판단에는 그 시점까지의 데이터만 쓴다 (미래 정보 금지).
- 투자자 원칙을 규칙으로 옮긴 부분은 '해석'으로 표시하고, 확인되지 않은 정보는 '자료 부족'으로 둔다.
- 데이터를 쓰는 화면에는 출처를 표기한다.
