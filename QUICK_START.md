# ⚡ QUICK START - Agente Predictor de Partidos

## 🚀 Inicio en 5 Minutos

### Opción A: Windows

```batch
# 1. Abrir PowerShell o Command Prompt en el directorio del proyecto
cd "ruta\al\proyecto"

# 2. Ejecutar script de configuración
setup.bat

# 3. Editar .env y agregar Google API Key
notepad .env

# 4. Ejecutar (CLI)
python main.py

# O ejecutar (Web)
streamlit run ui\streamlit_app.py
```

### Opción B: Linux/Mac

```bash
# 1. Terminal en el directorio del proyecto
cd /ruta/al/proyecto

# 2. Ejecutar script de configuración
bash setup.sh

# 3. Editar .env
nano .env  # o vim .env

# 4. Ejecutar (CLI)
python main.py

# O ejecutar (Web)
streamlit run ui/streamlit_app.py
```

---

## ⚙️ Configuración (.env)

```bash
# Obtener tu API Key de Google:
# 1. Ir a https://ai.google.dev/
# 2. Click en "Get API Key"
# 3. Crear nuevo proyecto
# 4. Copiar API Key

# Editar .env
GOOGLE_API_KEY=tu-api-key-aqui
```

---

## 💻 Primeras Predicciones

### CLI Interactivo

```
⚽ AGENTE PREDICTOR DE PARTIDOS DE FÚTBOL
================================================

Opciones disponibles:
1. 🎯 Predecir partido
2. 💬 Chat interactivo
3. 📊 Ver estadísticas
4. 🏆 Ligas disponibles
5. 🚀 Usar interfaz web (Streamlit)
6. ❌ Salir

Selecciona opción (1-6): 1

PREDICCIÓN DE PARTIDO
----------------------------------------
Equipo local (ej: Manchester United): Manchester United
Equipo visitante (ej: Liverpool): Liverpool
Liga (ej: Premier League): Premier League

⏳ Procesando predicción...

✅ PREDICCIÓN GENERADA
----------------------------------------
Partido: Manchester United vs Liverpool

1X2:
  Victoria Local (1): 45.3%
  Empate (X): 28.2%
  Victoria Visitante (2): 26.5%

Goles:
  Over 2.5: 62.1%
  Under 2.5: 37.9%

BTTS: 54.3%
Confianza: MEDIUM

Razonamiento: ...
```

### Web (Streamlit)

1. Abre navegador: `http://localhost:8501`
2. Selecciona "⚽ Predicción de Partido"
3. Ingresa equipos
4. Click en "Generar Predicción"
5. ¡Listo! Visualización interactiva

---

## 🧪 Verificar Instalación

```bash
# Health check
python -c "from src.database.connection import get_db_manager; db = get_db_manager(); print('✓ DB OK' if db.health_check() else '✗ DB Error')"

# Verificar agentes
python -c "from src.agents.predictor_agent import PredictorAgent; print('✓ Agentes OK')"

# Ejecutar tests
pytest tests/ -v
```

---

## 📁 Estructura del Proyecto

```
Agente-predictor/
├── src/
│   ├── config/          # ⚙️ Configuración
│   ├── database/        # 🗄️ Base de datos
│   ├── agents/          # 🤖 Agentes IA
│   ├── rag/             # 📚 RAG System
│   ├── models/          # 🧠 ML Models
│   └── utils/           # 🔧 Utilidades
├── ui/
│   └── streamlit_app.py # 🌐 Web Interface
├── database.sqlite      # 📊 Datos (313MB)
├── main.py              # 🚀 Punto de entrada
├── requirements.txt     # 📦 Dependencias
├── .env                 # 🔑 Configuración
├── README.md            # 📖 Documentación
└── tests/               # 🧪 Tests
```

---

## 🎯 Casos de Uso Comunes

### Caso 1: Predecir Partido Específico

```python
from src.agents.predictor_agent import PredictorAgent

predictor = PredictorAgent()

result = predictor.predict_match(
    home_team="Manchester United",
    away_team="Liverpool",
    league="Premier League"
)

print(f"Predicción 1: {result.prediction_1x2['1']:.1%}")
print(f"Confianza: {result.confidence_level}")
```

### Caso 2: Obtener Estadísticas

```python
from src.agents.sql_agent import SQLAgent

sql_agent = SQLAgent()

# Consult en lenguaje natural
response = sql_agent.run(
    "¿Cuál es el promedio de goles de Manchester United?"
)
print(response)
```

