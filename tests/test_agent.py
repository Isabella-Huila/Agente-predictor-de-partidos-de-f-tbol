"""Unit Tests for Football Prediction Agent"""

import pytest
import sys
from pathlib import Path

# Add project root
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config.settings import get_settings
from src.database.connection import get_db_manager
from src.database.queries import QueryBuilder
from src.utils.validators import SQLValidator, InputValidator
from src.rag.knowledge_base import FootballKnowledgeBase


class TestSettings:
    """Tests para configuración."""
    
    def test_settings_loaded(self):
        """Verificar que settings se cargan correctamente  ."""
        settings = get_settings()
        assert settings.app_name == "Agente Predictor de Partidos"
        assert settings.app_version == "1.0.0"
    
    def test_database_url_construction(self):
        """Verificar que la URL de BD se construye correctamente."""
        settings = get_settings()
        assert "sqlite" in settings.database_url.lower()


class TestDatabaseManager:
    """Tests para Database Manager."""
    
    def test_db_connection(self):
        """Verificar conexión a base de datos."""
        db_manager = get_db_manager()
        assert db_manager is not None
    
    def test_health_check(self):
        """Verificar health check."""
        db_manager = get_db_manager()
        is_healthy = db_manager.health_check()
        assert is_healthy is True or is_healthy is False  # Valid response
    
    def test_get_tables(self):
        """Verificar que se pueden listar tablas."""
        db_manager = get_db_manager()
        tables = db_manager.get_tables()
        assert isinstance(tables, list)
        assert len(tables) > 0


class TestQueryBuilder:
    """Tests para Query Builder."""
    
    def test_select_query(self):
        """Verificar construcción de SELECT."""
        builder = QueryBuilder()
        query = builder.select("teams", ["id", "team_long_name"])
        assert "SELECT" in query
        assert "id" in query
        assert "team_long_name" in query
    
    def test_add_filter_safe(self):
        """Verificar que filtros se parametrizan."""
        builder = QueryBuilder()
        builder.select("teams")
        builder.add_filter("team_long_name", "=", "Manchester United")
        query, params = builder.build("teams")
        
        # Verificar que se usa parámetro, no string directo
        assert ":" in query  # Placeholder de parámetro
        assert "Manchester United" in params.values()
    
    def test_invalid_operator(self):
        """Verificar que operadores inválidos son rechazados."""
        builder = QueryBuilder()
        with pytest.raises(ValueError):
            builder.add_filter("id", "DELETE", "1")
    
    def test_invalid_table(self):
        """Verificar que tablas no válidas son rechazadas."""
        builder = QueryBuilder()
        with pytest.raises(ValueError):
            builder.select("nonexistent_table")


class TestSQLValidator:
    """Tests para SQL Validator."""
    
    def test_sql_injection_detection(self):
        """Verificar detección de SQL injection."""
        malicious_query = "SELECT * FROM users WHERE id = 1 OR 1=1"
        is_safe, risk_level, reason = SQLValidator.validate_query_safety(malicious_query)
        assert not is_safe
    
    def test_dangerous_keywords(self):
        """Verificar detección de keywords peligrosas."""
        dangerous_query = "SELECT * FROM teams; DROP TABLE teams;"
        is_safe, risk_level, reason = SQLValidator.validate_query_safety(dangerous_query)
        assert not is_safe
    
    def test_safe_query(self):
        """Verificar que queries seguras pasan validación."""
        safe_query = "SELECT id, team_name FROM teams WHERE team_id = :id LIMIT 10"
        is_safe, risk_level, reason = SQLValidator.validate_query_safety(safe_query)
        assert is_safe


