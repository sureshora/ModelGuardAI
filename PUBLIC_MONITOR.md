# Public-source monitoring preview

Python 3.9+, standard library only. No AI API keys required.

Copy model_registry.example.json to model_registry.json and edit the model IDs.

    python public_monitor.py --registry model_registry.json

Outputs: public_report.json and public_models.db (SQLite observation history).
MENTIONED means an exact model ID appeared in retrieved page text, not that the model is active. UNVERIFIED means no match or retrieval failure. CHANGED means the status or surrounding evidence changed since the previous observation. Exit 2 indicates at least one unverified model.

The seven configured documentation URLs are initial source candidates, not validated live adapters. Robots restrictions, redirects, JavaScript-only content and source changes may prevent retrieval. No automatic retirement classification, scheduling, alerts, UI or inference tests are implemented in this preview. Review evidence manually. The authenticated modelguard.py CLI remains available.

Run offline tests: python -m unittest discover -s tests -v
