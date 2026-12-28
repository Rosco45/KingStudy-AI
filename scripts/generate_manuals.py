"""Génère les deux manuels PDF professionnels dans KingStudy-AI/docs/ avec ReportLab."""

from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

DOCS_DIR = Path(__file__).resolve().parents[1] / "docs"
DOCS_DIR.mkdir(parents=True, exist_ok=True)

PRIMARY = colors.HexColor("#6D5DFC")
SECONDARY = colors.HexColor("#2563EB")
DARK = colors.HexColor("#0F172A")
MUTED = colors.HexColor("#475569")
LIGHT_BG = colors.HexColor("#F8FAFC")


def _build_styles():
    base = getSampleStyleSheet()
    return {
        "cover_title": ParagraphStyle(
            "CoverTitle", parent=base["Title"], fontSize=24, leading=30, textColor=PRIMARY, spaceAfter=12
        ),
        "cover_sub": ParagraphStyle(
            "CoverSub", parent=base["Normal"], fontSize=12, leading=18, textColor=MUTED, spaceAfter=20
        ),
        "h1": ParagraphStyle(
            "H1", parent=base["Heading1"], fontSize=15, leading=20, textColor=PRIMARY, spaceBefore=14, spaceAfter=8
        ),
        "h2": ParagraphStyle(
            "H2", parent=base["Heading2"], fontSize=12, leading=16, textColor=SECONDARY, spaceBefore=10, spaceAfter=5
        ),
        "body": ParagraphStyle(
            "Body", parent=base["Normal"], fontSize=10, leading=14.5, textColor=DARK, spaceAfter=6
        ),
        "bullet": ParagraphStyle(
            "Bullet", parent=base["Normal"], fontSize=10, leading=14.5, leftIndent=14, spaceAfter=4
        ),
        "code": ParagraphStyle(
            "Code",
            parent=base["Code"],
            fontSize=8.8,
            leading=12.5,
            backColor=LIGHT_BG,
            borderColor=colors.HexColor("#CBD5E1"),
            borderWidth=0.5,
            borderPadding=6,
            spaceBefore=4,
            spaceAfter=8,
        ),
    }


def _header_footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(MUTED)
    canvas.drawString(2 * cm, 1.2 * cm, "KingStudy AI — Documentation officielle")
    canvas.drawRightString(A4[0] - 2 * cm, 1.2 * cm, f"Page {doc.page}")
    canvas.restoreState()


def _add_bullets(story, items, st):
    for item in items:
        story.append(Paragraph(f"• {item}", st["bullet"]))


def _add_code(story, text, st):
    html = escape(text).replace("\n", "<br/>")
    story.append(Paragraph(html, st["code"]))


