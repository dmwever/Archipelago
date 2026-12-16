import asyncio
import copy
import os
import logging
from typing import ClassVar, Optional
import typing
from MultiServer import mark_raw
from CommonClient import ClientCommandProcessor, CommonContext, get_base_parser, server_loop
from NetUtils import ClientStatus, JSONMessagePart, JSONtoTextParser, NetworkItem
import Utils
from ..generation import Identity, WorldVersion
from .handlers.InstallHandler import InstallError
from .handlers.StorageHandler import SpentPush
from ..items import Items
from ..locations.Scenarios import Age2ScenarioData
from ..locations.Campaigns import Age2CampaignData
from .DataStorage import DataStorage
from . import UserFolder
from .HotkeySettings import HotkeyCommand, HotkeySettings
from ..generation.Hotkeys import HotkeyError, PavilionHotkeys
import worlds.age2de.client.GameClient as GameClient
from .. import Age2Settings, Age2World

logger = logging.getLogger("Client")

SCENARIO_STATUS_COLOURS = {
    "Active": "green",
    "Available": "cyan",
    "Unlocked": "white",
    "Completed": "slateblue",
    "Campaign Locked": "orange",
    "Missing": "red",
}

MERCENARY_STATUS_COLOURS = {
    "In-Pavilion": "green",
    "Unlocked": "cyan",
    "Used": "slateblue",
    "Missing": "red",
}

MERCENARY_GROUP_ORDER = ["Used", "Missing", "Unlocked", "In-Pavilion"]

