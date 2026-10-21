"""Deterministic proposal of hero implementation batches (a planning aid, not an authorization).

Rules (see PHASE7K_EQ2_PROPOSED_ROADMAP.md):
  * 1001 Captain America is the foundation vehicle (7K-1A/1B) and is excluded here.
  * Benefit-AI heroes (PvE Clash enemy pool) come first, then the rest.
  * Heroes with a gated family (F17 obstacle, F19 control/vehicle, F20 layer/different space,
    F21 model/transform, F24 special lifecycle) are separated from ungated heroes.
  * Within a group, heroes are ordered by residual primitive count (primitives used by fewer than
    ten heroes), then by script lines, and cut into batches of at most BATCH heroes.
  * Heroes with residual >= TAIL are placed in a separate "unique mechanics" tail.
"""
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import srcview as s  # noqa: E402

BATCH = 12
TAIL = 17


def main():
    rows = [r for r in csv.DictReader(open(s.DATA / 'hero_kit_matrix.csv', encoding='utf-8')) if r['hero'] != '1001']
    key = lambda r: (int(r['residual_below_10']), int(r['script_lines']), int(r['hero']))  # noqa: E731
    tail = sorted((r for r in rows if int(r['residual_below_10']) >= TAIL), key=key)
    rest = [r for r in rows if int(r['residual_below_10']) < TAIL]
    groups = [
        ('AI-ungated', [r for r in rest if r['benefit_ai'] == '1' and not r['gated_families']]),
        ('AI-gated', [r for r in rest if r['benefit_ai'] == '1' and r['gated_families']]),
        ('human-ungated', [r for r in rest if r['benefit_ai'] == '0' and not r['gated_families']]),
        ('human-gated', [r for r in rest if r['benefit_ai'] == '0' and r['gated_families']]),
    ]
    batches = []
    for name, members in groups:
        members = sorted(members, key=key)
        for i in range(0, len(members), BATCH):
            chunk = members[i:i + BATCH]
            batches.append(dict(group=name, index=i // BATCH + 1,
                                heroes=[dict(hero=r['hero'], en=r['en'], residual=int(r['residual_below_10']),
                                             lines=int(r['script_lines']), gated=r['gated_families'],
                                             pay=r['pay'] == '1') for r in chunk],
                                script_lines=sum(int(r['script_lines']) for r in chunk)))
    batches.append(dict(group='unique-mechanics-tail', index=1,
                        heroes=[dict(hero=r['hero'], en=r['en'], residual=int(r['residual_below_10']),
                                     lines=int(r['script_lines']), gated=r['gated_families'],
                                     benefit_ai=r['benefit_ai'] == '1', pay=r['pay'] == '1') for r in tail],
                        script_lines=sum(int(r['script_lines']) for r in tail)))
    (s.DATA / 'proposed_batches.json').write_text(json.dumps(dict(batch_size=BATCH, tail_threshold=TAIL,
                                                                  batches=batches), indent=1, ensure_ascii=False),
                                                  encoding='utf-8')
    for b in batches:
        print(b['group'], b['index'], len(b['heroes']), b['script_lines'],
              ', '.join('%s %s(%d%s)' % (h['hero'], h['en'], h['residual'], '*' + h['gated'] if h['gated'] else '')
                        for h in b['heroes']))


if __name__ == '__main__':
    main()
