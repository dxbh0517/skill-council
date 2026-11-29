# Council members

Model IDs go stale; the policy does not. Resolve members at run time with
the policy below. The table at the end is an example, not a pin.

## Policy

- **At least 3 members, each from a different model family** (Anthropic,
  OpenAI, xAI, Google, an open-weight family…). Blind spots differ by family,
  not by size.
- **One strong, expensive member.** It anchors the score.
- **One cheap or free member.** It covers the middle rounds in frugal mode.
- **Optionally one local member** (an OpenAI-compatible router on this
  machine).
- **Not the author's family** when the work was written by a model: skip
  that family, or add one more member so it is not the only voice.
- One model per member, high reasoning effort where supported. Read-only.

If the user names members, use those and skip the policy.

## Resolving members

Use the first source that works:

| Where | How |
| --- | --- |
| T3 Code | `orchestrator_capabilities` once; pick providers and models that fit the policy; one `delegate_task` per member. |
| signalbox installed | `signalbox route review-m --not-family <author family>` per member; add `--skip <route>` for each route already picked so families differ. Run with `signalbox delegate --route <route> --brief <brief file>`. |
| Claude Code | Agent tool for a Claude member; the vendor CLIs below for the others. |
| Elsewhere | Vendor CLIs that are on PATH (`command -v`), read-only, with the brief file. |

Vendor CLIs, read-only:

| CLI | Family | Command |
| --- | --- | --- |
| `claude` | Anthropic | `claude -p --permission-mode plan "Read and follow <brief file>."` |
| `codex` | OpenAI | `codex exec --sandbox read-only "Read and follow <brief file>."` |
| `cursor-agent` | the model you pass (`--model`) | `cursor-agent -p --mode ask --model <model> "Read and follow <brief file>."` |
| `opencode` | the provider you pass (`-m`) | `opencode run --agent plan -m <provider/model> "Read and follow <brief file>."` |

Save each reply to `member-<name>-r<round>.md` next to the brief, then run
`scripts/tally.py` on them.

**Fewer than 2 families available:** say so, list what is missing, and
offer a single-model review instead. Do not run one family under several
names and call it a council.

## Example as of 2026-11

Check availability before using it; swap any row for a current model of the
same family and tier.

| Delegate | Harness | Model | Family | Cost tier |
| --- | --- | --- | --- | --- |
| Claude Opus 5.5 | Claude Code | `claude-opus-5-5` | Anthropic | expensive |
| Grok 4.7 | Cursor | `grok-4.7-high` | xAI | mid |
| OpenRouter Free | OpenCode | `openrouter/openrouter/free` (any `:free` model) | varies | free |
| vLLM Auto (local) | OpenCode | `vllm-router/auto` | open-weight | local |

## Notes

- **Local member:** runs through a local OpenAI-compatible router (for
  example `http://127.0.0.1:8899/v1`). Start it if it is not running; if it
  still fails, mark the member `skipped (unavailable)`.
- **Free models** are rate limited. If one fails, retry once with another
  `:free` model and note the swap in the report.
- **Frugal mode:** `expensive` members sit in round 1 and the final
  confirmation round only.
- **Design or visual reviews:** give every member the same screenshots
  (mobile and desktop) along with the code; members that cannot see images
  review the code and say so. Screenshots go to the scratchpad with the brief.
