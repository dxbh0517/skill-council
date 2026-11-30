# skill-council

[![skills.sh](https://skills.sh/b/dxbh0517/skill-council)](https://skills.sh/dxbh0517/skill-council)

Several models from different families review the same work in parallel,
score it out of 10, and you fix their findings in **bounded** rounds. Works on
code, plans, designs and documents.

- **Different families, not just different sizes.** At least three members
  (one strong, one cheap or free, optionally one local), resolved at run time
  from what your harness actually has. No pinned model IDs to go stale.
- **Bounded.** Round 2+ are delta reviews. The council stops on the first of:
  target met (default 8/10), only nits left, plateau (average rose < 0.5 or the
  same finding survived two fixes), or the round cap (3, or 5 with a target).
- **Honest.** A member that gives no score is `no score`; one that hits a usage
  limit twice is `skipped (limit)`. With fewer than two families available it
  offers a single-model review instead of faking a council.
- **`scripts/tally.py`** turns member reply files into the round table, the
  average, the tagged findings, and the stop rule that fires.

Part of [dxbh skills](https://skills.dxbh.dev) · hub repo:
[dxbh0517/dxbh-skills](https://github.com/dxbh0517/dxbh-skills).

## Install

Pick one:

```sh
# 1. skills CLI
npx skills add dxbh0517/skill-council

# 2. hub installer
git clone https://github.com/dxbh0517/dxbh-skills && ./dxbh-skills/install.sh council

# 3. manual clone + symlink (pick your harness's skills folder)
git clone https://github.com/dxbh0517/skill-council
ln -s "$PWD/skill-council/skills/council" ~/.claude/skills/council   # Claude Code
ln -s "$PWD/skill-council/skills/council" ~/.agents/skills/council   # generic agents
ln -s "$PWD/skill-council/skills/council" ~/.cursor/skills/council   # Cursor
ln -s "$PWD/skill-council/skills/council" ~/.codex/skills/council    # Codex
```

## Triggers

"run the council", "council review", "council this until 9/10", "have several
models review / score / critique this". A plain "review this PR" is a
single-model review and does not load it.

## Requirements

- Python 3.8+ for `scripts/tally.py` (stdlib only).
- At least two model families reachable from your harness:
  - **T3 Code:** providers from `orchestrator_capabilities`.
  - **[signalbox](https://github.com/dxbh0517/skill-signalbox)** (optional):
    `signalbox route review-m --not-family <author family>` per member.
  - **Anywhere else:** whichever vendor CLIs are on PATH, run read-only:
    `claude -p`, `codex exec`, `cursor-agent -p`, `opencode run`.

Works with [design-pass](https://github.com/dxbh0517/skill-design-pass) for
taste reviews. Both are optional.

## Privacy

The brief, screenshots and member replies are written to the harness
scratchpad, or `${TMPDIR:-/tmp}/council/<repo>-<timestamp>/`, never into your
repo unless you ask. Members receive the brief and read your repo or document
read-only; each member's provider sees the code you send it, so leave out
anything you would not send to that provider. Local members keep it on your
machine.

## Develop

```sh
python3 tools/check_skill.py
python3 -m unittest discover -s tests
```

MIT licensed.
