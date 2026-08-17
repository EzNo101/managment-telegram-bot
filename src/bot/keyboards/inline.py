from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from src.core.enums import PaymentMethod
from src.infra.db.models.plan import Plan


def plans_keyboard(plans: list[Plan]) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()

    for plan in plans:
        kb.button(
            text=f"{plan.duration_days} - {plan.price_usd / 100:.2f}$",
            callback_data=f"plan:{plan.id}",
        )
    kb.adjust(1)

    return kb.as_markup()


def method_keyboard(plan_id: int, methods: list[PaymentMethod]) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()

    for method in methods:
        kb.button(
            text=_METHOD_LABELS.get(method, method.value),
            callback_data=f"pay:{plan_id}:{method.value}",
        )
    kb.adjust(1)

    return kb.as_markup()


def admin_review_keyboard(payment_id: int) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(
        text="✅ Approve",
        callback_data=f"approve:{payment_id}",
    )
    kb.button(
        text="❌ Reject",
        callback_data=f"reject:{payment_id}",
    )
    kb.adjust(2)

    return kb.as_markup()


_METHOD_LABELS = {
    PaymentMethod.USDT: "💵 USDT (TRC20)",
    PaymentMethod.SKRILL: "💸 Skrill · Neteller",
    PaymentMethod.CARD: "💳 Card / Bank",
}