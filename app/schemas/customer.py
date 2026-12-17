"""Customer API schemas."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class CustomerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    customer_code: str
    name: str
    email: str
    company: str
    plan: str
    status: str
    country: str
    phone: str
    notes: str
    last_contact_at: datetime | None
    created_at: datetime
    updated_at: datetime
