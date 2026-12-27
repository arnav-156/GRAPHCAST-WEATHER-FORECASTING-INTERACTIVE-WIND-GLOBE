# Project context

Read this first when resuming work. Last updated 2026-12-27.

**Goal.** Run DeepMind's pretrained GraphCast small for ten days from historical ERA5, score its 10 m wind
against ERA5, and show the predicted wind on an interactive globe, all on one computer.

**State.** All four milestones are reached: one real 6-hour prediction, 40 steps saved, forecast
scored, globe driven by the saved forecast. Evidence and measured results: [FINAL_AUDIT.md](FINAL_AUDIT.md).

**Phase 2, done.** 24 start dates from 2018 to 2022, forecast on the GPU and scored against persistence and climatology.
GraphCast beats persistence at every day; climatology wins at day 10 on all 24 dates.
Read [PHASE2_RESULTS.md](PHASE2_RESULTS.md), then [PHASE2_LIMITATIONS.md](PHASE2_LIMITATIONS.md) and
[PHASE2_FINAL_AUDIT.md](PHASE2_FINAL_AUDIT.md). How to repeat it: [PHASE2_ENGINEERING_LOG.md](PHASE2_ENGINEERING_LOG.md).

**Fixed facts of the Phase 1 forecast**

| | |
|---|---|
| Model | GraphCast small, 1°, 13 levels, mesh 5, trained on ERA5 1979-2015 |
| Code | `google-deepmind/graphcast` tag v0.1.1 |
| Data | one ERA5 sample file, 42 six-hourly frames from 2022-01-01 00:00 UTC |
| Initialization | 2022-01-01 06:00 UTC, using the 00:00 and 06:00 frames |
| Verification | frames 2 to 41, leads +6 h to +240 h |
| Device | CPU. Phase 2 used the RTX 3050 through WSL2 |

**Where things are.** Data flow: [ARCHITECTURE.md](ARCHITECTURE.md). Links between components:
[KNOWLEDGE_GRAPH.md](KNOWLEDGE_GRAPH.md). Why choices were made: [DECISIONS.md](DECISIONS.md). What broke:
[ENGINEERING_LOG.md](ENGINEERING_LOG.md). Dataset details: [data/README.md](../data/README.md). Next steps:
[TODO.md](../TODO.md).

**Before trusting a change**, run the fast tests and the frontend tests. After changing anything in
`src/graphcast_engine`, also run the slow test: it repeats the first two steps and compares them with
the saved forecast.
