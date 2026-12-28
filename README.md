# colab-knowledge-graph

Ein gemeinsames Regal und zwei getrennte Anwendungen in einem Repository:

0. **Das gemeinsame Regal** (`buecher/`) — alle Lernbücher, aus denen mehrere Apps lesen. Regeln: `buecher/README.md`.
1. **Lern-App** (`learning-app/`) — Handy-App zum Lernen von Anatomie und Physiologie (eine Datei `index.html`, läuft offline). Hat Vorrang. Sie liest das Regal und eigene Dateien.
2. **Wissensdatenbank** (Knowledge Graph 2.0: Aussagen mit Quellen und Belegen) — pausiert. Dateien in `schemas/`, `data/`, `tools/`, `tests/`, `docs/`.

## Für Claude Code und neue Sitzungen

- **`CLAUDE.md`** — aktuelle Kurzfassung und Arbeitsregeln (wird automatisch gelesen).
- **`ENTSCHEIDUNGEN.md`** — Entscheidungen und ihre Gründe; lange Chronik in `docs/archiv/` (nur gezielt lesen).
- `learning-app/KONZEPT.md`, `learning-app/REVIEW.md` — Konzept und Review der Lern-App.

## Tests der Lern-App

```
python3 learning-app/tests/test_app.py
python3 learning-app/tests/test_phase1.py
python3 learning-app/tests/test_offline_images.py
python3 learning-app/tests/test_nervous_system.py
python3 learning-app/tests/test_library.py
```

Jede Datei endet bei Erfolg mit `FAILED: none`.
