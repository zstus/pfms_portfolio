# 데이터베이스 스키마 설계 문서 (v2)

## 📋 개요

이 문서는 포트폴리오 추천 시스템의 새로운 데이터베이스 스키마를 설명합니다.
PDF 파일(`세부상품.pdf`, `포트폴리오.pdf`)의 영문 필드명을 기반으로 설계되었습니다.

---

## 🏗️ 테이블 구조

### 1. 관리되어야 하는 기본 테이블

#### 1.1 `risk_tolerance` (위험수용성향 관리)

위험수용성향 5단계를 관리합니다.

```sql
CREATE TABLE risk_tolerance (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code INTEGER UNIQUE NOT NULL,           -- 1, 2, 3, 4, 5
    name_kr VARCHAR(50) NOT NULL,           -- 안정형, 안정추구형, 위험수익중간형, 적극투자형, 공격투자형
    name_en VARCHAR(50) NOT NULL,           -- Conservative, Moderately Conservative, Balanced, Moderately Aggressive, Aggressive
    description VARCHAR(200)
);
```

**데이터 예시:**
| id | code | name_kr | name_en |
|----|------|---------|---------|
| 1 | 1 | 안정형 | Conservative |
| 2 | 2 | 안정추구형 | Moderately Conservative |
| 3 | 3 | 위험수익중간형 | Balanced |
| 4 | 4 | 적극투자형 | Moderately Aggressive |
| 5 | 5 | 공격투자형 | Aggressive |

---

#### 1.2 `portfolio` (포트폴리오 관리)

총수익포트폴리오와 소득포트폴리오를 관리합니다.

```sql
CREATE TABLE portfolio (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    port_code VARCHAR(20) UNIQUE NOT NULL,     -- total_return, income
    port_name_kr VARCHAR(50) NOT NULL,          -- 총수익포트폴리오, 소득포트폴리오
    port_name_en VARCHAR(50),                   -- Total Return Portfolio, Income Portfolio
    age_criteria VARCHAR(100),                  -- 만 60세 미만, 만 60세 이상
    description VARCHAR(200)
);
```

**데이터 예시:**
| id | port_code | port_name_kr | age_criteria |
|----|-----------|--------------|--------------|
| 1 | total_return | 총수익포트폴리오 | 만 60세 미만 |
| 2 | income | 소득포트폴리오 | 만 60세 이상 |

---

#### 1.3 `asset_class` (자산군 관리)

5개 자산군을 관리합니다.

```sql
CREATE TABLE asset_class (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    asset_class_code VARCHAR(20) UNIQUE NOT NULL,    -- cash, bond, equity_growth, equity_dividend, alternative
    asset_class_name_kr VARCHAR(50) NOT NULL,         -- 현금성, 채권, 주식(성장), 주식(배당), 대체/리츠
    asset_class_name_en VARCHAR(50),
    sort_order INTEGER,
    description VARCHAR(200)
);
```

**데이터 예시:**
| id | asset_class_code | asset_class_name_kr | sort_order |
|----|------------------|---------------------|------------|
| 1 | equity_growth | 주식(성장) | 1 |
| 2 | equity_dividend | 주식(배당) | 2 |
| 3 | bond | 채권 | 3 |
| 4 | alternative | 대체/리츠 | 4 |
| 5 | cash | 현금성 | 5 |

---

#### 1.4 `prod_group` (금융상품군 관리)

12개 금융상품군을 관리합니다.

```sql
CREATE TABLE prod_group (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    prod_group_code VARCHAR(20) UNIQUE NOT NULL,
    prod_group_name_kr VARCHAR(50) NOT NULL,      -- 예적금, CMA, RP, CP/단기사채, 채권, 펀드, ETF, 파생결합증권, 파생결합사채, 주식, 선물옵션, 대체투자
    prod_group_name_en VARCHAR(50),
    sort_order INTEGER,
    description VARCHAR(200)
);
```

**데이터 예시:**
| id | prod_group_code | prod_group_name_kr | sort_order |
|----|-----------------|-------------------|------------|
| 1 | deposit | 예적금 | 1 |
| 2 | cma | CMA | 2 |
| 6 | fund | 펀드 | 6 |
| 7 | etf | ETF | 7 |

---

#### 1.5 `prod_detail` (세부상품 관리)

77개 세부상품을 관리합니다.

