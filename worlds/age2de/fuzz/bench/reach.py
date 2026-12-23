from __future__ import annotations

import collections
import dataclasses
import enum
import gzip
import json
import pathlib
import random
from dataclasses import dataclass, field
from typing import Any, Callable, Iterable, Iterator

from BaseClasses import CollectionState, Location, MultiWorld

from rule_builder.rules import Rule

ROUNDS = 300
PLAYER = 1
LABEL_CARRIERS = ("description", "label")
INNER_RULES = ("answer", "child", "children", "routes")


def to_hex(bits: Iterable[bool]) -> str:
    number = 0
    for position, bit in enumerate(bits):
        number |= int(bit) << position
    return format(number, "x")


def from_hex(text: str, length: int) -> list[bool]:
    number = int(text, 16)
    return [bool(number >> position & 1) for position in range(length)]


def roll_sets(seed: int, pool_size: int, rounds: int) -> list[tuple[int, ...]]:
    rng = random.Random(seed)
    sets = []
    for number in range(rounds):
        if number % 3 == 2:
            held = list(range(pool_size))
            for _ in range(rng.randint(0, 12)):
                held.pop(rng.randrange(len(held)))
        else:
            share = rng.random()
            held = [index for index in range(pool_size) if rng.random() < share]
        sets.append(tuple(held))
    return sets


class Flip(enum.Enum):
    OPENED = "opened"
    CLOSED = "closed"

    @classmethod
    def towards(cls, now_reached: bool) -> Flip:
        return cls.OPENED if now_reached else cls.CLOSED


@dataclass
class Tally:
    opened: int = 0
    closed: int = 0
    generations: int = 0

    def count(self, flip: Flip) -> None:
        setattr(self, flip.value, getattr(self, flip.value) + 1)

    def __add__(self, other: Tally) -> Tally:
        return Tally(self.opened + other.opened, self.closed + other.closed, self.generations + 1)


def never(state: CollectionState) -> bool:
    return False


class Kind(enum.Enum):
    REGION = "region"
    LOCATION = "location"
    NAMED = "named"
    ENTRANCE = "entrance"
    ANY_REGION = "any region"

    def answerer(self, recorder: Recorder, name: str | list[str]) -> Callable[[CollectionState], bool] | None:
        if self is Kind.REGION:
            if name not in recorder.multiworld.regions.region_cache[recorder.player]:
                return never
            return recorder.multiworld.get_region(name, recorder.player).can_reach
        if self is Kind.ANY_REGION:
            regions = [Kind.REGION.answerer(recorder, one) for one in name]
            return lambda state: any(region(state) for region in regions)
        if self is Kind.ENTRANCE:
            if name not in recorder.multiworld.regions.entrance_cache[recorder.player]:
                return never
            return recorder.multiworld.get_entrance(name, recorder.player).can_reach
        if self is Kind.LOCATION:
            return recorder.multiworld.get_location(name, recorder.player).can_reach
        if name not in recorder.labelled:
            return None
        return recorder.labelled[name]


