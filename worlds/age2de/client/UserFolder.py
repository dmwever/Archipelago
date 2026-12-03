import os

from .. import AGE2_DE, Age2Settings

PROFILE_SUBFOLDER = "profile"
PICK_THE_RIGHT_FOLDER = ("Pick the folder that contains profile, usually "
                         "C:\\Users\\<you>\\Games\\Age of Empires 2 DE\\<numbers>")
NOT_SET_MESSAGE = ("No Age2 user folder is set yet. Run /set_user_folder to choose it; "
                   "the client starts talking to the game once it is set.")


def saved_user_folder(settings: Age2Settings) -> Age2Settings.UserDirectory:
    return object.__getattribute__(settings, "user_folder")


def folder_problem(path: str) -> str | None:
    if not os.path.isabs(path):
        return "is not an absolute path"
    if not os.path.isdir(path):
        return "does not exist"
    if not os.path.isdir(os.path.join(path, PROFILE_SUBFOLDER)):
        return f"has no profile folder inside it. {PICK_THE_RIGHT_FOLDER}"
    return None


def valid_user_folder(settings: Age2Settings) -> str:
    resolved = saved_user_folder(settings).resolve()
    if folder_problem(resolved) is not None:
        return ''
    return resolved


def missing_folder_message(settings: Age2Settings) -> str:
    saved = saved_user_folder(settings)
    if saved == AGE2_DE:
        return NOT_SET_MESSAGE
    resolved = saved.resolve()
    problem = folder_problem(resolved)
    if problem is None:
        return ''
    return (f"Your saved Age2 user folder {resolved} {problem}. Run /set_user_folder to choose it "
            "again; the client starts talking to the game once it is set.")


def save_user_folder(settings: Age2Settings, path: str) -> None:
    settings.user_folder = Age2Settings.UserDirectory(path)
    settings._changed = True
