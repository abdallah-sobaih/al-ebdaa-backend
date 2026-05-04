"""
Telegram Bot integration service.
Sends appointment notifications to the barber's Telegram chat.
"""

import requests
import logging
from typing import Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class TelegramService:
    """Handle Telegram Bot API integration"""
    
    def __init__(self, bot_token: str, chat_id: str):
        """
        Initialize Telegram service
        
        Args:
            bot_token: Telegram Bot token from @BotFather
            chat_id: Barber's Telegram chat ID
        """
        self.bot_token = bot_token
        self.chat_id = chat_id
        self.base_url = f"https://api.telegram.org/bot{bot_token}"
    
    def send_booking_notification(
        self,
        customer_name: str,
        appointment_date: str,
        appointment_time: str,
        customer_phone: Optional[str] = None
    ) -> tuple[bool, str]:
        """
        Send booking notification to barber via Telegram
        
        Args:
            customer_name: Customer name
            appointment_date: Date in YYYY-MM-DD format
            appointment_time: Time in HH:MM format
            customer_phone: Customer phone (optional)
        
        Returns:
            (success, message)
        """
        # Format date for display (e.g., "Saturday, May 10, 2026")
        try:
            from datetime import datetime as dt
            date_obj = dt.strptime(appointment_date, "%Y-%m-%d")
            formatted_date = date_obj.strftime("%A, %B %d, %Y")
        except:
            formatted_date = appointment_date
        
        # Construct Arabic message
        message = self._build_arabic_notification(
            customer_name,
            formatted_date,
            appointment_time,
            customer_phone
        )
        
        # Send via Telegram API
        return self._send_message(message)
    
    def _build_arabic_notification(
        self,
        customer_name: str,
        appointment_date: str,
        appointment_time: str,
        customer_phone: Optional[str]
    ) -> str:
        """
        Build Arabic notification message
        
        Args:
            customer_name: Customer name
            appointment_date: Formatted date
            appointment_time: Time in HH:MM
            customer_phone: Phone number (optional)
        
        Returns:
            Arabic message string
        """
        message = f"""📅 <b>حجز جديد</b>

<b>الاسم:</b> {customer_name}
<b>التاريخ:</b> {appointment_date}
<b>الوقت:</b> {appointment_time}"""
        
        if customer_phone:
            message += f"\n<b>الهاتف:</b> {customer_phone}"
        
        message += f"\n\n✅ تم تسجيل الحجز بنجاح"
        
        return message
    
    def _send_message(self, message: str) -> tuple[bool, str]:
        """
        Send message via Telegram API
        
        Args:
            message: Message text (supports HTML formatting)
        
        Returns:
            (success, message)
        """
        try:
            url = f"{self.base_url}/sendMessage"
            payload = {
                "chat_id": self.chat_id,
                "text": message,
                "parse_mode": "HTML"
            }
            
            response = requests.post(url, json=payload, timeout=10)
            
            if response.status_code == 200:
                logger.info(f"Telegram message sent successfully to chat {self.chat_id}")
                return True, "Notification sent"
            else:
                error_msg = f"Telegram API error: {response.status_code} - {response.text}"
                logger.error(error_msg)
                return False, error_msg
        
        except requests.exceptions.Timeout:
            error_msg = "Telegram request timeout"
            logger.error(error_msg)
            return False, error_msg
        except Exception as e:
            error_msg = f"Error sending Telegram message: {str(e)}"
            logger.error(error_msg)
            return False, error_msg
    
    def test_connection(self) -> tuple[bool, str]:
        """
        Test Telegram bot connection
        
        Returns:
            (success, message)
        """
        try:
            url = f"{self.base_url}/getMe"
            response = requests.get(url, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                bot_info = data.get("result", {})
                logger.info(f"Telegram bot connected: {bot_info.get('username')}")
                return True, f"Bot connected: @{bot_info.get('username')}"
            else:
                return False, f"Invalid bot token: {response.status_code}"
        except Exception as e:
            return False, f"Connection error: {str(e)}"
