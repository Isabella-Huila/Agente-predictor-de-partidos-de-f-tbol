#!/bin/bash
# ==========================================
# Football Prediction Agent - Setup Script
# ==========================================

echo "🚀 Iniciando configuración del Agente Predictor..."
echo "=================================================="

# Detectar el sistema operativo
if [[ "$OSTYPE" == "msys" || "$OSTYPE" == "cygwin" ]]; then
    echo "🪟 Sistema: Windows"
    VENV_ACTIVATE="venv\\Scripts\\activate"
elif [[ "$OSTYPE" == "linux-gnu" ]]; then
    echo "🐧 Sistema: Linux"
    VENV_ACTIVATE="venv/bin/activate"
elif [[ "$OSTYPE" == "darwin"* ]]; then
    echo "🍎 Sistema: macOS"
    VENV_ACTIVATE="venv/bin/activate"
fi

# Paso 1: Crear virtual environment
echo ""
echo "📦 Paso 1: Creando entorno virtual..."
python -m venv venv
source $VENV_ACTIVATE

# Paso 2: Actualizar pip
echo ""
echo "⬆️ Paso 2: Actualizando pip..."
pip install --upgrade pip setuptools wheel

# Paso 3: Instalar dependencias
echo ""
echo "📚 Paso 3: Instalando dependencias..."
pip install -r requirements.txt

# Paso 4: Configurar .env
echo ""
echo "⚙️ Paso 4: Configurando .env..."
if [ -f .env ]; then
    echo "✓ .env ya existe"
else
    cp .env.example .env
    echo "✓ .env creado desde .env.example"
    echo ""
    echo "⚠️  IMPORTANTE: Edita .env y añade tu GOOGLE_API_KEY"
    echo "   nano .env  (Linux/Mac) o notepad .env (Windows)"
fi

# Paso 5: Crear estructura de directorios
echo ""
echo "📁 Paso 5: Creando directorios necesarios..."
mkdir -p logs data models

# Paso 6: Verificar base de datos
echo ""
echo "🔍 Paso 6: Verificando base de datos..."
if [ -f database.sqlite ]; then
    size=$(du -h database.sqlite | cut -f1)
    echo "✓ database.sqlite encontrada ($size)"
else
    echo "❌ database.sqlite NO encontrada"
    echo "   Asegúrate de tener el archivo en el directorio raíz"
fi

echo ""
echo "=================================================="
echo "✅ Configuración completada"
echo ""
echo "Próximos pasos:"
echo "1. Edita .env y configura GOOGLE_API_KEY"
echo "2. Inicia el agente CLI: python main.py"
echo "3. O inicia Streamlit: streamlit run ui/streamlit_app.py"
echo ""
echo "Más información en README.md"
echo "=================================================="
