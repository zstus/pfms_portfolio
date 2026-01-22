# 데이터베이스 구조 분석 및 문제점

## 📊 현재 데이터베이스 구조

### 1. 테이블 구성

#### 1.1 기본 참조 테이블

**risk_profiles** (위험수용성향)
```sql
- id: PRIMARY KEY
- code: INTEGER (1~5) UNIQUE
- name: VARCHAR(50) - 안정형, 안정추구형, 위험수익중간형, 적극투자형, 공격투자형
- description: VARCHAR(200)
```
📈 **데이터 수**: 5개

**asset_classes** (자산군)
```sql
- id: PRIMARY KEY
- name: VARCHAR(50) UNIQUE
- description: VARCHAR(200)
- sort_order: INTEGER
```
📈 **데이터 수**: 5개
- 현금성
- 채권
- 주식(성장)
- 주식(배당)
- 대체/리츠

**portfolio_types** (포트폴리오 유형)
```sql
- id: PRIMARY KEY
- name: VARCHAR(50) UNIQUE
- description: VARCHAR(200)
- age_criteria: VARCHAR(100)
```
📈 **데이터 수**: 2개
- 총수익포트폴리오 (만 60세 미만)
- 소득포트폴리오 (만 60세 이상)

**product_categories** (상품군)
```sql
- id: PRIMARY KEY
- name: VARCHAR(50) UNIQUE
- description: VARCHAR(200)
- sort_order: INTEGER
```
📈 **데이터 수**: 12개
예적금, CMA, RP, CP/단기사채, 채권, 펀드, ETF, 파생결합증권, 파생결합사채, 주식, 선물옵션, 대체투자

#### 1.2 포트폴리오 배분 테이블

**portfolios** (포트폴리오 배분 비중)
```sql
- id: PRIMARY KEY
- portfolio_type_id: FK → portfolio_types
- risk_profile_id: FK → risk_profiles
- asset_class_id: FK → asset_classes
- percentage: FLOAT
```
📈 **데이터 수**: 50개
- 2개 포트폴리오 유형 × 5개 위험성향 × 5개 자산군 = 50개 조합

#### 1.3 상품 관련 테이블

**product_types** (상품 유형)
```sql
- id: PRIMARY KEY
- category_id: FK → product_categories
- division: VARCHAR(50) - 채권형, 성장형, 배당형 등
- name: VARCHAR(100) - 구체적인 상품 유형명
- description: VARCHAR(200)
```
📈 **데이터 수**: 77개

**products** (상품)
```sql
- id: PRIMARY KEY
- product_type_id: FK → product_types
- asset_class_id: FK → asset_classes
- name: VARCHAR(200)
- remarks: VARCHAR(500)
```
📈 **데이터 수**: 77개

**product_risk_profiles** (다대다 연결 테이블)
```sql
- product_id: FK → products
- risk_profile_id: FK → risk_profiles
- PRIMARY KEY (product_id, risk_profile_id)
```
📈 **데이터 수**: 118개 (상품-위험성향 매핑)

---

## 🔍 데이터 분포 현황

### 자산군별 × 위험수용성향별 상품 분포

| 자산군 | 위험성향 1 | 위험성향 2 | 위험성향 3 | 위험성향 4 | 위험성향 5 | 합계 |
|--------|-----------|-----------|-----------|-----------|-----------|------|
| **현금성** | 11개 | 9개 | 9개 | 10개 | 10개 | 49개 |
| **채권** | 6개 | 5개 | 5개 | 4개 | 3개 | 23개 |
| **주식(성장)** | 0개 | 0개 | 1개 | 5개 | 14개 | 20개 |
| **주식(배당)** | 0개 | 1개 | 3개 | 3개 | 0개 | 7개 |
| **대체/리츠** | 0개 | 1개 | 3개 | 7개 | 8개 | 19개 |

---

## ⚠️ 발견된 문제점

### 1. **상품 데이터 커버리지 부족**

#### 문제점:
- **주식(성장)** 자산군에 위험성향 1, 2번 상품이 **0개**
- **주식(배당)** 자산군에 위험성향 1, 5번 상품이 **0개**
- **대체/리츠** 자산군에 위험성향 1번 상품이 **0개**

