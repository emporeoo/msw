"""Build a temporary read-only resource probe through the established overlay."""
import importlib.util
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('prepare_overlay', ROOT / 'dev-overrides/prepare.py')
sys.path.insert(0, str(ROOT / 'dev-overrides'))
prepare = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prepare)
build = prepare.build
PROBE = b'''
def _phase7c9_read_maps():
    import C_file, game3d, hashlib, json, os
    for suffix in ('', '_inquanshui', '_wuzhudang'):
        name = '5v5_marvel' + suffix + '.map'
        try:
            data = C_file.get_res_file('maps/' + name, '')
            if not data or data[:4] != 'VANT':
                raise ValueError('missing map or unexpected header')
            with open(os.path.join(game3d.get_doc_dir(), 'phase7c9-' + name), 'wb') as stream:
                stream.write(data)
            print('PHASE7C9_MAP ' + json.dumps(dict(name=name, size=len(data), sha256=hashlib.sha256(data).hexdigest())))
        except Exception as error:
            print('PHASE7C9_MAP_ERROR ' + name + ' ' + str(error))
_phase7c9_read_maps()

def _phase7c9_mapper_oracle():
    import mapper, math, json, game3d, os
    try:
        if not mapper.Create('', '5v5_marvel', 0):
            raise ValueError('mapper create failed')
        mapper.SetFPS(30)
        mapper.SetObstacleTable({(0, 12): 0, (1, 13): 0})
        mapper.SetUseWorldCoor(False)
        mapper.SetRunEnv(mapper.RUN_ENV_SERVER)
        mapper.CreateSubTile(3, 0, 0, 0, 0., '5v5_marvel_inquanshui', 0.)
        mapper.SetObstacleTableByTile(3, {(0, 12): 0, (1, 13): 0})
        for building in __BUILDING_CASES__:
            info = building['mapper']
            info['shape'] = mapper.SHAPE_CIRCLE if info['shape']=='circle' else mapper.SHAPE_OBB
            mapper.AddBuilding(info)
        rows = []
        for case in __ORACLE_CASES__:
            name, (x,z), angle = case['name'], case['start'], case['angle']
            mapper.AddUnit(dict(id=900001, faction=1, x=x, z=z, radius=2., model_radius=5.5,
                speed=36., priority=0, map_class=0, obstacle_class=10, flying=False,
                steering_speed=999., walkable_angle=999., enable_portal=True, tile_id=0))
            mapper.SetNoObstacle(900001, True)
            positions = []
            for i in range(case['frames']):
                dt = ((i+1)*1000//15)-(i*1000//15)
                elapsed = (i+1)*1000//15
                if case.get('layers') and elapsed in (1000,7000):
                    here = mapper.GetCurrentPositionInfo(900001)
                    mapper.SetParentTile(900001, 3 if elapsed==1000 else 0, here['x'], here['z'], angle)
                if case['reset']:
                    mapper.InitUnitTrace(900001)
                pos = mapper.MoveOneStep(900001, angle, dt)
                positions.append(pos)
            rows.append(dict(case=case, positions=positions))
            mapper.RemoveUnit(900001)
        with open(os.path.join(game3d.get_doc_dir(), 'phase7c9-oracle.json'), 'w') as stream:
            json.dump(rows, stream)
        print('PHASE7C9_ORACLE_OK')
        import C_file, struct
        for faction in (1,2):
            mapper.AddUnit(dict(id=900001, faction=faction, x=-495., z=-519., radius=2., model_radius=5.5,
                speed=36., priority=0, map_class=faction-1, obstacle_class=9+faction, tile_id=0))
            mapper.SetNoObstacle(900001, True)
            for layer,suffix in ((0,''),(3,'_inquanshui')):
                mapper.SetParentTile(900001, layer, -495., -519., 0.)
                raw = C_file.get_res_file('maps/5v5_marvel'+suffix+'.map','')
                xmin,zmin = struct.unpack_from('<2i',raw,8)
                cell,nx,nz = struct.unpack_from('<3i',raw,24)
                data = []
                for iz in range(nz):
                    for ix in range(nx):
                        data.append(chr(128 if mapper.IsObstacle2(900001,float(xmin+(ix+.5)*cell),float(zmin+(iz+.5)*cell)) else 0))
                with open(os.path.join(game3d.get_doc_dir(),'phase7c9-mask-%d-%d.bin'%(faction,layer)),'wb') as stream:
                    stream.write(''.join(data))
            mapper.RemoveUnit(900001)
        print('PHASE7C9_MASKS_OK')
    except Exception as error:
        print('PHASE7C9_ORACLE_ERROR ' + str(error))
    finally:
        mapper.Terminate()
_phase7c9_mapper_oracle()
'''


if __name__ == '__main__':
    cases = json.loads(Path(__file__).with_name('native_oracle_inputs.json').read_text())
    probe = PROBE.replace(b'__ORACLE_CASES__', repr(cases).encode('ascii'))
    buildings = json.loads(Path(__file__).with_name('mapper_buildings.json').read_text())
    probe = probe.replace(b'__BUILDING_CASES__', repr(buildings).encode('ascii'))
    prepare.build = lambda source, name: build(source + probe, name)
    sys.argv = [sys.argv[0], 'combat-observe']
    prepare.main()