@dataclass
class Recording:
    seed: int
    start: dict[str, list[str]]
    options: dict[str, Any]
    scenarios: list[str]
    pool: list[str]
    locations: list[str]
    events: list[str]
    sets: list[str] = field(default_factory=list)
    answers: list[str] = field(default_factory=list)
    own_pool: list[str] | None = None
    smallest: dict[str, int] | None = None
    near_misses: dict[str, list[int]] | None = None
    labels: list[str] | None = None
    label_answers: list[str] | None = None
    seconds: dict[str, float] | None = None

    @property
    def is_deep(self) -> bool:
        return self.labels is not None

    def held(self, set_index: int) -> tuple[int, ...]:
        mask = from_hex(self.sets[set_index], len(self.pool))
        return tuple(index for index, held in enumerate(mask) if held)

    def reached(self, set_index: int, location: str) -> bool:
        return from_hex(self.answers[set_index], len(self.locations))[self.locations.index(location)]

    def save(self, path: pathlib.Path) -> None:
        partial = path.with_name(path.name + ".part")
        fields = {name: value for name, value in dataclasses.asdict(self).items() if value is not None}
        with gzip.open(partial, "wt", encoding="utf-8") as file:
            json.dump(fields, file, separators=(",", ":"))
        partial.replace(path)

    @classmethod
    def load(cls, path: pathlib.Path) -> Recording:
        with gzip.open(path, "rt", encoding="utf-8") as file:
            return cls(**json.load(file))

    def compare(self, after: Recording) -> Comparison:
        comparison = Comparison(
            seed=self.seed,
            sets_differ=self.pool != after.pool or self.sets != after.sets,
            start_differs=self.start != after.start,
            added=sorted(set(after.events) - set(self.locations)),
            removed=sorted(set(self.events) - set(after.locations)),
            lost=sorted(set(self.locations) - set(after.locations) - set(self.events)),
            new=sorted(set(after.locations) - set(self.locations) - set(after.events)),
        )
        if comparison.sets_differ:
            return comparison
        self._compare_locations(after, comparison)
        if self.is_deep:
            self._compare_labels(after, comparison)
        return comparison

    def _compare_locations(self, after: Recording, comparison: Comparison) -> None:
        place = {name: index for index, name in enumerate(after.locations)}
        shared = [(name, index, place[name]) for index, name in enumerate(self.locations) if name in place]
        for answer_before, answer_after in zip(self.answers, after.answers, strict=True):
            if answer_before == answer_after:
                continue
            reached_before = from_hex(answer_before, len(self.locations))
            reached_after = from_hex(answer_after, len(after.locations))
            for name, index_before, index_after in shared:
                if reached_before[index_before] != reached_after[index_after]:
                    comparison.tally(comparison.different, name, reached_after[index_after])

    def _compare_labels(self, after: Recording, comparison: Comparison) -> None:
        if not after.is_deep:
            comparison.unanswered = list(self.labels)
            return
        unanswered = set()
        for answer_before, answer_after in zip(self.label_answers, after.label_answers, strict=True):
            for label, old, new in zip(self.labels, answer_before, answer_after, strict=True):
                if new == "?":
                    unanswered.add(label)
                elif old != new:
                    comparison.tally(comparison.labels_different, label, new == "1")
        comparison.unanswered = sorted(unanswered)


@dataclass
class Comparison:
    seed: int
    sets_differ: bool
    start_differs: bool
    added: list[str]
    removed: list[str]
    lost: list[str]
    new: list[str]
    different: dict[str, Tally] = field(default_factory=dict)
    labels_different: dict[str, Tally] = field(default_factory=dict)
    unanswered: list[str] = field(default_factory=list)

    @staticmethod
    def tally(tallies: dict[str, Tally], name: str, now_reached: bool) -> None:
        if name not in tallies:
            tallies[name] = Tally()
        tallies[name].count(Flip.towards(now_reached))

    @property
    def failed(self) -> bool:
        return bool(self.sets_differ or self.different or self.lost or self.new
                    or self.labels_different or self.unanswered)


@dataclass
class SetBook:
    sets: list[tuple[int, ...]]
    index_of: dict[tuple[int, ...], int] = field(default_factory=dict)

    def index_for(self, held: tuple[int, ...]) -> int:
        if held not in self.index_of:
            self.index_of[held] = len(self.sets)
            self.sets.append(held)
        return self.index_of[held]


