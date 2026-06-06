"""
SQL Agent Module
Agente especializado en consultas a la base de datos usando LangChain.
"""

import logging
from typing import Any, List, Dict, Optional
from langchain_core.tools import Tool
from langchain.agents import create_react_agent, AgentExecutor
from langchain_core.prompts import PromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI

from src.database.connection import get_db_manager
from src.database.queries import QueryBuilder
from src.utils.validators import SQLValidator, InputValidator
from src.config.settings import get_settings
from src.config.prompts import SYSTEM_PROMPT_SQL_AGENT

logger = logging.getLogger(__name__)


class SQLAgent:
    """
    Agente especializado en consultas SQL a la base de datos de fútbol.
    """

    def __init__(self):
        self.settings = get_settings()
        self.db_manager = get_db_manager()
        self.llm = self._initialize_llm()
        self.query_builder = QueryBuilder()
        self.tools = self._create_tools()
        self.agent_executor = self._create_agent()

    def _initialize_llm(self) -> ChatGoogleGenerativeAI:
        try:
            llm = ChatGoogleGenerativeAI(
                model=self.settings.llm_model,
                temperature=self.settings.llm_temperature,
                max_tokens=self.settings.llm_max_tokens,
                google_api_key=self.settings.google_api_key,
                convert_system_message_to_human=True,
                streaming=False  # Evitar errores gRPC
            )
            logger.info(f"✓ LLM initialized: {self.settings.llm_model}")
            return llm
        except Exception as e:
            logger.error(f"✗ LLM initialization failed: {str(e)}")
            raise

    def _create_tools(self) -> List[Tool]:
        """Crear herramientas — todas retornan str."""
        tools = [
            Tool(
                name="query_team_stats",
                description="Obtener estadisticas de un equipo especifico. Entrada: nombre del equipo.",
                func=self._query_team_stats
            ),
            Tool(
                name="query_head_to_head",
                description="Obtener historial directo entre dos equipos. Entrada: 'Equipo1 vs Equipo2'.",
                func=self._query_head_to_head
            ),
            Tool(
                name="query_recent_matches",
                description="Obtener ultimos partidos de un equipo. Entrada: nombre del equipo.",
                func=self._query_recent_matches
            ),
            Tool(
                name="query_player_attributes",
                description="Obtener atributos FIFA de un jugador. Entrada: nombre del jugador.",
                func=self._query_player_attributes
            ),
            Tool(
                name="query_odds_analysis",
                description="Analizar cuotas de apuestas promedio. No requiere entrada especifica.",
                func=self._query_odds_analysis
            ),
            Tool(
                name="get_database_info",
                description="Obtener informacion sobre tablas disponibles en la base de datos.",
                func=self._get_database_info
            ),
        ]
        return tools

    def _create_agent(self) -> AgentExecutor:
        """Crear agente con ReAct y parser seguro."""
        # Importar el mismo parser seguro del predictor
        from langchain.agents.output_parsers import ReActSingleInputOutputParser

        class SafeSQLOutputParser(ReActSingleInputOutputParser):
            @staticmethod
            def _normalize(value) -> str:
                if isinstance(value, str):
                    return value
                if isinstance(value, list):
                    parts = []
                    for item in value:
                        if isinstance(item, dict):
                            parts.append(item.get("text", ""))
                        elif isinstance(item, str):
                            parts.append(item)
                        else:
                            parts.append(str(item))
                    return "\n".join(p for p in parts if p)
                if isinstance(value, dict):
                    return value.get("text", str(value))
                return str(value)

            def parse_result(self, result, *, partial=False):
                for generation in result:
                    if hasattr(generation, "text"):
                        generation.text = self._normalize(generation.text)
                    if hasattr(generation, "message"):
                        msg = generation.message
                        if hasattr(msg, "content"):
                            msg.content = self._normalize(msg.content)
                return super().parse_result(result, partial=partial)

            def parse(self, text):
                return super().parse(self._normalize(text))

        prompt_template = PromptTemplate.from_template(
            SYSTEM_PROMPT_SQL_AGENT + """

Tienes acceso a las siguientes herramientas:
{tools}

Nombres de herramientas: {tool_names}

REGLAS DE FORMATO OBLIGATORIAS:
- Siempre empieza con "Thought:"
- Para usar herramienta: Thought → Action → Action Input
- Para respuesta final: Thought → Final Answer
- NUNCA mezcles Action y Final Answer en la misma respuesta
- SIEMPRE termina con "Final Answer: [respuesta]"

{agent_scratchpad}

Question: {input}
Thought:"""
        )

        try:
            safe_parser = SafeSQLOutputParser()
            agent = create_react_agent(
                llm=self.llm,
                tools=self.tools,
                prompt=prompt_template,
                output_parser=safe_parser
            )
            agent_executor = AgentExecutor.from_agent_and_tools(
                agent=agent,
                tools=self.tools,
                verbose=True,
                max_iterations=4,
                handle_parsing_errors="Usa el formato: Thought → Action → Action Input, o Thought → Final Answer.",
                return_intermediate_steps=True
            )
            logger.info("✓ SQL Agent created successfully")
            return agent_executor
        except Exception as e:
            logger.error(f"✗ Agent creation failed: {str(e)}")
            raise

    # ─────────────────────────────────────────
    # HERRAMIENTAS — todas retornan str
    # ─────────────────────────────────────────

    def _query_team_stats(self, team_name: str) -> str:
        try:
            # Limpiar input (puede venir con {'text': ''} de Gemini)
            team_name = self._clean_input(team_name)

            query = f"""
            SELECT 
                t.team_long_name,
                COUNT(m.id) as total_matches,
                SUM(CASE 
                    WHEN (m.home_team_api_id = t.team_api_id AND m.home_team_goal > m.away_team_goal)
                      OR (m.away_team_api_id = t.team_api_id AND m.away_team_goal > m.home_team_goal)
                    THEN 1 ELSE 0
                END) as wins,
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

            results = self.db_manager.execute_query(query)

            if results:
                d = results[0]
                return (
                    f"Equipo: {d.get('team_long_name', team_name)}\n"
                    f"Partidos: {d.get('total_matches', 'N/A')}\n"
                    f"Victorias: {d.get('wins', 'N/A')}\n"
                    f"Goles a favor (promedio): {d.get('avg_goals_for', 'N/A')}\n"
                    f"Goles en contra (promedio): {d.get('avg_goals_against', 'N/A')}"
                )
            return f"No se encontraron datos para: {team_name}"

        except Exception as e:
            logger.error(f"Error in query_team_stats: {str(e)}")
            return f"Error consultando estadisticas: {str(e)}"

    def _query_head_to_head(self, teams_input: str) -> str:
        try:
            teams_input = self._clean_input(teams_input)

            # Soportar "Team1 vs Team2" o solo un nombre
            if " vs " in teams_input.lower():
                parts = teams_input.lower().split(" vs ")
                team1, team2 = parts[0].strip(), parts[1].strip()
            else:
                return "Formato requerido: 'Equipo1 vs Equipo2'"

            query = f"""
            SELECT 
                COUNT(*) as total_matches,
                SUM(CASE 
                    WHEN home_team_api_id IN (
                        SELECT team_api_id FROM Team WHERE LOWER(team_long_name) LIKE LOWER('%{team1}%')
                    ) AND home_team_goal > away_team_goal THEN 1 ELSE 0
                END) as team1_home_wins,
                SUM(CASE 
                    WHEN away_team_api_id IN (
                        SELECT team_api_id FROM Team WHERE LOWER(team_long_name) LIKE LOWER('%{team1}%')
                    ) AND away_team_goal > home_team_goal THEN 1 ELSE 0
                END) as team1_away_wins,
                SUM(CASE 
                    WHEN home_team_goal = away_team_goal THEN 1 ELSE 0
                END) as draws
            FROM Match
            WHERE (
                home_team_api_id IN (SELECT team_api_id FROM Team WHERE LOWER(team_long_name) LIKE LOWER('%{team1}%'))
                AND away_team_api_id IN (SELECT team_api_id FROM Team WHERE LOWER(team_long_name) LIKE LOWER('%{team2}%'))
            ) OR (
                home_team_api_id IN (SELECT team_api_id FROM Team WHERE LOWER(team_long_name) LIKE LOWER('%{team2}%'))
                AND away_team_api_id IN (SELECT team_api_id FROM Team WHERE LOWER(team_long_name) LIKE LOWER('%{team1}%'))
            )
            """

            results = self.db_manager.execute_query(query)

            if results and results[0].get('total_matches', 0) > 0:
                d = results[0]
                wins1 = (d.get('team1_home_wins') or 0) + (d.get('team1_away_wins') or 0)
                total = d.get('total_matches', 0)
                draws = d.get('draws', 0)
                wins2 = total - wins1 - draws
                return (
                    f"Historial directo {team1} vs {team2}:\n"
                    f"- Total enfrentamientos: {total}\n"
                    f"- Victorias {team1}: {wins1}\n"
                    f"- Empates: {draws}\n"
                    f"- Victorias {team2}: {wins2}"
                )
            return f"No se encontro historial directo entre {team1} y {team2}."

        except Exception as e:
            logger.error(f"Error in query_head_to_head: {str(e)}")
            return f"Error consultando historial: {str(e)}"

    def _query_recent_matches(self, team_name: str) -> str:
        try:
            team_name = self._clean_input(team_name)

            query = f"""
            SELECT 
                m.date,
                th.team_short_name as home_team,
                ta.team_short_name as away_team,
                m.home_team_goal,
                m.away_team_goal
            FROM Match m
            JOIN Team th ON m.home_team_api_id = th.team_api_id
            JOIN Team ta ON m.away_team_api_id = ta.team_api_id
            WHERE (
                m.home_team_api_id IN (SELECT team_api_id FROM Team WHERE LOWER(team_long_name) LIKE LOWER('%{team_name}%'))
                OR m.away_team_api_id IN (SELECT team_api_id FROM Team WHERE LOWER(team_long_name) LIKE LOWER('%{team_name}%'))
            )
            ORDER BY m.date DESC
            LIMIT 5
            """

            results = self.db_manager.execute_query(query)

            if results:
                lines = [f"Ultimos partidos de {team_name}:"]
                for m in results:
                    lines.append(
                        f"- {m.get('date','?')}: {m.get('home_team','?')} {m.get('home_team_goal','?')} - "
                        f"{m.get('away_team_goal','?')} {m.get('away_team','?')}"
                    )
                return "\n".join(lines)
            return f"No se encontraron partidos para: {team_name}"

        except Exception as e:
            logger.error(f"Error in query_recent_matches: {str(e)}")
            return f"Error consultando partidos recientes: {str(e)}"

    def _query_player_attributes(self, player_name: str) -> str:
        try:
            player_name = self._clean_input(player_name)

            query = f"""
            SELECT 
                p.player_name,
                pa.overall_rating,
                pa.potential,
                pa.crossing,
                pa.finishing,
                pa.short_passing,
                pa.preferred_foot
            FROM Player p
            LEFT JOIN Player_Attributes pa ON p.player_api_id = pa.player_api_id
            WHERE LOWER(p.player_name) LIKE LOWER('%{player_name}%')
            ORDER BY pa.date DESC
            LIMIT 1
            """

            results = self.db_manager.execute_query(query)

            if results:
                d = results[0]
                return (
                    f"Jugador: {d.get('player_name', player_name)}\n"
                    f"Overall: {d.get('overall_rating', 'N/A')}\n"
                    f"Potencial: {d.get('potential', 'N/A')}\n"
                    f"Pase corto: {d.get('short_passing', 'N/A')}\n"
                    f"Remate: {d.get('finishing', 'N/A')}\n"
                    f"Pie preferido: {d.get('preferred_foot', 'N/A')}"
                )
            return f"No se encontro jugador: {player_name}"

        except Exception as e:
            logger.error(f"Error in query_player_attributes: {str(e)}")
            return f"Error consultando jugador: {str(e)}"

    def _query_odds_analysis(self, *args) -> str:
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
                d = results[0]
                return (
                    f"Cuotas promedio (Bet365):\n"
                    f"- Local: {d.get('avg_home_odds', 'N/A')}\n"
                    f"- Empate: {d.get('avg_draw_odds', 'N/A')}\n"
                    f"- Visitante: {d.get('avg_away_odds', 'N/A')}"
                )
            return "No hay datos de cuotas disponibles."

        except Exception as e:
            logger.error(f"Error in query_odds_analysis: {str(e)}")
            return f"Error consultando cuotas: {str(e)}"

    def _get_database_info(self, *args) -> str:
        try:
            tables_info = self.db_manager.get_table_info()
            lines = ["Tablas disponibles en la base de datos:"]
            for table, cols in tables_info.items():
                lines.append(f"- {table}: {', '.join(str(c) for c in cols)}")
            return "\n".join(lines)
        except Exception as e:
            logger.error(f"Error in get_database_info: {str(e)}")
            return f"Error obteniendo info de BD: {str(e)}"

    @staticmethod
    def _clean_input(text: str) -> str:
        """Limpiar artefactos de Gemini del input de herramientas."""
        import re
        if not isinstance(text, str):
            text = str(text)
        # Eliminar {'text': ''} y variantes que Gemini inyecta
        text = re.sub(r"\{['\"]text['\"]\s*:\s*['\"][^'\"]*['\"]\}", "", text)
        text = re.sub(r"\{'text':\s*''\}", "", text)
        text = re.sub(r'\{"text":\s*""\}', "", text)
        return text.strip()

    def run(self, query: str) -> str:
        """Ejecutar query en lenguaje natural."""
        try:
            is_valid, reason = InputValidator.validate_user_query(query)
            if not is_valid:
                return f"Input invalido: {reason}"

            result = self.agent_executor.invoke({"input": self._clean_input(query)})

            output = result.get("output", "")

            # Si el agente se detuvo sin respuesta, rescatar de intermediate_steps
            if not output or "agent stopped" in str(output).lower():
                steps = result.get("intermediate_steps", [])
                if steps:
                    last = steps[-1]
                    output = str(last[1]) if isinstance(last, (list, tuple)) and len(last) > 1 else str(last)
                else:
                    output = "No se pudo procesar la consulta."

            return self._clean_input(str(output))

        except Exception as e:
            logger.error(f"Error in SQL Agent execution: {str(e)}")
            return f"Error: {str(e)}"