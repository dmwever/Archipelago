import contextlib
import functools
import pathlib
import unittest
from typing import Iterable, Iterator

from BaseClasses import Entrance, Location
from rule_builder.rules import And, CanReachRegion, Has, HasAll, HasAllCounts, NestedRule, Or, Rule, WrapperRule
from test.general import setup_solo_multiworld

from .. import Age2World
from ..items.Items import Age2ItemData, Resource, SeedResources
from ..locations.Ages import Age2AgeData
from ..locations.Buildings import Age2BuildingData, BuildingOption
from ..locations.Campaigns import Age2CampaignData
from ..locations.Scenarios import Age2ScenarioData
from ..locations.Techs import Age2TechData
from ..locations.UnitLines import Age2UnitLineData
from ..locations.Units import Age2UnitData
from ..logic.Logic import Logic
from ..logic.custom_logic.AgeUpRequirement import AGE_UP_BUILDINGS, AgeUpRequirement
from ..logic.custom_logic.Named import Named
from ..logic.custom_logic.ResourceAmount import HasResourceAmount
from ..logic.ScenarioLogic import ScenarioLogic
from ..logic.custom_logic.ScenarioQuestions import (
    ScenarioCanBuild,
    ScenarioCanResearch,
    ScenarioCanTrain,
    ScenarioHasEasyResource,
    ScenarioHasReached,
    ScenarioHasSomeResource,
    ScenarioQuestion,
)
from ..Options import (
    ExistingTechs,
    IncludeUniqueUnits,
    PartnerTrade,
    ShuffleVillager,
    Techsanity,
    Unitsanity,
)
from ..regions.scenarios.ScenarioBuildingRegions import ScenarioBuildingEntranceKind
from ..logic.custom_logic.EconomyRoute import Strength
from ..regions.scenarios.ScenarioResourceRegions import Economy, ScenarioResourceRegion
from . import bases

ALLOWLIST = pathlib.Path(__file__).with_name("never_bare_allowlist.txt")

QUESTIONS = {
    question.__name__: (question, subject)
    for question, subject in (
        (ScenarioCanBuild, "building"),
        (ScenarioCanResearch, "tech"),
        (ScenarioCanTrain, "unit"),
        (ScenarioHasReached, "age"),
        (ScenarioHasEasyResource, "resource"),
        (ScenarioHasSomeResource, "resource"),
    )
}
RESOURCE_QUESTIONS = {ScenarioHasEasyResource.__name__, ScenarioHasSomeResource.__name__}
TOWN_CENTER = frozenset({Resource.WOOD, Resource.STONE})
STANDING_OR_BUILDABLE = ", standing or buildable"
STANDING_OR_PAID_FOR = ", standing or paid for"
STANDING_OR_PAID_FOR_SOME = ", standing or paid for some"
SEED_ITEMS = {
    item.item_name: frozenset(item.type.resources)
    for item in Age2ItemData
    if isinstance(item.type, SeedResources)
}

CAMPAIGNS = {campaign.campaign_name for campaign in Age2CampaignData}
MAXIMAL = {
    "enabled_campaigns": CAMPAIGNS,
    "starting_campaigns": CAMPAIGNS,
    "techsanity": Techsanity.option_all,
    "unitsanity": Unitsanity.option_all,
    "shuffle_villager": ShuffleVillager.option_include_professions,
    "include_unique_units": IncludeUniqueUnits.option_both,
    "shuffle_buildings": {
        BuildingOption.base,
        BuildingOption.economy,
        BuildingOption.tech,
        BuildingOption.military,
        BuildingOption.castle,
        BuildingOption.defense,
        BuildingOption.unique,
        BuildingOption.wonder,
    },
    "partner_trade": PartnerTrade.option_allies_and_enemies,
    "market_trade": True,
}
EXISTING_TECHS = (ExistingTechs.option_vanilla, ExistingTechs.option_start_in_dark_age)

type Spot = Location | Entrance

type Subject = tuple[str, object, frozenset[Resource]]

