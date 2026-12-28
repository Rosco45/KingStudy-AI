@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0"

echo ==================================================
echo   KingStudy AI - Demarrage (Windows 10 / 11)
echo ==================================================

where python >nul 2>&1 || (echo Erreur: Python est requis. & pause & exit /b 1)
where node >nul 2>&1 || (echo Erreur: Node.js est requis. & pause & exit /b 1)

if not exist "backend\.venv" (
    echo Creation de l'environnement virtuel Python...
    python -m venv backend\.venv
)

backend\.venv\Scripts\python.exe -c "import fastapi" >nul 2>&1
if errorlevel 1 (
    set /p INSTALL_PY="Installer les dependances Python du backend ? [O/n] "
    if /i "!INSTALL_PY!"=="" set INSTALL_PY=O
    if /i "!INSTALL_PY!"=="O" (
        backend\.venv\Scripts\pip.exe install -r backend\requirements.txt
    )
)

if not exist "frontend\node_modules" (
    set /p INSTALL_JS="Installer les dependances Node.js du frontend ? [O/n] "
    if /i "!INSTALL_JS!"=="" set INSTALL_JS=O
    if /i "!INSTALL_JS!"=="O" (
        pushd frontend && npm install && popd
    )
)

where ollama >nul 2>&1 && (echo Ollama detecte.) || (echo Ollama non detecte - llama.cpp GGUF ou LM Studio utilisables.)

pushd backend
set PYTHONPATH=.
.venv\Scripts\python.exe ..\scripts\check_env.py
start "KingStudy Backend" cmd /k ".venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000"
popd

pushd frontend
start "KingStudy Frontend" cmd /k "npm run dev"
popd

echo.
echo KingStudy AI est lance !
echo   - Interface Web : http://localhost:5173
echo   - API Swagger   : http://127.0.0.1:8000/docs
pause
