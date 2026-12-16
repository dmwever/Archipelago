import asyncio
import builtins
import os
import shutil
import tempfile
import threading
import unittest
from unittest import mock

import settings
from NetUtils import NetworkItem

from .. import Age2Settings
from ..client.ApClient import Age2CommandProcessor, Age2Context
from ..client.GameClient import AGE2_USER_PROFILE
from ..client.handlers.BuildingHandler import BuildingHandler
from ..client.handlers.TechHandler import TechHandler
from ..items.Items import ID_TO_ITEM
from ..locations.Buildings import Age2BuildingData
from ..locations.Techs import Age2TechData

TAG_SEED = "12345678901234567890"


class WriteRecorder:
    def __init__(self) -> None:
        self.paths: list[str] = []
        self._open = builtins.open

    def __call__(self, file, mode="r", *args, **kwargs):
        if any(flag in mode for flag in "wax+"):
            self.paths.append(str(file))
        return self._open(file, mode, *args, **kwargs)


class BlockingDialog:
    def __init__(self) -> None:
        self.opened = threading.Event()
        self.release = threading.Event()

    def __call__(self, *_args, **_kwargs) -> None:
        self.opened.set()
        self.release.wait(5)
        return None


class Ticker:
    def __init__(self, until: threading.Event) -> None:
        self.ticks = 0
        self._until = until

    async def run(self) -> None:
        while not self._until.is_set():
            self.ticks += 1
            await asyncio.sleep(0.01)


