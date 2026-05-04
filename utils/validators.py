"""
Validation utilities for dates and times.
"""

from datetime import datetime, date, timedelta
import logging

logger = logging.getLogger(__name__)


def validate_date_format(date_str: str) -> tuple[bool, str]:
    """
    Validate date string is in YYYY-MM-DD format
    
    Returns:
        (is_valid, error_message)
    """
    try:
        datetime.strptime(date_str, "%Y-%m-%d")
        return True, ""
    except ValueError:
        return False, "Date must be in YYYY-MM-DD format"


def validate_time_format(time_str: str) -> tuple[bool, str]:
    """
    Validate time string is in HH:MM format
    
    Returns:
        (is_valid, error_message)
    """
    try:
        parts = time_str.split(":")
        if len(parts) != 2:
            raise ValueError("Must have hours and minutes")
        
        hour = int(parts[0])
        minute = int(parts[1])
        
        if not (0 <= hour <= 23):
            raise ValueError("Hour must be 0-23")
        if not (0 <= minute <= 59):
            raise ValueError("Minute must be 0-59")
        
        # Verify it's a 30-minute interval
        if minute not in [0, 30]:
            raise ValueError("Minutes must be 00 or 30")
        
        return True, ""
    except ValueError as e:
        return False, f"Invalid time format: {str(e)}"


def validate_customer_name(name: str) -> tuple[bool, str]:
    """
    Validate customer name
    
    Returns:
        (is_valid, error_message)
    """
    if not name or len(name.strip()) == 0:
        return False, "Customer name is required"
    if len(name) > 100:
        return False, "Customer name too long (max 100 chars)"
    return True, ""


def validate_customer_phone(phone: str) -> tuple[bool, str]:
    """
    Validate customer phone (optional, but if provided should be valid)
    
    Returns:
        (is_valid, error_message)
    """
    if not phone:
        return True, ""  # Phone is optional
    
    # Remove spaces and special chars for validation
    clean_phone = "".join(c for c in phone if c.isdigit())
    
    if len(clean_phone) < 7:
        return False, "Phone number too short"
    if len(clean_phone) > 20:
        return False, "Phone number too long"
    
    return True, ""
