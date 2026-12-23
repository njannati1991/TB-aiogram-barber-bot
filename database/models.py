import enum
from datetime import date, datetime, time
from typing import List, Optional

from sqlalchemy import (
    BigInteger,
    Boolean,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    String,
    Time,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, TimestampMixin


class BookingStatus(str, enum.Enum):
    PENDING = "pending"  # در انتظار تأیید ادمین
    CONFIRMED = "confirmed"  # تأیید شده
    REJECTED = "rejected"  # رد شده توسط ادمین
    CANCELLED = "cancelled"  # لغو شده توسط مشتری
    COMPLETED = "completed"  # مشتری آمد و کار انجام شد
    NO_SHOW = "no_show"  # مشتری نیامد


class User(Base, TimestampMixin):
    __tablename__ = "users"

    telegram_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    full_name: Mapped[str] = mapped_column(String(128))
    phone_number: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False)

    bookings: Mapped[List["Booking"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class BusinessProfile(Base, TimestampMixin):
    """اطلاعات سالن آرایشگاه"""

    __tablename__ = "business_profile"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(128), default="سالن آرایشگاه")
    address: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    phone: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)


class Service(Base, TimestampMixin):
    """سرویس‌ها: مثل اصلاح مو، ریش و..."""

    __tablename__ = "services"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(128))
    duration_minutes: Mapped[int] = mapped_column(
        Integer, default=30
    )  # مدت زمان به دقیقه
    price: Mapped[int] = mapped_column(BigInteger, default=0)  # قیمت به تومان
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    bookings: Mapped[List["Booking"]] = relationship(back_populates="service")


class WorkingHours(Base):
    """ساعات کاری هفتگی: ۰=شنبه تا ۶=جمعه"""

    __tablename__ = "working_hours"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    day_of_week: Mapped[int] = mapped_column(
        Integer
    )  # 0: شنبه, 1: یکشنبه, ..., 6: جمعه
    start_time: Mapped[time] = mapped_column(Time)  # مثلا 10:00:00
    end_time: Mapped[time] = mapped_column(Time)  # مثلا 21:00:00
    is_day_off: Mapped[bool] = mapped_column(Boolean, default=False)  # روز تعطیل


class Booking(Base, TimestampMixin):
    """رزروها"""

    __tablename__ = "bookings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.telegram_id", ondelete="CASCADE")
    )
    service_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("services.id", ondelete="RESTRICT")
    )

    booking_date: Mapped[date] = mapped_column(Date)  # تاریخ نوبت
    start_time: Mapped[time] = mapped_column(Time)  # ساعت شروع
    end_time: Mapped[time] = mapped_column(Time)  # ساعت پایان (محاسبه شده)

    status: Mapped[BookingStatus] = mapped_column(
        Enum(BookingStatus), default=BookingStatus.PENDING
    )

    # فلگ برای اینکه چک کنیم یادآوری ارسال شده یا نه
    reminder_sent: Mapped[bool] = mapped_column(Boolean, default=False)

    # روابط ORM
    user: Mapped["User"] = relationship(back_populates="bookings")
    service: Mapped["Service"] = relationship(back_populates="bookings")
