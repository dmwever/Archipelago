import logging
import os

client_logger = logging.getLogger("Client")
file_logger = logging.getLogger("Age2Files")

_reported_missing_folders: set[str] = set()


class FolderHandler:
    _user_folder: str = ''

    def __init__(self):
        pass

    def set_user_folder(self, user_folder: str):
        self._user_folder = user_folder
        _reported_missing_folders.discard(user_folder)

    def report_write_failure(self, file_name: str, ex: Exception) -> None:
        if os.path.isdir(self._user_folder):
            file_logger.info("Could not write %s into %s: %s", file_name, self._user_folder, ex)
            return
        if self._user_folder in _reported_missing_folders:
            return
        _reported_missing_folders.add(self._user_folder)
        client_logger.warning("The Age2 profile folder %s is gone, so the client cannot talk to the "
                              "game. Run /set_user_folder to choose your user folder again.",
                              self._user_folder)
