"""Compare replacement positions with private matching-ARM64 native oracle traces."""
import hashlib
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from server.combat_gateway.collision import StaticMapper
from server.combat_gateway.mapper import MapperAssets, DATA


if __name__ == '__main__':
    assets = MapperAssets(OUT/'private/maps')
    path = OUT/'private/oracle-buildings.json'
    rows = json.loads(path.read_text())
    inputs = json.loads((OUT/'native_oracle_inputs.json').read_text())
    assert [r['case'] for r in rows] == inputs, 'stale oracle inputs'
    results = []
    for row in rows:
        case = row['case']
        mapper = StaticMapper(assets.grid(1,0),*case['start'],36)
        errors = []
        for i,expected in enumerate(row['positions']):
            elapsed = (i+1)*1000//15
            if case.get('layers') and elapsed in (1000,7000):
                mapper.set_grid(assets.grid(1,3 if elapsed==1000 else 0))
            if case['reset']:
                mapper.reset_trace()
            x,z = mapper.step(case['angle'],elapsed-i*1000//15)
            errors.append(math.hypot(x-expected['x'],z-expected['z']))
        assert len(errors)==case['frames']
        results.append(dict(name=case['name'],positions=len(errors),max_position_error=max(errors)))
    record = dict(native_sha256=DATA['native_sha256'],oracle_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        native_mode='RUN_ENV_SERVER on exact ARM64 client',original_dedicated_server_tested=False,
        static_buildings=42,cases=len(results),positions=sum(r['positions'] for r in results),
        maximum_position_error=max(r['max_position_error'] for r in results),results=results)
    (OUT/'native_oracle_validation.json').write_text(json.dumps(record,indent=2)+'\n')
    print(json.dumps({k:v for k,v in record.items() if k!='results'}))
    assert record['maximum_position_error']==0
