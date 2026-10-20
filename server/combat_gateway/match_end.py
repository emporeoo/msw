"""Transient match-owned surrender, OVER deadlines and result snapshots."""
from copy import deepcopy
from dataclasses import dataclass, field
import json
from pathlib import Path
from threading import RLock
import time

from .building_entities import unit_ref
from .hero_select import notify_frame
from .pregame import client_values

DATA = json.loads(Path(__file__).with_name('match_end_data.json').read_text(encoding='utf8'))


def empty_info(name):
    schema = DATA['schemas'][name]
    result = deepcopy(schema['fields'])
    for key, kind in schema['objects'].items():
        result[key] = empty_info(kind)
    for kind in schema['components'].values():
        result.update(empty_info(kind))
    for key in schema['dictionaries']:
        result[key] = {}
    return result


@dataclass
class ResultContext:
    combat: object
    actors: dict
    members: dict
    map_guid: str

    @classmethod
    def capture(cls, session):
        return cls(session.startup.world.combat, dict(session.startup.actors),
                   deepcopy(session.selection.members), session.allocation.map_guid)


def build_result(context, tick, failed_faction, start_seconds):
    combat = context.combat
    from .static_world import DATA as STARTUP_DATA
    info = empty_info('GameOverInfo')
    for key in ('season', 'server_season', 'server_version', 'faction_match_score',
                'faction_rank_score', 'faction_amend_score'):
        info.pop(key, None)
    info.update(map_name=DATA['map_name'], map_guid=context.map_guid,
        match_name=DATA['match_name'], match_id=6, failed_faction=[failed_faction],
        reason=DATA['reason'], game_time=tick // 1000, total_time_sec=max(tick // 1000, 1),
        game_start_time=start_seconds, game_over_time=int(time.time()), faction_score=[0, 0],
        faction_players=[[], []], hero_data={}, group_info={}, faction_mvp=['', ''])
    totals = info['faction_total_info']
    for key in totals:
        totals[key] = {} if key == 'hero_unit_id' else [0, 0]
    members = context.members
    minutes = max(info['total_time_sec'] // 60, 1)
    for hero in combat.heroes.values():
        actor = context.actors[hero.actor_guid]
        member = members[actor.member_guid]
        guid = actor.member_guid.decode()
        faction = hero.faction
        data = empty_info('HeroStaticData')
        for key in ('rl', 'rs', 'ms'):
            data.pop(key, None)
        data.update(hero_guid=hero.guid, hero_id=hero.unit_id, player_guid=guid,
            role_guid=member.get(28, ''), group_guid=member.get(15, b'').decode(),
            faction=faction, name=actor.player_name, lv=hero.level,
            g=hero.total_gold, md=hero.damage_made, ksc=hero.kill_soldier_cnt,
            win=faction != failed_faction, is_win=faction != failed_faction,
            slot=actor.position - 1, hs=member.get(14, 0),
            equipments=combat.equipment.result_slots(hero.guid), summoner_spells=deepcopy(STARTUP_DATA['unit_templates'][str(hero.unit_id)]['summoner_spells']),
            hero_achievement={},
            kda=0.0, score=2.2, gpm=int(hero.total_gold / minutes))
        # With no hero kills/assists/resources, CalcHeroScore reaches its 2.2 floor.
        info['hero_data'][guid] = data
        info['faction_players'][faction - 1].append(guid)
        if data['group_guid']:
            info['group_info'].setdefault(data['group_guid'], []).append(guid)
        totals['total_gold'][faction - 1] += hero.total_gold
        totals['total_md'][faction - 1] += hero.damage_made
        totals['hero_unit_id'].setdefault(str(faction), []).append(hero.unit_id)
    maximum_gold = max(h.total_gold for h in combat.heroes.values())
    maximum_gold_count = sum(h.total_gold == maximum_gold for h in combat.heroes.values())
    for data in info['hero_data'].values():
        faction = data['faction'] - 1
        data['gp'] = round(data['g'] / max(totals['total_gold'][faction], 1), 4)
        data['mdp'] = round(data['md'] / max(totals['total_md'][faction], 1), 4)
        data['group_count'] = len(info['group_info'].get(data['group_guid'], []))
        data['is_max_g'] = data['g'] == maximum_gold and maximum_gold_count == 1
    info['max_g'] = maximum_gold
    return info


def bind_match_end(session, hall):
    world = session.startup.world
    combat = world.combat
    if combat.match_end is None:
        participants = {h['guid']: h['faction'] for h in world.heroes
                        if not session.startup.actors[h['actor_guid']].is_computer}
        from .building_entities import DATA as LIFECYCLE_DATA
        base_ids = {b['map_id'] for b in LIFECYCLE_DATA['buildings'] if b['sub_type'] == 61}
        bases = {b['faction']: b['guid'] for b in world.buildings if b['map_building_id'] in base_ids}
        if set(bases) != {1, 2}:
            raise ValueError('match-end requires two source faction bases')
        start = int(time.time())
        context = ResultContext.capture(session)
        combat.match_end = MatchEnd(session.allocation.map_guid, participants,
            lambda tick, faction: build_result(context, tick, faction, start), bases, lock=combat.lock)
    return combat.match_end


@dataclass
class Vote:
    faction: int
    proposer: int
    voters: tuple
    started: int
    decisions: dict = field(default_factory=dict)
    phase: str = 'OPEN'
    next_tick: int = 0
    resolved: int | None = None
    success: bool | None = None


class MatchEnd:
    def __init__(self, map_guid, participants, build_result, bases, *, lock=None):
        self.map_guid = map_guid
        self.participants = dict(participants)
        self.online = set()
        self.owners = {}
        self.build_result = build_result
        self.bases = dict(bases)
        self.lock = lock if lock is not None else RLock()
        self.tick = 0
        self.votes = {}
        self.last_suggestion = {}
        self.events = []
        self.trace = []
        self.is_gameover = False
        self.status = 4
        self.over_tick = self.shutdown_deadline = None
        self.shutdown = False
        self.shutdown_count = 0
        self.result = None
        self.closed = False
        self.hall_reported = False
        self.shutdown_claimed = False

    def bind(self, movement):
        with self.lock:
            if self.closed or movement.unit_guid not in self.participants:
                raise ValueError('surrender owner is not a match participant')
            previous = self.owners.get(movement.unit_guid)
            if previous is not None and previous is not movement:
                raise ValueError('surrender owner already bound')
            self.owners[movement.unit_guid] = movement
            self.online.add(movement.unit_guid)

    def _notify(self, name, args, opcode, faction=None):
        self.events.append((faction, name, notify_frame(*args, opcode)))
        self.trace.append(dict(tick=self.tick, method=name, faction=faction))

    def _owner(self, movement):
        guid = movement.unit_guid
        if self.closed or self.owners.get(guid) is not movement or guid not in self.online:
            raise ValueError('stale, offline or foreign surrender session')
        return guid, self.participants[guid]

    def receive(self, frame, movement):
        if frame.method_index != 7:
            return None
        values = client_values(frame)
        opcode = values[-1]
        if opcode not in (511, 512):
            return None
        if len(values) != 3 or type(values[0]) is not int:
            raise ValueError('invalid surrender shape')
        with self.lock:
            guid, faction = self._owner(movement)
            if values[0] != guid:
                raise ValueError('foreign surrender hero')
            if opcode == 511:
                if type(values[1]) is not int or values[1] != faction:
                    raise ValueError('foreign surrender faction')
                applied, reason = self._suggest(guid, faction)
            else:
                if type(values[1]) is not bool:
                    raise ValueError('invalid surrender decision')
                applied, reason = self._decide(guid, faction, values[1])
            return dict(method='NotifySuggestSurrender' if opcode == 511 else 'NotifyDecideSurrender',
                        opcode=opcode, unit_guid=guid, faction=faction, accepted=applied,
                        reason=reason, tick=self.tick, persisted=False)

    def _suggest(self, guid, faction):
        if self.is_gameover:
            return False, 'game_over'
        if self.tick < DATA['enable_ms']:
            return False, 'enable_time'
        vote = self.votes.get(faction)
        if vote is not None and vote.phase != 'FAILED':
            return self._decide(guid, faction, True)
        previous = self.last_suggestion.get(faction)
        if previous is not None and self.tick - previous < DATA['cooldown_ms']:
            return False, 'cooldown'
        voters = tuple(g for g in self.participants if g in self.online and self.participants[g] == faction)
        if len(voters) not in range(1, 6):
            raise ValueError('unsupported eligible voter count')
        self.last_suggestion[faction] = self.tick
        vote = Vote(faction, guid, voters, self.tick, {guid: True}, next_tick=self.tick)
        self.votes[faction] = vote
        self._notify('NotifySomeoneSurrender', (guid, True, len(voters)), 236, faction)
        self._check(vote)
        return True, 'suggested'

    def _decide(self, guid, faction, yes):
        vote = self.votes.get(faction)
        if self.is_gameover or vote is None or vote.phase != 'OPEN':
            return False, 'vote_closed'
        if guid not in vote.voters or guid in vote.decisions:
            return False, 'duplicate_or_ineligible'
        vote.decisions[guid] = yes
        self._notify('NotifySomeoneSurrender', (guid, yes, 0), 236, faction)
        return True, 'decided'

    def _check(self, vote):
        if len(vote.decisions) < len(vote.voters) and self.tick < vote.started + DATA['timeout_ms']:
            vote.next_tick = self.tick + 1000
            return
        vote.success = sum(vote.decisions.values()) >= DATA['thresholds'][str(len(vote.voters))]
        vote.resolved = self.tick
        if vote.success:
            vote.phase = 'SUCCESS'
            vote.next_tick = self.tick + DATA['team_delay_ms']
        else:
            self._notify('NotifyTeamSurrender', (vote.faction, False), 237, vote.faction)
            vote.phase = 'FAILED'
            vote.decisions.clear()
            vote.voters = ()

    def advance(self, now):
        if type(now) is not int or now < 0:
            raise ValueError('invalid match-end clock')
        with self.lock:
            if self.closed or now <= self.tick:
                return
            while not self.is_gameover:
                pending = [v for v in self.votes.values() if v.phase != 'FAILED' and v.next_tick <= now]
                if not pending:
                    break
                vote = min(pending, key=lambda v: (v.next_tick, v.faction))
                self.tick = vote.next_tick
                if vote.phase == 'OPEN':
                    self._check(vote)
                elif vote.phase == 'SUCCESS':
                    self._notify('NotifyTeamSurrender', (vote.faction, True), 237)
                    vote.phase = 'TEAM_NOTIFIED'
                    vote.next_tick += DATA['game_over_delay_ms']
                elif vote.phase == 'TEAM_NOTIFIED':
                    result = self.build_result(self.tick, vote.faction)
                    self._game_over(vote.faction, result)
            if self.is_gameover and not self.shutdown and now >= self.shutdown_deadline:
                self.shutdown = True
                self.shutdown_count += 1
                self.trace.append(dict(tick=self.shutdown_deadline, method='CombatGameShutdown'))
            self.tick = now

    def kill_base(self, base_guid, tick):
        with self.lock:
            if self.closed or self.is_gameover:
                return False
            if type(base_guid) is not int or base_guid not in self.bases.values():
                raise ValueError('foreign base victory')
            if type(tick) is not int or tick < self.tick:
                raise ValueError('invalid base victory clock')
            faction = next(f for f, guid in self.bases.items() if guid == base_guid)
            self.tick = tick
            result = self.build_result(tick, faction)
            result['reason'] = 1
            return self._game_over(faction, result, reason=1)

    def _game_over(self, faction, result, *, reason=None):
        if self.is_gameover:
            return False
        self.result = deepcopy(result)
        self.build_result = None
        self._notify('NotifyGameOver', (DATA['reason'] if reason is None else reason,
            None, unit_ref(self.bases[faction]), [faction], result), 230)
        self.is_gameover = True
        self.status = DATA['status_over']
        self.over_tick = self.tick
        self.shutdown_deadline = self.tick + DATA['shutdown_delay_ms']
        self.trace.append(dict(tick=self.tick, method='ServerGameOver', status=self.status))
        return True

    def offline(self, guid):
        with self.lock:
            self.online.discard(guid)
            self.owners.pop(guid, None)

    def frames_since(self, cursor, faction):
        with self.lock:
            if type(cursor) is not int or not 0 <= cursor <= len(self.events):
                raise ValueError('invalid match-end cursor')
            return len(self.events), [(name, frame) for scope, name, frame in self.events[cursor:]
                                      if scope is None or scope == faction]

    def events_since(self, cursor):
        """Unfiltered copy for the match journal: (audience faction or None, name, frame)."""
        with self.lock:
            if type(cursor) is not int or not 0 <= cursor <= len(self.events):
                raise ValueError('invalid match-end event cursor')
            return len(self.events), list(self.events[cursor:])

    def snapshot(self):
        with self.lock:
            return dict(map_guid=self.map_guid, tick=self.tick, is_gameover=self.is_gameover,
                status=self.status, over_tick=self.over_tick, shutdown_deadline=self.shutdown_deadline,
                shutdown=self.shutdown, shutdown_count=self.shutdown_count, trace=deepcopy(self.trace),
                votes={str(f): dict(proposer=v.proposer, voters=list(v.voters), decisions=dict(v.decisions),
                    started=v.started, phase=v.phase, next_tick=v.next_tick, resolved=v.resolved,
                    success=v.success) for f, v in self.votes.items()},
                online=sorted(self.online), last_suggestion=dict(self.last_suggestion),
                event_count=len(self.events), closed=self.closed, persisted=False)

    def close(self):
        with self.lock:
            self.closed = True
            self.participants.clear()
            self.online.clear()
            self.owners.clear()
            self.votes.clear()
            self.last_suggestion.clear()
            self.events.clear()
            self.trace.clear()
            self.result = self.build_result = None
            self.bases.clear()
            self.tick = 0
            self.is_gameover = self.shutdown = False
            self.status = 0
            self.over_tick = self.shutdown_deadline = None
