import logging

logger = logging.getLogger("Client")


class FolderHandler:
    _user_folder: str = ''
    _reported_write_failure: bool = False
    
    def __init__(self):
        pass
    
    def set_user_folder(self, user_folder: str):
        self._user_folder = user_folder
        self._reported_write_failure = False

    def report_write_failure(self, file_name: str, ex: Exception) -> None:
        if self._reported_write_failure:
            return
        self._reported_write_failure = True
        logger.warning("Could not write %s into the Age2 profile folder %s: %s",
                       file_name, self._user_folder, ex)
