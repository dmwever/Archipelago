import os

import settings

from .. import AGE2_DE, Age2Settings

PROFILE_SUBFOLDER = "profile"
PICK_THE_RIGHT_FOLDER = ("Pick the folder that contains profile, usually "
                         "C:\\Users\\<you>\\Games\\Age of Empires 2 DE\\<numbers>")
STARTS_ONCE_SET = "the client starts talking to the game once it is set."
NOT_SET_MESSAGE = ("No Age2 user folder is set yet. Run /set_user_folder to choose it; "
                   + STARTS_ONCE_SET)


def never_set(age2_settings: Age2Settings) -> bool:
    return age2_settings.user_folder == Age2Settings.UserDirectory(AGE2_DE).resolve()


def folder_problem(path: str) -> str | None:
    if not os.path.isabs(path):
        return "is not an absolute path"
    if not os.path.isdir(path):
        return "does not exist"
    if not os.path.isdir(os.path.join(path, PROFILE_SUBFOLDER)):
        return f"has no profile folder inside it. {PICK_THE_RIGHT_FOLDER}"
    return None


def missing_folder_message(age2_settings: Age2Settings) -> str | None:
    if never_set(age2_settings):
        return NOT_SET_MESSAGE
    saved = age2_settings.user_folder
    problem = folder_problem(saved)
    if problem is None:
        return None
    return (f"Your saved Age2 user folder {saved} {problem}. Run /set_user_folder to choose it "
            f"again; {STARTS_ONCE_SET}")


def valid_user_folder(age2_settings: Age2Settings) -> str | None:
    if missing_folder_message(age2_settings) is not None:
        return None
    return age2_settings.user_folder


def save_user_folder(age2_settings: Age2Settings, path: str) -> None:
    age2_settings.user_folder = Age2Settings.UserDirectory(path)
    settings.get_settings().save()