class Age2CommandProcessor(ClientCommandProcessor):
    ctx: 'Age2Context'
    
    @mark_raw
    def _cmd_set_user_folder(self, path: str = "") -> None:
        """
        Set User Folder: Sets your Age2 user folder, the one that contains profile.
        Usually located at:
            "C:/Users/<USER>/Games/Age of Empires 2 DE/<STRING_OF_NUMBERS>/"
        Type the path after the command, or leave it out to pick the folder in a window.
        """
        path = path.strip().strip('"')
        if not path:
            self.ctx.open_folder_picker()
            return
        self.ctx.try_set_user_folder(path)

    def _cmd_install(self, mode: str = "") -> None:
        """
        Install: Sets your Age2 install up for this seed and slot.

        Writes a seed-tagged copy of each campaign you enabled, plus SlotData.xs
        and TechData.xs. Run it once per seed, after connecting. A campaign already
        installed for this seed is left alone; /install full rebuilds every one.
        """
        ctx = self.ctx
        status = ctx.game_ctx.client_status
        if ctx.game_ctx.install_handler.installing:
            self.output("An install is already running.")
            return
        if not status.tag or status.slot_id < 0:
            self.output("Connect to your multiworld first, so the install knows your seed and slot.")
            return
        if not status.user_folder:
            self.output("Set your Age2 user folder first with /set_user_folder.")
            return
        if not ctx.seed_is_compatible():
            self.output(WorldVersion.describe(ctx.seed_world_version, Age2World.world_version))
            self.output("Nothing was written.")
            return

        campaigns = ctx.game_ctx.campaign_handler.included_campaigns()
        if not campaigns:
            self.output("This slot has no campaigns to install.")
            return

        full = mode.strip().lower() == "full"
        if mode and not full:
            self.output(f"Unknown option {mode!r}. Use /install or /install full.")
            return
        
        raw_name = ctx.player_names[ctx.slot]
        if status.player_name != raw_name:
            self.output(f'Your name "{raw_name}" contains characters that cannot be used in a '
                        f'file name. Your campaigns are installed as "{status.player_name}".')

        hotkeys = ctx.hotkeys_with_warnings()

        ctx.game_ctx.install_handler.installing = True
        self.output("Installing. Rebuilding a scenario takes a few seconds each.")
        Utils.async_start(self._install(campaigns, full, hotkeys), name="Age2Install")

    async def _install(self, campaigns: list[Age2CampaignData], full: bool = False,
                       hotkeys: PavilionHotkeys | None = None) -> None:
        """Install off the event loop, so the client keeps drawing while it runs."""
        ctx = self.ctx
        status = ctx.game_ctx.client_status
        handler = ctx.game_ctx.install_handler
        loop = asyncio.get_running_loop()
        # Progress is raised on the worker thread; hand it back before it reaches
        # the UI, which is not safe to touch from anywhere else.
        handler.report = lambda text: loop.call_soon_threadsafe(logger.info, text)
        try:
            handler.setup(campaigns, status.slot_id, status.tag, status.player_name,
                          status.slot_data, ctx.server_locations, hotkeys)
            written = await loop.run_in_executor(None, handler.install, full)
        except InstallError as ex:
            self.output(str(ex))
        except Exception:
            logger.exception("The install did not finish.")
        else:
            for path in written:
                self.output(f"Wrote {path}")
            self.output(f"Installed slot {status.slot_id}, seed tag {status.tag}.")
            if ctx.game_ctx.clear_spent_state():
                self.output("Cleared this seed's spent mercenaries and item deliveries.")
        finally:
            handler.report = logger.info
            handler.installing = False

    def _cmd_hotkeys(self, button: str = "", keys: str = "") -> None:
        """
        Hotkeys: Lists or changes the AP pavilion's button hotkeys.

        /hotkeys lists them. /hotkeys mercenary_1 Z sets one Seat's key,
        /hotkeys victory Q sets Victory's, and /hotkeys mercenaries ZXCV sets
        all four Seats in order. Keys are A-Z or 0-9. Run /install to apply a change.
        """
        hotkey_settings = HotkeySettings(self.ctx.settings)
        if not button:
            self.output(hotkey_settings.hotkeys().listing())
            return
        try:
            self.output(hotkey_settings.apply(HotkeyCommand.parse(button, keys)))
        except HotkeyError as problem:
            self.output(str(problem))

    def _cmd_mercenaries(self) -> None:
        """
        Mercenaries: Lists this seed's mercenaries and where each one stands.

        Missing has not been found, Unlocked is waiting behind the pavilion,
        In-Pavilion is selectable right now, and Used has been spent.
        """
        ctx = self.ctx
        if ctx.data_storage is None:
            self.output("Connect to your multiworld first, so the client knows this seed.")
            return
        handler = ctx.game_ctx.mercenary_handler
        seated = handler.seated()
        queued = handler.queued()

        def display_order(mercenary: Items.Age2ItemData) -> tuple[int, int]:
            group = MERCENARY_GROUP_ORDER.index(handler.status(mercenary))
            if mercenary in seated:
                return group, -seated.index(mercenary)
            if mercenary in queued:
                return group, -queued.index(mercenary)
            return group, 0

        for mercenary in sorted(ctx.data_storage.mercenaries, key=display_order):
            status = handler.status(mercenary)
            rest = f"{mercenary.type.vanilla_scenario.scenario_name}: {mercenary.item_name}"
            if mercenary in seated:
                rest += f" (seat {seated.index(mercenary) + 1})"
            if mercenary in queued:
                rest += f" (#{queued.index(mercenary) + 1} in queue)"
            self.output_status_line(
                status,
                12,
                MERCENARY_STATUS_COLOURS[status],
                rest,
            )

    def _cmd_scenarios(self) -> None:
        """
        Scenarios: Lists this seed's scenarios and where each one stands.

        Missing has not been granted yet, Campaign Locked needs the campaign item
        to be unlocked/available, Unlocked has been granted but waits on the
        previous mission, Available is selectable now, Active is the one being
        played, and Completed is finished.
        """
        ctx = self.ctx
        if ctx.data_storage is None:
            self.output("Connect to your multiworld first, so the client knows this seed.")
            return
        handler = ctx.game_ctx.campaign_handler
        for scenario in ctx.data_storage.scenarios:
            status = handler.status(scenario)
            self.output_status_line(
                status,
                16,
                SCENARIO_STATUS_COLOURS[status],
                f"{scenario.campaign.campaign_name}: {scenario.scenario_name}",
            )

    def output_status_line(self, status: str, width: int, colour: str, rest: str) -> None:
        if self.ctx.ui is None:
            self.output(f"{status:<{width}}{rest}")
            return
        padding = " " * (width - len(status))
        self.ctx.ui.print_json(
            [
                {"type": "color", "color": colour, "text": status},
                {"type": "text", "text": padding + rest},
            ],
        )


