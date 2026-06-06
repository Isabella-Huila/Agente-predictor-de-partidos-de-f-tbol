@echo off
REM ==========================================
REM Football Prediction Agent - Setup Script
REM ==========================================

echo.
echo 🚀 Iniciando configuracion del Agente Predictor...
echo ==================================================

REM Paso 1: Crear virtual environment
echo.
echo 📦 Paso 1: Creando entorno virtual...
python -m venv venv
call venv\Scripts\activate.bat

REM Paso 2: Actualizar pip
echo.
echo ⬆️ Paso 2: Actualizando pip...
pip install --upgrade pip setuptools wheel

REM Paso 3: Instalar dependencias
echo.
echo 📚 Paso 3: Instalando dependencias...
pip install -r requirements.txt

REM Paso 4: Configurar .env
echo.
echo ⚙️ Paso 4: Configurando .env...
if exist .env (
    echo ✓ .env ya existe
) else (
    copy .env.example .env
    echo ✓ .env creado desde .env.example
    echo.
    echo ⚠️  IMPORTANTE: Edita .env y añade tu GOOGLE_API_KEY
    echo    Abre: .env (con tu editor de texto)
)

REM Paso 5: Crear estructura de directorios
echo.
echo 📁 Paso 5: Creando directorios necesarios...
if not exist logs mkdir logs
if not exist data mkdir data
if not exist models mkdir models

REM Paso 6: Verificar base de datos
echo.
echo 🔍 Paso 6: Verificando base de datos...
if exist database.sqlite (
    for %%A in (database.sqlite) do set size=%%~zA
    echo ✓ database.sqlite encontrada
) else (
    echo ❌ database.sqlite NO encontrada
    echo    Asegúrate de tener el archivo en el directorio raiz
)

echo.
echo ==================================================
echo ✅ Configuracion completada
echo.
echo Proximos pasos:
echo 1. Edita .env y configura GOOGLE_API_KEY
echo 2. Inicia el agente CLI: python main.py
echo 3. O inicia Streamlit: streamlit run ui\streamlit_app.py
echo.
echo Mas informacion en README.md
echo ==================================================
pause