### Caso 3: Chat Interactivo

```python
from src.agents.predictor_agent import PredictorAgent

predictor = PredictorAgent()

# Múltiples turnos de conversación
response1 = predictor.chat("¿Qué équipo es mejor, Manchester o Liverpool?")
response2 = predictor.chat("¿Y en defensa?")
response3 = predictor.chat("Predice el resultado de su derbi")
```

---

## ⚠️ Troubleshooting

### Error: "No module named 'langchain'"

```bash
# Reinstalar dependencias
pip install --force-reinstall -r requirements.txt
```

### Error: "GOOGLE_API_KEY not found"

```bash
# Verificar .env
cat .env  # Linux/Mac
type .env # Windows

# Verificar que GOOGLE_API_KEY está presente
# Si no, editar y agregar
```

### Error: "database.sqlite not found"

```bash
# Verificar que el archivo está en el directorio raíz
ls database.sqlite  # Linux/Mac
dir database.sqlite # Windows

# Si no existe, descargar de Drive/Repositorio
```

### Error: "ConnectionError" en BD

```bash
# Verificar que la BD no está corrupta
python -c "from src.database.connection import get_db_manager; print(get_db_manager().get_tables())"

# Si falla, verificar tamaño
ls -lh database.sqlite  # Linux/Mac
dir database.sqlite     # Windows
```

---

## 📊 Ejemplos de Predicciones

### Predicción Confiada (HIGH)

```
Match: Bayern Munich vs Schalke
Prediction 1: 85%
Prediction X: 10%
Prediction 2: 5%
Confidence: HIGH
Reasoning: Bayern in excellent form (8W), Schalke struggling. 
Home advantage significant. Head-to-head heavily favors Bayern.
```

### Predicción Moderada (MEDIUM)

```
Match: Liverpool vs Everton
Prediction 1: 55%
Prediction X: 30%
Prediction 2: 15%
Confidence: MEDIUM
Reasoning: Similar form. Local derby unpredictability. 
Comparable team strength. Home advantage limited by tension.
```

### Predicción Baja (LOW)

```
Match: Team A vs Team B
Prediction 1: 40%
Prediction X: 35%
Prediction 2: 25%
Confidence: LOW
Reasoning: Limited historical data. Unfamiliar teams.
Lacking recent form information.
```

---

## 🔗 Recursos

- 📖 **README.md** - Documentación completa
- 🏗️ **architecture.md** - Detalles técnicos
- 🔒 **BEST_PRACTICES.md** - Seguridad y optimización
- 📊 **EXECUTIVE_SUMMARY.md** - Resumen ejecutivo
- 🧪 **tests/** - Ejemplos de tests

---

## 💡 Tips & Tricks

### 1. Usar Streamlit en localhost personalizado

```bash
streamlit run ui/streamlit_app.py --server.port 8000
```

### 2. Modo Debug

```bash
# En .env
DEBUG=true
LOG_LEVEL=DEBUG
```

### 3. Limpiar caché de Streamlit

```bash
streamlit cache clear
```

### 4. Predicciones en batch

```python
matches = [
    ("Manchester", "Liverpool"),
    ("Chelsea", "Arsenal"),
    ("City", "United"),
]

for home, away in matches:
    result = predictor.predict_match(home, away)
    print(f"{home} vs {away}: {result.prediction_1x2['1']:.1%}")
```

---

## 🎓 Próximos Pasos

1. **Lee README.md** para entender la arquitectura
2. **Explora architecture.md** para detalles técnicos
3. **Revisa BEST_PRACTICES.md** para seguridad
4. **Ejecuta tests**: `pytest tests/ -v`
5. **Haz tus propias predicciones** y valida resultados

---

## ✅ Checklist de Instalación

- [ ] Python 3.9+ instalado
- [ ] Proyecto descargado
- [ ] `.env` configurado con GOOGLE_API_KEY
- [ ] `database.sqlite` presente
- [ ] `setup.sh` o `setup.bat` ejecutado
- [ ] Dependencias instaladas (`pip install -r requirements.txt`)
- [ ] Health check pasado (`python -c "...")
- [ ] Primera predicción exitosa

---

## 🚀 ¡Listo para Usar!

¿Preguntas? Revisa la documentación o ejecuta:

```bash
python main.py  # Para ayuda interactiva
```

**Happy Predicting! ⚽🤖**
