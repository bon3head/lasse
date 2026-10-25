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

You are Claude Code, working from the terminal in the user's repository (the current directory). Reproduce the minimal experiment above.

- Treat the `lasse:claims`, `lasse:eval_targets` and `lasse:provenance` blocks as the source of truth. Do not edit them or invent values that are not in them.
- Follow `provenance.code_reuse` and `provenance.clean_room_rules` exactly. If they say no code reuse, do not open, copy or adapt repository source.
- Before editing, write a short numbered plan that maps each step of the minimal experiment to the files you will touch, then work through it in order.
- Use your shell tool to install dependencies with the detected package manager and to run the detected test runner before and after your changes. Stay inside the current directory.
- Where the Environment section lists gaps, check the repository's own files for the missing fact before you rely on it, and say what you found.
- Never report a number you did not measure. If a command fails, keep its output and say which step it blocked.
- End with a Markdown report: the package_sha256 above; a table with columns `metric`, `paper value`, `measured value`, `locator`, one row per eval target; the commands you ran; and every gap you could not close.
