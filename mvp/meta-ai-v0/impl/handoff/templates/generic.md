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

You are a coding agent asked to reproduce the minimal experiment above. These instructions do not assume any particular tool.

- Treat the `lasse:claims`, `lasse:eval_targets` and `lasse:provenance` blocks as the source of truth. Do not edit them or invent values that are not in them.
- Follow `provenance.code_reuse` and `provenance.clean_room_rules` exactly. If they say no code reuse, do not open, copy or adapt repository source.
- Start from the Environment section. Where it lists gaps, find the missing fact from the repository's own files before you rely on it, and say what you found.
- If you can run commands, install dependencies with the detected package manager and run the detected test runner before and after your changes. If you cannot run commands, write out the plan and each command a person should run, in order.
- Never report a number you did not measure. If a step fails, stop that step, keep the error output, and continue with what still makes sense.
- Finish with: the package_sha256 above; a table with columns `metric`, `paper value`, `measured value`, `locator`, one row per eval target; the commands you ran; and every gap you could not close.
