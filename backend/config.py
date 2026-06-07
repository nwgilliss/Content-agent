from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    anthropic_api_key: str = Field(..., alias="ANTHROPIC_API_KEY")
    robinhood_username: str = Field(..., alias="ROBINHOOD_USERNAME")
    robinhood_password: str = Field(..., alias="ROBINHOOD_PASSWORD")
    robinhood_mfa_code: str = Field("", alias="ROBINHOOD_MFA_CODE")

    paper_trading: bool = Field(True, alias="PAPER_TRADING")
    max_position_size_pct: float = Field(5.0, alias="MAX_POSITION_SIZE_PCT")
    max_daily_loss_pct: float = Field(2.0, alias="MAX_DAILY_LOSS_PCT")

    host: str = Field("0.0.0.0", alias="HOST")
    port: int = Field(8000, alias="PORT")


settings = Settings()
