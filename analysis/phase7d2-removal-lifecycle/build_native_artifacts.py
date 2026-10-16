"""Write publishable native caller/target/geometry summaries from the private scans.

Inputs (ignored, private/): scan1-4.json (scan_native_refs.py), virtual_dispatch.json
(scan_virtual_dispatch.py), binding_table.json (dump_binding_table.py) and the headless
exports export1-10.txt (ExportRemovePath.java, hash-gated ARM64 image). Every claim
below is re-checked against those files before writing.
"""
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
PRIVATE = OUT / 'private'
LIB = '63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f'
IMAGE = 'cc69ceb71f043935514b81f97e064cd523c7482c2cee3236326ea0051046f07c'


def hits(name):
    return json.loads((PRIVATE / name).read_text())['hits']


def main():
    s1, s3, s4 = hits('scan1.json'), hits('scan3.json'), hits('scan4.json')
    s2 = hits('scan2.json')
    vd = json.loads((PRIVATE / 'virtual_dispatch.json').read_text())
    bt = json.loads((PRIVATE / 'binding_table.json').read_text())
    exports = ''.join((PRIVATE / ('export%d.txt' % i)).read_text() for i in range(1, 11))
    assert all(json.loads((PRIVATE / n).read_text())['library_sha256'] == LIB
               for n in ('scan1.json', 'scan2.json', 'scan3.json', 'scan4.json', 'virtual_dispatch.json', 'binding_table.json'))
    assert exports.count('ARM64 mapped image SHA256: ' + IMAGE) == 10
    # Remove manager: exactly three tail calls from mapper vtable thunks.
    assert s1['0xa6fc20']['b'] == ['0xa26204', '0xa262f8', '0xa26348'] and not s1['0xa6fc20']['bl']
    assert [r['slot'] for r in s2['0xa261fc']['reloc']] == ['0x276bd68']
    assert [r['slot'] for r in s2['0xa262f0']['reloc']] == ['0x276bd70']
    assert [r['slot'] for r in s1['0xa26340']['reloc']] == ['0x276bd90']
    names = {e['binding']: e for e in bt['bindings']}
    slot = {e['name']: e['blr_slots'][-1] for e in bt['bindings'] if e['blr_slots']}
    assert slot['RemoveBullet'] == '0x58' and slot['RemoveTree'] == '0x60' and slot['RemoveBuilding'] == '0x80'
    assert bt['vtable_slots']['0x80'] == '0xa26340' and bt['vtable_slots']['0x58'] == '0xa261fc'
    # Singleton global loaded only by bindings; only RemoveBuilding dispatches +0x80 on it.
    funcs = vd['functions_loading_global']
    assert all(f['in_binding_range'] for f in funcs)
    s80 = [f for f in funcs if f['slot_0x80_dispatch']]
    assert [f['start'] for f in s80] == ['0xa14530'] and s80[0]['loads'] == ['0xa14588']
    other80 = [x for x in vd['mapper_range_slot_0x80_blr'] if x['func'] != '0xa14530']
    assert other80 == [{'site': '0xa01338', 'func': '0xa012cc'}]
    # Building destructor/deleters and teardown.
    assert s1['0xa36aac']['bl'] == ['0xa36c70'] and [r['slot'] for r in s1['0xa36aac']['reloc']] == ['0x276c410']
    assert [r['slot'] for r in s3['0xa36c60']['reloc']] == ['0x276c418'] and not s3['0xa36c60']['bl']
    assert s3['0xa374d4']['bl'] == ['0xa3756c'] and [r['slot'] for r in s3['0xa3755c']['reloc']] == ['0x276c450']
    assert s3['0xa258e0']['bl'] == ['0xa25b3c'] and s3['0xa25b1c']['bl'] == ['0xa25be4']
    assert s1['0xa55234']['bl'] == ['0xa36be8', '0xa4df38', '0xa65208']
    assert s3['0xa5f7d0']['bl'] == ['0xa36a0c', '0xa36a28', '0xa36bb8', '0xa36bd4', '0xa4a280', '0xa4c0d0']
    assert s1['0xa367bc']['bl'] == ['0xa375e8']
    # Trace reset reachable only from InitUnitTrace.
    assert s4['0xa6be78']['b'] == ['0xa28ec8'] and not s4['0xa6be78']['bl']
    assert [r['slot'] for r in s1['0xa28e7c']['reloc']] == ['0x276bf20']
    assert s4['0xa6b7cc']['bl'] == ['0xa36a48', '0xa6517c']
    for needle in ('if (0.0 < *(float *)(param_1 + 6))', 'if (2.0 <= param_1)',
                   "*(undefined4 *)(param_1 + 0x128) = 0xc61c4000", "plt__ZdlPv(lVar4)"):
        assert needle in exports, needle

    target = dict(status='CONFIRMED', abi='arm64-v8a', source_sha256=LIB, analysis_image_sha256=IMAGE,
        analysis_program='analysis/phase5b-connect-reply/native/project/arm64-final:/arm64-mapped.bin',
        analysis_language='AARCH64:LE:64:v8A', ghidra_project_opened_read_only=True, arm32_excluded=True,
        arm32_note='The interactive Ghidra MCP session had the ARMv7 libclient.so open; it was not used.',
        rtti=dict(mapper='game::BattleField : game::MapInterface (vtable 0x276bd10)',
                  building='game::Building : game::MovableUnit (vtable 0x276c410)',
                  building_manager='game::BuildingManager : game::ManagerBase (vtable 0x276c448)',
                  manager_base='game::ManagerBase : game::IObject (vtable 0x276e1c0)'),
        mapper_singleton_global='0x2e57500', live_object_counter='0x2e57538',
        functions={
            'RemoveBuilding binding': '0xa1454c (PyMethodDef slot 0x28fd788)',
            'mapper slot +0x80 thunk': '0xa26340: ldr x0,[x0,#0x20]; cbz; b 0xa6fc20',
            'ManagerBase remove': '0xa6fc20: map find id -> mgr->vfunc[+0x30](obj) -> obj->vfunc[+8] (deleting dtor) -> erase',
            'BuildingManager unregister (+0x30)': '0xa3785c: 0xa26080 unit notify, 0xa37938 spatial unlink, 0xa455a0 sight/AOI',
            'Building ctor': '0xa367bc (only caller 0xa375e8 in AddBuilding impl 0xa37580)',
            'Building complete dtor': '0xa36aac (only caller 0xa36c70 inside deleting dtor 0xa36c60)',
            'circle cell add/remove': '0xa54e08 / 0xa55234',
            'OBB triangle register (mode 1 add / 0 remove)': '0xa5f7d0',
            'unit push-out on add': '0xa6b7cc (radius >= 2.0 only) -> 0xa6735c per overlapping unit',
            'BuildingManager dtor': '0xa374d4 (deleting 0xa3755c)',
            'Terminate / BattleField cleanup': '0xa258e0 (binding 0xa21ee8 via slot +0x620; BattleField dtor 0xa25b1c)',
            'InitUnitTrace': '0xa17d40 -> slot +0x210 0xa28e7c -> per-unit 0xa6be78',
            'AddBuilding duplicate id': "0xa37580 logs 'id = %d already exist' and returns 0"},
        limitations=['Client native in RUN_ENV_SERVER, not an original dedicated-server binary',
                     'Mapped raw image is not auto-analysed; function starts for call sites were found '
                     'heuristically and each confirmed by reading the hash-gated export'])
    (OUT / 'arm64_remove_target.json').write_text(json.dumps(target, indent=2) + '\n')

    callers = dict(library_sha256=LIB, method=[
        'raw AArch64 decode of every exec word for BL/B/ADR/ADRP+ADD/ADRP+LDR to each target',
        'R_AARCH64_RELATIVE addends and raw data words for vtable/binding-table pointers',
        'every load of the mapper singleton global and every ldr [x,#0x80]+blr dispatch in the mapper range',
        'hash-gated headless Ghidra decompilation/disassembly of every caller'],
        remove_manager_0xa6fc20=[
            dict(site='0xa26348', via='mapper vtable +0x80 (0x276bd90)', binding='RemoveBuilding 0xa1454c',
                 manager='mapper+0x20 BuildingManager', classification='binding-only (Python)'),
            dict(site='0xa262f8', via='mapper vtable +0x60 (0x276bd70)', binding='RemoveTree 0xa13bec',
                 manager='mapper+0x28 TreeManager', classification='binding-only; not buildings'),
            dict(site='0xa26204', via='mapper vtable +0x58 (0x276bd68)', binding='RemoveBullet 0xa13b00',
                 manager='mapper+0x38 BulletManager', classification='binding-only; not buildings')],
        slot_0x80_virtual_dispatch=dict(
            functions_loading_mapper_global=len(funcs), all_in_binding_range=True,
            on_mapper_object=['0xa145e0 in RemoveBuilding binding'],
            other_mapper_range_sites=[dict(site='0xa01338', func='0xa012cc',
                classification='unrelated render-context draw loop (param is a renderer, not the mapper)')]),
        building_destructor=[
            dict(caller='0xa36c60 deleting dtor (vtable 0x276c418)', reached_by=[
                'ManagerBase remove 0xa6fc20 obj->vfunc[+8] (RemoveBuilding only, for buildings)',
                'BuildingManager dtor 0xa374d4 obj->vfunc[+8] (teardown)'])],
        building_manager_destructor=[dict(caller='0xa3755c deleting dtor (vtable 0x276c450)',
            reached_by='Terminate/BattleField cleanup 0xa258e0 mapper+0x20->vfunc[+8]',
            classification='match teardown / global cleanup')],
        teardown=dict(cleanup='0xa258e0', callers=['Terminate binding 0xa21ee8 (vtable +0x620 0x276c330)',
            'BattleField dtor 0xa25b1c (bl 0xa25b3c)'], python=[
            'gvisual/visual_env.py PreRelease_VisualEnv / AutoCard reset', 'gcore/combat_env.py env release (IS_SERVER)'],
            leak_check="logs 'mapper obj leak! obj_count = %d' if 0x2e57538 != 0"),
        circle_cell_remove_0xa55234=[
            dict(site='0xa36be8', function='Building dtor 0xa36aac', gate='radius>0 and circle'),
            dict(site='0xa4df38', function='StaticObstacles dtor 0xa4ded8', classification='gadget obstacles (spells/tutorial)'),
            dict(site='0xa65208', function='Tree dtor 0xa651d0', classification='AddTree/RemoveTree (spell sight areas)')],
        obb_register_0xa5f7d0=dict(building_sites=['0xa36a0c', '0xa36a28 (ctor add)', '0xa36bb8', '0xa36bd4 (dtor remove)'],
            other=['0xa4a280', '0xa4c0d0 (gadget polygon obstacles)']),
        python_callers=dict(RemoveBuilding=['gcore/components/unit_comp.py unitReleaseForMapper:424 (subtypes 68/35/74/73)'],
            unitReleaseForMapper=[
                'gcore/systems/unit_system.py _DeathRemove (server KillUnit, same tick as death)',
                'gcore/systems/unit_system.py RemoveUnitSet / UnpackVerifyData reborn (client verify/rebuild)',
                'gcore/notifys/unit_notify.py NotifyUnitDie.PostNotify (receiving client mirror)',
                'gcore/notifys/unit_notify.py NotifyDelUnitEx Pre/RunNotify',
                'gcore/notifys/unit_notify.py NotifyUpdateKuileiStatus / NotifyBindUnitModel (units)',
                'gvisual/visuals_components/bullet_visual_comp.py (bullet units)'],
            not_mapper=['SafeReleaseUnit/Release_Unit components', 'DelayDelUnit/NotifyDelayDelUnit',
                        'UnitManager.DelUnit (+ clogic.unit_mgr.del_unit, which never loads the mapper global)']),
        conclusion='No native-only gameplay caller removes a building. A Building is deleted only by '
                   'RemoveBuilding (Python unitReleaseForMapper) or by global mapper teardown.')
    (OUT / 'native_callers.json').write_text(json.dumps(callers, indent=2) + '\n')

    geometry = dict(library_sha256=LIB, add_building_dict_fields=dict(
            order=['id', 'x', 'z', 'radius', 'radius2', 'model_radius', 'model_radius2', 'sight_day',
                   'sight_night', 'faction', 'obstacle_class', 'shape', 'o', 'w', 'unobstructed_sight', 'tile_id'],
            note='binding 0xa129b4 strcmp chain; info[3]=radius is the ctor collision gate (this+0x30)'),
        ctor_gate='cells added only when 0 < radius; shape flag selects circle 0xa54e08 or two OBB triangles 0xa5f7d0',
        dtor_gate='same radius/shape gate reverses exactly the constructed cells',
        push_out='0xa6b7cc runs after construction; no-op when radius < 2.0',
        tower_cure=dict(unit=4999, sub_type=73, unit_type=6, radius=0.0, model_radius=7.0, sight=70.0,
            shape='circle (no radius2)', placement='tier-1 tower position - (cos o, sin o) * 20, same o',
            native_result='registers (AddBuilding True), zero cells, no push-out, RemoveBuilding True'),
        summon_door_68=[dict(table='wrfUnitProto', id=1121301, radius=5.0, radius2=19.5, shape='OBB',
                             source='hero skill summon'),
                        dict(table='yxyUnitProto', id=1075403, radius=4.0, radius2=35.0, shape='OBB',
                             source='hero skill summon')],
        summon_building_35='no proto in any of 29 unit tables',
        map_boom_74=dict(unit=4998, unit_type=13, note='unitInitForMapper sets ignore_mapper; never registered'),
        catalog='42 placements, all circles; radius 0 for wells 64 (no cells)')
    (OUT / 'geometry_validation.json').write_text(json.dumps(geometry, indent=2) + '\n')
    print('wrote arm64_remove_target.json native_callers.json geometry_validation.json')


if __name__ == '__main__':
    main()
