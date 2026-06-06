# 🔐 GUÍA DE BUENAS PRÁCTICAS - Football Prediction Agent

## Tabla de Contenidos

1. [Seguridad](#seguridad)
2. [Manejo de Excepciones](#manejo-de-excepciones)
3. [Optimización de Prompts](#optimización-de-prompts)
4. [Performance](#performance)
5. [Testing](#testing)
6. [Deployment](#deployment)

---

## 🔐 Seguridad

### 1. Prevención de SQL Injection

#### ❌ NUNCA Hagas Esto
```python
# INSEGURO - Concatenación directa
user_input = "'; DROP TABLE teams; --"
query = f"SELECT * FROM teams WHERE name = '{user_input}'"
```

#### ✅ SIEMPRE Haz Esto
```python
# SEGURO - Parámetros
query = "SELECT * FROM teams WHERE name = :name LIMIT 100"
results = db_manager.execute_query(query, {"name": user_input})

# SEGURO - Query Builder
builder = QueryBuilder()
query, params = (builder
    .select("teams")
    .add_filter("team_long_name", "LIKE", user_input)
    .build(table="teams"))
```

### 2. Validación de Entrada en Múltiples Capas

```python
# Capa 1: Tamaño
if len(user_input) > MAX_LENGTH:
    return error

# Capa 2: Caracteres válidos
if not re.match(ALLOWED_PATTERN, user_input):
    return error

# Capa 3: Patrones sospechosos
if SQLValidator.contains_injection_pattern(user_input):
    return error

# Capa 4: Parámetrización
query = build_safe_query(user_input)
```

### 3. Manejo de Credenciales

```python
# ❌ NUNCA
api_key = "sk-1234567890"
db_password = "admin123"

# ✅ SIEMPRE
from src.config.settings import get_settings

settings = get_settings()
api_key = settings.google_api_key  # Desde .env
db_password = settings.db_password  # Desde .env
```

### 4. Whitelist vs Blacklist

```python
# ❌ Blacklist - Inseguro
DANGEROUS_KEYWORDS = ["DROP", "DELETE"]  # ¿Qué nos falta?

# ✅ Whitelist - Seguro
ALLOWED_TABLES = {
    "teams", "matches", "players", "events", "odds"
}

# Validar
if table_name not in ALLOWED_TABLES:
    raise ValueError(f"Tabla no permitida")
```

### 5. Logging Seguro

```python
# ❌ Expone credenciales
logger.debug(f"API Key: {settings.google_api_key}")

# ✅ Oculta datos sensibles
logger.debug(f"API Key: {settings.google_api_key[:10]}...")
```

---

## 🔥 Manejo de Excepciones

### 1. Jerarquía de Excepciones

```python
try:
    result = predictor.predict_match(home, away)
except ValueError as e:
    # Error de validación del usuario
    logger.warning(f"User input error: {e}")
    return {"error": "Input inválido", "details": str(e)}
except ConnectionError as e:
    # Error de conexión a BD
    logger.error(f"Database error: {e}")
    return {"error": "Error de conexión", "fallback": use_cached_result()}
except Exception as e:
    # Error inesperado
    logger.critical(f"Unexpected error: {e}")
    raise
```

### 2. Graceful Degradation

```python
def predict_match(home, away):
    """Predicción con fallback."""
    try:
        # Intentar predicción completa
        return full_prediction(home, away)
    except LLMError:
        logger.warning("LLM unavailable, using ML model")
        # Fallback a modelo ML
        return ml_model_prediction(home, away)
    except Exception:
        logger.warning("All methods failed, using baseline")
        # Fallback a predicción baseline
        return baseline_prediction()
```

### 3. Retry Logic con Backoff

```python
from tenacity import retry, stop_after_attempt, wait_exponential

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10)
)
def call_llm_with_retry(prompt):
    """Reintentar con backoff exponencial."""
    return llm.invoke(prompt)
```

### 4. Validación de Respuesta

```python
def process_llm_response(response):
    """Validar respuesta del LLM."""
    if not response:
        raise ValueError("Empty response from LLM")
    
    if not isinstance(response, dict):
        raise TypeError(f"Expected dict, got {type(response)}")
    
    required_fields = ["prediction_1x2", "confidence"]
    for field in required_fields:
        if field not in response:
            raise ValueError(f"Missing field: {field}")
    
    return response
```

### 5. Context Manager para Recursos

```python
# ✅ CORRECTO
with db_manager.get_session() as session:
    result = session.query(Match).filter(...).all()
    # Commit automático
# Session cierra automáticamente

# ❌ INCORRECTO
session = db_manager.session_factory()
result = session.query(Match).filter(...).all()
# ¿Quién hace commit? ¿Y si falla?
```

---

## 🎯 Optimización de Prompts

### 1. Estructura Ganadora de Prompts

```python
# ESTRUCTURA: Role + Context + Task + Format + Examples

prompt = f"""
[ROLE]
Eres un experto analista de fútbol con experiencia en predicción.

[CONTEXT]
Estás analizando un partido entre {home_team} vs {away_team}.
Datos disponibles:
- Últimos 5 partidos
- Historial directo
- Atributos FIFA
- Cuotas de apuestas

[TASK]
Proporciona una predicción de resultado con:
1. Probabilidades 1X2
2. Over/Under 2.5
3. BTTS
4. Nivel de confianza
5. Razonamiento basado en datos

[FORMAT]
Responde en JSON:
{{
    "prediction_1x2": {{"1": 0.40, "X": 0.30, "2": 0.30}},
    "confidence": "MEDIUM",
    "reasoning": "..."
}}

[EXAMPLES]
Ejemplo exitoso:
- Input: Barcelona vs Real Madrid
- Output: 1 (60%), X (25%), 2 (15%)
"""
```

### 2. Few-Shot Learning

```python
# Proporcionar ejemplos de predicciones correctas

examples = [
    {{
        "input": "Bayern vs Schalke",
        "context": {{
            "home_form": "excellent",
            "away_form": "poor",
            "h2h": "Bayern dominance"
        }},
        "output": {{
            "prediction": "1",
            "probability": 0.85,
            "confidence": "HIGH"
        }}
    }},
    # ... más ejemplos
]

prompt = f"""
Basándote en estos ejemplos exitosos:
{json.dumps(examples)}

Predice el resultado de: {new_match}
"""
```

### 3. Chain-of-Thought Prompting

```python
prompt = f"""
Analiza paso a paso:

PASO 1: Evalúa la forma reciente
- {home_team}: {home_form_data}
- {away_team}: {away_form_data}

PASO 2: Analiza el historial directo
- Victorias local: X%
- Victorias visitante: Y%

PASO 3: Considera factores tácticos
- Formación local: {home_formation}
- Formación visitante: {away_formation}

PASO 4: Integra cuotas de mercado
- Cuota 1: {odds_1}
- Cuota 2: {odds_2}

PASO 5: Proporciona predicción final
Probabilidades: ...
Confianza: ...
"""
```

### 4. Temperature & Top-K Tuning

```python
# Para análisis determinista (predicciones)
llm_predictor = ChatGoogleGenerativeAI(
    temperature=0.3,      # Más determinista
    top_k=5,             # Top-K más bajo = menos variación
)

# Para análisis creativo (explicaciones)
llm_explainer = ChatGoogleGenerativeAI(
    temperature=0.7,      # Más creativo
    top_k=20,            # Top-K más alto = más variación
)
```

### 5. Prompt Injection Prevention

```python
# ❌ INSEGURO - El usuario puede inyectar instrucciones
prompt = f"Predice el resultado de: {user_input}"

# ✅ SEGURO - Input separado de instrucciones
prompt_template = PromptTemplate(
    input_variables=["match"],
    template="""Predice el resultado de: {match}
    
INSTRUCCIONES FIJAS:
- Solo responde en JSON
- Incluye confianza
- Justifica con datos
"""
)

# Sanitizar input antes de insertar
safe_match = sanitize_string(user_input)
prompt = prompt_template.format(match=safe_match)
```

---

## ⚡ Performance

### 1. Caching Estratégico

```python
from functools import lru_cache
import streamlit as st

# Nivel 1: Función pura (LRU Cache)
@lru_cache(maxsize=128)
def get_team_stats(team_id: int):
    return expensive_calculation(team_id)

# Nivel 2: Streamlit Cache
@st.cache_resource
def initialize_agents():
    return PredictorAgent()  # Solo inicializa una vez

# Nivel 3: Caché en BD
class CachedQuery:
    def __init__(self, ttl=3600):
        self.cache = {}
        self.ttl = ttl
    
    def get(self, key):
        if key in self.cache:
            timestamp, value = self.cache[key]
            if time.time() - timestamp < self.ttl:
                return value
        return None
```

### 2. Query Optimization

```python
# ❌ LENTO - N+1 queries
teams = db.query(Team).all()
for team in teams:
    matches = db.query(Match).filter(Match.home_team_id == team.id).all()

# ✅ RÁPIDO - Single query con join
matches = (db.query(Match)
    .join(Team)
    .filter(Team.league_id == league_id)
    .all())

# ✅ MÁS RÁPIDO - Índices
# CREATE INDEX idx_matches_teams ON matches(home_team_id, away_team_id)
```

### 3. Batch Processing

```python
# ❌ LENTO - Procesar uno a uno
for user_id in user_ids:
    predict_match(user_id)

# ✅ RÁPIDO - Batch
batch_size = 100
for i in range(0, len(user_ids), batch_size):
    batch = user_ids[i:i+batch_size]
    predictions = batch_predict(batch)
```

### 4. Async Processing

```python
import asyncio

async def predict_all_matches(matches):
    """Predicciones paralelas."""
    tasks = [
        predict_match_async(home, away)
        for home, away in matches
    ]
    return await asyncio.gather(*tasks)

# Uso
results = asyncio.run(predict_all_matches(match_list))
```

---

## 🧪 Testing

### 1. Test Pyramid

```
        /\
       /  \  E2E Tests (5%)
      /____\
     /      \
    /  Unit  \  Integration Tests (15%)
   / Tests   \
  /____      \\  Unit Tests (80%)
 /____________\
```

### 2. Test Examples

```python
# Unit Test
def test_query_builder_safe():
    builder = QueryBuilder()
    query, params = builder.build("teams")
    assert "DROP" not in query.upper()

# Integration Test
def test_db_to_prediction():
    db_manager = get_db_manager()
    predictor = PredictorAgent()
    
    result = predictor.predict_match("Manchester", "Liverpool")
    assert result.prediction_1x2["1"] > 0

# E2E Test
def test_full_user_flow():
    # Usuario abre app
    # Ingresa teams
    # Obtiene predicción
    # Verifica formato
    pass
```

### 3. Mocking para Pruebas

```python
from unittest.mock import Mock, patch

@patch('src.agents.predictor_agent.ChatGoogleGenerativeAI')
def test_predictor_with_mock_llm(mock_llm):
    mock_llm.invoke.return_value = "1 con 70% confianza"
    
    predictor = PredictorAgent()
    result = predictor.predict_match("A", "B")
    
    assert result is not None
    mock_llm.invoke.assert_called_once()
```

---

## 🚀 Deployment

### 1. Deployment Checklist

```bash
# ✅ Pre-deployment
- [ ] Tests pasan: pytest
- [ ] Linting pasa: pylint src/
- [ ] .env configurado
- [ ] Base de datos disponible
- [ ] Logs habilitados
- [ ] Health checks pasan

# ✅ Deployment
- [ ] Código en control de versiones
- [ ] Imagen Docker construida
- [ ] Variab les de entorno en secretos
- [ ] Base de datos migrada
- [ ] Reverse proxy configurado

# ✅ Post-deployment
- [ ] Monitoring habilitado
- [ ] Alertas configuradas
- [ ] Backups automáticos
- [ ] Logs centralizados
```

### 2. Production Settings

```python
# .env para producción
DEBUG=false
LOG_LEVEL=WARNING  # Solo errores/warnings
MEMORY_TYPE=conversation_summary  # Optimizar memoria
AGENT_TIMEOUT=60  # Timeout más largo
LLM_TEMPERATURE=0.2  # Más determinista

# .env para desarrollo
DEBUG=true
LOG_LEVEL=DEBUG
MEMORY_TYPE=conversation_buffer
AGENT_TIMEOUT=30
LLM_TEMPERATURE=0.3
```

### 3. Monitoring & Observability

```python
import time
import logging

logger = logging.getLogger(__name__)

def monitor_prediction(func):
    """Decorator para monitorizar predicciones."""
    def wrapper(*args, **kwargs):
        start_time = time.time()
        try:
            result = func(*args, **kwargs)
            duration = time.time() - start_time
            
            logger.info(f"Prediction successful in {duration:.2f}s")
            return result
        except Exception as e:
            logger.error(f"Prediction failed: {e}")
            raise
    return wrapper

@monitor_prediction
def predict_match(home, away):
    return ...
```

---

## 📊 Métricas de Éxito

| Métrica | Objetivo | Actual |
|---------|----------|--------|
| Precision de Predicción | > 55% | ? |
| Uptime | > 99% | ? |
| Latencia Predicción | < 5s | ? |
| Error Rate | < 1% | ? |
| User Satisfaction | > 4/5 | ? |

---

## 🎓 Recursos de Aprendizaje

- **LangChain**: https://python.langchain.com/
- **SQL Injection**: https://owasp.org/www-community/attacks/SQL_Injection
- **Prompt Engineering**: https://platform.openai.com/docs/guides/prompt-engineering
- **Testing Python**: https://docs.pytest.org/
- **SQLAlchemy**: https://docs.sqlalchemy.org/

---

**Última actualización**: 2026-06-05
**Mantener este documento actualizado con nuevas lecciones aprendidas.**
