"""
Booking business logic service.
Handles slot availability, validation, and booking creation.
"""

import logging
from datetime import datetime, date, timedelta
from typing import Optional, List
from supabase import create_client, Client

logger = logging.getLogger(__name__)


class BookingService:
    """Handle booking business logic"""
    
    def __init__(self, supabase_client: Client, settings):
        """
        Initialize booking service
        
        Args:
            supabase_client: Supabase client instance
            settings: Application settings
        """
        self.client = supabase_client
        self.settings = settings
        self.opening_time = settings.opening_time
        self.closing_time = settings.closing_time
        self.slot_duration_minutes = settings.slot_duration_minutes
        self.closed_days = settings.closed_days
    
    def get_available_slots(self, booking_date: str) -> Optional[List[str]]:
        """
        Get all available time slots for a given date
        
        Args:
            booking_date: Date in YYYY-MM-DD format
        
        Returns:
            List of available times (HH:MM) or None if error
        """
        try:
            # Parse the date
            date_obj = datetime.strptime(booking_date, "%Y-%m-%d").date()
            
            # Check if date is valid
            is_valid, error = self._validate_booking_date(date_obj)
            if not is_valid:
                logger.warning(f"Invalid booking date {booking_date}: {error}")
                return None
            
            # Generate all possible slots for the day
            all_slots = self._generate_all_slots_for_day()
            
            # Get booked slots from database
            booked_slots = self._get_booked_slots(booking_date)
            if booked_slots is None:
                logger.error(f"Error fetching booked slots for {booking_date}")
                return None
            
            # Return available slots
            available_slots = [slot for slot in all_slots if slot not in booked_slots]
            logger.info(f"Found {len(available_slots)} available slots for {booking_date}")
            
            return available_slots
        
        except ValueError as e:
            logger.error(f"Date parsing error: {str(e)}")
            return None
        except Exception as e:
            logger.error(f"Error getting available slots: {str(e)}")
            return None
    
    def create_booking(
        self,
        booking_date: str,
        booking_time: str,
        customer_name: str,
        customer_phone: Optional[str] = None
    ) -> tuple[bool, str, Optional[str]]:
        """
        Create a new appointment booking
        
        Args:
            booking_date: Date in YYYY-MM-DD format
            booking_time: Time in HH:MM format
            customer_name: Customer name (required)
            customer_phone: Customer phone (optional)
        
        Returns:
            (success, message, booking_id) or (False, error_message, None)
        """
        try:
            # Validate booking date and time
            is_valid, error = self._validate_booking(booking_date, booking_time)
            if not is_valid:
                logger.warning(f"Invalid booking attempt: {error}")
                return False, error, None
            
            # Convert time to database format (HH:MM:SS)
            time_with_seconds = f"{booking_time}:00"
            
            # Attempt to insert booking
            response = self.client.table("appointments").insert({
                "appointment_date": booking_date,
                "appointment_time": time_with_seconds,
                "customer_name": customer_name,
                "customer_phone": customer_phone,
                "status": "booked"
            }).execute()
            
            # Check if insertion was successful
            if response.data:
                booking_id = response.data[0]["id"]
                logger.info(f"Booking created: {booking_id} for {customer_name} on {booking_date} at {booking_time}")
                return True, "Booking successful", booking_id
            else:
                # This shouldn't happen if RLS is configured correctly
                logger.error(f"Insert returned no data: {response}")
                return False, "Failed to create booking", None
        
        except Exception as e:
            error_str = str(e)
            
            # Check for unique constraint violation
            if "unique_appointment_slot" in error_str or "duplicate" in error_str.lower():
                logger.warning(f"Duplicate booking attempt for {booking_date} at {booking_time}")
                return False, "Time slot already booked. Please select another time.", None
            
            logger.error(f"Error creating booking: {error_str}")
            return False, f"Booking failed: {error_str}", None
    
    def get_bookings_for_date(self, booking_date: str) -> Optional[List[dict]]:
        """
        Get all bookings for a given date (for admin use)
        
        Args:
            booking_date: Date in YYYY-MM-DD format
        
        Returns:
            List of bookings or None if error
        """
        try:
            response = self.client.table("appointments").select(
                "id, appointment_date, appointment_time, customer_name, customer_phone, status, created_at"
            ).eq("appointment_date", booking_date).eq("status", "booked").order(
                "appointment_time", desc=False
            ).execute()
            
            logger.info(f"Retrieved {len(response.data)} bookings for {booking_date}")
            return response.data
        
        except Exception as e:
            logger.error(f"Error fetching bookings: {str(e)}")
            return None
    
    # ========== PRIVATE METHODS ==========
    
    def _validate_booking_date(self, booking_date: date) -> tuple[bool, str]:
        """
        Validate if a date is available for booking
        
        Returns:
            (is_valid, error_message)
        """
        today = date.today()
        
        # Check if date is in the past
        if booking_date < today:
            return False, "Cannot book for past dates"
        
        # Check if date is more than 30 days in future
        max_future_date = today + timedelta(days=30)
        if booking_date > max_future_date:
            return False, "Can only book up to 30 days in advance"
        
        # Check if day is closed (e.g., Friday)
        day_name = booking_date.strftime("%A")
        if day_name in self.closed_days:
            return False, f"Barbershop closed on {day_name}s"
        
        return True, ""
    
    def _validate_booking(self, booking_date: str, booking_time: str) -> tuple[bool, str]:
        """
        Validate booking date and time
        
        Returns:
            (is_valid, error_message)
        """
        try:
            date_obj = datetime.strptime(booking_date, "%Y-%m-%d").date()
            is_valid, error = self._validate_booking_date(date_obj)
            if not is_valid:
                return False, error
            
            # Validate time format and business hours
            time_obj = datetime.strptime(booking_time, "%H:%M").time()
            opening = datetime.strptime(self.opening_time, "%H:%M").time()
            closing = datetime.strptime(self.closing_time, "%H:%M").time()
            
            if time_obj < opening or time_obj >= closing:
                return False, f"Time must be between {self.opening_time} and {self.closing_time}"
            
            return True, ""
        except ValueError as e:
            return False, f"Invalid date or time format: {str(e)}"
    
    def _generate_all_slots_for_day(self) -> List[str]:
        """
        Generate all possible 30-minute slots for a business day
        
        Returns:
            List of times in HH:MM format
        """
        slots = []
        opening = datetime.strptime(self.opening_time, "%H:%M")
        closing = datetime.strptime(self.closing_time, "%H:%M")
        
        current = opening
        while current < closing:
            slots.append(current.strftime("%H:%M"))
            current = current.replace(minute=(current.minute + self.slot_duration_minutes) % 60,
                                     hour=current.hour + (current.minute + self.slot_duration_minutes) // 60)
        
        return slots
    
    def _get_booked_slots(self, booking_date: str) -> Optional[List[str]]:
        """
        Get list of booked time slots for a given date
        
        Returns:
            List of times in HH:MM format or None if error
        """
        try:
            response = self.client.table("appointments").select(
                "appointment_time"
            ).eq("appointment_date", booking_date).eq(
                "status", "booked"
            ).execute()
            
            # Extract time strings and convert from HH:MM:SS to HH:MM
            booked_slots = [
                item["appointment_time"][:5]  # Take first 5 chars (HH:MM)
                for item in response.data
            ]
            
            return booked_slots
        
        except Exception as e:
            logger.error(f"Error fetching booked slots: {str(e)}")
            return None
