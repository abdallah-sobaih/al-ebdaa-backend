import os
from dotenv import load_dotenv

# تحميل المتغيرات من ملف .env
load_dotenv()

class Settings:
    """إعدادات التطبيق مبسطة بدون Pydantic لتجنب أخطاء RecursionError"""
    
    def __init__(self):
        # Supabase Configuration
        self.supabase_url = os.getenv("SUPABASE_URL", "")
        self.supabase_key = os.getenv("SUPABASE_KEY", "")
        
        # Telegram Configuration
        self.telegram_bot_token = os.getenv("TELEGRAM_BOT_TOKEN", "")
        self.telegram_barber_chat_id = os.getenv("TELEGRAM_BARBER_CHAT_ID", "")
        
        # API Configuration
        self.api_host = os.getenv("API_HOST", "0.0.0.0")
        self.api_port = int(os.getenv("API_PORT", "8000"))
        self.debug = os.getenv("DEBUG", "false").lower() == "true"
        
        # Business hours
        self.opening_time = "09:00"
        self.closing_time = "21:00"
        self.slot_duration_minutes = 30
        self.closed_days = ["Friday"]
    
    def validate_required_fields(self) -> tuple[bool, str]:
        """
        Validate that all required environment variables are set.
        Returns: (is_valid, error_message)
        """
        if not self.supabase_url:
            return False, "SUPABASE_URL not set"
        if not self.supabase_key:
            return False, "SUPABASE_KEY not set"
        if not self.telegram_bot_token:
            return False, "TELEGRAM_BOT_TOKEN not set"
        if not self.telegram_barber_chat_id:
            return False, "TELEGRAM_BARBER_CHAT_ID not set"
        return True, "All required fields are set"


# إنشاء نسخة (Instance) ليستخدمها باقي الكود
settings = Settings()