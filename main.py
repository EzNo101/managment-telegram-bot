import asyncio
import logging

from aiogram import Bot, Dispatcher, Router
from apscheduler.schedulers.asyncio import (  # pyright: ignore[reportMissingTypeStubs]
    AsyncIOScheduler,
)

from src.bot.handlers.admin import register_admin_handlers
from src.bot.handlers.handlers import register_handlers
from src.bot.middlewares import BanMiddleware
from src.core.config import settings
from src.infra.db.session import AsyncSessionLocal
from src.services.invite_link import InviteLinkService
from src.services.payment import PaymentService
from src.services.plan import PlanService
from src.services.subscription import SubscriptionService
from src.services.user import UserService
from src.services.workers import Worker


async def main():
    bot = Bot(token=settings.BOT_TOKEN)
    dp = Dispatcher()

    user_service = UserService(AsyncSessionLocal)
    plan_service = PlanService(AsyncSessionLocal)
    subscription_service = SubscriptionService(AsyncSessionLocal)
    payment_service = PaymentService(AsyncSessionLocal, subscription_service)
    invite_link_service = InviteLinkService(bot, AsyncSessionLocal)

    router = Router()
    register_handlers(
        router,
        bot,
        user_service,
        plan_service,
        payment_service,
        subscription_service,
        invite_link_service,
    )
    register_admin_handlers(
        router,
        bot,
        user_service,
        plan_service,
        payment_service,
        invite_link_service,
    )
    dp.include_router(router)

    dp.message.outer_middleware(BanMiddleware(user_service))
    dp.callback_query.outer_middleware(BanMiddleware(user_service))

    worker = Worker(bot, AsyncSessionLocal)
    scheduler = AsyncIOScheduler()
    scheduler.add_job(worker.expire_subs, "interval", minutes=10)  #  pyright: ignore[reportUnknownMemberType]
    scheduler.add_job(worker.stale_payments, "interval", hours=1)  #  pyright: ignore[reportUnknownMemberType]
    scheduler.add_job(worker.renew_reminders, "interval", hours=1)  #  pyright: ignore[reportUnknownMemberType]
    scheduler.start()

    await dp.start_polling(bot)  # type: ignore[arg-type]


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())