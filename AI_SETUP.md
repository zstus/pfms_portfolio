# AI 조언 기능 설정 가이드

## 🔑 OpenAI API 키 설정 방법

AI 포트폴리오 조언 기능을 사용하려면 OpenAI API 키가 필요합니다.

---

## 📋 단계별 설정 가이드

### 1단계: OpenAI API 키 발급받기

1. [OpenAI 플랫폼](https://platform.openai.com/)에 접속
2. 계정 로그인 (없으면 회원가입)
3. 상단 메뉴에서 **"API keys"** 클릭
4. **"Create new secret key"** 버튼 클릭
5. 생성된 API 키 복사 (예: `sk-proj-xxxxxxxxxxxxx`)
   - ⚠️ **중요**: 이 키는 한 번만 표시되므로 안전한 곳에 저장하세요!

---

### 2단계: API 키를 환경 변수로 설정하기

#### 방법 A: 매번 서버 시작할 때마다 설정 (간단)

터미널에서 서버를 시작할 때 다음과 같이 실행:

```bash
# 프로젝트 디렉토리로 이동
cd /Users/zstus_mini/Desktop/dev/kblife/2026포트폴리오

# 가상환경 활성화
source venv/bin/activate

# API 키 설정 후 서버 실행
OPENAI_API_KEY="여기에-발급받은-키-붙여넣기" python backend/app_v2.py
```

**예시:**
```bash
OPENAI_API_KEY="sk-proj-abc123def456" python backend/app_v2.py
```

#### 방법 B: 영구적으로 설정 (권장)

**macOS 사용자 (zsh 쉘):**

1. 터미널 열기
2. 다음 명령어 실행:
```bash
echo 'export OPENAI_API_KEY="여기에-발급받은-키-붙여넣기"' >> ~/.zshrc
source ~/.zshrc
```

3. 설정 확인:
```bash
echo $OPENAI_API_KEY
```

**macOS 사용자 (bash 쉘):**

```bash
echo 'export OPENAI_API_KEY="여기에-발급받은-키-붙여넣기"' >> ~/.bashrc
source ~/.bashrc
```

---

### 3단계: 서버 실행

API 키 설정 후 서버를 실행:

```bash
cd /Users/zstus_mini/Desktop/dev/kblife/2026포트폴리오
source venv/bin/activate
python backend/app_v2.py
```

서버 시작 시 다음과 같은 메시지가 표시됩니다:
```
======================================================================
포트폴리오 추천 시스템 - API 서버 시작 (v2)
======================================================================
서버 주소: http://localhost:5001
API 문서: http://localhost:5001/api/health
데이터베이스: portfolio_v2.db
======================================================================
```

---

## ✅ 설정 확인하기

### API 키가 제대로 설정되었는지 확인:

1. 터미널에서 확인:
```bash
echo $OPENAI_API_KEY
```
출력: `sk-proj-xxxxxxxxxxxxx` (발급받은 키가 표시되어야 함)

2. 웹 브라우저에서 확인:
   - `http://localhost:5001` 접속
   - 포트폴리오 추천 받기
   - 재무목표 입력 후 "AI 조언받기" 클릭
   - AI 조언이 생성되면 성공!

3. 브라우저 콘솔 확인 (F12 → Console):
   - API 키가 없으면: `⚠️ OpenAI API 키가 설정되지 않아 데모 응답을 반환합니다`
   - API 키가 있으면: 위 메시지가 표시되지 않음

---

## 💡 API 키 없이 사용하기

API 키가 없어도 시스템은 정상 작동합니다:
- **데모 모드**로 자동 전환됩니다
- 미리 작성된 포트폴리오 조언을 제공합니다
- 개발 및 테스트 용도로 충분합니다

실제 AI 기반 맞춤형 조언을 받으려면 API 키 설정이 필요합니다.

---

## 💰 비용 안내

- **모델**: OpenAI GPT-3.5-turbo
- **예상 비용**: 조언 1회당 약 $0.001-0.002 (약 1-2원)
- **참고**: [OpenAI 요금표](https://openai.com/pricing)

처음 가입 시 무료 크레딧이 제공되므로 테스트 가능합니다.

---

## 🔧 문제 해결

### 문제 1: "API 키가 인식되지 않습니다"

**해결 방법:**
```bash
# 1. 환경 변수 확인
echo $OPENAI_API_KEY

# 2. 출력이 없거나 잘못된 경우 다시 설정
export OPENAI_API_KEY="sk-proj-xxxxxxxxxxxxx"

# 3. 서버 재시작
python backend/app_v2.py
```

### 문제 2: "API 호출 실패"

**가능한 원인:**
1. API 키가 만료되었거나 잘못됨
2. OpenAI 계정에 크레딧이 부족
3. 네트워크 연결 문제

**해결 방법:**
- [OpenAI 플랫폼](https://platform.openai.com/)에서 API 키 상태 확인
- 사용량 한도 확인
- 새로운 API 키 발급

### 문제 3: "서버는 실행되지만 AI 조언이 데모로만 나옴"

**해결 방법:**
1. 서버를 종료 (Ctrl+C)
2. 환경 변수 다시 설정:
```bash
export OPENAI_API_KEY="여기에-키-붙여넣기"
```
3. 서버 재시작:
```bash
python backend/app_v2.py
```

---

## ⚠️ 보안 주의사항

### 절대 하지 말아야 할 것:
- ❌ API 키를 소스코드에 직접 작성
- ❌ API 키를 Git에 커밋
- ❌ API 키를 공개 저장소에 업로드
- ❌ API 키를 다른 사람과 공유

### 해야 할 것:
- ✅ 환경 변수로만 관리
- ✅ API 키가 노출되면 즉시 폐기하고 재발급
- ✅ `.gitignore`에 `.env` 파일 추가 (환경 변수 파일 사용 시)

---

## 📞 추가 도움이 필요하신가요?

- OpenAI 공식 문서: https://platform.openai.com/docs
- API 키 관리: https://platform.openai.com/api-keys
- 요금 및 사용량: https://platform.openai.com/usage
