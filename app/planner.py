from __future__ import annotations

MAX_OPERATIONS = 100_000


def build_plan(total: int, hours: int) -> str:
    """Calculate an average HTTP-request schedule; never starts network traffic."""
    if not 1 <= total <= MAX_OPERATIONS:
        raise ValueError(f"العدد يجب أن يكون بين 1 و{MAX_OPERATIONS}.")
    if not 1 <= hours <= 24:
        raise ValueError("المدة يجب أن تكون بين ساعة و24 ساعة.")

    seconds = hours * 60 * 60
    rate = total / seconds
    per_minute = total / (hours * 60)
    interval = seconds / total
    return (
        "خطة حسابية فقط — لم يتم إرسال أي طلبات.\\n"
        f"العمليات المطلوبة: {total:,}\\n"
        f"المدة: {hours} ساعة\\n"
        f"المتوسط: {per_minute:.1f} طلب/دقيقة\\n"
        f"المعدل المتوسط: {rate:.3f} طلب/ثانية\\n"
        f"الفاصل المتوسط: طلب واحد كل {interval:.2f} ثانية\\n"
        "تنبيه: هذه أعداد طلبات HTTP وليست جلسات متصفح أو زواراً فريدين. "
        "لا تبدأ اختباراً بهذا الحجم قبل موافقة مزود الاستضافة وخطة تصعيد ومراقبة؛ "
        "الأمر /plan لا يشغّل الحمل."
    )