class BareAsks:

    def __init__(self, world: Age2World) -> None:
        self.world = world
        self.subjects = subjects(world.rules.logic)
        self.bare_asks_by_rule: dict[tuple[int, frozenset[Resource]], frozenset[str]] = {}
        self.paid_by_rule: dict[int, frozenset[Resource]] = {}

    def asks(self, rule: Rule.Resolved) -> Subject:
        if not isinstance(rule, ScenarioQuestion.Resolved) or rule.description not in self.subjects:
            return "", None, frozenset()
        return self.subjects[rule.description]

    def cost(self, rule: Rule.Resolved) -> frozenset[Resource] | None:
        question, _, cost = self.asks(rule)
        if question in QUESTIONS and question not in RESOURCE_QUESTIONS:
            return cost
        if isinstance(rule, Named.Resolved) and rule.label.endswith(STANDING_OR_BUILDABLE):
            buildable = self.buildable_in(rule.child)
            if buildable is None:
                return frozenset()
            return self.cost(buildable)
        return None

    def buildable_in(self, rule: Rule.Resolved) -> Rule.Resolved | None:
        if self.asks(rule)[0] == ScenarioCanBuild.__name__:
            return rule
        if isinstance(rule, (Or.Resolved, And.Resolved)):
            for child in rule.children:
                found = self.buildable_in(child)
                if found is not None:
                    return found
        return None

    def pays_for(self, rule: Rule.Resolved) -> frozenset[Resource]:
        if id(rule) not in self.paid_by_rule:
            self.paid_by_rule[id(rule)] = self._pays_for(rule)
        return self.paid_by_rule[id(rule)]

    def _pays_for(self, rule: Rule.Resolved) -> frozenset[Resource]:
        question, subject, _ = self.asks(rule)
        if question in RESOURCE_QUESTIONS:
            return frozenset({subject})
        if isinstance(rule, HasResourceAmount.Resolved):
            return frozenset({rule.resource})
        if isinstance(rule, Has.Resolved):
            return self.paid_by_seed_items([rule.item_name])
        if isinstance(rule, HasAll.Resolved):
            return self.paid_by_seed_items(rule.item_names)
        if isinstance(rule, HasAllCounts.Resolved):
            return self.paid_by_seed_items([name for name, _ in rule.item_counts])
        if isinstance(rule, Or.Resolved):
            return frozenset.intersection(*[self.pays_for(child) for child in rule.children])
        if isinstance(rule, CanReachRegion.Resolved):
            return self.pays_for_region(rule.region_name)
        if isinstance(rule, (And.Resolved, AgeUpRequirement.Resolved)):
            return frozenset().union(*[self.pays_for(child) for child in rule.children])
        unasked_question = isinstance(rule, ScenarioQuestion.Resolved) and not question
        if isinstance(rule, Named.Resolved) or unasked_question:
            if rule.description.endswith((STANDING_OR_PAID_FOR, STANDING_OR_PAID_FOR_SOME)):
                buildable = self.buildable_in(rule.answer)
                if buildable is not None:
                    return self.pays_for(rule.answer) | own_cost(self.asks(buildable)[1])
            return self.pays_for(rule.answer)
        return frozenset()

    def pays_for_region(self, region_name: str) -> frozenset[Resource]:
        region = self.world.get_region(region_name)
        if isinstance(region, ScenarioResourceRegion):
            return frozenset({region.made}) & frozenset(Resource)
        ways = self.world.regions.explain_entrance_rules(region_name)
        if not ways.children:
            return frozenset()
        paid = frozenset.intersection(*[self.pays_for(way) for way in ways.children])
        buildable = self.buildable_in(ways)
        return paid | own_cost(self.asks(buildable)[1]) if buildable is not None else paid

    def paid_on_the_way_to(self, spot: Spot) -> frozenset[Resource]:
        if isinstance(spot, Entrance):
            return self.pays_for_region(spot.parent_region.name)
        return frozenset()

    def paid_by_seed_items(self, item_names: Iterable[str]) -> frozenset[Resource]:
        return frozenset().union(*[
            SEED_ITEMS[name] for name in item_names
                if name in SEED_ITEMS
        ])

    def bare_asks_under(self, rule: Rule.Resolved, paid: frozenset[Resource]) -> frozenset[str]:
        key = (id(rule), paid)
        if key not in self.bare_asks_by_rule:
            self.bare_asks_by_rule[key] = frozenset(self._bare_asks_under(rule, paid))
        return self.bare_asks_by_rule[key]

    def _bare_asks_under(self, rule: Rule.Resolved, paid: frozenset[Resource]) -> set[str]:
        if rule.always_true or rule.always_false:
            return set()
        cost = self.cost(rule)
        if cost is not None:
            unpaid = cost - paid
            if not unpaid:
                return set()
            named = ", ".join(sorted(resource.name.lower() for resource in unpaid))
            return {f"{rule.description} (unpaid: {named})"}
        if isinstance(rule, ScenarioQuestion.Resolved):
            return set(self.bare_asks_under(rule.answer, paid))
        if isinstance(rule, And.Resolved):
            paid = paid.union(*[self.pays_for(child) for child in rule.children])
        if isinstance(rule, NestedRule.Resolved):
            return {
                found for child in rule.children
                    for found in self.bare_asks_under(child, paid)
            }
        if isinstance(rule, WrapperRule.Resolved):
            return set(self.bare_asks_under(rule.child, paid))
        return set()

