# 포트폴리오 추천 시스템

KB생명 맞춤형 포트폴리오 제안 시스템

## 📌 프로젝트 개요

개인의 기본 정보(현재 나이, 위험수용성향)에 따라 시기별 맞춤 포트폴리오를 제시하는 웹 애플리케이션입니다.

## 주요 기능

### 1. 사용자 입력
- **현재 나이**: 사용자의 현재 연령
- **위험수용성향**: 5단계 (안정형, 안정추구형, 위험수익중간형, 적극투자형, 공격투자형)

### 2. 포트폴리오 제안
- **은퇴 기준**: 만 60세
- **은퇴 전**: 총수익포트폴리오
  - 자본 증식에 초점
  - 성장 중심의 자산 배분
- **은퇴 후**: 소득포트폴리오
  - 안정적인 현금흐름 창출에 초점
  - 배당 및 이자 수익 중심의 자산 배분

### 3. 자산군별 비중 제시
각 포트폴리오는 5개 자산군으로 구성됩니다:
- **현금성**: 예적금, CMA, RP, CP/단기사채, MMF 등
- **채권**: 국고채, 회사채, 금융채 등
- **주식(성장)**: 국내외 주식형 펀드/ETF, 개별 주식 등
- **주식(배당)**: 배당주, 우선주, 배당형 펀드/ETF 등
- **대체/리츠**: 리츠, 원자재, 파생상품, 대체투자 등

### 4. 상품군/유형 추천
- 각 자산군 내에서 사용자의 위험수용성향에 맞는 구체적인 상품군과 유형을 제시
- 위험등급(1~5)에 따른 필터링

## 기술 스택

### 백엔드
- **언어**: Python 3.8+
- **프레임워크**: Flask
- **데이터베이스**: SQLite
- **ORM**: SQLAlchemy

### 프론트엔드
- **기본**: HTML5, CSS3, JavaScript (ES6+)
- **스타일링**: 순수 CSS (반응형 디자인)
- **차트**: Chart.js (포트폴리오 시각화)

## 데이터베이스 구조

### 주요 테이블

1. **risk_profiles**: 위험수용성향 정의
2. **asset_classes**: 자산군 정의
3. **portfolio_types**: 포트폴리오 유형 (총수익/소득)
4. **portfolios**: 포트폴리오별 자산 배분 비중
5. **product_categories**: 상품군 (예적금, 펀드, ETF 등)
6. **product_types**: 구체적인 상품 유형
7. **products**: 상품 상세 정보 (자산군, 위험등급 매핑)

## 프로젝트 구조

```
2026포트폴리오/
├── data/                      # 원본 PDF 파일
│   ├── 상품군.pdf
│   └── 포트폴리오.pdf
├── backend/
│   ├── app.py                # Flask 애플리케이션
│   ├── models.py             # SQLAlchemy 모델
│   ├── database.py           # DB 연결 설정
│   ├── init_db.py            # DB 초기화 및 데이터 로딩
│   └── requirements.txt      # Python 패키지 의존성
├── frontend/
│   ├── index.html            # 메인 페이지
│   ├── css/
│   │   └── style.css         # 스타일시트
│   └── js/
│       └── app.js            # 프론트엔드 로직
├── database/
│   └── portfolio.db          # SQLite 데이터베이스 (생성됨)
└── README.md
```

## 🚀 빠른 시작

### 1. 필요 패키지 설치

```bash
cd /Users/zstus_mini/Desktop/dev/kblife/2026포트폴리오
source venv/bin/activate
pip install -r backend/requirements.txt
```

### 2. 데이터베이스 초기화 (최초 1회만)

```bash
python backend/init_db_v2.py
```

### 3. 서버 실행

```bash
python backend/app_v2.py
```

서버는 `http://localhost:5001`에서 실행됩니다.

### 4. 웹 브라우저에서 접속

```
http://localhost:5001
```

---

## 🤖 AI 기능 설정 (선택 사항)

AI 포트폴리오 조언 기능을 사용하려면:

**자세한 설정 방법: [AI_SETUP.md](AI_SETUP.md) 참고**

**간단 설정:**
```bash
export OPENAI_API_KEY="sk-proj-xxxxxxxxxxxxx"
python backend/app_v2.py
```

> 💡 API 키 없이도 데모 모드로 정상 작동합니다.

## API 엔드포인트

### GET /api/risk-profiles
위험수용성향 목록 조회

### POST /api/portfolio/recommend
포트폴리오 추천

**요청 본문**:
```json
{
  "age": 35,
  "risk_profile_id": 3
}
```

**응답**:
```json
{
  "portfolio_type": "총수익포트폴리오",
  "asset_allocation": [
    {"asset_class": "현금성", "percentage": 10},
    {"asset_class": "채권", "percentage": 35},
    {"asset_class": "주식(성장)", "percentage": 45},
    {"asset_class": "주식(배당)", "percentage": 0},
    {"asset_class": "대체/리츠", "percentage": 10}
  ]
}
```

### GET /api/products
상품 목록 조회 (자산군, 위험수용성향 필터링 가능)

**쿼리 파라미터**:
- `asset_class_id`: 자산군 ID
- `risk_profile_id`: 위험수용성향 ID

## 주요 특징

### 1. 확장성
- 정규화된 데이터베이스 설계로 새로운 상품/포트폴리오 추가 용이
- 위험등급과 자산군의 다대다 관계 지원

### 2. 유연성
- 포트폴리오 비중 조정이 데이터베이스 수정만으로 가능
- 상품 분류 체계의 계층적 구조 (상품군 > 구분 > 유형)

### 3. 재사용성
- RESTful API 설계로 다양한 프론트엔드 통합 가능
- 모듈화된 백엔드 구조

## 향후 개선 사항

- [ ] 사용자 인증 및 프로필 저장 기능
- [ ] 포트폴리오 리밸런싱 알림
- [ ] 실제 상품 데이터 연동
- [ ] 백테스팅 기능
- [ ] 수익률 시뮬레이션

## 라이선스

Private Project

## 연락처

문의사항이 있으시면 프로젝트 관리자에게 연락해주세요.
