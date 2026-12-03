"""Wire contract tests, not evidence of receiver execution or gameplay activation."""
from copy import deepcopy
import json
from pathlib import Path
import struct
import sys
import unittest

import msgpack

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import extract_notify_service_sol1 as evidence
from test_kit_core_v2 import match
from server.combat_gateway.kit_notify import DATA, CUSTOM, pack
from server.combat_gateway.building_entities import unit_ref
from server.combat_gateway.static_world import vector
from server.combat_gateway.combat_damage import UnsupportedCombat
from server.combat_gateway.tests.test_selection_accept import unpack
from server.dev_gateway.protocol import decode


class GenericNotify(unittest.TestCase):
    def test_inventory_regenerates_and_preserves_all_four_custom_owners(self):
        self.assertEqual(DATA, evidence.derive())
        self.assertEqual(len(DATA['opcodes']), 629)
        self.assertEqual(CUSTOM, {'NotifyCreateActor', 'NotifyCreateUnit',
                                  'NotifyUIKillHeroEvent', 'NotifyUnitLevel'})

    def test_every_noncustom_class_resolves_its_original_opcode(self):
        for name, opcode in DATA['opcodes'].items():
            if name not in CUSTOM:
                with self.subTest(name=name):
                    frame = pack(name)
                    self.assertEqual(frame.method_index, 8)
                    self.assertEqual(unpack(frame), [opcode])

    def test_installed_trailing_none_probe_and_omitted_defaults_are_preserved(self):
        name = 'NotifySpellChannel'
        opcode = DATA['opcodes'][name]
        self.assertEqual(unpack(pack(name, 7, None)), [7, None, opcode])
        self.assertEqual(unpack(pack(name, None, None)), [None, None, opcode])
        self.assertEqual(unpack(pack(name, 7)), [7, opcode])
        self.assertEqual(unpack(pack(name)), [opcode])

    def test_nested_extensions_and_float32_match_existing_wire_contract(self):
        position = vector((1.25, 0, -2.5))
        frame = pack('NotifySpellMainCast', unit_ref(11), 100121, position)
        args = unpack(frame)
        self.assertEqual(args, [unit_ref(11), 100121, position, 116])
        nested = {'target': unit_ref(11), 'values': [None, {3: position}], 'rate': 1.1}
        original = deepcopy(nested)
        frame = pack('NotifySpellStart', nested)
        raw = decode(frame.payload, 'NotifyMessage')['message']
        self.assertIn(b'\xca' + struct.pack('>f', 1.1), raw)
        self.assertEqual(unpack(frame)[0]['rate'], struct.unpack('>f', struct.pack('>f', 1.1))[0])
        self.assertEqual(nested, original)

    def test_unknown_custom_and_unencodable_values_refuse(self):
        for name in ('NotifyDoesNotExist', *CUSTOM):
            with self.subTest(name=name), self.assertRaises(UnsupportedCombat):
                pack(name, 7, None)
        for value in (object(), 1 << 80):
            with self.subTest(value=type(value).__name__), self.assertRaises(UnsupportedCombat):
                pack('NotifySpellChannel', value)

    def test_kit_sender_preserves_routing_and_packs_before_journal_mutation(self):
        combat, _ = match()
        try:
            core = combat.kits
            start = len(combat.events)
            core._emit('NotifySpellChannel', unit_ref(11), 1000, None, recipient=11)
            self.assertEqual(combat.event_recipients[start], 11)
            self.assertEqual(unpack(combat.events[-1][1]), [unit_ref(11), 1000, None, 90])
            core._emit('NotifySpellEnd', unit_ref(11), 999, 2, 0, 0., 0, faction=1)
            self.assertEqual(combat.event_factions[start + 1], 1)
            before = list(combat.events), dict(combat.event_recipients), dict(combat.event_factions)
            for name, value in (('NotifyDoesNotExist', 1), ('NotifySpellChannel', object()),
                                ('NotifyCreateUnit', 1)):
                with self.subTest(name=name), self.assertRaises(UnsupportedCombat):
                    core._emit(name, value, recipient=11, faction=1)
                self.assertEqual((combat.events, combat.event_recipients, combat.event_factions), before)
        finally:
            combat.close()


if __name__ == '__main__':
    unittest.main()