@functools.cache
def maximal_world(existing_techs: int) -> Age2World:
    world = setup_solo_multiworld(Age2World, ()).worlds[1]
    for name, value in {**MAXIMAL, "existing_techs": existing_techs}.items():
        getattr(world.options, name).value = value
    for step in ("generate_early", "create_regions", "create_items", "set_rules"):
        getattr(world, step)()
    return world

def bare_asks(world: Age2World) -> set[str]:
    walk = BareAsks(world)
    found: set[str] = set()
    for spot in spots_with_rules(world):
        found.update(
            f"{spot.name}: {description}"
            for description in walk.bare_asks_under(spot.access_rule, walk.paid_on_the_way_to(spot))
        )
    return found

def subjects(logic: Logic) -> dict[str, Subject]:
    found: dict[str, Subject] = {}
    for name, scenario, *asked in logic.scenario_answers:
        if name not in QUESTIONS:
            continue
        question, subject = QUESTIONS[name]
        description = question(scenario=scenario, **{subject: asked[0]}).describe(scenario)
        found[description] = (name, asked[0], cost_of(logic.for_scenario(scenario), asked[0]))
    return found

def cost_of(scenario: ScenarioLogic, subject: object) -> frozenset[Resource]:
    if isinstance(subject, Resource):
        return frozenset()
    if isinstance(subject, Age2AgeData):
        return advance_cost(scenario, subject)
    cost = own_cost(subject) | advance_cost(scenario, subject.age)
    if isinstance(subject, Age2UnitData):
        return cost | building_cost(scenario, subject.logic_buildings)
    if isinstance(subject, Age2TechData):
        return cost | building_cost(scenario, subject.buildings)
    return cost

def building_cost(
    scenario: ScenarioLogic,
    buildings: Iterable[Age2BuildingData],
) -> frozenset[Resource]:
    theirs = [
        building for building in buildings
            if scenario.civilization.can_build(building)
    ]
    if not theirs or any(is_standing(scenario, building) for building in theirs):
        return frozenset()
    cheapest = min(theirs, key=lambda building: sum(building.cost.values()))
    return own_cost(cheapest)

def own_cost(
    subject: Age2AgeData | Age2BuildingData | Age2TechData | Age2UnitData,
) -> frozenset[Resource]:
    return frozenset(
        resource for resource, amount in subject.cost.items()
            if amount > 0
    )

def advance_cost(scenario: ScenarioLogic, age: Age2AgeData) -> frozenset[Resource]:
    return frozenset().union(*[
        advance_cost_into(scenario, advanced)
        for advanced in Age2AgeData
            if scenario.ages.start_age < advanced <= age
    ])

def advance_cost_into(scenario: ScenarioLogic, age: Age2AgeData) -> frozenset[Resource]:
    cost = set(own_cost(age))
    if not is_standing(scenario, Age2BuildingData.TOWN_CENTER):
        cost |= TOWN_CENTER
    standing = [
        building for building in AGE_UP_BUILDINGS[age]
            if is_standing(scenario, building)
    ]
    castle = age is Age2AgeData.IMPERIAL and is_standing(scenario, Age2BuildingData.CASTLE)
    if len(standing) < 2 and not castle:
        cost.add(Resource.WOOD)
        if age is Age2AgeData.IMPERIAL:
            cost.add(Resource.STONE)
    return frozenset(cost)

def is_standing(scenario: ScenarioLogic, building: Age2BuildingData) -> bool:
    standing = scenario.starting_state.starts_with_building[building]
    return standing.resolve(scenario.logic.world).always_true

