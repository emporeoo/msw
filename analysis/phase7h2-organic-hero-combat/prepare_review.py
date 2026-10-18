"""Record review provenance without changing prior evidence or device state."""
from datetime import datetime, timezone
import json
from baseline import ROOT, PHASE, sha
from contract_replacements import REPLACEMENTS
from pin_implementation import verify_history, REASONS


def save(path, record):
    with path.open('x', encoding='utf-8') as stream:
        json.dump(record, stream, indent=2)
        stream.write('\n')


def main():
    baseline = verify_history()
    timestamp = datetime.now(timezone.utc).isoformat()
    production = {}
    for name, expected in baseline['production'].items():
        actual = sha(ROOT / name)
        if expected != actual:
            production[name] = dict(original_sha256=expected, current_sha256=actual,
                reason=REASONS[(ROOT / name).stem])
    name = 'server/combat_gateway/hero_combat_data.json'
    production[name] = dict(original_sha256=None, current_sha256=sha(ROOT / name),
        reason='literal-extracted model radii and complete source COMBAT_LIST')
    proposal = PHASE / 'TEST_SUPERSESSION_PROPOSAL.md'
    save(PHASE / 'pin_supersession.json', dict(timestamp_utc=timestamp,
        baseline_head=baseline['head'], prior_runner=baseline['latest_runner'],
        prior_manifest_unchanged=True, preserved_historical_paths=len(baseline['protected']),
        frozen_scope_sha256=sha(PHASE / 'scope_freeze.json'),
        production_pin_authority='owner request section 5', entries=production,
        accepted_test_contracts=dict(status='owner approved', active=False, superseded=REPLACEMENTS,
            owner_approval_sha256=sha(PHASE / 'owner_approval.json'),
            proposal_sha256=sha(proposal), replacements=REPLACEMENTS,
            original_source_hashes={name: baseline['protected'][name] for name in (
                'server/combat_gateway/tests/test_phase7f2_attack.py',
                'server/combat_gateway/tests/test_phase7h1_hero_death.py')},
            replacement_source_sha256=sha(ROOT / 'server/combat_gateway/tests/test_phase7h2_hero_combat.py'))))
    assert json.loads((PHASE / 'owner_approval.json').read_text())['replacements'] == REPLACEMENTS
    run = PHASE / 'private/live/attempt-4'
    provenance = json.loads((run / 'proof-provenance.json').read_text())
    for name, expected in provenance['production_hashes'].items():
        assert sha(ROOT / 'server/combat_gateway' / name) == expected, name
    state = json.loads((run / 'organic-final.json').read_text())['state']
    chase = [row for row in state['attacks']['results']
             if row['event'] == 'command' and row.get('result') == 'chasing']
    starts = [row for row in state['attacks']['results'] if row['event'] == 'start']
    assert chase and starts and chase[0]['tick'] < starts[0]['tick']
    save(PHASE / 'live/provenance-attempt-4.json', dict(timestamp_utc=timestamp,
        final_production_hashes_match=True, **provenance,
        evidence_sha256=sha(run / 'proof-provenance.json'),
        chase_commands=len(chase), first_chase_tick=chase[0]['tick'], first_cast_tick=starts[0]['tick'],
        controlled_damage_events=len(state['results']),
        tier='CONFIRMED original-client commands and final-production authoritative state'))
    names = ('a4-combat-ready', 'a4-after-move', 'a4-first-attack',
             'a4-camera-held', 'a4-both-reborn-at-well')
    save(PHASE / 'live/visual-attempt-4.json', dict(timestamp_utc=timestamp,
        method='Codex inspection of original screenshots, no image modification',
        screens={name: dict(path='private/ui/' + name + '.png',
            sha256=sha(PHASE / 'private/ui' / (name + '.png'))) for name in names},
        observed=dict(original_joystick_movement=True, original_attack_pose=True,
            target_hp_below_full=True, enemy_well_camera=True, iron_man_returned_model=True,
            captain_america_returned_label_bar_and_occluded_model=True),
        camera='Original minimap press; no injected camera or state writes',
        limitations=['Still images do not prove the complete spawn animation.',
            'Both heroes revive at the same source well position; Captain America is partly occluded.',
            'Initial enemy positions are the disclosed fixture, not natural cross-map traversal.',
            'The final well image was captured after the bounded gateway proof ended; client state remained rendered.']))
    print('Recorded exact pins, approved contracts, final live provenance and visual inspection')


if __name__ == '__main__':
    main()