```sql
CREATE TABLE prod_detail (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    prod_detail_code VARCHAR(50) UNIQUE NOT NULL,
    prod_detail_name_kr VARCHAR(100) NOT NULL,     -- 정기예금, MMF(6등급), 국내주식형(1~2등급) 등
    prod_detail_name_en VARCHAR(100),
    prod_group_id INTEGER NOT NULL,
    prod_type VARCHAR(50),                         -- 채권형, 성장형, 배당형 등 (NULL 가능)
    desc VARCHAR(500),                             -- 비고
    FOREIGN KEY(prod_group_id) REFERENCES prod_group(id)
);
```

**데이터 예시:**
| id | prod_detail_name_kr | prod_group_id | prod_type | desc |
|----|---------------------|---------------|-----------|------|
| 1 | 정기예금 | 1 | NULL | |
| 28 | MMF(6등급) | 6 | 채권형 | |
| 34 | 주식혼합형(3등급) | 6 | 성장형 | |

---

### 2. 관계 테이블 (Mapping Tables)

#### 2.1 `portfolio_allocation` (포트폴리오별 자산군별 위험성향별 배분율 관리)

**목적:** 포트폴리오 유형, 자산군, 위험수용성향 조합에 따른 배분 비중을 저장합니다.

```sql
CREATE TABLE portfolio_allocation (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    portfolio_id INTEGER NOT NULL,
    asset_class_id INTEGER NOT NULL,
    risk_tolerance_id INTEGER NOT NULL,
    allocation_pct FLOAT NOT NULL,                 -- 배분 비중 (%)
    FOREIGN KEY(portfolio_id) REFERENCES portfolio(id),
    FOREIGN KEY(asset_class_id) REFERENCES asset_class(id),
    FOREIGN KEY(risk_tolerance_id) REFERENCES risk_tolerance(id)
);
```

**사용 예시:**
"총수익포트폴리오 + 안정형 + 현금성" 조합의 배분 비중 조회:

```sql
SELECT allocation_pct
FROM portfolio_allocation
WHERE portfolio_id = 1    -- 총수익포트폴리오
  AND risk_tolerance_id = 1  -- 안정형
  AND asset_class_id = 5;    -- 현금성
-- 결과: 20%
```

**데이터 예시:**
| portfolio_id | asset_class_id | risk_tolerance_id | allocation_pct |
|--------------|----------------|-------------------|----------------|
| 1 (총수익) | 1 (주식성장) | 1 (안정형) | 15.0 |
| 1 (총수익) | 5 (현금성) | 1 (안정형) | 20.0 |
| 2 (소득) | 2 (주식배당) | 1 (안정형) | 10.0 |

---

#### 2.2 `prod_group_mapping` (세부상품별 금융상품군 매핑)

**목적:** 정보성 테이블. `prod_detail`에 이미 `prod_group_id`가 있지만, 추가 정보나 다대다 관계가 필요한 경우를 위해 존재합니다.

```sql
CREATE TABLE prod_group_mapping (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    prod_detail_id INTEGER NOT NULL,
    sort_order INTEGER,
    is_primary INTEGER DEFAULT 1,                  -- 1: 주요 상품군, 0: 부차적 상품군
    FOREIGN KEY(prod_detail_id) REFERENCES prod_detail(id)
);
```

---

#### 2.3 `prod_risk_mapping` (세부상품별 제시가능한 위험수용성향 매핑)

**목적:** 각 세부상품이 어떤 위험수용성향에 제시 가능한지 매핑합니다.

```sql
CREATE TABLE prod_risk_mapping (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    prod_detail_id INTEGER NOT NULL,
    risk_tolerance_id INTEGER NOT NULL,
    FOREIGN KEY(prod_detail_id) REFERENCES prod_detail(id),
    FOREIGN KEY(risk_tolerance_id) REFERENCES risk_tolerance(id)
);
```

**데이터 예시:**
| prod_detail_id | risk_tolerance_id | 설명 |
|----------------|-------------------|------|
| 1 (정기예금) | 1 | 안정형에 제시 가능 |
| 1 (정기예금) | 2 | 안정추구형에 제시 가능 |
| 1 (정기예금) | 3 | 위험수익중간형에 제시 가능 |
| 1 (정기예금) | 4 | 적극투자형에 제시 가능 |
| 1 (정기예금) | 5 | 공격투자형에 제시 가능 |
| 36 (국내주식형) | 5 | 공격투자형에만 제시 가능 |

