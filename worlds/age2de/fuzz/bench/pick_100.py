import argparse
import collections
import pathlib
import random
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[4]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import reach  # noqa: E402

MOST_VALUES_OF_A_CHOICE = 10

parser = argparse.ArgumentParser()
parser.add_argument("recording")
parser.add_argument("out")
parser.add_argument("--size", type=int, default=100)
arguments = parser.parse_args()
recording = reach.RecordingFolder(pathlib.Path(arguments.recording))

seeds = recording.seeds()
shapes = {}
for seed in seeds:
    generation = recording.load(seed)
    shapes[seed] = (generation.options, generation.scenarios)

values_seen: dict[str, set] = collections.defaultdict(set)
for options, _ in shapes.values():
    for name, value in options.items():
        values_seen[name].update(value if isinstance(value, list) else [value])
ranges = {name for name, values in values_seen.items() if len(values) > MOST_VALUES_OF_A_CHOICE}


def features(seed: int) -> set[tuple]:
    options, scenarios = shapes[seed]
    found = {("scenario", scenario) for scenario in scenarios}
    for name, value in options.items():
        if name in ranges:
            continue
        if isinstance(value, list):
            found |= {("option", name, member) for member in value}
            if not value:
                found.add(("option", name, "empty"))
        else:
            found.add(("option", name, value))
    return found


covering = {seed: features(seed) for seed in seeds}
uncovered = set().union(*covering.values())
chosen = []
while uncovered and len(chosen) < arguments.size:
    best = max(seeds, key=lambda seed: (len(covering[seed] & uncovered), -seed))
    chosen.append(best)
    uncovered -= covering[best]
if uncovered:
    raise SystemExit(f"{arguments.size} generations cannot cover {sorted(uncovered)}")
covered_by = len(chosen)
rest = [seed for seed in seeds if seed not in chosen]
chosen += random.Random(0).sample(rest, arguments.size - len(chosen))
pathlib.Path(arguments.out).write_text("".join(f"{seed}\n" for seed in sorted(chosen)), encoding="utf-8")
print(f"{len(chosen)} chosen, {covered_by} of them by the cover; ranges left out: {sorted(ranges)}")
