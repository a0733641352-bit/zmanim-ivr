from pydantic import BaseModel, Field
from datetime import date

class ZmanimRequest(BaseModel):
    settlement_code: str = Field(min_length=1)
    date: date
    method: str = "gra"

class CallerSettings(BaseModel):
    phone: str = Field(min_length=3, max_length=30)
    settlement_code: str | None = None
    settlement_name: str | None = None
    calculation_method: str = "gra"
