# Lassë handoff prompt

package_sha256: d9ae83caa51d492b6267f45fd0eff0131829b2b481cea9d028db469048cecd69

## Paper

- Title: Fixture Net: A Tiny Classifier
- arXiv id: 2401.00001 (version 1)
- PDF: https://arxiv.org/pdf/2401.00001v1
- PDF sha256: 99079dc0eba7219f7891d7858f901c09e4663de667acb35f647cdf3eb5810862

## Claims

```lasse:claims
[{"locator":{"anchor":"Abstract","page":1},"text":"Our method achieves 76.1% top-1 accuracy on the ToyNet dataset with a single CPU in two hours."},{"locator":{"anchor":"Abstract","page":1},"text":"We show that training is stable across seeds."},{"locator":{"anchor":"Section 1","page":1},"text":"We introduce a simple baseline and release code at github.com/org/fixture so that results can be checked."},{"locator":{"anchor":"Section 4.1","page":2},"text":"Our model improves accuracy by 2.3% over the baseline."}]
```

## Eval targets

```lasse:eval_targets
[{"locator":{"anchor":"Abstract","page":1},"metric":"top-1 accuracy","tolerance":"UNSPECIFIED","value":"76.1%"},{"locator":{"anchor":"Table 2","page":2},"metric":"top-1 accuracy","tolerance":"UNSPECIFIED","value":"76.1%"},{"locator":{"anchor":"Table 2","page":2},"metric":"Top-1 [ResNet-50]","tolerance":"UNSPECIFIED","value":"75.3"},{"locator":{"anchor":"Table 2","page":2},"metric":"Top-5 [ResNet-50]","tolerance":"UNSPECIFIED","value":"92.8"},{"locator":{"anchor":"Table 2","page":2},"metric":"Top-1 [Fixture Net]","tolerance":"UNSPECIFIED","value":"76.1"},{"locator":{"anchor":"Table 2","page":2},"metric":"Top-5 [Fixture Net]","tolerance":"UNSPECIFIED","value":"93.4"}]
```

## Provenance

```lasse:provenance
{"clean_room_rules":"## Clean-room implementation notice\n\nRepository **org/flag-repo** is licensed under **GPL-3.0**\n(SPDX: `GPL-3.0`), which is flagged as copyleft. To stay compliant:\n\n1. **Do not copy** any source, comments, tests, or assets from this\n   repository into proprietary code.\n2. You may use it as a **dependency** (package manager, container image),\n   or study its behavior to write an **independent implementation** from\n   the paper specification.\n3. **Clean-room procedure:** no copied code in the room. Engineers study\n   the paper (2401.00001) and write the implementation from the spec.\n   Commit history must evidence independent authorship.\n4. If you reimplement, do not retain notes containing copied expressions;\n   document the specification you implemented from.\n\nPaper: 2401.00001 — n/a\nDetected license: GPL-3.0 (GPL-3.0)\nGate state: flag","code_reuse":"DEPENDENCY_OR_CLEAN_ROOM","licenses":[{"source_url":"https://github.com/org/allow-repo","spdx":"MIT"},{"source_url":"https://github.com/org/flag-repo","spdx":"GPL-3.0"}]}
```

## Minimal experiment

Goal: Reproduce top-1 accuracy = 76.1% reported on page 1 (Abstract).

Steps:
1. Use org/allow-repo only as an installed dependency or study its behavior; do not copy its source.
2. Use org/flag-repo only as an installed dependency or study its behavior; do not copy its source.
3. Obtain the dataset(s) named in the paper: ToyNet.
4. Compare the measured result with the eval_targets.

Expected output: top-1 accuracy = 76.1% (as printed on page 1, Abstract).

Data:
- ToyNet (size: UNSPECIFIED; license: UNSPECIFIED; access: UNSPECIFIED)

Compute: cpu; VRAM: UNSPECIFIED; estimated time: UNSPECIFIED

Package gaps:
- eval_targets[0].tolerance UNSPECIFIED (top-1 accuracy 76.1%)
- eval_targets[1].tolerance UNSPECIFIED (top-1 accuracy 76.1%)
- eval_targets[2].tolerance UNSPECIFIED (Top-1 [ResNet-50] 75.3)
- eval_targets[3].tolerance UNSPECIFIED (Top-5 [ResNet-50] 92.8)
- eval_targets[4].tolerance UNSPECIFIED (Top-1 [Fixture Net] 76.1)
- eval_targets[5].tolerance UNSPECIFIED (Top-5 [Fixture Net] 93.4)
- compute.vram UNSPECIFIED
- compute.est_time UNSPECIFIED
- data[ToyNet].size UNSPECIFIED
- data[ToyNet].license UNSPECIFIED
- data[ToyNet].access UNSPECIFIED
- claims: 1 sentence(s) dropped because they match repo text or contain fenced code

## Environment

- Language: python
- Package manager: uv
- Test runner: pytest
- CI: github_actions
- Declared dependencies: matplotlib, numpy, pytest, requests, ruff

Detection gaps: none

## Agent instructions

You are the Cursor agent, working in the repository that is open in the user's workspace. Reproduce the minimal experiment above.

- Treat the `lasse:claims`, `lasse:eval_targets` and `lasse:provenance` blocks as the source of truth. Do not edit them or invent values that are not in them.
- Follow `provenance.code_reuse` and `provenance.clean_room_rules` exactly. If they say no code reuse, do not open, copy or adapt repository source.
- Read the repository with your file tools before you change anything. Where the Environment section lists gaps, find the missing fact in the repository's own files and say what you found.
- Use your terminal tool to install dependencies with the detected package manager and to run the detected test runner before and after your changes. Keep all commands and new files inside the workspace.
- Make changes with your edit tools in small steps, and re-run the tests after each step that touches code.
- Never report a number you did not measure. If a command fails, keep its output and say which step it blocked.
- End with a short Markdown summary: the package_sha256 above; a table with columns `metric`, `paper value`, `measured value`, `locator`, one row per eval target; the commands you ran; and every gap you could not close.