def spots_with_rules(world: Age2World) -> list[Spot]:
    every = [
        *world.multiworld.get_locations(world.player),
        *world.multiworld.get_entrances(world.player),
    ]
    return [
        spot for spot in every
            if isinstance(spot.access_rule, Rule.Resolved)
    ]

def bare_asks_at(world: Age2World, location: Location) -> set[str]:
    walk = BareAsks(world)
    if isinstance(location.access_rule, Rule.Resolved):
        rules = [location.access_rule]
    else:
        rules = list(world.regions.explain_entrance_rules(location.parent_region.name).children)
    return {found for rule in rules for found in walk.bare_asks_under(rule, frozenset())}

def findings() -> set[str]:
    return set().union(*[
        bare_asks(maximal_world(existing_techs)) for existing_techs in EXISTING_TECHS
    ])

def allowlist() -> set[str]:
    return set(ALLOWLIST.read_text(encoding="utf-8").splitlines())

def unlisted_and_stale(allowed: set[str], found: set[str]) -> tuple[list[str], list[str]]:
    return sorted(found - allowed), sorted(allowed - found)

class TestNothingIsAskedBare(unittest.TestCase):

    maxDiff = None

    RISING_PALADIN = "Complete The Rising: The Rising can train a Paladin (unpaid: stone)"

    def test_every_bare_ask_is_on_the_allowlist_and_every_entry_is_still_bare(self):
        unlisted, stale = unlisted_and_stale(allowlist(), findings())
        self.assertEqual(
            ([], []),
            (unlisted, stale),
            "The first list is unpaid questions asked with nothing paying for them: pay for "
            "each beside the question. The second is sites now paid for: delete them from "
            "never_bare_allowlist.txt.",
        )

    def findings_with_a_bare_university(self) -> tuple[str, set[str]]:
        world = maximal_world(ExistingTechs.option_vanilla)
        location = world.get_location(Age2BuildingData.BARRACKS.location_name)
        scourge = world.rules.logic.for_scenario(Age2ScenarioData.AP_ATTILA_1)
        bare = scourge.buildings.can_build_unpaid(Age2BuildingData.UNIVERSITY)
        added = (
            f"{location.name}: The Scourge of God can build a University "
            "(unpaid: food, gold, stone, wood)"
        )
        with self.rule_added(location, bare.resolve(world), world):
            return added, findings()

    def test_a_bare_build_added_to_a_location_is_named(self):
        added, found = self.findings_with_a_bare_university()
        unlisted, _ = unlisted_and_stale(allowlist(), found)
        self.assertEqual([added], unlisted)

    def test_a_still_bare_site_taken_off_the_allowlist_fails(self):
        added, found = self.findings_with_a_bare_university()
        self.assertEqual(([], []), unlisted_and_stale(allowlist() | {added}, found))
        self.assertEqual(([added], []), unlisted_and_stale(allowlist(), found))

    def test_an_entry_whose_site_is_now_paid_fails(self):
        unlisted, stale = unlisted_and_stale(
            allowlist() | {self.RISING_PALADIN},
            findings(),
        )
        self.assertEqual(([], [self.RISING_PALADIN]), (unlisted, stale))

    def test_no_entry_is_at_a_reach_build_tech_or_unit_location(self):
        located = {
            location.location_name
            for data in (Age2BuildingData, Age2TechData, Age2UnitData)
            for location in data
        }
        at_them = sorted(
            entry for entry in allowlist()
                if entry.startswith("Reach ") or entry.split(": ")[0] in located
        )
        self.assertEqual([], at_them)

    @staticmethod
    @contextlib.contextmanager
    def rule_added(location: Location, rule: Rule.Resolved, world: Age2World) -> Iterator[None]:
        original = location.access_rule
        location.access_rule = (And.Resolved((original, rule), player=world.player)
                                if isinstance(original, Rule.Resolved) else rule)
        try:
            yield
        finally:
            location.access_rule = original

@contextlib.contextmanager
def entrance_rule_replaced(
    entrance: Entrance,
    rule: Rule.Resolved,
    world: Age2World,
) -> Iterator[None]:
    original = entrance.access_rule
    explained = dict(world.regions._entrance_rules)
    entrance.access_rule = rule
    try:
        yield
    finally:
        entrance.access_rule = original
        world.regions._entrance_rules = explained

