from typing import Sequence, Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from database.models import Service


async def create_service(
    session: AsyncSession,
    *,
    title: str,
    duration_minutes: int,
    price: int,
) -> Service:
    service = Service(
        title=title,
        duration_minutes=duration_minutes,
        price=price,
        is_active=True,
    )
    session.add(service)
    await session.commit()
    await session.refresh(service)
    return service


async def get_all_services(session: AsyncSession) -> Sequence[Service]:
    """دریافت تمام سرویس‌های فعال"""
    stmt = select(Service).where(Service.is_active.is_(True)).order_by(Service.id)
    result = await session.execute(stmt)
    return result.scalars().all()


async def get_service_by_id(session: AsyncSession, service_id: int) -> Optional[Service]:
    """دریافت یک سرویس با آیدی"""
    stmt = select(Service).where(Service.id == service_id)
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def update_service_price(session: AsyncSession, service_id: int, new_price: int) -> bool:
    """به‌روزرسانی قیمت سرویس"""
    service = await get_service_by_id(session, service_id)
    if not service:
        return False
    service.price = new_price
    await session.commit()
    return True
