from enum import StrEnum


class PaymentMethod(StrEnum):
    USDT = "usdt"
    SKRILL = "skrill"
    CARD = "card"


class PaymentStatus(StrEnum):
    PENDING = "pending"
    REVIEW = "review"
    PAID = "paid"
    REJECTED = "rejected"
    REFUNDED = "refunded"
    FAILED = "failed"
    EXPIRED = "expired"


class SubscriptionStatus(StrEnum):
    ACTIVE = "active"
    EXPIRED = "expired"