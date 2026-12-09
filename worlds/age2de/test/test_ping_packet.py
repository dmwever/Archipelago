"""The ping packet carries the seed, and both halves of it have to agree on the order.

A slot id identifies a player within a multiworld, not the multiworld itself, and every solo seed
is slot 1 - so the slot check alone passes when one seed is installed and another is hosted. The
seed halves close that, but only while GameClient.ping_game writes them in the order AP_Read reads
them, and nothing but these tests holds the two files in step.
"""

import os
import re
import unittest
from pathlib import Path

from ..generation import SlotData

CLIENT = Path(__file__).resolve().parent.parent / "client/GameClient.py"
AGEIPELAGO = os.environ.get("AGEIPELAGO_PATH")
AP_CONSTANTS = Path(AGEIPELAGO or ".", "age 2 files", "resources", "_common", "xs", "AP_Constants.xs")
XSDAT_FIELD_BYTES = 4

PING_FIELDS = ["scenario_id", "current_ping_id", "major", "minor", "slot_id", "high", "low"]


class TestSeedHalves(unittest.TestCase):
    def test_halves_round_trip(self):
        high, low = SlotData.seed_halves("deadbeef")
        self.assertEqual((high << SlotData.HALF_WIDTH) | low, 0xDEADBEEF)

    def test_halves_fit_the_wire(self):
        for tag in ("ffffffff", "00000001", "a1b2c3d4"):
            with self.subTest(tag):
                high, low = SlotData.seed_halves(tag)
                self.assertLessEqual(max(high, low), SlotData.HALF_MASK)
                self.assertGreaterEqual(min(high, low), 0)


class TestTheClientWritesTheSeed(unittest.TestCase):
    def body(self) -> str:
        source = CLIENT.read_text(encoding="utf-8")
        start = source.index("def ping_game")
        return source[start:source.index("\n\nasync def", start)]

    def test_the_seed_follows_the_slot_id(self):
        written = re.findall(r"write_int\(fp, ([^)]+)\)", self.body())
        self.assertIn("high", written, "ping_game never writes the seed")
        self.assertEqual(written.index("high"), written.index("self.client_status.slot_id") + 1,
                         "the seed must follow the slot id, as AP_Read expects")
        self.assertEqual(written.index("low"), written.index("high") + 1)

    @unittest.skipUnless(AGEIPELAGO, "AGEIPELAGO_PATH is not set")
    def test_the_game_expects_the_whole_packet(self):
        # AP_Read skips any AP.xsdat shorter than CLIENT_PACKET_BYTES as a half-written file, so a
        # packet that grows without the constant would be skipped forever.
        fields = len(re.findall(r"XsdatFile\.write_(?:int|bool)\(fp,", self.body()))
        declared = re.search(r"CLIENT_PACKET_BYTES\s*=\s*(\d+);",
                             AP_CONSTANTS.read_text(encoding="utf-8"))
        self.assertIsNotNone(declared, "AP_Constants.xs no longer declares CLIENT_PACKET_BYTES")
        self.assertEqual(int(declared.group(1)), fields * XSDAT_FIELD_BYTES)

    def test_an_unconnected_client_sends_unset(self):
        self.assertIn("SlotData.UNSET", CLIENT.read_text(encoding="utf-8"),
                      "a client with no tag must send UNSET, not crash or send a stale seed")
