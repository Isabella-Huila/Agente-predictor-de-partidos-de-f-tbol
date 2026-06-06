"""
Query Builder Module
Constructor de queries SQL seguras para el dataset de fútbol.
Previene SQL injection y optimiza queries.
"""

import logging
from typing import List, Dict, Any, Optional, Union
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class FilterCondition:
    """Representa una condición de filtro."""
    column: str
    operator: str  # =, !=, <, >, <=, >=, LIKE, IN
    value: Any
    is_param: bool = True


class QueryBuilder:
    """
    Constructor seguro de queries SQL para base de datos de fútbol.
    Implementa SIEMPRE parámetros para evitar SQL injection.
    """

    # Tablas válidas en la base de datos
    VALID_TABLES = {
        "matches",
        "teams",
        "players",
        "events",
        "odds",
        "formations",
        "match_stats",
        "team_attributes",
        "player_attributes"
    }

    # Columnas permitidas por tabla (whitelist)
    TABLE_COLUMNS = {
        "matches": [
            "id", "date", "home_team_id", "away_team_id", "home_team_goal",
            "away_team_goal", "home_player_1", "away_player_1", "season", "league_id"
        ],
        "teams": [
            "id", "team_long_name", "team_short_name", "team_fifa_api_id"
        ],
        "players": [
            "id", "player_name", "player_fifa_api_id", "player_api_id", "height", "weight", "birthdate"
        ],
        "player_attributes": [
            "id", "player_id", "date", "overall", "potential", "preferred_foot",
            "crossing", "finishing", "heading_accuracy", "short_passing", "volley"
        ],
        "team_attributes": [
            "id", "team_id", "date", "buildupplay_speed", "buildupplay_dribbling",
            "chance_creation_passing", "chance_creation_crossing", "defense_pressure"
        ],
        "odds": [
            "id", "match_id", "provider_id", "odds_1", "odds_draw", "odds_2",
            "odds_over", "odds_under", "odds_bts_y", "odds_bts_n"
        ],
        "events": [
            "id", "match_id", "period", "event_timestamp", "event_type", "player_id",
            "player2_id", "team_id", "minute", "extra_minute", "goal_mouth_x", "goal_mouth_y"
        ]
    }

    def __init__(self):
        """Inicializar constructor de queries."""
        self.filters: List[FilterCondition] = []
        self.params: Dict[str, Any] = {}
        self.param_counter = 0

    def _get_next_param_name(self) -> str:
        """Generar nombre único de parámetro."""
        self.param_counter += 1
        return f"param_{self.param_counter}"

    def _validate_table(self, table: str) -> None:
        """Validar que la tabla es válida (whitelist)."""
        if table not in self.VALID_TABLES:
            raise ValueError(f"Tabla no válida: {table}. Tablas permitidas: {self.VALID_TABLES}")

    def _validate_column(self, table: str, column: str) -> None:
        """Validar que la columna es válida para la tabla (whitelist)."""
        if table in self.TABLE_COLUMNS:
            allowed_cols = self.TABLE_COLUMNS[table]
            if column not in allowed_cols:
                raise ValueError(
                    f"Columna '{column}' no válida para tabla '{table}'. "
                    f"Columnas permitidas: {allowed_cols}"
                )

    def select(self, table: str, columns: Optional[List[str]] = None) -> str:
        """
        Construir query SELECT.
        
        Args:
            table: Nombre de tabla
            columns: Lista de columnas (None = todas)
            
        Returns:
            Query SQL base
        """
        self._validate_table(table)
        
        if columns is None:
            columns = ["*"]
        else:
            for col in columns:
                self._validate_column(table, col)
        
        cols_str = ", ".join(columns)
        return f"SELECT {cols_str} FROM {table}"

    def add_filter(self, column: str, operator: str, value: Any) -> "QueryBuilder":
        """
        Agregar condición de filtro.
        
        Args:
            column: Nombre de columna
            operator: Operador (=, !=, <, >, <=, >=, LIKE, IN, BETWEEN)
            value: Valor (se parametriza automáticamente)
            
        Returns:
            self para encadenamiento
        """
        param_name = self._get_next_param_name()
        
        # Validar operador
        valid_ops = ["=", "!=", "<", ">", "<=", ">=", "LIKE", "IN", "BETWEEN", "IS NULL", "IS NOT NULL"]
        if operator not in valid_ops:
            raise ValueError(f"Operador no válido: {operator}")
        
        # Special handling para operadores sin parámetro
        if operator in ["IS NULL", "IS NOT NULL"]:
            self.filters.append(FilterCondition(column, operator, None, is_param=False))
        else:
            self.params[param_name] = value
            self.filters.append(FilterCondition(column, operator, param_name, is_param=True))
        
        return self

    def add_date_range(self, column: str, start_date: str, end_date: str) -> "QueryBuilder":
        """
        Agregar filtro de rango de fechas.
        
        Args:
            column: Columna de fecha
            start_date: Fecha inicio (YYYY-MM-DD)
            end_date: Fecha fin (YYYY-MM-DD)
        """
        param_start = self._get_next_param_name()
        param_end = self._get_next_param_name()
        
        self.params[param_start] = start_date
        self.params[param_end] = end_date
        
        self.filters.append(FilterCondition(column, ">=", param_start, is_param=True))
        self.filters.append(FilterCondition(column, "<=", param_end, is_param=True))
        
        return self

    def build(self, table: str, columns: Optional[List[str]] = None, limit: int = 100) -> tuple:
        """
        Construir query completa con filtros.
        
        Args:
            table: Nombre de tabla
            columns: Columnas a seleccionar
            limit: Límite de resultados (para seguridad)
            
        Returns:
            Tupla (query, params)
        """
        query = self.select(table, columns)
        
        if self.filters:
            where_clauses = []
            for f in self.filters:
                if f.is_param:
                    where_clauses.append(f"{f.column} {f.operator} :{f.value}")
                else:
                    where_clauses.append(f"{f.column} {f.operator}")
            
            where_str = " AND ".join(where_clauses)
            query += f" WHERE {where_str}"
        
        # Agregar LIMIT para seguridad
        query += f" LIMIT {limit}"
        
        return query, self.params

    def count_query(self, table: str) -> tuple:
        """
        Construir query de COUNT.
        
        Returns:
            Tupla (query, params)
        """
        self._validate_table(table)
        query = f"SELECT COUNT(*) as count FROM {table}"
        
        if self.filters:
            where_clauses = []
            for f in self.filters:
                if f.is_param:
                    where_clauses.append(f"{f.column} {f.operator} :{f.value}")
                else:
                    where_clauses.append(f"{f.column} {f.operator}")
            
            where_str = " AND ".join(where_clauses)
            query += f" WHERE {where_str}"
        
        return query, self.params

    @staticmethod
    def get_team_stats_query(team_id: int, season: Optional[int] = None) -> tuple:
        """
        Query especializada para obtener estadísticas de un equipo.
        
        Args:
            team_id: ID del equipo
            season: Temporada (None = todas)
            
        Returns:
            Tupla (query, params)
        """
        params = {"team_id": team_id}
        
        query = """
        SELECT 
            t.team_long_name,
            COUNT(m.id) as total_matches,
            SUM(CASE WHEN m.home_team_id = :team_id AND m.home_team_goal > m.away_team_goal THEN 1 ELSE 0 END) as wins_home,
            SUM(CASE WHEN m.away_team_id = :team_id AND m.away_team_goal > m.home_team_goal THEN 1 ELSE 0 END) as wins_away,
            SUM(CASE WHEN m.home_team_goal = m.away_team_goal THEN 1 ELSE 0 END) as draws,
            SUM(CASE WHEN m.home_team_id = :team_id THEN m.home_team_goal ELSE m.away_team_goal END) as goals_for,
            SUM(CASE WHEN m.home_team_id = :team_id THEN m.away_team_goal ELSE m.home_team_goal END) as goals_against,
            ROUND(AVG(CASE WHEN m.home_team_id = :team_id THEN m.home_team_goal ELSE m.away_team_goal END), 2) as avg_goals_for,
            ROUND(AVG(CASE WHEN m.home_team_id = :team_id THEN m.away_team_goal ELSE m.home_team_goal END), 2) as avg_goals_against
        FROM matches m
        JOIN teams t ON t.id = :team_id
        WHERE (m.home_team_id = :team_id OR m.away_team_id = :team_id)
        """
        
        if season:
            query += " AND m.season = :season"
            params["season"] = season
        
        query += " GROUP BY t.id, t.team_long_name"
        
        return query, params

    @staticmethod
    def get_head_to_head_query(team1_id: int, team2_id: int) -> tuple:
        """
        Query para obtener historial directo entre dos equipos.
        
        Returns:
            Tupla (query, params)
        """
        params = {
            "team1_id": team1_id,
            "team2_id": team2_id,
            "team2_id_2": team2_id,
            "team1_id_2": team1_id
        }
        
        query = """
        SELECT 
            t1.team_long_name as team1,
            t2.team_long_name as team2,
            COUNT(*) as total_matches,
            SUM(CASE WHEN m.home_team_id = :team1_id AND m.home_team_goal > m.away_team_goal THEN 1 ELSE 0 END) as team1_wins_home,
            SUM(CASE WHEN m.away_team_id = :team1_id AND m.away_team_goal > m.home_team_goal THEN 1 ELSE 0 END) as team1_wins_away,
            SUM(CASE WHEN m.home_team_goal = m.away_team_goal THEN 1 ELSE 0 END) as draws,
            ROUND(AVG(m.home_team_goal), 2) as avg_home_goals,
            ROUND(AVG(m.away_team_goal), 2) as avg_away_goals
        FROM matches m
        JOIN teams t1 ON t1.id = :team1_id
        JOIN teams t2 ON t2.id = :team2_id
        WHERE (m.home_team_id = :team1_id AND m.away_team_id = :team2_id_2)
           OR (m.home_team_id = :team2_id AND m.away_team_id = :team1_id_2)
        GROUP BY t1.id, t2.id
        """
        
        return query, params
