import os
import pathlib
import re
import unittest
from collections import defaultdict

from ..Options import Unitsanity
from ..client.handlers.install.UnitData import UnitData
from ..locations.Civilizations import Age2CivData
from ..locations.EscortUnits import Age2EscortUnitData
from ..locations.Heroes import Age2HeroData
from ..locations.UnitLines import Age2UnitLineData
from ..locations.Units import Age2UnitData
from ..locations.VillagerJobs import Age2VillagerJobData
from ..locations.connections.GameStrings import EXTENDED_TOOLTIP_OFFSET

AGEIPELAGO = os.environ.get("AGEIPELAGO_PATH")
UNITSANITY_XS = pathlib.Path(AGEIPELAGO or ".", "age 2 files", "resources", "_common", "xs",
                             "Unitsanity.xs")
RESOLVER = "resolvedTypeOf"
LIVE_UNIT_DATA = "xsGetObjectAttribute"
FUNCTION_HEAD = re.compile(r"^\w+\s+(\w+)\s*\([^)]*\)\s*\{", re.MULTILINE)
CALL = re.compile(r"\b(\w+)\s*\(")


def function_bodies(source: str) -> dict[str, str]:
    bodies = {}
    for head in FUNCTION_HEAD.finditer(source):
        depth = 1
        end = head.end()
        while depth > 0:
            if source[end] == "{":
                depth += 1
            elif source[end] == "}":
                depth -= 1
            end += 1
        bodies[head.group(1)] = source[head.end():end]
    return bodies


def calls_reached_from(name: str, bodies: dict[str, str]) -> set[str]:
    reached = set()
    waiting = [name]
    while waiting:
        caller = waiting.pop()
        for called in CALL.findall(bodies[caller]):
            if called in reached:
                continue
            reached.add(called)
            if called in bodies:
                waiting.append(called)
    return reached


class TestTheResolverReadsNoPlayersData(unittest.TestCase):

    @unittest.skipUnless(AGEIPELAGO, "AGEIPELAGO_PATH is not set")
    def test_the_resolver_reads_no_players_live_unit_data(self):
        bodies = function_bodies(UNITSANITY_XS.read_text(encoding="utf-8"))
        self.assertIn(RESOLVER, bodies)
        self.assertNotIn(LIVE_UNIT_DATA, calls_reached_from(RESOLVER, bodies))


class TestEveryTierHasItsOwnNameId(unittest.TestCase):

    def test_no_two_rows_of_a_line_share_a_name_id(self):
        places = [*Age2UnitData, *Age2UnitLineData, *Age2VillagerJobData, *Age2HeroData,
                  *Age2EscortUnitData]
        rows = UnitData(places, tuple(Age2CivData), Unitsanity.option_all).rows()
        types_by_name = defaultdict(set)
        for row in rows:
            if row.line_id != UnitData.NO_LINE:
                name_id = row.tooltip_id - EXTENDED_TOOLTIP_OFFSET
                types_by_name[row.line_id, name_id].add(row.unit.game_id)
        lined_types = {type_id for types in types_by_name.values() for type_id in types}
        self.assertLessEqual({Age2UnitData.ARBALESTER.game_id, Age2UnitData.MAN_AT_ARMS.game_id},
                             lined_types)
        for (line_id, name_id), types in types_by_name.items():
            with self.subTest(line=line_id, name_id=name_id):
                self.assertEqual(len(types), 1, types)


if __name__ == "__main__":
    unittest.main()
