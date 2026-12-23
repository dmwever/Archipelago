from rule_builder.rules import Has, Rule

from . import bases
from ..Options import ExistingTechs, PartnerTrade
from ..items.Items import Age2ItemData, Resource
from ..locations.Scenarios import Age2ScenarioData
from ..logic.custom_logic.EconomyRoute import RouteResource, Strength

HOUSED = {RouteResource.HOUSING: Strength.AT_SCALE}

class EconomyCapitalBase(bases.Age2RuleTestBase):
    campaigns = ["Attila the Hun"]
    starting_campaigns = ["Attila the Hun"]

    def needs(self, scenario: Age2ScenarioData) -> dict[str, dict[Resource, Strength]]:
        routes = self.world.rules.logic.for_scenario(scenario).routes
        return {route.name: dict(route.needs) for route in routes.every_route()}

    def possible(self, scenario: Age2ScenarioData) -> set[str]:
        return {entrance.route.name for entrance in bases.route_entrances(self.world, scenario)
                if not entrance.access_rule.always_false}

    def regions_asked(self, scenario: Age2ScenarioData, name: str) -> set[str]:
        routes = self.world.rules.logic.for_scenario(scenario).routes
        route = next(route for route in routes.every_route() if route.name == name)
        return set(route.leaf.resolve(self.world).region_dependencies())


class TestTradeAndRelicsPayTheirAgeThroughItsRegion(EconomyCapitalBase):

    def test_their_needs_ask_no_food_for_the_age(self):
        self.build(partner_trade=PartnerTrade.option_allies_and_enemies)
        needs = self.needs(Age2ScenarioData.AP_ATTILA_3)
        for name in ("Trade Cogs", "Trade Carts", "Relics at a Monastery", "Fish Traps"):
            with self.subTest(name):
                self.assertNotIn(Resource.FOOD, needs[name])

    def test_a_castle_start_can_run_them(self):
        self.build(partner_trade=PartnerTrade.option_allies_and_enemies)
        possible = self.possible(Age2ScenarioData.AP_ATTILA_3)
        self.assertIn("Trade Cogs", possible)
        self.assertIn("Relics at a Monastery", possible)

    def test_under_start_in_dark_age_relics_ask_the_castle_age(self):
        self.build(existing_techs=ExistingTechs.option_start_in_dark_age)
        castle = "The Walls of Constantinople: Castle Age"
        self.assertIn(castle, self.regions_asked(Age2ScenarioData.AP_ATTILA_3, "Relics at a Monastery"))

    def test_only_a_trained_monk_needs_housing(self):
        self.build(existing_techs=ExistingTechs.option_start_in_dark_age)
        needs = self.needs(Age2ScenarioData.AP_ATTILA_3)
        self.assertEqual({RouteResource.HOUSING: Strength.SOME}, needs["Relics at a Monastery"])
        self.assertEqual({}, needs["Relics with a standing Monk at a Monastery"])


class TestAFeudalOrLaterStartAsksNoFoodForMarketTrade(EconomyCapitalBase):

    def test_market_trade_is_possible_and_needs_no_food(self):
        self.build(market_trade=True)
        self.assertIn("Market Trade", self.possible(Age2ScenarioData.AP_ATTILA_2))
        self.assertEqual(
            {Resource.WOOD: Strength.AT_SCALE},
            self.needs(Age2ScenarioData.AP_ATTILA_2)["Market Trade"],
        )


class TestAtScaleVillagersPayForTheirCampThroughItsRegion(EconomyCapitalBase):

    VILLAGERS = {Resource.FOOD: Strength.SOME, **HOUSED}
    CAMPS = (
        ("Villagers gathering gold with a Base at a Mining Camp", "Mining Camp"),
        ("Villagers gathering stone with a Base at a Mining Camp", "Mining Camp"),
        ("Villagers gathering food with a Base at a Mill", "Mill"),
    )

    def test_the_camp_is_its_region_and_the_route_needs_only_villagers(self):
        self.build()
        needs = self.needs(Age2ScenarioData.AP_ATTILA_1)
        for route, camp in self.CAMPS:
            with self.subTest(route=route):
                self.assertEqual(self.VILLAGERS, needs[route])
                self.assertIn(f"The Scourge of God: {camp}",
                              self.regions_asked(Age2ScenarioData.AP_ATTILA_1, route))


