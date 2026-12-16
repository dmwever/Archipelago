import asyncio
import os
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import settings

from .. import Age2Settings
from ..client.ApClient import Age2CommandProcessor, Age2Context
from ..client.handlers.InstallHandler import InstallHandler
from ..generation import Identity, SlotData
from ..generation.Hotkeys import HotkeyKey, PavilionButton, PavilionHotkeys
from ..locations.Campaigns import Age2CampaignData

AGEIPELAGO = os.environ.get("AGEIPELAGO_PATH")
XS = Path(AGEIPELAGO or ".", "age 2 files", "resources", "_common", "xs")
SEED = "12345678901234567890"
DEFAULT_LISTING = "mercenary_1 Z, mercenary_2 X, mercenary_3 C, mercenary_4 V, victory Q"
DEFAULT_LETTERS = {button.typed_name: button.default_letter for button in PavilionButton}


class Letters:
    def __init__(self, **letters: object) -> None:
        self.by_name = {**DEFAULT_LETTERS, **letters}

    def saved(self) -> dict[PavilionButton, object]:
        return {button: self.by_name[button.typed_name] for button in PavilionButton}

    def hotkeys(self) -> PavilionHotkeys:
        return PavilionHotkeys({button: HotkeyKey(letter)
                                for button, letter in self.saved().items()})

    def write_to(self, age2_settings: Age2Settings) -> None:
        for button, letter in self.saved().items():
            setattr(age2_settings, button.setting, letter)

    @staticmethod
    def read_from(age2_settings: Age2Settings) -> dict[str, object]:
        return {button.typed_name: getattr(age2_settings, button.setting)
                for button in PavilionButton}


