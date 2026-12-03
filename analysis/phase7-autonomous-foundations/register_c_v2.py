"""Regenerate production_successors_c.json from C_SCOPE; every row needs an explicit reason."""
import json
import subprocess

import successors

# Assignment's shared-core successor layer also records dependency-ready roster work.
C_SCOPE = {
    'server/combat_gateway/actors.py': '7K-2 isolated internal source-roster actors with explicit selected-member names; default live callers and legacy fallback names unchanged',
    'server/combat_gateway/kit_buff_attribute_data.json': '7K-1A pinned source10846104/4001808 attribute buffs with constant-power caster-level bonuses; no new cast or item activation',
    'server/combat_gateway/kit_shield_data.json': '7K-1A pinned actual1007413-1007416 armor/shield buff rows; no hero cast or roster acceptance',
    'server/combat_gateway/kit_buff_callbacks.py': '7K-1A source100130 neutral periodic lifecycle; no passive activation or other callback effect support',
    'server/combat_gateway/kit_buff_callback_data.json': '7K-1A hash-gated source100130 buff/callback literals; zero cure and first tick after expiry retained',
    'server/combat_gateway/kit_switching.py': '7K-1A source default QWER and atk1 ordinary-attack switching with automatic return on neutral unit clock; passive/custom switching gated',
    'server/combat_gateway/kit_switch_data.json': '7K-1A pinned source default QWER switch cooldown/cancel flags and notification opcode',
    'server/combat_gateway/roster_learning_data.json': '7K-2 pinned all91 slot/upgrade metadata; explicitly learning-only and no new cast exposure',
    'server/combat_gateway/roster_birth.py': '7K-2 internal source pre-passive birth packet builder for all91, guarded initial state; no live route',
    'server/combat_gateway/roster_birth_data.json': '7K-2 pinned source PackBaseData/PackModData pre-passive templates for all91; no K0 acceptance',
    'server/combat_gateway/kit_coroutines.py': '7K-1A pinned source/bytecode neutral coroutine timers, nested waits, cancellation and animation callback bridge; scaled modes gated',
    'server/combat_gateway/roster_data.json': '7K-2 source templates and pre-passive initial states for offline all91 shell construction; no K0 or live exposure claim',
    'server/combat_gateway/kit_animation.py': '7K-1A source animation clocks/events with neutral match-clock integration; no geometry execution',
    'server/combat_gateway/kit_shields.py': '7K-1A source buff-owned shield effects, typed absorption, break/delete and existing attack integration',
    'server/combat_gateway/kit_attributes.py': '7K-1A source modifier arithmetic and geometry-independent attribute triggers',
    'server/combat_gateway/kit_random.py': '7K-1A match-owned seeded roll service with explicit replacement-server seed policy',
    'server/combat_gateway/kit_casting.py': '7K-1A source forbid/effect eligibility and resource cost checks/consumption/callbacks',
    'server/combat_gateway/tower_combat.py': '7K-1A kits attribute consumers for tower physical damage and hero attacks on buildings; prior tower scaling retained',
    'server/combat_gateway/kit_core.py': '7K-1A spell lifecycle, learning, cooldown, animation/coroutine ownership, buff timers/groups/shields/forbids and source post-add/lifecycle/resource callbacks',
    'server/combat_gateway/kit_core_data.json': '7K-1A generated hash-locked spell/buff/attribute/cast-effect/lifesteal data',
    'server/combat_gateway/kit_damage.py': '7K-1A spell damage and cure pipeline (DealDamage/DealCure)',
    'server/combat_gateway/kit_input.py': '7K-1A opcode 124 learning and 489 action-3 spell casts',
    'server/combat_gateway/kit_selection.py': '7K-1A OD-A1 approved selection lifecycle with fail-closed domain',
    'server/combat_gateway/basic_attack.py': '7K-1A attack commands break a kit channel; no auto recast during a kit spell',
    'server/combat_gateway/gameplay_start.py': '7K-1A route kit input before basic attacks when kits are enabled',
    'server/combat_gateway/combat_damage.py': '7K-1A kit engine ownership on the shared combat state',
    'server/combat_gateway/match_runtime.py': '7K-1A advance kit timers on the match clock',
    'server/combat_gateway/match_economy.py': '7K-1A attribute notify codes and source mana/resource/level-up callbacks; prior tower scaling retained',
    'server/combat_gateway/server.py': '7K-1A default-off --kits flag',
    'server/combat_gateway/static_world.py': '7K-1A kit flag and 7K-2 internal source-roster birth/world state binding; live selection unchanged',
    'server/combat_gateway/paired_match.py': '7K-1A pass the kits flag into paired combat',
    'server/combat_gateway/README.md': '7K-1A operation of the --kits flag',
}


def main():
    entry = json.loads((successors.HERE / 'entry.json').read_text())
    b = json.loads((successors.HERE / 'production_successors.json').read_text())
    b_result = {n: r['resulting_sha256'] for n, r in {**b['files'], **b.get('added', {})}.items()}
    files, added = {}, {}
    for name, reason in C_SCOPE.items():
        path = successors.ROOT / name
        if not path.exists():
            continue
        current = successors.sha(path)
        base = b_result.get(name, entry['tracked'].get(name))
        if base is None:
            added[name] = dict(reason=reason, resulting_sha256=current)
        elif current != base:
            files[name] = dict(reason=reason, original_sha256=base, resulting_sha256=current)
    untracked = subprocess.check_output(['git', 'ls-files', '--others', '--exclude-standard', '--', 'server'],
                                        cwd=successors.ROOT, text=True).splitlines()
    stray = {n for n in untracked if '/tests/' not in n} - set(added) - set(b.get('added', {}))
    assert not stray, 'unscoped added production: %s' % sorted(stray)
    value = dict(baseline_head=entry['head'], checkpoint='C',
                 authorization='Owner Autonomous Development Assignment 1', files=files, added=added)
    successors.C_MANIFEST.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')
    successors.current()
    import golden_successors
    for kind in golden_successors.SOURCES:
        golden_successors.companion(kind, golden_successors.load(kind), write=True)
    print(json.dumps(dict(changed=sorted(files), added=sorted(added))))


if __name__ == '__main__':
    main()