class Age2Context(CommonContext):
    game = Age2World.game
    command_processor = Age2CommandProcessor
    game_ctx: GameClient.Age2GameContext
    items_handling = 0b111
    settings: ClassVar[Age2Settings] = Age2World.settings
    scenario_completion_key: str
    spent_key: str
    items_loaded: bool = False
    pending_spent: int | None = None
    data_storage: DataStorage = None
    installed_seed_name: str = ''
    seed_world_version = WorldVersion.UNKNOWN
    reported_unknown_items: frozenset[int] = frozenset()
    picking_user_folder: bool = False
    
    def __init__(self, server_address: Optional[str], password: Optional[str]):
        super().__init__(server_address, password)
        self.age2_json_text_parser = Age2JSONtoTextParser(self)
        self.game_ctx = GameClient.Age2GameContext(client_interface=self)
        
    async def server_auth(self, password_requested: bool = False) -> None:
        self.game = Age2World.game
        if password_requested and not self.password:
           await super(Age2Context, self).server_auth(password_requested)
        await self.get_username()
        await self.send_connect()
    
    def on_print_json(self, args):
        if (not self.is_uninteresting_item_send(args)) and (not self.is_connection_change(args)) and not self.is_echoed_chat(args):
            text = self.age2_json_text_parser(copy.deepcopy(args["data"]))
            if not text.startswith(
                    self.player_names[self.slot] + ":"):  # TODO: Remove string heuristic in the future.
                self.game_ctx.message_handler.add_message(text)
        return super().on_print_json(args)
    
    def on_package(self, cmd: str, args: dict) -> None:
        if cmd == "RoomInfo":
            self.installed_seed_name = args.get("seed_name", "")

        if cmd == "Connected":
            self._handle_connected(args['slot_data'])
                
        if cmd == "ReceivedItems":
            self._handle_received_items(args)
            
        if cmd == "SetReply":
            self._handle_set_reply(args)

        if cmd == "LocationInfo":
            self.sync_classification()

    def _handle_connected(self, slot_data):
        self.scenario_completion_key = f"{self.team}_{self.slot}_scenario_complete"
        self.spent_key = f"{self.team}_{self.slot}_spent"
        self.items_loaded = False
        self.pending_spent = None
        self.seed_world_version = WorldVersion.parse(slot_data.get(WorldVersion.SLOT_DATA_KEY))
        if not self.seed_is_compatible():
            logger.warning(WorldVersion.describe(self.seed_world_version, Age2World.world_version))
        self.seed_name = self.installed_seed_name
        tag = Identity.seed_tag(self.installed_seed_name, self.slot)
        logger.info("Playthrough tag for slot %s: %s", self.slot, tag)
        player_name = Identity.sanitize_player(self.player_names[self.slot])
        self.game_ctx.connect(
            self.checked_locations, slot_data, UserFolder.valid_user_folder(self.settings),
            self.slot, tag, player_name)
        missing = UserFolder.missing_folder_message(self.settings)
        if missing is not None:
            logger.warning(missing)
        self.data_storage = DataStorage(self.game_ctx.campaign_handler.included_campaigns())
        Utils.async_start(self.send_msgs([
        {
            "cmd": "Set",
            "key": self.scenario_completion_key,
            "default": 0,
            "want_reply": True,
            "operations": [
                {"operation": "default", "value": 0}
            ]
        }
        ]))
        self.fetch_spent()

        self.set_notify(self.scenario_completion_key)
        self.set_notify(self.spent_key)

    def fetch_spent(self) -> None:
        Utils.async_start(self.send_msgs([
            {
                "cmd": "Set",
                "key": self.spent_key,
                "default": 0,
                "want_reply": True,
                "operations": [
                    {"operation": "default", "value": 0}
                ]
            }
        ]))

    def scout_locations(self) -> None:
        if not self.server_locations:
            return
        Utils.async_start(self.send_msgs([
            {
                "cmd": "LocationScouts",
                "locations": sorted(self.server_locations),
                "create_as_hint": 0,
            }
        ]))

    def hotkeys_with_warnings(self) -> PavilionHotkeys:
        hotkeys = HotkeySettings(self.settings).hotkeys()
        for fallback in hotkeys.fallbacks:
            logger.warning(fallback)
        return hotkeys

    def open_folder_picker_if_never_set(self) -> None:
        if UserFolder.never_set(self.settings):
            self.open_folder_picker()

    def open_folder_picker(self) -> None:
        if self.picking_user_folder:
            logger.info("The folder picker is already open.")
            return
        self.picking_user_folder = True
        Utils.async_start(self._pick_user_folder(), name="Age2UserFolder")

    async def _pick_user_folder(self) -> None:
        try:
            picked = await asyncio.get_running_loop().run_in_executor(
                None, self.settings.user_folder.browse)
        except Exception:
            logger.exception("The folder picker failed. Your user folder was not changed; "
                             "type the path after /set_user_folder instead.")
            return
        finally:
            self.picking_user_folder = False
        if picked is None:
            logger.info("No folder picked. Your user folder was not changed.")
            return
        self.try_set_user_folder(picked.resolve())

    def try_set_user_folder(self, path: str) -> None:
        problem = UserFolder.folder_problem(path)
        if problem is not None:
            logger.info(f"{path} {problem}. Your user folder was not changed.")
            return
        folder = os.path.normpath(path)
        UserFolder.save_user_folder(self.settings, folder)
        self.game_ctx.change_user_folder(folder)
        self.sync_classification()
        logger.info(f"User folder now assigned to {folder}")

    def sync_classification(self) -> None:
        if not self.locations_info:
            return
        if not self.game_ctx.client_status.user_folder:
            return
        self.game_ctx.location_handler.try_sync_classification(self.locations_info)

    def seed_is_compatible(self) -> bool:
        return WorldVersion.compatible(self.seed_world_version, Age2World.world_version)

    def _handle_received_items(self, args: dict) -> None:
        received_items: list[NetworkItem] = args["items"]
        if args.get("index", -1) == 0:
            self.game_ctx.client_status.unlocked_items.clear()
        for received_item in received_items:
            if received_item.item not in Items.ID_TO_ITEM:
                if received_item.item not in self.reported_unknown_items:
                    logger.warning("Ignoring unknown item id %s from the server.", received_item.item)
                    self.reported_unknown_items |= {received_item.item}
                self.game_ctx.client_status.unlocked_items.append(Items.Age2ItemData.SKIP)
                continue
            item_data = Items.ID_TO_ITEM[received_item.item]
            if item_data.item_name == "Victory":
                Utils.async_start(self.send_msgs([{"cmd": "StatusUpdate", "status": ClientStatus.CLIENT_GOAL}]))
            self.game_ctx.client_status.unlocked_items.append(item_data)
        if args.get("index", -1) == 0:
            self.items_loaded = True
        self._try_reconcile_spent()

    def _handle_set_reply(self, args: dict) -> None:
        if args["key"] == self.scenario_completion_key:
            self._handle_scenario_completion_reply()
        if args["key"] == self.spent_key:
            self._handle_spent_reply()

    def _handle_scenario_completion_reply(self) -> None:
        completed: int = self.stored_data.get(self.scenario_completion_key)
        finished = self.data_storage.completed_scenarios(completed)
        for (scenario_data, managed_scenario) in self.game_ctx.campaign_handler.scenarios.items():
            managed_scenario.completed = scenario_data in finished

    def _handle_spent_reply(self) -> None:
        self.pending_spent = self.stored_data.get(self.spent_key) or 0
        self._try_reconcile_spent()

    def _try_reconcile_spent(self) -> None:
        if not self.items_loaded or self.pending_spent is None:
            return
        server = self.pending_spent
        self.pending_spent = None
        push = self.game_ctx.reconcile_spent(server)
        if push is not None:
            self._push_spent(push)

    def on_scenario_completion(self, scenario: Age2ScenarioData) -> None:
        Utils.async_start(self.send_msgs([
            {
                "cmd": "Set",
                "key": self.scenario_completion_key,
                "default": 0,
                "want_reply": True,
                "operations": [
                    {"operation": "or", "value": 1 << self.data_storage.scenario_bit(scenario)}
                ]
            }
        ]))

    def on_item_spent(self, spent: int) -> None:
        self._push_spent(SpentPush("or", spent))

    def _push_spent(self, push: SpentPush) -> None:
        """`or` lets the server do the union; `replace` only ever cuts a shorter stream."""
        Utils.async_start(self.send_msgs([
            {
                "cmd": "Set",
                "key": self.spent_key,
                "default": 0,
                "want_reply": True,
                "operations": [
                    {"operation": push.operation, "value": push.value}
                ]
            }
        ]))

    def on_location_received(self, location_ids: list[int]) -> None:
        if location_ids is not None:
            Utils.async_start(self.send_msgs([{
                "cmd": "LocationChecks",
                "locations": [location_id for location_id in location_ids],
            }]))

    def on_goal(self) -> None:
        Utils.async_start(self.send_msgs([{"cmd": "StatusUpdate", "status": ClientStatus.CLIENT_GOAL}]))
    
    async def connection_closed(self):
        await super().connection_closed()
        await self.game_ctx.disconnect()

