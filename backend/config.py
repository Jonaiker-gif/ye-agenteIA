import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    database_url: str
    supabase_url: str
    supabase_key: str
    google_api_key: str
    model: str
    embedding_model: str
    daily_limit: int

    @classmethod
    def load(cls):
        names = ("DATABASE_URL", "SUPABASE_URL", "SUPABASE_PUBLISHABLE_KEY", "GOOGLE_API_KEY")
        missing = [name for name in names if not os.getenv(name)]
        if missing:
            raise RuntimeError("Faltan variables: " + ", ".join(missing))
        return cls(
            *(os.environ[name] for name in names),
            model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
            embedding_model=os.getenv("EMBEDDING_MODEL", "gemini-embedding-001"),
            daily_limit=int(os.getenv("DAILY_MESSAGE_LIMIT", "40")),
        )
