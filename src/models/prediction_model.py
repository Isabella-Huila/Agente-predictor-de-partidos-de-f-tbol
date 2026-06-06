"""
Prediction Model Module
Modelo de aprendizaje automático para validación de predicciones.
"""

import logging
from typing import Dict, List, Tuple, Any
import numpy as np
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestClassifier
import pickle
from pathlib import Path

logger = logging.getLogger(__name__)


class PredictionModel:
    """
    Modelo ML para apoyo en predicciones de fútbol.
    Utiliza Random Forest para clasificación de resultados.
    """

    def __init__(self, model_path: str = "models/prediction_model.pkl"):
        """
        Inicializar modelo.
        
        Args:
            model_path: Ruta del modelo serializado
        """
        self.model_path = Path(model_path)
        self.model = None
        self.scaler = StandardScaler()
        self._load_or_create_model()

    def _load_or_create_model(self) -> None:
        """Cargar modelo existente o crear uno nuevo."""
        if self.model_path.exists():
            try:
                with open(self.model_path, 'rb') as f:
                    self.model = pickle.load(f)
                logger.info(f"✓ Model loaded from {self.model_path}")
            except Exception as e:
                logger.warning(f"Could not load model: {str(e)}. Creating new one.")
                self._create_new_model()
        else:
            self._create_new_model()

    def _create_new_model(self) -> None:
        """Crear modelo Random Forest nuevo."""
        self.model = RandomForestClassifier(
            n_estimators=100,
            max_depth=10,
            random_state=42,
            n_jobs=-1,
            verbose=0
        )
        logger.info("✓ New Random Forest model created")

    def extract_features(
        self,
        home_team_rating: float,
        away_team_rating: float,
        home_recent_form: float,
        away_recent_form: float,
        home_avg_goals: float,
        away_avg_goals: float,
        head_to_head_advantage: float,
        home_field_advantage: float = 0.5
    ) -> np.ndarray:
        """
        Extraer features para predicción.
        
        Args:
            home_team_rating: Rating FIFA del equipo local
            away_team_rating: Rating FIFA del equipo visitante
            home_recent_form: Forma reciente (0-1)
            away_recent_form: Forma reciente (0-1)
            home_avg_goals: Promedio de goles a favor
            away_avg_goals: Promedio de goles a favor
            head_to_head_advantage: Ventaja en historial directo (-1 a 1)
            home_field_advantage: Ventaja de campo (0-1)
            
        Returns:
            Array de features normalizado
        """
        features = np.array([
            home_team_rating,
            away_team_rating,
            home_team_rating - away_team_rating,  # Diferencia de rating
            home_recent_form,
            away_recent_form,
            home_recent_form - away_recent_form,  # Diferencia de forma
            home_avg_goals,
            away_avg_goals,
            home_avg_goals - away_avg_goals,  # Diferencia de goles
            head_to_head_advantage,
            home_field_advantage,
        ]).reshape(1, -1)

        return self.scaler.fit_transform(features)

    def predict_match_result(
        self,
        features: np.ndarray
    ) -> Dict[str, float]:
        """
        Predecir resultado del partido.
        
        Args:
            features: Features extraídas
            
        Returns:
            Dict con probabilidades {1, X, 2}
        """
        try:
            if self.model is None:
                logger.warning("Model not trained yet. Using default probabilities.")
                return {"1": 0.35, "X": 0.30, "2": 0.35}

            # Predecir probabilidades
            probabilities = self.model.predict_proba(features)[0]

            # Mapear a resultados (0=away_win, 1=draw, 2=home_win)
            return {
                "1": float(probabilities[2]),
                "X": float(probabilities[1]),
                "2": float(probabilities[0])
            }

        except Exception as e:
            logger.error(f"Error in prediction: {str(e)}")
            return {"1": 0.33, "X": 0.34, "2": 0.33}

    def predict_goals(
        self,
        home_avg_goals: float,
        away_avg_goals: float,
        league_avg_goals: float = 2.5
    ) -> Dict[str, float]:
        """
        Predecir goles (Over/Under 2.5).
        
        Args:
            home_avg_goals: Promedio goles local
            away_avg_goals: Promedio goles visitante
            league_avg_goals: Promedio de liga
            
        Returns:
            Dict con probabilidades {Over 2.5, Under 2.5}
        """
        try:
            # Lógica simple: si promedio es alto, más probable over
            combined_avg = (home_avg_goals + away_avg_goals) / 2

            # Regresión logística simplificada
            over_probability = 1 / (1 + np.exp(-2 * (combined_avg - league_avg_goals)))

            return {
                "Over 2.5": round(float(over_probability), 2),
                "Under 2.5": round(1 - float(over_probability), 2)
            }

        except Exception as e:
            logger.error(f"Error in goals prediction: {str(e)}")
            return {"Over 2.5": 0.50, "Under 2.5": 0.50}

    def predict_btts(
        self,
        home_avg_goals_against: float,
        away_avg_goals_against: float
    ) -> float:
        """
        Predecir BTTS (Both Teams to Score).
        
        Args:
            home_avg_goals_against: Promedio goles encajados en casa
            away_avg_goals_against: Promedio goles encajados fuera
            
        Returns:
            Probabilidad de BTTS (0-1)
        """
        try:
            # Si ambos encajan goles regularmente, probable que ambos marquen
            combined_defensive_weakness = (home_avg_goals_against + away_avg_goals_against) / 2

            # Cuanto mayor la debilidad defensiva, mayor probabilidad BTTS
            btts_probability = min(combined_defensive_weakness / 2.5, 0.85)

            return round(float(btts_probability), 2)

        except Exception as e:
            logger.error(f"Error in BTTS prediction: {str(e)}")
            return 0.50

    def save_model(self) -> None:
        """Guardar modelo entrenado."""
        try:
            self.model_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.model_path, 'wb') as f:
                pickle.dump(self.model, f)
            logger.info(f"✓ Model saved to {self.model_path}")
        except Exception as e:
            logger.error(f"Error saving model: {str(e)}")

    def train_on_sample(self, sample_matches: List[Dict[str, Any]]) -> None:
        """
        Entrenar modelo con muestra de partidos históricos.
        
        Args:
            sample_matches: Lista de partidos con features y resultados
        """
        try:
            if not sample_matches:
                logger.warning("No sample data for training")
                return

            # Extraer features y labels
            X_list = []
            y_list = []

            for match in sample_matches:
                try:
                    features = self.extract_features(
                        match.get("home_rating", 75),
                        match.get("away_rating", 75),
                        match.get("home_form", 0.5),
                        match.get("away_form", 0.5),
                        match.get("home_avg_goals", 1.5),
                        match.get("away_avg_goals", 1.5),
                        match.get("h2h_advantage", 0)
                    )
                    X_list.append(features[0])

                    # Determinar label: 0=away_win, 1=draw, 2=home_win
                    if match["home_goals"] > match["away_goals"]:
                        y_list.append(2)
                    elif match["home_goals"] == match["away_goals"]:
                        y_list.append(1)
                    else:
                        y_list.append(0)

                except Exception as e:
                    logger.warning(f"Error processing match sample: {str(e)}")
                    continue

            if X_list and y_list:
                X = np.array(X_list)
                y = np.array(y_list)

                self.model.fit(X, y)
                logger.info(f"✓ Model trained on {len(sample_matches)} matches")
                self.save_model()

        except Exception as e:
            logger.error(f"Error training model: {str(e)}")
