"""Prepare native cell attribution and add/remove/restore checks for actual buildings."""
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
PREVIOUS = OUT.parent / 'phase7c9-collision-replication'
PROBE = '''
def _phase7d1_dynamic():
    import mapper, json, game3d, os, C_file, struct, hashlib
    result = dict(buildings=[], checks=[])
    def save(name, data):
        with open(os.path.join(game3d.get_doc_dir(),'phase7d1-'+name),'wb') as stream:
            stream.write(data)
    def add(row):
        info = dict(row['mapper'])
        info['shape'] = mapper.SHAPE_CIRCLE if info['shape']=='circle' else mapper.SHAPE_OBB
        return mapper.AddBuilding(info)
    def mask(faction,layer):
        guid = 900000+faction
        mapper.SetParentTile(guid,layer,-495.,-519.,0.)
        raw = C_file.get_res_file('maps/5v5_marvel'+('_inquanshui' if layer else '')+'.map','')
        xmin,zmin = struct.unpack_from('<2i',raw,8)
        cell,nx,nz = struct.unpack_from('<3i',raw,24)
        return ''.join(chr(128 if mapper.IsObstacle2(guid,float(xmin+(ix+.5)*cell),float(zmin+(iz+.5)*cell)) else 0)
            for iz in range(nz) for ix in range(nx))
    try:
        if not mapper.Create('', '5v5_marvel', 0):
            raise ValueError('mapper create failed')
        mapper.SetFPS(30)
        mapper.SetObstacleTable({(0,12):0,(1,13):0})
        mapper.SetUseWorldCoor(False)
        mapper.SetRunEnv(mapper.RUN_ENV_SERVER)
        mapper.CreateSubTile(3,0,0,0,0.,'5v5_marvel_inquanshui',0.)
        mapper.SetObstacleTableByTile(3,{(0,12):0,(1,13):0})
        for faction in (1,2):
            mapper.AddUnit(dict(id=900000+faction,faction=faction,x=-495.,z=-519.,radius=2.,
                model_radius=5.5,speed=36.,priority=0,map_class=faction-1,obstacle_class=9+faction,
                flying=False,steering_speed=999.,walkable_angle=999.,enable_portal=True,tile_id=0))
            mapper.SetNoObstacle(900000+faction,True)
        bases = {}
        for faction in (1,2):
            for layer in (0,3):
                data = mask(faction,layer)
                bases[faction,layer] = data
                save('base-%d-%d.bin'%(faction,layer),data)
        for row in __BUILDINGS__:
            guid = row['mapper']['id']
            added = add(row)
            record = dict(building=row,added=added,footprints=[])
            for faction in (1,2):
                for layer in (0,3):
                    base = bases[faction,layer]
                    data = mask(faction,layer)
                    removed_terrain = sum(a!='\\x00' and b=='\\x00' for a,b in zip(base,data))
                    record['footprints'].append(dict(faction=faction,layer=layer,
                        cells=[i for i,(a,b) in enumerate(zip(base,data)) if a=='\\x00' and b!='\\x00'],
                        removed_terrain=removed_terrain))
            mapper.RemoveBuilding(guid)
            clean = mask(1,0)
            record['removal_restores_base'] = clean == bases[1,0]
            result['buildings'].append(record)
        for row in __BUILDINGS__:
            add(row)
        for faction in (1,2):
            for layer in (0,3):
                data = mask(faction,layer)
                save('all-%d-%d.bin'%(faction,layer),data)
        target = __BUILDINGS__[0]
        guid = target['mapper']['id']
        before = mask(1,0)
        disabled = mapper.SetDisableQuery(guid,True)
        after_disable = mask(1,0)
        enabled = mapper.SetDisableQuery(guid,False)
        after_enable = mask(1,0)
        mapper.RemoveBuilding(guid)
        removed = mask(1,0)
        add(target)
        restored = mask(1,0)
        result['checks'].append(dict(id=guid,disable_return=disabled,enable_return=enabled,
            disable_changed_cells=sum(a!=b for a,b in zip(before,after_disable)),
            enable_restores=before==after_enable,
            remove_changed_cells=sum(a!=b for a,b in zip(before,removed)),
            restore_exact=before==restored))
        save('dynamic.json',json.dumps(result))
        print('PHASE7D1_DYNAMIC_OK '+str(len(result['buildings'])))
    except Exception as error:
        save('dynamic-error.txt',str(error))
        print('PHASE7D1_DYNAMIC_ERROR '+str(error))
    finally:
        mapper.Terminate()
_phase7d1_dynamic()
'''


if __name__ == '__main__':
    buildings = json.loads((PREVIOUS / 'mapper_buildings.json').read_text())
    (OUT / 'private/dynamic_probe.py').write_text(PROBE.replace('__BUILDINGS__', repr(buildings)))
    print('Prepared isolated native footprints for', len(buildings), 'actual buildings')
