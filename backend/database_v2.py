from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, scoped_session
import os

# 데이터베이스 파일 경로
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, 'database', 'portfolio_v2.db')

# SQLite 데이터베이스 연결
DATABASE_URL = f'sqlite:///{DB_PATH}'

# 엔진 생성
engine = create_engine(
    DATABASE_URL,
    echo=False,
    connect_args={'check_same_thread': False}
)

# 세션 팩토리
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 스레드 안전한 세션
ScopedSession = scoped_session(SessionLocal)


def get_db():
    """데이터베이스 세션 생성"""
    db = ScopedSession()
    try:
        yield db
    finally:
        db.close()