class Age2JSONtoTextParser(JSONtoTextParser):
    color: str = "white"
    color_codes = {
        # not exact color names, close enough but decent looking
        "black": "<GREY>",
        "red": "<RED>",
        "green": "<GREEN>",
        "yellow": "<YELLOW>",
        "blue": "<BLUE>",
        "magenta": "<PURPLE>",
        "cyan": "<AQUA>",
        "slateblue": "<BLUE>",
        "plum": "<PURPLE>",
        "salmon": "<ORANGE>",
        "white": "",
        "orange": "<ORANGE>",
    }
    
    def __call__(self, input_object: typing.List[JSONMessagePart]) -> str:
        text = super().__call__(input_object)
        return self.color_codes[self.color] + text
    
    def _handle_color(self, node: JSONMessagePart):
        if node["type"] == "item_id" or node["type"] == "hint_status":
            self.color = node["color"].split(";")[0]
        return self._handle_text(node)

def main(connect: Optional[str] = None, password: Optional[str] = None, name: Optional[str] = None):
    # No colon: Windows reads "name:rest" as an NTFS alternate data stream, not a filename.
    Utils.init_logging("Age of Empires II DE Client")

    async def _main(connect: Optional[str], password: Optional[str], name: Optional[str]):
        from .ApGui import Age2Manager
        parser = get_base_parser()
        parser.parse_args()
        ctx = Age2Context(connect, password)

        ctx.auth = name
        ctx.server_task = asyncio.create_task(
            server_loop(ctx), name="ServerLoop")
        Age2Manager.start_ap_ui(ctx)
        await asyncio.sleep(1)
        ctx.hotkeys_with_warnings()
        ctx.open_folder_picker_if_never_set()
        
        await ctx.exit_event.wait()
        await ctx.game_ctx.disconnect()
        
        await ctx.shutdown()

    import colorama

    colorama.init()
    
    asyncio.run(_main(connect, password, name))
    colorama.deinit()