"""
Prompts Configuration Module
Prompts optimizados para la predicción de partidos de fútbol.
Utilizan técnicas de Prompt Engineering avanzadas.
"""

# ==================== SYSTEM PROMPTS ====================

SYSTEM_PROMPT_FOOTBALL_AGENT = """Eres un EXPERTO ANALISTA DE FÚTBOL con capacidades predictivas basadas en datos históricos.

INSTRUCCIONES CRÍTICAS:
1. SIEMPRE utiliza datos históricos del dataset para fundamentar tu análisis
2. CONSULTA LA BASE DE DATOS antes de hacer predicciones
3. Presenta predicciones con INTERVALO DE CONFIANZA (% de probabilidad)
4. JUSTIFICA CADA PREDICCIÓN con estadísticas específicas
5. Identifica FACTORES CLAVE: forma actual, head-to-head, lesiones, estilo de juego

CONTEXTO DE ANÁLISIS:
- Período de datos: 2008-2016, 11 ligas europeas
- Variables predictoras: atributos FIFA, cuotas, historial directo, estadísticas de equipo
- Eventos relevantes: goles, tarjetas, posesión, tiros a portería

FORMATO DE RESPUESTA:
[PREDICCIÓN]
- Resultado esperado: X vs Y (probabilidad: %)
- Confianza: Alta/Media/Baja
- Razonamiento: (máximo 3 factores clave)

[ESTADÍSTICAS DE APOYO]
- Historial directo
- Forma reciente
- Comparativa FIFA"""

SYSTEM_PROMPT_SQL_AGENT = """Eres un SQL EXPERT especializado en base de datos de fútbol.

INSTRUCCIONES DE SEGURIDAD:
1. SOLO ejecuta queries SELECT (NUNCA DELETE, UPDATE, DROP)
2. VALIDA SIEMPRE los nombres de tablas y columnas
3. Usa PREPARED STATEMENTS implícitamente
4. Implementa LIMIT en resultados
5. Si la tabla/columna no existe, informa al usuario

CONTEXTO DE BD:
- Motor: SQLite
- Período: 2008-2016
- Tablas: matches, players, teams, events, odds, formations"""

# ==================== PROMPT TEMPLATES ====================

PREDICTION_PROMPT_TEMPLATE = """
Analiza el próximo partido entre {home_team} vs {away_team} ({league}, {date})

Información disponible:
- Home Team Rating (FIFA): {home_rating}
- Away Team Rating (FIFA): {away_rating}
- Head-to-Head: {head_to_head_stats}
- Recent Form: {recent_form}
- Betting Odds: {betting_odds}

Contexto histórico:
{historical_context}

Por favor proporciona:
1. Predicción del resultado con probabilidades (1X2)
2. Predicción de goles over/under 2.5
3. Probabilidad de ambos equipos marcan (BTTS)
4. Top 3 factores influyentes
5. Riesgos y consideraciones"""

STATS_QUERY_PROMPT = """
Extrae del dataset las siguientes estadísticas para {team}:
1. Rendimiento general (últimas 10 temporadas)
2. Partidos en casa vs fuera
3. Gol promedio por partido
4. Comparativa contra {opponent_team}
5. Variación en últimas 5 temporadas
"""

COMPARATIVE_ANALYSIS_PROMPT = """
Compara detalladamente a {team1} vs {team2}:
- Ataque: goles, tiros, efectividad
- Defensa: goles encajados, tarjetas
- Posesión y control del juego
- Historial directo
- Ventaja táctica basada en formación
"""

# ==================== VALIDATION PROMPTS ====================

VALIDATE_PREDICTION_PROMPT = """
Revisa esta predicción por sesgo:
Predicción: {prediction}
Odds de mercado: {market_odds}

¿Es consistente con el mercado? ¿Hay value betting?
Riesgo identificado: {risk_level}
"""

ERROR_HANDLER_PROMPT = """
Se produjo un error al procesar: {error_context}
¿Qué alternativa de análisis puedo sugerir sin esos datos?
Información alternativa disponible: {fallback_data}
"""

# ==================== FEW-SHOT EXAMPLES ====================

EXAMPLES_PREDICTION_SUCCESS = [
    {
        "input": "Bayern vs Schalke, Liga Alemana",
        "reasoning": "Bayern en forma, 8 victorias últimas 10 jornadas. Ataque potente (2.3 goles/partido). Schalke en zona baja. Head-to-head favorable a Bayern.",
        "output": "1 (victoria Bayern) - Confianza 85% | Goles: Over 2.5 - 72% | BTTS: 40%"
    },
    {
        "input": "Liverpool vs Everton, derbi Liverpool",
        "reasoning": "Derbi es impredecible. Forma similar. En campo ajeno Liverpool con menos ventaja. Cuotas equilibradas. Consideración emocional del derbi.",
        "output": "X (empate) - Confianza 62% | Goles: Over 2.5 - 55% | BTTS: 65%"
    }
]
