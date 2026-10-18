# 7G-2B owner commit instructions

The agent does not stage, commit or push. Run these from `D:\projects\superwar` in
PowerShell 5.1. [commit_paths.txt](commit_paths.txt) is the exact reviewed list, one
repository-relative path per line. It is every modified or untracked non-ignored path
in the working tree at closure, and nothing under an ignored or `private/` location.
[publication_audit-final.json](publication_audit-final.json) must say `"clean": true`.

## 1. Pre-stage checks

```powershell
git status --short
git diff --cached --name-only          # must print nothing (empty index)
Get-Content analysis/phase7g2b-economy-leveling/closure/publication_audit-final.json | Select-String '"clean"'
```

## 2. Stage exactly the reviewed list

```powershell
git add --pathspec-from-file=analysis/phase7g2b-economy-leveling/closure/commit_paths.txt
```

## 3. Audit the staged set

The staged names must equal the list. Nothing may remain untracked or modified, and no
ignored or private path may be staged.

```powershell
$listed = Get-Content analysis/phase7g2b-economy-leveling/closure/commit_paths.txt | Where-Object { $_ } | Sort-Object
$staged = git diff --cached --name-only | Sort-Object
Compare-Object $listed $staged         # must print nothing
git status --porcelain=v1 --untracked-files=all   # must show only staged entries
$staged | Where-Object { $_ -match '(^|/)private/|^\.local/|^recovered-client/|\.(apk|obb|npk|so|nxs|png)$' }   # must print nothing
git diff --cached --stat | Select-Object -Last 1
```

If any check prints something unexpected, unstage with `git restore --staged .` and
stop.

## 4. Commit

```powershell
git commit -F - @'
Complete Phase 7G-2B passive economy and leveling

Source-derived salary, EXP and level-up growth, regeneration and spell
points under the 7G-2A match runtime, with approved catch-up and legacy
combat-before-salary policy. Owner-approved C1-C3 supersession, independent
economy oracle and 15-scenario seal. Separate guest L0 and one-client
180 s economy proof. Opus review SOUND WITH REQUIRED FIXES; F1 cooldown-UI
notify accepted as a limitation (7K); F8 identifying prose redacted.
Active runner run_tests_closure.py: 610 run / 609 pass / N1 only.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01JSgNQqXDjWxy4grQuYjyXa
'@
git show --stat --oneline HEAD | Select-Object -First 5
```

## 5. Push

```powershell
git push origin main
git status -sb                          # expect: ## main...origin/main with no ahead count
```
