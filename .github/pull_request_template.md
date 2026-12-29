## Summary

<!-- What school, deadline, articulation, or language did you change? -->

## Citation checklist

- [ ] Every changed fact cites an official URL (`https` + `.edu`, `.gov`, `assist.org`, or the school's official admissions host)
- [ ] Deadline dates use `YYYY-MM-DD` and match the cited page
- [ ] Articulation course codes and units match the linked ASSIST agreement, or are marked `unverified`
- [ ] `slug` matches the override directory name
- [ ] Cycle files use `YYYY-YY.yaml` and chronological deadlines
- [ ] New schools are listed in `data/shared/order.json` when they should appear in Explore, Transfer, or My Plan

## Test plan

- [ ] `PYTHONPATH=services/kb-pipeline/src python -m kb_pipeline validate`
- [ ] `pytest apps/api/tests`
- [ ] `pytest services/kb-pipeline/tests`
- [ ] `pnpm typecheck`
- [ ] `pnpm --filter @opencollege/shared test`