class UserFolderTestBase(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self._cwd = tempfile.TemporaryDirectory()
        self.addCleanup(self._cwd.cleanup)
        previous = os.getcwd()
        os.chdir(self._cwd.name)
        self.addCleanup(os.chdir, previous)
        self.dialog = mock.patch("Utils.open_directory", return_value=None).start()
        self.host = mock.Mock()
        self.get_settings = mock.patch("settings.get_settings", return_value=self.host).start()
        self.addCleanup(mock.patch.stopall)

    def make_folder(self, with_profile: bool = True) -> str:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        if with_profile:
            os.makedirs(os.path.join(folder.name, "profile"))
        return folder.name

    def make_spaced_folder(self) -> str:
        folder = os.path.join(self.make_folder(with_profile=False), "Age of Empires 2 DE", "123")
        os.makedirs(os.path.join(folder, "profile"))
        return folder

    def context(self, saved_folder: str | None = None) -> Age2Context:
        ctx = Age2Context(None, None)
        ctx.settings = Age2Settings()
        if saved_folder is not None:
            ctx.settings.user_folder = Age2Settings.UserDirectory(saved_folder)
        ctx.team = 0
        ctx.slot = 1
        ctx.player_names = {1: "Player"}
        ctx.installed_seed_name = TAG_SEED
        return ctx

    async def run_connected(self, ctx: Age2Context) -> list[str]:
        with self.assertLogs("Client", "INFO") as logs:
            ctx.on_package("Connected", {"slot_data": {}})
            ctx.on_package("ReceivedItems", {"index": 0, "items": []})
            ctx.stored_data[ctx.spent_key] = 0
            ctx.on_package("SetReply", {"key": ctx.spent_key})
            ctx.locations_info = {10101: mock.Mock(flags=0)}
            ctx.on_package("LocationInfo", {})
            await asyncio.sleep(0)
        self.addAsyncCleanup(self.stop_game_loop, ctx)
        return [record.getMessage() for record in logs.records]

    async def run_command(self, ctx: Age2Context, line: str) -> list[str]:
        with self.assertLogs("Client", "INFO") as logs:
            Age2CommandProcessor(ctx)(line)
            await asyncio.sleep(0)
        return [record.getMessage() for record in logs.records]

    async def until(self, condition) -> None:
        for _ in range(500):
            if condition():
                return
            await asyncio.sleep(0.01)
        self.fail("timed out waiting")

    async def stop_game_loop(self, ctx: Age2Context) -> None:
        if ctx.game_ctx.game_loop is None:
            return
        ctx.game_ctx.running = False
        ctx.game_ctx.game_loop.cancel()
        await asyncio.gather(ctx.game_ctx.game_loop, return_exceptions=True)


class TestConnectingWithoutAUserFolder(UserFolderTestBase):
    async def test_connecting_opens_no_dialog_and_finishes_the_handshake(self) -> None:
        ctx = self.context()
        await self.run_connected(ctx)
        self.dialog.assert_not_called()
        self.assertIsNotNone(ctx.data_storage)
        self.assertIn(ctx.scenario_completion_key, ctx.stored_data_notification_keys)
        self.assertIn(ctx.spent_key, ctx.stored_data_notification_keys)

    async def test_connecting_tells_the_player_to_set_the_folder(self) -> None:
        lines = await self.run_connected(self.context())
        self.assertTrue(any("/set_user_folder" in line and "No Age2 user folder" in line
                            for line in lines), lines)

    async def test_connecting_starts_no_game_loop(self) -> None:
        ctx = self.context()
        await self.run_connected(ctx)
        self.assertIsNone(ctx.game_ctx.game_loop)

    async def test_nothing_is_written_anywhere(self) -> None:
        recorder = WriteRecorder()
        with mock.patch("builtins.open", recorder), mock.patch("io.open", recorder):
            await self.run_connected(self.context())
        self.assertEqual([], recorder.paths)
        self.assertEqual([], os.listdir(self._cwd.name))

    async def test_a_saved_folder_without_profile_is_not_set_and_says_so(self) -> None:
        folder = self.make_folder(with_profile=False)
        ctx = self.context(folder)
        lines = await self.run_connected(ctx)
        self.dialog.assert_not_called()
        self.assertIsNone(ctx.game_ctx.game_loop)
        self.assertEqual('', ctx.game_ctx.client_status.user_folder)
        self.assertTrue(any(folder in line and "profile" in line and "/set_user_folder" in line
                            for line in lines), lines)

    async def test_a_saved_folder_that_is_gone_says_so(self) -> None:
        folder = os.path.join(self.make_folder(), "renamed")
        lines = await self.run_connected(self.context(folder))
        self.dialog.assert_not_called()
        self.assertTrue(any(folder in line and "does not exist" in line for line in lines), lines)

    async def test_a_valid_saved_folder_is_applied_and_starts_the_game_loop(self) -> None:
        folder = self.make_folder()
        ctx = self.context(folder)
        await self.run_connected(ctx)
        self.assertEqual(folder, ctx.game_ctx.client_status.user_folder)
        self.assertIsNotNone(ctx.game_ctx.game_loop)


class TestTypedUserFolder(UserFolderTestBase):
    async def test_an_unquoted_path_with_spaces_and_backslashes_is_set(self) -> None:
        folder = self.make_spaced_folder()
        ctx = self.context()
        await self.run_command(ctx, f"/set_user_folder {folder}")
        self.dialog.assert_not_called()
        self.assertEqual(folder, ctx.settings.user_folder)

    async def test_a_quoted_path_is_set(self) -> None:
        folder = self.make_spaced_folder()
        ctx = self.context()
        await self.run_command(ctx, f'/set_user_folder "{folder}"')
        self.assertEqual(folder, ctx.settings.user_folder)

    async def test_a_quoted_path_ending_in_a_separator_is_set(self) -> None:
        folder = self.make_spaced_folder()
        ctx = self.context()
        await self.run_command(ctx, f'/set_user_folder "{folder}{os.sep}"')
        self.assertEqual(folder, ctx.settings.user_folder)

    async def test_a_valid_path_saves_host_yaml(self) -> None:
        ctx = self.context()
        await self.run_command(ctx, f"/set_user_folder {self.make_folder()}")
        self.host.save.assert_called_once()

    async def assert_refused(self, typed: str, reason: str) -> None:
        previous = self.make_folder()
        ctx = self.context(previous)
        lines = await self.run_command(ctx, f"/set_user_folder {typed}")
        self.dialog.assert_not_called()
        self.assertEqual(previous, ctx.settings.user_folder)
        self.host.save.assert_not_called()
        self.assertTrue(any(reason in line for line in lines), lines)

    async def test_a_missing_path_is_refused(self) -> None:
        await self.assert_refused(os.path.join(self.make_folder(), "gone"), "does not exist")

    async def test_a_relative_path_is_refused(self) -> None:
        await self.assert_refused("Games", "not an absolute path")

    async def test_a_path_without_profile_is_refused(self) -> None:
        await self.assert_refused(self.make_folder(with_profile=False), "no profile folder")

    async def test_a_path_set_before_connecting_is_used_on_connect(self) -> None:
        folder = self.make_folder()
        ctx = self.context()
        await self.run_command(ctx, f"/set_user_folder {folder}")
        await self.run_connected(ctx)
        self.assertEqual(folder, ctx.game_ctx.client_status.user_folder)
        self.assertIsNotNone(ctx.game_ctx.game_loop)


class TestChangingTheFolderWhileConnected(UserFolderTestBase):
    async def test_connecting_without_a_folder_then_setting_one_starts_the_game_loop(self) -> None:
        folder = self.make_folder()
        ctx = self.context()
        await self.run_connected(ctx)
        await self.run_command(ctx, f"/set_user_folder {folder}")
        self.assertEqual(folder, ctx.game_ctx.client_status.user_folder)
        self.assertIsNotNone(ctx.game_ctx.game_loop)
        self.assertTrue(os.path.exists(folder + AGE2_USER_PROFILE + "classification.xsdat"))

    async def test_the_old_profile_folder_is_cleaned(self) -> None:
        old = self.make_folder()
        ctx = self.context(old)
        await self.run_connected(ctx)
        written = ["AP.xsdat", "buildings.xsdat", "techs.xsdat", "units.xsdat",
                   "classification.xsdat", "items.xsdat", "messages.xsdat",
                   "mercenary_queue.xsdat", "locations.xsdat"]
        for name in written:
            open(old + AGE2_USER_PROFILE + name, "wb").close()
        await self.run_command(ctx, f"/set_user_folder {self.make_folder()}")
        self.assertEqual([], [name for name in written
                              if os.path.exists(old + AGE2_USER_PROFILE + name)])

    async def test_the_spent_record_is_reloaded_from_the_new_folder(self) -> None:
        old = self.make_folder()
        new = self.make_folder()
        ctx = self.context(old)
        await self.run_connected(ctx)
        item = next(iter(ID_TO_ITEM))
        ctx.on_package("ReceivedItems", {"index": 0, "items": [NetworkItem(item, 0, 0, 0)]})
        await self.run_command(ctx, f"/set_user_folder {new}")
        storage = ctx.game_ctx.storage_handler
        self.assertFalse(storage.is_up_to_date())
        self.assertTrue(storage.state_path().is_relative_to(new))
        storage.state_path().parent.mkdir(parents=True, exist_ok=True)
        storage.state_path().write_text('{"spent": 1}', encoding="utf-8")
        ctx.on_package("SetReply", {"key": ctx.spent_key})
        self.assertEqual(1, storage.spent_mask())
        self.assertTrue(storage.is_up_to_date())


class TestTheFolderSurvivesARestart(UserFolderTestBase):
    def host_yaml(self, text: str) -> str:
        path = os.path.join(self.make_folder(with_profile=False), "host.yaml")
        with open(path, "w", encoding="utf-8") as fp:
            fp.write(text)
        return path

    async def assert_saved(self, host_text: str) -> None:
        mock.patch.object(settings, "skip_autosave", True).start()
        path = self.host_yaml(host_text)
        root = settings.Settings(path)
        self.get_settings.return_value = root
        ctx = self.context()
        ctx.settings = root["age2de_options"]
        folder = self.make_folder()
        await self.run_command(ctx, f"/set_user_folder {folder}")
        reloaded = settings.Settings(path)["age2de_options"]
        self.assertEqual(folder, reloaded.user_folder)

    async def test_a_host_yaml_with_an_age2de_section(self) -> None:
        previous = self.make_folder()
        await self.assert_saved(f"age2de_options:\n  user_folder: '{previous}'\n")

    async def test_a_host_yaml_without_an_age2de_section(self) -> None:
        await self.assert_saved("general_options:\n  output_path: output\n")


class TestTheFolderPicker(UserFolderTestBase):
    async def pick(self, ctx: Age2Context, picked: str | None) -> list[str]:
        self.dialog.return_value = picked
        with self.assertLogs("Client", "INFO") as logs:
            Age2CommandProcessor(ctx)("/set_user_folder")
            await self.until(lambda: any("user folder" in record.getMessage().lower()
                                         for record in logs.records))
        return [record.getMessage() for record in logs.records]

    async def test_no_argument_opens_the_dialog_once_with_no_folder_set(self) -> None:
        await self.pick(self.context(), None)
        self.assertEqual(1, self.dialog.call_count)

    async def test_cancelling_keeps_the_previous_folder(self) -> None:
        previous = self.make_folder()
        ctx = self.context(previous)
        lines = await self.pick(ctx, None)
        self.assertEqual(previous, ctx.settings.user_folder)
        self.host.save.assert_not_called()
        self.assertTrue(any("not changed" in line for line in lines), lines)

    async def test_a_failing_picker_keeps_the_previous_folder(self) -> None:
        previous = self.make_folder()
        ctx = self.context(previous)
        self.dialog.side_effect = RuntimeError("no display")
        lines = await self.pick(ctx, None)
        self.assertEqual(previous, ctx.settings.user_folder)
        self.assertTrue(any("picker failed" in line for line in lines), lines)

    async def test_a_pick_without_profile_is_refused(self) -> None:
        previous = self.make_folder()
        ctx = self.context(previous)
        lines = await self.pick(ctx, self.make_folder(with_profile=False))
        self.assertEqual(previous, ctx.settings.user_folder)
        self.assertTrue(any("contains profile" in line for line in lines), lines)

    async def test_a_valid_pick_is_saved(self) -> None:
        folder = self.make_folder()
        ctx = self.context()
        await self.pick(ctx, folder)
        self.assertEqual(folder, ctx.settings.user_folder)
        self.host.save.assert_called_once()

    async def test_the_event_loop_keeps_running_while_the_dialog_is_open(self) -> None:
        dialog = BlockingDialog()
        self.dialog.side_effect = dialog
        ticker = Ticker(dialog.release)
        ctx = self.context()
        with self.assertLogs("Client", "INFO") as logs:
            Age2CommandProcessor(ctx)("/set_user_folder")
            task = asyncio.create_task(ticker.run())
            await self.until(dialog.opened.is_set)
            await asyncio.sleep(0.2)
            dialog.release.set()
            await task
            await self.until(lambda: any("not changed" in record.getMessage()
                                         for record in logs.records))
        self.assertGreater(ticker.ticks, 5)

    async def test_a_second_run_while_the_picker_is_open_opens_no_second_dialog(self) -> None:
        dialog = BlockingDialog()
        self.dialog.side_effect = dialog
        ctx = self.context()
        with self.assertLogs("Client", "INFO") as logs:
            Age2CommandProcessor(ctx)("/set_user_folder")
            await self.until(dialog.opened.is_set)
            Age2CommandProcessor(ctx)("/set_user_folder")
            dialog.release.set()
            await self.until(lambda: any("not changed" in record.getMessage()
                                         for record in logs.records))
        self.assertEqual(1, self.dialog.call_count)
        self.assertTrue(any("already open" in record.getMessage() for record in logs.records))


class TestTheFolderPickerAtStartUp(UserFolderTestBase):
    async def start_up(self, ctx: Age2Context) -> None:
        ctx.open_folder_picker_if_never_set()
        await asyncio.sleep(0.05)
        await self.until(lambda: not ctx.picking_user_folder)

    async def test_a_folder_never_set_opens_the_picker_once(self) -> None:
        with self.assertLogs("Client", "INFO"):
            await self.start_up(self.context())
        self.assertEqual(1, self.dialog.call_count)

    async def test_a_valid_saved_folder_opens_no_picker(self) -> None:
        await self.start_up(self.context(self.make_folder()))
        self.dialog.assert_not_called()

    async def test_a_broken_saved_folder_opens_no_picker(self) -> None:
        await self.start_up(self.context(self.make_folder(with_profile=False)))
        self.dialog.assert_not_called()


class TestInstallWithoutAFolder(UserFolderTestBase):
    async def test_install_reports_the_missing_folder_and_opens_no_dialog(self) -> None:
        ctx = self.context()
        await self.run_connected(ctx)
        lines = await self.run_command(ctx, "/install")
        self.dialog.assert_not_called()
        self.assertIn("Set your Age2 user folder first with /set_user_folder.", lines)


class TestWriteFailures(unittest.TestCase):
    def setUp(self) -> None:
        self._folder = tempfile.TemporaryDirectory()
        self.addCleanup(self._folder.cleanup)
        self.profile = os.path.join(self._folder.name, "profile") + "/"
        os.makedirs(self.profile)

    def handlers(self) -> list:
        buildings = BuildingHandler(list(Age2BuildingData))
        techs = TechHandler(list(Age2TechData))
        for handler in (buildings, techs):
            handler.set_user_folder(self.profile)
        return [buildings, techs]

    def sync(self, handlers: list) -> None:
        buildings, techs = handlers
        buildings.try_sync_buildings([])
        techs.try_sync_techs([])

    def hold_open(self) -> None:
        os.makedirs(self.profile + "buildings.xsdat")

    def test_a_clash_with_the_game_stays_out_of_the_window(self) -> None:
        handlers = self.handlers()
        self.hold_open()
        with self.assertNoLogs("Client"), self.assertLogs("Age2Files", "INFO") as files:
            self.sync(handlers)
        self.assertIn("buildings.xsdat", files.records[0].getMessage())

    def test_a_missing_profile_folder_is_shown_once(self) -> None:
        handlers = self.handlers()
        shutil.rmtree(self.profile)
        with self.assertLogs("Client", "WARNING") as logs:
            self.sync(handlers)
            self.sync(handlers)
        self.assertEqual(1, len(logs.records))
        self.assertIn("/set_user_folder", logs.records[0].getMessage())

    def test_a_clash_does_not_hide_a_folder_that_goes_missing_later(self) -> None:
        handlers = self.handlers()
        self.hold_open()
        self.sync(handlers)
        shutil.rmtree(self.profile)
        with self.assertLogs("Client", "WARNING"):
            self.sync(handlers)


if __name__ == "__main__":
    unittest.main()
