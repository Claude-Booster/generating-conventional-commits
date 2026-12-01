# Conventional Commits rules used by this skill

Source of truth for machine rules: `data/patterns.json`. This page explains them.

## Grammar

```
<type>[(scope)][!]: <subject>
<blank line>
[body]
<blank line>
[footers]
```

## Header

| Rule | Limit | Enforced by helper |
|------|-------|--------------------|
| Type is one of feat, fix, docs, style, refactor, perf, test, build, ci, chore, revert | exact | error `type-unknown` |
| Scope is lowercase, optional, `[a-z0-9._/-]` | one noun | error `header-format` |
| Subject is imperative, lowercase first letter, no trailing period | | errors `subject-case`, `subject-period`; warning `subject-mood` |
| Header length | 72 chars | error `header-length` |
| Blank line after header | required if body exists | error `blank-line` |

## Body

Explain why and the effect, not a line-by-line what. Wrap at 100 (warning `body-length`, URLs exempt). Never paste secrets, tokens or customer data (error `secret-in-message`).

## Footers

- `BREAKING CHANGE: <what broke and how to migrate>` (also accepted: `BREAKING-CHANGE:`). A description is required (error `breaking-empty`).
- `Closes: #123`, `Refs: #123`, `Reviewed-by: Name`, `Co-authored-by: Name <email>`.
- Only reference issues that appear in the branch name, the user's request, or the log.

## SemVer mapping

| Commit | Release |
|--------|---------|
| `fix` | patch |
| `feat` | minor |
| any type with `!` or a BREAKING CHANGE footer | major |
| everything else | no release by default |

## Breaking-change hints are heuristics

The helper flags removed lines that look like a public export, route, `def` line or schema drop. An edited line also shows as a removal, so expect false positives (for example a function whose body line or signature was only reformatted). Always confirm by reading the hunk before writing a BREAKING CHANGE footer.

## Revert

`revert: <original header>` and a body line `This reverts commit <hash>.` Only use a hash seen in the log.
