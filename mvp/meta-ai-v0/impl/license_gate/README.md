# License Gate — Task Sheet D

License detection and gating for the Paper Swipe Aggregator pipeline.
Resolves GitHub license API responses to **allow / flag / block** states,
exposes UI chips, renders a clean-room notice, and enforces **zero code
actions on unlicensed repositories**.

> Clean-room implementation: written independently from the spec. No code
> copied from GPL repositories. MIT/Apache-2.0 API patterns consulted only
> as interface references.

## Layout

```
/mnt/data/impl/license_gate/
  README.md            — this file
  license_gate.py      — main module (resolver, chips, gating, notice)
  test_license_gate.py — matrix + gating tests (MP-B4 verification)
  __init__.py          — package re-exports
```

## Pipeline position

Per spec §2.4, the license gate runs at the **Resolve** stage: lazy, on card
view, after arXiv ingest and Semantic Scholar / OpenAlex enrichment. It
consumes `GET /repos/{owner}/{repo}` (never the code-search endpoint).

## License matrix (MP-B4)

| GitHub `license.spdx_id` | State | Meaning | Code actions |
|---|---|---|---|
| `MIT`, `Apache-2.0`, `BSD-2-Clause`, `BSD-3-Clause`, `ISC`, `Unlicense`, `CC0-1.0`, `Zlib`, `BSL-1.0` | **allow** | Permissive — borrow/adapt with attribution (§5.2) | all enabled |
| `GPL-3.0`, `GPL-2.0`, `AGPL-3.0`, `LGPL-3.0/2.1`, `MPL-2.0`, `EPL-2.0/1.0`, `CDDL-1.0` | **flag** | Copyleft — dependency-only or clean-room (§5.3) | none (clean-room notice shown) |
| `null` (missing), `NOASSERTION`, `other`, unknown | **block** | All-rights-reserved (§5.4); public visibility ≠ permission | **zero** |

Unknown SPDX IDs resolve conservatively to **block**.

## Usage

```python
import requests
from license_gate import resolve_license, assert_code_action_allowed, summarize_for_card

# GitHub REST API — licenses:
# https://docs.github.com/en/rest/licenses?apiVersion=2026-03-10
payload = requests.get(
    "https://api.github.com/repos/owner/repo",
    headers={"Accept": "application/vnd.github+json"},
).json()

result = resolve_license(payload)
print(result.state)            # LicenseState.ALLOW | FLAG | BLOCK
print(result.chip.label)       # UI chip text — display BEFORE any code action (§5.1)

card = summarize_for_card(result)  # card-ready dict: chip + actions

# Gate any code-touching operation — raises PermissionError when not allowed.
# Unlicensed (BLOCK) repos always raise: zero code actions available.
assert_code_action_allowed(result, "copy_code")

if result.state == LicenseState.FLAG:
    print(result.clean_room_notice)  # show before offering dependency link
```

### UI chips

`get_license_chip(state)` returns a `LicenseChip(label, tone, icon, tooltip, state)`:

- allow → `positive` / `check_circle` / "Permissive license"
- flag → `warning` / `warning` / "Copyleft — use with care"
- block → `critical` / `block` / "No license — all rights reserved"

Map `tone` to your Material 3 / Astryx chip tokens.

### Clean-room notice

`render_clean_room_notice(owner, repo, license_name, spdx_id, paper_id, paper_title)`
renders the §5.5 notice: no copied code in the room, dependency or independent
reimplementation from the paper spec, commit history evidencing authorship.

## Must-pass coverage

- **MP-B4** (license matrix allow/flag/block; unlicensed blocks code actions):
  verified by `test_license_gate.py::TestLicenseMatrix` and
  `TestZeroCodeActionsOnUnlicensed` — run `python -m unittest test_license_gate -v`.
- **MP-Q5** (official docs linked in code comments): `license_gate.py`
  module docstring and `DOCS` table link arXiv, GitHub search, GitHub
  licenses, Semantic Scholar, and OpenAlex docs; each resolver function
  cites the GitHub licenses endpoint.

## Official docs

- arXiv API user's manual — https://info.arxiv.org/help/api/user-manual.html
- GitHub REST — search endpoints — https://docs.github.com/en/rest/search/search?apiVersion=2026-03-10
- GitHub REST — licenses — https://docs.github.com/en/rest/licenses?apiVersion=2026-03-10
- Semantic Scholar Academic Graph API — https://api.semanticscholar.org/api-docs/
- OpenAlex API — https://docs.openalex.org/

## Attribution

Interface shapes (GitHub `license` object fields `key`/`name`/`spdx_id`)
follow the GitHub REST licenses documentation (© GitHub, docs). No
third-party code was copied.
