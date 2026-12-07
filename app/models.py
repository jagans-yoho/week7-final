from sqlalchemy import Column, ForeignKey, Integer, String, Text
from app.database import Base


class Tenant(Base):
  __tablename__ = "tenants"
  id = Column(Integer, primary_key=True, index=True)
  name = Column(String(100), unique=True, nullable=False)


class User(Base):
  __tablename__ = "users"
  id = Column(Integer, primary_key=True, index=True)
  tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)
  username = Column(String(100), unique=True, nullable=False)
  hashed_password = Column(Text, nullable=False)
  role = Column(String(20), nullable=False, default="member")


class Document(Base):
  __tablename__ = "documents"
  id = Column(Integer, primary_key=True, index=True)
  tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)
  title = Column(String(200), nullable=False)
  content = Column(Text, nullable=False)


class Chat(Base):
  __tablename__ = "chats"
  id = Column(Integer, primary_key=True, index=True)
  tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)
  user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
  message = Column(Text, nullable=False)