@dataclass
class Asker:
    multiworld: MultiWorld
    player: int
    pool: list[str]
    locations: list[Location]
    labels: list[str] = field(default_factory=list)
    answerers: dict[str, Callable[[CollectionState], bool]] = field(default_factory=dict)

    def __post_init__(self) -> None:
        world = self.multiworld.worlds[self.player]
        self.items = [world.create_item(name) for name in self.pool]
        self.first_copy: dict[str, int] = {}
        for index, name in enumerate(self.pool):
            self.first_copy.setdefault(name, index)

    def state_for(self, held: Iterable[int]) -> CollectionState:
        state = CollectionState(self.multiworld)
        for index in held:
            state.collect(self.items[index], True)
        state.sweep_for_advancements()
        return state

    def reached(self, held: Iterable[int]) -> list[bool]:
        state = self.state_for(held)
        return [location.can_reach(state) for location in self.locations]

    def ask(self, held: Iterable[int]) -> tuple[str, str]:
        state = self.state_for(held)
        locations = to_hex(location.can_reach(state) for location in self.locations)
        labels = "".join(self.label_answer(label, state) for label in self.labels)
        return locations, labels

    def label_answer(self, label: str, state: CollectionState) -> str:
        if label not in self.answerers:
            return "?"
        return "1" if self.answerers[label](state) else "0"

    def lowest_copies(self, held: Iterable[int]) -> tuple[int, ...]:
        counts = collections.Counter(self.pool[index] for index in held)
        return tuple(sorted(self.first_copy[name] + copy for name, count in counts.items() for copy in range(count)))

    def near_misses(self, held: tuple[int, ...]) -> list[tuple[int, ...]]:
        misses: dict[tuple[int, ...], None] = {}
        for dropped in held:
            misses.setdefault(self.lowest_copies(index for index in held if index != dropped), None)
        return list(misses)

    def smallest_sets(self) -> dict[int, tuple[int, ...]]:
        everything = tuple(range(len(self.pool)))
        full = self.reached(everything)
        members = [index for index, reached in enumerate(full) if reached]
        found = self.shrink(everything, members, everything)
        return {member: self.lowest_copies(held) for member, held in found.items()}

    def shrink(self, held: tuple[int, ...], members: list[int], droppable: tuple[int, ...]) -> dict[int, tuple[int, ...]]:
        if not members:
            return {}
        if not droppable:
            return {member: held for member in members}
        dropping = set(droppable)
        fewer = tuple(index for index in held if index not in dropping)
        reached = self.reached(fewer)
        found = {member: fewer for member in members if reached[member]}
        blocked = [member for member in members if not reached[member]]
        if not blocked or len(droppable) == 1:
            found.update((member, held) for member in blocked)
            return found
        middle = len(droppable) // 2
        first, second = droppable[:middle], droppable[middle:]
        regrouped: dict[tuple[int, ...], list[int]] = collections.defaultdict(list)
        for member, kept in self.shrink(held, blocked, first).items():
            regrouped[kept].append(member)
        for kept, group in regrouped.items():
            found.update(self.shrink(kept, group, second))
        return found


