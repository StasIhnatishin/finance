from sqlalchemy import Column, Integer, Float, String, ForeignKey, Date
from sqlalchemy.orm import relationship
from datetime import date
from .db import Base

class Income(Base):
    __tablename__ = "income"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    source_id = Column(Integer, ForeignKey("income_sources.id", ondelete="CASCADE"), nullable=True)
    amount = Column(Float, nullable=False)
    date = Column(Date, default=date.today, nullable=False)
    user = relationship("User", back_populates="incomes")
    source = relationship("IncomeSource", back_populates="incomes")
