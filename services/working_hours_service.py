from datetime import time
from typing import Optional, Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database.models import WorkingHours

WEEKDAYS = {
    0: "شنبه",
    1: "یکشنبه",
    2: "دوشنبه",
    3: "سه‌شنبه",
    4: "چهارشنبه",
    5: "پنجشنبه",
    6: "جمعه",
}


async def get_all_working_hours(session: AsyncSession) -> Sequence[WorkingHours]:
    """دریافت تمام ساعات کاری تنظیم شده به ترتیب روزهای هفته."""
    query = select(WorkingHours).order_by(WorkingHours.day_of_week)
    result = await session.execute(query)
    return result.scalars().all()


async def get_working_hours_by_day(
    session: AsyncSession, day_of_week: int
) -> Optional[WorkingHours]:
    """دریافت ساعت کاری یک روز مشخص."""
    query = select(WorkingHours).where(WorkingHours.day_of_week == day_of_week)
    result = await session.execute(query)
    return result.scalar_one_or_none()


async def set_working_hours(
    session: AsyncSession,
    day_of_week: int,
    start_time: time,
    end_time: time,
) -> WorkingHours:
    """تنظیم یا آپدیت ساعت کاری یک روز و فعال‌سازی آن."""
    item = await get_working_hours_by_day(session, day_of_week)
    if not item:
        item = WorkingHours(
            day_of_week=day_of_week,
            start_time=start_time,
            end_time=end_time,
            is_day_off=False,
        )
        session.add(item)
    else:
        item.start_time = start_time
        item.end_time = end_time
        item.is_day_off = False

    await session.commit()
    await session.refresh(item)
    return item


async def toggle_day_off(
    session: AsyncSession, day_of_week: int
) -> tuple[WorkingHours, bool]:
    """تغییر وضعیت روز بین تعطیل و کاری."""
    item = await get_working_hours_by_day(session, day_of_week)
    if not item:
        # اگر قبلا تایمی ست نشده بود، با تایم پیش‌فرض ایجاد و تعطیلش می‌کنیم
        item = WorkingHours(
            day_of_week=day_of_week,
            start_time=time(10, 0),
            end_time=time(22, 0),
            is_day_off=True,
        )
        session.add(item)
    else:
        item.is_day_off = not item.is_day_off

    await session.commit()
    await session.refresh(item)
    return item, item.is_day_off


async def apply_to_all_days(
    session: AsyncSession, start_time: time, end_time: time
) -> None:
    """تنظیم یک بازه ساعت کاری برای تمام روزهای هفته (شنبه تا جمعه)."""
    for day in range(7):
        item = await get_working_hours_by_day(session, day)
        if not item:
            item = WorkingHours(
                day_of_week=day,
                start_time=start_time,
                end_time=end_time,
                is_day_off=False,
            )
            session.add(item)
        else:
            item.start_time = start_time
            item.end_time = end_time
            item.is_day_off = False
    await session.commit()