def generate_install_deploy_manual():
    out_path = DOCS_DIR / "Manuel_Installation_et_Deploiement_KingStudy_AI.pdf"
    doc = SimpleDocTemplate(
        str(out_path),
        pagesize=A4,
        rightMargin=2 * cm,
        leftMargin=2 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
        title="Manuel d'Installation et de Déploiement — KingStudy AI",
    )
    st = _build_styles()
    story = []

    # Cover
    story.append(Spacer(1, 2 * cm))
    story.append(Paragraph("KingStudy AI", st["cover_title"]))
    story.append(Paragraph("Manuel complet d'installation locale et de déploiement en ligne", st["cover_sub"]))
    story.append(
        Paragraph(
            "Ce guide détaille l'installation sur Windows, Linux et macOS, la configuration des moteurs d'IA "
            "(llama.cpp, Ollama, LM Studio, Google Gemini API), ainsi que la mise en ligne sécurisée sur GitHub, Vercel et un backend persistant.",
            st["body"],
        )
    )
    story.append(PageBreak())

    # 1. Prérequis
    story.append(Paragraph("1. Prérequis système et logiciels", st["h1"]))
    _add_bullets(
        story,
        [
            "<b>Systèmes compatibles</b> : Windows 10/11, Ubuntu/Debian Linux, macOS.",
            "<b>Python</b> : version 3.10 à 3.14 (avec support de <code>venv</code>).",
            "<b>Node.js &amp; npm</b> : Node.js 18+ et npm 9+.",
            "<b>Tesseract OCR (optionnel)</b> : nécessaire uniquement pour lire les PDF scannés (ex. sous Ubuntu : <code>sudo apt install tesseract-ocr tesseract-ocr-fra</code>).",
            "<b>Moteur IA</b> : au choix <b>llama.cpp</b> (modèle .gguf local), <b>Ollama</b>, <b>LM Studio</b>, ou <b>Google Gemini API</b> (clé Google AI Studio).",
        ],
        st,
    )

    # 2. Installation locale rapide
    story.append(Paragraph("2. Installation et démarrage en local", st["h1"]))
    story.append(Paragraph("2.1 Démarrage automatique (recommandé)", st["h2"]))
    story.append(Paragraph("Sous Linux / macOS :", st["body"]))
    _add_code(story, "chmod +x start.sh\n./start.sh", st)
    story.append(Paragraph("Sous Windows 10 / 11 : double-cliquez sur <b>start.bat</b> ou exécutez :", st["body"]))
    _add_code(story, "start.bat", st)

    story.append(Paragraph("2.2 Installation manuelle (Backend + Frontend)", st["h2"]))
    _add_code(
        story,
        "# 1. Backend FastAPI\ncd backend\npython3 -m venv .venv\nsource .venv/bin/activate   # Windows: .venv\\Scripts\\activate\npip install -r requirements.txt\nPYTHONPATH=. uvicorn app.main:app --host 127.0.0.1 --port 8000\n\n# 2. Frontend React / Vite (dans un second terminal)\ncd frontend\nnpm install\nnpm run dev",
        st,
    )
    story.append(Paragraph("L'interface est accessible sur <b>http://localhost:5173</b> et l'API Swagger sur <b>http://127.0.0.1:8000/docs</b>.", st["body"]))

    # 3. Configuration des moteurs IA
    story.append(Paragraph("3. Configuration des moteurs d'IA", st["h1"]))
    table_data = [
        ["Moteur IA", "Usage recommandé", "Configuration"],
        ["llama.cpp (GGUF)", "100 % hors ligne sans serveur", "pip install llama-cpp-python dans .venv + fichier .gguf dans data/models/"],
        ["Ollama", "Local simple avec GPU/CPU", "Installer Ollama puis : ollama pull qwen3:4b et nomic-embed-text"],
        ["LM Studio", "Interface graphique locale", "Démarrer Local Server sur http://127.0.0.1:1234/v1"],
        ["Google Gemini API", "Ultra-rapide en ligne (2-5 s)", "Clé gratuite sur aistudio.google.com + modèle gemini-2.5-flash"],
    ]
    tbl = Table(table_data, colWidths=[3.5 * cm, 4.5 * cm, 8.5 * cm])
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), PRIMARY),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT_BG]),
            ]
        )
    )
    story.append(tbl)
    story.append(Spacer(1, 8))

    # 4. Déploiement GitHub + Vercel + Backend
    story.append(Paragraph("4. Publication sur GitHub et déploiement en ligne", st["h1"]))
    story.append(Paragraph("4.1 Préparer et pousser sur GitHub (sans données personnelles)", st["h2"]))
    story.append(
        Paragraph(
            "Le fichier <b>.gitignore</b> exclut automatiquement <code>data/*.db</code>, <code>data/uploads/</code>, "
            "<code>data/backups/</code>, <code>data/models/</code>, <code>.env</code>, <code>.venv/</code> et <code>node_modules/</code>. "
            "Aucune donnée personnelle ni clé API n'est envoyée sur GitHub.",
            st["body"],
        )
    )
    _add_code(
        story,
        "git remote add origin https://github.com/VOTRE_COMPTE/KingStudy-AI.git\ngit branch -M main\ngit push -u origin main",
        st,
    )

    story.append(Paragraph("4.2 Déployer le Backend persistant (Render / Railway / Fly.io / VPS)", st["h2"]))
    story.append(
        Paragraph(
            "Le backend FastAPI stocke SQLite et les PDF importés sur disque. Utilisez le fichier <b>backend/Dockerfile</b> "
            "avec un volume persistant monté sur <code>/app/data</code> et configurez ces variables d'environnement :",
            st["body"],
        )
    )
    _add_code(
        story,
        "KINGSTUDY_ACCESS_PASSWORD=UnCodeSecretPourVotreAmie\nKINGSTUDY_GEMINI_API_KEY=VotreCleGoogleAIStudio\nKINGSTUDY_EXTRA_CORS_ORIGINS=https://votre-projet.vercel.app",
        st,
    )

    story.append(Paragraph("4.3 Déployer le Frontend sur Vercel", st["h2"]))
    _add_bullets(
        story,
        [
            "Importez votre dépôt GitHub dans Vercel.",
            "Définissez <b>Root Directory</b> sur <code>frontend</code>.",
            "Framework Preset : <b>Vite</b> (Build Command : <code>npm run build</code>, Output : <code>dist</code>).",
            "Ajoutez la variable d'environnement <code>VITE_API_URL</code> pointant vers l'URL publique de votre backend (sans slash final).",
            "Déployez : le fichier <code>frontend/vercel.json</code> gère automatiquement les routes React Router.",
        ],
        st,
    )

    # 5. Dépannage
    story.append(Paragraph("5. Résolution des problèmes courants", st["h1"]))
    _add_bullets(
        story,
        [
            "<b>Erreur externally-managed-environment</b> : utilisez toujours <code>backend/.venv/bin/pip</code>.",
            "<b>Timeout lors de la génération locale</b> : réduisez le nombre de questions (3–5), utilisez un modèle plus petit (1.5B/3B) ou activez Google Gemini API.",
            "<b>Erreur 401 Authentification requise</b> : saisissez le code d'accès défini dans <code>KINGSTUDY_ACCESS_PASSWORD</code>.",
        ],
        st,
    )

    doc.build(story, onFirstPage=_header_footer, onLaterPages=_header_footer)
    return out_path


