"""
Data models for booking requests and responses.
Using Pydantic for validation.
"""
import datetime
from pydantic import BaseModel, Field, field_validator
from datetime import date, time
from typing import Optional
from enum import Enum


class AppointmentStatus(str, Enum):
    """Appointment status enum"""
    BOOKED = "booked"
    CANCELLED = "cancelled"
    COMPLETED = "completed"


class BookingRequest(BaseModel):
    """Request model for creating a new appointment"""
    # التعديل تم في السطر التالي فقط
    date: datetime.date = Field(..., description="Appointment date (YYYY-MM-DD)")
    time: str = Field(..., description="Appointment time (HH:MM format, e.g., 10:00)")
    customer_name: str = Field(..., min_length=1, description="Customer name (required)")
    customer_phone: Optional[str] = Field(None, description="Customer phone (optional)")

    @field_validator('date')
    @classmethod
    def validate_date_not_past(cls, v: datetime.date) -> datetime.date:
        """Ensure date is not in the past"""
        if v < datetime.date.today():
            raise ValueError("Cannot book for past dates")
        return v

    @field_validator('time')
    @classmethod
    def validate_time_format(cls, v: str) -> str:
        """Ensure time is in HH:MM format"""
        parts = v.split(':')
        if len(parts) != 2:
            raise ValueError("Time must be in HH:MM format")
        try:
            hour = int(parts[0])
            minute = int(parts[1])
            if not (0 <= hour <= 23) or not (0 <= minute <= 59):
                raise ValueError("Invalid hour or minute")
            if minute not in [0, 30]:
                raise ValueError("Minutes must be 00 or 30 (30-minute intervals)")
        except (ValueError, IndexError):
            raise ValueError("Time must be in HH:MM format (e.g., 10:00)")
        return v


class BookingResponse(BaseModel):
    """Response model for appointment creation"""
    success: bool
    message: str
    booking_id: Optional[str] = None
    appointment_date: Optional[str] = None
    appointment_time: Optional[str] = None
    customer_name: Optional[str] = None


class AvailableSlot(BaseModel):
    """Model for available time slot"""
    time: str = Field(..., description="Available time (HH:MM)")
    is_available: bool = Field(default=True)


class AvailableSlotsResponse(BaseModel):
    """Response model for available slots query"""
    date: str
    available_slots: list[str] = Field(..., description="List of available times (HH:MM)")
    total_available: int
    business_hours: dict = Field(..., description="Business hours info")


class AppointmentRecord(BaseModel):
    """Model for appointment record (for admin queries)"""
    id: str
    appointment_date: str
    appointment_time: str
    customer_name: str
    customer_phone: Optional[str]
    status: AppointmentStatus
    created_at: str