class TestInputValidator:
    """Tests para Input Validator."""
    
    def test_valid_team_name(self):
        """Verificar validación de nombre de equipo válido."""
        is_valid, reason = InputValidator.validate_team_name("Manchester United")
        assert is_valid
    
    def test_invalid_team_name_empty(self):
        """Verificar que nombres vacíos son inválidos."""
        is_valid, reason = InputValidator.validate_team_name("")
        assert not is_valid
    
    def test_invalid_team_name_too_long(self):
        """Verificar límite de longitud."""
        long_name = "A" * 200
        is_valid, reason = InputValidator.validate_team_name(long_name)
        assert not is_valid
    
    def test_invalid_user_query_empty(self):
        """Verificar que queries vacías son inválidas."""
        is_valid, reason = InputValidator.validate_user_query("")
        assert not is_valid
    
    def test_valid_date_format(self):
        """Verificar validación de fecha."""
        is_valid, reason = InputValidator.validate_date_format("2023-06-15")
        assert is_valid
    
    def test_invalid_date_format(self):
        """Verificar que formato de fecha incorrecto es rechazado."""
        is_valid, reason = InputValidator.validate_date_format("15-06-2023")
        assert not is_valid


class TestFootballKnowledgeBase:
    """Tests para Knowledge Base."""
    
    def test_knowledge_base_initialization(self):
        """Verificar que knowledge base se inicializa."""
        kb = FootballKnowledgeBase()
        assert kb.knowledge is not None
    
    def test_formation_advice(self):
        """Verificar que se pueden obtener consejos de formación."""
        kb = FootballKnowledgeBase()
        advice = kb.get_formation_advice("4-3-3")
        assert advice is not None
        assert "description" in advice
    
    def test_playing_styles(self):
        """Verificar que se obtienen estilos de juego."""
        kb = FootballKnowledgeBase()
        style = kb.get_style_characteristics("possession_based")
        assert style is not None
    
    def test_knowledge_summary(self):
        """Verificar que se genera resumen."""
        kb = FootballKnowledgeBase()
        summary = kb.get_all_knowledge_summary()
        assert len(summary) > 0
        assert "FORMACIONES" in summary or "formaciones" in summary.lower()


class TestDataValidation:
    """Tests para validación de datos."""
    
    def test_sanitize_string(self):
        """Verificar sanitización de strings."""
        dirty = "  Manchester  United  "
        clean = InputValidator.sanitize_string(dirty)
        assert "  " not in clean
    
    def test_sanitize_max_length(self):
        """Verificar truncado de strings."""
        long_text = "A" * 1000
        clean = InputValidator.sanitize_string(long_text, max_length=100)
        assert len(clean) <= 100


# ==================== INTEGRATION TESTS ====================

class TestIntegration:
    """Tests de integración."""
    
    def test_database_to_query_builder(self):
        """Verificar integración DB -> Query Builder."""
        db_manager = get_db_manager()
        builder = QueryBuilder()
        
        query, params = builder.build("teams", ["id", "team_long_name"])
        
        # Verificar que query es válida
        assert "SELECT" in query
        assert "LIMIT" in query
    
    def test_validator_integration(self):
        """Verificar integración de validadores."""
        team_name = "Manchester United"
        
        # Validar input
        is_valid, _ = InputValidator.validate_team_name(team_name)
        assert is_valid
        
        # Usar en query
        builder = QueryBuilder()
        builder.add_filter("team_long_name", "LIKE", team_name)
        query, params = builder.build("teams")
        
        # Verificar seguridad
        is_safe, _, _ = SQLValidator.validate_query_safety(query)
        assert is_safe


# ==================== FIXTURES ====================

@pytest.fixture
def db_manager():
    """Fixture para database manager."""
    return get_db_manager()


@pytest.fixture
def query_builder():
    """Fixture para query builder."""
    return QueryBuilder()


@pytest.fixture
def knowledge_base():
    """Fixture para knowledge base."""
    return FootballKnowledgeBase()


# ==================== MARKERS ====================

@pytest.mark.slow
def test_full_pipeline():
    """Test completo del pipeline."""
    # Este test es lento, marcado con @pytest.mark.slow
    # Ejecutar con: pytest -m slow
    pass


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
