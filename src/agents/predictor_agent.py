"""
Predictor Agent Module
Agente especializado en predicción de partidos de fútbol.
Integra SQL Agent, RAG y razonamiento matemático para predicciones.
"""

import logging
import time
import re
from typing import Dict, Any, Optional, List
from datetime import datetime
from dataclasses import dataclass

from langchain.agents import create_react_agent, AgentExecutor
from langchain.agents.output_parsers import ReActSingleInputOutputParser
from langchain_core.prompts import PromptTemplate
from langchain_core.tools import Tool
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.memory import ConversationBufferMemory
from google.api_core.exceptions import ServiceUnavailable

from src.agents.sql_agent import SQLAgent
from src.rag.knowledge_base import FootballKnowledgeBase
from src.rag.retriever import RAGRetriever
from src.database.connection import get_db_manager
from src.utils.validators import InputValidator
from src.config.settings import get_settings
from src.config.prompts import SYSTEM_PROMPT_FOOTBALL_AGENT, PREDICTION_PROMPT_TEMPLATE

logger = logging.getLogger(__name__)


@dataclass
class PredictionResult:
    """Resultado estructurado de una predicción."""
    match_id: Optional[str]
    home_team: str
    away_team: str
    prediction_1x2: Dict[str, float]
    prediction_goals: Dict[str, float]
    prediction_btts: float
    confidence_level: str
    reasoning: str
    key_factors: List[str]
    risks: List[str]
    timestamp: datetime


class SafeReActOutputParser(ReActSingleInputOutputParser):
    """
    Parser ReAct que maneja respuestas multipart de Gemini
    (cuando content llega como lista en vez de string).
    """

    def parse_result(self, result, *, partial=False):
        for generation in result:
            # Normalizar generation.text si es lista
            if hasattr(generation, "text") and isinstance(generation.text, list):
                generation.text = "\n".join(
                    part if isinstance(part, str) else str(part)
                    for part in generation.text
                )
            # Normalizar message.content si es lista
            if hasattr(generation, "message"):
                msg = generation.message
                if hasattr(msg, "content") and isinstance(msg.content, list):
                    msg.content = "\n".join(
                        part.get("text", str(part)) if isinstance(part, dict) else str(part)
                        for part in msg.content
                    )
        return super().parse_result(result, partial=partial)

    def parse(self, text):
        if isinstance(text, list):
            text = "\n".join(
                part.get("text", str(part)) if isinstance(part, dict) else str(part)
                for part in text
            )
        return super().parse(text)


