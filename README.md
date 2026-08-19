# PUW — Agent Growth System

> A generic **growth framework** for AI agents: event collection → signal detection → feedback tracking → pattern extraction → **belief influence**. The skeleton (`core/`) is generic and open-source; the soul (`soul/`) is private and pluggable.

## Why

Most AI agents are static — they don't change. This framework gives any agent the ability to **grow**: observe interactions, detect signals, confirm beliefs, and let those beliefs shape future responses — without coupling to any specific persona.

## Core features

- **Zero domain semantics** — `core/` contains no persona-specific code; any agent can adopt it.
- **Config-driven** — all business rules (signal words, follow-up templates, correction rules, belief influences) are injected via JSON configs, not hardcoded.
- **Soul / skeleton separation** — `core/` is open-source; `soul/` is private (gitignored, never committed).
- **Manual LLM pattern extraction** — generates prompts only, never auto-calls APIs. Zero unexpected cost.
- **Belief loop** — events → patterns → beliefs → influence behavior: a complete growth circuit.
- **Thread-safe & atomic** — queue and belief store are thread-safe with atomic writes.

## Architecture

```
core/growth/
├── schema.py            # growth event definition (enum-validated)
├── queue.py             # JSONL event queue (thread-safe + atomic write)
├── inject.py            # persona injection pipeline (protocol-driven)
├── belief_store.py      # belief storage (conflict detection + context retrieval)
├── bridge.py            # orchestration: collect → event → inject
├── collectors/
│   ├── signal_detector.py   # signal detection (negation / long-keyword / cooldown)
│   ├── follow_up.py         # follow-up signal collector
│   ├── env.py               # environment snapshot collector
│   ├── feedback.py          # feedback / correction + command parsing
│   └── tracker.py           # advice result tracking
└── pipeline/
    ├── extractor.py         # pattern extraction (prompt generator, manual)
    └── daily_report.py      # daily growth report (neutral + styled)
```

**Data flow**

```
user message → collectors → queue (validated, thread-safe)
                          → inject pipeline → persona renderer → response
                          → hot events → pattern extraction prompt → belief store
                                                                   → influence future responses
```

## Quick start

```python
from core.growth.queue import GrowthQueue
from core.growth.collectors.follow_up import FollowUpCollector
from core.growth.inject import GrowthInjector

queue = GrowthQueue()
config = {
    "signal_type": "emotional_distress",
    "keywords": ["tired", "stressed"],
    "templates": {"tired": "Would you like to rest?"},
    "max_per_topic": 1,
    "min_interval_sec": 1800,
}
collector = FollowUpCollector(queue, config)
result = collector.collect("I am so tired", topic="work")

class MyRenderer:
    def render_follow_up(self, base, signal):
        return base + f"\n{signal.get('template', '')}"
    def render_tracker_note(self, base, tracker):
        return base
    def render_belief_influence(self, base, beliefs):
        return base

injector = GrowthInjector(renderer=MyRenderer())
response = injector.inject_follow_up("I understand.", result)
# "I understand.\nWould you like to rest?"
```

## Tests

```bash
python -m pytest tests/growth/        # or run each script directly
```

**12 test files, 59 test cases** covering boundaries, concurrency, fault tolerance, and separation verification.

## Soul / skeleton separation

- **Skeleton (`core/`)** — generic framework, no persona semantics, open-source.
- **Soul (`soul/`)** — private configs (signals, correction rules, beliefs, styles), gitignored.

See `verify_pado_soul.py` and `verify_pado_belief_loop.py` for how a custom soul mounts onto the skeleton. The `core/` layer runs fully standalone (verified by `test_day7_integration.py` and `test_skeleton_without_soul`).

## Roadmap

See `NOTES.md` for known issues and future directions (queue rotation, belief vector retrieval, source-whitelist validation, etc.).

## Author

Hermes Pado — a developer who believes AI should keep growing.

## License

MIT
