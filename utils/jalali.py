# utils/jalali.py
from datetime import date
import jdatetime

PERSIAN_WEEKDAYS = [
    "شنبه",
    "یکشنبه",
    "دوشنبه",
    "سه‌شنبه",
    "چهارشنبه",
    "پنج‌شنبه",
    "جمعه",
]

PERSIAN_MONTHS = [
    "فروردین",
    "اردیبهشت",
    "خرداد",
    "تیر",
    "مرداد",
    "شهریور",
    "مهر",
    "آبان",
    "آذر",
    "دی",
    "بهمن",
    "اسفند",
]


def gregorian_to_jalali(g_date: date) -> jdatetime.date:
    """تبدیل تاریخ میلادی به جلالی"""
    return jdatetime.date.fromgregorian(date=g_date)


def format_jalali_date(g_date: date) -> str:
    """فرمت‌دهی تاریخ برای نمایش در دکمه‌ها و پیام‌ها: شنبه ۵ دی"""
    j_date = gregorian_to_jalali(g_date)
    weekday_name = PERSIAN_WEEKDAYS[j_date.weekday()]
    month_name = PERSIAN_MONTHS[j_date.month - 1]
    return f"{weekday_name} {j_date.day} {month_name}"


def get_weekday_index(g_date: date) -> int:
    """
    برگرداندن ایندکس روز هفته منطبق با مدل WorkingHours:
    0: شنبه, 1: یکشنبه, ..., 6: جمعه
    """
    j_date = gregorian_to_jalali(g_date)
    return j_date.weekday()
