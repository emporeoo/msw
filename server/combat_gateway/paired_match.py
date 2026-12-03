"""One bounded PvE match shared by two independent hall/combat connections."""
from collections import deque
from copy import deepcopy
from threading import RLock
import time

import msgpack

from server.dev_gateway.match_experiment import match_success, confirm_match_result, combat_game_start
from server.dev_gateway.protocol import decode
from .hero_select import notify_frame
from .roster import fill_roster


class PairedMatch:
    entity_ids = (b'MSWLOGIN0001', b'MSWLOGIN0002')
    replicated = {'NotifySelectHero','NotifyConfirmSelectHero','NotifyLoadingPercent',
                  'NotifyPosToAllList','NotifyCombineUnitMod','NotifyQuanshuiStatus',
                  'NotifySetParentTile'}

    def __init__(self):
        self.lock = RLock()
        self.halls = {}
        self.gateways = {}
        self.retired_gateways = {}
        self.pending = {}
        self.failed = set()
        self.requests = {}
        self.confirmed = set()
        self.finished_loading = set()
        self.roster = None
        self.select_ms = self.prepare_ms = self.gameplay_ms = self.wall_ms = None
        self.building_entities = None
        self.combat = None
        self.shutdown_peers = set()
        self.shutdown_map_guid = None
        # Entities whose hall loop has exited; their owner thread can no longer run callbacks.
        self.departed = set()

    def bind_combat(self, heroes, human_guids, *, origin_ms=None, multi_tick_times=1, waves_enabled=False, wave_schedule='first', tower_levels_enabled=False):
        from .combat_damage import CombatDamage
        from .match_runtime import MatchRuntime
        with self.lock:
            if self.combat is None:
                self.combat = CombatDamage(heroes, human_guids, self.building_entities.guids,
                                           waves_enabled=waves_enabled, wave_schedule=wave_schedule,
                                           tower_levels_enabled=tower_levels_enabled)
                self.combat.attacks.world = self.building_entities
                origin = self.gameplay_ms if origin_ms is None else origin_ms
                if origin is None:
                    origin = 0
                self.combat.runtime = MatchRuntime(
                    self.combat, origin, lifecycle=self.building_entities,
                    gold_rows=self.combat.gold_rows(), multi_tick_times=multi_tick_times)
                origin_ms = origin
            if self.combat.towers is None:
                from .tower_combat import TowerCombat
                self.combat.towers = TowerCombat(self.combat, self.building_entities)
                self.combat.towers.start(origin_ms if origin_ms is not None
                                        else self.combat.runtime.start_ms)
                self.combat.towers.start_objectives()
            elif self.combat.tower_levels_enabled != tower_levels_enabled:
                raise ValueError('peer tower-level configuration differs')
            elif [(h['guid'], h['unit_id'], h['actor_guid'], h['faction']) for h in heroes] != [
                    (h.guid, h.unit_id, h.actor_guid, h.faction) for h in self.combat.heroes.values()]:
                raise ValueError('peer hero startup differs from match combat state')
            return self.combat

    def bind_building_entities(self, buildings, placements):
        from .building_entities import BuildingEntities
        with self.lock:
            if self.building_entities is None:
                self.building_entities = BuildingEntities(buildings, placements)
            elif buildings != [dict((k, v) for k, v in b.items() if k != 'is_dead')
                               for b in self.building_entities.units.values()]:
                raise ValueError('peer building startup differs from match lifecycle')
            return self.building_entities

    def update_lifecycle(self, tick, heroes, *, delta_ms=None):
        """Legacy direct-call compatibility; the match runtime no longer uses it.

        Phase 7G-2A moved lifecycle and combat advancement into the runtime phase
        list, where positions come from runtime-owned lanes. This method is kept
        only for accepted direct callers that build a shared match without a
        runtime; it is unreachable from production frame advancement.
        """
        with self.lock:
            positions = {h.guid: (h.x, h.z, h.layer) for h in self.combat.heroes.values()} if self.combat else {}
            for gateway in self.gateways.values():
                session = gateway.sessions.current
                movement = session.gameplay.movement if session and session.gameplay else None
                if movement is not None:
                    layers = getattr(session.gameplay, 'intro_layers', None)
                    positions[movement.unit_guid] = (movement.x, movement.z, layers.layer if layers else 0)
            for hero in heroes:
                if hero['guid'] in positions:
                    hero['x'], hero['z'], hero['layer'] = positions[hero['guid']]
            self.building_entities.advance(tick, heroes)
            if self.combat is not None:
                self.combat.advance(tick, heroes, delta_ms=delta_ms)

    @property
    def member_guids(self):
        return [entity.hex() for entity in self.entity_ids]

    def register_hall(self, hall, post):
        entity = hall.player_entity_id
        with self.lock:
            if entity not in self.entity_ids or entity in self.halls:
                raise ValueError('paired hall identity is not unique')
            hall.teams.generation = self.entity_ids.index(entity)
            self.halls[entity] = (hall,post)
            self.departed.discard(entity)

    def register_gateway(self, gateway):
        entity = gateway.hall.player_entity_id
        with self.lock:
            if entity not in self.halls or entity in self.gateways:
                raise ValueError('paired combat gateway has no unique hall')
            self.gateways[entity] = gateway
            self.pending[entity] = deque()

    def match_requested(self, hall, order):
        with self.lock:
            self.requests[hall.player_entity_id] = order
            if set(self.requests) != set(self.entity_ids):
                return
            players = [self.halls[e][0].player for e in self.entity_ids]
            if len({p.aid for p in players}) != 2 or len({p.role_guid for p in players}) != 2:
                raise ValueError('paired match requires distinct backend accounts and players')
            map_guid = self.halls[self.entity_ids[0]][0].allocations.current.map_guid
            for entity in self.entity_ids:
                peer,post = self.halls[entity]
                allocation = peer.allocations.current
                if allocation.match_id != 6 or allocation.state != 'CONFIRMING':
                    raise ValueError('paired match requires two fresh PvE Easy allocations')
                allocation.map_guid = map_guid
                allocation.humans = self.member_guids
                post(lambda peer=peer,allocation=allocation,order=self.requests[entity]:
                    peer.reply('MatchSuccess',match_success(allocation),order,map_guid=allocation.map_guid))

    def confirm(self, hall, map_guid, order):
        with self.lock:
            entity = hall.player_entity_id
            if set(self.requests) != set(self.entity_ids) or entity in self.confirmed:
                raise ValueError('paired confirmation is premature or duplicated')
            for peer,_ in self.halls.values():
                peer.allocations.current.confirm(entity.hex(),map_guid)
            self.confirmed.add(entity)
            for peer,post in self.halls.values():
                post(lambda peer=peer: peer.reply('ConfirmMatchResult',
                    confirm_match_result(entity.hex(),map_guid),order))
            if self.confirmed == set(self.entity_ids):
                for peer,post in self.halls.values():
                    peer.allocations.handed_off()
                    post(lambda peer=peer: peer.reply('CombatGameStart',
                        combat_game_start(peer.allocations.current),order))

    def human_roster(self):
        with self.lock:
            if self.confirmed != set(self.entity_ids):
                raise ValueError('paired roster requires both real confirmations')
            result = []
            for position,entity in enumerate(self.entity_ids,1):
                hall,_ = self.halls[entity]
                base = hall.player.profile['base_comp']
                result.append({0:entity.hex().encode(),1:base.get('name','').encode(),4:1,
                    5:position,11:1,14:base['hall_stub'],15:hall.teams.current.guid.encode(),
                    28:hall.player.role_guid})
            return result

    def fill_roster(self, battle):
        with self.lock:
            if self.roster is None:
                fill_roster(battle)
                self.roster = deepcopy(battle.game_info)
            else:
                battle.game_info[b'mem'] = deepcopy(self.roster[b'mem'])
                battle.game_info[b'group_info'] = deepcopy(self.roster[b'group_info'])

    def selection_time(self, now_ms):
        with self.lock:
            if self.select_ms is None:
                if len(self.gateways) != 2 or any(g.sessions.current is None or
                    g.sessions.current.selection is None or g.sessions.current.selection.state != 'WAITING'
                    for g in self.gateways.values()):
                    return None
                self.select_ms = now_ms
            return self.select_ms

    def final_prepare_time(self, now_ms):
        with self.lock:
            if self.prepare_ms is None:
                self.prepare_ms = now_ms
            return self.prepare_ms

    def gameplay_clock(self, now_ms):
        with self.lock:
            if self.gameplay_ms is None:
                self.gameplay_ms = now_ms
                self.wall_ms = time.time_ns()//1000000
            return self.gameplay_ms,self.wall_ms

    def is_leader(self, gateway):
        return gateway.hall.player_entity_id == self.entity_ids[0]

    def loaded(self, gateway):
        with self.lock:
            self.finished_loading.add(gateway.sessions.current.member_guid)

    def sent(self, gateway, name, frame):
        if name not in self.replicated:
            return
        if name == 'NotifySetParentTile':
            movement = gateway.sessions.current.gameplay.movement
            values = msgpack.unpackb(decode(frame.payload, 'NotifyMessage')['message'],
                                     raw=False, strict_map_key=False)
            if values[0] != msgpack.ExtType(43, str(movement.unit_guid).encode()):
                return
        entity = gateway.hall.player_entity_id
        with self.lock:
            for peer,queue in self.pending.items():
                if peer != entity and peer in self.gateways:
                    if peer in self.failed:
                        continue
                    if len(queue) >= 256:
                        self.failed.add(peer)
                        queue.clear()
                        continue
                    queue.append((name,frame))

    def flush(self, gateway):
        """Send this recipient's replicated backlog outside the paired lock (S1).

        The deliverable frames are taken out under the lock, in order; the
        blocking socket writes happen after it is released. The 256-frame
        failure policy and the readiness gates are unchanged.
        """
        entity = gateway.hall.player_entity_id
        session = gateway.sessions.current
        if session is None:
            return
        deliverable = []
        with self.lock:
            if entity in self.failed:
                raise ValueError('paired recipient replication backlog exceeded bounded observation')
            queue = self.pending.get(entity, ())
            while queue:
                name,frame = queue[0]
                values = msgpack.unpackb(decode(frame.payload,'NotifyMessage')['message'],
                                         raw=False,strict_map_key=False)
                if name in ('NotifySelectHero','NotifyConfirmSelectHero'):
                    selection = session.selection
                    if selection is None or selection.info[b'select_period'] != 3:
                        break
                    member = selection.members[values[0].data]
                    member[7],member[6],member[12] = (values[1][b'select_hero'],
                        values[1][b'select_status'],values[1][b'hero_info'])
                elif name == 'NotifyLoadingPercent':
                    if session.loading is None:
                        break
                    guid,percent = values[:2]
                    if guid not in self.finished_loading:
                        session.loading.progress[guid] = min(99,percent)
                elif session.gameplay is None or session.gameplay.loop is None:
                    break
                queue.popleft()
                deliverable.append((name,frame))
            loading = session.loading
            if loading is not None and session.state == 'LOADING':
                for guid in self.finished_loading:
                    loading.progress[guid] = 100
                if loading.completion is not None and loading.completion['acknowledged'] and loading.all_loaded(session,gateway.hall):
                    gateway.stop_reason = 'startup_pending'
        for name,frame in deliverable:
            gateway.send_local(name,frame)

    def disconnect_gateway(self, gateway, session):
        entity = gateway.hall.player_entity_id
        with self.lock:
            if self.gateways.get(entity) is not gateway:
                return
            self.gateways.pop(entity)
            self.retired_gateways[entity] = gateway
            self.pending.pop(entity,None)
            self.failed.discard(entity)
            if self.combat is not None:
                movement = session.gameplay.movement if session and session.gameplay else None
                if movement is None:
                    peer_session = gateway.sessions.current
                    movement = peer_session.gameplay.movement if peer_session and peer_session.gameplay else None
                if movement is not None:
                    runtime = getattr(self.combat, 'runtime', None)
                    if runtime is not None:
                        runtime.unregister_lane(movement.unit_guid)
                    if self.combat.match_end is not None:
                        self.combat.match_end.offline(movement.unit_guid)
                    self.combat.attacks.disconnect(movement.unit_guid)
            if not self.gateways and self.building_entities is not None:
                if self.combat is not None:
                    self.combat.close()
                    self.combat = None
                self.building_entities.close()
                self.building_entities = None
            if session is not None and session.gameplay is not None and session.gameplay.movement is not None:
                movement = session.gameplay.movement
                wall = self.wall_ms + time.monotonic_ns()//1000000-self.gameplay_ms
                frame = notify_frame([[movement.unit_guid,None,
                    [int(movement.x*10),int(movement.z*10),1],wall,0]],12)
                for queue in self.pending.values():
                    queue.append(('NotifyPosToAllList',frame))

    def disconnect_hall(self, hall):
        entity = hall.player_entity_id
        with self.lock:
            if self.halls.get(entity, (None,))[0] is not hall:
                return
            self.halls.pop(entity)
            self.departed.add(entity)
            # A shutdown callback may have been lost in the departed inbox; re-check the barrier.
            posts = self._complete_shutdown() if self.shutdown_peers else []
        for post, callback in posts:
            post(callback)

    def post(self, entity, callback):
        """Post to a live owner thread; False when that peer's hall loop has departed."""
        with self.lock:
            entry = self.halls.get(entity)
            if entry is None:
                return False
            entry[1](callback)
            return True

    def release_ended_match(self):
        with self.lock:
            if any(g.sessions.current is not None for e, g in self.gateways.items() if e not in self.departed):
                raise ValueError('paired teardown requires both combat sessions released')
            if self.combat is not None:
                self.combat.close()
            if self.building_entities is not None:
                self.building_entities.close()
            self.combat = self.building_entities = self.roster = None
            self.select_ms = self.prepare_ms = self.gameplay_ms = self.wall_ms = None
            self.requests.clear()
            self.confirmed.clear()
            self.finished_loading.clear()
            self.failed.clear()
            self.gateways.update(self.retired_gateways)
            self.retired_gateways.clear()
            # Departed gateways have no owner thread left to reuse their listener.
            for entity in self.departed:
                gateway = self.gateways.pop(entity, None)
                if gateway is not None:
                    gateway.ending = gateway.ending_clock = None
                self.pending.pop(entity, None)
            for entity in self.gateways:
                self.pending.setdefault(entity, deque())
            for queue in self.pending.values():
                queue.clear()

    def _complete_shutdown(self):
        # Caller holds the lock; wait only on peers whose owner thread can still shut down.
        barrier = (set(self.gateways) | set(self.retired_gateways)) - self.departed
        if not self.shutdown_peers >= barrier:
            return []
        map_guid = self.shutdown_map_guid
        posts = [(post, lambda hall=hall: hall.match_results.combat_shutdown(map_guid))
                 for hall, post in self.halls.values()]
        self.release_ended_match()
        self.shutdown_peers.clear()
        self.shutdown_map_guid = None
        return posts

    def peer_shutdown(self, gateway, map_guid):
        with self.lock:
            if not self.shutdown_peers:
                self.shutdown_map_guid = map_guid
            elif map_guid != self.shutdown_map_guid:
                raise ValueError('paired shutdown map mismatch')
            self.shutdown_peers.add(gateway.hall.player_entity_id)
            posts = self._complete_shutdown()
        for post, callback in posts:
            post(callback)