def generate_user_manual():
    out_path = DOCS_DIR / "Manuel_Utilisation_KingStudy_AI.pdf"
    doc = SimpleDocTemplate(
        str(out_path),
        pagesize=A4,
        rightMargin=2 * cm,
        leftMargin=2 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
        title="Manuel d'Utilisation — KingStudy AI",
    )
    st = _build_styles()
    story = []

    # Cover
    story.append(Spacer(1, 2 * cm))
    story.append(Paragraph("KingStudy AI", st["cover_title"]))
    story.append(Paragraph("Manuel d'utilisation complet pour l'étudiant", st["cover_sub"]))
    story.append(
        Paragraph(
            "Apprenez à importer vos cours, générer des QCM, réviser avec les flashcards à répétition espacée, "
            "créer des fiches de révision et dialoguer avec votre assistant pédagogique.",
            st["body"],
        )
    )
    story.append(PageBreak())

    sections = [
        (
            "1. Tableau de bord et navigation",
            [
                "Le <b>Tableau de bord</b> affiche vos indicateurs réels : cours importés, matières, flashcards à revoir, QCM effectués, temps total d'étude et taux de réussite.",
                "La barre supérieure permet de basculer entre le <b>mode clair / sombre</b> et la langue (<b>FR / EN</b>).",
                "Le voyant en bas de la barre latérale indique si votre moteur IA est prêt.",
            ],
        ),
        (
            "2. Mes matières",
            [
                "Créez vos matières (ex. Informatique, Médecine, Droit) avec une couleur personnalisée.",
                "Cliquez sur <b>Chapitres</b> pour organiser chaque matière en dossiers ou chapitres.",
            ],
        ),
        (
            "3. Mes cours (Importation et Analyse)",
            [
                "Glissez-déposez un ou plusieurs fichiers (<b>PDF, Word .docx, Texte .txt</b>) dans la zone d'importation.",
                "L'application extrait automatiquement le texte page par page, applique l'OCR Tesseract sur les pages scannées, et repère les concepts clés.",
                "Cliquez sur <b>Aperçu</b> pour lire le PDF ou le texte extrait directement dans l'application.",
                "Utilisez les raccourcis <b>QCM</b>, <b>Cartes</b> ou <b>IA</b> sur un cours analysé pour générer immédiatement des supports.",
            ],
        ),
        (
            "4. Flashcards et Répétition Espacée (SM-2)",
            [
                "Sélectionnez un cours analysé, choisissez le nombre de cartes et la difficulté, puis cliquez sur <b>Générer</b>.",
                "Cliquez sur une carte pour la retourner (animation 3D) et voir la réponse et la page source.",
                "Évaluez votre mémorisation (<i>À revoir, Difficile, Bien, Facile</i>) : l'algorithme <b>SM-2</b> planifie automatiquement la prochaine révision.",
                "Vous pouvez ajouter des cartes manuellement, mélanger le paquet ou exporter en <b>CSV compatible Anki</b>.",
            ],
        ),
        (
            "5. QCM, Vrai/Faux, Textes à trous et Réponses libres",
            [
                "Choisissez le format (QCM, Vrai/Faux, Textes à trous, Réponse libre), le niveau de difficulté et le mode (<i>Entraînement</i> ou <i>Examen</i>).",
                "Pour les questions ouvertes, rédigez votre réponse et cliquez sur <b>Évaluer avec l'IA</b> pour recevoir une appréciation et une note indicative.",
                "À la fin du quiz, consultez votre <b>note sur 20</b>, les notions à revoir, les explications détaillées et exportez la correction en <b>PDF</b>.",
            ],
        ),
        (
            "6. Résumés intelligents et Examens blancs",
            [
                "<b>Résumés</b> : générez 8 formats différents (résumé court, détaillé, fiche de révision, définitions, points essentiels, questions probables, plan, concepts) avec formules mathématiques KaTeX, exportables en <b>PDF</b> et <b>Markdown</b>.",
                "<b>Examens blancs</b> : combinez plusieurs cours et plusieurs types de questions dans une épreuve chronométrée.",
            ],
        ),
        (
            "7. Assistant pédagogique (Chat RAG)",
            [
                "Sélectionnez un ou plusieurs cours analysés en haut de la page <b>Assistant IA</b>.",
                "Posez vos questions : l'assistant recherche uniquement les passages pertinents et cite systématiquement le document et le numéro de page.",
                "Si une information est absente du cours, l'assistant vous l'indique clairement sans inventer.",
            ],
        ),
        (
            "8. Statistiques, Paramètres et Sauvegarde",
            [
                "<b>Statistiques</b> : visualisez votre progression quotidienne et exportez vos résultats en CSV.",
                "<b>Paramètres</b> : changez de moteur IA (llama.cpp, Ollama, LM Studio, Google Gemini API), réglez l'OCR et vérifiez l'état du système.",
                "<b>Sauvegarde</b> : exportez une archive <code>.zip</code> complète de vos données (base SQLite + cours) et restaurez-la à tout moment.",
            ],
        ),
    ]

    for title, bullets in sections:
        story.append(Paragraph(title, st["h1"]))
        _add_bullets(story, bullets, st)

    doc.build(story, onFirstPage=_header_footer, onLaterPages=_header_footer)
    return out_path


if __name__ == "__main__":
    p1 = generate_install_deploy_manual()
    p2 = generate_user_manual()
    print("Generated:", p1)
    print("Generated:", p2)
