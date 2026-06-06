# Arquitectura Técnica Detallada - Football Prediction Agent

## Tabla de Contenidos

1. [Flujo de Información](#flujo-de-información)
2. [Componentes Detallados](#componentes-detallados)
3. [Patrones de Diseño](#patrones-de-diseño)
4. [Manejo de Errores](#manejo-de-errores)
5. [Optimizaciones](#optimizaciones)

---

## Flujo de Información

### Caso de Uso: Predicción de Partido

```
┌──────────────────────────────────────────────────────────────────┐
│ 1. USUARIO INGRESA SOLICITUD                                      │
│    "¿Qué resultado esperas en Manchester vs Liverpool?"           │
└────────────────────────────┬─────────────────────────────────────┘
                             │
┌────────────────────────────▼─────────────────────────────────────┐
│ 2. VALIDACIÓN DE ENTRADA                                          │
│    - InputValidator.validate_user_query()                         │
│    - Length check, character sanitization                         │
└────────────────────────────┬─────────────────────────────────────┘
                             │
┌────────────────────────────▼─────────────────────────────────────┐
│ 3. ROUTING AL AGENTE APROPIADO                                    │
│    - PredictorAgent.predict_match() o .chat()                     │
└────────────────────────────┬─────────────────────────────────────┘
                             │
┌────────────────────────────▼─────────────────────────────────────┐
│ 4. RECUPERACIÓN DE DATOS (RAG)                                    │
│    RAGRetriever.retrieve_team_context():                          │
│    - Ejecuta SQL seguro para estadísticas                         │
│    - Obtiene últimos 5 partidos                                   │
│    - Calcula forma reciente                                       │
│    - Historial directo                                            │
└────────────────────────────┬─────────────────────────────────────┘
                             │
┌────────────────────────────▼─────────────────────────────────────┐
│ 5. CONTEXTO TÁCTICO                                               │
│    FootballKnowledgeBase.get_all_knowledge_summary():             │
│    - Formaciones comunes                                          │
│    - Estilos de juego                                             │
│    - Factores de predicción                                       │
│    - Conceptos tácticos                                           │
└────────────────────────────┬─────────────────────────────────────┘
                             │
┌────────────────────────────▼─────────────────────────────────────┐
│ 6. CONSTRUCCIÓN DE PROMPT PARA LLM                                │
│    - Información de equipos                                       │
│    - Contexto táctico                                             │
│    - Instrucciones específicas                                    │
└────────────────────────────┬─────────────────────────────────────┘
                             │
┌────────────────────────────▼─────────────────────────────────────┐
│ 7. INVOCACIÓN DEL LLM (Gemini 1.5 Pro)                            │
│    - ReAct Agent ejecuta reasoning                                │
│    - Utiliza SQL Agent tool para queries                          │
│    - Utiliza Tactical Analysis tool                               │
└────────────────────────────┬─────────────────────────────────────┘
                             │
┌────────────────────────────▼─────────────────────────────────────┐
│ 8. GENERACIÓN DE PREDICCIÓN                                       │
│    PredictionResult:                                              │
│    - Probabilidades 1X2                                           │
│    - Over/Under 2.5                                               │
│    - BTTS                                                         │
│    - Nivel de confianza                                           │
│    - Razonamiento                                                 │
└────────────────────────────┬─────────────────────────────────────┘
                             │
┌────────────────────────────▼─────────────────────────────────────┐
│ 9. RENDERIZACIÓN DE RESPUESTA                                     │
│    - Interfaz Streamlit o CLI                                     │
│    - Formato visual atractivo                                     │
│    - Histórico en chat                                            │
└──────────────────────────────────────────────────────────────────┘
```

---

## Componentes Detallados

### 1. Settings & Configuration (Pydantic)

**Ventajas de Pydantic:**
- Validación automática de tipos
- Carga desde `.env` automática
- Singleton pattern con `@lru_cache`
- Type hints y documentación integrada

```python
@lru_cache()
def get_settings() -> Settings:
    """Singleton - evita múltiples cargas"""
    return Settings()

# Usar en todo el proyecto
settings = get_settings()
```

### 2. Database Layer Architecture

#### 2.1 Connection Manager

```
┌─────────────────────────────────────┐
│ DatabaseManager (SQLite Pool)       │
├─────────────────────────────────────┤
│ - SQLAlchemy Engine                 │
│ - StaticPool (local SQLite)         │
│ - Context managers                  │
└─────────────────────────────────────┘
         │
         ├─ get_session()    [Context Manager]
         ├─ execute_query()  [Params seguros]
         ├─ get_tables()     [Introspección]
         └─ health_check()   [Verificación]
```

#### 2.2 Query Builder (SQL Injection Prevention)

```python
# ✅ SEGURO
builder = QueryBuilder()
query, params = (builder
    .select("teams", ["id", "team_long_name"])
    .add_filter("team_long_name", "LIKE", user_input)
    .build())

# Resultado:
# Query: SELECT id, team_long_name FROM teams WHERE team_long_name LIKE :param_1 LIMIT 100
# Params: {'param_1': user_input}  <- Parámetro escapeado
```

### 3. Agent Architecture (LangChain ReAct)

#### 3.1 SQL Agent Flow

```
Input: "Dame estadísticas de Manchester"
   │
   ▼
[LLM Reasoning]
   "Necesito: SELECT ... FROM teams WHERE name LIKE 'Manchester%'"
   │
   ▼
[Tool Selection]
   ✓ query_team_stats (selected)
   │
   ▼
[Tool Execution]
   - Validate input
   - Build safe query
   - Execute with parameters
   │
   ▼
[Result Formatting]
   Return structured data
   │
   ▼
Output: "Manchester United ha jugado 380 partidos..."
```

#### 3.2 Predictor Agent Flow

```
Input: "¿Resultado Manchester vs Liverpool?"
   │
   ▼
[LLM Analysis]
   Retrieves: team_context, historical_data, tactical_matchup
   │
   ▼
[Tools Execution]
   1. retrieve_team_context() → Estadísticas
   2. retrieve_historical_data() → H2H
   3. analyze_tactical_matchup() → Formaciones
   4. calculate_confidence() → Nivel confianza
   │
   ▼
[Aggregation & Reasoning]
   LLM sintetiza información
   │
   ▼
Output: PredictionResult(probabilities, confidence, reasoning)
```

### 4. RAG (Retrieval-Augmented Generation)

#### 4.1 Knowledge Base Estructura

```
FootballKnowledgeBase
├── Tactical Formations
│   ├── 4-3-3: Defensiva equilibrada
│   ├── 3-5-2: Versátil moderna
│   ├── 4-2-3-1: Ofensiva moderna
│   └── 5-3-2: Defensiva conservadora
│
├── Playing Styles
│   ├── Possession-based (Tiki-taka)
│   ├── Counter-attacking
│   ├── High Press
│   └── Organized Defense
│
├── Match Factors
│   ├── Home Advantage (3-5%)
│   ├── Recent Form (15-20%)
│   ├── Player Injuries (5-15%)
│   ├── Tactical Matchup (10-15%)
│   └── Motivation (5-10%)
│
└── Betting Concepts
    ├── 1X2 (Resultado)
    ├── Over/Under
    ├── BTTS
    ├── Handicap
    └── Correct Score
```

#### 4.2 Retriever Query Examples

```python
# Contexto de equipo
context = retriever.retrieve_team_context("Manchester United", "Liverpool")
# Retorna: Estadísticas, forma reciente, H2H

# Odds Context
odds_ctx = retriever.get_betting_odds_context("Premier League")
# Retorna: Cuotas promedio 1X2, Over/Under, BTTS
```

### 5. Prediction Model (ML Layer)

```python
PredictionModel
├── Feature Extraction
│   ├── Team Ratings
│   ├── Recent Form
│   ├── Goals Differential
│   ├── Head-to-Head Advantage
│   └── Field Advantage
│
├── Random Forest Classifier
│   ├── 100 estimators
│   ├── Max depth: 10
│   └── Predice: 0=Away, 1=Draw, 2=Home
│
└── Post-Processing
    ├── Goals Prediction (Over/Under)
    ├── BTTS Probability
    └── Confidence Calibration
```

---

## Patrones de Diseño

### 1. Singleton Pattern

```python
@lru_cache()
def get_settings() -> Settings:
    """Garantiza una única instancia"""
    return Settings()

@lru_cache()
def get_db_manager() -> DatabaseManager:
    """Reutiliza conexión a BD"""
    settings = get_settings()
    return DatabaseManager(settings.database_url)
```

### 2. Context Manager Pattern

```python
with db_manager.get_session() as session:
    # Transacción automática
    result = session.query(Team).filter(...).all()
    # Commit/Rollback automático
```

### 3. Tool Pattern (LangChain)

```python
Tool(
    name="query_team_stats",
    description="Obtener estadísticas de equipo",
    func=self._query_team_stats
)
```

### 4. Strategy Pattern (Predicción)

```python
# Diferentes estrategias de predicción
- PredictionModel (ML)
- SQL Historical Data (Estadístico)
- LLM Reasoning (IA)
# Se combinan en PredictorAgent
```

---

## Manejo de Errores

### 1. Niveles de Logging

```python
logger.debug("Detalles de desarrollo")
logger.info("✓ Operación exitosa")
logger.warning("⚠️ Precaución")
logger.error("✗ Error procesable")
logger.critical("❌ Error fatal")
```

### 2. Exception Handling Strategies

```python
# Strategy 1: Try-Except específico
try:
    result = predictor.predict_match(...)
except ValueError as e:
    logger.error(f"Input inválido: {e}")
    return default_prediction

# Strategy 2: Context Manager
with db_manager.get_session() as session:
    # Rollback automático en error
    ...

# Strategy 3: Validación previa
is_valid, reason = InputValidator.validate_user_query(query)
if not is_valid:
    return f"Error: {reason}"
```

### 3. Fallback Mechanisms

```python
# Si API de LLM falla
try:
    response = llm.invoke(prompt)
except Exception:
    logger.warning("LLM API failed, using default model")
    response = prediction_model.predict_fallback()
```

---

## Optimizaciones

### 1. Query Optimization

```python
# ❌ Ineficiente: N queries
for team in teams:
    stats = db.query(f"SELECT ... FROM teams WHERE id={team}")

# ✅ Eficiente: 1 query
query = f"SELECT ... FROM teams WHERE id IN ({teams})"
```

### 2. Caching Strategies

```python
@cache_resource
def initialize_agents():
    """Evita reinicializar en cada sesión Streamlit"""
    return PredictorAgent()

@lru_cache(maxsize=128)
def get_settings():
    """Cachea settings"""
    return Settings()
```

### 3. Async Considerations

```python
# Futures para operaciones paralelas
from concurrent.futures import ThreadPoolExecutor

executor = ThreadPoolExecutor(max_workers=4)
futures = [
    executor.submit(sql_agent.run, query1),
    executor.submit(sql_agent.run, query2),
]
results = [f.result() for f in futures]
```

### 4. Memory Management

```python
# Limitar historial de chat
ConversationBufferMemory(
    max_token_limit=2000,  # Limitar tokens
    return_messages=True
)

# Limpiar session state periódicamente
if len(session_state.chat_history) > 100:
    session_state.chat_history = session_state.chat_history[-50:]
```

---

## Security Best Practices

### 1. Input Validation Layers

```
Usuario Input
    │
    ▼ [Tamaño máximo]
    ├─ check_max_length()
    │
    ▼ [Caracteres válidos]
    ├─ check_allowed_chars()
    │
    ▼ [Patrones sospechosos]
    ├─ check_injection_patterns()
    │
    ▼ [Whitelist]
    ├─ check_whitelist()
    │
    ▼ [Query Builder]
    └─ parameterize_safely()
```

### 2. SQLite Pragma for Security

```python
# Habilitar foreign keys
cursor.execute("PRAGMA foreign_keys=ON")

# Check integrity
cursor.execute("PRAGMA integrity_check")
```

### 3. Environment Secrets

```python
# ❌ Nunca
api_key = "sk-1234567890"

# ✅ Siempre
api_key = os.getenv("GOOGLE_API_KEY")
```

---

## Performance Metrics

### Query Performance

| Query | Time | Rows |
|-------|------|------|
| team_stats | ~50ms | 1 |
| head_to_head | ~80ms | 1 |
| recent_matches | ~60ms | 5 |
| odds_analysis | ~100ms | 1 |

### Agent Performance

| Operation | Time | Notes |
|-----------|------|-------|
| SQL Agent | 200-500ms | Incluye LLM |
| Predictor Agent | 1-3s | Incluye RAG + LLM |
| Full Prediction | 2-5s | Análisis completo |

---

## Deployment Checklist

- [ ] `.env` configurado con `GOOGLE_API_KEY`
- [ ] `database.sqlite` disponible
- [ ] Dependencias instaladas: `pip install -r requirements.txt`
- [ ] Health check pasado: `db_manager.health_check()`
- [ ] Tests ejecutados: `pytest tests/`
- [ ] Logs habilitados: `setup_logging()`
- [ ] Modelos ML entrenados o cargados
- [ ] SSL/TLS para producción (si aplica)

---

## Métricas de Éxito

1. **Precisión de Predicciones**: > 55% en resultados 1X2
2. **Disponibilidad**: > 99% uptime
3. **Latencia**: < 5s para predicción completa
4. **Satisfacción de Usuario**: Predicciones fundamentadas y confiables

---

## Referencias Técnicas

- **LangChain**: https://python.langchain.com/
- **SQLAlchemy**: https://docs.sqlalchemy.org/
- **Streamlit**: https://streamlit.io/
- **Pydantic**: https://docs.pydantic.dev/
- **Google Gemini**: https://ai.google.dev/

---

**Última actualización**: 2026-06-05
**Versión**: 1.0.0
