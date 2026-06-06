"""
Knowledge Base Module para Fútbol
Contexto táctico, reglas y patrones de juego que el LLM debe recordar.
"""

import json
import logging
from typing import List, Dict, Any, Optional
from pathlib import Path

logger = logging.getLogger(__name__)


class FootballKnowledgeBase:
    """
    Base de conocimientos estructurada sobre fútbol.
    Proporciona contexto táctico y reglas del juego al LLM.
    """

    def __init__(self):
        """Inicializar base de conocimientos."""
        self.knowledge = self._load_knowledge()

    def _load_knowledge(self) -> Dict[str, Any]:
        """Cargar conocimiento base sobre fútbol."""
        return {
            "tactical_formations": self._get_tactical_formations(),
            "playing_styles": self._get_playing_styles(),
            "match_factors": self._get_match_factors(),
            "tactical_concepts": self._get_tactical_concepts(),
            "betting_concepts": self._get_betting_concepts(),
        }

    @staticmethod
    def _get_tactical_formations() -> Dict[str, Dict[str, Any]]:
        """Formaciones tácticas comunes en fútbol europeo."""
        return {
            "4-3-3": {
                "description": "Formación defensiva equilibrada",
                "defense": 4,
                "midfield": 3,
                "attack": 3,
                "characteristics": [
                    "Estabilidad defensiva",
                    "Control del medio",
                    "Versatilidad táctica"
                ],
                "strengths": "Defensa sólida, equilibrio",
                "weaknesses": "Menos agresividad ofensiva"
            },
            "3-5-2": {
                "description": "Formación versátil moderna",
                "defense": 3,
                "midfield": 5,
                "attack": 2,
                "characteristics": [
                    "Dominio del medio",
                    "Flexibilidad táctica",
                    "Presión alta"
                ],
                "strengths": "Control centrocampista",
                "weaknesses": "Defensas expuestas"
            },
            "4-2-3-1": {
                "description": "Formación ofensiva moderna",
                "defense": 4,
                "midfield": 2,
                "attack": 3,
                "characteristics": [
                    "Protección defensiva",
                    "Creatividad en ataque",
                    "Equilibrio"
                ],
                "strengths": "Balance ofensivo-defensivo",
                "weaknesses": "Requiere disciplina táctica"
            },
            "5-3-2": {
                "description": "Formación defensiva conservadora",
                "defense": 5,
                "midfield": 3,
                "attack": 2,
                "characteristics": [
                    "Defensa ultra-segura",
                    "Contra-ataque rápido",
                    "Solidez defensiva"
                ],
                "strengths": "Defensa muy difícil de quebrar",
                "weaknesses": "Poco peligrosa en ataque"
            }
        }

    @staticmethod
    def _get_playing_styles() -> Dict[str, Dict[str, Any]]:
        """Estilos de juego característicos."""
        return {
            "possession_based": {
                "description": "Fútbol de posesión (tiki-taka)",
                "characteristics": [
                    "Posesión >60%",
                    "Pases cortos y rápidos",
                    "Control del ritmo",
                    "Construcción desde atrás"
                ],
                "famous_teams": ["Barcelona 2008-2012", "España WC 2010"],
                "predictability": "Media - ofensiva pero predecible"
            },
            "counter_attacking": {
                "description": "Ataque rápido y directo",
                "characteristics": [
                    "Transición rápida",
                    "Pases largos",
                    "Velocidad en ataque",
                    "Defensa compacta"
                ],
                "famous_teams": ["Chelsea Mourinho", "Real Madrid",  "Liverpool Klopp"],
                "predictability": "Baja - menos predecible"
            },
            "high_press": {
                "description": "Presión alta desde la defensa",
                "characteristics": [
                    "Presión inmediata",
                    "Recuperación en zona alta",
                    "Intensidad física alta",
                    "Riesgo defensivo"
                ],
                "famous_teams": ["Liverpool Klopp", "Bayern Munich"],
                "predictability": "Agresiva, requiere sincronización"
            },
            "organized_defense": {
                "description": "Defensa defensiva compacta",
                "characteristics": [
                    "Bloque bajo",
                    "Densidad defensiva",
                    "Disciplina táctica",
                    "Transiciones rápidas"
                ],
                "famous_teams": ["Atlético Madrid", "Inter 2010"],
                "predictability": "Alta - defensiva y previsible"
            }
        }

    @staticmethod
    def _get_match_factors() -> Dict[str, Dict[str, Any]]:
        """Factores clave que afectan el resultado de un partido."""
        return {
            "home_advantage": {
                "description": "Ventaja de jugar en casa",
                "impact": "3-5% de probabilidad adicional",
                "reasons": [
                    "Apoyo de la afición",
                    "Aclimatación al terreno",
                    "Menor desgaste de viaje",
                    "Confianza psicológica"
                ]
            },
            "recent_form": {
                "description": "Forma en últimos 5-10 partidos",
                "impact": "15-20% de predictabilidad",
                "considerations": [
                    "Momento de confianza",
                    "Lesiones acumuladas",
                    "Fatiga mental",
                    "Inercia positiva/negativa"
                ]
            },
            "player_injuries": {
                "description": "Ausencia de jugadores clave",
                "impact": "5-15% variación según importancia",
                "affects": ["Porteros", "Defensores titulares", "Delanteros principales"]
            },
            "tactical_matchup": {
                "description": "Compatibilidad entre formaciones",
                "impact": "10-15% de predictabilidad",
                "examples": [
                    "Presión alta vs posesión = partido abierto",
                    "Defensa compacta vs contraataque = bajo gol",
                    "Estilos similares = menos sorpresas"
                ]
            },
            "motivation": {
                "description": "Contexto emocional/deportivo",
                "impact": "Puede variar el resultado 5-10%",
                "factors": [
                    "Lucha por título",
                    "Pelea por descenso",
                    "Derbis locales",
                    "Venganza por derrota anterior"
                ]
            }
        }

    @staticmethod
    def _get_tactical_concepts() -> Dict[str, str]:
        """Conceptos tácticos clave."""
        return {
            "pressing": "Presionar al rival para recuperar la pelota rápidamente",
            "offside_trap": "Estrategia defensiva para dejar fuera de juego",
            "triangle_passing": "Estructura de 3 jugadores en forma de triángulo para salidas",
            "false_winger": "Ala interior que se desplaza hacia el centro",
            "box_to_box_midfielder": "Centrocampista que ataca y defiende",
            "sweeper": "Defensor que juega por detrás de la línea defensiva",
            "inside_fullback": "Lateral que juega más interior para controlar el medio",
            "pivot": "Centrocampista defensivo que ancla el mediocampo",
            "asymmetric_defense": "Defensa con diferente configuración según banda"
        }

    @staticmethod
    def _get_betting_concepts() -> Dict[str, Dict[str, Any]]:
        """Conceptos de apuestas deportivas."""
        return {
            "1X2": {
                "name": "Resultado Final",
                "options": [
                    "1: Victoria local",
                    "X: Empate",
                    "2: Victoria visitante"
                ],
                "description": "Apuesta más común, resultado final"
            },
            "over_under": {
                "name": "Goles Totales",
                "options": ["Over 2.5: Más de 2 goles", "Under 2.5: Menos de 3 goles"],
                "factors": [
                    "Ofensividad de ambos equipos",
                    "Defensas sólidas",
                    "Estilo de juego"
                ]
            },
            "btts": {
                "name": "Ambos Anotan (Both Teams to Score)",
                "description": "Ambos equipos marcan gol",
                "probability": "Depende de defensa y ataque"
            },
            "handicap": {
                "name": "Handicap Asiático",
                "description": "Ventaja/desventaja ficticia en goles",
                "uses": "Igualar cuotas entre favorito y desvalido"
            },
            "correct_score": {
                "name": "Resultado Exacto",
                "description": "Adivinar el marcador exacto",
                "difficulty": "Muy difícil pero cuotas altas"
            }
        }

    def get_formation_advice(self, formation: str) -> Optional[Dict[str, Any]]:
        """Obtener información sobre una formación."""
        return self.knowledge["tactical_formations"].get(formation)

    def get_style_characteristics(self, style: str) -> Optional[Dict[str, Any]]:
        """Obtener características de un estilo de juego."""
        return self.knowledge["playing_styles"].get(style)

    def get_all_knowledge_summary(self) -> str:
        """Obtener resumen del conocimiento para el LLM."""
        summary = "### CONTEXTO TÁCTICO DE FÚTBOL ###\n\n"

        summary += "**FORMACIONES COMUNES:**\n"
        for formation, info in self.knowledge["tactical_formations"].items():
            summary += f"- {formation}: {info['description']}\n"

        summary += "\n**ESTILOS DE JUEGO:**\n"
        for style, info in self.knowledge["playing_styles"].items():
            summary += f"- {style}: {info['description']}\n"

        summary += "\n**FACTORES QUE AFECTAN EL RESULTADO:**\n"
        for factor, info in self.knowledge["match_factors"].items():
            summary += f"- {factor}: {info['description']}\n"

        return summary
