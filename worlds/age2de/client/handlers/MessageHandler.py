
import os
from queue import Queue
import queue

from .FolderHandler import FolderHandler

from ...campaign import XsdatFile

Age2Message = tuple[int, str]

class MessageHandler(FolderHandler):
    _new_message_id: int
    _game_message_id: int | None   # The id the game last showed; None until its first packet.
    _unsent_message_queue: Queue[Age2Message]
    _sending_messages: list[Age2Message]
    
    def __init__(self):
        self._new_message_id = 0
        self._game_message_id = None
        self._unsent_message_queue = Queue()
        self._sending_messages = []
        super().__init__()
    
    def add_message(self, msg: str):
        new_msg: Age2Message = (self._new_message_id, msg)
        self._unsent_message_queue.put(new_msg)
        self._new_message_id += 1
    
    def try_write_to_folder(self):
        if self._game_message_id is None:   # Ids can't be trusted until the game reports its own.
            return
        if self.is_message_sending():   #Prevents overwrite
            return
        self.__dequeue_to_sending_messages()
        num_to_send = len(self._sending_messages)
        if num_to_send > 0:
            try:
                with open(self._user_folder + "messages.xsdat", "wb") as fp:
                    XsdatFile.write_int(fp, num_to_send)
                    for msg in self._sending_messages:
                        safe_string = _parse_evil_characters(msg[1])
                        XsdatFile.write_int(fp, msg[0])
                        XsdatFile.write_string(fp, safe_string)
            except Exception as ex:
                self.report_write_failure("messages.xsdat", ex)
    
    def try_flush_from_folder(self):
        try:
            if os.path.exists(self._user_folder + "messages.xsdat"):
                os.remove(self._user_folder + "messages.xsdat")
        except Exception as ex:
            print(ex)
        self._game_message_id = None
        self.__requeue(self._sending_messages + list(self._drain_queue()))
        self._sending_messages.clear()
    
    def is_message_waiting(self) -> bool:
        return not self._unsent_message_queue.empty()
    
    def is_message_sending(self) -> bool:
        return  os.path.exists(self._user_folder + "messages.xsdat") and len(self._sending_messages) > 0
    
    def confirm_messages_recieved(self, packet_message_id: int) -> None:
        self._game_message_id = packet_message_id
        if self._sending_messages and self._sending_messages[-1][0] == packet_message_id:
            self._sending_messages.clear()
        self.__renumber_messages(packet_message_id)
    
    def __renumber_messages(self, game_message_id: int) -> None:
        sending_count = len(self._sending_messages)
        pending = self._sending_messages + list(self._drain_queue())
        next_id = game_message_id + 1
        renumbered: list[Age2Message] = []
        for old_id, text in pending:
            new_id = max(old_id, next_id)
            renumbered.append((new_id, text))
            next_id = new_id + 1
        self._new_message_id = max(self._new_message_id, next_id)
        
        if renumbered[:sending_count] != self._sending_messages:
            self._sending_messages.clear()   # Rewrite the whole batch under its new ids.
            self.__requeue(renumbered)
        else:
            self.__requeue(renumbered[sending_count:])
    
    def __requeue(self, messages: list[Age2Message]) -> None:
        for msg in messages:
            self._unsent_message_queue.put(msg)
    
    def __dequeue_to_sending_messages(self):
        for msg in self._drain_queue():
            self._sending_messages.append(msg)

    def _drain_queue(self):
        while True:
            try:
                yield self._unsent_message_queue.get_nowait()
            except queue.Empty:  # On Python 2, use Queue.Empty
                break

def _parse_evil_characters(msg: str):
    msg = msg.replace("%", " percent")
    msg = msg.replace("è", "e")
    return msg