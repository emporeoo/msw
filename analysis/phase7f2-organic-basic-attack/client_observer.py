def _phase7f2_observe():
    import json
    import mapper
    import gcore.bases.notify_manager as notify
    owner = notify.NotifyManager
    current = owner.RecvNotifyMessage
    if getattr(getattr(current, 'im_func', current), '_phase7f2_installed', False):
        return
    original = current
    original_send = owner.NotifyServer
    targets = set()

    def simple(value):
        if hasattr(value, 'guid'):
            return dict(unit_guid=value.guid)
        if isinstance(value, (tuple, list)):
            return [simple(item) for item in value]
        if isinstance(value, dict):
            return dict((str(key), simple(item)) for key, item in value.items())
        if value is None or isinstance(value, (int, long, float, bool, basestring)):
            return value
        return repr(value)

    def send(self, name, *args):
        if name in ('NotifySetInputAction', 'NotifyLeftAutoAttack', 'NotifySelectLockTarget'):
            try:
                print('PHASE7F2_INPUT ' + json.dumps(dict(name=name, tick=visual_env.total_tick_time,
                                                       args=simple(args)), sort_keys=True))
            except Exception as error:
                print('PHASE7F2_OBSERVER_ERROR ' + repr(error))
        return original_send(self, name, *args)

    def state(opcode, decoded):
        units = visual_env.unit_system.unit_mgr
        main = visual_env.main_unit
        rows = []
        for guid in sorted(targets):
            unit = units.unit_dict.get(guid)
            rows.append(dict(guid=guid, unit_id=unit.unit_id if unit else None,
                health=unit.health if unit else None, max_health=unit.max_health if unit else None,
                dead=unit.is_dead if unit else None, model=bool(unit and unit.model),
                faction=unit.faction if unit else None, layer=getattr(unit, 'tile_id', None),
                model_radius=getattr(unit, 'model_radius', None), no_select=getattr(unit, 'no_select', None),
                armor=getattr(unit, 'phy_armor', None), mapper=mapper.GetCurrentPositionInfo(guid)))
        mask = []
        if main and visual_env.total_tick_time >= 7000:
            for z in range(-117, -44, 4):
                for x in range(-147, -74, 4):
                    mask.append(bool(mapper.IsObstacle2(main.guid, float(x), float(z))))
        attack_state = None
        if main:
            spell = main.spellGetAtk()
            defaults = ('atk_damage_ratio', 'phy_damage_ratio', 'all_damage_ratio', 'pene_phy',
                        'pene_phy_percent', 'pene_extra_phy_percent', 'crit', 'atk_vamp')
            attack_state = dict(atk1=spell.spell_id if spell else None,
                atk_damage=main.atk_damage, atk_speed=main.atk_speed, anim_rate=main.anim_rate,
                unit_id=main.unit_id, level=getattr(main, 'lv', None), faction=main.faction,
                mana=main.mana, resource=main.resource,
                modifiers=dict((key, getattr(main, key, None)) for key in defaults),
                animations=dict((name, dict((event, main.animGetAnimEventTime(name, event))
                    for event in ('hit', 'break', 'end'))) for name in ('attack1', 'attack2', 'attack3')))
        print('PHASE7F2_JSON ' + json.dumps(dict(opcode=opcode, decoded=simple(decoded), attack=attack_state,
            tick=visual_env.total_tick_time, targets=rows,
            main=dict(guid=main.guid, health=main.health, gold=main.gold,
                total_gold=main.total_gold, exp=main.exp, total_exp=main.total_exp,
                x=main.position.x, z=main.position.z) if main else None,
            cure_count=sum(u.unit_id == 4999 for u in units.unit_dict.values()), mask=mask), sort_keys=True))

    def receive(self, msg, notify_from=None):
        decoded = gencoder.decode(msg)
        opcode = decoded[-1]
        result = original(self, msg, notify_from)
        try:
            if opcode == 245 and decoded[1] == 4039:
                targets.add(decoded[0])
            if (targets and opcode in (16, 1, 85, 183, 84, 58, 238, 252, 253, 258, 248, 249, 235)
                    or opcode == 245 and decoded[1] == 4039):
                state(opcode, decoded)
        except Exception as error:
            print('PHASE7F2_OBSERVER_ERROR ' + repr(error))
        return result

    receive._phase7f2_installed = True
    owner.RecvNotifyMessage = receive
    owner.NotifyServer = send
    import gvisual.visuals.auto_attack_visual as auto
    original_select = auto.AutoAttackVisual.SelectAttackTarget

    def select(self, *args, **kwargs):
        result = original_select(self, *args, **kwargs)
        print('PHASE7F2_SELECTION ' + json.dumps(dict(tick=visual_env.total_tick_time,
            target=self.target.guid if self.target else None), sort_keys=True))
        return result

    auto.AutoAttackVisual.SelectAttackTarget = select
    print('PHASE7F2_OBSERVER_INSTALLED')
