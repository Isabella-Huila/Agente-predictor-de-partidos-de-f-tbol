"""
RAG Retriever Module
Sistema de búsqueda y recuperación de documentos relevantes.
"""

import logging
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)


class RAGRetriever:
    """
    Retriever para RAG (Retrieval-Augmented Generation).
    Busca información relevante del dataset y la base de conocimientos.
    """

    def __init__(self, db_manager=None, top_k: int = 3):
        self.db_manager = db_manager
        self.top_k = top_k
        self.knowledge_base = None

    def retrieve_team_context(self, team_name: str, opponent_name: str = None) -> str:
        context = f"### CONTEXTO DE {team_name.upper()} ###\n\n"
        try:
            stats_query = f"""
            SELECT 
                t.team_long_name,
                COUNT(DISTINCT m.id) as total_matches,
                ROUND(
                    SUM(CASE 
                        WHEN (m.home_team_api_id = t.team_api_id AND m.home_team_goal > m.away_team_goal) 
                          OR (m.away_team_api_id = t.team_api_id AND m.away_team_goal > m.home_team_goal)
                        THEN 1 ELSE 0 
                    END) * 100.0 / COUNT(DISTINCT m.id), 1
                ) as win_percentage,
                ROUND(AVG(
                    CASE WHEN m.home_team_api_id = t.team_api_id 
                    THEN m.home_team_goal ELSE m.away_team_goal END
                ), 2) as avg_goals_for,
                ROUND(AVG(
                    CASE WHEN m.home_team_api_id = t.team_api_id 
                    THEN m.away_team_goal ELSE m.home_team_goal END
                ), 2) as avg_goals_against
            FROM Team t
            LEFT JOIN Match m ON (m.home_team_api_id = t.team_api_id OR m.away_team_api_id = t.team_api_id)
            WHERE LOWER(t.team_long_name) LIKE LOWER('%{team_name}%')
            GROUP BY t.id
            LIMIT 1
            """
            results = self.db_manager.execute_query(stats_query)
            if results:
                stats = results[0]
                context += f"Nombre: {stats.get('team_long_name', team_name)}\n"
                context += f"Partidos jugados: {stats.get('total_matches', 'N/A')}\n"
                context += f"Porcentaje de victorias: {stats.get('win_percentage', 'N/A')}%\n"
                context += f"Goles promedio a favor: {stats.get('avg_goals_for', 'N/A')}\n"
                context += f"Goles promedio en contra: {stats.get('avg_goals_against', 'N/A')}\n"
            else:
                context += f"No se encontraron datos para {team_name}.\n"

            if opponent_name:
                context += self._retrieve_head_to_head(team_name, opponent_name)

            context += self._retrieve_recent_form(team_name)

        except Exception as e:
            logger.error(f"Error retrieving team context: {str(e)}")
            context += f"Error al recuperar contexto: {str(e)}\n"

        return context

    def _retrieve_head_to_head(self, team1: str, team2: str) -> str:
        query = f"""
        SELECT 
            COUNT(*) as total_matches,
            SUM(CASE 
                WHEN home_team_api_id IN (
                    SELECT team_api_id FROM Team WHERE LOWER(team_long_name) LIKE LOWER('%{team1}%')
                ) AND home_team_goal > away_team_goal
                THEN 1 ELSE 0
            END) as team1_home_wins,
            SUM(CASE 
                WHEN away_team_api_id IN (
                    SELECT team_api_id FROM Team WHERE LOWER(team_long_name) LIKE LOWER('%{team1}%')
                ) AND away_team_goal > home_team_goal
                THEN 1 ELSE 0
            END) as team1_away_wins
        FROM Match
        WHERE (
            home_team_api_id IN (SELECT team_api_id FROM Team WHERE LOWER(team_long_name) LIKE LOWER('%{team1}%'))
            AND away_team_api_id IN (SELECT team_api_id FROM Team WHERE LOWER(team_long_name) LIKE LOWER('%{team2}%'))
        ) OR (
            home_team_api_id IN (SELECT team_api_id FROM Team WHERE LOWER(team_long_name) LIKE LOWER('%{team2}%'))
            AND away_team_api_id IN (SELECT team_api_id FROM Team WHERE LOWER(team_long_name) LIKE LOWER('%{team1}%'))
        )
        """
        try:
            results = self.db_manager.execute_query(query)
            if results and results[0].get('total_matches', 0) > 0:
                h2h = results[0]
                total_wins = (h2h.get('team1_home_wins') or 0) + (h2h.get('team1_away_wins') or 0)
                context = "\nHISTORIAL DIRECTO:\n"
                context += f"- Enfrentamientos totales: {h2h.get('total_matches', 'N/A')}\n"
                context += f"- Victorias de {team1}: {total_wins}\n"
                return context
        except Exception as e:
            logger.error(f"Error retrieving head to head: {str(e)}")
        return ""

    def _retrieve_recent_form(self, team_name: str) -> str:
        query = f"""
        SELECT 
            m.date,
            m.home_team_goal,
            m.away_team_goal,
            CASE 
                WHEN m.home_team_api_id IN (
                    SELECT team_api_id FROM Team WHERE LOWER(team_long_name) LIKE LOWER('%{team_name}%')
                )
                THEN 'Home' ELSE 'Away'
            END as location
        FROM Match m
        WHERE (
            m.home_team_api_id IN (SELECT team_api_id FROM Team WHERE LOWER(team_long_name) LIKE LOWER('%{team_name}%'))
            OR m.away_team_api_id IN (SELECT team_api_id FROM Team WHERE LOWER(team_long_name) LIKE LOWER('%{team_name}%'))
        )
        ORDER BY m.date DESC
        LIMIT 5
        """
        try:
            results = self.db_manager.execute_query(query)
            if results:
                context = "\nULTIMOS 5 PARTIDOS:\n"
                for match in results:
                    loc = match.get('location', '?')
                    hg = match.get('home_team_goal', '?')
                    ag = match.get('away_team_goal', '?')
                    date = match.get('date', '?')
                    context += f"- {date}: {hg} - {ag} ({loc})\n"
                return context
        except Exception as e:
            logger.error(f"Error retrieving recent form: {str(e)}")
        return ""

    def retrieve_similar_matches(self, formation_home: str, formation_away: str, league: str) -> str:
        context = "PARTIDOS SIMILARES:\n\n"
        try:
            query = f"""
            SELECT 
                m.date,
                m.home_team_goal,
                m.away_team_goal
            FROM Match m
            WHERE m.league_id IN (SELECT id FROM League WHERE name LIKE '%{league}%')
            ORDER BY m.date DESC
            LIMIT 5
            """
            results = self.db_manager.execute_query(query)
            if results:
                for match in results:
                    context += f"- Resultado: {match.get('home_team_goal')} - {match.get('away_team_goal')}\n"
            else:
                context += "No se encontraron partidos similares.\n"
        except Exception as e:
            logger.error(f"Error retrieving similar matches: {str(e)}")
            context += "Error al recuperar partidos similares.\n"
        return context

    def get_betting_odds_context(self, team1: str, team2: str) -> str:
        context = "CUOTAS DE APUESTAS:\n\n"
        try:
            query = """
            SELECT 
                ROUND(AVG(B365H), 2) as avg_home_odds,
                ROUND(AVG(B365D), 2) as avg_draw_odds,
                ROUND(AVG(B365A), 2) as avg_away_odds
            FROM Match
            WHERE B365H IS NOT NULL
            LIMIT 1000
            """
            results = self.db_manager.execute_query(query)
            if results and results[0].get('avg_home_odds'):
                odds = results[0]
                context += f"- Cuota local promedio: {odds.get('avg_home_odds', 'N/A')}\n"
                context += f"- Cuota empate promedio: {odds.get('avg_draw_odds', 'N/A')}\n"
                context += f"- Cuota visitante promedio: {odds.get('avg_away_odds', 'N/A')}\n"
            else:
                context += "No se encontraron cuotas disponibles.\n"
        except Exception as e:
            logger.error(f"Error retrieving odds: {str(e)}")
            context += "Error al recuperar cuotas.\n"
        return context