class TestEveryRouteOnABaseTrainsVillagers(EconomyCapitalBase):

    ON_A_BASE = ("with a Base", "Farmers", "Villagers and Fishing Ships")

    def test_every_route_asking_for_a_base_needs_some_food(self):
        self.build()
        for scenario in (Age2ScenarioData.AP_ATTILA_1, Age2ScenarioData.AP_ATTILA_4):
            on_a_base = {name: needs for name, needs in self.needs(scenario).items()
                         if any(marker in name for marker in self.ON_A_BASE)}
            with self.subTest(scenario=scenario.name):
                self.assertGreater(len(on_a_base), 6)
                self.assertEqual([], [name for name, needs in on_a_base.items()
                                      if needs.get(Resource.FOOD, 0) < Strength.SOME])


class TestASecondTownCenterAsACampPaysThroughItsNeeds(EconomyCapitalBase):
    """#32 item 4: a second Town Center as a camp is its own route per at-scale route, paying
    *some* wood and stone for itself through its needs and, below Castle, asking the Castle Age."""

    AT_SCALE = (
        "Lumberjacks with a Base",
        "Villagers gathering food with a Base",
        "Villagers gathering gold with a Base",
        "Villagers gathering stone with a Base",
        "Villagers and Fishing Ships gathering food",
        "Villagers and Fishing Ships gathering gold",
    )
    TOWN_CENTER = {Resource.WOOD: Strength.SOME, Resource.STONE: Strength.SOME}
    TOWN_CENTER_ITEMS = {
        Age2ItemData.TOWN_CENTER_WOOD.item_name,
        Age2ItemData.TOWN_CENTER_STONE.item_name,
    }
    EXISTING_TECHS = (ExistingTechs.option_vanilla, ExistingTechs.option_start_in_dark_age)

    @staticmethod
    def boats(route: str) -> dict[Resource, Strength]:
        if route.startswith("Villagers and Fishing Ships"):
            return {Resource.WOOD: Strength.AT_SCALE}
        return {}

    def camp_routes(self, ending: str) -> dict[str, dict[Resource, Strength]]:
        return {
            name: needs for name, needs in self.needs(Age2ScenarioData.AP_ATTILA_1).items()
                if "second Town Center" in name and name.endswith(ending)
        }

    def test_it_needs_some_wood_and_stone_and_the_villagers_food(self):
        self.build(existing_techs=ExistingTechs.option_start_in_dark_age)
        expected = {
            f"{route} at a second Town Center": {
                **self.TOWN_CENTER,
                **self.boats(route),
                Resource.FOOD: Strength.SOME,
                **HOUSED,
            }
            for route in self.AT_SCALE
        }
        self.assertEqual(expected, self.camp_routes(""))

    def test_below_castle_it_asks_the_castle_age(self):
        self.build(existing_techs=ExistingTechs.option_start_in_dark_age)
        for route in self.AT_SCALE:
            with self.subTest(route=route):
                self.assertIn("The Scourge of God: Castle Age",
                              self.regions_asked(Age2ScenarioData.AP_ATTILA_1, f"{route} at a second Town Center"))

    def test_the_camp_never_asks_the_town_center_items(self):
        for existing_techs in self.EXISTING_TECHS:
            with self.subTest(existing_techs=existing_techs):
                self.build(existing_techs=existing_techs)
                for scenario in self.world.rules.logic.scenarios:
                    camp = scenario.buildings.can_build_tc_as_camp().resolve(self.world)
                    self.assertEqual(set(), self.TOWN_CENTER_ITEMS & self.items_asked(camp))

    def test_the_defence_never_asks_the_town_center_items(self):
        for existing_techs in self.EXISTING_TECHS:
            with self.subTest(existing_techs=existing_techs):
                self.build(existing_techs=existing_techs)
                for scenario in self.world.rules.logic.scenarios:
                    defence = scenario.buildings.can_build_tc_as_defence().resolve(self.world)
                    self.assertEqual(set(), self.TOWN_CENTER_ITEMS & self.items_asked(defence))

    def items_asked(self, rule: Rule.Resolved) -> set[str]:
        if isinstance(rule, Has.Resolved):
            return {rule.item_name}
        below = [
            getattr(rule, name) for name in ("child", "answer")
                if hasattr(rule, name)
        ]
        if hasattr(rule, "children"):
            below += list(rule.children)
        return set().union(*[self.items_asked(child) for child in below])