class TestTheWalkFollowsRegions(unittest.TestCase):

    def test_an_unpaid_entrance_into_a_building_region_is_named(self):
        world = maximal_world(ExistingTechs.option_vanilla)
        entrance = bases.building_entrances(world, ScenarioBuildingEntranceKind.paid_for)[
            (Age2ScenarioData.AP_ATTILA_1, Age2BuildingData.UNIVERSITY)]
        scourge = world.rules.logic.for_scenario(Age2ScenarioData.AP_ATTILA_1)
        bare = scourge.buildings.can_build_unpaid(Age2BuildingData.UNIVERSITY).resolve(world)
        with entrance_rule_replaced(entrance, bare, world):
            found = findings()
        self.assertIn(
            f"{entrance.name}: The Scourge of God can build a University "
            "(unpaid: food, gold, stone, wood)",
            found,
        )

    def test_a_region_pays_for_its_building(self):
        world = maximal_world(ExistingTechs.option_vanilla)
        walk = BareAsks(world)
        scourge = world.rules.logic.for_scenario(Age2ScenarioData.AP_ATTILA_1)
        university = scourge.has_building(Age2BuildingData.UNIVERSITY).resolve(world)
        self.assertLessEqual(own_cost(Age2BuildingData.UNIVERSITY), walk.pays_for(university))


    def test_an_unpaid_entrance_into_an_age_region_is_named(self):
        world = maximal_world(ExistingTechs.option_vanilla)
        entrance = world.multiworld.get_entrance("The Scourge of God: Advance to Feudal Age", world.player)
        scourge = world.rules.logic.for_scenario(Age2ScenarioData.AP_ATTILA_1)
        bare = scourge.ages.has_reached(Age2AgeData.FEUDAL).resolve(world)
        with entrance_rule_replaced(entrance, bare, world):
            found = findings()
        self.assertIn(
            f"{entrance.name}: The Scourge of God has reached the Feudal Age (unpaid: food, stone, wood)",
            found,
        )

    def test_an_age_region_pays_for_its_advance(self):
        world = maximal_world(ExistingTechs.option_vanilla)
        walk = BareAsks(world)
        scourge = world.rules.logic.for_scenario(Age2ScenarioData.AP_ATTILA_1)
        feudal = scourge.ages.can_advance(Age2AgeData.FEUDAL).resolve(world)
        self.assertLessEqual(advance_cost(scourge, Age2AgeData.FEUDAL), walk.pays_for(feudal))

    def test_an_unpaid_entrance_into_a_resource_region_is_named(self):
        world = maximal_world(ExistingTechs.option_vanilla)
        entrance = world.multiworld.get_entrance(
            "The Scourge of God: Wood at Scale from Lumberjacks with a Base", world.player)
        scourge = world.rules.logic.for_scenario(Age2ScenarioData.AP_ATTILA_1)
        bare = scourge.buildings.can_build_unpaid(Age2BuildingData.UNIVERSITY).resolve(world)
        with entrance_rule_replaced(entrance, bare, world):
            found = findings()
        self.assertIn(
            f"{entrance.name}: The Scourge of God can build a University "
            "(unpaid: food, gold, stone, wood)",
            found,
        )

    def test_a_resource_region_pays_for_its_resource(self):
        world = maximal_world(ExistingTechs.option_vanilla)
        walk = BareAsks(world)
        scourge = world.rules.logic.for_scenario(Age2ScenarioData.AP_ATTILA_1)
        wood = scourge.economy.region(Resource.WOOD, Strength.AT_SCALE, Economy.WHOLE).resolve(world)
        self.assertEqual(frozenset({Resource.WOOD}), walk.pays_for(wood))


    def test_an_unpaid_entrance_into_a_unit_region_is_named(self):
        world = maximal_world(ExistingTechs.option_vanilla)
        entrance = world.multiworld.get_entrance(
            "The Scourge of God: Militia trained at Barracks", world.player)
        scourge = world.rules.logic.for_scenario(Age2ScenarioData.AP_ATTILA_1)
        bare = scourge.units.can_train_unpaid(Age2UnitData.MILITIA).resolve(world)
        with entrance_rule_replaced(entrance, bare, world):
            found = findings()
        self.assertIn(f"{entrance.name}: The Scourge of God can train a Militia (unpaid: food, gold)", found)

    def test_a_unit_entrance_is_paid_its_building_by_the_region_it_leaves(self):
        world = maximal_world(ExistingTechs.option_vanilla)
        entrance = world.multiworld.get_entrance(
            "The Scourge of God: Monk trained at Monastery", world.player)
        self.assertLessEqual(own_cost(Age2BuildingData.MONASTERY), BareAsks(world).paid_on_the_way_to(entrance))


