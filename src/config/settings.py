"""
Application Settings Module
Configuración centralizada de la aplicación usando Pydantic.
"""

import os
from pathlib import Path
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """
    Configuración de la aplicación usando pydantic-settings.
    Las variables se cargan desde .env file o variables de entorno.
    """

    # ==================== LLM Configuration ====================
    llm_model: str = "gemini-3.1-flash-lite"
    google_api_key: str = ""
    llm_temperature: float = 0.3  # Lower = más determinista
    llm_max_tokens: int = 2048

    # ==================== Database Configuration ====================
    database_path: str = "database.sqlite"
    database_echo: bool = False
    database_pool_size: int = 5
    database_max_overflow: int = 10

    # ==================== RAG Configuration ====================
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    faiss_index_path: str = "./data/faiss_index"
    chunk_size: int = 500
    chunk_overlap: int = 50
    top_k_retrieval: int = 3

    # ==================== Application Configuration ====================
    app_name: str = "Agente Predictor de Partidos"
    app_version: str = "1.0.0"
    debug: bool = False
    log_level: str = "INFO"
    project_root: Path = Path(__file__).parent.parent.parent

    # ==================== Frontend Configuration ====================
    streamlit_port: int = 8501
    chainlit_port: int = 8000

    # ==================== Memory Configuration ====================
    memory_type: str = "conversation_buffer"  # conversation_buffer or conversation_summary
    max_memory_messages: int = 10

    # ==================== Agent Configuration ====================
    agent_timeout: int = 30  # seconds
    agent_max_retries: int = 2
    
    class Config:
        env_file = ".env"
        case_sensitive = False
        extra = "allow"

    @property
    def database_url(self) -> str:
        """Construir URL de conexión a SQLite."""
        db_path = Path(self.database_path)
        if not db_path.is_absolute():
            db_path = self.project_root / db_path
        return f"sqlite:///{db_path.as_posix()}"

    @property
    def is_production(self) -> bool:
        """Determinar si la aplicación corre en producción."""
        return not self.debug


@lru_cache()
def get_settings() -> Settings:
    """
    Obtener instancia singleton de Settings.
    Usa caché para evitar múltiples cargas del archivo .env
    """
    return Settings()