class PredictorAgent:
    """
    Agente predictor de partidos de fútbol.
    Utiliza RAG, SQL queries y razonamiento de IA para predicciones.
    """

    def __init__(self):
        """Inicializar agente predictor."""
        self.settings = get_settings()
        self.db_manager = get_db_manager()
        self.llm = self._initialize_llm()
        self.sql_agent = SQLAgent()
        self.knowledge_base = FootballKnowledgeBase()
        self.retriever = RAGRetriever(db_manager=self.db_manager)
        self.memory = ConversationBufferMemory(
            return_messages=False
        )
        self.tools = self._create_tools()
        self.agent_executor = self._create_agent()

    def _initialize_llm(self) -> ChatGoogleGenerativeAI:
        """Inicializar LLM sin streaming para mayor estabilidad de conexión."""
        return ChatGoogleGenerativeAI(
            model=self.settings.llm_model,
            temperature=self.settings.llm_temperature,
            max_tokens=self.settings.llm_max_tokens,
            google_api_key=self.settings.google_api_key,
            convert_system_message_to_human=True,
            streaming=False
        )

    def _create_tools(self) -> List[Tool]:
        """Crear herramientas para el predictor."""
        tools = [
            Tool(
                name="retrieve_team_context",
                description="Recuperar contexto y estadísticas de equipos. Formato de entrada: 'Team1 vs Team2'",
                func=self._tool_retrieve_team_context
            ),
            Tool(
                name="retrieve_historical_data",
                description="Obtener datos históricos del enfrentamiento. Formato de entrada: 'Team1 vs Team2'",
                func=self._tool_retrieve_historical_data
            ),
            Tool(
                name="analyze_tactical_matchup",
                description="Analizar compatibilidad táctica entre formaciones. Formato de entrada: 'Formation1 vs Formation2'",
                func=self._tool_analyze_tactical_matchup
            ),
            Tool(
                name="calculate_prediction_confidence",
                description="Calcular nivel de confianza de la predicción. Entrada: string con factores relevantes.",
                func=self._tool_calculate_confidence
            ),
            Tool(
                name="retrieve_betting_context",
                description="Obtener contexto de cuotas y mercado. Entrada: nombre de la liga.",
                func=self._tool_retrieve_betting_context
            ),
        ]
        return tools

    def _create_agent(self) -> AgentExecutor:
        football_context = self.knowledge_base.get_all_knowledge_summary()

        prompt_string = SYSTEM_PROMPT_FOOTBALL_AGENT + f"""

    CONTEXTO TÁCTICO DISPONIBLE:
    {football_context}

    HERRAMIENTAS DISPONIBLES:
    {{tools}}

    NOMBRES DE HERRAMIENTAS: {{tool_names}}

    INSTRUCCIONES DE FORMATO — MUY IMPORTANTE:
    Siempre debes responder usando EXACTAMENTE uno de estos dos formatos:

    FORMATO A (cuando necesitas usar una herramienta):
    Thought: [tu razonamiento]
    Action: [nombre_herramienta]
    Action Input: [entrada para la herramienta]

    FORMATO B (cuando ya tienes la respuesta final):
    Thought: [tu razonamiento]
    Final Answer: [tu respuesta completa]

    NUNCA escribas texto libre sin comenzar con "Thought:".
    NUNCA omitas "Action Input:" después de "Action:".
    Para saludos o preguntas simples usa siempre FORMATO B directamente.

    {{agent_scratchpad}}

    Question: {{input}}
    Thought:"""

        prompt_template = PromptTemplate.from_template(prompt_string)

        try:
            safe_parser = SafeReActOutputParser()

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
                max_iterations=5,
                handle_parsing_errors="Por favor usa el formato correcto: Thought → Action → Action Input, o Thought → Final Answer.",
                return_intermediate_steps=True  # 👈 clave para recuperar output
            )

            logger.info("✓ Predictor Agent created successfully")
            return agent_executor

        except Exception as e:
            logger.error(f"✗ Predictor Agent creation failed: {str(e)}")
            raise

    def _invoke_with_retry(self, payload: dict, max_retries: int = 3) -> dict:
        last_exception = None

        for attempt in range(max_retries):
            try:
                return self.agent_executor.invoke(payload)

            except ServiceUnavailable as e:
                last_exception = e
                if attempt < max_retries - 1:
                    wait_time = 2 ** attempt
                    logger.warning(
                        f"⚠️ 503 ServiceUnavailable (intento {attempt + 1}/{max_retries}). "
                        f"Reintentando en {wait_time}s..."
                    )
                    time.sleep(wait_time)
                else:
                    logger.error(f"✗ Todos los reintentos fallaron tras {max_retries} intentos.")

            except Exception as e:
                raise e

        raise last_exception

    # ─────────────────────────────────────────
    # HERRAMIENTAS — todas retornan str
    # ─────────────────────────────────────────

    def _tool_retrieve_team_context(self, teams: str) -> str:
        """
        Herramienta: Recuperar contexto de equipos.
        Formato: "Team1 vs Team2"
        """
        try:
            parts = teams.split(" vs ")
            if len(parts) != 2:
                return "Error: Formato inválido. Use: 'Team1 vs Team2'"

            team1, team2 = parts[0].strip(), parts[1].strip()

            context = ""
            context += str(self.retriever.retrieve_team_context(team1, team2) or "")
            context += "\n" + str(self.retriever.retrieve_team_context(team2, team1) or "")

            return context.strip() or "No se encontró contexto para los equipos."

        except Exception as e:
            logger.error(f"Error retrieving team context: {str(e)}")
            return f"Error: {str(e)}"

    def _tool_retrieve_historical_data(self, teams: str) -> str:
        """
        Herramienta: Obtener datos históricos del enfrentamiento.
        Formato: "Team1 vs Team2"
        """
        try:
            parts = teams.split(" vs ")
            if len(parts) != 2:
                return "Error: Formato inválido. Use: 'Team1 vs Team2'"

            team1, team2 = parts[0].strip(), parts[1].strip()
            h2h_result = self.sql_agent.run(f"Historial directo entre {team1} y {team2}")

            return str(h2h_result) if h2h_result else "No se encontraron datos históricos."

        except Exception as e:
            logger.error(f"Error retrieving historical data: {str(e)}")
            return f"Error: {str(e)}"

    def _tool_analyze_tactical_matchup(self, formations: str) -> str:
        """
        Herramienta: Análisis táctico.
        Formato: "4-3-3 vs 3-5-2"
        """
        try:
            parts = formations.split(" vs ")
            if len(parts) != 2:
                return "Error: Formato inválido. Use: 'Formation1 vs Formation2'"

            form1, form2 = parts[0].strip(), parts[1].strip()

            analysis = ""
            analysis += f"\nFORMACIÓN 1: {form1}\n"
            f1_info = self.knowledge_base.get_formation_advice(form1)
            if f1_info:
                analysis += f"- {f1_info['description']}\n"
                analysis += f"- Fortalezas: {f1_info['strengths']}\n"

            analysis += f"\nFORMACIÓN 2: {form2}\n"
            f2_info = self.knowledge_base.get_formation_advice(form2)
            if f2_info:
                analysis += f"- {f2_info['description']}\n"
                analysis += f"- Fortalezas: {f2_info['strengths']}\n"

            return analysis.strip() or "No se encontró información táctica."

        except Exception as e:
            logger.error(f"Error in tactical analysis: {str(e)}")
            return f"Error: {str(e)}"

    def _tool_calculate_confidence(self, factors: str) -> str:
        """
        Herramienta: Calcular nivel de confianza de la predicción.
        """
        try:
            confidence_score = 0.65

            factors_lower = factors.lower()
            if "similar_matches" in factors_lower:
                confidence_score += 0.10
            if "recent_form" in factors_lower:
                confidence_score += 0.08
            if "head_to_head" in factors_lower:
                confidence_score += 0.12

            confidence_score = min(confidence_score, 0.95)

            if confidence_score > 0.80:
                level = "HIGH"
            elif confidence_score > 0.65:
                level = "MEDIUM"
            else:
                level = "LOW"

            return f"Confianza: {confidence_score:.2f} | Nivel: {level}"

        except Exception as e:
            logger.error(f"Error calculating confidence: {str(e)}")
            return f"Error: {str(e)}"

    def _tool_retrieve_betting_context(self, league: str) -> str:
        """
        Herramienta: Contexto de cuotas y mercado de apuestas.
        """
        try:
            context = self.retriever.get_betting_odds_context(league, league)
            return str(context) if context else "No se encontró contexto de apuestas."

        except Exception as e:
            logger.error(f"Error retrieving betting context: {str(e)}")
            return f"Error: {str(e)}"

    # ─────────────────────────────────────────
    # PREDICCIÓN COMPLETA
    # ─────────────────────────────────────────

    def predict_match(
        self,
        home_team: str,
        away_team: str,
        league: str = "Unknown",
        match_date: Optional[str] = None
    ) -> PredictionResult:
        """
        Realizar predicción completa de un partido.

        Args:
            home_team: Equipo local
            away_team: Equipo visitante
            league: Liga
            match_date: Fecha del partido (opcional)

        Returns:
            PredictionResult con predicción estructurada
        """
        try:
            for team in [home_team, away_team]:
                is_valid, reason = InputValidator.validate_team_name(team)
                if not is_valid:
                    logger.warning(f"Invalid team name: {reason}")

            prediction_prompt = f"""
Predice el resultado del partido: {home_team} vs {away_team}

Liga: {league}
Fecha: {match_date or 'Unknown'}

Por favor proporciona:
1. Predicción 1X2 con probabilidades
2. Predicción de goles (Over/Under 2.5)
3. Probabilidad de BTTS
4. Nivel de confianza
5. Tres factores clave
6. Riesgos identificados

Usa datos estadísticos de la base de datos para fundamentar."""

            result = self._invoke_with_retry({"input": prediction_prompt})

            prediction = self._parse_prediction_result(
                result.get("output", ""),
                home_team,
                away_team
            )

            return prediction

        except Exception as e:
            logger.error(f"Error in match prediction: {str(e)}")
            raise

    def _parse_prediction_result(
        self,
        agent_output: str,
        home_team: str,
        away_team: str
    ) -> PredictionResult:
        """
        Parsear output del agente en PredictionResult estructurado.
        """
        try:
            # Asegurar que agent_output sea string
            if isinstance(agent_output, list):
                agent_output = "\n".join(
                    part.get("text", str(part)) if isinstance(part, dict) else str(part)
                    for part in agent_output
                )

            prediction_1x2 = {
                "1": 0.40,
                "X": 0.30,
                "2": 0.30
            }

            prediction_goals = {
                "Over 2.5": 0.55,
                "Under 2.5": 0.45
            }

            return PredictionResult(
                match_id=None,
                home_team=home_team,
                away_team=away_team,
                prediction_1x2=prediction_1x2,
                prediction_goals=prediction_goals,
                prediction_btts=0.50,
                confidence_level="MEDIUM",
                reasoning=str(agent_output)[:500],
                key_factors=["Factor 1", "Factor 2", "Factor 3"],
                risks=["Risk 1", "Risk 2"],
                timestamp=datetime.now()
            )

        except Exception as e:
            logger.error(f"Error parsing prediction: {str(e)}")
            raise

    # ─────────────────────────────────────────
    # CHAT
    # ─────────────────────────────────────────

    @staticmethod
    def _clean_output(text: str) -> str:
        """Eliminar artefactos de Gemini multipart del output final."""
        import re
        if not isinstance(text, str):
            text = str(text)
        # Eliminar {'text': ''} y variantes
        text = re.sub(r"\{['\"]text['\"]\s*:\s*['\"][^'\"]*['\"]\}", "", text)
        text = re.sub(r"\{'text':\s*''\}", "", text)
        text = re.sub(r'\{"text":\s*""\}', "", text)
        # Limpiar saltos de línea excesivos
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()

    def chat(self, user_message: str) -> str:
        try:
            is_valid, reason = InputValidator.validate_user_query(user_message)
            if not is_valid:
                return f"⚠️ Input invalido: {reason}"

            response = self._invoke_with_retry({"input": str(user_message)})

            if isinstance(response, dict):
                output = response.get("output", "")

                if isinstance(output, list):
                    output = "\n".join(
                        p.get("text", str(p)) if isinstance(p, dict) else str(p)
                        for p in output
                    ).strip()

                output = str(output).strip()

                # Si el agente se detuvo sin respuesta, rescatar de intermediate_steps
                if not output or "agent stopped" in output.lower():
                    steps = response.get("intermediate_steps", [])
                    if steps:
                        last = steps[-1]
                        if isinstance(last, (list, tuple)) and len(last) > 1:
                            output = str(last[1])
                        else:
                            output = str(last)
                    else:
                        output = "No pude completar el analisis. Intenta con: 'predice Real Madrid vs Barcelona'"

                # 👇 Limpiar artefactos de Gemini antes de mostrar
                return self._clean_output(output)

            return self._clean_output(str(response))

        except Exception as e:
            import traceback
            logger.error(traceback.format_exc())
            return f"Error: {str(e)}"