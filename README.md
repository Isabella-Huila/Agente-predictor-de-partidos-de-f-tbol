# Agente Predictor de Partidos de Fútbol y Analista Deportivo

## 📋 Descripción del Proyecto

Sistema **inteligente multi-agente** basado en **LangChain** y **Gemini Pro** que predice resultados de partidos de fútbol y proporciona análisis deportivo interactivo mediante chat.

**Dataset**: European Soccer Database (2008-2016, 25,000+ partidos, 11 ligas europeas)

---

## 🚀 Inicio Rápido

### Instalación

```bash
# 1. Clonar o descargar el proyecto
cd Agente-predictor-de-partidos-de-fútbol

# 2. Crear entorno virtual
python -m venv venv
source venv/bin/activate  # Windows: venv\\Scripts\\activate

# 3. Instalar dependencias
pip install -r requirements.txt

# 4. Configurar variables de entorno
cp .env.example .env
# Editar .env y agregar GOOGLE_API_KEY
```

### Uso

```bash
# Opción 1: CLI interactivo
python main.py

# Opción 2: Interfaz web Streamlit
streamlit run ui/streamlit_app.py

# Opción 3: Para desarrollo
python -m pytest tests/
```

---

## 🏗️ Arquitectura del Sistema

```
┌─────────────────────────────────────────────────────────────┐
│                    INTERFAZ DE USUARIO                       │
│  ┌──────────────────┐  ┌──────────────────┐  ┌────────────┐ │
│  │  Streamlit App   │  │   Chainlit App   │  │  CLI Tool  │ │
│  └──────────────────┘  └──────────────────┘  └────────────┘ │
└─────────────────────────────────────────────────────────────┘
                              △
                              │
┌─────────────────────────────────────────────────────────────┐
│                    CAPA DE ORQUESTACIÓN                      │
│  ┌──────────────────────────────────────────────────────┐   │
│  │           Predictor Agent (LangChain)                │   │
│  │  - Coordina SQL Agent, RAG y razonamiento           │   │
│  │  - Gestiona memoria de conversación                 │   │
│  └──────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
                              △
                    ┌─────────┼─────────┐
                    │         │         │
        ┌───────────▽───┐  ┌──▽──────────┐  ┌────────────────┐
        │  SQL Agent    │  │ Knowledge   │  │ RAG Retriever  │
        │ (React Tool)  │  │ Base + Llm  │  │ + Embeddings   │
        └───────────────┘  └─────────────┘  └────────────────┘
                    │         │         │
                    └─────────┼─────────┘
                              │
        ┌─────────────────────▼──────────────────────┐
        │     SQLAlchemy + SQLite Database           │
        │  ┌──────────────┐  ┌──────────────────┐   │
        │  │  Matches     │  │  Teams/Players   │   │
        │  │  Events      │  │  Attributes      │   │
        │  │  Odds        │  │  Formations      │   │
        │  └──────────────┘  └──────────────────┘   │
        └──────────────────────────────────────────┘
```

### Componentes Clave

#### 1. **SQL Agent** (`src/agents/sql_agent.py`)
- Interpreta queries en lenguaje natural
- Accede a la BD de forma segura
- Tools: team_stats, head_to_head, recent_matches, odds_analysis

#### 2. **Predictor Agent** (`src/agents/predictor_agent.py`)
- Coordina análisis para predicciones
- Integra RAG con contexto táctico
- Calcula confianza y proporciona razonamiento

#### 3. **RAG (Retrieval-Augmented Generation)**
- **Knowledge Base**: Formaciones, estilos de juego, conceptos tácticos
- **Retriever**: Busca información relevante del dataset
- Proporciona contexto al LLM

#### 4. **Database Layer** (`src/database/`)
- **ConnectionManager**: Pool de conexiones SQLite
- **QueryBuilder**: Constructor seguro de queries (previene SQL injection)
- Whitelist de tablas y columnas

#### 5. **Security & Validation** (`src/utils/`)
- **SQLValidator**: Detecta patrones de SQL injection
- **InputValidator**: Sanitiza entrada del usuario
- Logger centralizado

---

## 📊 Estructura de Carpetas

```
Agente-predictor-de-partidos-de-fútbol/
│
├── src/
│   ├── __init__.py
│   ├── config/
│   │   ├── settings.py           # Configuración (Pydantic)
│   │   └── prompts.py            # Prompts optimizados para IA
│   ├── database/
│   │   ├── connection.py         # Gestor de conexiones
│   │   └── queries.py            # Constructor de queries seguras
│   ├── agents/
│   │   ├── sql_agent.py          # Agente SQL con LangChain
│   │   └── predictor_agent.py    # Agente predictor
│   ├── rag/
│   │   ├── knowledge_base.py     # Base de conocimiento táctico
│   │   └── retriever.py          # Sistema RAG
│   ├── models/
│   │   └── prediction_model.py   # Modelo ML (Random Forest)
│   └── utils/
│       ├── logger.py             # Logging centralizado
│       └── validators.py         # Validadores de seguridad
│
├── ui/
│   ├── streamlit_app.py          # Interfaz web (Streamlit)
│   └── chainlit_app.py           # Interfaz chat (Chainlit)
│
├── tests/
│   └── test_agent.py             # Tests unitarios
│
├── database.sqlite               # Base de datos (25GB)
├── requirements.txt              # Dependencias Python
├── .env.example                  # Ejemplo de configuración
├── main.py                       # Punto de entrada CLI
├── README.md                     # Este archivo
└── architecture.md               # Documentación técnica detallada

```

---

## 🔐 Seguridad: Prevención de SQL Injection

