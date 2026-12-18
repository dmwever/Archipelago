import argparse
import contextlib
import json
import logging
import os
import pathlib
import sys
import tempfile
import time
import traceback

BENCH = pathlib.Path(__file__).resolve().parent


class BeforeFill(Exception):
    pass


def start_worker(checkout: str) -> None:
    os.chdir(checkout)
    sys.path[:0] = [checkout, str(BENCH)]
    sys.argv = [sys.argv[0]]
    import Main  # noqa: F401


def world_before_fill(yaml_dir: str, seed: int):
    import Main
    import settings
    from BaseClasses import PlandoOptions
    from Generate import main as generate_main
    from worlds import AutoWorld

    caught = {}
    call_all = AutoWorld.call_all

    def stop_before_fill(multiworld, name, *args):
        if name == "pre_fill":
            caught["multiworld"] = multiworld
            raise BeforeFill
        return call_all(multiworld, name, *args)

    AutoWorld.call_all = stop_before_fill
    try:
        with tempfile.TemporaryDirectory() as out, contextlib.suppress(BeforeFill):
            args = argparse.Namespace(
                weights_file_path=settings.get_settings().generator.weights_file_path,
                sameoptions=False, player_files_path=yaml_dir, seed=seed, multi=1, spoiler=0,
                outputpath=out, race=False, meta_file_path="meta-doesnt-exist.yaml", log_level="error",
                yaml_output=0,
                plando=PlandoOptions.items | PlandoOptions.connections | PlandoOptions.texts
                | PlandoOptions.bosses,
                skip_prog_balancing=True, skip_output=True, csv_output=False, log_time=False,
                spoiler_only=False)
            erargs, used_seed = generate_main(args)
            Main.main(erargs, used_seed)
    finally:
        AutoWorld.call_all = call_all
        for handler in logging.getLogger().handlers[:]:
            logging.getLogger().removeHandler(handler)
            handler.close()
    return caught["multiworld"]


def local_start(multiworld, player: int) -> list[str]:
    from worlds.age2de.generation import LocalStart
    win_set, base_set = LocalStart.local_start_sets(multiworld.worlds[player])
    return win_set + base_set


def record_seed(yaml_dir: str, seed: int, out: str, deep: bool = False, sets_from: str | None = None,
                keys: str | None = None, rounds: int = 300) -> dict:
    import reach

    started = time.perf_counter()
    try:
        multiworld = world_before_fill(yaml_dir, seed)
        built = time.perf_counter() - started
        recorder = reach.Recorder(multiworld)
        starting = local_start(multiworld, recorder.player)
        if sets_from is not None:
            key_map = json.loads(pathlib.Path(keys).read_text(encoding="utf-8")) if keys is not None else {}
            recording = recorder.answer(reach.Recording.load(pathlib.Path(sets_from)), starting, key_map)
        elif deep:
            recording = recorder.record_deep(seed, starting, rounds)
        else:
            recording = recorder.record(seed, starting, rounds)
    except Exception as error:
        return {"seed": seed, "ok": False, "error": "".join(traceback.format_exception_only(error)).strip()[:300]}
    recording.seconds = {"build": round(built, 2), "total": round(time.perf_counter() - started, 2)}
    recording.save(pathlib.Path(out))
    return {"seed": seed, "ok": True, "deep": recording.is_deep, "seconds": recording.seconds,
            "sets": len(recording.sets), "locations": len(recording.locations)}


def record_job(job: tuple) -> dict:
    return record_seed(*job)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("yaml_dir")
    parser.add_argument("seed", type=int)
    parser.add_argument("out")
    parser.add_argument("--deep", action="store_true")
    parser.add_argument("--sets-from")
    parser.add_argument("--keys")
    parser.add_argument("--rounds", type=int, default=300)
    arguments = parser.parse_args()
    yaml_dir, out = str(pathlib.Path(arguments.yaml_dir).resolve()), str(pathlib.Path(arguments.out).resolve())
    start_worker(os.getcwd())
    print("ROW " + json.dumps(record_seed(yaml_dir, arguments.seed, out, arguments.deep, arguments.sets_from,
                                          arguments.keys, arguments.rounds)), flush=True)
