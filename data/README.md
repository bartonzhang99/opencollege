# OpenCollege school data

Each university and California community college lives in one JSON file. Edit the file for that school; do not hardcode school facts in Python.

```
data/
  schemas/                 JSON Schema for manifests
  shared/                  citations, majors, Cal-GETC, system KB sources
  universities/<slug>.json
  community-colleges/<slug>.json
```

Validate every file:

```bash
PYTHONPATH=services/kb-pipeline/src python -m kb_pipeline validate
```

See [CONTRIBUTING.md](../CONTRIBUTING.md) for the step-by-step guide to add a school.
