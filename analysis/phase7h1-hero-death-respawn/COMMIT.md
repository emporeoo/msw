# 7H-1 owner commit instructions

The agent does not stage, commit or push. Run these from `D:\projects\superwar` in
PowerShell 5.1.

[commit_paths.txt](commit_paths.txt) is the exact reviewed list, one repository-relative
path per line. It contains every modified or untracked non-ignored path in the working tree
at closure, and nothing under an ignored or `private/` location.
[publication_audit.json](publication_audit.json) must say `"clean": true`.

Baseline: `HEAD` `b59496d` (7G-2B). The commit contains:
- two modified production files (`combat_damage.py`, `match_runtime.py`);
- three new production files (`hero_lifecycle.py`, `hero_death_data.json`,
  `test_phase7h1_hero_death.py`);
- `HANDOFF.md` and `ROADMAP.md`;
- the phase folder.

No accepted test, seal or historical record changes.

## 1. Pre-stage checks

```powershell
git status --short
git diff --cached --name-only          # must print nothing (empty index)
Get-Content analysis/phase7h1-hero-death-respawn/publication_audit.json | Select-String '"clean"'
```

## 2. Stage exactly the reviewed list

```powershell
git add --pathspec-from-file=analysis/phase7h1-hero-death-respawn/commit_paths.txt
```

## 3. Audit the staged set

The staged names must equal the list. Nothing may remain untracked or modified, and no
ignored or private path may be staged.

```powershell
$listed = Get-Content analysis/phase7h1-hero-death-respawn/commit_paths.txt | Where-Object { $_ } | Sort-Object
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
Complete Phase 7H-1 hero death, hero-kill rewards and respawn

Controlled source-backed hero kill through the authoritative damage path
(fail-closed; one solo first-blood kill per match, no assists), source
reward/statistics, 461/248/251 then 249 next frame, reborn countdown in
phase_500_1 and faction-well respawn (247). Owner re-scope recorded in
SCOPING_ADDENDUM; organic hero attack, assists and repeat kills move to 7H-2.
Opus review: engine SOUND after bounded repairs (461 kill events, coincident
salary and level-while-dead tests, settlement refusal, live tooling).
Original-client receiver proof passed with byte-identical restore.
Runner run_tests.py: 649 run / 648 pass / N1 only, no exclusions.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01RzjpgpQdhxCPEmUDyqQ14M
'@
git show --stat --oneline HEAD | Select-Object -First 5
```

## 5. Push

```powershell
git push origin main
git status -sb                          # expect: ## main...origin/main with no ahead count
```