@dataclass
class Recorder:
    multiworld: MultiWorld
    player: int = PLAYER

    def __post_init__(self) -> None:
        self.locations = sorted(self.multiworld.get_locations(self.player), key=lambda location: location.name)
        self.own_pool = sorted(item.name for item in self.multiworld.itempool if item.player == self.player)
        self.labelled = self.labelled_rules()

    def labelled_rules(self) -> dict[str, Rule.Resolved]:
        found: dict[str, Rule.Resolved] = {}
        seen: set[int] = set()
        waiting: list[Any] = [spot.access_rule for spot in self.multiworld.get_locations(self.player)]
        waiting += [spot.access_rule for spot in self.multiworld.get_entrances(self.player)]
        while waiting:
            node = waiting.pop()
            if id(node) in seen:
                continue
            seen.add(id(node))
            if isinstance(node, Rule.Resolved):
                label = self.label_of(node)
                if label and label not in found:
                    found[label] = node
                waiting.extend(vars(node).values())
                waiting.extend(self.inner_rules(node))
            elif isinstance(node, (tuple, list, set, frozenset)):
                waiting.extend(node)
            elif isinstance(node, dict):
                waiting.extend(node.values())
            elif dataclasses.is_dataclass(node) and hasattr(node, "leaf"):
                waiting.append(node.leaf)
        return dict(sorted(found.items()))

    @staticmethod
    def label_of(node: Rule.Resolved) -> str | None:
        for name in LABEL_CARRIERS:
            value = getattr(node, name, None)
            if isinstance(value, str) and value:
                return value
        return None

    @staticmethod
    def inner_rules(node: Rule.Resolved) -> Iterator[Any]:
        for name in INNER_RULES:
            value = getattr(node, name, None)
            if value is not None:
                yield value
        possible = getattr(node, "possible", None)
        route_running = getattr(node, "route_running", None)
        if possible is not None and route_running is not None:
            yield from (route_running(index) for index in sorted(possible))

    def answerers_for(self, labels: list[str], keys: dict[str, dict[str, str]]) -> dict[str, Callable[[CollectionState], bool]]:
        answerers = {}
        for label in labels:
            if label in keys:
                (kind, name), = keys[label].items()
                answerer = Kind(kind).answerer(self, name)
            else:
                answerer = Kind.NAMED.answerer(self, label)
            if answerer is not None:
                answerers[label] = answerer
        return answerers

    def blank(self, seed: int, local_start: list[str], pool: list[str]) -> Recording:
        world = self.multiworld.worlds[self.player]
        options = {}
        for name in world.options_dataclass.type_hints:
            value = getattr(world.options, name).value
            if isinstance(value, (set, frozenset)):
                value = sorted(value)
            if isinstance(value, (bool, int, str, list)):
                options[name] = value
        scenarios = [
            scenario.scenario_name
            for campaign in world.pool.campaigns.enabled
            for scenario in world.pool.scenarios.in_campaign(campaign)
        ]
        recording = Recording(
            seed=seed,
            start={
                "precollected": sorted(item.name for item in self.multiworld.precollected_items[self.player]),
                "local_start": sorted(local_start),
            },
            options=options,
            scenarios=scenarios,
            pool=pool,
            locations=[location.name for location in self.locations],
            events=[location.name for location in self.locations if location.address is None],
        )
        if self.own_pool != pool:
            recording.own_pool = self.own_pool
        return recording

    def fill(self, recording: Recording, asker: Asker, sets: list[tuple[int, ...]]) -> Recording:
        recording.sets = [to_hex(index in held for index in range(len(recording.pool))) for held in map(set, sets)]
        answers = [asker.ask(held) for held in sets]
        recording.answers = [locations for locations, _ in answers]
        if recording.labels is not None:
            recording.label_answers = [labels for _, labels in answers]
        return recording

    def record(self, seed: int, local_start: list[str], rounds: int = ROUNDS) -> Recording:
        recording = self.blank(seed, local_start, self.own_pool)
        asker = Asker(self.multiworld, self.player, self.own_pool, self.locations)
        return self.fill(recording, asker, roll_sets(seed, len(self.own_pool), rounds))

    def record_deep(self, seed: int, local_start: list[str], rounds: int = ROUNDS) -> Recording:
        recording = self.blank(seed, local_start, self.own_pool)
        recording.labels = list(self.labelled)
        asker = Asker(self.multiworld, self.player, self.own_pool, self.locations, recording.labels,
                      self.answerers_for(recording.labels, {}))
        book = SetBook(roll_sets(seed, len(self.own_pool), rounds))
        recording.smallest = {}
        recording.near_misses = {}
        for location_index, held in sorted(asker.smallest_sets().items()):
            name = self.locations[location_index].name
            recording.smallest[name] = book.index_for(held)
            recording.near_misses[name] = [book.index_for(fewer) for fewer in asker.near_misses(held)]
        return self.fill(recording, asker, book.sets)

    def answer(self, baseline: Recording, local_start: list[str], keys: dict[str, dict[str, str]]) -> Recording:
        recording = self.blank(baseline.seed, local_start, baseline.pool)
        recording.smallest = baseline.smallest
        recording.near_misses = baseline.near_misses
        recording.labels = baseline.labels
        labels = baseline.labels if baseline.is_deep else []
        asker = Asker(self.multiworld, self.player, baseline.pool, self.locations, labels,
                      self.answerers_for(labels, keys))
        return self.fill(recording, asker, [baseline.held(index) for index in range(len(baseline.sets))])


@dataclass
class RecordingFolder:
    path: pathlib.Path

    @property
    def index(self) -> pathlib.Path:
        return self.path / "index.jsonl"

    def rows(self) -> list[dict[str, Any]]:
        if not self.index.exists():
            return []
        return [json.loads(line) for line in self.index.read_text(encoding="utf-8").splitlines() if line]

    def seeds(self) -> list[int]:
        return sorted({row["seed"] for row in self.rows() if row["ok"]})

    def file_for(self, seed: int) -> pathlib.Path:
        return self.path / f"{seed}.json.gz"

    def load(self, seed: int) -> Recording:
        return Recording.load(self.file_for(seed))

    def replay_rows(self) -> list[dict[str, Any]] | None:
        replay = self.path / "replay.jsonl"
        if not replay.exists():
            return None
        return [json.loads(line) for line in replay.read_text(encoding="utf-8").splitlines() if line]
