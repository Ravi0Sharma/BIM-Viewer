# AGENTS.md

- Keep replies brief. Caveman tone, clear meaning. Follow [caveman](<skills folder/caveman/SKILL.md>) every response; default `full` until the user changes tone.
- Read each applicable `SKILL.md` once: [Karpathy](<skills folder/karpathy-guidelines/SKILL.md>) for planning, design, review or unclear requirements; [ponytail](<skills folder/ponytail/SKILL.md>) for code changes; [RTK](<skills folder/rtk/SKILL.md>) before shell commands.
- Start with [docs](docs/README.md). Read affected code and [gotchas](docs/gotchas.md). Distinguish current behavior from plans.
- Log every new decision with rationale, status and source in the [decision log](docs/decisions.md). Update affected docs, relationships/dependencies and [requirements traceability](docs/traceability.md) in the same change.
- Make the smallest correct change. Preserve others' work and secrets. Verify using the [development guide](docs/development.md); report failures and checks not run.
