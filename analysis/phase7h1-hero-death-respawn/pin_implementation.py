"""Pin the Phase 7H-1 implementation and tooling hashes for the versioned runner.

Reads the accepted 7G-2B closure pin set as the *baseline* and records the 7H-1 state on
top of it, together with an explicit supersession record for every file whose bytes the
milestone changed. Nothing historical is rewritten: the 7G-2B files stay byte-identical
and keep owning their own phase.
"""
import hashlib
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
CLOSURE = ROOT / 'analysis/phase7g2b-economy-leveling/closure'
BASELINE = CLOSURE / 'current_hashes_v4.json'

CHANGED = {
    'server/combat_gateway/combat_damage.py':
        '7H-1 hero victim entry point, hero death settlement, reborn registry and respawn',
    'server/combat_gateway/match_runtime.py':
        '7H-1 runs the source UpdateFrame_UnitReborn countdown in the reserved 500_1 phase',
}
ADDED = (
    'server/combat_gateway/hero_death_data.json',
    'server/combat_gateway/hero_lifecycle.py',
    'server/combat_gateway/tests/test_phase7h1_hero_death.py',
    'analysis/phase7h1-hero-death-respawn/extract_hero_death_data.py',
    'analysis/phase7h1-hero-death-respawn/freeze_scope.py',
    'analysis/phase7h1-hero-death-respawn/golden_hero_death.py',
    'analysis/phase7h1-hero-death-respawn/golden_candidate.json',
    'analysis/phase7h1-hero-death-respawn/hero_death_data.json',
    'analysis/phase7h1-hero-death-respawn/hero_death_oracle.py',
    'analysis/phase7h1-hero-death-respawn/scoping_frozen.json',
    'analysis/phase7h1-hero-death-respawn/source_hashes.json',
    'analysis/phase7h1-hero-death-respawn/run_live.py',
    'analysis/phase7h1-hero-death-respawn/publication_audit.py',
    'analysis/phase7h1-hero-death-respawn/SCOPING.md',
    # Opus review tooling (FINAL_REVIEW F8/F9).
    'analysis/phase7h1-hero-death-respawn/review/db_review.py',
    'analysis/phase7h1-hero-death-respawn/live/device_session.py',
    'analysis/phase7h1-hero-death-respawn/live/ui.py',
    'analysis/phase7h1-hero-death-respawn/live/client_observer.py',
    'analysis/phase7h1-hero-death-respawn/live/guest_proofs.py',
    'analysis/phase7h1-hero-death-respawn/live/analyze_live.py',
)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    baseline = json.loads(BASELINE.read_text())
    current = {}
    supersession = {}
    for name, value in baseline.items():
        actual = sha(ROOT / name)
        current[name] = actual
        if actual != value:
            supersession[name] = dict(original_sha256=value, current_sha256=actual,
                                      reason=CHANGED.get(name, 'unexpected baseline drift'))
    for name, reason in CHANGED.items():
        actual = sha(ROOT / name)
        if name not in supersession:
            supersession[name] = dict(original_sha256=baseline.get(name),
                                      current_sha256=actual, reason=reason)
        current[name] = actual
    for name in ADDED:
        current[name] = sha(ROOT / name)
        supersession[name] = dict(original_sha256=None, current_sha256=current[name],
                                  reason='new in 7H-1')
    unexpected = sorted(set(supersession) - set(CHANGED) - set(ADDED))
    if unexpected:
        raise SystemExit('unexpected baseline drift: %s' % (unexpected,))
    (OUT / 'current_hashes.json').write_text(json.dumps(current, indent=1, sort_keys=True) + '\n')
    (OUT / 'pin_supersession.json').write_text(json.dumps(dict(
        phase='7H-1',
        baseline_pins='analysis/phase7g2b-economy-leveling/closure/current_hashes_v4.json',
        baseline_pins_sha256=sha(BASELINE),
        note='The 7G-2B pin file and every 7G-2B record stay byte-identical. This record '
             'states exactly which production bytes 7H-1 changed and why.',
        entries=dict(sorted(supersession.items()))), indent=1, sort_keys=True) + '\n')
    print(json.dumps(dict(pins=len(current), superseded=len(supersession),
                          changed=sorted(CHANGED), added=len(ADDED)), indent=1))


if __name__ == '__main__':
    main()
