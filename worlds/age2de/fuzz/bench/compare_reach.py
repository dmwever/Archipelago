import argparse
import collections
import dataclasses
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[4]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import reach  # noqa: E402

LISTED = ("added", "removed", "lost", "new", "unanswered")

parser = argparse.ArgumentParser()
parser.add_argument("before")
parser.add_argument("after")
parser.add_argument("--no-fill", action="store_true")
parser.add_argument("--report")
arguments = parser.parse_args()
before = reach.RecordingFolder(pathlib.Path(arguments.before))
after = reach.RecordingFolder(pathlib.Path(arguments.after))

seeds = before.seeds()
recorded_after = set(after.seeds())
missing = [seed for seed in seeds if seed not in recorded_after]
comparisons = [before.load(seed).compare(after.load(seed)) for seed in seeds if seed in recorded_after]

different: dict[str, reach.Tally] = collections.defaultdict(reach.Tally)
labels_different: dict[str, reach.Tally] = collections.defaultdict(reach.Tally)
listed = {kind: collections.Counter() for kind in LISTED}
for comparison in comparisons:
    for name, tally in comparison.different.items():
        different[name] += tally
    for label, tally in comparison.labels_different.items():
        labels_different[label] += tally
    for kind, counter in listed.items():
        counter.update(getattr(comparison, kind))

fill_failures: list[int] = []
fill_missing = False
spheres_moved = 0
if not arguments.no_fill:
    rows_after = after.replay_rows()
    rows_before = before.replay_rows()
    if rows_after is None:
        fill_missing = True
    else:
        fill_failures = sorted(row["seed"] for row in rows_after if not row["ok"])
        replayed = {row["seed"]: row for row in rows_after}
        fill_missing = any(seed not in replayed for seed in seeds)
        if rows_before is not None:
            spheres_moved = sum(
                1 for row in rows_before
                if row["ok"] and row["seed"] in replayed and replayed[row["seed"]]["ok"]
                and row["spheres"] != replayed[row["seed"]]["spheres"]
            )

failing = [comparison.seed for comparison in comparisons if comparison.failed]
sets_differ = [comparison.seed for comparison in comparisons if comparison.sets_differ]
start_differs = [comparison.seed for comparison in comparisons if comparison.start_differs]
passed = not (failing or missing or fill_failures or fill_missing)


def print_tallies(title: str, tallies: dict[str, reach.Tally]) -> None:
    print(f"{title}: {len(tallies)}")
    for name, tally in sorted(tallies.items(), key=lambda pair: -pair[1].generations):
        print(f"  {name}: opened {tally.opened}, closed {tally.closed}, in {tally.generations} generations")


print(f"{len(comparisons)} generations compared, {len(missing)} not recorded after")
print_tallies("locations answered differently", different)
print_tallies("labels answered differently", labels_different)
for kind, counter in listed.items():
    print(f"{kind}: {len(counter)}")
    for name, count in sorted(counter.items()):
        print(f"  {name} (in {count} generations)")
print(f"item sets differ: {sets_differ}")
print(f"start differs (Local Start finding, not a failure): {len(start_differs)} {start_differs[:50]}")
if arguments.no_fill:
    print("fill: not checked (--no-fill)")
else:
    print(f"fill failures: {fill_failures}" + (" (replay.jsonl missing or incomplete)" if fill_missing else ""))
    print(f"sphere count moved (not a failure): {spheres_moved} generations")
print("PASS" if passed else "FAIL")
if arguments.report:
    pathlib.Path(arguments.report).write_text(json.dumps({
        "passed": passed, "missing": missing, "fill_failures": fill_failures, "fill_missing": fill_missing,
        "start_differs": start_differs, "generations": [dataclasses.asdict(comparison) for comparison in comparisons],
    }, indent=1), encoding="utf-8")
sys.exit(0 if passed else 1)
