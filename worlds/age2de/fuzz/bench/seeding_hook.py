import glob
import os
import random
import shutil

from fuzz import OUT_DIR, BaseHook, GenOutcome


class Rolled(Exception):
    pass


class Hook(BaseHook):
    def setup_main(self, args):
        random.seed(0)

    def before_generate(self, args):
        yaml, = glob.glob(os.path.join(args.player_files_path, "*.yaml"))
        run = int(os.path.basename(yaml).split("-")[0])
        kept = os.path.join(OUT_DIR, "yamls", str(run + 1))
        os.makedirs(kept, exist_ok=True)
        shutil.copy(yaml, kept)
        raise Rolled

    def reclassify_outcome(self, outcome, raised):
        if isinstance(raised, Rolled):
            return GenOutcome.Success, None
        return outcome, raised
