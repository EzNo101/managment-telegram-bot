import logging

from aiogram import Bot, F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

from src.bot.keyboards.inline import (
    admin_review_keyboard,
    method_keyboard,
    plans_keyboard,
)
from src.bot.keyboards.reply import main_keyboard
from src.core.config import settings
from src.core.enums import PaymentMethod
from src.core.exceptions import PaymentNotFound
from src.services.invite_link import InviteLinkService
from src.services.payment import PaymentService
from src.services.plan import PlanService
from src.services.subscription import SubscriptionService
from src.services.user import UserService

logger = logging.getLogger(__name__)

_METHOD_LABELS = {
    PaymentMethod.USDT: "USDT (TRC20)",
    PaymentMethod.SKRILL: "Skrill / Neteller",
    PaymentMethod.CARD: "Card / Bank",
}


class PaymentStates(StatesGroup):
    awaiting_screenshot = State()


def register_handlers(
    router: Router,
    bot: Bot,
    user_service: UserService,
    plan_service: PlanService,
    payment_service: PaymentService,
    subscription_service: SubscriptionService,
    invite_link_service: InviteLinkService,
) -> None:
    async def notify_admins(payment_id: int) -> None:
        payment = await payment_service.get_by_id(payment_id)
        user = await user_service.get_by_id(payment.user_id)
        plan = await plan_service.get_by_id(payment.plan_id)
        if payment.screenshot_file_id is None:
            return

        caption = (
            f"🧾 <b>New payment for review</b>\n"
            f"👤 @{user.username or '-'} (tg={user.telegram_id})\n"
            f"💰 <b>${payment.amount_usd / 100:.2f}</b> · "
            f"{_METHOD_LABELS.get(PaymentMethod(payment.method), payment.method)}\n"
            f"📅 {plan.duration_days} days"
        )
        admins = set(settings.ADMIN_IDS) | await user_service.get_admin_tg_ids()
        for admin_id in admins:
            try:
                await bot.send_photo(
                    admin_id,
                    payment.screenshot_file_id,
                    caption=caption,
                    parse_mode="HTML",
                    reply_markup=admin_review_keyboard(payment.id),
                )
            except Exception as exc:
                logger.warning("notify_admins: failed to send to %s: %s", admin_id, exc)
                continue

    @router.message(Command("start"))
    async def cmd_start(message: Message) -> None:
        user = message.from_user
        if user is None:
            await message.answer("User not found.")
            return
        await user_service.get_or_create(
            user.id,
            user.username,
        )
        await message.answer(
            "👋 Hi,\nDo you Need VIP Membership?", reply_markup=main_keyboard()
        )

    @router.message(Command("invite"))
    async def cmd_invite(message: Message) -> None:
        user = message.from_user
        if user is None:
            return
        db_user = await user_service.get_or_create(user.id, user.username)
        sub = await subscription_service.get_active_by_user(db_user.id)
        if sub is None:
            await message.answer("You have no active subscription.")
            return
        link = await invite_link_service.get_active_by_user(db_user.id)
        if link is None:
            link = await invite_link_service.grant(db_user.id, user.id, sub.id)
        await message.answer(f"🔑 Your access to the VIP channel:\n{link.url}")

    async def show_plans(message: Message) -> None:
        plans = await plan_service.get_all()
        await message.answer("Choose a plan:", reply_markup=plans_keyboard(plans))

    @router.message(Command("plans"))
    async def cmd_plans(message: Message) -> None:
        await show_plans(message)

    @router.message(F.text == "🛒 Plans")
    async def btn_plans(message: Message) -> None:
        await show_plans(message)

    @router.message(F.text == "📋 My subscription")
    async def btn_subscription(message: Message) -> None:
        user = message.from_user
        if user is None:
            return
        db_user = await user_service.get_or_create(user.id, user.username)
        sub = await subscription_service.get_active_by_user(db_user.id)
        if sub is None:
            await message.answer("You have no active subscription.")
        else:
            await message.answer(
                f"✅ Your subscription is active until {sub.end_date:%Y-%m-%d %H:%M} UTC"
            )

    @router.message(F.text == "❓ Help")
    async def btn_help(message: Message) -> None:
        await message.answer(
            "Buying a subscription gives you access to the VIP channel with exclusive content."
        )

    @router.callback_query(F.data.startswith("plan:"))
    async def cb_plan(callback: CallbackQuery) -> None:
        await callback.answer()
        data = callback.data
        if data is None:
            return
        message = callback.message
        if message is None:
            return
        plan_id = int(data.split(":")[1])

        enabled = [
            method
            for method in PaymentMethod
            if settings.PAYMENT_DETAILS.get(method.value)
        ]
        if not enabled:
            await message.answer("No payment methods are configured. Contact the admin.")
            return

        plan = await plan_service.get_by_id(plan_id)
        await message.answer(
            f"Plan: {plan.duration_days} days · ${plan.price_usd / 100:.2f}\n"
            "Choose payment method:",
            reply_markup=method_keyboard(plan_id, enabled),
        )

    @router.callback_query(F.data.startswith("pay:"))
    async def cb_pay(callback: CallbackQuery, state: FSMContext) -> None:
        await callback.answer()
        data = callback.data
        if data is None:
            return
        message = callback.message
        if message is None:
            return
        _, plan_id, method_value = data.split(":")
        method = PaymentMethod(method_value)
        details = settings.PAYMENT_DETAILS.get(method.value)
        if not details:
            await message.answer("This payment method is not available.")
            return

        plan = await plan_service.get_by_id(int(plan_id))
        db_user = await user_service.get_or_create(
            callback.from_user.id,
            callback.from_user.username,
        )

        payment = await payment_service.create(db_user.id, int(plan_id), method)

        await state.set_state(PaymentStates.awaiting_screenshot)
        await state.update_data(payment_id=payment.id)

        await message.answer(
            f"💵 Send <b>${plan.price_usd / 100:.2f}</b> for "
            f"<b>{plan.duration_days} days</b> to:\n\n"
            f"<code>{details}</code>\n\n"
            "📸 After the transfer, send the payment screenshot here. "
            "An admin will confirm it within a few minutes.",
            parse_mode="HTML",
        )

    @router.message(PaymentStates.awaiting_screenshot, F.photo)
    async def got_screenshot(
        message: Message,
        state: FSMContext,
    ) -> None:
        data = await state.get_data()
        payment_id = data.get("payment_id")
        if message.photo is None or payment_id is None:
            return
        file_id = message.photo[-1].file_id

        try:
            await payment_service.submit_screenshot(payment_id, file_id)
        except PaymentNotFound:
            await state.clear()
            await message.answer("This payment is no longer valid. Choose a plan again.")
            return

        await state.clear()
        await message.answer(
            "📤 Screenshot received! An admin will review it shortly. "
            "You'll get your invite link once it's approved."
        )

        await notify_admins(int(payment_id))

    @router.message(PaymentStates.awaiting_screenshot)
    async def not_a_photo(message: Message) -> None:
        await message.answer("Please send a photo (screenshot of the transfer).")