---

#### 2.4 `asset_prod_mapping` (자산군별 위험성향별 세부상품 매핑)

**목적:** 각 세부상품이 어떤 자산군에 속하는지 매핑합니다.

```sql
CREATE TABLE asset_prod_mapping (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    asset_class_id INTEGER NOT NULL,
    prod_detail_id INTEGER NOT NULL,
    sort_order INTEGER,                            -- 같은 자산군 내 표시 순서
    FOREIGN KEY(asset_class_id) REFERENCES asset_class(id),
    FOREIGN KEY(prod_detail_id) REFERENCES prod_detail(id)
);
```

**사용 예시:**
"현금성 자산군 + 안정형"에 제시 가능한 세부상품 조회:

```sql
SELECT pd.prod_detail_name_kr
FROM prod_detail pd
JOIN asset_prod_mapping apm ON pd.id = apm.prod_detail_id
JOIN prod_risk_mapping prm ON pd.id = prm.prod_detail_id
WHERE apm.asset_class_id = 5        -- 현금성
  AND prm.risk_tolerance_id = 1;    -- 안정형
```

**데이터 예시:**
| asset_class_id | prod_detail_id | sort_order |
|----------------|----------------|------------|
| 5 (현금성) | 1 (정기예금) | 0 |
| 5 (현금성) | 2 (적립식저축) | 1 |
| 5 (현금성) | 28 (MMF) | 27 |

---

## 🔄 데이터 흐름 및 조회 로직

### 시나리오 1: 포트폴리오 추천

**입력:** 나이(35), 위험수용성향(3 - 위험수익중간형)

1. **포트폴리오 유형 결정**
   - 나이 < 60 → `port_code = 'total_return'`

2. **자산 배분 비중 조회**
```sql
SELECT
    ac.asset_class_name_kr,
    pa.allocation_pct
FROM portfolio_allocation pa
JOIN portfolio p ON pa.portfolio_id = p.id
JOIN asset_class ac ON pa.asset_class_id = ac.id
JOIN risk_tolerance rt ON pa.risk_tolerance_id = rt.id
WHERE p.port_code = 'total_return'
  AND rt.code = 3
ORDER BY ac.sort_order;
```

**결과:**
| 자산군 | 비중 |
|--------|------|
| 주식(성장) | 45% |
| 주식(배당) | 0% |
| 채권 | 35% |
| 대체/리츠 | 10% |
| 현금성 | 10% |

---

### 시나리오 2: 상품 추천

**입력:** 자산군(현금성), 위험수용성향(1 - 안정형)

```sql
SELECT
    pg.prod_group_name_kr AS 금융상품군,
    pd.prod_type AS 상품성격,
    pd.prod_detail_name_kr AS 세부상품,
    pd.desc AS 비고
FROM prod_detail pd
JOIN prod_group pg ON pd.prod_group_id = pg.id
JOIN asset_prod_mapping apm ON pd.id = apm.prod_detail_id
JOIN asset_class ac ON apm.asset_class_id = ac.id
JOIN prod_risk_mapping prm ON pd.id = prm.prod_detail_id
JOIN risk_tolerance rt ON prm.risk_tolerance_id = rt.id
WHERE ac.asset_class_code = 'cash'
  AND rt.code = 1
ORDER BY pg.sort_order, apm.sort_order;
```

**결과:**
| 금융상품군 | 상품성격 | 세부상품 |
|------------|----------|----------|
| 예적금 | - | 정기예금 |
| 예적금 | - | 적립식저축 |
| CMA | - | CMA(RP형) |
| RP | - | RP(안정형) |
| 펀드 | 채권형 | MMF(6등급) |

---

## 📊 데이터 통계 (현재)

```
- 위험수용성향: 5개
- 포트폴리오 유형: 2개
- 자산군: 5개
- 포트폴리오 배분: 50개 (2 × 5 × 5)
- 금융상품군: 12개
- 세부상품: 77개
- 자산-상품 매핑: 77개
- 상품-위험성향 매핑: 119개
```

---

## ✅ 커버리지 분석

### 자산군 × 위험수용성향별 상품 분포

