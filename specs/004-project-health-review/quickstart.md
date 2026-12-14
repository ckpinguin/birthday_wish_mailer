# Quickstart: Validating the Project Health Review

**Feature**: [spec.md](spec.md) | **Date**: 2026-12-14

Run everything from the repo root, with the venv set up (`./run.sh` creates it)
and the dev tools installed (`.venv/bin/pip install -r requirements-dev.txt`).

## 0. Baseline (before the first change)

```sh
./run.sh --test        # needs a TEST_birthdays.csv row with today's date
```

Keep the received test mail. This is the "before" for SC-003.

## 1. Safety net is in place and catches a broken routing rule (US1, SC-001)

```sh
.venv/bin/python -m pytest -q
```

Expected: all checks pass offline in under 10 seconds, including the new
routing, exit-code and message-structure checks
([contracts/run-invariants.md](contracts/run-invariants.md)).

Mutation check (don't commit this): in `main.run`, temporarily change
`to_addr = test_recipient if test_mode else config.owner_recipient` to use
`person.email` in real mode, and run pytest again.
Expected: the routing checks fail. Revert the change (`git checkout main.py`)
and confirm everything passes again.

## 2. One-command style check (US3, SC-004)

```sh
.venv/bin/python -m flake8 .
```

Expected: no output, exit code 0.

## 3. Repository is tidy (US3, SC-005)

```sh
git ls-files images/
git ls-files | grep -E '(^|/)(\.dockerignore|Procfile)$|\.toml$'
```

Expected:

- the first command lists exactly `small_bday1.png`, `small_bday2.png` and
  `small_bday3.png`
- the second prints nothing
- `.gitignore` matches [contracts/repo-hygiene.md](contracts/repo-hygiene.md)

## 4. Docs match reality (US2, SC-002)

Compare the README and `.specify/memory/constitution.md` with the table
"Documentation facts that must agree" in
[contracts/repo-hygiene.md](contracts/repo-hygiene.md).
Expected: 0 contradictions, and the constitution is at version 1.0.2 with a
Sync Impact Report entry for this amendment.

```sh
grep -n -i -e 'fly' -e 'spotify web api' -e 'spotify api' \
    README.md .specify/memory/constitution.md
```

Expected: matches only inside the constitution's Sync Impact Report history.

## 5. Behavior unchanged (FR-000, SC-003, Constitution III)

```sh
./run.sh --test
```

Compare with the baseline mail from step 0. Expected: same recipient (the
test recipient), same subject format, routing box first, greeting text from
one of the three templates, the P.S. song list for people born 1958 or later,
and one of the three birthday images shown inline. Only the random choice of
template and image may differ.

## 6. Deployment untouched

```sh
git diff main -- deploy/
```

Expected: no output. Nothing needs to be redeployed on the server apart from
a `git pull`.
