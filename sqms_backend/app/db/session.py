"""数据库引擎与会话管理。"""

from collections.abc import Generator

from sqlalchemy import text
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings
import app.models  # noqa: F401  确保 ORM 模型注册到 Base 元数据

settings = get_settings()

engine = create_engine(
    settings.sqlalchemy_database_uri,
    pool_pre_ping=True,
    pool_recycle=3600,
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    """为接口提供数据库会话。"""

    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_database_connection() -> bool:
    """执行轻量 SQL 以检查数据库是否可连通。"""

    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
    return True
