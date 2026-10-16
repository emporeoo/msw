"""Probe remove/add replacement and overlapping faction doors at known placements."""
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
buildings = json.loads((OUT.parent / 'phase7c9-collision-replication/mapper_buildings.json').read_text())
source = '''
def _phase7d1_update_probe():
    import mapper, json, os, game3d, C_file, struct
    buildings = dict((r['mapper']['id'],r['mapper']) for r in __BUILDINGS__)
    def add(identity, placement):
        info = dict(buildings[placement])
        info['id'] = identity
        info['shape'] = mapper.SHAPE_CIRCLE
        mapper.AddBuilding(info)
    def masks(state):
        for faction in (1,2):
            guid = 900000+faction
            for layer in (0,3):
                mapper.SetParentTile(guid,layer,0.,0.,0.)
                raw = C_file.get_res_file('maps/5v5_marvel'+('_inquanshui' if layer else '')+'.map','')
                xmin,zmin = struct.unpack_from('<2i',raw,8)
                cell,nx,nz = struct.unpack_from('<3i',raw,24)
                data = ''.join(chr(128 if mapper.IsObstacle2(guid,float(xmin+(ix+.5)*cell),float(zmin+(iz+.5)*cell)) else 0)
                    for iz in range(nz) for ix in range(nx))
                name = 'phase7d1-update-%s-%d-%d.bin'%(state,faction,layer)
                with open(os.path.join(game3d.get_doc_dir(),name),'wb') as stream:
                    stream.write(data)
    try:
        mapper.Create('', '5v5_marvel', 0)
        mapper.SetFPS(30)
        mapper.SetUseWorldCoor(False)
        mapper.SetRunEnv(mapper.RUN_ENV_SERVER)
        mapper.SetObstacleTable({(0,12):0,(1,13):0})
        mapper.CreateSubTile(3,0,0,0,0.,'5v5_marvel_inquanshui',0.)
        mapper.SetObstacleTableByTile(3,{(0,12):0,(1,13):0})
        for identity in sorted(buildings):
            add(identity,identity)
        for faction in (1,2):
            mapper.AddUnit(dict(id=900000+faction,faction=faction,x=0.,z=0.,radius=2.,model_radius=5.5,
                speed=36.,priority=0,map_class=faction-1,obstacle_class=9+faction,tile_id=0))
            mapper.SetNoObstacle(900000+faction,True)
        masks('baseline')
        mapper.RemoveBuilding(21)
        add(21,22)
        masks('replace')
        mapper.RemoveBuilding(22)
        masks('overlap')
        add(22,22)
        mapper.RemoveBuilding(21)
        add(21,43)
        masks('door-replace')
        mapper.RemoveBuilding(43)
        masks('door-overlap')
        add(43,43)
        mapper.RemoveBuilding(21)
        add(21,21)
        masks('restored')
        with open(os.path.join(game3d.get_doc_dir(),'phase7d1-update-ok.txt'),'w') as stream:
            stream.write('6 states, both factions and layers')
        print('PHASE7D1_UPDATE_OK')
    except Exception as error:
        print('PHASE7D1_UPDATE_ERROR '+str(error))
    finally:
        mapper.Terminate()
_phase7d1_update_probe()
'''
(OUT / 'private/update_probe.py').write_text(source.replace('__BUILDINGS__', repr(buildings)))
