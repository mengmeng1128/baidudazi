"""ORM 声明基类。表结构以 scripts/schema.sql 为准，不使用 create_all 建表。"""
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass