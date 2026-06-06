"""
Database Connection Module
Gestiona la conexión a SQLite de forma segura y eficiente.
"""

import logging
from contextlib import contextmanager
from sqlalchemy import create_engine, inspect, event, text
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool
from functools import lru_cache
from typing import Generator, Optional, List, Dict, Any

from src.config.settings import get_settings


logger = logging.getLogger(__name__)


class DatabaseManager:
    """
    Gestor centralizado de conexiones a base de datos.
    Implementa connection pooling, context managers y manejo de errores.
    """

    def __init__(self, database_url: str, echo: bool = False):
        """
        Inicializar el gestor de base de datos.
        
        Args:
            database_url: URL de conexión SQLite
            echo: Mostrar SQL en logs
        """
        self.database_url = database_url
        self.echo = echo
        self._engine = None
        self._session_factory = None
        self._initialize()

    def _initialize(self) -> None:
        """Inicializar engine y session factory."""
        try:
            # Para SQLite local, usar StaticPool para mejor rendimiento
            if "sqlite" in self.database_url:
                self._engine = create_engine(
                    self.database_url,
                    echo=self.echo,
                    connect_args={"check_same_thread": False},
                    poolclass=StaticPool,
                )
            else:
                self._engine = create_engine(
                    self.database_url,
                    echo=self.echo,
                    pool_size=5,
                    max_overflow=10,
                    pool_pre_ping=True,
                )

            # Registrar event listeners
            self._register_listeners()

            # Crear session factory
            self._session_factory = sessionmaker(
                bind=self._engine,
                expire_on_commit=False
            )

            logger.info(f"✓ Database connection initialized: {self.database_url}")

        except Exception as e:
            logger.error(f"✗ Database initialization failed: {str(e)}")
            raise

    def _register_listeners(self) -> None:
        """Registrar event listeners para mejorar rendimiento."""
        # Habilitar foreign keys en SQLite
        if "sqlite" in self.database_url:
            @event.listens_for(self._engine, "connect")
            def set_sqlite_pragma(dbapi_conn, connection_record):
                cursor = dbapi_conn.cursor()
                cursor.execute("PRAGMA foreign_keys=ON")
                cursor.close()

    @contextmanager
    def get_session(self) -> Generator[Session, None, None]:
        """
        Context manager para obtener una sesión de la base de datos.
        
        Yields:
            Session: Sesión de SQLAlchemy
            
        Example:
            with db_manager.get_session() as session:
                result = session.query(Match).filter(...).all()
        """
        if self._session_factory is None:
            raise RuntimeError("Database not initialized")

        session = self._session_factory()
        try:
            yield session
            session.commit()
        except Exception as e:
            session.rollback()
            logger.error(f"Database error: {str(e)}")
            raise
        finally:
            session.close()

    def execute_query(self, query: str, params: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """
        Ejecutar query SQL de forma segura con parámetros.
        
        Args:
            query: Query SQL con placeholders (:param_name)
            params: Diccionario con parámetros
            
        Returns:
            Lista de diccionarios con resultados
        """
        try:
            with self.get_session() as session:
                result = session.execute(
                    text(query),
                    params or {}
                )
                rows = result.fetchall()
                return [dict(row._mapping) for row in rows]
        except Exception as e:
            logger.error(f"Query execution error: {str(e)}")
            raise

    def get_tables(self) -> List[str]:
        """Obtener lista de tablas en la base de datos."""
        try:
            inspector = inspect(self._engine)
            return inspector.get_table_names()
        except Exception as e:
            logger.error(f"Error getting tables: {str(e)}")
            return []

    def get_table_columns(self, table_name: str) -> List[str]:
        """Obtener columnas de una tabla."""
        try:
            inspector = inspect(self._engine)
            columns = inspector.get_columns(table_name)
            return [col["name"] for col in columns]
        except Exception as e:
            logger.error(f"Error getting columns for {table_name}: {str(e)}")
            return []

    def get_table_info(self) -> Dict[str, List[str]]:
        """Obtener información de todas las tablas y sus columnas."""
        tables_info = {}
        for table in self.get_tables():
            tables_info[table] = self.get_table_columns(table)
        return tables_info

    def health_check(self) -> bool:
        """Verificar que la conexión a la base de datos funciona correctamente."""
        try:
            with self.get_session() as session:
                session.execute(text("SELECT 1"))
            logger.info("✓ Database health check passed")
            return True
        except Exception as e:
            logger.error(f"✗ Database health check failed: {str(e)}")
            return False


@lru_cache()
def get_db_manager() -> DatabaseManager:
    """
    Obtener instancia singleton del gestor de base de datos.
    Usa caché para evitar múltiples inicializaciones.
    """
    settings = get_settings()
    return DatabaseManager(
        database_url=settings.database_url,
        echo=settings.database_echo
    )
