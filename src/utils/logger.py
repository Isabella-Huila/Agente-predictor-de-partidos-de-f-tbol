"""
Logger Configuration Module
Configuración centralizada de logging con formato JSON y archivos.
"""

import logging
import logging.handlers
from pathlib import Path
from pythonjsonlogger import jsonlogger
from datetime import datetime
from typing import Optional


def get_logger(name: str) -> logging.Logger:
    """
    Obtener logger configurado para un módulo.
    
    Args:
        name: Nombre del módulo
        
    Returns:
        Logger configurado
    """
    return logging.getLogger(name)


def setup_logging(
    log_level: str = "INFO",
    log_dir: Optional[Path] = None,
    enable_json: bool = False
) -> None:
    """
    Configurar logging global de la aplicación.
    
    Args:
        log_level: Nivel de logging (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_dir: Directorio para logs (None = solo console)
        enable_json: Habilitar formato JSON en logs
    """
    
    # Crear directorio de logs si es necesario
    if log_dir:
        log_dir = Path(log_dir)
        log_dir.mkdir(parents=True, exist_ok=True)
    
    # Configurar logger root
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, log_level))
    
    # Handler para consola
    console_handler = logging.StreamHandler()
    console_handler.setLevel(getattr(logging, log_level))
    
    if enable_json:
        formatter = jsonlogger.JsonFormatter(
            fmt='%(timestamp)s %(level)s %(name)s %(message)s',
            timestamp=True
        )
    else:
        formatter = logging.Formatter(
            fmt='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
    
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)
    
    # Handler para archivo (si se especifica directorio)
    if log_dir:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        log_file = log_dir / f"agent_{timestamp}.log"
        
        file_handler = logging.handlers.RotatingFileHandler(
            log_file,
            maxBytes=10 * 1024 * 1024,  # 10 MB
            backupCount=5
        )
        file_handler.setLevel(getattr(logging, log_level))
        file_handler.setFormatter(formatter)
        root_logger.addHandler(file_handler)
        
        root_logger.info(f"Logging initialized. File: {log_file}")


# Importación de pythonjsonlogger - fallback si no está instalado
try:
    from pythonjsonlogger import jsonlogger
except ImportError:
    # Simple fallback si no está disponible
    class jsonlogger:
        class JsonFormatter(logging.Formatter):
            pass
