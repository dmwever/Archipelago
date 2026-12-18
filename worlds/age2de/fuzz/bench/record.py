import argparse
import json
import multiprocessing
import os
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[4]))

import reach  # noqa: E402
import reach_one  # noqa: E402

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("checkout")
    parser.add_argument("yamls")
    parser.add_argument("out")
    parser.add_argument("jobs", type=int, nargs="?", default=6)
    parser.add_argument("--deep-list")
    parser.add_argument("--sets-from")
    parser.add_argument("--keys", default=str(reach_one.BENCH / "reach_keys.json"))
    arguments = parser.parse_args()

    checkout, yamls, out = (pathlib.Path(arg).resolve() for arg in (arguments.checkout, arguments.yamls, arguments.out))
    out.mkdir(parents=True, exist_ok=True)
    folder = reach.RecordingFolder(out)
    baseline = reach.RecordingFolder(pathlib.Path(arguments.sets_from).resolve()) if arguments.sets_from else None
    keys = str(pathlib.Path(arguments.keys).resolve())
    deep = set()
    if arguments.deep_list:
        deep = {int(line) for line in pathlib.Path(arguments.deep_list).read_text(encoding="utf-8").split()}

    done = {
        row["seed"] for row in folder.rows()
        if row["ok"] and (baseline is not None or row["deep"] or row["seed"] not in deep)
    }
    seeds = sorted((int(path.name) for path in yamls.iterdir() if path.is_dir() and int(path.name) not in done),
                   key=lambda seed: (seed not in deep, seed))
    print(f"{len(done)} already done, {len(seeds)} to run", flush=True)

    os.environ["PYTHONHASHSEED"] = "0"
    jobs = [
        (str(yamls / str(seed)), seed, str(folder.file_for(seed)), baseline is None and seed in deep,
         str(baseline.file_for(seed)) if baseline is not None else None, keys)
        for seed in seeds
    ]
    context = multiprocessing.get_context("spawn")
    with open(folder.index, "a", encoding="utf-8") as file, context.Pool(
            arguments.jobs, initializer=reach_one.start_worker, initargs=(str(checkout),),
            maxtasksperchild=50) as pool:
        for number, row in enumerate(pool.imap_unordered(reach_one.record_job, jobs), 1):
            file.write(json.dumps(row) + "\n")
            file.flush()
            if not row["ok"]:
                print(f"FAIL {row['seed']}: {row['error']}", flush=True)
            if number % 100 == 0:
                print(f"{len(done) + number}/{len(done) + len(seeds)}", flush=True)