### Método 1: Parámetros Seguros
```python
# ✅ SEGURO - Uso de parámetros
query = "SELECT * FROM teams WHERE team_long_name = :team_name"
results = db_manager.execute_query(query, {"team_name": user_input})

# ❌ INSEGURO - String concatenation
query = f"SELECT * FROM teams WHERE team_long_name = '{user_input}'"
```

### Método 2: Whitelist
```python
# Solo permite tablas y columnas validadas
TABLE_COLUMNS = {
    "teams": ["id", "team_long_name", "team_short_name", ...],
    "matches": ["id", "date", "home_team_id", ...],
}
```

### Método 3: Validación de Entrada
```python
from src.utils.validators import SQLValidator, InputValidator

# Validar query
is_safe, risk_level, reason = SQLValidator.validate_query_safety(query)

# Validar input del usuario
is_valid, reason = InputValidator.validate_team_name(team_name)
```

---

## 🧠 Prompt Engineering & Razonamiento

### Prompts Optimizados

**System Prompt (Agente SQL)**:
```
Eres un SQL EXPERT especializado en base de datos de fútbol.

INSTRUCCIONES DE SEGURIDAD:
1. SOLO ejecuta queries SELECT
2. VALIDA SIEMPRE los nombres de tablas y columnas
3. Usa PREPARED STATEMENTS implícitamente
4. Implementa LIMIT en resultados
```

**System Prompt (Predictor)**:
```
Eres un EXPERTO ANALISTA DE FÚTBOL con capacidades predictivas.

INSTRUCCIONES CRÍTICAS:
1. SIEMPRE utiliza datos históricos
2. CONSULTA LA BASE DE DATOS antes de predicciones
3. Presenta predicciones con INTERVALO DE CONFIANZA
4. JUSTIFICA CADA PREDICCIÓN con estadísticas
5. Identifica FACTORES CLAVE
```

### Few-Shot Learning
El agente aprende de ejemplos históricos de predicciones exitosas incluidos en los prompts.

---

## 🎯 LLM: Recomendación Gemini 1.5 Pro

### ¿Por qué Gemini 1.5 Pro?

| Criterio | Gemini 1.5 Pro | GPT-4o | Características |
|----------|---|---|---|
| **Ventana de contexto** | 2M tokens | 128K tokens | ✅ Gemini permite análisis de datasets completos |
| **Razonamiento matemático** | Excelente | Muy bueno | ✅ Ambos buenos, Gemini es eficiente |
| **Costo** | $$ | $$$ | ✅ Gemini más económico para producción |
| **Velocidad** | Rápido | Muy rápido | Similar |
| **Especialización fútbol** | Buena | Buena | Similar |

**Recomendación**: Usar **Gemini 1.5 Pro** por ventana de contexto + economía

---

## 📈 Ejemplos de Uso

### Ejemplo 1: Predicción Directa
```python
from src.agents.predictor_agent import PredictorAgent

predictor = PredictorAgent()

prediction = predictor.predict_match(
    home_team="Manchester United",
    away_team="Liverpool",
    league="Premier League"
)

print(f"Local: {prediction.prediction_1x2['1']:.1%}")
print(f"Visitante: {prediction.prediction_1x2['2']:.1%}")
print(f"Confianza: {prediction.confidence_level}")
```

### Ejemplo 2: Chat Interactivo
```python
predictor = PredictorAgent()

response = predictor.chat(
    "¿Qué probabilidad tiene Manchester vs Liverpool en Premier?"
)
print(response)
```

### Ejemplo 3: Estadísticas SQL
```python
from src.agents.sql_agent import SQLAgent

sql_agent = SQLAgent()

result = sql_agent.run(
    "Dame estadísticas de Liverpool en últimas 5 temporadas"
)
print(result)
```

---

## 🚀 Deployment

### Docker
```dockerfile
FROM python:3.9-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["streamlit", "run", "ui/streamlit_app.py"]
```

```bash
docker build -t football-agent .
docker run -p 8501:8501 football-agent
```

### Producción (Gunicorn)
```bash
gunicorn -w 4 -b 0.0.0.0:8000 main:app
```

---

## ⚠️ Limitaciones y Consideraciones

1. **Datos históricos**: Dataset termina en 2016 (requiere actualización)
2. **Lesiones/Transferencias**: No se contemplan en el modelo actual
3. **Cambios de técnico**: No se modelan cambios tácticos importantes
4. **Sesgo de datos**: Ligas europeas principalmente
5. **Cuotas**: Requieren API en tiempo real para mejores predicciones

---

## 🤝 Mantenimiento y Mejoras Futuras

### Mejoras Corto Plazo
- [ ] Integración con API de cuotas en tiempo real
- [ ] Modelo ML más sofisticado (XGBoost, Neural Networks)
- [ ] Base de conocimiento expandida con eventos recientes
- [ ] Soporte para múltiples idiomas

### Mejoras Largo Plazo
- [ ] Fine-tuning de LLM con datos de fútbol
- [ ] Integración de video análisis
- [ ] Predicción de mercado de apuestas
- [ ] Sistema de recomendaciones personalizado

---

## 📝 Licencia

Proyecto académico de fin de curso. Uso libre para fines educativos.

---

## 👨‍💻 Autor

**Arquitecto de Software Senior en IA**
Diseñado con mejores prácticas de desarrollo seguro y escalable.

---

## 📞 Soporte

Para problemas técnicos:
1. Revisar logs en `logs/`
2. Ejecutar health check: `python main.py` → opción 5
3. Verificar `.env` está correctamente configurado
4. Revisar `architecture.md` para detalles técnicos avanzados
