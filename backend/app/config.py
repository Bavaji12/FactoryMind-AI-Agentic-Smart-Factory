import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


class Settings:
    database_url = os.getenv("DATABASE_URL", "sqlite:///./factorymind.db")
    simulation_interval_seconds = max(0.5, float(os.getenv("SIMULATION_INTERVAL_SECONDS", "2")))
    nim_base_url = os.getenv("NVIDIA_NIM_BASE_URL", "").rstrip("/")
    nim_api_key = os.getenv("NVIDIA_NIM_API_KEY", "")
    nim_model = os.getenv("NVIDIA_NIM_MODEL", "nvidia/nemotron-4-340b-instruct")
    embedding_model = os.getenv("NVIDIA_EMBEDDING_MODEL", "nvidia/nv-embedqa-e5-v5")
    frontend_origin = os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")
    data_dir = Path(__file__).resolve().parents[1] / "data"


settings = Settings()
