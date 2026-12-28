#!/usr/bin/env python3
"""Vérifie l'environnement local (Python, Node.js, Tesseract, Ollama) et initialise la DB."""

import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))


def main():
    print("=== KingStudy AI — Vérification de l'environnement ===")
    print(f"Python : {sys.version.split()[0]}")
    print(f"Node.js : {shutil.which('node') or 'NON TROUVÉ'}")
    print(f"Tesseract OCR : {shutil.which('tesseract') or 'Non installé (optionnel pour PDF scannés)'}")
    print(f"Ollama : {shutil.which('ollama') or 'Non installé (optionnel si llama.cpp ou LM Studio)'}")

    try:
        from app.db.database import init_db
        init_db()
        print("Base SQLite : initialisée avec succès.")
    except Exception as exc:
        print(f"Base SQLite : erreur ({exc})")
        sys.exit(1)


if __name__ == "__main__":
    main()
