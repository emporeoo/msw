"""Validate original callback evidence independently of packet-send success."""
from .player import PLAYER_ENTITY_ID

SUCCESS_EVENTS = ('event_player_login_enter', 'on_login_succ_enter', 'on_login_succ_completed',
                  'hall_start_enter', 'ui_transition_enter', 'ui_transition_completed',
                  'hall_start_completed', 'event_player_login_completed')


def verify_success(records):
    selected = [r for r in records if r.get('event') in SUCCESS_EVENTS]
    if tuple(r['event'] for r in selected) != SUCCESS_EVENTS:
        raise ValueError('missing, duplicate or out-of-order original success callbacks')
    for record in selected:
        expected = {'entity_id': PLAYER_ENTITY_ID.hex(), 'received_seq': 4,
                    'status': [11, 0, 0, 0], 'online': True}
        if record['event'] != 'event_player_login_enter':
            expected.update(player_present=True, player_is_entity=True)
        if record['event'] in ('ui_transition_completed', 'hall_start_completed', 'event_player_login_completed'):
            expected.update(stage=1, ui_type=2, current_ui_class='HallUI', login_ui_present=False)
        if any(record.get(key) != value for key, value in expected.items()):
            raise ValueError('runtime proof does not establish player, ONLINE and hall UI identity')
    return {'entity_id': PLAYER_ENTITY_ID.hex(), 'player_present': True, 'online': True,
            'player_status': [11, 0, 0, 0], 'event_on_player_login_completed': True,
            'on_login_succ_completed': True, 'hall_start_completed': True,
            'login_ui_exited': True, 'stage': 1, 'ui_type': 2,
            'auth_uid_present': selected[-1]['auth_uid_present']}
