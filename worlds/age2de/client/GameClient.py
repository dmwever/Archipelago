import asyncio
import logging
from dataclasses import dataclass, field
from enum import Enum
import os
import struct
import time
from typing import List, Protocol

from worlds.age2de.client.handlers.BuildingHandler import BuildingHandler
from worlds.age2de.locations.Buildings import Age2BuildingData
from ..locations.Scenarios import Age2ScenarioData


from .handlers.CampaignHandler import CampaignHandler
from .handlers.FolderHandler import FolderHandler
from .handlers.InstallHandler import InstallHandler
from .handlers.ItemHandler import ItemHandler
from .handlers.LocationHandler import LocationHandler
from .handlers.MercenaryHandler import MercenaryHandler
from .handlers.MessageHandler import MessageHandler
from .handlers.StorageHandler import SpentPush, StorageHandler
from .handlers.TechHandler import TechHandler
from .handlers.UnitHandler import UnitHandler

from Utils import Version

from .. import Age2World
from ..generation import Identity, SlotData, WorldVersion
from ..campaign import XsdatFile
from ..items import Items
from ..items.Items import Age2ItemData
from ..locations.Campaigns import Age2CampaignData
from ..locations.Techs import Age2TechData

logger = logging.getLogger("Client")

AGE2_USER_PROFILE = "/profile/"
GAME_LOOP_SHUTDOWN_SECONDS = 5.0
AP_WORLD_VERSION = Age2World.world_version
MISSING_GRACE_SECONDS = 10

class APClientInterface(Protocol):
    def on_scenario_completion(self, scenario_id: Age2ScenarioData):
        """Called when a scenario is completed"""
        pass
    
    def on_location_received(self, location_ids: list[int]):
        """Called when a new location is received"""
        pass
    
    def on_goal(self):
        """Called on goal"""
        pass
    
    def fetch_locations_collected(self, location_status: dict[int, int], new_scenario_id: int):
        """Called when a new location is received"""
        pass

    def on_item_spent(self, spent: int):
        """Called when the spent record has moved past what the server has been told"""
        pass

    def fetch_spent(self):
        """Called when the spent record is unknown again; the reply goes to reconcile_spent"""
        pass

    def scout_locations(self):
        pass


class DefaultClientInterface:
    def on_scenario_completion(self, scenario_id: Age2ScenarioData) -> None:
        pass
    
    def on_location_received(self, location_ids: list[int]) -> None:
        pass
    
    def on_goal(self):
        """Called on goal"""
        pass

    def fetch_locations_collected(self, location_status: dict[int, int], new_mission_id: int) -> None:
        for k in location_status:
            location_status[k] = 0

    def on_item_spent(self, spent: int) -> None:
        pass

    def fetch_spent(self) -> None:
        pass

    def scout_locations(self) -> None:
        pass


class Age2Packet:
    active: bool = 0
    current_ping_id: int = -1
    world_major: int = -1
    world_minor: int = -1
    slot_id: int = -1
    latest_message_id: int = -1
    completed: bool = False
    scenario_id: int = 0
    completed_mercenary_id: int = -1
    acked_queue_serial: int = -1
    applied_item_count: int = 0
    checked_locations_count: int = 0
    current_packet_location_count: int = 0
    location_ids: List[int]
    
    def __init__(self, fp = None):
        self.location_ids = []
        if not fp:
            return
        self.active = XsdatFile.read_bool(fp)
        self.current_ping_id = XsdatFile.read_int(fp)
        self.world_major = XsdatFile.read_int(fp)
        self.slot_id = XsdatFile.read_int(fp)
        self.latest_message_id = XsdatFile.read_int(fp)
        XsdatFile.skip_int(fp, 12)  # the echo ring, retired; the ints hold ScenarioId's offset
        self.completed = XsdatFile.read_bool(fp)
        self.scenario_id = XsdatFile.read_int(fp)
        self.world_minor = XsdatFile.read_int(fp)
        self.completed_mercenary_id = XsdatFile.read_int(fp)
        self.acked_queue_serial = XsdatFile.read_int(fp)
        self.applied_item_count = XsdatFile.read_int(fp)
        self.checked_locations_count = XsdatFile.read_int(fp)
        self.current_packet_location_count = XsdatFile.read_int(fp)
        XsdatFile.skip_int(fp, 24)
        # Read exactly the ids the game counted: a host such as the XS function injector may append
        # its own section after them, and those bytes must never be sent as location checks.
        for _ in range(self.current_packet_location_count):
            data = fp.read(4)
            if len(data) < 4:
                break
            s = struct.unpack("<i", data)
            self.location_ids.append(s[0])

    def installed_version(self) -> Version:
        return Version(self.world_major, self.world_minor, 0)

    def installed_version_matches(self) -> bool:
        return WorldVersion.compatible(self.installed_version(), AP_WORLD_VERSION)

