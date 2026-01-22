# Ubuntu 배포 가이드

이 문서는 현재 프로젝트(포트폴리오 추천 시스템)를 **Ubuntu 22.04 LTS** 기반 서버에 배포하는 방법을 단계별 명령어와 함께 정리한 것입니다. 모든 명령은 `bash` 쉘 기준이며, 필요 시 `sudo` 권한이 요구됩니다.

---

## 0. 사전 준비

1. **GitHub 리포지터리 생성**
   - GitHub에서 새 리포지터리를 만들고 현재 로컬 작업물을 push 합니다.
   - 리포지터리 URL 예시: `https://github.com/<YOUR_ORG>/<YOUR_REPO>.git`

2. **서버 접속 정보**
   - Ubuntu 서버의 공인 IP/도메인, SSH 계정, 방화벽/보안 그룹 설정을 확인합니다.
   - 5001 포트(Flask) 또는 프록시 뒤에서 사용할 HTTP 포트가 허용되어야 합니다.

3. **OpenAI API Key (선택)**
   - `OPENAI_API_KEY` 환경 변수를 사용할 계획이라면 키를 준비합니다.

---

## 1. 서버 기본 세팅

```bash
# 서버 접속
ssh <USER>@<SERVER_IP>

# 패키지 업데이트
sudo apt update && sudo apt upgrade -y

# 필수 패키지 설치
sudo apt install -y git python3 python3-venv python3-pip nginx
```

---

## 2. 프로젝트 클론

```bash
# 배포용 디렉터리 생성 (예: /opt/kblife-portfolio)
sudo mkdir -p /opt/kblife-portfolio
sudo chown $USER:$USER /opt/kblife-portfolio
cd /opt/kblife-portfolio

# GitHub에서 소스 내려받기
git clone https://github.com/<YOUR_ORG>/<YOUR_REPO>.git app
cd app
```

> **Tip**: production 브랜치가 있다면 `git checkout main` 대신 `git checkout production` 등을 실행하세요.

---

## 3. Python 가상환경 및 패키지 설치

```bash
# 가상환경 생성
python3 -m venv venv

# 가상환경 활성화
source venv/bin/activate

# 백엔드 의존성 설치
pip install --upgrade pip
pip install -r backend/requirements.txt
```

---

## 4. 데이터베이스 초기화

```bash
# (가상환경 활성화 상태에서)
python backend/init_db_v2.py

# DB 파일 확인
tree database
```

> 기본 SQLite DB 파일은 `database/portfolio_v2.db`로 생성됩니다.

---

## 5. 환경 변수 설정

1. **임시 설정 (세션 한정)**
   ```bash
   export OPENAI_API_KEY="sk-..."  # 선택 사항
   ```

2. **영구 설정 (`~/.bashrc` 예시)**
   ```bash
   echo 'export OPENAI_API_KEY="sk-..."' >> ~/.bashrc
   source ~/.bashrc
   ```

> OpenAI API를 사용하지 않는다면 이 단계를 건너뜁니다. 미설정 시 데모 응답이 반환됩니다.

---

## 6. 백엔드 실행 (Flask 개발 서버)

### 6-1. 직접 실행 (임시)
```bash
cd /opt/kblife-portfolio/app
source venv/bin/activate
python backend/app_v2.py
```

- 서버는 기본적으로 `http://0.0.0.0:5001`에서 동작합니다.
- SSH 종료 후에도 유지하려면 `tmux`/`screen` 또는 `systemd` 서비스를 사용하는 것이 좋습니다.

### 6-2. systemd 서비스 등록 (권장)
1. 서비스 파일 생성
   ```bash
   sudo tee /etc/systemd/system/kblife-portfolio.service > /dev/null <<'SERVICE'
   [Unit]
   Description=KB Portfolio API
   After=network.target

   [Service]
   User=%i
   WorkingDirectory=/opt/kblife-portfolio/app
   Environment="OPENAI_API_KEY=${OPENAI_API_KEY}"
   ExecStart=/opt/kblife-portfolio/app/venv/bin/python backend/app_v2.py
   Restart=always

   [Install]
   WantedBy=multi-user.target
   SERVICE
   ```

2. 서비스 활성화
   ```bash
   sudo systemctl daemon-reload
   sudo systemctl enable --now kblife-portfolio.service
   sudo systemctl status kblife-portfolio.service
   ```

---

## 7. Nginx 리버스 프록시 (선택)

Flask 개발 서버를 5001 포트에서 그대로 노출하지 않으려면 Nginx로 프록시를 구성합니다.

```bash
sudo tee /etc/nginx/sites-available/kblife-portfolio > /dev/null <<'NGINX'
server {
    listen 80;
    server_name <YOUR_DOMAIN_OR_IP>;

    location / {
        proxy_pass http://127.0.0.1:5001;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
NGINX

sudo ln -s /etc/nginx/sites-available/kblife-portfolio /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

HTTPS가 필요하다면 [Certbot](https://certbot.eff.org/)으로 SSL 인증서를 발급받습니다.

---

## 8. 배포 이후 운영

1. **로그 확인**
   ```bash
   # Flask 개발 서버 직접 실행 중이라면 터미널에서 바로 확인
   # systemd 서비스 사용 시
   journalctl -u kblife-portfolio.service -f
   ```

2. **업데이트 반영**
   ```bash
   cd /opt/kblife-portfolio/app
   git pull origin main  # 혹은 사용 중인 브랜치
   source venv/bin/activate
   pip install -r backend/requirements.txt --upgrade
   python backend/init_db_v2.py  # DB 스키마 변경 시
   sudo systemctl restart kblife-portfolio.service
   ```

3. **백업**
   - `database/portfolio_v2.db` 파일을 주기적으로 스냅샷/백업합니다.
   - GitHub 리포지터리를 정기적으로 최신 상태로 유지합니다.

---

## 9. 문제 해결 체크리스트

| 증상 | 확인 사항 |
|------|------------|
| Flask 서버가 뜨지 않음 | `python backend/app_v2.py` 실행 시 오류 로그 확인, 포트 충돌 여부 (`lsof -i :5001`) |
| AI 조언이 데모 모드로만 동작 | `echo $OPENAI_API_KEY`로 환경 변수 확인 |
| Nginx 502 Bad Gateway | Flask 프로세스가 실행 중인지 `systemctl status`로 확인 |
| DB 관련 오류 | `database/portfolio_v2.db` 권한/경로 확인, `python backend/init_db_v2.py` 재실행 |

---

## 10. 추가 참고 자료

- `README.md`: 프로젝트 개요 및 기능 설명
- `AI_SETUP.md`: OpenAI API 키 설정 방법
- `DATABASE_SCHEMA_V2.md`: 데이터베이스 구조 상세

필요 시 이 문서를 팀/운영 문서에 추가하여 최신 상태로 유지해 주세요.
