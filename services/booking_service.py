# services/booking_service.py
from datetime import date, datetime, time, timedelta
from typing import List, Sequence, Optional, Tuple
from sqlalchemy import select, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from database.models import Booking, BookingStatus, BusinessProfile, WorkingHours, Service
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


async def update_booking_status(
    session: AsyncSession,
    booking_id: int,
    new_status: BookingStatus,
) -> Optional[Booking]:
    """تغییر وضعیت رزرو فقط در صورتی که هنوز در وضعیت PENDING باشد."""

    query = (
        select(Booking)
        .options(
            selectinload(Booking.user),
            selectinload(Booking.service),
        )
        .where(
            Booking.id == booking_id,
            Booking.status == BookingStatus.PENDING,
        )
    )

    result = await session.execute(query)
    booking = result.scalar_one_or_none()

    if not booking:
        return None

    booking.status = new_status

    await session.commit()
    await session.refresh(booking)

    return booking



async def get_user_active_bookings(
    session: AsyncSession,
    user_id: int
) -> List[Booking]:
    """دریافت نوبت‌های فعال و آینده کاربر به ترتیب تاریخ و ساعت"""
    today = date.today()
    
    query = (
        select(Booking)
        .options(
            selectinload(Booking.service),
            selectinload(Booking.user)
        )
        .where(
            Booking.user_id == user_id,
            Booking.booking_date >= today,
            Booking.status.in_([BookingStatus.PENDING, BookingStatus.CONFIRMED])
        )
        .order_by(Booking.booking_date.asc(), Booking.start_time.asc())
    )
    result = await session.execute(query)
    return list(result.scalars().all())


async def cancel_user_booking(
    session: AsyncSession,
    booking_id: int,
    user_id: int,
    min_hours_before: int = 2
) -> Tuple[bool, str, Optional[Booking]]:
    """
    لغو نوبت توسط کاربر.
    قانون بیزینس: فقط تا min_hours_before ساعت قبل از موعد امکان لغو وجود دارد.
    خروجی: (موفقیت, پیام خطا یا توضیح, آبجکت رزرو)
    """
    query = (
        select(Booking)
        .options(
            selectinload(Booking.service),
            selectinload(Booking.user)
        )
        .where(
            Booking.id == booking_id,
            Booking.user_id == user_id
        )
    )
    result = await session.execute(query)
    booking = result.scalar_one_or_none()

    if not booking:
        return False, "نوبت مورد نظر یافت نشد.", None

    if booking.status not in [BookingStatus.PENDING, BookingStatus.CONFIRMED]:
        return False, "این نوبت قبلاً لغو یا تعیین وضعیت شده است.", None

    # بررسی قانون ۲ ساعت قبل از موعد نوبت
    booking_datetime = datetime.combine(booking.booking_date, booking.start_time)
    now = datetime.now()

    if booking_datetime <= now:
        return False, "زمان این نوبت گذشته است و امکان لغو وجود ندارد.", None

    time_remaining = booking_datetime - now
    if time_remaining < timedelta(hours=min_hours_before):
        return False, f"لغو نوبت فقط تا {min_hours_before} ساعت قبل از زمان تعیین‌شده امکان‌پذیر است.", None

    # اعمال تغییر وضعیت به CANCELED
    booking.status = BookingStatus.CANCELLED
    await session.commit()
    await session.refresh(booking)

    return True, "نوبت با موفقیت لغو شد.", booking


async def get_today_bookings(session: AsyncSession) -> List[Booking]:
    """دریافت تمام نوبت‌های امروز (تأییدشده و در انتظار) به ترتیب ساعت"""
    today = date.today()
    query = (
        select(Booking)
        .options(
            selectinload(Booking.user),
            selectinload(Booking.service)
        )
        .where(
            Booking.booking_date == today,
            Booking.status.in_([BookingStatus.CONFIRMED, BookingStatus.PENDING])
        )
        .order_by(Booking.start_time.asc())
    )
    result = await session.execute(query)
    return list(result.scalars().all())


async def get_pending_bookings(session: AsyncSession) -> List[Booking]:
    """دریافت تمام رزروهای در انتظار تأیید که موعدشان نگذشته است"""
    today = date.today()
    query = (
        select(Booking)
        .options(
            selectinload(Booking.user),
            selectinload(Booking.service)
        )
        .where(
            Booking.status == BookingStatus.PENDING,
            Booking.booking_date >= today
        )
        .order_by(Booking.booking_date.asc(), Booking.start_time.asc())
    )
    result = await session.execute(query)
    return list(result.scalars().all())



async def get_business_profile(session: AsyncSession) -> Optional[BusinessProfile]:
    """دریافت اطلاعات پروفایل سالن"""
    result = await session.execute(select(BusinessProfile).limit(1))
    return result.scalar_one_or_none()



async def update_booking_completion_status(
    session: AsyncSession,
    booking_id: int,
    new_status: BookingStatus
) -> Optional[Booking]:
    """تغییر وضعیت نوبت به انجام شده یا عدم حضور"""
    booking = await session.get(Booking, booking_id)
    if not booking:
        return None
    
    booking.status = new_status
    await session.commit()
    await session.refresh(booking)
    return booking
