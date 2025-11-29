from sqlalchemy import Column, Integer, String, Boolean, BigInteger, DateTime, Text
from sqlalchemy.sql import func
from app.core.database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    password_hash = Column(String)
    is_active = Column(Boolean, default=True)
    is_superuser = Column(Boolean, default=False)
    data_limit = Column(BigInteger, default=0)
    data_used = Column(BigInteger, default=0)
    expire_date = Column(DateTime, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    status = Column(String, default="offline")
    
    server_ip = Column(String)
    port = Column(Integer)
    protocol = Column(String, default="udp")
    client_cert = Column(Text)
    client_key = Column(Text)
    ovpn_config = Column(Text)
