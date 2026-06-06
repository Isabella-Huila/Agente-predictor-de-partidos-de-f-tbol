"""
Main Entry Point
Punto de entrada para ejecutar el agente interactivo.
"""

import sys
import logging
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from src.config.settings import get_settings
from src.utils.logger import setup_logging
from src.agents.predictor_agent import PredictorAgent
from src.database.connection import get_db_manager


def main():
    """Función principal - Interfaz CLI interactiva."""
    
    # Setup
    settings = get_settings()
    setup_logging(log_level=settings.log_level)
    logger = logging.getLogger(__name__)
    
    logger.info("=" * 60)
    logger.info(f"🚀 {settings.app_name} v{settings.app_version}")
    logger.info("=" * 60)
    
    try:
        # Verificar BD
        logger.info("🔍 Verificando conexión a base de datos...")
        db_manager = get_db_manager()
        
        if not db_manager.health_check():
            logger.error("❌ No se pudo conectar a la base de datos")
            sys.exit(1)
        
        tables = db_manager.get_tables()
        logger.info(f"✓ Conexión exitosa. Tablas disponibles: {len(tables)}")
        logger.info(f"  Tablas: {', '.join(tables)}")
        
        # Inicializar agente
        logger.info("\n🤖 Inicializando agente predictor...")
        predictor = PredictorAgent()
        logger.info("✓ Agente predictor inicializado")
        
        # Menu principal
        print("\n" + "=" * 60)
        print("⚽ AGENTE PREDICTOR DE PARTIDOS DE FÚTBOL")
        print("=" * 60)
        print("\nOpciones disponibles:")
        print("1. 🎯 Predecir partido")
        print("2. 💬 Chat interactivo")
        print("3. 📊 Ver estadísticas")
        print("4. 🏆 Ligas disponibles")
        print("5. 🚀 Usar interfaz web (Streamlit)")
        print("6. ❌ Salir")
        print("=" * 60)
        
        while True:
            choice = input("\nSelecciona opción (1-6): ").strip()
            
            if choice == "1":
                predict_match(predictor)
            elif choice == "2":
                chat_mode(predictor)
            elif choice == "3":
                show_statistics(db_manager)
            elif choice == "4":
                show_leagues(db_manager)
            elif choice == "5":
                print("\n🚀 Iniciando interfaz web Streamlit...")
                print("Ejecuta: streamlit run ui/streamlit_app.py")
                break
            elif choice == "6":
                print("\n👋 ¡Hasta luego!")
                break
            else:
                print("❌ Opción inválida")
        
    except Exception as e:
        logger.error(f"❌ Error: {str(e)}")
        sys.exit(1)


def predict_match(predictor: PredictorAgent):
    """Modo predicción de partido."""
    print("\n" + "-" * 40)
    print("PREDICCIÓN DE PARTIDO")
    print("-" * 40)
    
    home_team = input("Equipo local (ej: Manchester United): ").strip()
    away_team = input("Equipo visitante (ej: Liverpool): ").strip()
    league = input("Liga (ej: Premier League): ").strip() or "Unknown"
    
    if not home_team or not away_team:
        print("❌ Debes ingresar ambos equipos")
        return
    
    print("\n⏳ Procesando predicción...")
    
    try:
        prediction = predictor.predict_match(
            home_team=home_team,
            away_team=away_team,
            league=league
        )
        
        print("\n✅ PREDICCIÓN GENERADA")
        print("-" * 40)
        print(f"Partido: {prediction.home_team} vs {prediction.away_team}")
        print(f"\n1X2:")
        print(f"  Victoria Local (1): {prediction.prediction_1x2.get('1', 0):.1%}")
        print(f"  Empate (X): {prediction.prediction_1x2.get('X', 0):.1%}")
        print(f"  Victoria Visitante (2): {prediction.prediction_1x2.get('2', 0):.1%}")
        print(f"\nGoles:")
        print(f"  Over 2.5: {prediction.prediction_goals.get('Over 2.5', 0):.1%}")
        print(f"  Under 2.5: {prediction.prediction_goals.get('Under 2.5', 0):.1%}")
        print(f"\nBTTS: {prediction.prediction_btts:.1%}")
        print(f"Confianza: {prediction.confidence_level}")
        print(f"\nRazonamiento: {prediction.reasoning}")
        
    except Exception as e:
        print(f"❌ Error: {str(e)}")


def chat_mode(predictor: PredictorAgent):
    """Modo chat interactivo."""
    print("\n" + "-" * 40)
    print("CHAT INTERACTIVO")
    print("-" * 40)
    print("Escribe tus preguntas sobre fútbol, predicciones, etc.")
    print("Escribe 'salir' para terminar.")
    print("-" * 40)
    
    while True:
        user_input = input("\n🧑 Tú: ").strip()
        
        if user_input.lower() == "salir":
            break
        
        if not user_input:
            continue
        
        print("🤖 Agente: ", end="", flush=True)
        
        try:
            response = predictor.chat(user_input)
            print(response)
        except Exception as e:
            print(f"❌ Error: {str(e)}")


def show_statistics(db_manager):
    """Mostrar estadísticas."""
    print("\n" + "-" * 40)
    print("ESTADÍSTICAS")
    print("-" * 40)
    
    team_name = input("Nombre del equipo: ").strip()
    
    if not team_name:
        print("❌ Ingresa un nombre de equipo")
        return
    
    try:
        query = f"""
        SELECT 
            t.team_long_name,
            COUNT(m.id) as total_matches,
            ROUND(AVG(CASE WHEN m.home_team_id = t.id THEN m.home_team_goal ELSE m.away_team_goal END), 2) as avg_goals_for,
            ROUND(AVG(CASE WHEN m.home_team_id = t.id THEN m.away_team_goal ELSE m.home_team_goal END), 2) as avg_goals_against
        FROM teams t
        LEFT JOIN matches m ON (m.home_team_id = t.id OR m.away_team_id = t.id)
        WHERE LOWER(t.team_long_name) LIKE LOWER('%{team_name}%')
        GROUP BY t.id
        """
        
        results = db_manager.execute_query(query)
        
        if results:
            for row in results:
                print(f"\n✅ Equipo: {row.get('team_long_name')}")
                print(f"   Partidos: {row.get('total_matches')}")
                print(f"   Goles promedio (favor): {row.get('avg_goals_for')}")
                print(f"   Goles promedio (contra): {row.get('avg_goals_against')}")
        else:
            print(f"❌ Equipo no encontrado: {team_name}")
    
    except Exception as e:
        print(f"❌ Error: {str(e)}")


def show_leagues(db_manager):
    """Mostrar ligas disponibles."""
    print("\n" + "-" * 40)
    print("LIGAS DISPONIBLES")
    print("-" * 40)
    
    try:
        query = "SELECT DISTINCT name FROM leagues ORDER BY name"
        results = db_manager.execute_query(query)
        
        if results:
            for i, row in enumerate(results, 1):
                print(f"{i}. {row.get('name')}")
        else:
            print("❌ No hay ligas disponibles")
    
    except Exception as e:
        print(f"❌ Error: {str(e)}")


if __name__ == "__main__":
    main()
