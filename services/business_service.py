from typing import Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from database.models import BusinessProfile


async def get_business_profile(session: AsyncSession) -> Optional[BusinessProfile]:
    """دریافت پروفایل سالن (تک‌آرایشگر)"""
    stmt = select(BusinessProfile).limit(1)
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def save_or_update_profile(
    session: AsyncSession,
    name: str,
    phone: str,
    address: str
) -> BusinessProfile:
    """ثبت یا به‌روزرسانی مشخصات سالن"""
    profile = await get_business_profile(session)

    if profile:
        profile.name = name
        profile.phone = phone
        profile.address = address
    else:
        profile = BusinessProfile(
            name=name,
            phone=phone,
            address=address
        )
        session.add(profile)

    await session.commit()
    await session.refresh(profile)
    return profile