class PacketStatus(Enum):
    ACTIVE = 0
    UPDATE = 1
    REPEAT = 2
    INACTIVE = 3
    WRONG_VERSION = 4
    WRONG_SLOT = 5

@dataclass
class ClientStatus:
    unlocked_items: list[Age2ItemData] = field(default_factory=list[Age2ItemData])
    checked_locations: set[int] = None
    user_folder: str = ''
    finished_game: bool = False
    slot_id: int = -1
    tag: str = ''
    slot_data: dict = None
    player_name: str = ''

class Age2GameContext:
    running: bool = False
    game_loop: asyncio.Task[None] = None
    paused: bool = False
    packet_repeat_count: int = 0
    current_packet: Age2Packet
    client_status: ClientStatus
    campaign_handler: CampaignHandler
    building_handler: BuildingHandler
    mercenary_handler: MercenaryHandler
    tech_handler: TechHandler
    unit_handler: UnitHandler
    message_handler: MessageHandler
    install_handler: InstallHandler
    item_handler: ItemHandler
    location_handler: LocationHandler
    storage_handler: StorageHandler
    client_interface: APClientInterface
    missing_since: float = 0.0
    reported_install_mismatch: bool = False
    reported_packet_mismatch: str = ''

    def __init__(self, client_interface):
        self.client_interface = client_interface
        self.client_status = ClientStatus(unlocked_items=[])
        self.current_packet = Age2Packet()
        self.campaign_handler = CampaignHandler([campaign for campaign in Age2CampaignData])
        self.building_handler = BuildingHandler([building for building in Age2BuildingData])
        self.mercenary_handler = MercenaryHandler(Items.CATEGORY_TO_ITEMS[Items.Mercenary])
        self.tech_handler = TechHandler([tech for tech in Age2TechData])
        self.unit_handler = UnitHandler()
        self.message_handler = MessageHandler()
        self.install_handler = InstallHandler()
        self.storage_handler = StorageHandler()
        self.item_handler = ItemHandler()
        self.location_handler = LocationHandler()
        self.packet_folder = FolderHandler()

    def connect(self, checked_locations, slot_data, user_folder: str | None, slot: int, tag: str,
                player_name: str):
        self.client_status.slot_id = slot
        self.client_status.tag = tag
        self.client_status.slot_data = slot_data
        self.client_status.player_name = player_name
        self.client_status.checked_locations = checked_locations
        self.location_handler.send_locations()
        self.client_interface.scout_locations()
        self.campaign_handler.setup_victory_requirements(slot_data)
        if user_folder is not None:
            self.update_game_user_folder(user_folder)
            self.try_startup_game_connection()
        self.message_handler.add_message("<GREEN>Client Connected!")

    async def disconnect(self):
        if self.client_status.user_folder != '':
            self.flush_files()
            self.location_handler.try_clear_classification()
        self.running = False
        if self.game_loop != None:
            try:
                await asyncio.wait_for(self.game_loop, GAME_LOOP_SHUTDOWN_SECONDS)
            except asyncio.TimeoutError:
                logger.warning("Game loop did not stop within %s seconds; cancelling it.",
                               GAME_LOOP_SHUTDOWN_SECONDS)
                self.game_loop.cancel()
            except Exception:
                logger.exception("Game loop did not end gracefully, continuing disconnect.")
        self.reset_packet_state()
        self.client_status = ClientStatus(unlocked_items=[])
        self.campaign_handler = CampaignHandler([campaign for campaign in Age2CampaignData])
        self.building_handler = BuildingHandler([building for building in Age2BuildingData])
        self.mercenary_handler = MercenaryHandler(Items.CATEGORY_TO_ITEMS[Items.Mercenary])
        self.tech_handler = TechHandler([tech for tech in Age2TechData])
        self.unit_handler = UnitHandler()
        self.message_handler = MessageHandler()
        self.install_handler = InstallHandler()
        self.storage_handler = StorageHandler()
        self.item_handler = ItemHandler()
        self.location_handler = LocationHandler()

    def reset_packet_state(self) -> None:
        self.paused = False
        self.packet_repeat_count = 0
        self.missing_since = 0.0
        self.reported_install_mismatch = False
        self.reported_packet_mismatch = ''
        self.current_packet = Age2Packet()

    def change_user_folder(self, user_folder: str) -> None:
        if self.client_status.slot_id < 0:
            return
        if self.client_status.user_folder != '':
            self.flush_files()
            self.location_handler.try_clear_classification()
        self.campaign_handler.forget_active_scenario()
        self.reset_packet_state()
        self.update_game_user_folder(user_folder)
        self.client_interface.fetch_spent()
        self.try_startup_game_connection()

    def try_startup_game_connection(self) -> bool:
        if self.game_loop is None or self.game_loop.done():
            self.running = True
            self.game_loop = asyncio.create_task(status_loop(self))
            return True
        return False

    def update_game_user_folder(self, user_folder: str):
        self.client_status.user_folder = user_folder
        self.packet_folder.set_user_folder(self.profile_folder())
        self.message_handler.set_user_folder(self.profile_folder())
        self.building_handler.set_user_folder(self.profile_folder())
        self.mercenary_handler.set_user_folder(self.profile_folder())
        self.tech_handler.set_user_folder(self.profile_folder())
        self.unit_handler.set_user_folder(self.profile_folder())
        self.campaign_handler.set_user_folder(self.profile_folder())
        self.campaign_handler.set_tag(self.client_status.tag)
        self.campaign_handler.set_player_name(self.client_status.player_name)
        self.install_handler.set_user_folder(user_folder)
        self.item_handler.set_user_folder(self.profile_folder())
        self.location_handler.set_user_folder(self.profile_folder())
        self.location_handler.set_tag(self.client_status.tag)
        self.storage_handler.set_user_folder(user_folder)
        self.storage_handler.set_tag(self.client_status.tag)
        self.storage_handler.set_player_name(self.client_status.player_name)

    def read_packet(self) -> Age2Packet:
        try:
            with open(self.profile_folder() + self.campaign_handler.active_file.read_file_name, "rb") as fp:
                return Age2Packet(fp)
        except Exception as ex:
            print(ex)
            return Age2Packet()

    def update_packet(self, new_pkt: Age2Packet) -> PacketStatus:
        status: PacketStatus
        
        if (not new_pkt.installed_version_matches()):
            status = PacketStatus.WRONG_VERSION
        elif (new_pkt.slot_id != self.client_status.slot_id):
            status = PacketStatus.WRONG_SLOT
        elif (not new_pkt.active):
            status = PacketStatus.INACTIVE
        elif (self.current_packet.current_ping_id == new_pkt.current_ping_id):
            status = PacketStatus.REPEAT
        elif (self.current_packet.latest_message_id != new_pkt.latest_message_id):
            status = PacketStatus.UPDATE
        elif (len(new_pkt.location_ids) != 0):
            status = PacketStatus.UPDATE
        else:
            status = PacketStatus.ACTIVE
        self.current_packet = new_pkt
        return status

    def clear_spent_state(self) -> bool:
        cleared = self.storage_handler.try_clear()
        self.client_interface.fetch_spent()
        if cleared:
            self.mercenary_handler.reset_used()
        return cleared

    def spent_items(self) -> set[int]:
        return self.storage_handler.spent_indices(len(self.client_status.unlocked_items))

    def spent_mercenaries(self) -> list[Age2ItemData]:
        unlocked = self.client_status.unlocked_items
        return [unlocked[index] for index in self.spent_items()
                if unlocked[index] in Items.SPENT_ON_USE_ITEMS]

    def unspent_index(self, item: Age2ItemData) -> int:
        spent = self.spent_items()
        for index, unlocked in enumerate(self.client_status.unlocked_items):
            if unlocked is item and index not in spent:
                return index
        return -1

    def reconcile_spent(self, server: int) -> SpentPush | None:
        return self.storage_handler.reconcile(
            server, len(self.client_status.unlocked_items))

    def sync_delivery(self, applied: int) -> None:
        if not self.storage_handler.is_up_to_date():
            return
        unlocked = self.client_status.unlocked_items
        self.storage_handler.try_flush()
        self.sync_mercenaries()
        delivered = self.item_handler.try_sync_delivered(unlocked, applied)
        if self.storage_handler.mark_spent(delivered):
            self.client_interface.on_item_spent(self.storage_handler.spent_mask())
        self.item_handler.try_write_to_file(self.spent_items())

    def sync_mercenaries(self) -> None:
        if not self.storage_handler.is_up_to_date():
            return
        self.mercenary_handler.try_sync_mercenaries(
            self.client_status.unlocked_items,
            self.spent_mercenaries(),
        )

    def sync_mercenary_completion(self, completed: int) -> None:
        mercenary = self.mercenary_handler.read_completion(
            completed, self.storage_handler.is_up_to_date())
        if mercenary is None:
            return
        index = self.unspent_index(mercenary)
        if index != -1 and self.storage_handler.mark_spent({index}):
            self.mercenary_handler.use_mercenary(mercenary)
            self.client_interface.on_item_spent(self.storage_handler.spent_mask())

    def profile_folder(self):
        return self.client_status.user_folder + AGE2_USER_PROFILE

    def flush_files(self) -> None:
        try:
            self.message_handler.try_flush_from_folder()
            self.mercenary_handler.try_flush_from_folder()
            self.campaign_handler.try_flush_from_folder()
            self.item_handler.try_flush_from_folder()
            self.location_handler.try_flush_from_folder()
            
            if os.path.exists(self.profile_folder() + "AP.xsdat"):
                os.remove(self.profile_folder() + "AP.xsdat")
            if os.path.exists(self.profile_folder() + "buildings.xsdat"):
                os.remove(self.profile_folder() + "buildings.xsdat")
            if os.path.exists(self.profile_folder() + "techs.xsdat"):
                os.remove(self.profile_folder() + "techs.xsdat")
            if os.path.exists(self.profile_folder() + "units.xsdat"):
                os.remove(self.profile_folder() + "units.xsdat")
        except Exception as ex:
            print(ex)

    def note_scenario_found(self) -> None:
        self.missing_since = 0.0
        self.reported_install_mismatch = False

    def report_install_mismatch_once(self) -> None:
        if self.install_handler.installing:
            self.missing_since = 0.0
            return
        if self.missing_since == 0.0:
            self.missing_since = time.monotonic()
            return
        if self.reported_install_mismatch:
            return
        if time.monotonic() - self.missing_since < MISSING_GRACE_SECONDS:
            return
        self.reported_install_mismatch = True
        try:
            present = {Identity.tag_of(name) for name in os.listdir(self.profile_folder())}
        except OSError as ex:
            logger.warning("Could not read the Age2 profile folder to check the install: %s", ex)
            return
        foreign = sorted(tag for tag in present if tag and tag != self.client_status.tag)
        if foreign:
            logger.error(
                "Found Age2 scenarios tagged %s in the profile folder; this slot expects %s. "
                "Those scenarios belong to a different seed or player slot -- install the files "
                "generated for this slot.", ", ".join(foreign), self.client_status.tag)

    def report_packet_mismatch_once(self, kind: str, message: str) -> None:
        if self.reported_packet_mismatch == kind:
            return
        self.reported_packet_mismatch = kind
        logger.error(message)

    def seed_halves(self) -> tuple[int, int]:
        tag = self.client_status.tag
        if not tag:
            return SlotData.UNSET, SlotData.UNSET
        return SlotData.seed_halves(tag)

    def refuse_scenario(self, scenario_id: int) -> None:
        try:
            with open(self.profile_folder() + "AP.xsdat", "wb") as fp:
                XsdatFile.write_int(fp, -scenario_id)
        except Exception as ex:
            logger.warning("Could not tell the game its scenario is not unlocked: %s", ex)

    def ping_game(self) -> None:
        send_locations = self.location_handler.are_locations_sending(
            self.current_packet.location_ids)
        try:
            with open(self.profile_folder() + "AP.xsdat", "wb") as fp:
                XsdatFile.write_int(fp, self.current_packet.scenario_id)
                XsdatFile.write_int(fp, self.current_packet.current_ping_id)
                XsdatFile.write_int(fp, AP_WORLD_VERSION.major)
                XsdatFile.write_int(fp, AP_WORLD_VERSION.minor)
                XsdatFile.write_int(fp, self.client_status.slot_id)
                high, low = self.seed_halves()
                XsdatFile.write_int(fp, high)
                XsdatFile.write_int(fp, low)
                XsdatFile.write_bool(fp, self.item_handler.in_flight()) # Send Items
                XsdatFile.write_bool(fp, send_locations) # Free Locations
                XsdatFile.write_bool(fp, self.mercenary_handler.queue_serial()
                                     != self.current_packet.acked_queue_serial) # Send Mercenaries
                XsdatFile.write_bool(fp, self.message_handler.is_message_sending()) # Send Messages
                XsdatFile.write_bool(fp, self.campaign_handler.active_file.current_scenario.completed)
                XsdatFile.write_int(fp, self.mercenary_handler.ack()) # Ack mercenary
            self.location_handler.mark_locations_sent()
        except Exception as ex:
            self.packet_folder.report_write_failure("AP.xsdat", ex)