| 자산군 | 위험1 | 위험2 | 위험3 | 위험4 | 위험5 |
|--------|-------|-------|-------|-------|-------|
| 현금성 | ✅ 11 | ✅ 9 | ✅ 9 | ✅ 10 | ✅ 10 |
| 채권 | ✅ 6 | ✅ 5 | ✅ 5 | ✅ 4 | ✅ 3 |
| 주식(성장) | ❌ 0 | ❌ 0 | ⚠️ 1 | ✅ 5 | ✅ 14 |
| 주식(배당) | ❌ 0 | ⚠️ 1 | ✅ 3 | ✅ 3 | ⚠️ 1 |
| 대체/리츠 | ❌ 0 | ⚠️ 1 | ✅ 3 | ✅ 7 | ✅ 8 |

### 누락된 조합 (상품이 0개인 경우)

1. **주식(성장) + 안정형(1)** - 안정형 투자자를 위한 성장주 상품 부재
2. **주식(성장) + 안정추구형(2)** - 안정추구형을 위한 성장주 상품 부재
3. **주식(배당) + 안정형(1)** - 안정형을 위한 배당주 상품 부재
4. **대체/리츠 + 안정형(1)** - 안정형을 위한 대체투자 상품 부재

> **참고:** 이는 원본 PDF 데이터에도 해당 조합이 없기 때문입니다.
> 필요시 데이터 추가를 고려해야 합니다.

---

## 🔧 주요 개선사항 (v1 대비)

### 1. **영문 필드명 사용**
- PDF의 영문 필드명을 그대로 사용하여 일관성 확보
- `risk_tolerance`, `portfolio`, `asset_class`, `prod_group`, `prod_detail`

### 2. **코드 기반 조회**
- 각 테이블에 `_code` 필드 추가 (예: `port_code`, `asset_class_code`)
- API에서 한국어명이 아닌 코드로 조회 가능

### 3. **다대다 관계 명확화**
- `prod_risk_mapping`: 상품 ↔ 위험성향
- `asset_prod_mapping`: 자산군 ↔ 상품
- 복잡한 필터링 쿼리가 간단해짐

### 4. **정규화 개선**
- `portfolio_allocation`: 포트폴리오별 배분 비중을 하나의 테이블로 통합
- 데이터 중복 제거 및 유지보수성 향상

---

## 📝 API 엔드포인트 변경사항

### 변경된 엔드포인트

#### 1. 위험수용성향 조회
```
GET /api/risk-tolerance
```

**응답 예시:**
```json
[
    {
        "id": 1,
        "code": 1,
        "name_kr": "안정형",
        "name_en": "Conservative",
        "description": "원금 보존을 최우선으로 하는 투자 성향"
    }
]
```

#### 2. 포트폴리오 추천
```
POST /api/portfolio/recommend
```

**요청:**
```json
{
    "age": 35,
    "risk_tolerance_code": 3
}
```

**응답:**
```json
{
    "portfolio_code": "total_return",
    "portfolio_type": "총수익포트폴리오",
    "risk_code": 3,
    "risk_profile": "위험수익중간형",
    "age": 35,
    "allocations": [
        {
            "asset_class": "주식(성장)",
            "asset_class_code": "equity_growth",
            "percentage": 45.0
        }
    ]
}
```

#### 3. 상품 조회
```
GET /api/products?asset_class_code=cash&risk_tolerance_code=1
```

**응답:**
```json
[
    {
        "prod_detail": "정기예금",
        "prod_group": "예적금",
        "prod_type": "-",
        "asset_class": "현금성",
        "desc": ""
    }
]
```

---

## 🚀 실행 방법

### 1. 데이터베이스 초기화
```bash
python backend/init_db_v2.py
```

### 2. API 서버 실행
```bash
python backend/app_v2.py
```

### 3. 테스트
```bash
# 포트폴리오 추천
curl -X POST http://localhost:5001/api/portfolio/recommend \
  -H "Content-Type: application/json" \
  -d '{"age": 35, "risk_tolerance_code": 3}'

# 상품 조회
curl "http://localhost:5001/api/products?asset_class_code=cash&risk_tolerance_code=1"
```

---

## 📚 참고 파일

- `models_v2.py`: SQLAlchemy 모델 정의
- `init_db_v2.py`: 데이터베이스 초기화 스크립트
- `database_v2.py`: 데이터베이스 연결 설정
- `app_v2.py`: Flask API 서버
- `data/세부상품.pdf`: 원본 세부상품 데이터
- `data/포트폴리오.pdf`: 원본 포트폴리오 배분 데이터