#### 영향:
사용자가 아래와 같은 조건으로 포트폴리오를 추천받을 경우:
- **35세, 안정형(1)** → 총수익포트폴리오 → 주식(성장) 15% 배분
  - 하지만 안정형에 맞는 주식(성장) 상품이 **0개**
  - 사용자에게 추천할 상품이 없음!

#### 예시:
```
포트폴리오 배분:
- 주식(성장): 15%
- 채권: 60%
- 대체/리츠: 5%
- 현금성: 20%

상품 추천 시도:
✅ 채권 → 6개 상품 추천 가능
✅ 현금성 → 11개 상품 추천 가능
❌ 주식(성장) → 0개 (추천 불가!)
❌ 대체/리츠 → 0개 (추천 불가!)
```

---

### 2. **원본 PDF 데이터와의 불일치 가능성**

#### 의심 사항:
원본 PDF `상품군.pdf`에는 위험수용성향이 **복수 코드**로 표시되어 있음:
- 예: `1,2,3,4,5` → 모든 위험성향에 적합
- 예: `3,4` → 위험수용성향 3, 4에 적합

#### 현재 데이터베이스 상태:
각 상품이 **1개의 위험수용성향**에만 매핑되어 있는 경우가 많음.

**확인 필요 사례:**
```sql
-- 주식혼합형(3등급) → 위험성향 4만 매핑
-- 원본 PDF에서는 3,4 또는 더 많은 위험성향에 해당할 수 있음

SELECT p.id, pt.name, GROUP_CONCAT(rp.code)
FROM products p
JOIN product_types pt ON p.product_type_id = pt.id
LEFT JOIN product_risk_profiles prp ON p.id = prp.product_id
LEFT JOIN risk_profiles rp ON prp.risk_profile_id = rp.id
WHERE pt.name LIKE '%주식혼합형%'
GROUP BY p.id;

결과: 주식혼합형(3등급) → 위험성향 4만 매핑됨
```

---

### 3. **init_db.py의 위험수용성향 파싱 문제**

#### 코드 분석:
```python
def parse_risk_profiles(risk_str):
    """위험수용성향 문자열을 리스트로 파싱 (예: '1,2,3,4,5' -> [1, 2, 3, 4, 5])"""
    if not risk_str or risk_str.strip() == '':
        return []
    return [int(x.strip()) for x in str(risk_str).split(',')]
```

이 함수는 제대로 작동하지만, **데이터 삽입 과정**에서 문제가 있을 수 있음.

#### 확인된 문제:
`init_db.py`의 `products_data` 리스트에서:
```python
('펀드', '성장형', '주식혼합형(3등급)', '주식(성장)', '4', ''),
```
위험수용성향이 **'4'** 하나만 입력됨.

원본 PDF를 다시 확인하면:
- 주식혼합형(3등급)은 펀드 위험등급 3등급이므로, 위험수용성향 **3, 4** 또는 **3, 4, 5**에 해당할 수 있음

---

### 4. **API 쿼리 성능 문제 (해결됨)**

#### 과거 문제:
```python
# 문제가 있던 코드
Product.risk_profiles.contains(risk_profile)
```
SQLAlchemy의 `contains()`가 다대다 관계에서 제대로 작동하지 않음.

#### 해결된 코드:
```python
# 수정된 코드 (models.py:192-207)
products = session.query(
    Product, ProductType, ProductCategory
).join(
    ProductType, Product.product_type_id == ProductType.id
).join(
    ProductCategory, ProductType.category_id == ProductCategory.id
).join(
    product_risk_profiles, Product.id == product_risk_profiles.c.product_id
).filter(
    Product.asset_class_id == asset_class.id,
    product_risk_profiles.c.risk_profile_id == risk_profile.id
).order_by(
    ProductCategory.sort_order,
    ProductType.id
).all()
```

---

## 🔧 개선 제안

### 제안 1: 원본 PDF 데이터 재검증 및 수정

1. **`data/상품군.pdf`를 다시 열어서 각 상품의 위험수용성향 확인**
2. **`init_db.py`의 `products_data` 리스트 수정**
   - 각 상품의 위험수용성향을 정확하게 입력
   - 예: `'1,2,3,4,5'`, `'3,4'`, `'4,5'` 등

