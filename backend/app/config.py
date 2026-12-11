from pathlib import Path

from pydantic_settings import BaseSettings

BACKEND_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BACKEND_DIR.parent


class Settings(BaseSettings):
    app_name: str = "CloudTrim"
    database_path: Path = BACKEND_DIR / "data" / "app.db"
    pricing_path: Path = PROJECT_ROOT / "data" / "pricing.json"
    dataset_path: Path = PROJECT_ROOT / "data" / "cloud_usage_dataset.csv"
    models_dir: Path = BACKEND_DIR / "app" / "ml" / "artifacts"
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen2.5:7b"

    model_config = {"env_file": ".env", "extra": "ignore"}

    @property
    def database_url(self) -> str:
        return f"sqlite:///{self.database_path.as_posix()}"


settings = Settings()