class HotkeyCommandTestBase(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self.host = mock.Mock()
        mock.patch("settings.get_settings", return_value=self.host).start()
        self.addCleanup(mock.patch.stopall)

    def context(self, **letters: str) -> Age2Context:
        ctx = Age2Context(None, None)
        ctx.settings = Age2Settings()
        Letters(**letters).write_to(ctx.settings)
        return ctx

    async def run_command(self, ctx: Age2Context, line: str) -> list[str]:
        with self.assertLogs("Client", "INFO") as logs:
            Age2CommandProcessor(ctx)(line)
            await asyncio.sleep(0)
        return [record.getMessage() for record in logs.records]


class TestListingTheKeys(HotkeyCommandTestBase):
    async def test_no_arguments_lists_the_default_keys(self) -> None:
        lines = await self.run_command(self.context(), "/hotkeys")
        self.assertIn(DEFAULT_LISTING, lines)
        self.host.save.assert_not_called()

    async def test_the_listing_shows_a_changed_key(self) -> None:
        lines = await self.run_command(self.context(mercenary_3="b"), "/hotkeys")
        self.assertIn("mercenary_1 Z, mercenary_2 X, mercenary_3 B, mercenary_4 V, victory Q",
                      lines)


class TestSettingKeys(HotkeyCommandTestBase):
    async def assert_set(self, line: str, **expected: str) -> None:
        ctx = self.context()
        lines = await self.run_command(ctx, line)
        self.assertEqual({**DEFAULT_LETTERS, **expected}, Letters.read_from(ctx.settings))
        self.host.save.assert_called_once()
        self.assertTrue(any("/install" in line for line in lines), lines)

    async def test_one_seat_is_set(self) -> None:
        await self.assert_set("/hotkeys mercenary_2 B", mercenary_2="B")

    async def test_victory_is_set(self) -> None:
        await self.assert_set("/hotkeys victory 7", victory="7")

    async def test_all_four_seats_are_set_in_seat_order(self) -> None:
        await self.assert_set("/hotkeys mercenaries ABDE", mercenary_1="A", mercenary_2="B",
                              mercenary_3="D", mercenary_4="E")

    async def test_keys_are_case_insensitive(self) -> None:
        await self.assert_set("/hotkeys mercenary_4 g", mercenary_4="G")

    async def test_all_four_seats_may_swap_keys_among_themselves(self) -> None:
        await self.assert_set("/hotkeys mercenaries XZVC", mercenary_1="X", mercenary_2="Z",
                              mercenary_3="V", mercenary_4="C")


class TestTheKeysSurviveARestart(HotkeyCommandTestBase):
    async def test_a_set_key_is_written_to_host_yaml(self) -> None:
        mock.patch.object(settings, "skip_autosave", True).start()
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = os.path.join(folder.name, "host.yaml")
        with open(path, "w", encoding="utf-8") as fp:
            fp.write("general_options:\n  output_path: output\n")
        root = settings.Settings(path)
        mock.patch("settings.get_settings", return_value=root).start()
        ctx = self.context()
        ctx.settings = root["age2de_options"]
        await self.run_command(ctx, "/hotkeys mercenary_1 K")
        reloaded = settings.Settings(path)["age2de_options"]
        self.assertEqual("K", reloaded.mercenary_1_hotkey)
        self.assertEqual("X", reloaded.mercenary_2_hotkey)


class TestRefusedKeys(HotkeyCommandTestBase):
    async def assert_refused(self, line: str, reason: str) -> None:
        ctx = self.context()
        lines = await self.run_command(ctx, line)
        self.assertEqual(DEFAULT_LETTERS, Letters.read_from(ctx.settings))
        self.host.save.assert_not_called()
        self.assertTrue(any(reason in line for line in lines), lines)

    async def test_an_unknown_button_is_refused(self) -> None:
        await self.assert_refused("/hotkeys mercenary_5 B", "mercenary_5")

    async def test_too_few_keys_for_the_seats_are_refused(self) -> None:
        await self.assert_refused("/hotkeys mercenaries ZXC", "4 keys")

    async def test_too_many_keys_for_the_seats_are_refused(self) -> None:
        await self.assert_refused("/hotkeys mercenaries ZXCVB", "4 keys")

    async def test_more_than_one_key_for_one_button_is_refused(self) -> None:
        await self.assert_refused("/hotkeys mercenary_1 ZX", "one key")

    async def test_a_disallowed_key_is_refused(self) -> None:
        await self.assert_refused("/hotkeys victory !", "A-Z or 0-9")

    async def test_a_disallowed_key_among_the_seats_is_refused(self) -> None:
        await self.assert_refused("/hotkeys mercenaries ZX?V", "A-Z or 0-9")

    async def test_a_key_another_button_holds_is_refused(self) -> None:
        await self.assert_refused("/hotkeys mercenary_1 X", "X is already mercenary_2's key")

    async def test_a_seat_key_victory_holds_is_refused(self) -> None:
        await self.assert_refused("/hotkeys mercenary_1 q", "Q is already victory's key")

    async def test_the_same_key_twice_among_the_seats_is_refused(self) -> None:
        await self.assert_refused("/hotkeys mercenaries ZZCV", "Z is already mercenary_2's key")

    async def test_the_seats_taking_victorys_key_is_refused(self) -> None:
        await self.assert_refused("/hotkeys mercenaries QXCV", "Q is already victory's key")

    async def test_a_button_without_a_key_is_refused(self) -> None:
        await self.assert_refused("/hotkeys victory", "victory")


class TestInstallTimeFallback(unittest.TestCase):
    def assert_resolves(self, saved: Letters, expected: Letters, warned: list[str]) -> None:
        hotkeys = PavilionHotkeys.from_saved(saved.saved())
        self.assertEqual(expected.hotkeys(), hotkeys)
        self.assertEqual(len(warned), len(hotkeys.fallbacks), hotkeys.fallbacks)
        for name, fallback in zip(warned, hotkeys.fallbacks):
            with self.subTest(name=name):
                self.assertIn(name, fallback)

    def test_valid_keys_are_kept(self) -> None:
        self.assert_resolves(Letters(victory="w"), Letters(victory="W"), [])

    def test_an_invalid_key_falls_back_for_that_button_only(self) -> None:
        mine = dict(mercenary_1="A", mercenary_3="B", mercenary_4="D", victory="E")
        self.assert_resolves(Letters(**mine, mercenary_2="!"), Letters(**mine), ["mercenary_2"])

    def test_a_value_that_is_not_a_string_falls_back(self) -> None:
        self.assert_resolves(Letters(mercenary_4=55), Letters(), ["mercenary_4"])

    def test_the_later_of_a_duplicate_falls_back(self) -> None:
        self.assert_resolves(Letters(mercenary_2="A", victory="A"), Letters(mercenary_2="A"),
                             ["victory"])

    def test_a_fallback_that_lands_on_a_held_key_restores_both_defaults(self) -> None:
        self.assert_resolves(Letters(mercenary_1="X", mercenary_2="?"), Letters(),
                             ["mercenary_2", "mercenary_1"])

    def test_restoring_a_default_that_lands_on_a_held_key_restores_that_one_too(self) -> None:
        self.assert_resolves(Letters(mercenary_1="X", mercenary_2="?", mercenary_3="Z"),
                             Letters(), ["mercenary_2", "mercenary_1", "mercenary_3"])


class TestInstallUsesTheFallback(HotkeyCommandTestBase):
    async def test_install_warns_and_hands_the_fallback_to_the_installer(self) -> None:
        ctx = self.context(mercenary_3="??", victory="w")
        ctx.slot = 1
        ctx.player_names = {1: "Player"}
        status = ctx.game_ctx.client_status
        status.tag = Identity.seed_tag(SEED, 1)
        status.slot_id = 1
        status.user_folder = "C:/Games/AoE2/12345"
        status.player_name = "Player"
        handler = ctx.game_ctx.install_handler
        mock.patch.object(ctx, "seed_is_compatible", return_value=True).start()
        mock.patch.object(ctx.game_ctx.campaign_handler, "included_campaigns",
                          return_value=[Age2CampaignData.ATTILA]).start()
        mock.patch.object(handler, "install", return_value=[]).start()
        with self.assertLogs("Client", "INFO") as logs:
            Age2CommandProcessor(ctx)("/install")
            for _ in range(500):
                if not handler.installing:
                    break
                await asyncio.sleep(0.01)
        lines = [record.getMessage() for record in logs.records]
        self.assertFalse(handler.installing)
        self.assertTrue(any("mercenary_3" in line for line in lines), lines)
        self.assertEqual(Letters(victory="W").hotkeys(), handler.hotkeys)


class TestTheClientWarnsOnLoad(HotkeyCommandTestBase):
    async def test_a_bad_saved_key_is_reported_when_the_client_starts(self) -> None:
        ctx = self.context(mercenary_1="X", mercenary_2="?")
        with self.assertLogs("Client", "WARNING") as logs:
            ctx.hotkeys_with_warnings()
        lines = [record.getMessage() for record in logs.records]
        self.assertTrue(any("mercenary_1" in line for line in lines), lines)
        self.assertTrue(any("mercenary_2" in line for line in lines), lines)

    async def test_good_saved_keys_are_quiet(self) -> None:
        ctx = self.context()
        with self.assertNoLogs("Client", "WARNING"):
            ctx.hotkeys_with_warnings()


class TestTheSlotDataConstants(unittest.TestCase):
    def test_the_defaults_render_the_default_string_ids(self) -> None:
        rendered = SlotData.render()
        for line in ("extern const int AP_SEAT_1_HOTKEY = 4174;",
                     "extern const int AP_SEAT_2_HOTKEY = 1002;",
                     "extern const int AP_SEAT_3_HOTKEY = 1201;",
                     "extern const int AP_SEAT_4_HOTKEY = 1150;",
                     "extern const int AP_VICTORY_HOTKEY = 4169;"):
            with self.subTest(line=line):
                self.assertIn(line, rendered)

    def test_a_seedless_slot_renders_the_default_keys(self) -> None:
        rendered = SlotData.render(SlotData.slot_fields(3, Identity.seed_tag(SEED, 3)))
        self.assertIn("extern const int AP_SEAT_1_HOTKEY = 4174;", rendered)
        self.assertIn("extern const int AP_VICTORY_HOTKEY = 4169;", rendered)

    def test_the_setting_renders_its_string_ids(self) -> None:
        keys = Letters(mercenary_1="A", mercenary_2="0", mercenary_3="9", mercenary_4="M",
                       victory="W").hotkeys()
        rendered = SlotData.render(SlotData.slot_fields(3, Identity.seed_tag(SEED, 3),
                                                        hotkeys=keys))
        for line in ("extern const int AP_SEAT_1_HOTKEY = 1001;",
                     "extern const int AP_SEAT_2_HOTKEY = 99;",
                     "extern const int AP_SEAT_3_HOTKEY = 9783;",
                     "extern const int AP_SEAT_4_HOTKEY = 1006;",
                     "extern const int AP_VICTORY_HOTKEY = 1008;"):
            with self.subTest(line=line):
                self.assertIn(line, rendered)

    def test_install_writes_the_setting_into_slot_data(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        handler = InstallHandler()
        handler.set_user_folder(folder.name)
        handler.xs_dir().mkdir(parents=True)
        handler.setup([], 3, Identity.seed_tag(SEED, 3), "Dave",
                      hotkeys=Letters(victory="P").hotkeys())
        written = handler._write_slot_data().read_text(encoding="utf-8")
        self.assertIn("extern const int AP_VICTORY_HOTKEY = 1210;", written)
        self.assertIn("extern const int AP_SEAT_1_HOTKEY = 4174;", written)

    def test_every_allowed_key_maps_to_a_string_id(self) -> None:
        allowed = [chr(c) for c in range(ord("A"), ord("Z") + 1)] + [str(d) for d in range(10)]
        self.assertEqual(sorted(allowed), sorted(key.letter for key in HotkeyKey))
        self.assertEqual(len(allowed), len({key.string_id for key in HotkeyKey}))


@unittest.skipUnless(AGEIPELAGO, "AGEIPELAGO_PATH is not set")
class TestTheGameAppliesThem(unittest.TestCase):
    def source(self, name: str) -> str:
        return (XS / name).read_text(encoding="utf-8")

    def function(self, file: str, name: str) -> str:
        match = re.search(rf"^\w+ {name}\(.*?^}}", self.source(file), re.M | re.S)
        self.assertIsNotNone(match, name)
        return match.group(0)

    def test_the_shipped_slot_data_declares_every_rendered_constant(self) -> None:
        shipped = set(re.findall(r"extern const int (\w+) =", self.source("SlotData.xs")))
        self.assertLessEqual(set(SlotData.DEFAULTS), shipped)

    def test_seat_hardening_applies_the_seat_hotkey(self) -> None:
        body = self.function("MercenarySeats.xs", "HardenSeat")
        self.assertIn("cAttrSetHotkey", body)
        self.assertIn("SeatHotkey(seat)", body)

    def test_each_seat_picks_its_own_constant(self) -> None:
        body = self.function("MercenarySeats.xs", "SeatHotkey")
        for seat in range(1, 5):
            with self.subTest(seat=seat):
                self.assertIn(f"AP_SEAT_{seat}_HOTKEY", body)

    def test_victory_setup_applies_the_victory_hotkey(self) -> None:
        body = self.function("APavilion.xs", "SetupVictory")
        self.assertIn("cAttrSetHotkey", body)
        self.assertIn("AP_VICTORY_HOTKEY", body)


if __name__ == "__main__":
    unittest.main()
