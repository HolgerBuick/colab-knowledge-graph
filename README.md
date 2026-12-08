# colab-knowledge-graph

Zwei getrennte Anwendungen in einem Repository:

1. **Lern-App** (`learning-app/`) — Handy-App zum Lernen von Anatomie und Physiologie (eine Datei `index.html`, läuft offline). Hat Vorrang. Eingebauter Datensatz: Human Nervous System.
2. **Wissensdatenbank** (Knowledge Graph 2.0: Aussagen mit Quellen und Belegen) — pausiert. Dateien in `schemas/`, `data/`, `tools/`, `tests/`, `docs/`.

## Für Claude Code und neue Sitzungen

- **`CLAUDE.md`** — aktuelle Kurzfassung und Arbeitsregeln (wird automatisch gelesen).
- **`MASTER_DEVELOPMENT_PLAN.md`** — lange Entstehungsgeschichte und Entscheidungen (Abschnitte 1–35).
- `learning-app/KONZEPT.md`, `learning-app/REVIEW.md` — Konzept und Review der Lern-App.

## Tests der Lern-App

```
python3 learning-app/tests/test_app.py
python3 learning-app/tests/test_phase1.py
python3 learning-app/tests/test_offline_images.py
python3 learning-app/tests/test_nervous_system.py
```

Jede Datei endet bei Erfolg mit `FAILED: none`.
