import unittest

from ..fuzz.bench import reach
from .bases import Age2RuleTestBase

HUNT = "The Scourge of God can hunt"


def recording(locations, events, answers, local_start=()):
    return reach.Recording(
        seed=1,
        start={"precollected": [], "local_start": list(local_start)},
        options={},
        scenarios=[],
        pool=["Barracks"],
        locations=locations,
        events=events,
        sets=["1"],
        answers=[reach.to_hex(answers)],
    )


class TestReachRecorder(Age2RuleTestBase):
    campaigns = ["Attila the Hun"]
    starting_campaigns = ["Attila the Hun"]
    seed = 7
    rounds = 30
    few_locations = {"techsanity": 0, "unitsanity": 0}

    def recorder(self, **options) -> reach.Recorder:
        self.build(**options)
        return reach.Recorder(self.multiworld, self.world.player)

    def test_two_recordings_of_one_commit_compare_equal(self):
        before = self.recorder().record(self.seed, [], self.rounds)
        rolled_again = self.recorder().record(self.seed, [], self.rounds)
        answered_again = self.recorder().answer(before, [])
        self.assertEqual(before, rolled_again)
        for after in (rolled_again, answered_again):
            comparison = before.compare(after)
            self.assertFalse(comparison.failed, comparison)

    def test_a_changed_location_rule_is_a_difference(self):
        before = self.recorder().record(self.seed, [], self.rounds)
        changed = next(
            name for name in before.locations
            if name not in before.events
            and len({before.reached(index, name) for index in range(len(before.sets))}) == 2
        )
        recorder = self.recorder()
        self.multiworld.get_location(changed, self.world.player).access_rule = lambda _: True
        comparison = before.compare(recorder.answer(before, []))
        self.assertTrue(comparison.failed)
        self.assertEqual([changed], list(comparison.different))
        self.assertGreater(comparison.different[changed].opened, 0)
        self.assertEqual(0, comparison.different[changed].closed)

    def test_item_sets_are_stored_as_names_and_start_apart(self):
        before = self.recorder().record(self.seed, ["House"], self.rounds)
        self.assertEqual(sorted(item.name for item in self.multiworld.itempool), before.pool)
        self.assertEqual(self.rounds, len(before.sets))
        self.assertEqual(
            sorted(item.name for item in self.multiworld.precollected_items[self.world.player]),
            before.start["precollected"],
        )
        self.assertEqual(["House"], before.start["local_start"])

    def test_deep_records_smallest_sets_near_misses_and_labels(self):
        before = self.recorder(**self.few_locations).record_deep(self.seed, [], 3)
        self.assertTrue(before.smallest)
        for name, smallest in before.smallest.items():
            self.assertTrue(before.reached(smallest, name), name)
            for miss in before.near_misses[name]:
                self.assertFalse(before.reached(miss, name), name)
        self.assertIn(HUNT, before.labels)
        self.assertEqual(len(before.sets), len(before.label_answers))
        self.assertNotIn("?", "".join(before.label_answers))

    def test_a_label_is_answered_by_the_rule_that_carries_it(self):
        before = self.recorder(**self.few_locations).record_deep(self.seed, [], 3)
        after = self.recorder(**self.few_locations).answer(before, [])
        column = before.labels.index(HUNT)
        self.assertEqual([answer[column] for answer in before.label_answers],
                         [answer[column] for answer in after.label_answers])

    def test_a_label_nothing_carries_fails(self):
        before = self.recorder(**self.few_locations).record_deep(self.seed, [], 3)
        before.labels = [label if label != HUNT else "nothing asks this" for label in before.labels]
        comparison = before.compare(self.recorder(**self.few_locations).answer(before, []))
        self.assertEqual(["nothing asks this"], comparison.unanswered)
        self.assertTrue(comparison.failed)

    def test_a_shallow_side_leaves_every_label_unanswered(self):
        before = self.recorder(**self.few_locations).record_deep(self.seed, [], 3)
        shallow = self.recorder(**self.few_locations).record(self.seed, [], 3)
        shallow.sets = before.sets
        shallow.answers = before.answers
        comparison = before.compare(shallow)
        self.assertEqual(before.labels, comparison.unanswered)
        self.assertTrue(comparison.failed)


class TestReachComparer(unittest.TestCase):
    def test_an_event_on_one_side_is_listed_not_failed(self):
        before = recording(["Can Guard", "Build Barracks"], ["Can Guard"], [True, True])
        after = recording(["Build Barracks", "Can Defeat"], ["Can Defeat"], [True, False])
        comparison = before.compare(after)
        self.assertEqual(["Can Defeat"], comparison.added)
        self.assertEqual(["Can Guard"], comparison.removed)
        self.assertFalse(comparison.failed, comparison)

    def test_a_location_on_one_side_fails(self):
        before = recording(["Build Barracks", "Build Stable"], [], [True, True])
        after = recording(["Build Barracks"], [], [True])
        comparison = before.compare(after)
        self.assertEqual(["Build Stable"], comparison.lost)
        self.assertTrue(comparison.failed)

    def test_different_starting_items_are_listed_not_failed(self):
        before = recording(["Build Barracks"], [], [True], ["House"])
        after = recording(["Build Barracks"], [], [True], ["Barracks"])
        comparison = before.compare(after)
        self.assertTrue(comparison.start_differs)
        self.assertFalse(comparison.failed, comparison)

    def test_a_closed_answer_fails(self):
        before = recording(["Build Barracks"], [], [True])
        after = recording(["Build Barracks"], [], [False])
        comparison = before.compare(after)
        self.assertEqual({"Build Barracks": reach.Tally(closed=1)}, comparison.different)
        self.assertTrue(comparison.failed)
