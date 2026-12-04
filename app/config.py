"""应用配置：所有配置与密钥只从环境变量读取。"""
import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    """运行配置。

    DATABASE_URL 默认使用本地 SQLite，可离线独立复跑；
    生产可切换到 PostgreSQL 16（连接串同样只从环境变量读取）。
    """

    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./mini_resources.db")
    max_submit_per_day: int = int(os.getenv("MINI_MAX_SUBMIT_PER_DAY", "5"))
    title_similarity_threshold: float = float(os.getenv("MINI_TITLE_SIMILARITY_THRESHOLD", "0.9"))
    similarity_window_days: int = int(os.getenv("MINI_SIMILARITY_WINDOW_DAYS", "30"))
    max_images: int = int(os.getenv("MINI_MAX_IMAGES", "6"))
    max_industry_tags: int = int(os.getenv("MINI_MAX_INDUSTRY_TAGS", "5"))
    title_min_len: int = int(os.getenv("MINI_TITLE_MIN_LEN", "5"))
    title_max_len: int = int(os.getenv("MINI_TITLE_MAX_LEN", "30"))
    description_min_len: int = int(os.getenv("MINI_DESCRIPTION_MIN_LEN", "20"))
    description_max_len: int = int(os.getenv("MINI_DESCRIPTION_MAX_LEN", "1000"))


settings = Settings()
