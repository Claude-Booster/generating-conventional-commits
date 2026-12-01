# Worked example

Input: `tests/fixtures/worked-example/staged.diff` (login lockout in `src/auth`, plus a test) and the current branch name from `tests/fixtures/worked-example/branch.txt`: `feature/214-login-lockout`.

Helper output (abridged) from `git diff --staged | python scripts/cc_check.py diff -`:

```
file_count: 3, classes: [source, test], suggested_type: null,
mixed_concerns: false, secret_findings: [], breaking_candidates: []
```

Reasoning: new externally visible behavior (login now refuses after 5 failures) so `feat`; dominant module is `auth`; the old `login` signature is unchanged so not breaking; branch name `feature/214-login-lockout` supplies issue 214.

Golden message (`tests/fixtures/worked-example/expected-message.txt`):

```
feat(auth): lock out login after five failed attempts

Count failed logins per user and raise TooManyAttempts with a
retry_after value once MAX_ATTEMPTS (5) is reached. Adds a regression
test for the lockout path.

Refs: #214
```

Self-check: `python scripts/cc_check.py message -` returns `ok: true` with an empty warnings list.

Decision log:
- type: feat because src/auth/login.py adds a new refusal path
- scope: auth because all source hunks are under src/auth
- breaking: no because login(user, password, now) signature is unchanged
- split advice: none
- gaps: none; issue number taken from branch name
