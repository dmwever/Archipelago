
import enum
from .Scenarios import Age2ScenarioData

class Age2LocationType(enum.Flag):
    VICTORY = enum.auto()
    OBJECTIVE = enum.auto()
    OBJECTIVE_SCENARIO_COLLECTION = enum.auto()
    OBJECTIVE_BRANCHING_ALL = enum.auto()
    OBJECTIVE_BRANCHING_ANY = enum.auto()
    SIDE_QUEST = enum.auto()

class Age2ScenarioLocationData(enum.IntEnum):
    
    def __new__(cls, id: int, *args, **kwargs):
        value = id
        obj = int.__new__(cls, value)
        obj._value_ = value
        return obj

    def __init__(
        self, id: int, location_name: str, scenario: Age2ScenarioData, type: Age2LocationType,
        trigger_call: str = '', vanilla_item: str = ''
    ) -> None:
        self.id = id
        self.location_name = location_name
        self.scenario = scenario
        self.type = type
        self.trigger_call = trigger_call
        self.vanilla_item = vanilla_item
    
    def global_name(self) -> str:
        return self.location_name
    
    #Attila specific locations
    ATT1_VICTORY =                      10100, "The Scourge of God: Victory",                               Age2ScenarioData.AP_ATTILA_1, Age2LocationType.VICTORY
    ATT1_UNITE_THE_HUNS =               10101, "Unite the Huns Under Attila",           Age2ScenarioData.AP_ATTILA_1, Age2LocationType.OBJECTIVE
    ATT1_FREE_VILLAGERS =               10102, "Free the Villagers From Rome",          Age2ScenarioData.AP_ATTILA_1, Age2LocationType.SIDE_QUEST
    ATT1_RESOLVE_SCOUT_ANY =            10103, "Free or Kill the Scythian Scout",       Age2ScenarioData.AP_ATTILA_1, Age2LocationType.OBJECTIVE_BRANCHING_ANY, 'ResolveScoutAny'
    ATT1_CAPTURE_HORSES_CAMP =          10104, "Capture Bleda's Horses",                Age2ScenarioData.AP_ATTILA_1, Age2LocationType.SIDE_QUEST
    ATT1_CAPTURE_HORSE_RUINS =          10105, "Capture Horse at Ruins",                Age2ScenarioData.AP_ATTILA_1, Age2LocationType.SIDE_QUEST
    ATT1_CAPTURE_HORSES_LUMBER =        10106, "Capture Horses Near Lumber",            Age2ScenarioData.AP_ATTILA_1, Age2LocationType.SIDE_QUEST
    ATT1_CAPTURE_HORSES_BEHIND_BASE =   10107, "Capture Horses Behind Base",            Age2ScenarioData.AP_ATTILA_1, Age2LocationType.SIDE_QUEST
    ATT1_CAPTURE_HORSES_WEST =          10108, "Capture Horses to the West",            Age2ScenarioData.AP_ATTILA_1, Age2LocationType.SIDE_QUEST
    ATT1_CAPTURE_HORSES_ROMAN =         10109, "Capture Horses Near the Roman Base",    Age2ScenarioData.AP_ATTILA_1, Age2LocationType.SIDE_QUEST
    ATT1_KILL_THE_BOAR =                10110, "Kill the Iron Boar",                    Age2ScenarioData.AP_ATTILA_1, Age2LocationType.OBJECTIVE_BRANCHING_ALL, 'KillTheBoar'
    ATT1_BETRAY_BLEDA =                 10111, "Betray Bleda",                          Age2ScenarioData.AP_ATTILA_1, Age2LocationType.OBJECTIVE_BRANCHING_ALL, 'BetrayBleda'
    ATT1_BLOW_BLEDA_OFF =               10112, "Refuse Bleda's Challenge",              Age2ScenarioData.AP_ATTILA_1, Age2LocationType.OBJECTIVE_BRANCHING_ALL, 'BlowBledaOff'
    ATT1_FREE_SCOUT =                   10113, "Free the Scythian Scout",               Age2ScenarioData.AP_ATTILA_1, Age2LocationType.OBJECTIVE_BRANCHING_ALL, 'FreeScout'
    ATT1_KILL_SCOUT =                   10114, "Kill the Scythian Scout",               Age2ScenarioData.AP_ATTILA_1, Age2LocationType.OBJECTIVE_BRANCHING_ALL, 'KillScout'
    ATT1_GIVE_HORSES =                  10115, "Give Scythia 10 Horses",                Age2ScenarioData.AP_ATTILA_1, Age2LocationType.SIDE_QUEST
    ATT1_DEFEAT_FIRST_PLAYER =          10116, "Defeat One Player",                     Age2ScenarioData.AP_ATTILA_1, Age2LocationType.OBJECTIVE
    
    ATT2_VICTORY =          10200, "The Great Ride: Victory",                            Age2ScenarioData.AP_ATTILA_2, Age2LocationType.VICTORY
    ATT2_RED_TC =           10201, "Destroy the Red Town Center",        Age2ScenarioData.AP_ATTILA_2, Age2LocationType.SIDE_QUEST
    ATT2_GREEN_LUMBER =     10202, "Destroy the Green Lumber Camp",      Age2ScenarioData.AP_ATTILA_2, Age2LocationType.SIDE_QUEST
    ATT2_PURPLE_VILS =      10203, "Destroy the Purple Houses",          Age2ScenarioData.AP_ATTILA_2, Age2LocationType.SIDE_QUEST
    ATT2_GREY_MINING =      10204, "Destroy the Grey Mining Camps",      Age2ScenarioData.AP_ATTILA_2, Age2LocationType.SIDE_QUEST
    ATT2_CYAN_TC_CASTLE =   10205, "Destroy Cyan's Town Center and Castle", Age2ScenarioData.AP_ATTILA_2, Age2LocationType.SIDE_QUEST
    ATT2_SCYTHIAN_VILS =    10206, "Give 6 Villagers to the Scythians",  Age2ScenarioData.AP_ATTILA_2, Age2LocationType.SIDE_QUEST
    ATT2_BUILD_TC =         10207, "Build a Town Center",                Age2ScenarioData.AP_ATTILA_2, Age2LocationType.OBJECTIVE
    ATT2_BEAT_THE_ROMANS =  10208, "Beat the Romans",                    Age2ScenarioData.AP_ATTILA_2, Age2LocationType.OBJECTIVE
    
    ATT3_VICTORY =              10300, "The Walls of Constantinople: Victory",                           Age2ScenarioData.AP_ATTILA_3, Age2LocationType.VICTORY
    ATT3_GREEN_DOCK_NORTH =     10301, "Destroy Green's Northern Dock",    Age2ScenarioData.AP_ATTILA_3, Age2LocationType.OBJECTIVE_SCENARIO_COLLECTION
    ATT3_GREEN_DOCK_SOUTH =     10302, "Destroy Green's Southern Dock",    Age2ScenarioData.AP_ATTILA_3, Age2LocationType.OBJECTIVE_SCENARIO_COLLECTION
    ATT3_FIND_GOLD =            10303, "Find Gold",                         Age2ScenarioData.AP_ATTILA_3, Age2LocationType.OBJECTIVE_SCENARIO_COLLECTION
    ATT3_GREEN_TC =             10304, "Destroy Green's Town Center",       Age2ScenarioData.AP_ATTILA_3, Age2LocationType.OBJECTIVE_SCENARIO_COLLECTION
    ATT3_BLUE_DOCK_NORTH =      10305, "Destroy Blue's Northern Dock",      Age2ScenarioData.AP_ATTILA_3, Age2LocationType.OBJECTIVE_SCENARIO_COLLECTION
    ATT3_BLUE_DOCKS_SOUTH =     10306, "Destroy Blue's Southern Docks",     Age2ScenarioData.AP_ATTILA_3, Age2LocationType.OBJECTIVE_SCENARIO_COLLECTION
    ATT3_BUILD_CASTLE =         10307, "Build a Castle",                    Age2ScenarioData.AP_ATTILA_3, Age2LocationType.OBJECTIVE_SCENARIO_COLLECTION
    ATT3_RED_TRADE_CARTS =      10308, "Destroy Red's Trade Carts",         Age2ScenarioData.AP_ATTILA_3, Age2LocationType.OBJECTIVE_SCENARIO_COLLECTION
    ATT3_RED_TC =               10309, "Destroy Red's Town Center",         Age2ScenarioData.AP_ATTILA_3, Age2LocationType.OBJECTIVE_SCENARIO_COLLECTION
    ATT3_BLUE_COGS =            10310, "Destroy Blue's Trade Cogs",         Age2ScenarioData.AP_ATTILA_3, Age2LocationType.OBJECTIVE_SCENARIO_COLLECTION
    ATT3_RED_DOCK =             10311, "Destroy Red's Dock",                Age2ScenarioData.AP_ATTILA_3, Age2LocationType.OBJECTIVE_SCENARIO_COLLECTION
    ATT3_RED_MARKET =           10312, "Destroy Red's Market",              Age2ScenarioData.AP_ATTILA_3, Age2LocationType.OBJECTIVE_SCENARIO_COLLECTION
    ATT3_THREATEN_WONDER =      10313, "Threaten Wonder",                   Age2ScenarioData.AP_ATTILA_3, Age2LocationType.OBJECTIVE_SCENARIO_COLLECTION
    ATT3_DESTROY_WONDER =       10314, "Destroy Wonder",                    Age2ScenarioData.AP_ATTILA_3, Age2LocationType.OBJECTIVE_SCENARIO_COLLECTION
    ATT3_BLUE_MONASTERY =       10315, "Destroy Blue's Monastery",          Age2ScenarioData.AP_ATTILA_3, Age2LocationType.OBJECTIVE_SCENARIO_COLLECTION
    
    ATT4_VICTORY =                      10400, "A Barbarian Betrothal: Victory",                       Age2ScenarioData.AP_ATTILA_4, Age2LocationType.VICTORY
    ATT4_DEFEAT_BURGUNDY_ALL =          10401, "Defeat Burgundy",               Age2ScenarioData.AP_ATTILA_4, Age2LocationType.OBJECTIVE_BRANCHING_ALL, 'DefeatBurgundyAll'
    ATT4_DEFEAT_METZ =                  10402, "Defeat Metz",                   Age2ScenarioData.AP_ATTILA_4, Age2LocationType.OBJECTIVE
    ATT4_DEFEAT_ORLEANS =               10403, "Defeat Orleans",                Age2ScenarioData.AP_ATTILA_4, Age2LocationType.OBJECTIVE
    ATT4_DEFEAT_ROMAN_ARMY =            10404, "Defeat the Roman Army",         Age2ScenarioData.AP_ATTILA_4, Age2LocationType.OBJECTIVE
    ATT4_TRIBUTE_BURGUNDY_ALL =         10405, "Tribute 500 Gold to Burgundy",  Age2ScenarioData.AP_ATTILA_4, Age2LocationType.OBJECTIVE_BRANCHING_ALL, 'TributeBurgundyAll'
    ATT4_CASTLE_BURGUNDY_ALL =          10406, "Build a Castle for Burgundy",   Age2ScenarioData.AP_ATTILA_4, Age2LocationType.OBJECTIVE_BRANCHING_ALL, 'CastleBurgundyAll'
    ATT4_DEFEAT_OR_ALLY_BURGUNDY_ANY =  10407, "Defeat or Ally Burgundy",       Age2ScenarioData.AP_ATTILA_4, Age2LocationType.OBJECTIVE_BRANCHING_ANY, 'DefeatOrAllyBurgundyAny'
    
    ATT5_VICTORY =          10500, "The Catalunian Fields: Victory",                  Age2ScenarioData.AP_ATTILA_5, Age2LocationType.VICTORY
    ATT5_DEFEAT_ROMANS =    10501, "Defeat the Romans",        Age2ScenarioData.AP_ATTILA_5, Age2LocationType.OBJECTIVE
    ATT5_DEFEAT_VISIGOTHS = 10502, "Defeat the Visigoths",     Age2ScenarioData.AP_ATTILA_5, Age2LocationType.OBJECTIVE
    ATT5_DEFEAT_ALANS =     10503, "Defeat the Alans",         Age2ScenarioData.AP_ATTILA_5, Age2LocationType.OBJECTIVE
    
    ATT6_VICTORY =                  10600, "The Fall of Rome: Victory",                                   Age2ScenarioData.AP_ATTILA_6, Age2LocationType.VICTORY
    ATT6_DEFEAT_PATAVIUM =          10601, "Defeat Patavium",                           Age2ScenarioData.AP_ATTILA_6, Age2LocationType.OBJECTIVE
    ATT6_DEFEAT_MEDIOLANUM =        10602, "Defeat Mediolanum",                         Age2ScenarioData.AP_ATTILA_6, Age2LocationType.OBJECTIVE
    ATT6_DEFEAT_AQUILEIA =          10603, "Defeat Aquileia",                           Age2ScenarioData.AP_ATTILA_6, Age2LocationType.OBJECTIVE
    ATT6_DEFEAT_VERONA =            10604, "Defeat Verona",                             Age2ScenarioData.AP_ATTILA_6, Age2LocationType.OBJECTIVE
    ATT6_DEFEAT_THE_ITALIANS =      10605, "Defeat all four Italians",                  Age2ScenarioData.AP_ATTILA_6, Age2LocationType.OBJECTIVE
    ATT6_MEET_THE_POPE =            10606, "Bring Attila to Rome",                      Age2ScenarioData.AP_ATTILA_6, Age2LocationType.OBJECTIVE
    ATT6_DESTROY_PURPLE_WONDER =    10607, "Prevent or Destroy Purple's First Wonder",  Age2ScenarioData.AP_ATTILA_6, Age2LocationType.OBJECTIVE
    ATT6_DESTROY_GREEN_WONDER =     10608, "Prevent or Destroy Green's Wonder",         Age2ScenarioData.AP_ATTILA_6, Age2LocationType.OBJECTIVE
    ATT6_DESTROY_RED_WONDER =       10609, "Prevent or Destroy Red's Wonder",           Age2ScenarioData.AP_ATTILA_6, Age2LocationType.OBJECTIVE
    ATT6_DESTROY_ORANGE_WONDER =    10610, "Prevent or Destroy Orange's Wonder",        Age2ScenarioData.AP_ATTILA_6, Age2LocationType.OBJECTIVE
    ATT6_DESTROY_PURPLE_WONDER_2 =  10611, "Prevent or Destroy Purple's Second Wonder", Age2ScenarioData.AP_ATTILA_6, Age2LocationType.OBJECTIVE
    
    JOAN1_VICTORY =                 20100, "An Unlikely Messiah: Victory",                                   Age2ScenarioData.AP_JOAN_1, Age2LocationType.VICTORY
    JOAN1_SWORDSMEN =               20101, "Get Swordsmen to Join",                     Age2ScenarioData.AP_JOAN_1, Age2LocationType.SIDE_QUEST
    JOAN1_CROSSBOWS =               20102, "Get Crossbows to Join",                     Age2ScenarioData.AP_JOAN_1, Age2LocationType.SIDE_QUEST
    JOAN1_VENISON =                 20103, "Find Bertrand Some Venison",                Age2ScenarioData.AP_JOAN_1, Age2LocationType.SIDE_QUEST
    JOAN1_RAM =                     20104, "Find the Battering Ram",                    Age2ScenarioData.AP_JOAN_1, Age2LocationType.SIDE_QUEST
    JOAN1_DOCK =                    20105, "Find the Dock for the River Crossing",      Age2ScenarioData.AP_JOAN_1, Age2LocationType.OBJECTIVE
    JOAN1_RECRUITS =                20106, "Find Recruits Across the River",            Age2ScenarioData.AP_JOAN_1, Age2LocationType.OBJECTIVE
    JOAN1_SOUTH_HIGHWAYMEN =        20107, "Defeat the Highwaymen South of Burgundy",   Age2ScenarioData.AP_JOAN_1, Age2LocationType.SIDE_QUEST
    JOAN1_EAST_HIGHWAYMEN =         20108, "Defeat the Highwaymen East of Burgundy",    Age2ScenarioData.AP_JOAN_1, Age2LocationType.SIDE_QUEST
    JOAN1_RIVER_HIGHWAYMEN =        20109, "Defeat the Highwaymen Across the River",    Age2ScenarioData.AP_JOAN_1, Age2LocationType.SIDE_QUEST
    JOAN1_RIVER_BURGUNDIANS =       20110, "Defeat the Burgundians Across the River",   Age2ScenarioData.AP_JOAN_1, Age2LocationType.SIDE_QUEST
    JOAN1_BREAK_INTO_BURGUNDY =     20111, "Break through the Burgundian Town",         Age2ScenarioData.AP_JOAN_1, Age2LocationType.OBJECTIVE

    JOAN2_VICTORY =                 20200, "The Maid of Orleans: Victory",                                   Age2ScenarioData.AP_JOAN_2, Age2LocationType.VICTORY
    JOAN2_REACH_BLOIS =             20201, "Reach Blois",                               Age2ScenarioData.AP_JOAN_2, Age2LocationType.OBJECTIVE
    JOAN2_FIND_DOCK =               20202, "Find Dock for Crossing",                    Age2ScenarioData.AP_JOAN_2, Age2LocationType.SIDE_QUEST
    JOAN2_DEFEAT_BURGUNDY_BLOIS =   20203, "Defeat Burgundians at Blois",               Age2ScenarioData.AP_JOAN_2, Age2LocationType.SIDE_QUEST
    JOAN2_CONQUER_BRIDGE =          20204, "Defeat Burgundians at the Bridge",          Age2ScenarioData.AP_JOAN_2, Age2LocationType.SIDE_QUEST
    JOAN2_BRING_JOAN_TO_ORLEANS =   20205, "Bring Joan to Orleans",                     Age2ScenarioData.AP_JOAN_2, Age2LocationType.OBJECTIVE
    JOAN2_BRING_CARTS_TO_ORLEANS =  20206, "Bring 6 Trade Carts to Orleans",            Age2ScenarioData.AP_JOAN_2, Age2LocationType.OBJECTIVE
    JOAN2_FIND_FARMING_VILLAGE =    20207, "Find the Farming Village",                  Age2ScenarioData.AP_JOAN_2, Age2LocationType.SIDE_QUEST
    JOAN2_NORTHEAST_CASTLE =        20208, "Destroy Northeast English Castle",          Age2ScenarioData.AP_JOAN_2, Age2LocationType.OBJECTIVE_BRANCHING_ALL, 'NortheastCastle'
    JOAN2_NORTHWEST_CASTLE =        20209, "Destroy Northwest English Castle",          Age2ScenarioData.AP_JOAN_2, Age2LocationType.OBJECTIVE_BRANCHING_ALL, 'NorthwestCastle'
    JOAN2_SOUTHEAST_CASTLE =        20210, "Destroy Southeast English Castle",          Age2ScenarioData.AP_JOAN_2, Age2LocationType.OBJECTIVE_BRANCHING_ALL, 'SoutheastCastle'
    JOAN2_SOUTHWEST_CASTLE =        20211, "Destroy Southwest English Castle",          Age2ScenarioData.AP_JOAN_2, Age2LocationType.OBJECTIVE_BRANCHING_ALL, 'SouthwestCastle'
    
    JOAN3_VICTORY =                 20300, "The Cleansing of the Loire: Victory",                                   Age2ScenarioData.AP_JOAN_3, Age2LocationType.VICTORY
    JOAN3_FIND_SHIPS =              20301, "Find Ships for Crossing",                   Age2ScenarioData.AP_JOAN_3, Age2LocationType.SIDE_QUEST
    JOAN3_SLAY_FASTOLF =            20302, "Slay Fastoff",                              Age2ScenarioData.AP_JOAN_3, Age2LocationType.SIDE_QUEST
    JOAN3_DESTROY_ONE_CASTLE =      20303, "Destroy One Castle",                        Age2ScenarioData.AP_JOAN_3, Age2LocationType.OBJECTIVE_BRANCHING_ANY, 'DestroyOneCastle'
    JOAN3_DESTROY_TWO_CASTLES =     20304, "Destroy Two Castles",                       Age2ScenarioData.AP_JOAN_3, Age2LocationType.OBJECTIVE_BRANCHING_ANY, 'DestroyTwoCastles'
    JOAN3_DESTROY_LEFT_CASTLE =     20305, "Destroy Leftmost Castle",                   Age2ScenarioData.AP_JOAN_3, Age2LocationType.OBJECTIVE_BRANCHING_ALL, 'DestroyLeftCastle'
    JOAN3_DESTROY_CENTRAL_CASTLE =  20306, "Destroy Central Castle",                    Age2ScenarioData.AP_JOAN_3, Age2LocationType.OBJECTIVE_BRANCHING_ALL, 'DestroyCentralCastle'
    JOAN3_DESTROY_RIGHT_CASTLE =    20307, "Destroy Rightmost Castle",                  Age2ScenarioData.AP_JOAN_3, Age2LocationType.OBJECTIVE_BRANCHING_ALL, 'DestroyRightCastle'
    JOAN3_DESTROY_REAR_CASTLE =     20308, "Destroy Rear Castle",                       Age2ScenarioData.AP_JOAN_3, Age2LocationType.OBJECTIVE_BRANCHING_ALL, 'DestroyRearCastle'

    JOAN4_VICTORY =                 20400, "The Rising: Victory",                                   Age2ScenarioData.AP_JOAN_4, Age2LocationType.VICTORY
    JOAN4_DEFEAT_ENGLISH_GUARDS =   20401, "Defeat the English Guards",                 Age2ScenarioData.AP_JOAN_4, Age2LocationType.SIDE_QUEST
    JOAN4_REACH_BASE =              20402, "Locate the French Camp",                    Age2ScenarioData.AP_JOAN_4, Age2LocationType.OBJECTIVE
    JOAN4_DESTROY_TROYES_TC =       20403, "Destroy Troyes' Town Center",               Age2ScenarioData.AP_JOAN_4, Age2LocationType.OBJECTIVE
    JOAN4_DESTROY_CHALONS_TC =      20404, "Destroy Chalons' Town Center",              Age2ScenarioData.AP_JOAN_4, Age2LocationType.OBJECTIVE
    JOAN4_DESTROY_RHEIMS_TC =       20405, "Destroy Rheims' Town Center",               Age2ScenarioData.AP_JOAN_4, Age2LocationType.OBJECTIVE
    
    JOAN5_VICTORY =                 20500, "The Siege of Paris: Victory",                                   Age2ScenarioData.AP_JOAN_5, Age2LocationType.VICTORY
    JOAN5_REFUGEE_1 =               20501, "Rescue Refugee 1",                          Age2ScenarioData.AP_JOAN_5, Age2LocationType.OBJECTIVE
    JOAN5_REFUGEE_2 =               20502, "Rescue Refugee 2",                          Age2ScenarioData.AP_JOAN_5, Age2LocationType.OBJECTIVE
    JOAN5_REFUGEE_3 =               20503, "Rescue Refugee 3",                          Age2ScenarioData.AP_JOAN_5, Age2LocationType.OBJECTIVE
    JOAN5_REFUGEE_4 =               20504, "Rescue Refugee 4",                          Age2ScenarioData.AP_JOAN_5, Age2LocationType.OBJECTIVE
    JOAN5_REFUGEE_5 =               20505, "Rescue Refugee 5",                          Age2ScenarioData.AP_JOAN_5, Age2LocationType.OBJECTIVE
    JOAN5_REFUGEE_6 =               20506, "Rescue Refugee 6",                          Age2ScenarioData.AP_JOAN_5, Age2LocationType.OBJECTIVE
    JOAN5_REFUGEE_7 =               20507, "Rescue Refugee 7",                          Age2ScenarioData.AP_JOAN_5, Age2LocationType.OBJECTIVE
    JOAN5_REFUGEE_8 =               20508, "Rescue Refugee 8",                          Age2ScenarioData.AP_JOAN_5, Age2LocationType.OBJECTIVE
    JOAN5_REFUGEE_9 =               20509, "Rescue Refugee 9",                          Age2ScenarioData.AP_JOAN_5, Age2LocationType.OBJECTIVE
    JOAN5_REFUGEE_10 =              20510, "Rescue Refugee 10",                         Age2ScenarioData.AP_JOAN_5, Age2LocationType.OBJECTIVE
    JOAN5_LOYALISTS =               20511, "Find Loyalist Soldiers",                    Age2ScenarioData.AP_JOAN_5, Age2LocationType.OBJECTIVE
    JOAN5_RENDEZVOUS =              20512, "Meet the King's Reinforcements",            Age2ScenarioData.AP_JOAN_5, Age2LocationType.OBJECTIVE
    JOAN5_ESCORT_JOAN =             20513, "Escort Joan to Compiègne",                  Age2ScenarioData.AP_JOAN_5, Age2LocationType.OBJECTIVE
    JOAN5_ESCORT_REFUGEES =         20514, "Escort 6 Refugees to Compiègne",            Age2ScenarioData.AP_JOAN_5, Age2LocationType.OBJECTIVE
    
    JOAN6_VICTORY =                 20600, "A Perfect Martyr: Victory",                                   Age2ScenarioData.AP_JOAN_6, Age2LocationType.VICTORY
    JOAN6_LA_HIRE =                 20601, "Meet with the Longswordsman",               Age2ScenarioData.AP_JOAN_6, Age2LocationType.OBJECTIVE
    JOAN6_FRENCH_ARMY =             20602, "Locate the French Army",                    Age2ScenarioData.AP_JOAN_6, Age2LocationType.OBJECTIVE
    JOAN6_FRENCH_ARTILLERY =        20603, "Locate the French Artillery",               Age2ScenarioData.AP_JOAN_6, Age2LocationType.OBJECTIVE
    JOAN6_BURGUNDIAN_TOWN =         20604, "Capture the Burgundian Town",               Age2ScenarioData.AP_JOAN_6, Age2LocationType.SIDE_QUEST

    GEN1_VICTORY =                  30100, "Crucible: Victory",                                   Age2ScenarioData.AP_GENGHIS_1, Age2LocationType.VICTORY
    GEN1_RECRUIT_ONE_TRIBE =        30101, "Recruit One Tribe",                         Age2ScenarioData.AP_GENGHIS_1, Age2LocationType.OBJECTIVE_BRANCHING_ANY, 'RecruitOneTribe'
    GEN1_RECRUIT_TWO_TRIBES =       30102, "Recruit Two Tribes",                        Age2ScenarioData.AP_GENGHIS_1, Age2LocationType.OBJECTIVE_BRANCHING_ANY, 'RecruitTwoTribes'
    GEN1_RECRUIT_THREE_TRIBES =     30103, "Recruit Three Tribes",                      Age2ScenarioData.AP_GENGHIS_1, Age2LocationType.OBJECTIVE_BRANCHING_ANY, 'RecruitThreeTribes'
    GEN1_ANY_RELIC =                30104, "Pick Up Any Relic",                         Age2ScenarioData.AP_GENGHIS_1, Age2LocationType.OBJECTIVE_BRANCHING_ANY, 'AnyRelic'
    GEN1_RECRUIT_KEREYIDS =         30105, "Recruit the Kereyids",                      Age2ScenarioData.AP_GENGHIS_1, Age2LocationType.OBJECTIVE_BRANCHING_ALL, 'RecruitBlue'
    GEN1_RECRUIT_TAYICHIUDS =       30106, "Recruit the Tayichi'uds",                   Age2ScenarioData.AP_GENGHIS_1, Age2LocationType.OBJECTIVE_BRANCHING_ALL, 'RecruitPurple'
    GEN1_RECRUIT_UNGIRRADS =        30107, "Recruit the Ungirrads",                     Age2ScenarioData.AP_GENGHIS_1, Age2LocationType.OBJECTIVE_BRANCHING_ALL, 'RecruitGrey'
    GEN1_RECRUIT_NAIMAN =           30108, "Recruit the Naiman",                        Age2ScenarioData.AP_GENGHIS_1, Age2LocationType.OBJECTIVE_BRANCHING_ALL, 'RecruitGreen'
    GEN1_RECRUIT_UIGHURS =          30109, "Recruit the Uighurs",                       Age2ScenarioData.AP_GENGHIS_1, Age2LocationType.OBJECTIVE_BRANCHING_ALL, 'RecruitCyan'
    GEN1_RELIC_RED_MONASTERY =      30110, "Pick Up the Relic at the Red Monastery",    Age2ScenarioData.AP_GENGHIS_1, Age2LocationType.OBJECTIVE_BRANCHING_ALL, 'RedMonasteryRelic'
    GEN1_RELIC_WOLF =               30111, "Pick Up the Relic Surrounded by Wolves",    Age2ScenarioData.AP_GENGHIS_1, Age2LocationType.OBJECTIVE_BRANCHING_ALL, 'WolfRelic'
    GEN1_RELIC_PALISADED =          30112, "Pick Up the Heavily Defended Relic",        Age2ScenarioData.AP_GENGHIS_1, Age2LocationType.OBJECTIVE_BRANCHING_ALL, 'PalisadedRelic'
    GEN1_FLOCK_BY_BLUE_1 =          30113, "Find the Flock Near Blue 1",                Age2ScenarioData.AP_GENGHIS_1, Age2LocationType.SIDE_QUEST
    GEN1_FLOCK_BY_BLUE_2 =          30114, "Find the Flock Near Blue 2",                Age2ScenarioData.AP_GENGHIS_1, Age2LocationType.SIDE_QUEST
    GEN1_FLOCK_BY_BLUE_3 =          30115, "Find the Flock Near Blue 3",                Age2ScenarioData.AP_GENGHIS_1, Age2LocationType.SIDE_QUEST
    GEN1_KARA_KHITAI_HERD =         30116, "Steal the Kara-Khitai Herd",                Age2ScenarioData.AP_GENGHIS_1, Age2LocationType.SIDE_QUEST
    GEN1_FLOCK_BY_GREY =            30117, "Find the Flock by Grey",                    Age2ScenarioData.AP_GENGHIS_1, Age2LocationType.SIDE_QUEST
    GEN1_FLOCK_OPEN_STEPPE =        30118, "Find the Flock in the Open Steppe",         Age2ScenarioData.AP_GENGHIS_1, Age2LocationType.SIDE_QUEST
    GEN1_FLOCK_RED_MONASTERY =      30119, "Find the Flock by the Red Monastery",       Age2ScenarioData.AP_GENGHIS_1, Age2LocationType.SIDE_QUEST
    GEN1_FLOCK_BY_GREEN =           30120, "Find the Flock by Green",                   Age2ScenarioData.AP_GENGHIS_1, Age2LocationType.SIDE_QUEST
    GEN1_FLOCK_SOUTHEAST =          30121, "Find the Southeast Flock",                  Age2ScenarioData.AP_GENGHIS_1, Age2LocationType.SIDE_QUEST
    GEN1_FLOCK_BY_PURPLE =          30122, "Find the Flock by Purple",                  Age2ScenarioData.AP_GENGHIS_1, Age2LocationType.SIDE_QUEST
    
    GEN2_VICTORY =                  30200, "A Life of Revenge: Victory",                                   Age2ScenarioData.AP_GENGHIS_2, Age2LocationType.VICTORY
    GEN2_KUSHLUK_FLEES =            30201, "Make Kushluk Flee",                         Age2ScenarioData.AP_GENGHIS_2, Age2LocationType.OBJECTIVE
    GEN2_TAYICHIUD_VILLAGE =        30202, "Take the Tayichi'ud Village",               Age2ScenarioData.AP_GENGHIS_2, Age2LocationType.SIDE_QUEST
    
    GEN3_VICTORY =                  30300, "Into China: Victory",                                   Age2ScenarioData.AP_GENGHIS_3, Age2LocationType.VICTORY
    GEN3_DEFEAT_TANGUTS =           30301, "Defeat the Tanguts",                        Age2ScenarioData.AP_GENGHIS_3, Age2LocationType.OBJECTIVE
    GEN3_DEFEAT_XI_XIA =            30302, "Defeat the Xi Xia",                         Age2ScenarioData.AP_GENGHIS_3, Age2LocationType.OBJECTIVE
    GEN3_DEFEAT_JIN =               30303, "Defeat the Jin",                            Age2ScenarioData.AP_GENGHIS_3, Age2LocationType.OBJECTIVE
    GEN3_DEFEAT_SONG =              30304, "Defeat the Song",                           Age2ScenarioData.AP_GENGHIS_3, Age2LocationType.OBJECTIVE
    GEN3_FIND_ENGINEERS =           30305, "Find the Engineers",                        Age2ScenarioData.AP_GENGHIS_3, Age2LocationType.SIDE_QUEST
    GEN3_FIND_BOMBARDS =            30306, "Find the Bombard Cannons",                  Age2ScenarioData.AP_GENGHIS_3, Age2LocationType.SIDE_QUEST
    GEN3_FIND_TRANSPORT =           30307, "Find the Transport Ship",                   Age2ScenarioData.AP_GENGHIS_3, Age2LocationType.SIDE_QUEST
    
    GEN4_VICTORY =                  30400, "The Horde Rides West: Victory",                                   Age2ScenarioData.AP_GENGHIS_4, Age2LocationType.VICTORY
    GEN4_DEFEAT_RUSSIANS =          30401, "Defeat the Russians",                       Age2ScenarioData.AP_GENGHIS_4, Age2LocationType.OBJECTIVE
    GEN4_DEFEAT_KHWARAZM =          30402, "Defeat the Khwarazm",                       Age2ScenarioData.AP_GENGHIS_4, Age2LocationType.OBJECTIVE
    GEN4_KIPCHAKS_SURRENDER =       30403, "Make the Kipchaks Surrender",               Age2ScenarioData.AP_GENGHIS_4, Age2LocationType.OBJECTIVE
    GEN4_ASSASSINATE_SHAH =         30404, "Assassinate the Shah",                      Age2ScenarioData.AP_GENGHIS_4, Age2LocationType.OBJECTIVE
    
    GEN5_VICTORY =                  30500, "The Promise: Victory",                                   Age2ScenarioData.AP_GENGHIS_5, Age2LocationType.VICTORY
    GEN5_GERMAN_FLAG =              30501, "Capture the German Flag",                   Age2ScenarioData.AP_GENGHIS_5, Age2LocationType.OBJECTIVE
    GEN5_POLISH_FLAG =              30502, "Capture the Polish Flag",                   Age2ScenarioData.AP_GENGHIS_5, Age2LocationType.OBJECTIVE
    GEN5_BOHEMIAN_FLAG =            30503, "Capture the Bohemian Flag",                 Age2ScenarioData.AP_GENGHIS_5, Age2LocationType.OBJECTIVE
    GEN5_BUILD_ONE_CASTLE =         30504, "Build One Castle",                          Age2ScenarioData.AP_GENGHIS_5, Age2LocationType.OBJECTIVE
    GEN5_BUILD_TWO_CASTLES =        30505, "Build Two Castles",                         Age2ScenarioData.AP_GENGHIS_5, Age2LocationType.OBJECTIVE
    GEN5_BUILD_THREE_CASTLES =      30506, "Build Three Castles",                       Age2ScenarioData.AP_GENGHIS_5, Age2LocationType.OBJECTIVE
    GEN5_RESCUE_HERMIT =            30507, "Rescue the Hermit",                         Age2ScenarioData.AP_GENGHIS_5, Age2LocationType.SIDE_QUEST
    
    GEN6_VICTORY =                  30600, "Pax Mongolica: Victory",                                   Age2ScenarioData.AP_GENGHIS_6, Age2LocationType.VICTORY
    GEN6_SUBOTAI_ARRIVES =          30601, "Subotai Arrives",                           Age2ScenarioData.AP_GENGHIS_6, Age2LocationType.OBJECTIVE

