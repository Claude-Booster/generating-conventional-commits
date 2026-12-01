# PR description template

```
Title: <type>(<scope>): <summary, max 72 chars, squash-ready>

## Breaking changes
<omit section if none; else what broke, who is affected, migration step>

## Summary
- <one bullet per commit or logical change, why first>

## Changes
| Area | What changed | Evidence |
|------|--------------|----------|
| <module> | <behavior> | <file> |

## Testing
- <tests added or changed, with file names>
- Not verified: <gaps; never claim a run you did not see>

## Related
Closes: #<only if known>
Refs: #<only if known>

## Reviewer notes
- <risky hunks, migration order, flags>
```

Rules: summarize every commit in `<base>..HEAD`; do not claim tests passed; list gaps explicitly; do not open the PR.
