from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Mapping


class HotkeyError(Exception):
    pass


class PavilionButton(Enum):
    def __new__(cls, typed_name: str, default_letter: str, constant: str) -> PavilionButton:
        obj = object.__new__(cls)
        obj._value_ = typed_name
        obj.typed_name = typed_name
        obj.default_letter = default_letter
        obj.constant = constant
        return obj

    MERCENARY_1 = "mercenary_1", "Z", "AP_SEAT_1_HOTKEY"
    MERCENARY_2 = "mercenary_2", "X", "AP_SEAT_2_HOTKEY"
    MERCENARY_3 = "mercenary_3", "C", "AP_SEAT_3_HOTKEY"
    MERCENARY_4 = "mercenary_4", "V", "AP_SEAT_4_HOTKEY"
    VICTORY     = "victory",     "Q", "AP_VICTORY_HOTKEY"

    @property
    def setting(self) -> str:
        return f"{self.typed_name}_hotkey"

    @property
    def default_key(self) -> HotkeyKey:
        return HotkeyKey(self.default_letter)

    def labelled(self, key: HotkeyKey) -> str:
        return f"{self.typed_name} {key.letter}"

    @classmethod
    def seats(cls) -> tuple[PavilionButton, ...]:
        return (cls.MERCENARY_1, cls.MERCENARY_2, cls.MERCENARY_3, cls.MERCENARY_4)


class HotkeyKey(Enum):
    def __new__(cls, letter: str, string_id: int) -> HotkeyKey:
        obj = object.__new__(cls)
        obj._value_ = letter
        obj.letter = letter
        obj.string_id = string_id
        return obj

    A        = "A",  1001
    B        = "B",  1005
    C        = "C",  1201
    D        = "D",  1151
    E        = "E",  1007
    F        = "F",  4137
    G        = "G",  2012
    H        = "H",  2407
    I        = "I",  1212
    J        = "J",  1222
    K        = "K",  4141
    L        = "L",  1101
    M        = "M",  1006
    N        = "N",  3001
    O        = "O",   214
    P        = "P",  1210
    Q        = "Q",  4169
    R        = "R",  1200
    S        = "S",  1102
    T        = "T",  2016
    U        = "U",  1205
    V        = "V",  1150
    W        = "W",  1008
    X        = "X",  1002
    Y        = "Y",  2008
    Z        = "Z",  4174
    DIGIT_0  = "0",    99
    DIGIT_1  = "1",    98
    DIGIT_2  = "2", 10360
    DIGIT_3  = "3",  9786
    DIGIT_4  = "4", 10362
    DIGIT_5  = "5",  9785
    DIGIT_6  = "6",   213
    DIGIT_7  = "7",  8828
    DIGIT_8  = "8",  9448
    DIGIT_9  = "9",  9783

    @classmethod
    def parse(cls, raw: object, button: PavilionButton) -> HotkeyKey:
        if not isinstance(raw, str) or len(raw.strip()) != 1:
            raise HotkeyError(f"{raw!r} can't be used: {button.typed_name} takes one key.")
        try:
            return cls(raw.strip().upper())
        except ValueError:
            raise HotkeyError(f"{raw!r} can't be used: "
                              f"{button.typed_name} must be A-Z or 0-9.") from None


@dataclass(frozen=True)
class PavilionHotkeys:
    keys: Mapping[PavilionButton, HotkeyKey]
    fallbacks: tuple[str, ...] = field(default=(), compare=False)

    @classmethod
    def defaults(cls) -> PavilionHotkeys:
        return cls({button: button.default_key for button in PavilionButton})

    @classmethod
    def from_saved(cls, saved: Mapping[PavilionButton, object]) -> PavilionHotkeys:
        keys: dict[PavilionButton, HotkeyKey] = {}
        fallbacks: list[str] = []
        for button in PavilionButton:
            try:
                key = HotkeyKey.parse(saved[button], button)
            except HotkeyError as problem:
                fallbacks.append(f"{problem} {button.typed_name} uses its default "
                                 f"{button.default_letter}.")
                key = button.default_key
            else:
                earlier = PavilionHotkeys(keys).holder(key)
                if earlier is not None:
                    fallbacks.append(f"{button.typed_name} repeats {earlier.typed_name}'s key "
                                     f"{key.letter}, so it uses its default "
                                     f"{button.default_letter}.")
                    key = button.default_key
            keys[button] = key
        fallbacks.extend(cls._restore_clashing_defaults(keys))
        return cls(keys, tuple(fallbacks))

    @staticmethod
    def _restore_clashing_defaults(keys: dict[PavilionButton, HotkeyKey]) -> list[str]:
        restored: list[str] = []
        while True:
            clash = PavilionHotkeys(keys).first_clash()
            if not clash:
                return restored
            for button in clash:
                if keys[button] != button.default_key:
                    keys[button] = button.default_key
                    restored.append(f"{button.typed_name} shared a key with a button that fell "
                                    f"back to its default, so it is back on its own default "
                                    f"{button.default_letter}.")

    def __getitem__(self, button: PavilionButton) -> HotkeyKey:
        return self.keys[button]

    def holder(self, key: HotkeyKey, skip: PavilionButton | None = None) -> PavilionButton | None:
        for button, held in self.keys.items():
            if button != skip and held == key:
                return button
        return None

    def first_clash(self) -> list[PavilionButton]:
        for key in self.keys.values():
            holders = [button for button, held in self.keys.items() if held == key]
            if len(holders) > 1:
                return holders
        return []

    def with_change(self, request: Mapping[PavilionButton, HotkeyKey]) -> PavilionHotkeys:
        proposed = PavilionHotkeys({**self.keys, **request})
        for button, key in request.items():
            held = proposed.holder(key, skip=button)
            if held is not None:
                raise HotkeyError(f"{key.letter} is already {held.typed_name}'s key.")
        return proposed

    def listing(self) -> str:
        return ", ".join(button.labelled(self.keys[button]) for button in PavilionButton)

    def slot_fields(self) -> dict[str, int]:
        return {button.constant: self.keys[button].string_id for button in PavilionButton}
