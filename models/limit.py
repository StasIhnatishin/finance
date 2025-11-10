from sqlalchemy import Column, Integer, Float, ForeignKey
from sqlalchemy.orm import relationship
from .db import Base

class Limit(Base):
    __tablename__ = "limits"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    daily_limit = Column(Float, nullable=True)
    monthly_limit = Column(Float, nullable=True) 

    user = relationship("User", back_populates="limit")
