import unittest
from test.general import setup_solo_multiworld
from worlds.age2de import Age2World
from worlds.age2de.test import test_never_bare as nb
from worlds.age2de.locations.Techs import Age2TechData
class T(unittest.TestCase):
    def test_seeds(self):
        bad=[]
        for seed in range(1, 41):
            for et in nb.EXISTING_TECHS:
                world = setup_solo_multiworld(Age2World, (), seed=seed).worlds[1]
                for name, value in {**nb.MAXIMAL, "existing_techs": et}.items():
                    getattr(world.options, name).value = value
                for step in ("generate_early", "create_regions", "create_items", "set_rules"):
                    getattr(world, step)()
                found = nb.bare_asks_at(world, world.get_location(Age2TechData.FLETCHING.location_name))
                found = [f for f in found if f.startswith("The Scourge")]
                if found: bad.append((seed, et, found))
        print("BAD", bad[:5], len(bad))
