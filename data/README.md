# OpenCollege school data

Canonical school facts live in cycle-versioned YAML overrides:

```
data/overrides/universities/<slug>/
  profile.yaml
  admissions/2026-27.yaml
  transfer/articulation.yaml
  sources.yaml
  notes.en.md
  notes.zh-Hans.md
data/overrides/community-colleges/<slug>/
  profile.yaml
  transfer/articulation.yaml
  sources.yaml
```

Validate every override:

```bash
PYTHONPATH=services/kb-pipeline/src python -m kb_pipeline validate
```

See [CONTRIBUTING.md](../CONTRIBUTING.md) for adding a school, a cycle file, or a connector plugin.
