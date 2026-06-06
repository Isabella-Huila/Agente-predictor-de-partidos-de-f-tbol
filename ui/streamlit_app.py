"""
Streamlit Application - Football Prediction Agent
Frontend limpio e interactivo para el agente predictor.
"""

import streamlit as st
import logging
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
import sys
from pathlib import Path

# Configurar path para imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.agents.predictor_agent import PredictorAgent
from src.agents.sql_agent import SQLAgent
from src.database.connection import get_db_manager
from src.config.settings import get_settings
from src.utils.logger import setup_logging

# ==================== CONFIGURATION ====================

# Configurar logging
setup_logging(log_level="INFO")
logger = logging.getLogger(__name__)

# Streamlit page config
st.set_page_config(
    page_title="⚽ Football Prediction Agent",
    page_icon="⚽",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main {
        max-width: 1400px;
    }
    .prediction-card {
        background-color: #f0f2f6;
        padding: 20px;
        border-radius: 10px;
        border-left: 5px solid #0066cc;
        margin: 10px 0;
    }
    .confidence-high {
        color: #00cc00;
        font-weight: bold;
    }
    .confidence-medium {
        color: #ffaa00;
        font-weight: bold;
    }
    .confidence-low {
        color: #ff0000;
        font-weight: bold;
    }
    .vs-text {
        text-align: center;
        font-weight: bold;
        font-size: 24px;
        color: #666;
    }
</style>
""", unsafe_allow_html=True)

# ==================== SESSION STATE ====================

if "predictor_agent" not in st.session_state:
    st.session_state.predictor_agent = None

if "sql_agent" not in st.session_state:
    st.session_state.sql_agent = None

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

if "db_manager" not in st.session_state:
    st.session_state.db_manager = None

# ==================== INITIALIZATION ====================

@st.cache_resource
def initialize_agents():
    """Inicializar agentes (cached)."""
    try:
        predictor = PredictorAgent()
        sql = SQLAgent()
        db = get_db_manager()
        logger.info("✓ Agents initialized successfully")
        return predictor, sql, db
    except Exception as e:
        logger.error(f"Error initializing agents: {str(e)}")
        st.error(f"❌ Error inicializando agentes: {str(e)}")
        return None, None, None

# ==================== HEADER ====================

def render_header():
    """Renderizar encabezado principal."""
    col1, col2 = st.columns([0.7, 0.3])
    
    with col1:
        st.title("⚽ Football Prediction Agent")
        st.markdown("### Análisis Predictivo y Recomendaciones de Apuestas Deportivas")
    
    with col2:
        st.info(f"📊 Database: {st.session_state.db_manager.get_tables().__len__()} tablas disponibles")
        st.info("🤖 LLM: Gemini Pro + LangChain")

# ==================== SIDEBAR ====================

def render_sidebar():
    """Renderizar barra lateral con opciones."""
    with st.sidebar:
        st.header("⚙️ Configuración")
        
        page = st.radio(
            "Selecciona una opción:",
            [
                "🏠 Inicio",
                "⚽ Predicción de Partido",
                "📊 Estadísticas",
                "💬 Chat Interactivo",
                "ℹ️ Información"
            ]
        )
        
        st.divider()
        
        st.subheader("📅 Rango de Fechas")
        date_range = st.date_input(
            "Selecciona rango:",
            value=(datetime.now() - timedelta(days=30), datetime.now()),
            max_value=datetime.now()
        )
        
        st.divider()
        
        with st.expander("🔧 Opciones Avanzadas"):
            st.slider("Temperatura LLM:", 0.0, 1.0, 0.3)
            st.slider("Top K (RAG):", 1, 10, 3)
            st.toggle("Debug Mode", value=False)
        
        st.divider()
        
        col1, col2 = st.columns(2)
        with col1:
            if st.button("🔄 Reiniciar", use_container_width=True):
                st.session_state.chat_history = []
                st.rerun()
        with col2:
            if st.button("🗑️ Limpiar", use_container_width=True):
                st.cache_resource.clear()
                st.rerun()
        
        return page, date_range

# ==================== PAGE: HOME ====================

def page_home():
    """Página de inicio."""
    st.header("🏠 Bienvenido al Agente Predictor de Partidos")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("""
        ### ¿Qué es este agente?
        
        Un sistema inteligente de **análisis de fútbol y predicción de resultados**
        que utiliza:
        
        - 🗄️ **Base de datos completa**: +25,000 partidos (2008-2016)
        - 🤖 **IA avanzada**: LangChain + Gemini Pro
        - 📊 **Análisis estadístico**: Formaciones, atributos FIFA, cuotas
        - 📈 **Machine Learning**: Modelos predictivos entrenados
        - 💬 **Interfaz conversacional**: Chat natural con el agente
        """)
    
    with col2:
        st.markdown("""
        ### Capacidades
        
        ✅ Predicción de resultados (1X2)
        ✅ Análisis de goles (Over/Under 2.5)
        ✅ Predicción BTTS (Ambos Anotan)
        ✅ Análisis táctico (Formaciones)
        ✅ Estadísticas de equipos
        ✅ Historial directo
        ✅ Análisis de cuotas
        
        ### Recomendaciones
        
        ⚠️ Las predicciones son probabilísticas
        ⚠️ No garantizan resultado
        ⚠️ Usar como apoyo de análisis
        """)
    
    st.divider()
    
    st.markdown("""
    ### 📋 Información del Dataset
    
    - **Período**: 2008-2016
    - **Ligas**: 11 ligas europeas principales
    - **Partidos**: 25,000+
    - **Equipos**: 600+
    - **Jugadores**: 10,000+
    - **Eventos**: Detalles completos de cada partido
    """)
    
    st.divider()
    
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("📊 Partidos", "25,000+")
    with col2:
        st.metric("👥 Equipos", "600+")
    with col3:
        st.metric("⚡ Eventos", "500K+")

# ==================== PAGE: PREDICTION ====================

def page_prediction():
    """Página de predicción de partido."""
    st.header("⚽ Predicción de Partido")
    
    # Input form
    col1, col2 = st.columns(2)
    
    with col1:
        home_team = st.text_input(
            "🏠 Equipo Local:",
            placeholder="ej: Manchester United",
            key="home_team"
        )
    
    with col2:
        away_team = st.text_input(
            "🔴 Equipo Visitante:",
            placeholder="ej: Liverpool",
            key="away_team"
        )
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        league = st.selectbox(
            "🏆 Liga:",
            ["Premier League", "La Liga", "Serie A", "Bundesliga", "Ligue 1", "Otros"]
        )
    
    with col2:
        match_date = st.date_input("📅 Fecha del Partido:")
    
    with col3:
        home_formation = st.selectbox(
            "📐 Formación Local:",
            ["4-3-3", "3-5-2", "4-2-3-1", "5-3-2", "Desconocida"]
        )
    
    away_formation = st.selectbox(
        "📐 Formación Visitante:",
        ["4-3-3", "3-5-2", "4-2-3-1", "5-3-2", "Desconocida"]
    )
    
    st.divider()
    
    # Prediction button
    if st.button("🎯 Generar Predicción", type="primary", use_container_width=True):
        if not home_team or not away_team:
            st.error("❌ Por favor completa los nombres de ambos equipos")
        else:
            with st.spinner("🔄 Analizando datos y generando predicción..."):
                try:
                    predictor = st.session_state.predictor_agent
                    
                    if predictor is None:
                        predictor, _, _ = initialize_agents()
                        st.session_state.predictor_agent = predictor
                    
                    # Generar predicción
                    prediction = predictor.predict_match(
                        home_team=home_team,
                        away_team=away_team,
                        league=league,
                        match_date=str(match_date)
                    )
                    
                    # Mostrar resultados
                    st.success("✅ Predicción generada")
                    
                    # Card con predicción
                    col1, col2, col3 = st.columns(3)
                    
                    with col1:
                        st.markdown(f"""
                        <div class="prediction-card">
                        <h3>{home_team}</h3>
                        <p style="font-size: 20px; font-weight: bold;">
                        {prediction.prediction_1x2.get('1', 0.33):.1%}
                        </p>
                        <p>Victoria Local</p>
                        </div>
                        """, unsafe_allow_html=True)
                    
                    with col2:
                        st.markdown(f"""
                        <div class="prediction-card">
                        <h3>Empate</h3>
                        <p style="font-size: 20px; font-weight: bold;">
                        {prediction.prediction_1x2.get('X', 0.34):.1%}
                        </p>
                        <p>Resultado Igualado</p>
                        </div>
                        """, unsafe_allow_html=True)
                    
                    with col3:
                        st.markdown(f"""
                        <div class="prediction-card">
                        <h3>{away_team}</h3>
                        <p style="font-size: 20px; font-weight: bold;">
                        {prediction.prediction_1x2.get('2', 0.33):.1%}
                        </p>
                        <p>Victoria Visitante</p>
                        </div>
                        """, unsafe_allow_html=True)
                    
                    st.divider()
                    
                    # Goals prediction
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        st.markdown(f"""
                        #### 🥅 Predicción de Goles
                        - **Over 2.5**: {prediction.prediction_goals.get('Over 2.5', 0.5):.1%}
                        - **Under 2.5**: {prediction.prediction_goals.get('Under 2.5', 0.5):.1%}
                        """)
                    
                    with col2:
                        st.markdown(f"""
                        #### 🎯 Otro Análisis
                        - **BTTS**: {prediction.prediction_btts:.1%}
                        - **Confianza**: {prediction.confidence_level}
                        """)
                    
                    st.divider()
                    
                    # Key factors and reasoning
                    st.markdown("### 🔍 Análisis Detallado")
                    
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        st.markdown("#### ✅ Factores Clave:")
                        for factor in prediction.key_factors:
                            st.write(f"- {factor}")
                    
                    with col2:
                        st.markdown("#### ⚠️ Riesgos:")
                        for risk in prediction.risks:
                            st.write(f"- {risk}")
                    
                    st.divider()
                    
                    st.markdown("#### 📝 Razonamiento:")
                    st.info(prediction.reasoning)
                
                except Exception as e:
                    st.error(f"❌ Error generando predicción: {str(e)}")
                    logger.error(f"Prediction error: {str(e)}")

# ==================== PAGE: STATISTICS ====================

def page_statistics():
    """Página de estadísticas."""
    st.header("📊 Estadísticas")
    
    tab1, tab2, tab3 = st.tabs(["Equipos", "Jugadores", "Ligas"])
    
    with tab1:
        st.subheader("Estadísticas de Equipos")
        team_name = st.text_input("Ingresa nombre del equipo:")
        
        if st.button("Buscar Estadísticas"):
            if team_name:
                with st.spinner("Cargando..."):
                    try:
                        sql_agent = st.session_state.sql_agent
                        if sql_agent is None:
                            _, sql_agent, _ = initialize_agents()
                            st.session_state.sql_agent = sql_agent
                        
                        result = sql_agent.run(f"Dame estadísticas de {team_name}")
                        st.write(result)
                    except Exception as e:
                        st.error(f"Error: {str(e)}")
    
    with tab2:
        st.subheader("Estadísticas de Jugadores")
        st.write("Búsqueda de atributos FIFA de jugadores")
    
    with tab3:
        st.subheader("Estadísticas de Ligas")
        st.write("Comparativa entre ligas europeas")

# ==================== PAGE: CHAT ====================

def page_chat():
    """Página de chat interactivo."""
    st.header("💬 Chat Interactivo")
    
    st.markdown("""
    Haz preguntas al agente sobre:
    - Predicciones de partidos
    - Estadísticas de equipos
    - Comparativas de jugadores
    - Análisis tácticos
    - Cuotas y apuestas
    """)
    
    st.divider()
    
    # Chat history
    for message in st.session_state.chat_history:
        with st.chat_message(message["role"]):
            st.write(message["content"])
    
    # User input
    user_input = st.chat_input("Escribe tu pregunta...")
    
    if user_input:
        # Agregar mensaje del usuario
        st.session_state.chat_history.append({
            "role": "user",
            "content": user_input
        })
        
        with st.chat_message("user"):
            st.write(user_input)
        
        # Generar respuesta
        with st.chat_message("assistant"):
            with st.spinner("🤔 Pensando..."):
                try:
                    predictor = st.session_state.predictor_agent
                    
                    if predictor is None:
                        predictor, _, _ = initialize_agents()
                        st.session_state.predictor_agent = predictor
                    
                    response = predictor.chat(user_input)
                    
                    st.session_state.chat_history.append({
                        "role": "assistant",
                        "content": response
                    })
                    
                    st.write(response)
                
                except Exception as e:
                    error_msg = f"❌ Error: {str(e)}"
                    st.error(error_msg)
                    logger.error(f"Chat error: {str(e)}")

# ==================== PAGE: INFO ====================

def page_info():
    """Página de información."""
    st.header("ℹ️ Información del Sistema")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("""
        ### 🏗️ Arquitectura
        
        **Backend:**
        - Python 3.9+
        - LangChain 0.1.13
        - SQLAlchemy
        
        **Base de Datos:**
        - SQLite (European Soccer Database)
        - 11 ligas europeas
        - 2008-2016
        
        **LLM:**
        - Google Gemini 1.5 Pro
        - Temperature: 0.3
        - Max tokens: 2048
        """)
    
    with col2:
        st.markdown("""
        ### 🚀 Features
        
        ✅ SQL Agent para consultas
        ✅ Predictor Agent con RAG
        ✅ Knowledge Base táctico
        ✅ Validadores de seguridad
        ✅ Modelo ML (Random Forest)
        ✅ Chat conversacional
        
        ### 📚 Documentación
        
        Ver `README.md` para detalles técnicos
        """)
    
    st.divider()
    
    if st.button("🔍 Verificar Conexión BD"):
        try:
            db = st.session_state.db_manager
            if db is None:
                _, _, db = initialize_agents()
                st.session_state.db_manager = db
            
            is_healthy = db.health_check()
            if is_healthy:
                st.success("✅ Conexión a BD correcta")
            else:
                st.error("❌ Error en conexión a BD")
        except Exception as e:
            st.error(f"❌ Error: {str(e)}")

# ==================== MAIN ====================

def main():
    """Función principal."""
    # Inicializar agentes
    st.session_state.predictor_agent, st.session_state.sql_agent, st.session_state.db_manager = initialize_agents()
    
    # Renderizar header
    render_header()
    
    # Renderizar sidebar
    page, date_range = render_sidebar()
    
    # Renderizar página seleccionada
    if page == "🏠 Inicio":
        page_home()
    elif page == "⚽ Predicción de Partido":
        page_prediction()
    elif page == "📊 Estadísticas":
        page_statistics()
    elif page == "💬 Chat Interactivo":
        page_chat()
    elif page == "ℹ️ Información":
        page_info()

if __name__ == "__main__":
    main()
