from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    BOT_TOKEN: str

    # Database
    DB_URL: str
    DB_POOL_SIZE: int
    DB_POOL_RECYCLE: int
    DB_POOL_TIMEOUT: int
    DB_PRE_PING: bool

    # Basic admins
    ADMIN_IDS: list[int]

    # Manual payments: payment method value -> account details shown to the user
    # (e.g. wallet address / email / card). Methods are enabled only if listed here.
    # Example (JSON in .env):
    #   PAYMENT_DETAILS={"usdt": "USDT TRC20: TJ...xyz", "skrill": "Skrill: pay@me.com"}
    PAYMENT_DETAILS: dict[str, str] = {}

    # Private channel
    CHANNEL_ID: int
    INVITE_EXPIRE_SECONDS: int = 3 * 24 * 3600

    # Workers
    REMIND_DAYS_BEFORE: int = 3
    STALE_PAYMENT_TTL_HOURS: int = 48

    model_config = SettingsConfigDict(env_file=".env")


settings = Settings()  # type: ignore