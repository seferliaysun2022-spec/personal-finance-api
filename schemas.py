from datetime import date
from typing import Literal, Optional
from pydantic import BaseModel, Field


class TransactionBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=120)
    amount: float = Field(..., gt=0)
    tx_type: Literal["income", "expense"]
    category: str = Field(..., min_length=1, max_length=60)
    tx_date: date = Field(default_factory=date.today)
    note: Optional[str] = Field(default=None, max_length=300)


class TransactionCreate(TransactionBase):
    pass


class TransactionUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=120)
    amount: Optional[float] = Field(default=None, gt=0)
    tx_type: Optional[Literal["income", "expense"]] = None
    category: Optional[str] = Field(default=None, min_length=1, max_length=60)
    tx_date: Optional[date] = None
    note: Optional[str] = Field(default=None, max_length=300)


class TransactionResponse(TransactionBase):
    id: int