from __future__ import annotations

from dataclasses import dataclass

import settings

from .. import Age2Settings
from ..generation.Hotkeys import HotkeyError, HotkeyKey, PavilionButton, PavilionHotkeys


@dataclass(frozen=True)
class HotkeyCommand:
    request: dict[PavilionButton, HotkeyKey]

    ALL_SEATS = "mercenaries"

    @classmethod
    def parse(cls, button: str, keys: str) -> HotkeyCommand:
        button = button.strip().lower()
        keys = keys.strip()
        if button == cls.ALL_SEATS:
            return cls.all_seats(keys)
        try:
            target = PavilionButton(button)
        except ValueError:
            names = ", ".join(choice.typed_name for choice in PavilionButton)
            raise HotkeyError(f"There is no {button} button. Use one of {names} "
                              f"or {cls.ALL_SEATS}.") from None
        if not keys:
            raise HotkeyError(f"Give {target.typed_name} a key, like "
                              f"/hotkeys {target.typed_name} {target.default_letter}.")
        return cls({target: HotkeyKey.parse(keys, target)})

    @classmethod
    def all_seats(cls, keys: str) -> HotkeyCommand:
        seats = PavilionButton.seats()
        if len(keys) != len(seats):
            example = "".join(seat.default_letter for seat in seats)
            raise HotkeyError(f"{cls.ALL_SEATS} takes {len(seats)} keys, one per Seat in order, "
                              f"like {example}.")
        return cls({seat: HotkeyKey.parse(key, seat) for seat, key in zip(seats, keys)})

    def describe(self) -> str:
        return ", ".join(button.labelled(key) for button, key in self.request.items())


class HotkeySettings:
    APPLY_HINT = "Run /install to apply it in the game."

    def __init__(self, age2_settings: Age2Settings) -> None:
        self.age2_settings = age2_settings

    def hotkeys(self) -> PavilionHotkeys:
        saved = {button: getattr(self.age2_settings, button.setting)
                 for button in PavilionButton}
        return PavilionHotkeys.from_saved(saved)

    def apply(self, command: HotkeyCommand) -> str:
        self.hotkeys().with_change(command.request)
        for button, key in command.request.items():
            setattr(self.age2_settings, button.setting, Age2Settings.PavilionHotkey(key.letter))
        settings.get_settings().save()
        return f"Hotkeys set: {command.describe()}. {self.APPLY_HINT}"
