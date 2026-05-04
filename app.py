import os
import requests
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from datetime import date, time, datetime, timedelta
from typing import List
from supabase import create_client, Client
from dotenv import load_dotenv

# تحميل المتغيرات من ملف .env
load_dotenv()

app = FastAPI()

# ---------------------------------------------------------------------------
# حل مشكلة CORS للمتصفح 
# ---------------------------------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# إعدادات قاعدة البيانات وتلغرام
# ---------------------------------------------------------------------------
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

if not SUPABASE_URL or not SUPABASE_KEY:
    raise Exception("تأكد من وجود بيانات Supabase في ملف .env")

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

TELEGRAM_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

# ---------------------------------------------------------------------------
# إعدادات أوقات العمل
# ---------------------------------------------------------------------------
OPENING_TIME   = time(10, 0)   
CLOSING_TIME   = time(20, 0)   
SLOT_DURATION  = 30            
CLOSED_WEEKDAYS: set[int] = {5}  

# ---------------------------------------------------------------------------
# النماذج (Models)
# ---------------------------------------------------------------------------
class BookingRequest(BaseModel):
    date: str
    time: str
    customer_name: str
    customer_phone: str = ""

# ---------------------------------------------------------------------------
# الدوال المساعدة
# ---------------------------------------------------------------------------
def generate_all_slots(opening: time, closing: time, duration_minutes: int) -> List[str]:
    slots = []
    current = datetime.combine(date.today(), opening)
    end     = datetime.combine(date.today(), closing)

    while current < end:
        slots.append(current.strftime("%H:%M"))
        current += timedelta(minutes=duration_minutes)

    return slots

def send_telegram_message(message: str):
    if not TELEGRAM_TOKEN or not TELEGRAM_CHAT_ID:
        return
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {"chat_id": TELEGRAM_CHAT_ID, "text": message}
    try:
        requests.post(url, json=payload)
    except Exception as e:
        print(f"فشل إرسال رسالة التلغرام: {e}")

# ---------------------------------------------------------------------------
# المسار 1: جلب المواعيد المتاحة 
# ---------------------------------------------------------------------------
@app.get("/available-slots")
async def get_available_slots(request_date: str = Query(..., alias="date")):
    try:
        target_date = datetime.strptime(request_date, "%Y-%m-%d").date()
    except ValueError:
        raise HTTPException(status_code=400, detail="صيغة التاريخ غير صحيحة.")

    today = date.today()
    if target_date < today:
        raise HTTPException(status_code=400, detail="لا يمكن الحجز في تاريخ سابق.")

    if target_date.weekday() in CLOSED_WEEKDAYS:
        raise HTTPException(status_code=409, detail="الصالون مغلق في هذا اليوم.")

    all_slots = generate_all_slots(OPENING_TIME, CLOSING_TIME, SLOT_DURATION)

    try:
        # تم التعديل هنا: appointment_time و booked
        response = (
            supabase.table("appointments")
            .select("appointment_time")
            .eq("appointment_date", request_date)
            .eq("status", "booked")
            .execute()
        )
        booked_records = response.data 
    except Exception as e:
        print(f"🔥 الخطأ الحقيقي: {e}")
        raise HTTPException(status_code=500, detail="تعذّر الاتصال بقاعدة البيانات.")

    # تم التعديل هنا: appointment_time
    booked_times: set[str] = {record["appointment_time"][:5] for record in booked_records}

    available_slots = []
    now = datetime.now().time()

    for slot in all_slots:
        if slot in booked_times:
            continue
        if target_date == today:
            slot_time = datetime.strptime(slot, "%H:%M").time()
            if slot_time <= now:
                continue
        available_slots.append(slot)

    return {"date": request_date, "available_slots": available_slots}

# ---------------------------------------------------------------------------
# المسار 2: تأكيد الحجز 
# ---------------------------------------------------------------------------
@app.post("/book-appointment")
async def book_appointment(request: BookingRequest):
    # تم التعديل هنا للبحث بشكل صحيح لتجنب الحجز المزدوج
    response = supabase.table("appointments").select("*").eq("appointment_date", request.date).eq("appointment_time", request.time).eq("status", "booked").execute()
    
    if len(response.data) > 0:
        raise HTTPException(status_code=409, detail="هذا الموعد محجوز مسبقاً، يرجى اختيار موعد آخر.")

    # تم التعديل هنا ليتم الحفظ بأسماء الأعمدة الصحيحة
    insert_data = {
        "appointment_date": request.date,
        "appointment_time": request.time,
        "customer_name": request.customer_name,
        "customer_phone": request.customer_phone,
        "status": "booked"
    }
    
    insert_response = supabase.table("appointments").insert(insert_data).execute()
    
    msg = f"🔔 حجز جديد في صالون الإبداع!\n\n👤 الاسم: {request.customer_name}\n📅 التاريخ: {request.date}\n⏰ الوقت: {request.time}\n📞 الهاتف: {request.customer_phone}"
    send_telegram_message(msg)

    return {"success": True, "message": "تم الحجز بنجاح", "booking_id": insert_response.data[0]['id']}