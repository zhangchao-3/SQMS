"""声明 SQLAlchemy 声明式基类，所有 ORM 模型从此导入。"""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """所有模型的基类。"""
