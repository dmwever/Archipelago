from ..Options import Techsanity
from ..items.Items import Age2ItemData
from ..locations.Buildings import Age2BuildingData
from ..locations.Techs import Age2TechData
from .bases import Age2RuleTestBase

UNIVERSITY = Age2BuildingData.UNIVERSITY
UIGHUR_TRIBE = Age2ItemData.AP_GENGHIS_1_UIGHUR_TRIBE.item_name
RESEARCH_CHEMISTRY = Age2TechData.CHEMISTRY.location_name


class TestAHandedOverTechOpensWithoutItsBuilding(Age2RuleTestBase):
    campaigns = ["Genghis Khan"]
    starting_campaigns = ["Genghis Khan"]

    def build(self, **options):
        options.setdefault("techsanity", Techsanity.option_generic)
        return super().build(**options)

    def reaches_a_university(self, state) -> bool:
        return state.can_reach_region(UNIVERSITY.item.item_name, self.world.player)

    def test_the_uighurs_open_research_chemistry_in_crucible_with_no_university(self):
        self.build()
        state = self.state_without(UNIVERSITY.item.item_name)
        self.assertFalse(self.reaches_a_university(state))
        self.assertTrue(self.can_reach(RESEARCH_CHEMISTRY, state))

    def test_without_the_uighurs_or_a_university_research_chemistry_stays_shut(self):
        self.build()
        state = self.state_without(UNIVERSITY.item.item_name, UIGHUR_TRIBE)
        self.assertFalse(self.can_reach(RESEARCH_CHEMISTRY, state))

    def test_every_handed_over_tech_sits_outside_its_building(self):
        self.build()
        building_regions = {building.item.item_name for building in Age2BuildingData}
        for scenario_logic in self.world.rules.logic.scenarios:
            for tech in scenario_logic.starting_state.obtains_tech:
                if tech not in self.world.pool.techs.shuffled:
                    continue
                with self.subTest(scenario=scenario_logic.scenario.name, tech=tech.name):
                    location = self.world.get_location(tech.location_name)
                    self.assertNotIn(location.parent_region.name, building_regions)


class TestAHandedOverTechIsScenarioData(Age2RuleTestBase):
    campaigns = ["Attila the Hun", "Joan of Arc", "Genghis Khan"]

    def test_the_logic_grants_exactly_the_techs_the_scenario_hands_over(self):
        self.build(techsanity=Techsanity.option_all)
        for scenario in self.world.rules.logic.scenarios:
            with self.subTest(scenario.scenario.scenario_name):
                self.assertEqual(set(scenario.scenario.trigger_techs),
                                 set(scenario.starting_state.obtains_tech))