### 제안 2: 상품 데이터 보완

**누락된 조합에 대한 상품 추가:**

| 자산군 | 위험성향 | 현재 상품 수 | 권장 조치 |
|--------|---------|-------------|-----------|
| 주식(성장) | 1 | 0개 | ❌ 안정형 투자자를 위한 주식형 상품 추가 필요 (예: 배당성장주 펀드, 안정적인 우량주 ETF) |
| 주식(성장) | 2 | 0개 | ❌ 안정추구형 투자자를 위한 저변동성 주식 상품 추가 |
| 주식(배당) | 1 | 0개 | ❌ 안정형 투자자를 위한 고배당 우선주 등 추가 |
| 주식(배당) | 5 | 0개 | ❌ 공격투자형 투자자를 위한 고위험 배당 전략 상품 추가 |
| 대체/리츠 | 1 | 0개 | ❌ 안정형 리츠 상품 추가 (안정형 리츠는 이미 데이터에 있으나 위험성향 매핑 누락) |

### 제안 3: 데이터베이스 재초기화

```bash
# 1. 기존 데이터베이스 삭제
rm database/portfolio.db

# 2. init_db.py 수정 후 재실행
python backend/init_db.py
```

### 제안 4: 유연한 상품 추천 로직 추가

상품이 없는 경우 **인접 위험성향의 상품** 추천:
```python
# 예시: 위험성향 1에 주식(성장) 상품이 없으면
# 위험성향 2의 상품 중 상대적으로 안정적인 것을 추천
```

---

## 📝 상품 데이터 수정 체크리스트

### 우선순위 높음 (필수)
- [ ] 원본 PDF `상품군.pdf` 열어서 전체 상품의 위험수용성향 재확인
- [ ] 주식혼합형(3등급) → 위험성향 3,4 확인 및 수정
- [ ] 안정형 리츠 → 위험성향 1,2,3 확인 및 수정
- [ ] 배당주/우선주 → 위험성향 1,2,3,4 확인 및 수정

### 우선순위 중간
- [ ] 모든 펀드 상품의 위험등급과 위험수용성향 매핑 재검증
- [ ] ETF 상품의 위험성향 재검증

### 우선순위 낮음
- [ ] 상품별 설명(remarks) 보완
- [ ] 상품명(name) 필드 활용 검토

---

## 🧪 테스트 쿼리

### 커버리지 확인 쿼리
```sql
-- 자산군별, 위험성향별 상품 분포 확인
SELECT
    ac.name as 자산군,
    rp.code as 위험성향,
    COUNT(DISTINCT p.id) as 상품수
FROM asset_classes ac
CROSS JOIN risk_profiles rp
LEFT JOIN products p ON p.asset_class_id = ac.id
LEFT JOIN product_risk_profiles prp ON p.id = prp.product_id AND prp.risk_profile_id = rp.id
WHERE prp.product_id IS NOT NULL
GROUP BY ac.name, rp.code
ORDER BY ac.name, rp.code;
```

### 누락 조합 찾기
```sql
-- 상품이 0개인 자산군-위험성향 조합 찾기
SELECT
    ac.name as 자산군,
    rp.code as 위험성향,
    '누락' as 상태
FROM asset_classes ac
CROSS JOIN risk_profiles rp
WHERE NOT EXISTS (
    SELECT 1
    FROM products p
    JOIN product_risk_profiles prp ON p.id = prp.product_id
    WHERE p.asset_class_id = ac.id
    AND prp.risk_profile_id = rp.id
)
ORDER BY ac.name, rp.code;
```

---

## 📌 결론

**핵심 문제**:
상품 데이터의 위험수용성향 매핑이 **원본 PDF와 불일치**하여, 특정 포트폴리오 조합에서 추천할 상품이 없는 문제 발생.

**해결 방법**:
1. 원본 PDF 재확인
2. `init_db.py`의 `products_data` 수정
3. 데이터베이스 재초기화

**예상 소요 시간**: 30분~1시간 (PDF 확인 + 데이터 수정)