location_from_id = {_location.id: _location for _location in Age2ScenarioLocationData}
location_name_to_id = {_location.global_name(): _location.id for _location in Age2ScenarioLocationData}
location_id_to_name = {_location.id: _location.global_name() for _location in Age2ScenarioLocationData}
SCENARIO_TO_SCENARIO_LOCATIONS: dict[Age2ScenarioData, list[Age2ScenarioLocationData]] = {_scenario: [] for _scenario in Age2ScenarioData}
for _location in Age2ScenarioLocationData:
    SCENARIO_TO_SCENARIO_LOCATIONS[_location.scenario].append(_location)

REGION_TO_LOCATIONS: dict[str, list[Age2ScenarioLocationData]] = {}
for location in Age2ScenarioLocationData:
    REGION_TO_LOCATIONS.setdefault(location.scenario.scenario_name, []).append(location)

TYPE_TO_LOCATIONS: dict[Age2LocationType, list[Age2ScenarioLocationData]] = {}
for location in Age2ScenarioLocationData:
    TYPE_TO_LOCATIONS.setdefault(location.type, []).append(location)

VICTORY_SCENARIO_LOCATIONS: dict[str, Age2ScenarioLocationData] = {}
for location in TYPE_TO_LOCATIONS.get(Age2LocationType.VICTORY):
    VICTORY_SCENARIO_LOCATIONS[location.scenario.scenario_name] = location
