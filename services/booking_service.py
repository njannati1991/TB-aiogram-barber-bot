# services/booking_service.py
from datetime import date, datetime, time, timedelta
from typing import Sequence, Optional
from sqlalchemy import select, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession

from database.models import Booking, BookingStatus, WorkingHours, Service
from utils.jalali import get_weekday_index


async def get_available_slots(
    session: AsyncSession,
    target_date: date,
    service_duration: int,
    slot_interval_minutes: int = 30,
) -> list[time]:
    """
    محاسبه اسلات‌های زمانی آزاد برای یک تاریخ مشخص و بر اساس مدت زمان سرویس.
    slot_interval_minutes: فاصله شروع هر نوبت پیشنهادی (مثلا هر ۳۰ دقیقه یک اسلات چک شود).
    """
    weekday_idx = get_weekday_index(target_date)

    # ۱. استخراج ساعت کاری روز مشخص
    query_wh = select(WorkingHours).where(WorkingHours.day_of_week == weekday_idx)
    result_wh = await session.execute(query_wh)
    working_hour = result_wh.scalar_one_or_none()

    if not working_hour or working_hour.is_day_off:
        return []

    # ۲. استخراج رزروهای موجود در آن روز که معتبر هستند (PENDING یا CONFIRMED)
    query_bookings = select(Booking).where(
        and_(
            Booking.booking_date == target_date,
            Booking.status.in_([BookingStatus.PENDING, BookingStatus.CONFIRMED]),
        )
    )
    result_bookings = await session.execute(query_bookings)
    existing_bookings = result_bookings.scalars().all()

    # ۳. تولید اسلات‌های کاندید بین start_time و end_time
    available_slots: list[time] = []

    # تبدیل time به datetime فرضی برای محاسبات timedelta
    dummy_date = date.today()
    current_slot_dt = datetime.combine(dummy_date, working_hour.start_time)
    end_dt = datetime.combine(dummy_date, working_hour.end_time)
    service_delta = timedelta(minutes=service_duration)
    step_delta = timedelta(minutes=slot_interval_minutes)

    # زمان فعلی در صورت انتخاب امروز
    now = datetime.now()
    is_today = target_date == date.today()

    while current_slot_dt + service_delta <= end_dt:
        slot_start_time = current_slot_dt.time()
        slot_end_time = (current_slot_dt + service_delta).time()

        # بررسی نگذشتن زمان اگر تاریخ مربوط به امروز است
        if is_today and slot_start_time <= now.time():
            current_slot_dt += step_delta
            continue

        # بررسی عدم تداخل (Overlap) با رزروهای قبلی
        # شرط تداخل: start1 < end2 AND start2 < end1
        has_overlap = False
        for b in existing_bookings:
            if slot_start_time < b.end_time and b.start_time < slot_end_time:
                has_overlap = True
                break

        if not has_overlap:
            available_slots.append(slot_start_time)

        current_slot_dt += step_delta

    return available_slots


async def is_slot_still_available(
    session: AsyncSession,
    target_date: date,
    start_time: time,
    end_time: time,
) -> bool:
    """بررسی نهایی آزاد بودن تایم قبل از ثبت قطعی (جلوگیری از Race Condition / Double Booking)"""
    query = select(Booking).where(
        and_(
            Booking.booking_date == target_date,
            Booking.status.in_([BookingStatus.PENDING, BookingStatus.CONFIRMED]),
            Booking.start_time < end_time,
            start_time < Booking.end_time,
        )
    )
    result = await session.execute(query)
    return result.scalar_one_or_none() is None


async def create_booking(
    session: AsyncSession,
    user_id: int,
    service_id: int,
    booking_date: date,
    start_time: time,
    duration_minutes: int,
) -> Optional[Booking]:
    """ثبت نوبت جدید در دیتابیس با وضعیت اولیه PENDING"""
    dummy_date = date.today()
    start_dt = datetime.combine(dummy_date, start_time)
    end_time = (start_dt + timedelta(minutes=duration_minutes)).time()

    # بررسی دوباره برای جلوگیری از ثبت همزمان
    if not await is_slot_still_available(session, booking_date, start_time, end_time):
        return None

    new_booking = Booking(
        user_id=user_id,
        service_id=service_id,
        booking_date=booking_date,
        start_time=start_time,
        end_time=end_time,
        status=BookingStatus.PENDING,
    )
    session.add(new_booking)
    await session.commit()
    await session.refresh(new_booking)
    return new_booking