class TestTheWalkCountsTheAdvance(unittest.TestCase):

    SCOURGE = "The Scourge of God"

    def scourge_asks_bare_at(self, location_name: str) -> list[str]:
        found: set[str] = set()
        for existing_techs in EXISTING_TECHS:
            world = maximal_world(existing_techs)
            found |= bare_asks_at(world, world.get_location(location_name))
        return sorted(description for description in found if description.startswith(self.SCOURGE))

    def test_attila_1_pays_the_advance_for_its_archer(self):
        self.assertEqual([], self.scourge_asks_bare_at(Age2UnitData.ARCHER.location_name))

    def test_attila_1_pays_the_advance_for_fletching(self):
        self.assertEqual([], self.scourge_asks_bare_at(Age2TechData.FLETCHING.location_name))

    def test_attila_1_pays_the_advance_for_its_archery_range(self):
        archery_range = Age2BuildingData.ARCHERY_RANGE.location_name
        self.assertEqual([], self.scourge_asks_bare_at(archery_range))

    def test_a_bare_age_costs_its_price_and_its_advance(self):
        world = maximal_world(ExistingTechs.option_vanilla)
        location = world.get_location(Age2BuildingData.BARRACKS.location_name)
        scourge = world.rules.logic.for_scenario(Age2ScenarioData.AP_ATTILA_1)
        bare = scourge.ages.has_reached(Age2AgeData.FEUDAL)
        with TestNothingIsAskedBare.rule_added(location, bare.resolve(world), world):
            found = bare_asks_at(world, location)
        self.assertIn("The Scourge of God has reached the Feudal Age (unpaid: food, stone, wood)", found)

    def test_an_age_the_scenario_starts_in_costs_nothing(self):
        world = maximal_world(ExistingTechs.option_vanilla)
        location = world.get_location(Age2BuildingData.BARRACKS.location_name)
        walls = world.rules.logic.for_scenario(Age2ScenarioData.AP_ATTILA_3)
        bare = walls.ages.has_reached(Age2AgeData.CASTLE)
        with TestNothingIsAskedBare.rule_added(location, bare.resolve(world), world):
            found = bare_asks_at(world, location)
        asked = {description.split(" (unpaid")[0] for description in found}
        self.assertNotIn("The Walls of Constantinople has reached the Castle Age", asked)

class TestTheWalkCostsTheBuildingItIsTrainedOrResearchedAt(unittest.TestCase):
    MILITIA = "The Scourge of God can train a Militia"

    def bare_asks_in(self, rule: Rule) -> set[str]:
        world = maximal_world(ExistingTechs.option_vanilla)
        resolved = rule.resolve(world)
        walk = BareAsks(world)
        return set(walk.bare_asks_under(resolved, frozenset()))

    def scourge(self) -> ScenarioLogic:
        world = maximal_world(ExistingTechs.option_vanilla)
        return world.rules.logic.for_scenario(Age2ScenarioData.AP_ATTILA_1)

    def army_defence(self) -> Rule:
        scourge = self.scourge()
        return (scourge.units.can_field_unpaid(Age2UnitLineData.MILITIA_LINE)
                & scourge.economy.can_pay_some([Resource.FOOD, Resource.GOLD]))

    def test_an_army_defence_paying_no_training_building_is_flagged(self):
        self.assertEqual({f"{self.MILITIA} (unpaid: wood)"}, self.bare_asks_in(self.army_defence()))

    def test_the_same_defence_paying_some_of_a_barracks_is_not(self):
        paid = (self.army_defence()
                & self.scourge().units.can_pay_some_for_training_building(Age2UnitData.MILITIA))
        self.assertEqual(set(), self.bare_asks_in(paid))

    def test_a_tech_paying_no_research_building_is_flagged(self):
        scourge = self.scourge()
        loom = (scourge.techs.can_research_unpaid(Age2TechData.LOOM)
                & scourge.economy.can_pay_some([Resource.GOLD]))
        self.assertEqual({"The Scourge of God can research Loom (unpaid: stone, wood)"},
                         self.bare_asks_in(loom))

if __name__ == "__main__":
    unittest.main()
