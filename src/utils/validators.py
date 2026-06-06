"""
Validators Module
Validadores para SQL injection, input sanitization y type checking.
"""

import re
import logging
from typing import Any, List, Optional, Tuple
from enum import Enum

logger = logging.getLogger(__name__)


class RiskLevel(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class SQLValidator:
    DANGEROUS_KEYWORDS = {
        "DROP", "DELETE", "TRUNCATE", "INSERT", "UPDATE",
        "ALTER", "CREATE", "EXEC", "EXECUTE", "PRAGMA",
        "ATTACH", "DETACH", "REPLACE"
    }

    SQL_INJECTION_PATTERNS = [
        r"(\b(UNION|SELECT)\b).*(\b(FROM|WHERE)\b)",
        r"('|(\")|(--)|(;)|(\*)|(\)))",
        r"(\bOR\b).*(\b1\s*=\s*1\b)",
        r"(\bAND\b).*(\b1\s*=\s*1\b)",
    ]

    @classmethod
    def validate_query_safety(cls, query: str) -> Tuple[bool, RiskLevel, str]:
        query_upper = query.upper()
        for keyword in cls.DANGEROUS_KEYWORDS:
            if keyword in query_upper:
                return False, RiskLevel.CRITICAL, f"Palabra clave peligrosa detectada: {keyword}"
        for pattern in cls.SQL_INJECTION_PATTERNS:
            if re.search(pattern, query, re.IGNORECASE):
                return False, RiskLevel.HIGH, f"Patron de SQL injection detectado"
        if not ("SELECT" in query_upper or "WITH" in query_upper):
            return False, RiskLevel.HIGH, "Query no comienza con SELECT o WITH"
        return True, RiskLevel.LOW, "Query segura"

    @classmethod
    def validate_parameter_value(cls, value: Any) -> Tuple[bool, RiskLevel, str]:
        if value is None:
            return True, RiskLevel.LOW, "Valor NULL"
        value_str = str(value)
        suspicious_patterns = [
            r"('|(\")|(--)|(;))",
            r"(\*/|\/\*)",
            r"(UNION|SELECT|INSERT|UPDATE|DELETE|DROP)",
        ]
        for pattern in suspicious_patterns:
            if re.search(pattern, value_str, re.IGNORECASE):
                return False, RiskLevel.MEDIUM, f"Patron sospechoso en valor"
        return True, RiskLevel.LOW, "Valor seguro"

    @classmethod
    def validate_table_name(cls, table_name: str, allowed_tables: List[str]) -> bool:
        return table_name.lower() in [t.lower() for t in allowed_tables]

    @classmethod
    def validate_column_name(cls, column_name: str, allowed_columns: List[str]) -> bool:
        return column_name.lower() in [c.lower() for c in allowed_columns]


class InputValidator:
    MAX_QUERY_LENGTH = 2000
    MAX_TEAM_NAME_LENGTH = 100
    MAX_PLAYER_NAME_LENGTH = 100
    MAX_MESSAGE_LENGTH = 5000

    @classmethod
    def validate_user_query(cls, query: str) -> Tuple[bool, str]:
        if not query or not query.strip():
            return False, "Query no puede estar vacia"

        if len(query) > cls.MAX_QUERY_LENGTH:
            return False, f"Query muy larga (max: {cls.MAX_QUERY_LENGTH} caracteres)"

        # Remover espacios extra
        query = " ".join(query.split())

        # Patron ampliado: permite letras, numeros, espacios y signos de puntuacion comunes
        # NO bloquear por caracteres especiales que pueden venir del LLM
        allowed_pattern = r"^[a-zA-Z0-9\s\-\.,()%'\*&¿?¡!ñáéíóúÑÁÉÍÓÚüÜ:/;\[\]_\+\=]+$"
        if not re.match(allowed_pattern, query, re.UNICODE):
            # En lugar de bloquear, solo loguear y permitir
            logger.warning(f"Query con caracteres inusuales (permitida): {query[:50]}")

        return True, "Query valida"

    @classmethod
    def validate_team_name(cls, team_name: str) -> Tuple[bool, str]:
        if not team_name or not team_name.strip():
            return False, "Nombre de equipo no puede estar vacio"
        if len(team_name) > cls.MAX_TEAM_NAME_LENGTH:
            return False, f"Nombre muy largo (max: {cls.MAX_TEAM_NAME_LENGTH} caracteres)"
        return True, "Nombre valido"

    @classmethod
    def validate_date_format(cls, date_str: str) -> Tuple[bool, str]:
        pattern = r"^\d{4}-\d{2}-\d{2}$"
        if not re.match(pattern, date_str):
            return False, "Formato de fecha invalido (use YYYY-MM-DD)"
        try:
            from datetime import datetime
            datetime.strptime(date_str, "%Y-%m-%d")
            return True, "Fecha valida"
        except ValueError:
            return False, "Fecha invalida"

    @classmethod
    def sanitize_string(cls, text: str, max_length: Optional[int] = None) -> str:
        text = "".join(c for c in text if c.isprintable())
        text = " ".join(text.split())
        if max_length and len(text) > max_length:
            text = text[:max_length]
        return text