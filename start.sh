#!/usr/bin/env bash
set -e

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$ROOT_DIR/backend"
FRONTEND_DIR="$ROOT_DIR/frontend"

echo "=================================================="
echo "  KingStudy AI — Démarrage (Linux / macOS)"
echo "=================================================="

command -v python3 >/dev/null 2>&1 || { echo "Erreur : python3 est requis."; exit 1; }
command -v node >/dev/null 2>&1 || { echo "Erreur : Node.js est requis."; exit 1; }
command -v npm >/dev/null 2>&1 || { echo "Erreur : npm est requis."; exit 1; }

# 1. Environnement virtuel Python
if [ ! -d "$BACKEND_DIR/.venv" ]; then
  echo "Création de l'environnement virtuel Python..."
  python3 -m venv "$BACKEND_DIR/.venv" || python3 -m venv --without-pip "$BACKEND_DIR/.venv"
fi

# 2. Dépendances Backend
if ! "$BACKEND_DIR/.venv/bin/python" -c "import fastapi" >/dev/null 2>&1; then
  read -r -p "Installer les dépendances Python du backend ? [O/n] " ans
  if [[ -z "$ans" || "$ans" =~ ^[OoYy]$ ]]; then
    "$BACKEND_DIR/.venv/bin/pip" install -r "$BACKEND_DIR/requirements.txt"
  fi
fi

# 3. Dépendances Frontend
if [ ! -d "$FRONTEND_DIR/node_modules" ]; then
  read -r -p "Installer les dépendances Node.js du frontend ? [O/n] " ans
  if [[ -z "$ans" || "$ans" =~ ^[OoYy]$ ]]; then
    (cd "$FRONTEND_DIR" && npm install)
  fi
fi

# 4. Vérification Ollama & DB
if command -v ollama >/dev/null 2>&1; then
  echo "Ollama détecté."
else
  echo "Ollama non détecté (vous pouvez utiliser llama.cpp GGUF ou LM Studio)."
fi

(cd "$BACKEND_DIR" && PYTHONPATH=. "$BACKEND_DIR/.venv/bin/python" "$ROOT_DIR/scripts/check_env.py")

# 5. Lancement Backend + Frontend
echo "Démarrage du backend FastAPI sur http://127.0.0.1:8000 ..."
(cd "$BACKEND_DIR" && PYTHONPATH=. "$BACKEND_DIR/.venv/bin/uvicorn" app.main:app --host 127.0.0.1 --port 8000) &
BACK_PID=$!

echo "Démarrage du frontend Vite sur http://127.0.0.1:5173 ..."
(cd "$FRONTEND_DIR" && npm run dev) &
FRONT_PID=$!

trap "kill $BACK_PID $FRONT_PID 2>/dev/null || true" EXIT

echo ""
echo "KingStudy AI est prêt !"
echo "  -> Interface Web : http://localhost:5173"
echo "  -> API Swagger   : http://127.0.0.1:8000/docs"
echo "Appuyez sur Ctrl+C pour arrêter."
wait