async def short_sleep() -> None:
    await asyncio.sleep(0.5)


async def long_sleep() -> None:
    await asyncio.sleep(2)


async def status_loop(ctx: Age2GameContext):
    while ctx.running:
        try:
            await status_tick(ctx)
        except Exception as ex:
            logger.exception("The game loop hit an error, continuing: %s", ex)
            await long_sleep()


async def status_tick(ctx: Age2GameContext) -> None:
    # Sync files that are scenario-agnostic before connection.
    ctx.campaign_handler.sync_unlocked(ctx.client_status.unlocked_items)
    ctx.location_handler.try_sync_checked_locations(ctx.client_status.checked_locations)
    ctx.building_handler.try_sync_buildings(ctx.client_status.unlocked_items)
    ctx.tech_handler.try_sync_techs(ctx.client_status.unlocked_items)
    ctx.unit_handler.try_sync_units(ctx.client_status.unlocked_items)
    ctx.sync_mercenaries()
    ctx.message_handler.try_write_to_folder()
    
    # Check all unlocked scenarios every 2 seconds to find active scenario.
    if not ctx.campaign_handler.active_file:
        ctx.campaign_handler.find_active_campaign()
        if not ctx.campaign_handler.has_active_scenario():
            ctx.campaign_handler.find_active_scenario()
            if not ctx.campaign_handler.has_active_scenario():
                refused = ctx.campaign_handler.refused
                if refused is not None:
                    ctx.note_scenario_found()
                    ctx.refuse_scenario(refused.data.id)
                else:
                    ctx.report_install_mismatch_once()
                await long_sleep()
                return
            else:
                ctx.note_scenario_found()
                logger.info("Connected!")
        else:
            ctx.note_scenario_found()
            logger.info("Connected!")
    
    if ctx.packet_repeat_count > 0 and ctx.campaign_handler.find_live_scenario():
        logger.info("The game is running %s now. Following it.",
                    ctx.campaign_handler.active_file.current_scenario.data.scenario_name)
        ctx.flush_files()
        ctx.packet_repeat_count = 0
        ctx.paused = False
        return
    
    packet: Age2Packet
    try:
        packet = ctx.read_packet()
    except Exception as ex:
        logger.exception(ex)
        await long_sleep()
        return
    
    # Improper read. Ping is never -1
    if packet.current_ping_id == -1:
        await short_sleep()
        return
    
    packetStatus = ctx.update_packet(packet)
    
    if packet.scenario_id != ctx.campaign_handler.active_file.current_scenario.data.id:
        logger.info("The game has switched scenarios. Deactivating connection to old scenario.")
        ctx.flush_files()
        ctx.campaign_handler.deactivate_scenario()
        return
    
    if packetStatus == PacketStatus.REPEAT:
        ctx.packet_repeat_count += 1
    
        if ctx.packet_repeat_count == 10:
            logger.info("The current scenario has stopped sending signals for 5 seconds. The game may be paused.")
            ctx.campaign_handler.deactivate_scenario()
            ctx.paused = True
        
        await short_sleep()
        return
    else:
        ctx.packet_repeat_count = 0
        ctx.paused = False
        ctx.reported_packet_mismatch = ''
        
    if packetStatus == PacketStatus.INACTIVE:
        logger.info("The Current Scenario is no longer active.")
        ctx.campaign_handler.deactivate_scenario()
        await long_sleep()
        return
    if packetStatus == PacketStatus.WRONG_VERSION:
        ctx.report_packet_mismatch_once(
            "version",
            f"The Age2 files in your user folder are version "
            f"{packet.installed_version().as_simple_string()}, but this client is "
            f"{AP_WORLD_VERSION.as_simple_string()}. Reinstall the Ageipelago files.")
        ctx.campaign_handler.deactivate_scenario()
        await long_sleep()
        return
    if packetStatus == PacketStatus.WRONG_SLOT:
        ctx.report_packet_mismatch_once(
            "slot",
            f"This scenario was generated for slot {packet.slot_id}, but this client is slot "
            f"{ctx.client_status.slot_id}. Those files belong to a different player -- they were "
            "renamed or copied from another slot install.")
        ctx.campaign_handler.deactivate_scenario()
        await long_sleep()
        return
    if packetStatus == PacketStatus.UPDATE:
        ctx.client_interface.on_location_received(ctx.current_packet.location_ids)
        for location_id in ctx.current_packet.location_ids:
            ctx.client_status.checked_locations.add(location_id)
        
    if packetStatus == PacketStatus.ACTIVE:
        pass
    
    ctx.sync_delivery(packet.applied_item_count)
    ctx.location_handler.confirm_checked_locations(packet.checked_locations_count)

    ctx.message_handler.confirm_messages_recieved(packet.latest_message_id)
    
    if packet.completed == True and not ctx.campaign_handler.is_active_scenario_complete():
        ctx.campaign_handler.complete_active_scenario()
        ctx.client_interface.on_scenario_completion(
            ctx.campaign_handler.active_file.current_scenario.data)

    ctx.sync_mercenary_completion(packet.completed_mercenary_id)

    ctx.ping_game()
    if ctx.campaign_handler.check_victory() and not ctx.client_status.finished_game:
        ctx.client_interface.on_goal()
        ctx.client_status.finished_game = True
    await short_sleep()