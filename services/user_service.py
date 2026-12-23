from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from database.models import User
from local_settings import ADMIN_ID


async def get_or_create_user(
    session: AsyncSession,
    telegram_id: int,
    full_name: str
) -> User:
    """دریافت کاربر یا ساخت کاربر جدید در صورت عدم وجود"""
    stmt = select(User).where(User.telegram_id == telegram_id)
    result = await session.execute(stmt)
    user = result.scalar_one_or_none()

    if not user:
        is_admin = (telegram_id == ADMIN_ID)
        user = User(
            telegram_id=telegram_id,
            full_name=full_name,
            is_admin=is_admin
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)

    return user