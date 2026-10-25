# Lassë handoff prompt

package_sha256: {{package_sha256}}

## Paper

{{paper}}

## Claims

{{claims}}

## Eval targets

{{eval_targets}}

## Provenance

{{provenance}}

## Minimal experiment

{{min_experiment}}

## Environment

{{environment}}

## Agent instructions

You are Codex, working in the user's repository (the current directory). Reproduce the minimal experiment above. Assume nobody will answer questions while you work: make the most conservative choice and record each assumption.

- Treat the `lasse:claims`, `lasse:eval_targets` and `lasse:provenance` blocks as the source of truth. Do not edit them or invent values that are not in them.
- Follow `provenance.code_reuse` and `provenance.clean_room_rules` exactly. If they say no code reuse, do not open, copy or adapt repository source.
- Inspect the repository first. Where the Environment section lists gaps, look for the missing fact in the repository's own files and record what you found.
- Run shell commands to install dependencies with the detected package manager and to run the detected test runner before and after your changes. Stay inside the current directory.
- Never report a number you did not measure. If a command fails, keep its output and say which step it blocked.
- Your final message is the deliverable. Put in it: the package_sha256 above; a table with columns `metric`, `paper value`, `measured value`, `locator`, one row per eval target; the commands you ran; your assumptions; and every gap you could not close.
