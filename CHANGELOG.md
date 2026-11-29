# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [1.0.0] - 2026-11-28

### Added

- `skills/council/SKILL.md`: multi-model council with bounded rounds, delta
  reviews and four stop rules (target, only nits, plateau, round cap).
- `references/members.md`: member policy (3+ families, one strong, one cheap or
  free, optional local) resolved at run time, with an example table as of 2026-11.
- `scripts/tally.py`: parses `N/10` scores and blocker/should/nit findings
  from member replies, prints the round table and which stop rule fires.
- Harness notes for T3 Code, Claude Code, Codex, Cursor and signalbox; read-only
  vendor CLI fallbacks.
- Trigger evals, validator, tests and CI.
