from __future__ import annotations
from typing import Any, Callable, Sized, Iterable
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone, UTC
from contextlib import asynccontextmanager
import asyncio
import httpcore2
import socket
import gzip
import brotli
import pyperclip
import os
import sys
import re
import time
import json
import string
import html
import traceback
import signal
import argparse
from tqdm import tqdm
try:
    import http2
    HTTP2_IMPORTED = True
except:
    HTTP2_IMPORTED = False
# Replacing print to ensure it plays nicely with tqdm
import builtins
old_print = print # accessible through old_print
def __new_print__(*args, **kwargs):
    with tqdm.external_write_mode(file=kwargs.get('file')):
        old_print(*args, **kwargs)
# replace print with __new_print__
builtins.print = __new_print__

### Constant variables
VERSION = "4.6"
CONCURRENT_TASKS = 100
MAX_REQUEST = 90
BASE_USER_AGENT = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/152.0.0.0 Safari/537.36'
USER_AGENT = BASE_USER_AGENT + ' Rosetta/GBFAL_' + VERSION
SAVE_VERSION = 5
# other
LOOKUP_TYPES = ['characters', 'summons', 'weapons', 'job', 'skins', 'npcs']
UPDATABLE = {"characters", "enemies", "summons", "skins", "weapons", "partners", 'npcs', "background", "job", "shields"}
# addition type
ADD_JOB = 0
ADD_WEAP = 1
ADD_SUMM = 2
ADD_CHAR = 3
ADD_BOSS = 4
ADD_NPC = 5
ADD_PARTNER = 6
ADD_EVENT = 7
ADD_SKILL = 8
ADD_BUFF = 9
ADD_BG = 10
ADD_STORY0 = 11
ADD_FATE = 12
ADD_SHIELD = 13
ADD_MANATURA = 14
ADD_STORY1 = 15
ADD_FREE = 16
ADD_SINGLE_ASSET = [
    "profile_npcs",
    "profile_stickers",
    "profile_arts",
    "profile_bgs",
    "arca3_maps",
    "arca3_specials",
    "title",
    "stamp",
    "story_memory",
    "subskills",
    "suptix",
    "mypage_bg",
    "sky_title"
]
# chara/skin/partner update
CHARA_SPRITE = 0
CHARA_PHIT = 1
CHARA_SP = 2
CHARA_AB_ALL = 3
CHARA_AB = 4
CHARA_GENERAL = 5
CHARA_SD = 6
CHARA_SCENE = 7
CHARA_SOUND = 8
CHARA_MYPAGE = 9
CHARA_SPECIAL_REUSE = {"3710171000":"3710167000","3710170000":"3710167000","3710169000":"3710167000","3710168000":"3710167000"} # bobobo skins reuse bobobo data
# npc update
NPC_JOURNAL = 0
NPC_SCENE = 1
NPC_SOUND = 2
# MC update
JOB_ID = 0
JOB_ALT = 1
JOB_DETAIL = 2
JOB_DETAIL_ALT = 3
JOB_DETAIL_ALL = 4
JOB_SD = 5
JOB_MH = 6
JOB_SPRITE = 7
JOB_PHIT = 8
JOB_SP = 9
JOB_AB_ALL = 10
JOB_AB = 11
JOB_UNLOCK = 12
JOB_MYPAGE = 13
# summon update
SUM_GENERAL = 0
SUM_CALL = 1
SUM_DAMAGE = 2
SUM_MYPAGE = 3
# weapon update
WEAP_GENERAL = 0
WEAP_PHIT = 1
WEAP_SP = 2
# enemy update
BOSS_GENERAL = 0
BOSS_SPRITE = 1
BOSS_APPEAR = 2
BOSS_HIT = 3
BOSS_SP = 4
BOSS_SP_ALL = 5
# event update
EVENT_CHAPTER_COUNT = 0
EVENT_NAME = 1
EVENT_THUMB = 2
EVENT_SIDE = 3
EVENT_OP = 4
EVENT_ED = 5
EVENT_INT = 6
EVENT_CHAPTER_START = 7
EVENT_MAX_CHAPTER = 20
EVENT_SKY = EVENT_CHAPTER_START+EVENT_MAX_CHAPTER
EVENT_UPDATE_COUNT = 20
# story update
STORY_CONTENT = 0
STORY_UPDATE_COUNT = 10
# fate update
FATE_CONTENT = 0
FATE_UNCAP_CONTENT = 1
FATE_TRANSCENDENCE_CONTENT = 2
FATE_OTHER_CONTENT = 3
FATE_LINK = 4
# buff suffix list
BUFF_LIST_EXTENDED = [b"", b"_1", b"_2", b"1", b"_10", b"_11", b"_1_1", b"_2_1", b"_1_10", b"_2_10"]
BUFF_LIST = BUFF_LIST_EXTENDED.copy()
BUFF_LIST.pop(BUFF_LIST.index(b"1")) # remove the ones not intended for ID < 1000
# job update
MAINHAND = ['sw', 'wa', 'kn', 'me', 'bw', 'mc', 'sp', 'ax', 'gu', 'kt'] # weapon type keywords
# CDN endpoints
DOMAIN = "https://prd-game-a-granbluefantasy.akamaized.net"
JS = DOMAIN + "/assets_en/js/"
MANIFEST = JS + "model/manifest/"
CJS = JS + "cjs/"
IMG = DOMAIN + "/assets_en/img/"
IMG_SP = IMG + "sp/"
IMG_CJS = IMG_SP + "cjs/"
IMG_BODY = IMG_SP + "quest/scene/character/body/"
SOUND = DOMAIN + "/assets_en/sound/"
VOICE = SOUND + "voice/"
# regex
CHAPTER_REGEX = re.compile("Chapter (\\d+)(-(\\d+))?")
# others
QUEUE_KEY = ['uncap_queue']
STRING_CHAR = string.ascii_lowercase + string.digits

# dynamic constants
MISSING_EVENTS : list[str] = []
COLLAB_MAX_CHAPTERS : list[str] = []
SPECIAL_EVENTS : dict[str, str] = {}
VALENTINE_EXCLUDE : set[str] = {}
CUT_CONTENT : list[str] = []
OTHER_CUT_CONTENT : list[str] = []
SHARED_LOOKUP : list[list[str]] = []
SPECIAL_LOOKUP : dict[str, str] = {}
UNIQUE_SKIN : list[str] = []
MALINDA : str = ""
VALENTIVEWHITE_SUFFIX : list[str] = []
SCENE_NAVI_EXCLUSIONS : set[str] = []
SCENE_SUFFIXES : dict[str, dict[Any]] = {}
MSQ_LAST_CHAPTER : list[int] = []
MSQ_SPECIALS : list[dict[str, str]] = []
RISING : set[str] = {}
RISING_MC : list[str] = []
RELINK : set[str] = {}
RELINK_MC : list[str] = []
# load dynamic constants
try:
    with open("json/manual_constants.json", mode="r", encoding="utf-8") as f:
        globals().update(json.load(f)) # add to global scope
    # extra, SCENE_BUBBLE_FILTER for performance
    SCENE_NAVI_EXCLUSIONS = set(SCENE_NAVI_EXCLUSIONS)
    VALENTINE_EXCLUDE = set(VALENTINE_EXCLUDE)
    RISING = set(RISING)
    RELINK = set(RELINK)
    del f # clean f
except Exception as e:
    print("Failed to load and set json/manual_constants.json")
    print("Please fix the file content and try again")
    print("".join(traceback.format_exception(type(e), e, e.__traceback__)))
    raise Exception("Failed to load GBFAL Constants")
SCENE_BASE_LIST : list[str] = (
    SCENE_SUFFIXES.get("default", {}).get("base", [])
    + SCENE_SUFFIXES.get("default", {}).get("main", [])
    + SCENE_SUFFIXES.get("default", {}).get("unique", [])
)

# Additional tweaks to handle task bar progress
class BetterTqdm(tqdm):
    def __init__(self : BetterTqdm, *args, **kwargs) -> None:
        self.pause_toggle : bool = False
        super().__init__(*args, **kwargs)
    
    def display(self : BetterTqdm, *args, **kwargs) -> bool:
        if self.pause_toggle:
            return
        res = super().display(*args, **kwargs)
        if self.total:
            sys.stderr.write(f"\u001b]9;4;1;{100 * self.n / self.total:.0f}\u001b\\")
            if self.n == self.total:
                sys.stderr.write("\a")
            sys.stderr.flush()
        return res

    def pause(self : BetterTqdm) -> None:
        if self.pause_toggle:
            self.pause_toggle = False
            self.refresh()
        else:
            self.pause_toggle = True
            sys.stderr.write(f"\u001b]9;4;4;{100 * self.n / self.total:.0f}\u001b\\")
            sys.stderr.flush()

    def close(self : BetterTqdm) -> None:
        super().close()
        sys.stderr.write("\u001b]9;4;0\u001b\\")
        sys.stderr.flush()

# Handle tasks
@dataclass(slots=True)
class TaskManager():
    is_running : bool
    last_save_time : float
    updater : Updater
    queues : tuple[deque, ...]
    workers : list[asyncio.Task]
    work_available : asyncio.Event
    all_done : asyncio.Event
    total : int
    finished : int
    updated : int
    pbar : tqdm|None
    
    def __init__(self : TaskManager, updater : Updater) -> None:
        self.is_running = False
        self.last_save_time = 0
        self.updater = updater
        self.queues = tuple(deque() for _ in range(5))
        self.workers = []
        self.work_available = asyncio.Event()
        self.all_done = asyncio.Event()
        self.total = 0
        self.finished = 0
        self.updated = 0
        self.pbar = None

    # add a task to one queue
    def add(self : TaskManager, awaitable : Callable, *, parameters : tuple[Any, ...]|None = None, priority : int = -1) -> None:
        if priority < -1 or priority >= len(self.queues):
            priority = - 1
        self.queues[priority].append(
            Task(
                priority,
                awaitable,
                parameters or ()
            )
        )
        self.total += 1
        self.work_available.set()

    def format_task_info(self : TaskManager, coro : Callable, params : Iterable) -> str:
        coro_name = getattr(coro, "__qualname__", str(coro))
        parts = []
        if isinstance(params, Iterable):
            for p in params:
                if isinstance(p, Sized) and isinstance(p, Iterable) and not isinstance(p, (str, bytes)):
                    try:
                        if len(p) > 5:
                            parts.append(f"<{type(p).__name__} len={len(p)}>")
                        else:
                            parts.append(str(p))
                    except:
                        parts.append(str(p))
                else:
                    parts.append(str(p))
        if len(parts) > 0:
            return f"{coro_name}({", ".join(parts)})"
        else:
            return f"{coro_name}()"

    async def _autosave_worker(self : TaskManager) -> None:
        try:
            while True:
                await asyncio.sleep(120)
                now : float = time.perf_counter()
                if now - self.last_save_time >= 3600:
                    print("Autosaving...")
                    self.updater.save()
                    self.updater.save_resume()
                    self.last_save_time = now
        except asyncio.CancelledError:
            return

    async def _tdqm_worker(self : TaskManager) -> None:
        try:
            while True:
                await asyncio.sleep(1)
                if self.total != self.pbar.total:
                    self.pbar.total = self.total
                if self.updated:
                    self.pbar.update(self.updated)
                    self.updated = 0
        except asyncio.CancelledError:
            if self.total != self.pbar.total:
                self.pbar.total = self.total
            if self.updated:
                self.pbar.update(self.updated)
                self.updated = 0
            return

    async def _worker(self : TaskManager) -> None:
        try:
            task : Task|None
            while True:
                # wait for tasks to be available
                await self.work_available.wait()
                # get one (in order of queue priority)
                task = None
                for q in self.queues:
                    if q:
                        task = q.popleft()
                        break
                if not task:
                    # if not, reset flag
                    self.work_available.clear()
                    continue
                try:
                    # execute
                    await task.awaitable(*task.parameters)
                except Exception as e:
                    print(f"The following exception occured for {self.format_task_info(task.awaitable, task.parameters)}")
                    print("".join(traceback.format_exception(type(e), e, e.__traceback__)))
                finally:
                    self.finished += 1
                    self.updated += 1
                    if self.finished >= self.total:
                        self.all_done.set()
        except asyncio.CancelledError:
            return
                
    # run the tasks
    async def run(self : TaskManager) -> None:
        if self.is_running:
            return
        self.is_running = True
        self.all_done.clear()
        self.last_save_time = time.perf_counter()
        # start the workers pool
        self.workers = [asyncio.create_task(self._worker()) for _ in range(CONCURRENT_TASKS)]
        self.workers.append(asyncio.create_task(self._autosave_worker()))
        self.workers.append(asyncio.create_task(self._tdqm_worker()))
        # set progress bar
        if self.pbar is not None:
            self.pbar.close()
        self.pbar = BetterTqdm(
            total=self.total,
            unit="t",
            unit_scale=True,
            unit_divisor=1000,
            mininterval=2,
            dynamic_ncols=True,
            bar_format='{percentage:3.1f}%|\u001b[32m{bar}\u001b[0m{r_bar}'
        )
        try:
            # wait until done
            await self.all_done.wait()
        finally:
            # clean up
            for w in self.workers:
                w.cancel()
            await asyncio.gather(*self.workers, return_exceptions=True)
            self.pbar.close()
            self.pbar = None
            self.is_running = False
            print("Complete")

    # start to run queued tasks
    async def start(self : TaskManager) -> bool:
        if self.is_running: # return if already running or no tasks pending
            return False
        if self.total > 0:
            await self.run()
        return True

    # called when CTRL+C is used
    def interrupt(self : TaskManager, *args) -> None:
        if self.total <= 0 or self.finished >= self.total:
            return
        if self.pbar is not None:
            self.pbar.pause()
        print("Process PAUSED")
        print(f"{self.finished} / {self.total} Tasks completed")
        if self.updater.modified:
            print("Pending Data is waiting to be saved")
        print("Type 'help' for a command list, or a command to execute, anything else to resume")
        while True:
            s = input(":").lower().split(' ')
            match s[0]:
                case 'help':
                    print("save    - call the save() function")
                    print("exit    - force exit the process, changes won't be saved, but resume file will be updated if used")
                    print("peek    - check the content of data.json. Take two parameters: the index to look at and an id")
                    print("tchange - toggle update_changelog setting")
                    print("npcdata - read clipboard data copied from scene_npc_reader.py tool")
                    print("sceneid - start update_all_scene_for_ids() for the given element ID(s)")
                    print("buff    - start maintenance_buff()")
                case 'save':
                    if not self.updater.modified:
                        print("No changes waiting to be saved")
                    else:
                        self.updater.save()
                    self.updater.save_resume()
                case 'peek':
                    if len(s) < 3:
                        print("missing 1 parameter: ID")
                    elif len(s) < 2:
                        print("missing 2 parameters: index, ID")
                    else:
                        try:
                            d : Any = self.data[s[1]][s[2]]
                            print(s[1], '-', s[2])
                            print(d)
                        except Exception as e:
                            print("Can't read", s[1], '-', s[2])
                            print(e)
                case 'tchange':
                    self.updater.update_changelog = not self.updater.update_changelog
                    print(
                        "changelog.json updated list WILL be modified"
                        if self.updater.update_changelog
                        else "changelog.json updated list won't be modified"
                    )
                case 'exit':
                    print("Exiting...")
                    if self.pbar is not None:
                        self.pbar.close()
                    os._exit(0)
                case 'npc'|'npcdata':
                    try:
                        self.updater.read_npc_data()
                        print("NPC data set and ready, it will be processed at the end")
                    except:
                        print("Invalid or no data read from the clipboard")
                case 'si'|'sceneid':
                    if len(s) > 1:
                        self.add(
                            self.updater.update_all_scene_for_ids,
                            parameters=(list(set(s[1:])),)
                        )
                        print(f"Added update_all_scene_for_ids() for {len(s) - 1} elements to the queue")
                case 'b'|'buff':
                    self.add(self.updater.maintenance_buff, parameters=(True,))
                    print("Added maintenance_buff() to the queue")
                case _:
                    print("Process RESUMING...")
                    break
        if self.pbar is not None:
            self.pbar.pause()

# A queued task
@dataclass(slots=True, order=True)
class Task:
    priority: int
    awaitable: Callable = field(compare=False)
    parameters: tuple[Any, ...] = field(compare=False)

@dataclass(slots=True)
class TaskStatus():
    index : int
    max_index : int
    err : int
    max_err : int
    running : int
    _finished_event : asyncio.Event
    
    def __init__(self : TaskStatus, max_index : int, max_err : int, *, start : int = 0, running : int = 0):
        self.index = start
        self.max_index = max_index
        self.err = 0
        self.max_err = max_err
        self.running = running
        self._finished_event = asyncio.Event()

    def get_next_index(self : TaskStatus) -> int:
        i : int = self.index
        self.index += 1
        return i

    def good(self : TaskStatus) -> None:
        self.err = 0

    def bad(self : TaskStatus) -> None:
        self.err += 1

    @property
    def complete(self : TaskStatus) -> bool:
        return self.err >= self.max_err or self.index >= self.max_index

    def finish(self : TaskStatus) -> None:
        self.running -= 1
        if self.running <= 0:
            self._finished_event.set()

    @property
    def finished(self : TaskStatus) -> bool:
        return self.running <= 0

    async def wait_finish(self : TaskStatus) -> None:
        if self.running > 0:
            await self._finished_event.wait()

    def __repr__(self : TaskStatus) -> str:
        return f"<Status: {self.index}/{self.max_index}, Errors: {self.err}/{self.max_err}, {"Running" if self.running else "Idle"}>"

@dataclass(slots=True)
class Updater():
    # other init
    client : httpcore2.AsyncConnectionPool|None
    http_limit : asyncio.Semaphore
    flags : set[str]
    tasks : TaskManager
    use_wiki : bool
    update_changelog : bool
    use_resume : bool
    ignore_file_count : bool
    loaded : bool
    data : dict[str, Any]
    modified : bool
    resume : dict[str, Any]
    pending_npc_data : None|dict[str, Any]
    stat_string : str|None
    addition : set[tuple[str, int|str]]
    added : bool
    updated_elements : set[str]
    job_list : dict[str, str]|None
    scene_strings : None|tuple[dict, dict]
    sound_base_strings : list[str, list[str], int, int, int]
    get : Callable
    head : Callable
    def __init__(self : Updater):
        # other init
        self.client = None # the http client
        self.http_limit = asyncio.Semaphore(MAX_REQUEST)
        self.flags = set() # to contain and manage various flag values
        self.tasks = TaskManager(self) # the task manager
        self.use_wiki = False # flag to see if the wiki usable
        self.update_changelog  = True # flag to enable or disable the generation of changelog.json
        self.use_resume = True # flag to use the resume file
        self.ignore_file_count = False # flag to control the count_file function behavior
        self.loaded = False # flag to check if self.data is loaded
        self.data = { # data structure
            "version":SAVE_VERSION,
            "uncap_queue":[],
            "valentines":[],
            "characters":{},
            "partners":{},
            "summons":{},
            "weapons":{},
            "shields":{},
            "manaturas":{},
            "enemies":{},
            "skins":{},
            "job":{},
            "job_wpn":{},
            "job_key":{},
            "npcs":{},
            "profile_npcs":{},
            "profile_stickers":{},
            "profile_arts":{},
            "profile_bgs":{},
            "arca3_maps":{},
            "arca3_specials":{},
            "background":{},
            "mypage_bg":{},
            "story_memory":{},
            "title":{},
            "stamp":{},
            "sky_title":{},
            "suptix":{},
            "lookup":{},
            "evt_lookup":{},
            "events":{},
            "skills":{},
            "subskills":{},
            "buffs":{},
            "eventthumb":{},
            "free":{},
            "story0":{},
            "story1":{},
            "fate":{},
            "premium":{},
            "npc_replace":{}
        }
        self.modified = False # if set to true, data.json will be written on the next call of save()
        self.resume = {"scene":{}, "sound":{}} # list of items completed (for the resume file)
        self.pending_npc_data = None
        self.stat_string = None # set and updated by make_stats
        self.addition = set() # new elements for changelog.json
        self.added = False # set to True once something is added to addition
        self.updated_elements = set() # set of elements ran through update_element()
        self.job_list = None # job dictionary of id string pair
        self.scene_strings = None # scene string containers
        # sound strings containers
        self.sound_base_strings = []

    ### Utility #################################################################################################################

    # Load data.json
    def load(self : Updater) -> None:
        try:
            if self.loaded:
                return
            # load file
            with open('json/data.json', mode='r', encoding='utf-8') as f:
                data : dict[str, Any] = json.load(f)
                if not isinstance(data, dict):
                    return
            # update if old version
            data = self.retrocompatibility(data)
            # load only expected keys
            k : str
            for k in self.data:
                if k in data:
                    self.data[k] = data[k]
        except OSError as e:
            print(e)
            if input("Continue anyway? (type 'y' to continue):").lower() != 'y':
                os._exit(0)
        except Exception as e:
            print("The following error occured while loading data.json:")
            print("".join(traceback.format_exception(type(e), e, e.__traceback__)))
            print(e)
            os._exit(0)
        self.loaded = True
        try:
            with open('json/manual_npc_replace.json', mode='r', encoding='utf-8') as f:
                data : dict[str, str] = json.load(f)
                if not isinstance(data, dict):
                    raise Exception("Not a dictionary")
            if self.data["npc_replace"] != data:
                self.data["npc_replace"] = data
                self.modified = True
        except Exception as e:
            print("Failed to import manual_npc_replace.json")
            print("Exception:", e)

    # make older data.json compatible with newer versions
    def retrocompatibility(self : Updater, data : dict[str, Any]) -> dict[str, Any]:
        version = data.get("version", 0)
        if version == 0:
            raise Exception("This version is unsupported.")
        if version <= 1:
            # support for second MSQ
            data["story0"] = data["story"]
            data["story1"] = {}
        if version <= 2:
            # update story/event/fate to support file extension
            for key in ("story0", "story1"):
                for k, v in data[key].items():
                    if isinstance(v, int):
                        continue
                    for i in range(len(v)):
                        for j in range(len(v[i])):
                            v[i][j] += ".png"
            for k, v in data["fate"].items():
                if isinstance(v, int):
                    continue
                for i in range(0, len(v) - 1):
                    for j in range(len(v[i])):
                        v[i][j] += ".png"
            for k, v in data["events"].items():
                if isinstance(v, int):
                    continue
                for i in range(2, len(v) - 1):
                    for j in range(len(v[i])):
                        v[i][j] += ".png"
        if version <= 3:
            # insert side story id slot
            for k, v in data["events"].items():
                if isinstance(v, int):
                    continue
                v.insert(2, None)
        if version <= 4:
            # insert side story id slot
            for k, v in data["events"].items():
                if isinstance(v, int):
                    continue
                v.insert(1, "")
        data["version"] = SAVE_VERSION
        return data

    # Save data.json and changelog.json (only if self.modified is True)
    def save(self : Updater, *, write_compress : bool = False) -> None:
        try:
            if not self.loaded:
                return
            if self.modified:
                self.modified = False
                # remove dupes from queues
                for k in QUEUE_KEY:
                    self.data[k] = list(dict.fromkeys(self.data[k]))
                # json.dump isn't used to keep the file small AND easily editable by hand
                with open('json/data.json', mode='w', encoding='utf-8') as outfile:
                    # custom json indentation
                    outfile.write("{\n")
                    keys : list[str] = list(self.data.keys())
                    k : str
                    v : Any
                    for k, v in self.data.items():
                        outfile.write(f'"{k}":\n')
                        if isinstance(v, int): # INT
                            outfile.write(f'{v}\n')
                            if k != keys[-1]:
                                outfile.write(",")
                            outfile.write("\n")
                        elif isinstance(v, list): # LIST
                            outfile.write('[\n')
                            d : Any
                            for d in v:
                                json.dump(d, outfile, separators=(',', ':'), ensure_ascii=False)
                                if d is not v[-1]:
                                    outfile.write(",")
                                outfile.write("\n")
                            outfile.write("]")
                            if k != keys[-1]:
                                outfile.write(",")
                            outfile.write("\n")
                        elif isinstance(v, dict): # DICT
                            outfile.write('{\n')
                            last : list[str] = list(v.keys())
                            if len(last) > 0:
                                last = last[-1]
                                i : int
                                d : Any
                                for i, d in v.items():
                                    outfile.write(f'"{i}":')
                                    json.dump(d, outfile, separators=(',', ':'), ensure_ascii=False)
                                    if i != last:
                                        outfile.write(",")
                                    outfile.write("\n")
                            outfile.write("}")
                            if k != keys[-1]:
                                outfile.write(",")
                            outfile.write("\n")
                    outfile.write("}")
                if write_compress:
                    # write compressed version
                    with open('json/data.json.gz', mode='wb') as outfile:
                        outfile.write(
                            gzip.compress(
                                json.dumps(self.data, ensure_ascii=False, separators=(',', ':')).encode('utf-8'),
                                compresslevel=9
                            )
                        )
                    with open('json/data.json.br', mode='wb') as outfile:
                        outfile.write(
                            brotli.compress(
                                json.dumps(self.data, ensure_ascii=False, separators=(',', ':')).encode('utf-8'),
                                quality=11
                            )
                        )
                # changelog.json
                stat : str|None
                new : dict[str, list[Any]]
                issues : list[str]
                help : bool
                try: # load its content
                    with open('json/changelog.json', mode='r', encoding='utf-8') as f:
                        data = json.load(f)
                        stat = data.get('stat', None)
                        issues = data.get('issues', [])
                        help = data.get('help', False)
                        new = data.get('new', {})
                except:
                    new = {}
                    stat = None
                    issues = []
                    help = False
                if self.update_changelog and len(self.addition) > 0: # update new content
                    # get date of today
                    now : str = datetime.now(UTC).strftime('%Y-%m-%d')
                    if now in new: # if date present
                        existing : set[tuple[str, int|str]] = {(e[0], e[1]) for e in new[now]} # get old data
                        for el in self.addition:
                            if el not in existing:
                                new[now].append(list(el))
                    else:
                        new[now] = [list(el) for el in self.addition] # else just set new data
                    # sort keys
                    keys : list[str]= list(new.keys())
                    keys.sort(reverse=True)
                    if len(keys) > 5: # and remove oldest
                        keys = keys[:5]
                    new = {k:new[k] for k in keys}
                    # sort updated one
                    new[now] = sorted(new[now], key=lambda x: (0 if isinstance(x[1], int) else 1, x[1], x[0]), reverse=True)
                    # clear self.addition
                    self.addition = set()
                # update stat
                if self.stat_string is not None:
                    stat = self.stat_string
                with open('json/changelog.json', mode='w', encoding='utf-8') as outfile: # the timestamp is upated below
                    json.dump({'timestamp':int(datetime.now(timezone.utc).timestamp()*1000), 'new':new, 'stat':stat, 'issues':issues, 'help':help}, outfile, indent=2, separators=(',', ':'), ensure_ascii=False)
                if self.update_changelog:
                    print("data.json and changelog.json updated")
                else:
                    print("data.json updated")
        except Exception as e:
            print(e)
            print("".join(traceback.format_exception(type(e), e, e.__traceback__)))

    def add(self : Updater, element_id : str, element_type : int|str) -> bool:
        r : bool = (element_id, element_type) in self.addition
        self.addition.add((element_id, element_type))
        self.added = True
        return r

    # Utility function to append elements to an array
    def extend_list(self : Updater, target : list[str], addendum : list[str]) -> None:
        seen : set[str] = set(target)
        target.extend(s for s in addendum if s not in seen and not seen.add(s))

    def get_content_length(self : Updater, headers : list[tuple[bytes, bytes]]) -> int:
        for header, value in headers:
            if header == b'content-length':
                return int(value)
        return 0

    # Generic GET request function
    async def get_httpcore(self : Updater, url : str|bytes|httpcore2.URL) -> Any:
        async with self.http_limit:
            while True:
                try:
                    async with self.client.stream(
                        "GET",
                        url,
                        headers={
                            "Accept-Encoding":"gzip",
                            "User-Agent":BASE_USER_AGENT
                        }
                    ) as response:
                        if response.status != 200:
                            return None
                        is_gzip = False
                        for header, value in response.headers:
                            if header == b'content-encoding' and b'gzip' in value:
                                is_gzip = True
                        content : bytes = await response.aread()
                        if is_gzip:
                            content = gzip.decompress(content)
                        return content
                except httpcore2.RemoteProtocolError:
                    await asyncio.sleep(0.2)
                except Exception as e:
                    print(f"The following exception occured in get_httpcore():\nAt: {url}\n" + "".join(traceback.format_exception(type(e), e, e.__traceback__)))
                    return None

    async def get_http2(self : Updater, url : str|bytes|httpcore2.URL) -> tuple[bool, list]:
        async with self.http_limit:
            try:
                match url:
                    case str():
                        response = await http2.queue_request(url, "GET")
                    case bytes():
                        response = await http2.queue_request(url.decode("ascii"), "GET")
                    case httpcore2.URL():
                        response = await http2.queue_request(bytes(url).decode("ascii"), "GET")
                response = await http2.queue_request(url, "GET")
                if response.status != 200:
                    return None
                else:
                    return response.body
            except Exception as e:
                print(f"The following exception occured in get_http2():\nAt: {url}\n" + "".join(traceback.format_exception(type(e), e, e.__traceback__)))
                return None

    # Same as GET but for gbf.wiki
    async def get_wiki(self : Updater, url : str|bytes|httpcore2.URL, *, get_json : bool = False) -> Any:
        async with self.http_limit:
            async with self.client.stream(
                "GET",
                url,
                headers={
                    "Accept-Encoding":"gzip",
                    "User-Agent":USER_AGENT
                }
            ) as response:
                if response.status != 200:
                    raise Exception(f"HTTP error {response.status}")
                is_gzip = False
                for header, value in response.headers:
                    if header == b'content-encoding' and b'gzip' in value:
                        is_gzip = True
                content : bytes = await response.aread()
                if is_gzip:
                    content = gzip.decompress(content)
                if get_json:
                    return json.loads(content)
                return content

    # Generic HEAD request function
    async def head_httpcore(self : Updater, url : str|bytes|httpcore2.URL) -> tuple[bool, list]:
        async with self.http_limit:
            while True:
                try:
                    async with self.client.stream("HEAD", url) as response:
                        return (
                            response.status == 200,
                            response.headers
                        )
                except httpcore2.RemoteProtocolError:
                    await asyncio.sleep(0.2)
                except Exception as e:
                    print(f"The following exception occured in head_httpcore():\nAt: {url}\n" + "".join(traceback.format_exception(type(e), e, e.__traceback__)))
                    return (False, [])

    async def head_http2(self : Updater, url : str|bytes|httpcore2.URL) -> tuple[bool, list]:
        async with self.http_limit:
            try:
                match url:
                    case str():
                        response = await http2.queue_request(url, "HEAD")
                    case bytes():
                        response = await http2.queue_request(url.decode("ascii"), "HEAD")
                    case httpcore2.URL():
                        response = await http2.queue_request(bytes(url).decode("ascii"), "HEAD")
                return (
                    response.status == 200,
                    [(b'content-length', response.body)]
                )
            except Exception as e:
                print(f"The following exception occured in head_http2():\nAt: {url}\n" + "".join(traceback.format_exception(type(e), e, e.__traceback__)))
                return (False, [])

    # Extract json data from a GBF animation manifest file
    async def processManifest(self : Updater, file : str, verify_file : bool = False) -> list:
        # request the file
        manifest = await self.get(f"{MANIFEST}{file}.js")
        # parse the content
        res : list[str] = []
        cur : int = 0
        lstart : int = len(b'Game.imgUri+"')
        while True:
            # search start of img path
            cur = manifest.find(b'Game.imgUri+"', cur)
            if cur == -1:
                break
            cur += lstart
            # search end of img path
            a = manifest.find(b'?', cur)
            b = manifest.find(b'",', cur)
            p : bytes
            if a == -1 and b == -1:
                break
            elif b == -1:
                p = manifest[cur:a]
                cur = a
            elif a == -1:
                p = manifest[cur:b]
                cur = b
            elif a < b:
                p = manifest[cur:a]
                cur = a
            else:
                p = manifest[cur:b]
                cur = b
            # check validity
            if not p.endswith((b'.png', b'.jpg', b'.jpeg')):
                continue
            # add result
            res.append(p.rsplit(b'/', 1)[-1].decode("ascii"))
        # check if at least one file is accessible
        if verify_file:
            for k in res:
                if (await self.head(IMG_CJS + k))[0]:
                    return res
            raise Exception("Invalid Spritesheets")
        return res

    # test if the wiki is usable
    async def test_wiki(self : Updater) -> bool:
        try:
            t : str = (await self.get_wiki("https://gbf.wiki")).decode('utf-8') # request main page
            if "<p id='status'>50" in t or 'gbf.wiki unavailable' in t: # check if down
                return False
            return True
        except: # bad request or cloudflare = down/not usable
            return False

    ### Main #################################################################################################################

    # called by -run
    def run(self : Updater) -> None:
        if "run_process" in self.flags:
            return
        print("Searching for new elements...")
        self.raise_flag("run_process")
        self.load_uncap_queue()
        i : int
        j : int
        r : int
        ts : TaskStatus
        # jobs
        if self.job_list is not None:
            jkeys = [k for k in list(self.job_list.keys()) if (k not in self.data['job'] or self.data['job'][k] == 0)]
            # Adding jobs added by other means
            for k in self.data['job']:
                if self.data['job'][k] == 0 and k not in jkeys:
                    jkeys.append(k)
            for k in jkeys:
                self.tasks.add(self.update_job, parameters=(k,))
        # buffs
        for i in range(10):
            for j in range(4):
                ts = TaskStatus(i*1000+250*(j+1), 20, start=i*1000+250*j)
                n : int
                for n in range(3):
                    self.tasks.add(self.search_buff, parameters=(ts, ))
        # skills
        ts = TaskStatus(10000, 12)
        highest : int = 0
        try:
            highest = max([int(k) for k in self.data["skills"]])
        except:
            pass
        for i in range(10):
            self.tasks.add(self.search_skill, parameters=(ts, highest))
        # npc
        ts = TaskStatus(10000, 90)
        for i in range(20):
            self.tasks.add(self.search_generic, parameters=(ts, 'npcs', "399{}000", 4, [
                IMG_BODY + "399%04d000.png",
                IMG_BODY + "399%04d000_shadow.png",
                IMG_BODY + "399%04d000_a.png",
                IMG_SP + "raid/navi_face/399%04d000.png",
                IMG_SP + "assets/npc/b/399%04d000_01.png",
                VOICE + "399%04d000_v_001.mp3",
                VOICE + "399%04d000_boss_v_1.mp3",
                VOICE + "399%04d000_boss_v_10.mp3",
                VOICE + "399%04d000_boss_v_20.mp3",
            ]))
        # special npc
        ts = TaskStatus(10000, 2)
        for i in range(10):
            self.tasks.add(self.search_generic, parameters=(ts, "npcs", "305{}000", 4, [IMG_BODY + "305%04d000.png"]))
        # enemies
        main : int
        sub : int
        for main in range(1, 10):
            for sub in range(1, 4):
                ts = TaskStatus(10000, 40)
                prefix : str = str(main) + str(sub)
                for i in range(10):
                    self.tasks.add(self.search_enemy, parameters=(ts, prefix))
        #rarity of various stuff
        for r in range(1, 5):
            if r > 1:
                # characters
                ts = TaskStatus(1000, 20)
                for i in range(5):
                    self.tasks.add(self.search_generic, parameters=(ts, "characters", f"30{r}0{{}}000", 3, [IMG_SP + f"assets/npc/m/30{r}0%03d000_01.jpg"]))
                # partners
                ts = TaskStatus(1000, 20)
                for i in range(5):
                    self.tasks.add(self.search_generic, parameters=(ts, "partners", f"38{r}0{{}}000", 3, [
                        IMG_SP + f"assets/npc/raid_normal/38{r}0%03d000_01.jpg",
                        MANIFEST + f"phit_38{r}0%03d000.js",
                        MANIFEST + f"nsp_38{r}0%03d000_01.js"
                    ]))
            # weapons
            for j in range(10):
                ts = TaskStatus(1000, 20)
                for i in range(5):
                    self.tasks.add(self.search_generic, parameters=(ts, "weapons", f"10{r}0{j}{{}}00", 3, [IMG_SP + f"assets/weapon/m/10{r}0{j}%03d00.jpg"]))
            # shields
            for j in range(2):
                ts = TaskStatus(1000, 5)
                for i in range(5):
                    self.tasks.add(self.search_generic, parameters=(ts, "shields", f"{r}{{}}", 3, [IMG_SP + f"assets/shield/m/{r}%03d.jpg"]))
            # summons
            ts = TaskStatus(1000, 20)
            for i in range(5):
                self.tasks.add(self.search_generic, parameters=(ts, "summons", f"20{r}0{{}}000", 3, [IMG_SP + f"assets/summon/m/20{r}0%03d000.jpg"]))
        # other partners
        for r in range(8, 10):
            ts = TaskStatus(1000, 20)
            for i in range(5):
                self.tasks.add(self.search_generic, parameters=(ts, "partners", f"38{r}0{{}}000", 3, [
                    IMG_SP + f"assets/npc/raid_normal/38{r}0%03d000_01.jpg",
                    MANIFEST + f"phit_38{r}0%03d000.js",
                    MANIFEST + f"nsp_38{r}0%03d000_01.js"
                ]))
        # manatura
        ts = TaskStatus(1000, 4)
        for i in range(4):
            self.tasks.add(self.search_manatura, parameters=(ts, ))
        # skins
        ts = TaskStatus(1000, 20)
        for i in range(5):
            self.tasks.add(self.search_generic, parameters=(ts, "skins", "3710{}000", 3, [MANIFEST + "npc_3710%03d000_01.js"]))
        # backgrounds
        # non standard
        fn : str
        for fn in ("{:02}ra", "{:02}rb", "{:02}rc", "e{:03}", "e{:03}r", "f{:03}", "f{:03}r", "f{:03}ra", "f{:03}rb", "f{:03}rc"):
            ts = TaskStatus(1000, 50)
            for j in range(5):
                self.tasks.add(self.search_generic_background, parameters=(ts, fn))
        # event & common
        ev : str
        for ev in ("event_{}", "common_{}"):
            ts = TaskStatus(1000, 10)
            for j in range(5):
                if ev == "common_{}":
                    self.tasks.add(self.search_generic, parameters=(ts, "background", ev, 3, [IMG_SP + "raid/bg/common_%03d.jpg"]))
                else:
                    self.tasks.add(self.search_generic, parameters=(ts, "background", ev, 1, [IMG_SP + "raid/bg/event_%d.jpg"]))
        # main
        ts = TaskStatus(1000, 10)
        for j in range(5):
            self.tasks.add(self.search_generic, parameters=(ts, "background", "main_{}", 1, [IMG_SP + "guild/custom/bg/main_%d.png"]))
        # mypage island background
        for i in (range(0, 40), range(70, 75)):
            for j in i:
                ts = TaskStatus(1000, 20)
                self.tasks.add(self.search_generic, parameters=(ts, "mypage_bg", f"{j:02}" + "{}", 3, [IMG_SP + f"mypage/town/{j:02}%03d/bg.jpg"]))
        # profile room npcs
        ts = TaskStatus(1000, 5)
        for i in range(3):
            self.tasks.add(self.search_generic, parameters=(ts, "profile_npcs", "{}", 1, [IMG_SP + "assets/profile_room/character/other/%d.png"]))
        # profile room stickers
        ts = TaskStatus(1000, 10)
        for i in range(3):
            self.tasks.add(self.search_generic, parameters=(ts, "profile_stickers", "{}", 1, [IMG_SP + "assets/profile_room/memorial_frame/sticker/%d.png"]))
        # profile room arts
        for j in [1, 101, 201, 301, 5001, 6001, 7001]:
            ts = TaskStatus(999999, 20, start=j)
            for i in range(3):
                self.tasks.add(self.search_generic, parameters=(ts, "profile_arts", "{}", 1, [IMG_SP + "assets/profile_room/memorial_frame/painting/%d.png"]))
        for j in [500, 10001, 20001, 30001, 40001, 50001]:
            ts = TaskStatus(999999, 20, start=j)
            for i in range(3):
                self.tasks.add(self.search_generic, parameters=(ts, "profile_bgs", "{}", 1, [IMG_SP + "assets/profile_room/profile_card/bg/%d.jpg"]))
        # evoker solomonis
        ts = TaskStatus(1000, 2)
        for i in range(3): # map
            self.tasks.add(self.search_generic, parameters=(ts, "arca3_maps", "{}", 1, [IMG_SP + "arcarum3/assets/map_bg/%d.jpg"]))
        ts = TaskStatus(1000, 10)
        for i in range(3): # special events
            self.tasks.add(self.search_generic, parameters=(ts, "arca3_specials", "{}", 1, [IMG_SP + "arcarum3/assets/scpecial_node_bg/%d.png"]))
        # story memories
        for j in [1, 101, 201, 301]:
            ts = TaskStatus(j + 99, 3, start=j)
            for i in range(3):
                self.tasks.add(self.search_generic, parameters=(ts, "story_memory", "{}", 4, [IMG_SP + "compilation/estalucia/memory/scene/large/mm_image_large_%04d.png"]))
        # titles
        ts = TaskStatus(1000, 5)
        for i in range(3):
            self.tasks.add(self.search_generic, parameters=(ts, "title", "{}", 1, [IMG_SP + "top/bg/bg_%d.jpg"]))
        # stamps
        ts = TaskStatus(1000, 10)
        for i in range(3):
            self.tasks.add(self.search_generic, parameters=(ts, "stamp", "{}", 1, [IMG_SP + "assets/stamp/full/stamp%d.png"]))
        # sky compass title
        ts = TaskStatus(1000, 8)
        for i in range(2):
            self.tasks.add(self.search_generic, parameters=(ts, "sky_title", "{}", 1, ["https://media.skycompass.io/assets/archives/galleries/%d/detail_s.png"]))
        # subskills
        ts = TaskStatus(1000, 5)
        for i in range(3):
            self.tasks.add(self.search_generic, parameters=(ts, "subskills", "{}", 1, [IMG_SP + "assets/item/ability/s/%d_1.jpg"]))
        # suptix
        ts = TaskStatus(1000, 15)
        for i in range(3):
            self.tasks.add(self.search_generic, parameters=(ts, "suptix", "{}", 1, [IMG_SP + "gacha/campaign/surprise/top_%d.jpg"]))

    # generic search for assets
    async def search_generic(self : Updater, ts : TaskStatus, index : str, file : str, zfill : int, paths : list[str]) -> None:
        data = self.data[index] # reference
        urls : list[tuple[httpcore2.URL, bytes]] = []
        for p in paths:
            u = httpcore2.URL(p)
            urls.append((u, u.target))
        while not ts.complete:
            i : int = ts.get_next_index()
            # while the letter f is used to signify the file, it's also the id used in the index
            f : str = file.format(f"{i:0{zfill}}")
            if f in data: # if indexed
                if data[f] == 0 and index in UPDATABLE: # set to update if no data and it's updatable
                    print("In need of update:", f, "for index:", index)
                    self.tasks.add(self.update_element, parameters=(f, index), priority=3)
                ts.good()
            else:
                j : int
                url : httpcore2.URL
                path : bytes
                for j, (url, path) in enumerate(urls): # request for each path
                    url.target = path % i
                    if (await self.head(url))[0]:
                        ts.good()
                        print("Found:", f, "for index:", index)
                        data[f] = 0 # set data to 0 (until it's updated)
                        if index in ADD_SINGLE_ASSET: # these index don't have changelog ID
                            self.add(index+":"+f, index)
                        self.modified = True
                        self.tasks.add(self.update_element, parameters=(f, index), priority=3) # call update task for that element
                        break
                    else: # request failed
                        if j == len(urls) - 1: # if it was the last path
                            ts.bad()

    # generic search for backgrounds
    async def search_generic_background(self : Updater, ts : TaskStatus, filename : str) -> None:
        background = self.data["background"] # reference
        url = httpcore2.URL(DOMAIN)
        target : bytes = b"/assets_en/img/sp/raid/bg/%s_1.jpg"
        while not ts.complete:
            f : str = filename.format(ts.get_next_index())
            if f not in background:
                url.target = target % f.encode("ascii")
                if (await self.head(url))[0]:
                    ts.good()
                    print("Found:", f, "for index:", "background")
                    self.tasks.add(self.update_background, parameters=(f,), priority=3)
                else:
                    ts.bad()
            else:
                ts.good()

    # Search for enemies
    async def search_enemy(self : Updater, ts : TaskStatus, prefix : str) -> None:
        enemies = self.data['enemies'] # reference
        url = httpcore2.URL(DOMAIN)
        target : bytes = b"/assets_en/img/sp/assets/enemy/s/%s.png"
        while not ts.complete:
            i : int = ts.get_next_index()
            fi : str = f"{prefix}{i:04}"
            found : bool = False
            for n in range(1, 4):
                sfi : str = fi + str(n)
                if sfi in enemies:
                    if enemies[sfi] == 0:
                        print("In need of update:", sfi, "for index:", 'enemies')
                        self.tasks.add(self.update_element, parameters=(sfi, 'enemies'), priority=3)
                    found = True
                else:
                    #Note: 6200483, 6099502 and possibly more got no icons and raid_appear must be checked instead
                    url.target = target % sfi.encode("ascii")
                    if (await self.head(url))[0]:
                        print("Found:", sfi, "for index:", 'enemies')
                        enemies[sfi] = 0 # set data to 0 (until it's updated)
                        self.modified = True
                        self.tasks.add(self.update_element, parameters=(sfi, 'enemies'), priority=3) # call update task for that element
                        found = True
            if found:
                ts.good()
            else:
                ts.bad()

    # Search for new skills
    async def search_skill(self : Updater, ts : TaskStatus, highest : int) -> None: # skill search
        skills = self.data['skills'] # reference
        # highest is the highest registered id
        # it's used to keep going if we know there are further ID to be found later
        # this way, is there are large gaps of unused skills, we can still keep going
        url = httpcore2.URL(DOMAIN)
        base_path = b"/assets_en/img/sp/ui/icon/ability/m/%d%s.png"
        while not ts.complete:
            i : int = ts.get_next_index()
            fi : str = f"{i:04}" # formatted id
            if fi in skills: # already indexed
                ts.good()
            else:
                found : bool = False
                s : bytes
                # request for each (we only need one good one), b"" is last because it's rarely used nowadays
                for s in (b"_1", b"_2", b"_3", b"_4", b"_5", b""):
                    url.target = base_path % (i, s)
                    res, headers = await self.head(url)
                    if res and self.get_content_length(headers) >= 1000:
                        ts.good()
                        found = True
                        skills[fi] = [[str(i) + s.decode("ascii")]]
                        self.add(fi, ADD_SKILL)
                        self.modified = True
                        break
                if not found and i > highest:
                    ts.bad()

    # Search for new manaturas
    async def search_manatura(self : Updater, ts : TaskStatus) -> None:
        manaturas = self.data['manaturas'] # reference
        url = httpcore2.URL(DOMAIN)
        base_path = b"/assets_en/img/sp/assets/familiar/m/%d.jpg"
        while not ts.complete:
            i : int = ts.get_next_index()
            fi : str = f"{i:04}" # formatted id
            if fi in manaturas:
                ts.good()
            else:
                url.target = base_path % i
                if (await self.head(url))[0]:
                    manaturas[fi] = [[str(i)]]
                    self.add(fi, ADD_MANATURA)
                    self.modified = True
                    print("Found:", fi, "for index:", "manaturas")
                    ts.good()
                else:
                    ts.bad()

    # Search for new buffs
    async def search_buff(self : Updater, ts : TaskStatus) -> None:
        buffs = self.data['buffs'] # reference
        url = httpcore2.URL(DOMAIN)
        base_path = b"/assets_en/img/sp/ui/icon/status/x64/status_%d%s.png"
        slist : list[bytes] = BUFF_LIST_EXTENDED if ts.index >= 1000 else BUFF_LIST
        while not ts.complete:
            i : int = ts.get_next_index()
            fi : str = f"{i:04}" # formatted id
            if fi in buffs: # already indexed
                if isinstance(buffs[fi], int):
                    await self.prepare_update_buff(fi, priority=3)
                ts.good()
                continue
            found : bool = False
            for s in slist:
                url.target = base_path % (i, s)
                res, headers = await self.head(url)
                # make sure the file size is right, some buff icons are empty transparent files
                if res and self.get_content_length(headers) >= 1000:
                    print(url, self.get_content_length(headers))
                    buffs[fi] = [str(i), [s.decode("ascii")]]
                    found = True
                    break
            if found:
                ts.good()
                print("Found:", fi, "for index:", "buffs")
                await self.prepare_update_buff(fi, priority=3) # call update task for that element
            else:
                ts.bad()

    # Prepare the update_buff tasks
    async def prepare_update_buff(self : Updater, element_id : str, *, priority : int = -1) -> None:
        if element_id in ("1019", "6579"):
            # ensure these buffs are always run with low priority
            priority = 0
        buffs = self.data['buffs'] # reference
        i : int = int(element_id)
        if buffs.get(element_id, 0) == 0: # init array
            buffs[element_id] = [[str(int(element_id))], []]
        known : set[str] = set(buffs.get(element_id, [[], []])[1])
        mode_count : int = 7
        ts : TaskStatus = TaskStatus(1, 1, running=mode_count)
        
        # add tasks to verify variations
        for mode in range(mode_count):
            if (mode == 0 and "" in known) or (mode == 2 and i < 1000) or (mode == 6 and i < 1000): # skip these if the condition matches
                ts.finish()
                continue
            self.tasks.add(self.update_buff, parameters=(mode, ts, element_id, known), priority=priority)

    # Subroutine of prepare_update_buff to check for varitions
    # Mode control which variation to check
    # Mode 0 is only if "" is not in known files, Mode 2 is only for IDs lesser than 1000
    async def update_buff(self : Updater, mode : int, ts : TaskStatus, element_id : str, known : set[str]) -> None:
        err : int = 0
        n : int = 0
        m : int
        url = httpcore2.URL(DOMAIN)
        path : bytes = b"/assets_en/img/sp/ui/icon/status/x64/status_" + str(element_id).encode("ascii") + b"%s.png"
        match mode:
            case 0:
                # default
                url.target = path % b""
                res, headers = await self.head(url)
                if res and self.get_content_length(headers) >= 1000:
                    known.add("")
            case 1:
                # _1, _2...
                while err < 3 and n < 10:
                    suffix = f"_{n}"
                    if suffix in known:
                        err = 0
                    else:
                        url.target = path % suffix.encode("ascii")
                        res, headers = await self.head(url)
                        if res and self.get_content_length(headers) >= 1000:
                            known.add(suffix)
                            err = 0
                        else:
                            err += 1
                    n += 1
            case 2:
                # 1, 2...
                while err < 5:
                    suffix = str(n)
                    if suffix in known:
                        err = 0
                    else:
                        url.target = path % suffix.encode("ascii")
                        res, headers = await self.head(url)
                        if res and self.get_content_length(headers) >= 1000:
                            known.add(suffix)
                            err = 0
                        else:
                            err += 1
                    n += 1
            case 3:
                errlimit : int = 10 if element_id in ("3000", "1008") else 4
                for x in range(1, 10):
                    # _10, _11, _20, _30...
                    n = 10 * x
                    m = n + 10
                    err = 0
                    while err < errlimit and n < m:
                        suffix = f"_{n}"
                        if suffix in known:
                            err = 0
                        else:
                            url.target = path % suffix.encode("ascii")
                            res, headers = await self.head(url)
                            if res and self.get_content_length(headers) >= 1000:
                                known.add(suffix)
                                err = 0
                            else:
                                err += 1
                        n += 1
            case 4:
                for x in range(1, 8): # stopping at _7XX included
                    # _101, _102...
                    n = 0
                    err = 0
                    while err < 3:
                        suffix = f"_{x}{n:02}"
                        if suffix in known:
                            err = 0
                        else:
                            url.target = path % suffix.encode("ascii")
                            res, headers = await self.head(url)
                            if res and self.get_content_length(headers) >= 1000:
                                known.add(suffix)
                                err = 0
                            else:
                                err += 1
                                if err == 3 and n < 10:
                                    n = 9
                                    err = 0
                        n += 1
                # exception, testing for _110
                suffix = "_110"
                if suffix not in known:
                    url.target = path % suffix.encode("ascii")
                    res, headers = await self.head(url)
                    if res and self.get_content_length(headers) >= 1000:
                        known.add(suffix)
            case 5:
                baselimit : int = 24 if element_id in ("6579","6967") else 10
                errlimit : int = 6 if element_id in ("1019",) else 4
                for x in range(0, baselimit):
                    #_0_1, _0_2...
                    n = 0
                    err = 0
                    while err < errlimit:
                        suffix = f"_{x}_{n}"
                        if suffix in known:
                            err = 0
                        else:
                            url.target = path % suffix.encode("ascii")
                            res, headers = await self.head(url)
                            if res and self.get_content_length(headers) >= 1000:
                                known.add(suffix)
                                err = 0
                            else:
                                err += 1
                        n += 1
            case 6:
                baselimit : int = 10
                errlimit : int = 4
                for x in range(0, baselimit):
                    #0_1, 0_2...
                    n = 0
                    err = 0
                    while err < errlimit:
                        suffix = f"{x}_{n}"
                        if suffix in known:
                            err = 0
                        else:
                            url.target = path % suffix.encode("ascii")
                            res, headers = await self.head(url)
                            if res and self.get_content_length(headers) >= 1000:
                                known.add(suffix)
                                err = 0
                            else:
                                err += 1
                        n += 1
        ts.finish()
        buffs = self.data['buffs'] # reference
        if ts.finished and len(known) > len(buffs.get(element_id, [[], []])[1]):
            buffs[element_id] = [[str(int(element_id))], list(known)]
            buffs[element_id][1].sort(key=lambda x: str(x.count('_'))+"".join([j.zfill(3) for j in x.split('_')]).zfill(20))
            self.modified = True
            self.add(element_id, ADD_BUFF)
            self.raise_flag("found_buff")
            print("Updated:", element_id, "for index:", 'buffs')

    ### Update #################################################################################################################

    # Attempt to update all given element ids
    def update_all(self : Updater, elements : list[str]) -> None:
        element_id : str
        for element_id in elements:
            self.tasks.add(self.update_element, parameters=(element_id, None))

    # Update element data by calling the corresponding function
    async def update_element(self : Updater, element_id : str, index : str|None) -> None:
        # Check if it has already been updated by the current instance, then skip if it's the case
        if element_id in self.updated_elements:
            return
        self.updated_elements.add(element_id)
        # No index provided, deduce index
        if index is None: 
            if element_id in self.data.get('background', {}):
                index = 'background'
            elif len(element_id) == 10:
                if element_id[0] == '2':
                    index = 'summons'
                elif element_id[0] == '1':
                    index = 'weapons'
                elif element_id.startswith('39') or element_id.startswith('305'):
                    index = 'npcs'
                elif element_id.startswith('38'):
                    index = 'partners'
                elif element_id.startswith('371'):
                    index = 'skins'
                elif element_id.startswith('3'):
                    index = 'characters'
            elif len(element_id) == 7:
                index = 'enemies'
            elif len(element_id) == 6:
                index = 'job'
        # Call function corresponding the index
        match index:
            case 'background':
                await self.update_background(element_id)
            case 'summons':
                await self.update_summon(element_id)
            case 'weapons':
                await self.update_weapon(element_id)
            case 'shields':
                await self.update_shield(element_id)
            case 'npcs':
                await self.update_npc(element_id)
            case 'partners':
                if element_id.endswith("000"):
                    ts : TaskStatus = TaskStatus(1000, -1) # partner is separated in ten, because of the heavy load
                    for i in range(10):
                        self.tasks.add(self.update_partner, parameters=(ts, element_id))
                else:
                    start_index : int = int(element_id[-3:])
                    await self.update_partner(
                        TaskStatus(start_index + 1, 1, start=start_index),
                        element_id[:-3] + "000"
                    )
            case 'characters'|'skins':
                await self.update_character(element_id)
            case 'enemies':
                await self.update_enemy(element_id)
            case 'job':
                await self.update_job(element_id)
            case _:
                pass

    # Update Enemy data
    async def update_enemy(self : Updater, element_id : str) -> None:
        enemies = self.data['enemies'] # reference
        # get existing file_count
        try:
            if self.ignore_file_count: raise Exception()
            file_count = self.count_file(enemies[element_id])
        except:
            file_count = 0
        # Make empty container
        data = [[], [], [], [], [], []] # general, sprite, appear, ehit, esp, esp_all
        # icon
        if (await self.head(f"{IMG_SP}assets/enemy/s/{element_id}.png"))[0]:
            data[BOSS_GENERAL].append(element_id)
        elif (await self.head(f"{IMG_SP}assets/enemy/m/{element_id}.png"))[0]:
            data[BOSS_GENERAL].append(element_id)
        # sprite
        try:
            self.extend_list(data[BOSS_SPRITE],await self.processManifest("enemy_" + element_id))
        except:
            pass
        # appear
        fn = "raid_appear_" + element_id
        for k in ("", "_2", "_3", "_4", "_5", "_6", "_7", "_8", "_9", "_shade"):
            try:
                self.extend_list(data[BOSS_APPEAR], await self.processManifest(fn + k))
            except:
                pass
        if self.count_file(data) == 0:
            return
        # ehit
        try:
            self.extend_list(data[BOSS_HIT], await self.processManifest("ehit_" + element_id))
        except:
            pass
        # esp
        fn = "esp_" + element_id
        for i in range(0, 20):
            try:
                self.extend_list(data[BOSS_SP], await self.processManifest(f"{fn}_{i:02}"))
            except:
                pass
            try:
                self.extend_list(data[BOSS_SP_ALL], await self.processManifest(f"{fn}_{i:02}_all"))
            except:
                pass
        if self.count_file(data) > file_count:
            self.modified = True
            enemies[element_id] = data
            self.add(element_id, ADD_BOSS)
            self.raise_flag("found_enemy")
            print("Updated:", element_id, "for index:", 'enemies')
            self.remove_from_uncap_queue(element_id)

    # Update Background data
    # Return True if the element exists, False otherwise
    async def update_background(self : Updater, element_id : str) -> bool:
        backgrounds = self.data['background'] # reference
        modified : bool = False
        data : list[list[str]]
        try: # retrieve container if it exists or make new one
            if isinstance(backgrounds[element_id], list):
                data = backgrounds[element_id]
            else:
               raise Exception()
        except:
            data = [[]]
        # 2 paths depending on the background file name (aka element_id)
        if element_id.startswith(("event_", "main_", "common_")):
            path : str
            # set path
            if element_id.startswith("main_"):
                path = "sp/guild/custom/bg/{}.png"
            else:
                path = "sp/raid/bg/{}.jpg"
            s : str
            # for each suffix
            for s in ("", "_a", "_b", "_c"):
                f : str = element_id + s
                if f in data[0]: # known, we skip
                    continue
                elif s == "": # empty, we know it probably exists (this function is likely called from run() or from existing data)
                    data[0].append(f)
                    modified = True
                    self.add(f, ADD_BG)
                else: # request for given suffix
                    if (await self.head(IMG + path.format(f)))[0]:
                        data[0].append(f)
                        modified = True
                        self.add(f, ADD_BG)
                    else:
                        break
        else: # type 2
            i : int = 1
            existing : set[str] = set(data[0])
            while True:
                found : bool = False
                for s in ("", "_a", "_b", "_c", "_d", "_e"):
                    f : str = f"{element_id}_{i}{s}"
                    if f not in existing:
                        if (await self.head(f"{IMG_SP}raid/bg/{f}.jpg"))[0]:
                            modified = True
                            existing.add(f)
                            self.add(f, ADD_BG)
                            found = True
                    else:
                        found = True
                if i > 2 and not found:
                    break
                i += 1
            if modified:
                data[0] = list(existing)
        if modified:
            data[0].sort()
            self.modified = True
            backgrounds[element_id] = data
            print("Updated:", element_id, "for index:", 'background')
            self.remove_from_uncap_queue(element_id)

    # Update Summon data
    async def update_summon(self : Updater, element_id : str) -> None:
        summons = self.data['summons'] # reference
        # get existing file_count
        try:
            if self.ignore_file_count: raise Exception()
            file_count = self.count_file(summons[element_id])
        except:
            file_count = 0
        # Set container
        data : list[list[str]] = [[], [], [], []] # general, call, damage, mypage
        uncaps : list[str] = []
        # main sheet
        uncap : str
        fn : str = f"{IMG_SP}assets/summon/m/{element_id}"
        for uncap in ("", "_02", "_03", "_04"):
            if (await self.head(f"{fn}{uncap}.jpg"))[0]:
                data[SUM_GENERAL].append(element_id + uncap)
                uncaps.append(uncap if uncap != "" else "")
                if uncap == "":
                    uncaps.append("_01")
            else:
                break
        if len(uncaps) == 0 and element_id not in CUT_CONTENT:
            return
        if len(data[SUM_GENERAL]) == 0 and element_id in CUT_CONTENT:
            data[SUM_GENERAL].append(element_id)
            uncaps = ["", "_01"]
        # attack
        u : str
        m : str
        for u in uncaps:
            for m in ("", "_a", "_b", "_c", "_d", "_e"):
                try:
                    fn = f"summon_{element_id}{u}{m}_attack"
                    self.extend_list(data[SUM_CALL], await self.processManifest(fn))
                except:
                    pass
        # damage
        try:
            # old summons
            self.extend_list(data[SUM_DAMAGE], await self.processManifest("summon_" + element_id))
        except:
            pass
        for u in uncaps:
            for m in ("", "_a", "_b", "_c", "_d", "_e"):
                try:
                    fn = f"summon_{element_id}{u}{m}_damage"
                    self.extend_list(data[SUM_DAMAGE], await self.processManifest(fn))
                except:
                    pass
        # mypage
        for u in uncaps:
            try:
                if u == "_01":
                    continue
                fn = f"mypage_{element_id}{u}"
                self.extend_list(data[SUM_MYPAGE], await self.processManifest(fn))
            except:
                pass
        if self.count_file(data) > file_count:
            self.modified = True
            summons[element_id] = data
            self.add(element_id, ADD_SUMM)
            print("Updated:", element_id, "for index:", 'summons')
            self.remove_from_uncap_queue(element_id)

    # Art check system for characters. Detect gendered arts, etc...
    async def artCheck(self : Updater, element_id : str, style : str, uncaps : list[str]) -> dict[str, list[bool]]:
        if element_id.startswith("38"):
            uncaps = ["01", "02", "03", "04"]
        flags : dict[str, list[bool]] = {}
        i : int
        for i in (0, 80, 90):
            j : int = 1
            while j < 9:
                uncap : str = f"{i + j:02}"
                if (uncap[0] == "0" and uncap not in uncaps) or (uncap[0] != "0" and element_id.startswith("38")):
                    break
                tasks : dict[tuple[str, str, str, str], asyncio.Task] = {}
                g : str
                m : str
                n : str
                fn : str = f"{IMG_SP}assets/npc/raid_normal/{element_id}"
                async with asyncio.TaskGroup() as tg:
                    for g in ("_1", ""): # gender
                        for m in ("_101", ""): # multi
                            for n in ("_01", ""): # null
                                tasks[(uncap, g, m, n)] = tg.create_task(self.head(f"{fn}_{uncap}{style}{g}{m}{n}.jpg"))
                positive : bool = False
                for tup, task in tasks.items():
                    if task.result()[0]:
                        positive = True
                        uncap, g, m, n = tup
                        if uncap not in flags:
                            flags[uncap] = [False, False, False]
                        flags[uncap][0] = flags[uncap][0] or (g == "_1")
                        flags[uncap][1] = flags[uncap][1] or (m == "_101")
                        flags[uncap][2] = flags[uncap][2] or (n == "_01")
                if not positive:
                    break
                j += 1
        return flags

    # Update character and skin data
    async def update_character(self : Updater, element_id : str) -> None:
        index : str = "skins" if element_id.startswith("371") else "characters"
        chara_data = self.data[index] # reference
        # get existing file_count
        try:
            if self.ignore_file_count:
                raise Exception()
            file_count = self.count_file(chara_data[element_id])
        except:
            file_count = 0
        # init
        data : list[list[str]] = [[], [], [], [], [], [], [], [], [], []] # sprite, phit, sp, aoe, single, general, sd, scene, sound, mypage
        if element_id in chara_data and chara_data[element_id] != 0:
            data[CHARA_SCENE] = chara_data[element_id][CHARA_SCENE]
            data[CHARA_SOUND] = chara_data[element_id][CHARA_SOUND]
        for style in ("", "_st2"):
            uncaps = []
            sheets = []
            altForm = False
            if index == "skins" and style != "": # skin & style check
                break
            # # # Main sheets
            tid : str = CHARA_SPECIAL_REUSE.get(element_id, element_id) # special substitution (mostly for bobobo)
            for uncap in ("01", "02", "03", "04"):
                for gender in ("", "_0", "_1"):
                    for ftype in ("", "_s2", "_0", "_1"):
                        for form in ("", "_f", "_f1", "_f2"):
                            try:
                                fn = f"npc_{tid}_{uncap}{style}{gender}{form}{ftype}"
                                sheets += await self.processManifest(fn)
                                if form == "":
                                    uncaps.append(uncap)
                                else:
                                    altForm = True
                            except:
                                if form == "":
                                    break
            self.extend_list(data[CHARA_SPRITE], sheets)
            if len(uncaps) == 0:
                if style == "":
                    return False
                continue
            # # # Assets
            # arts
            flags : dict[str, list[bool]] = await self.artCheck(element_id, style, uncaps)
            targets : list[str] = []
            sd : list[str] = []
            for uncap in flags:
                base_fn = f"{element_id}_{uncap}{style}"
                # sprites
                sd.append(base_fn)
                # other portraits
                uf = flags[uncap]
                for n in (("", "_01", "_02", "_03", "_04", "_05", "_06") if (uf[2] is True) else ("",)):
                    for g in (("", "_0", "_1") if (uf[0] is True) else ("",)):
                        for m in (("", "_101", "_102", "_103", "_104", "_105") if (uf[1] is True) else ("",)):
                            for af in (("", "_f", "_f1", "_f2") if altForm else ("",)):
                                targets.append(base_fn + af + n + g + m)
                    # different sprites
                    if g != "":
                        if (await self.head(f"{IMG_SP}assets/npc/sd/{base_fn}{g}.png"))[0]:
                            sd.append(base_fn + g)
            self.extend_list(data[CHARA_GENERAL], targets)
            self.extend_list(data[CHARA_SD], sd)
            if len(targets) == 0:
                if style == "":
                    return False
                continue
            # # # Other sheets
            # mypage
            for uncap in flags:
                try:
                    fn = f"mypage_{tid}_{uncap}{style}"
                    self.extend_list(data[CHARA_MYPAGE], await self.processManifest(fn))
                except:
                    pass
            # attack
            targets = [""]
            for i in range(1, len(uncaps)):
                targets.append("_" + uncaps[i])
            sheets = []
            if tid == MALINDA:
                for i in range(0, 7):
                    mid = tid[:-1] + str(i)
                    for t in targets:
                        for u in ("", "_2", "_3", "_4"):
                            for form in (("", "_f", "_f1", "_f2") if altForm else ("",)):
                                try:
                                    fn = f"phit_{mid}{t}{style}{u}{form}"
                                    sheets += await self.processManifest(fn)
                                except:
                                    pass
            else:
                for t in targets:
                    for u in ("", "_2", "_3", "_4"):
                        for form in (("", "_f", "_f1", "_f2") if altForm else ("",)):
                            try:
                                fn = f"phit_{tid}{t}{style}{u}{form}"
                                sheets += await self.processManifest(fn)
                            except:
                                pass
            self.extend_list(data[CHARA_PHIT], sheets)
            # ougi
            sheets = []
            for uncap in uncaps:
                if uncap not in flags:
                    print("")
                    print("Warning: Missing uncap art", uncap, "for character:", id)
                    continue
                uf = flags[uncap]
                for g in ("", "_0", "_1"):
                    for form in (("", "_f", "_f1", "_f2") if altForm else ("",)):
                        for catype in ("", "_s2", "_s3"):
                            for sub in (("",) if tid == MALINDA else ("", "_a", "_b", "_c", "_d", "_e", "_f", "_g", "_h", "_i", "_j")):
                                for ex in (("", "_1", "_2", "_3", "_4", "_5", "_6") if tid == MALINDA else ("",)):
                                    try:
                                        fn = f"nsp_{tid}_{uncap}{style}{g}{form}{catype}{sub}{ex}"
                                        sheets += await self.processManifest(fn)
                                    except:
                                        pass
            self.extend_list(data[CHARA_SP], sheets)
            # skills
            sheets = []
            for el in range(1, 15):
                try:
                    fn = f"ab_all_{tid}{style}_{el:02}"
                    sheets += await self.processManifest(fn)
                except:
                    if el < 10:
                        try:
                            fn = f"ab_all_{tid}{style}_{el}"
                            sheets += await self.processManifest(fn)
                        except:
                            pass
            self.extend_list(data[CHARA_AB_ALL], sheets)
            sheets = []
            for el in range(1, 15):
                try:
                    fn = f"ab_{tid}{style}_{el:02}"
                    sheets += await self.processManifest(fn)
                except:
                    if el < 10:
                        try:
                            fn = f"ab_{tid}{style}_{el}"
                            sheets += await self.processManifest(fn)
                        except:
                            pass
            sheets = list(dict.fromkeys(sheets)) # remove dupes
            self.extend_list(data[CHARA_AB], sheets)
        if self.count_file(data) > file_count:
            self.modified = True
            chara_data[element_id] = data
            self.tasks.add(self.update_scenes_of, parameters=(element_id, index))
            self.tasks.add(self.update_sound_of, parameters=(element_id, index))
            self.add(element_id, ADD_CHAR)
            self.raise_flag("found_character")
            # updating corresponding fate episode
            if index == 'characters':
                for k, v in self.data['fate'].items():
                    if v[FATE_LINK] == element_id:
                        self.tasks.add(self.update_all_fate, parameters=(k,), priority=0)
                        break
            print("Updated:", element_id, "for index:", index, "(Queuing secondary updates...)")
            self.remove_from_uncap_queue(element_id)

    # Update partner data. Note: It's based on charaUpdate and is terribly inefficient
    async def update_partner(self : Updater, ts : TaskStatus, element_id : str) -> None:
        partners = self.data['partners'] # reference
        is_mc : bool = element_id.startswith("389")
        lookup : set[str] = set()
        i : int
        try:
            data = partners[element_id]
            # build set of existing ids to avoid looking for them again
            for i in data[CHARA_SPRITE]:
                if i.startswith("npc_"):
                    lookup.add(i.split('_')[1])
            for i in data[CHARA_PHIT]:
                if i.startswith("phit_"):
                    lookup.add(i.split('_')[1])
            for i in data[CHARA_SP]:
                if i.startswith("nsp_"):
                    lookup.add(i.split('_')[1])
            for i in data[CHARA_AB_ALL]:
                if i.startswith("ab_all_"):
                    lookup.add(i.split('_')[2])
            for i in data[CHARA_AB]:
                if i.startswith("ab_"):
                    lookup.add(i.split('_')[1])
            for i in data[CHARA_GENERAL]:
                lookup.add(i.split('_')[0])
        except:
            data = [[], [], [], [], [], []] # sprite, phit, sp, aoe, single, general
            lookup = set()
        style = "" # placeholder, unused
        # set error
        if ts.max_err == -1:
            ts.max_err = 15 if element_id == "3890005000" else 5 # special one
        edited : bool = False
        while not ts.complete:
            tid : str = str(int(element_id) + ts.get_next_index())
            if tid in lookup:
                ts.good()
            else:
                tmp : list[list[str]] = [[], [], [], [], [], []]
                uncaps : list[str] = []
                sheets : list[str] = []
                altForm : bool = False
                # # # Assets
                # # # Main sheets
                for uncap in (("0_01", "1_01", "0_02", "1_02") if is_mc else ("01", "02", "03", "04")):
                    for gender in ("", "_0", "_1"):
                        for ftype in ("", "_s2", "_0", "_1"):
                            for form in ("", "_f", "_f1", "_f2"):
                                try:
                                    fn = f"npc_{tid}_{uncap}{style}{gender}{form}{ftype}"
                                    if fn not in lookup:
                                        sheets += await self.processManifest(fn, True)
                                    if form == "":
                                        uncaps.append(uncap)
                                    else:
                                        altForm = True
                                except:
                                    if form == "":
                                        break
                tmp[CHARA_SPRITE] = sheets
                # arts
                flags : dict[str, list[bool]] = await self.artCheck(tid, style, [])
                targets = []
                for uncap in flags:
                    # main
                    base_fn = f"{tid}_{uncap}{style}"
                    uf = flags[uncap]
                    for n in (("_01", "_02", "_03", "_04", "_05", "_06") if (uf[2] is True) else ("",)):
                        for g in (("_0", "_1") if (uf[0] is True) else ("",)):
                            for m in (("_101", "_102", "_103", "_104", "_105") if (uf[1] is True) else ("",)):
                                for af in (("", "_f", "_f1", "_f2") if altForm else ("",)):
                                    targets.append(base_fn + af + n + g + m)
                tmp[CHARA_GENERAL] = targets
                if is_mc: uncaps = ["01", "02"]
                # # # Other sheets
                # attack
                targets = [""]
                for i in range(2, len(uncaps)):
                    targets.append("_" + uncaps[i])
                attacks = []
                for t in targets:
                    for u in ("", "_2", "_3", "_4"):
                        for form in (("", "_f", "_f1", "_f2") if altForm else ("",)):
                            try:
                                fn = f"phit_{tid}{t}{style}{u}{form}"
                                if fn not in lookup: attacks += await self.processManifest(fn, True)
                            except:
                                pass
                tmp[CHARA_PHIT] = attacks
                # ougi
                attacks = []
                for uncap in uncaps:
                    try: uf = flags[uncap.split('_')[-1]]
                    except: uf = [False]
                    found = False
                    for g in (("", "_0", "_1") if (uf[0] is True) else ("",)):
                        for form in (("", "_f", "_f1", "_f2") if altForm else ("",)):
                            for catype in ("", "_s2", "_s3"):
                                for sub in ("", "_a", "_b", "_c", "_d", "_e", "_f", "_g", "_h", "_i", "_j"):
                                    try:
                                        fn = f"nsp_{tid}_{uncap}{style}{g}{form}{catype}{sub}"
                                        if fn not in lookup: attacks += await self.processManifest(fn, True)
                                        found = True
                                    except:
                                        pass
                                if found: break
                tmp[CHARA_SP] = attacks
                # skills
                attacks = []
                for el in range(1, 15):
                    try:
                        fn = f"ab_all_{tid}{style}_{el:02}"
                        if fn not in lookup:
                            attacks += await self.processManifest(fn, True)
                    except:
                        if el < 10:
                            try:
                                fn = f"ab_all_{tid}{style}_{el}"
                                sheets += await self.processManifest(fn, True)
                            except:
                                pass
                tmp[CHARA_AB_ALL] = attacks
                attacks = []
                for el in range(1, 15):
                    try:
                        fn = f"ab_{tid}{style}_{el:02}"
                        if fn not in lookup: attacks += await self.processManifest(fn, True)
                    except:
                        if el < 10:
                            try:
                                fn = f"ab_{tid}{style}_{el}"
                                sheets += await self.processManifest(fn, True)
                            except:
                                pass
                tmp[CHARA_AB] = attacks
                # verification
                l = 0
                for i, e in enumerate(tmp):
                    if len(e) > 0:
                        l += len(e)
                        data[i] += e
                if l == 0:
                    ts.bad()
                else:
                    ts.good()
                    edited = True
        if edited:
            self.modified = True
            partners[element_id] = data
            for i in range(len(data)):
                partners[element_id][i] = list(set(partners[element_id][i] + data[i]))
                partners[element_id][i].sort()
            self.add(element_id, ADD_PARTNER)
            self.raise_flag("found_character")
            print("Updated:", element_id, "for index:", 'partners')
            self.remove_from_uncap_queue(element_id)

    # used by update_npc and scene updates
    def create_npc_container(self : Updater) -> list[bool|list[str]]:
        return [False, [], []]

    # Update NPC data
    async def update_npc(self : Updater, element_id : str) -> None:
        npcs = self.data['npcs'] # reference
        # init
        data : list[list[str]|None] = self.create_npc_container() # journal flag, npc, voice
        if element_id in npcs and npcs[element_id] != 0:
            data[NPC_SCENE] = npcs[element_id][NPC_SCENE]
            data[NPC_SOUND] = npcs[element_id][NPC_SOUND]
        exist : bool = False
        if (await self.head(f"{IMG_SP}assets/npc/m/{element_id}_01.jpg"))[0]:
            data[NPC_JOURNAL] = True
            exist = True
        elif element_id.startswith("305"):
            return # don't continue for special npcs
        if not exist:
            # base scene
            base_target = self.get_scene_file_list_base(element_id)
            path : list[str] = [IMG_SP, "", element_id, "", "", ".png"]
            for u in ("", "_02", "_03"):
                for f in base_target:
                    if f != "" and u != "":
                        break
                    if u+f in data[NPC_SCENE]:
                        exist = True
                    else:
                        path[3] = u
                        path[4] = f
                        found : bool = False
                        for fpath in ("quest/scene/character/body/", "raid/navi_face/"):
                            path[1] = fpath
                            if (await self.head("".join(path)))[0]:
                                data[NPC_SCENE].append(u+f)
                                exist = True
                                found = True
                                break
                        if found:
                            break
            # base sound
            if not exist:
                base_target = ["_v_001", "_boss_v_1", "_boss_v_2", "_boss_v_10", "_boss_v_20"]
                fn = f"{SOUND}voice/{element_id}"
                for k in base_target:
                    if k not in data[NPC_SOUND]:
                        if (await self.head(f"{fn}{k}.mp3"))[0]:
                            data[NPC_SOUND].append(k)
                            exist = True
                            break
                    else:
                        exist = True
                        break
        if exist:
            self.modified = True
            npcs[element_id] = data
            self.tasks.add(self.update_scenes_of, parameters=(element_id, 'npcs'))
            self.tasks.add(self.update_sound_of, parameters=(element_id, 'npcs'))
            self.add(element_id, ADD_NPC)
            self.raise_flag("found_character")
            print("Updated:", element_id, "for index:", 'npcs', "(Queuing secondary updates...)")
            self.remove_from_uncap_queue(element_id)

    # Update Weapon data
    async def update_weapon(self : Updater, element_id : str) -> None:
        weapons = self.data['weapons'] # reference
        # get existing file_count
        try:
            if self.ignore_file_count: raise Exception()
            file_count = self.count_file(weapons[element_id])
        except:
            file_count = 0
        # init
        data : list[list[str]] = [[], [], []] # general, phit, sp
        s : str
        for s in ("", "_02", "_03"):
            # art
            if (await self.head(f"{IMG_SP}assets/weapon/m/{element_id}{s}.jpg"))[0]:
                data[WEAP_GENERAL].append(element_id + s)
            elif s == "":
                return
            else:
                break
            # attack
            u : str
            g : str
            for u in ("", "_2", "_3", "_4"):
                for g in ("", "_0", "_1"):
                    try:
                        self.extend_list(data[WEAP_PHIT], await self.processManifest(f"phit_{element_id}{s}{g}{u}"))
                    except:
                        if g == '_0':
                            break
            # ougi
            t : str
            for u in ("", "_0", "_1", "_2", "_3"):
                for t in ("", "_s2", "_s3"):
                    for g in ("", "_0", "_1"):
                        try:
                            self.extend_list(data[WEAP_SP], await self.processManifest(f"sp_{element_id}{s}{g}{u}{t}"))
                        except:
                            if g == '_0':
                                break
        # clean dupes
        if self.count_file(data) > file_count:
            data[WEAP_PHIT] = list(dict.fromkeys(data[WEAP_PHIT]))
            data[WEAP_SP] = list(dict.fromkeys(data[WEAP_SP]))
            self.modified = True
            weapons[element_id] = data
            self.add(element_id, ADD_WEAP)
            print("Updated:", element_id, "for index:", 'weapons')
            self.remove_from_uncap_queue(element_id)

    # Update Weapon data
    async def update_shield(self : Updater, element_id : str) -> None:
        shields = self.data['shields'] # reference
        if element_id not in shields:
            # art check
            if not (await self.head(f"{IMG_SP}assets/shield/m/{element_id}.jpg"))[0]:
                return
        elif isinstance(shields[element_id], list):
            return
        
        self.modified = True
        shields[element_id] = [[element_id]]
        self.add(element_id, ADD_SHIELD)
        print("Updated:", element_id, "for index:", 'shields')

    # Update Job data
    async def update_job(self : Updater, element_id : str) -> None:
        jobs = self.data['job'] # reference
        # get existing file_count
        try:
            if self.ignore_file_count: raise Exception()
            file_count = self.count_file(jobs[element_id])
        except:
            file_count = 0
        # init
        cmh = []
        colors = [int(element_id[-1])]
        alts = []
        # mh check
        fn = f"{IMG_SP}assets/leader/raid_normal/{element_id}"
        for mh in MAINHAND:
            if (await self.head(f"{fn}_{mh}_0_01.jpg"))[0]:
                cmh.append(mh)
            else:
                continue
        if len(cmh) > 0:
            # alt check
            if colors[0] == 1:
                fn = f"{IMG_SP}assets/leader/sd/{element_id[:-2]}"
                for j in (2, 3, 4, 5, 80):
                    if (await self.head(f"{fn}{j:02}_{cmh[0]}_0_01.png"))[0]:
                        if element_id in UNIQUE_SKIN:
                            await self.update_job(f"{element_id[:-2]}{j:02}")
                        else:
                            colors.append(j)
                            if j >= 80:
                                alts.append(j)
                    else:
                        continue
            # set data
            # main id, alt id, detailed id (main), detailed id (alt), detailed id (all), sd, mainhand, sprites, phit, sp, unlock, mypage
            data = [[element_id], [element_id+"_01"], [], [], [], [], cmh, [], [], [], [], [], [], []]
            
            data[JOB_ALT] = [f"{element_id}_01"] + [f"{element_id[:-2]}{j:02}_01" for j in alts]
            data[JOB_DETAIL] = [f"{element_id}_{cmh[0]}_{k}_01" for k in range(2)]
            for j in [int(element_id[-1])]+alts:
                for k in range(2):
                    data[JOB_DETAIL_ALT].append(f"{element_id[:-2]}{j:02}_{cmh[0]}_{k}_01")
            for j in colors:
                for k in range(2):
                    data[JOB_DETAIL_ALL].append(f"{element_id[:-2]}{j:02}_{cmh[0]}_{k}_01")
            for j in colors:
                data[JOB_SD].append(f"{element_id[:-2]}{j:02}")
            for h in data[JOB_ALT]:
                h1 = h.split('_', 1)[0]
                for j in range(2):
                    try:
                        self.extend_list(data[JOB_UNLOCK], await self.processManifest(f"eventpointskin_release_{h1}_{j}"))
                    except:
                        pass
            if self.count_file(data) > file_count:
                jobs[element_id] = data
                self.modified = True
                self.add(element_id, ADD_JOB)
                print("Updated:", element_id, "for index:", 'job')
                self.remove_from_uncap_queue(element_id)

    ### Job #################################################################################################################
    
    # To be called once when needed
    async def init_job_list(self : Updater) -> None:
        if self.job_list is not None:
            return
        # get existing classes
        try:
            job_list : dict[str, str] = json.loads(
                (await self.get(JS + "constant/job.js"))
                .decode('utf-8')
                .split("=", 1)[1]
                .split(";return", 1)[0]
                .replace('{', '{"')
                .replace(',', '","')
                .replace(':', '":"')
                .replace('}', '"}')
            ) # contain a list of all classes. it misses the id of the outfits however.
        except Exception as ee:
            print("Couldn't initialize the job list:", ee)
            return
        # invert pairs (+ format characters)
        job_list = {v : "".join(set(k.lower())) for k, v in job_list.items()}
        # old skins
        for e in (("125001","snt"), ("165001","stf"), ("185001", "idl")):
            job_list[e[0]] = e[1]
        # new skins
        async with asyncio.TaskGroup() as tg:
            tasks = []
            for i in range(31, 41):
                for j in range(0, 20):
                    if str(i * 100 + j)+"01" in job_list: continue
                    tasks.append(tg.create_task(self.init_job_list_check(str(i * 100 + j)+"01")))
        for t in tasks:
            r = t.result()
            if r is not None:
                job_list[r] = STRING_CHAR
        self.job_list = job_list

    # Subroutine for init_job_list
    async def init_job_list_check(self : Updater, eid : str) -> str|None:
        if (await self.head(f"{IMG_SP}assets/leader/m/{eid}_01.jpg"))[0]:
            return eid
        else:
            return None

    # Used by --job, more specific but also slower job detection system
    def search_job_detail(self : Updater, full_key_search : bool) -> None: # even slower with full_key_search but sure to find something
        print("Searching detailed job data...")
        if self.job_list is None:
            print("Couldn't retrieve job list from the game")
            return
        # key search
        for k, v in self.data['job'].items():
            if v == 0:
                continue
            if len(v[JOB_SPRITE]) == 0:
                if k in self.job_list and self.job_list[k] != STRING_CHAR:
                    self.tasks.add(self.detail_job_search, parameters=(self.job_list[k], k))
                else:
                    full_key_search = True
        # class weapon search
        weapons = self.data['weapons'] # reference
        job_wpn = self.data["job_wpn"] # reference
        for i in range(0, 999):
            err = 0
            for j in range(10):
                wid = f"1040{i:03}{j}00" # class weapons always use SSR, afaik
                if wid in weapons or wid in job_wpn:
                    err = 0
                    continue
                self.tasks.add(self.detail_job_weapon_search, parameters=(wid, ))
                err += 1
                if err > 15: break
        # full key search
        if full_key_search:
            job_keys = self.data["job_key"] # reference
            for a in STRING_CHAR:
                for b in STRING_CHAR:
                    for c in STRING_CHAR:
                        d = a+b+c
                        if d in job_keys:
                            continue
                        self.tasks.add(self.detail_job_search_single, parameters=(d, MAINHAND))

    def search_job_second_id(self : Updater, mhs : list[str]) -> None:
        print("Searching job secondary ID...")
        if len(mhs) == 0:
            mhs = MAINHAND
        job_keys = self.data["job_key"] # reference
        for a in STRING_CHAR:
            for b in STRING_CHAR:
                for c in STRING_CHAR:
                    d = a+b+c
                    if d in job_keys:
                        continue
                    self.tasks.add(self.detail_job_search_single, parameters=(d, mhs))

    # test a job mh
    async def detail_job_search(self : Updater, key : str, job : str) -> None:
        job_keys = self.data["job_key"] # reference
        cmh = self.data['job'][job][JOB_MH]
        a = key[0]
        for b in key:
            for c in key:
                d = a+b+c
                if d in job_keys and job_keys[d] is not None: continue
                passed = True
                for mh in cmh:
                    if not (await self.head(f"{MANIFEST}{d}_{mh}_0_01.js"))[0]:
                        passed = False
                        break
                if passed:
                    job_keys[d] = job
                    self.modified = True
                    print("Set", job, "to", d)

    # search for job weapon
    async def detail_job_weapon_search(self: Updater, wid : str) -> None:
        if (await self.head(f"{IMG_SP}assets/weapon/m/{wid}.jpg"))[0]:
            return
        for k in (("phit_", ""), ("phit_", "_2"), ("phit_", "_3"), ("sp_", "_s2"), ("sp_", "")):
            for g in ("", "_0"):
                if (await self.head(MANIFEST + k[0] + wid + g + k[1] + ".js"))[0]:
                    self.data["job_wpn"][wid] = None
                    self.modified = True
                    print("Possible job skin related weapon:", wid)
                    return
                else:
                    pass

    # test a job key
    async def detail_job_search_single(self : Updater, key : str, mhs : list[str]) -> None:
        for mh in mhs:
            if (await self.head(f"{MANIFEST}{key}_{mh}_0_01.js"))[0]:
                self.data["job_key"][key] = None
                self.modified = True
                print("\nUnknown job key", key, "for mh", mh)
                break
            else:
                pass

    # import job_data_export data
    def importjob(self : Updater) -> None:
        try:
            with open("json/job_data_export.json", mode="r", encoding="ascii") as f:
                tmp = json.load(f)
                if 'lookup' not in tmp or 'weapon' not in tmp:
                    raise Exception()
        except OSError as e:
            print("".join(traceback.format_exception(type(e), e, e.__traceback__)))
            print("Couldn't open json/job_data_export.json")
            return
        except Exception as e:
            print("".join(traceback.format_exception(type(e), e, e.__traceback__)))
            print("Couldn't load json/job_data_export.json")
            return
        print("Import the data from json/job_data_export.json? (y/Y)")
        if input().lower() == 'y':
            print("Importing data...")
            for jid, s in tmp["lookup"].items():
                # add job if needed
                if jid not in self.data['job']:
                    self.tasks.add(self.update_job, parameters=(jid,))
                if s is not None:
                    self.tasks.add(self.job_import_task, parameters=(jid, s, 0))
            for jid, s in tmp["weapon"].items():
                if s is not None:
                    self.tasks.add(self.job_import_task, parameters=(jid, s, 1))

    # task to verify job_data_export data and import it
    async def job_import_task(self : Updater, jid : str, s : Any, mode : int) -> None:
        match mode:
            case 0:
                # set key
                sheets = []
                for v in self.data['job'][jid][JOB_DETAIL_ALL]:
                    try:
                        if jid in UNIQUE_SKIN:
                            sheets += await self.processManifest(s + "_" + '_'.join(v.split('_')[1:3]) + "_01")
                        else:
                            sheets += await self.processManifest(s + "_" + '_'.join(v.split('_')[1:3]) + "_" + v.split('_')[0][-2:])
                    except:
                        pass
                self.data['job'][jid][JOB_SPRITE] = list(dict.fromkeys(sheets))
                self.data['job_key'][s] = jid
                self.modified = True
                print(len(sheets),"sprites set to job", jid)
            case 1:
                # phit
                sheets = []
                for u in ("", "_1", "_2", "_3"):
                    for g in ("", "_0", "_1"):
                        try:
                            sheets += await self.processManifest(f"phit_{s}{u}{g}")
                        except:
                            if g == "_0":
                                break
                if jid == "360101": # special exception for racing suit
                    try:
                        sheets += await self.processManifest("phit_racer")
                    except:
                        pass
                sheets = list(dict.fromkeys(sheets))
                self.data['job'][jid][JOB_PHIT] = sheets
                # ougi
                sheets = []
                for u in ("", "_0", "_1", "_0_s2", "_1_s2", "_0_s3", "_1_s3"):
                    try:
                        sheets += await self.processManifest(f"sp_{s}{u}")
                    except:
                        pass
                sheets = list(dict.fromkeys(sheets))
                self.data['job'][jid][JOB_SP] = sheets
                # ab_all
                sheets = []
                for u in range(1, 10):
                    try:
                        sheets += await self.processManifest(f"ab_all_{s}_{u:02}")
                    except:
                        try:
                            sheets += await self.processManifest(f"ab_all_{s}_{u}")
                        except:
                            pass
                sheets = list(dict.fromkeys(sheets))
                self.data['job'][jid][JOB_AB_ALL] = sheets
                # ab
                sheets = []
                for u in range(1, 10):
                    try:
                        sheets += await self.processManifest(f"ab_{s}_{u:02}")
                    except:
                        try:
                            sheets += await self.processManifest(f"ab_{s}_{u}")
                        except:
                            pass
                sheets = list(dict.fromkeys(sheets))
                self.data['job'][jid][JOB_AB] = sheets
                # mypage
                sheets = []
                for g in range(0, 2):
                    for mh in MAINHAND:
                        try:
                            sheets += await self.processManifest(f"mypage_{jid}_{mh}_{g}_01")
                        except:
                            pass
                sheets = list(dict.fromkeys(sheets))
                self.data['job'][jid][JOB_MYPAGE] = sheets

                print(len(self.data['job'][jid][JOB_PHIT])+len(self.data['job'][jid][JOB_SP])+len(self.data['job'][jid][JOB_AB_ALL])+len(self.data['job'][jid][JOB_AB]),"weapon sprites set to job", jid)
                self.data['job_wpn'][s] = jid
                self.modified = True

    # export job_data_export data
    def exportjob(self : Updater) -> None:
        print("Export the data to json/job_data_export.json? (y/Y)")
        if input().lower() == 'y':
            tmp = {"lookup":{}, "weapon":{}, "unset_key":[], "unset_wpn":[]}
            for k in self.data['job']:
                tmp['lookup'][k] = None
            for k in self.data['job_key']:
                if self.data['job_key'][k] is None:
                    tmp['unset_key'].append(k)
                else:
                    tmp['lookup'][self.data['job_key'][k]] = k
            for k in self.data['job_wpn']:
                if self.data['job_wpn'][k] is None:
                    tmp['unset_wpn'].append(k)
                else:
                    tmp['weapon'][self.data['job_wpn'][k]] = k
            with open("json/job_data_export.json", mode="w", encoding="ascii") as f:
                json.dump(tmp, f, ensure_ascii=True, indent=4)
                print("Job Data exported to json/job_data_export.json")

    ### Scene #################################################################################################################
    
    def search_scene_files(self : Updater, suffixes : list[str]) -> None:
        for i in range(len(suffixes)):
            if not suffixes[i].startswith("_"):
                suffixes[i] = "_" + suffixes[i]
        for invalid in ("", "_"):
            while invalid in suffixes:
                suffixes.remove(invalid)
        if len(suffixes) == 0:
            print("No valid scene file suffixes to search for")
        count : int = 0
        for t in ("npcs", "characters"):
            for element_id, dat in self.data[t].items():
                if not isinstance(dat, int):
                    self.tasks.add(self.search_scene_for, parameters=(element_id, t, suffixes), priority=3)
                    count += 1
        print(f"Searching {len(suffixes)} scene file suffixes for {count} elements...")

    async def search_scene_for(self : Updater, element_id : str, index : str, suffixes : list[str]) -> None:
        match index:
            case 'characters'|'skins':
                idx = CHARA_SCENE
                add_t = ADD_CHAR
                ref = self.data[index][element_id]
            case 'npcs':
                idx = NPC_SCENE
                add_t = ADD_NPC
                ref = self.data[index][element_id]
            case _:
                return
        for s in suffixes:
            if s not in ref[idx]:
                if (await self.head(f"{IMG_BODY}{element_id}{s}.png"))[0]:
                    ref[idx].append(s)
                    ref[idx].sort(key=lambda e: (int(e.split("_")[1]) if ("_" in e and e.split("_")[1].isnumeric()) else 0, e, len(e)))
                    self.add(element_id, add_t)
                    self.modified = True
                    print(f"'{s}' found for {element_id}, starting secondary tasks...")
                    self.tasks.add(self.update_scenes_of, parameters=(element_id, index, suffixes))
                    break
                else:
                    pass

    # update npc/character/skin scene files for given IDs
    async def update_all_scene_for_ids(self : Updater, ids : list[str] = []) -> None:
        # references
        count : int = 0
        for element_id in ids:
            if len(element_id) != 10 or not element_id.isdigit():
                continue
            elif element_id.startswith(("302","303","304")):
                self.tasks.add(self.update_scenes_of, parameters=(element_id, "characters"))
                count += 1
            elif element_id.startswith(("371",)):
                self.tasks.add(self.update_scenes_of, parameters=(element_id, "skins"))
                count += 1
            elif element_id.startswith(("399","305")):
                self.tasks.add(self.update_scenes_of, parameters=(element_id, "npcs"))
                count += 1
        print(f"Updating scenes for {count} elements...")

    # update ALL npc/character/skin scene files, time consuming, can be resumed, can be filtered
    def update_all_scene(self : Updater, filters : list[str] = []) -> None:
        self.raise_flag("use_resume")
        self.raise_flag("update_all_scene")
        if len(filters) > 0:
            for invalid in ("", "_"):
                while invalid in filters:
                    filters.remove(invalid)
        start = self.tasks.total
        for index in ("characters", "skins", 'npcs'):
            for element_id in self.data[index]:
                self.tasks.add(self.update_scenes_of, parameters=(element_id, index, filters))
        print(f"Updating scenes for {self.tasks.total - start} elements...")
        if len(self.resume["scene"]) != 0:
            print("Note: Resuming the previous update_all_scene() run...")
        if len(filters) > 0:
            print(f"Note: {len(filters)} filter(s) in use. Not matching filenames will be ignored.")
    
    # used by update_npc
    def get_scene_file_list_base(self : Updater, element_id : str = "") -> list[str]:
        if element_id in SCENE_SUFFIXES:
            ret : list[str] = SCENE_BASE_LIST.copy()
            ret.extend(SCENE_SUFFIXES[element_id].get("base", []))
            ret.extend(SCENE_SUFFIXES[element_id].get("main", []))
            ret.extend(SCENE_SUFFIXES[element_id].get("unique", []))
            return ret 
        else:
            return SCENE_BASE_LIST
    
    # set self.scene_strings if needed and return them along with base strings
    def generate_scene_file_list(self : Updater, element_id : str = "") -> tuple[list[str], list[str], list[str]]:
        # set scene strings
        # it's mostly a concatenation work
        if self.scene_strings is None:
            self.scene_strings = [{}, {}] # dict to keep order
            for main in SCENE_SUFFIXES["default"]["main"]:
                for end in SCENE_SUFFIXES["default"]["end"]:
                    if main != "" and main == end: continue
                    f = main + end
                    self.scene_strings[0][f] = None
            self.scene_strings[1] = self.scene_strings[0].copy()
            self.scene_strings[1] = list(self.scene_strings[1].keys())
            for unique in SCENE_SUFFIXES["default"]["unique"]:
                for end in SCENE_SUFFIXES["default"]["end"]:
                    if unique != "" and unique == end: continue
                    f = unique + end
                    self.scene_strings[0][f] = None
            self.scene_strings[0] = list(self.scene_strings[0].keys())
        
        if element_id in SCENE_SUFFIXES: # this part is similar to the above but for special elements with dedicated strings
            if "base" in SCENE_SUFFIXES[element_id]:
                base = SCENE_SUFFIXES["default"]["base"] + SCENE_SUFFIXES[element_id]["base"]
            else:
                base = SCENE_SUFFIXES["default"]["base"]
            if "main" in SCENE_SUFFIXES[element_id] or "end" in SCENE_SUFFIXES[element_id] or "unique" in SCENE_SUFFIXES[element_id]:
                d = {}
                for k in ("main", "unique", "end"):
                    if k not in SCENE_SUFFIXES[element_id]:
                        d[k] = SCENE_SUFFIXES["default"][k]
                    else:
                        s = set()
                        d[k] = []
                        for f in (SCENE_SUFFIXES["default"][k] + SCENE_SUFFIXES[element_id].get(k, [])):
                            if f not in s:
                                s.add(f)
                                d[k].append(f)
                A = {}
                for main in d["main"]:
                    for end in d["end"]:
                        if main != "" and main == end: continue
                        f = main + end
                        A[f] = None
                B = {}
                for unique in d["unique"]:
                    for end in d["end"]:
                        if unique != "" and unique == end: continue
                        f = unique + end
                        A[f] = None
                A = list(A.keys())
                B = list(B.keys())
            else:
                A = self.scene_strings[0]
                B = self.scene_strings[1]
            return base, A, B
        else:
            return SCENE_SUFFIXES["default"]["base"], self.scene_strings[0], self.scene_strings[1]

    # Execution flow
    #
    #   update_scenes_of
    #       v
    #   update_scene (for each uncap)
    #       v
    #   update_scene_end & (multiples) update_scene_check  (for each uncap)
    #
 
    # update the scene files of one element
    async def update_scenes_of(self : Updater, element_id : str, index : str, filters : list[str] = []) -> None:
        u : str
        uncaps : list[str]
        idx : int
        existing : set[str]
        # retrieve infos (index, index in the data, uncaps) and create existing set of file
        try:
            if element_id in self.data[index]:
                data : list[Any] = self.data[index][element_id]
                match index:
                    case 'characters'|'skins':
                        idx = CHARA_SCENE
                        uncaps = []
                        for u in data[CHARA_GENERAL]:
                            uu = u.replace(element_id+"_", "")
                            if "_" not in uu and uu.startswith("0"):
                                uncaps.append(uu)
                    case 'npcs':
                        idx = NPC_SCENE
                        uncaps = ["", "02", "03"]
                    case _:
                        return
                existing = set(data[idx])
            else:
                match index:
                    case 'characters'|'skins':
                        # Shouldn't happen
                        return
                    case 'npcs':
                        idx = NPC_SCENE
                        uncaps = ["", "02", "03"]
                    case _:
                        return
                existing = set()
        except:
            return
        if element_id not in self.resume["scene"]:
            self.resume["scene"][element_id] = []
        # retrieve strings
        base_target, main_x, uncap_x = self.generate_scene_file_list(element_id) # we save memory this way as most elements share the same strings, instead of building them on the spot
        # for each uncap...
        for u in uncaps:
            if u in {"", "01"}:
                u = ""
            else:
                u = "_" + u
            if u in self.resume["scene"].get(element_id, []): # skip if in resume file
                continue
            # start update_scene
            self.tasks.add(
                self.update_scene,
                parameters=(index, element_id, idx, u, existing, base_target, main_x if u == "" else uncap_x, filters),
                priority=3
            )

    # update character/NPC scene data
    async def update_scene(
        self : Updater,
        index : str, element_id : str, idx : int, uncap : str,
        existing : set[str], bases : list[str],
        suffixes : list[str], filters : list[str]
    ) -> None:
        ts : TaskStatus
        file_id : str = self.data['npc_replace'].get(element_id, element_id)
        checked : set[str] = set()
        # quit if npc and no uncap string existing beyond base one
        if index == 'npcs' and uncap != "" and uncap not in existing:
            # check if uncap string exists
            await self.update_scene_check(
                TaskStatus(1, 1, running=1), file_id, uncap, existing,
                index, element_id, idx, uncap
            )
            if uncap not in existing:
                self.resume["scene"][element_id].append(uncap)
                return
            checked.add(uncap)
        # check other base strings
        base : str
        f : str # file
        # test all base files
        ts = TaskStatus(1, 1, running=0)
        for base in bases:
            f = uncap + base
            ts.running += 1
            self.tasks.add(
                self.update_scene_main_check,
                parameters=(ts, element_id, file_id, f, index, uncap, idx, existing, checked, suffixes, filters, base == ""),
                priority=0
            )
        if ts.running == 0:
            self.resume["scene"][element_id].append(uncap)

    # test base files then queue suffix if it exisst OR if allow_continue
    async def update_scene_main_check(
        self : Updater,
        ts : TaskStatus, element_id : str,
        file_id : str, f : str,
        index : str, uncap : str, idx : int,
        existing : set[str], checked : set[str],
        suffixes : list[str], filters : list[str],
        allow_continue : bool
    ) -> None:
        if f not in existing:
            if f in checked:
                if not allow_continue:
                    ts.finish() # task ended
                    return
            else:
                checked.add(f)
                if len(filters) == 0 or self.file_is_matching(f, filters):
                    if (await self.head(f"{IMG_BODY}{file_id}{f}.png"))[0]:
                        existing.add(f)
                    elif not allow_continue:
                        ts.finish() # task ended
                        if ts.finished:
                            self.update_scene_end(index, element_id, idx, uncap, existing)
                        return
        for suffix in suffixes:
            if suffix == "":
                continue
            g : str = f + suffix
            if g in checked:
                continue
            checked.add(g)
            if g in existing or (len(filters) > 0 and not self.file_is_matching(g, filters)):
                continue
            ts.running += 1
            self.tasks.add(
                self.update_scene_check,
                parameters=(ts, file_id, g, existing, index, element_id, idx, uncap),
                priority=0
            )
        ts.finish() # task ended
        if ts.finished:
            self.update_scene_end(index, element_id, idx, uncap, existing)

    # end of the pipeline, wait for TaskStatus completion
    def update_scene_end(
        self : Updater,
        index : str, element_id : str,
        idx : int, uncap : str,
        existing : set[str]
    ) -> None:
        # check if the data has new strings
        if (
            (
                len(existing) > 0
                and element_id not in self.data[index]
            )
            or len(existing) > len(self.data[index][element_id][idx])
        ):
            if element_id not in self.data[index]:
                self.data[index][element_id] = self.create_npc_container()
            self.data[index][element_id][idx] = list(existing) # set it
            # and sort it
            self.data[index][element_id][idx].sort(key=lambda e: (int(e.split("_")[1]) if ("_" in e and e.split("_")[1].isnumeric()) else 0, e, len(e)))
            self.modified = True
            match index:
                case 'npcs':
                    self.add(element_id, ADD_NPC)
                case 'characters'|'skins':
                    self.add(element_id, ADD_CHAR)
            # valentine check
            if element_id not in VALENTINE_EXCLUDE:
                for k in VALENTIVEWHITE_SUFFIX:
                    if k in existing:
                        self.data['valentines'][element_id] = 0
                        break
            print("Scene file list updated for", element_id)
        # add element id and uncap to resume save
        self.resume["scene"][element_id].append(uncap)

    # request scene assets
    async def update_scene_check(
        self : Updater,
        ts : TaskStatus, file_id : str, f : str, existing : set[str],
        index : str, element_id : str,
        idx : int, uncap : str
    ) -> None:
        file : str = f"{file_id}{f}.png"
        if (await self.head(f"{IMG_BODY}{file}"))[0]:
            existing.add(f)
        ts.finish() # task ended
        if ts.finished:
            self.update_scene_end(index, element_id, idx, uncap, existing)

    ### Generic Chapter Update #################################################################################################################

    def generate_chapter_file_map(self : Updater, files : list[str]) -> dict[str, list[str]]:
        m : dict[str, list[str]] = {}
        for f in files:
            stem, suffix = f.rsplit(".", 1)
            if stem not in m:
                m[stem] = [suffix]
            else:
                m[stem].append(suffix)
        return m

    def chapter_file_map_to_list(self : Updater, m : dict[str, list[str]]) -> list[str]:
        l : list[str] = []
        for stem, suffix in m.items():
            for s in suffix:
                l.append(f"{stem}.{s}")
        l.sort(key=lambda s: "_".join([w.zfill(8) if w.isdigit() else w for w in s.split(".")[0].split("_")]))
        return l

    # generic function to update: A story chapter, a fate episode scene or an event chapter
    # horrible but can't find a better way
    async def update_chapter(self : Updater, ts : TaskStatus, index : str, element_id : str, idx : int, url : str, base_stem : str, existing : dict[str, list[str]]) -> None:
        is_old : bool = "tuto_scene" in base_stem # check for MSQ tutorial
        Z : int = 1 # zfill value used in the filename
        # some exceptions require Zfill = 2
        try: # use try: to avoid crashes in some cases
            if (
                "tuto_scene" in base_stem
                or (
                    base_stem.startswith("scene_cp")
                    and int(base_stem[len("scene_cp"):].split("_", 1)[0]) < 90
                )
            ):
                Z = 2
        except:
            pass
        loop_err_limit : int = 60 if index == "story0" and element_id == "191" else 15
        # used to reduce the load (see further below)
        max_known : int = 0
        for k in existing:
            if not k.startswith(base_stem):
                continue
            i = len(base_stem) + 1
            j = i
            while j < len(k) and k[j] in "0123456789":
                j += 1
            kk = k[i:j]
            if kk.isdigit():
                max_known = max(int(kk), max_known)
        
        async def test_file(f) -> bool:
            if f in existing:
                return True
            found : bool = False
            for ext in ('png', 'jpg'):
                file_url = f"{url}{f}.{ext}"
                if (await self.head(file_url))[0]:
                    if f not in existing:
                        existing[f] = [ext]
                    else:
                        existing[f].append(ext)
                    found = True
            return found
        
        while not ts.complete:
            i : int = ts.get_next_index() # next ID to check
            stem : str = f"{base_stem}_{i:0{Z}}"
            good : bool = False # flag to determine if we have at least a positive match
            flag : bool = False # flag used along the way
            for k in ("", "_up", "_ef", "_shadow"):
                # there are likely more variations but I don't want to add pointless files to slow it down further
                if await test_file(f"{stem}{k}"):
                    flag = True
                    good = True
            # Checking for base_NUMX.ext (no underscore)
            for ss in (("a", "b", "c", "d", "e", "f"), ("1", "2", "3", "4", "5", "6")):
                for k in ss:
                    if await test_file(f"{stem}{k}"):
                        flag = True
                        good = True
            # Check the variations (yes, it's slow)
            # Checking for base_NUM_C.ext
            for k in string.ascii_lowercase:
                found = False
                if await test_file(f"{stem}_{k}"):
                    flag = True
                    found = True
                    good = True
                # And for base_NUM_CX.ext
                for ss in (("a", "b", "c", "d", "e", "f"), ("1", "2", "3", "4", "5")):
                    for kkk in ss:
                        if await test_file(f"{stem}_{k}{kkk}"):
                            flag = True
                            found = True
                            good = True
                if not found: # stop if no files found for this particular variation
                    break
            # if NOTHING found until now OR we're in the MSQ tutorial
            if not flag or is_old:
                # We test another filename format
                # base_00
                for k in ("", "_up", "_shadow"):
                    if await test_file(f"{stem}_00{k}"):
                        good = True
                err = 0
                i = 1
                # now test ALL numbered variations
                # base_II.ext
                # they are in sequence usually
                while i < 1000 and err < loop_err_limit:
                    k = f"{i:0{Z}}"
                    if await test_file(f"{stem}_{k}"):
                        good = True
                        err = 0
                        # these variations are only possible if the above file exists (in theory)
                        for kk in string.ascii_lowercase:
                            found = False
                            if await test_file(f"{stem}_{k}_{kk}"):
                                found = True
                            for ss in (("a", "b", "c", "d", "e", "f"), ("1", "2", "3", "4", "5")):
                                for kkk in ss:
                                    if await test_file(f"{stem}_{k}_{kk}{kkk}"):
                                        found = True
                            if not found:
                                break
                    else:
                        err += 1
                    i += 1
            # check if we found at least ONE file
            if good:
                ts.good()
            elif i > max_known: # only sets bad if we know there are no other files after
                # note: this permits to set a low max_err value and still get a good coverage
                # without making an enormous amount of requests. This whole thing is still bad tho.
                ts.bad()
                # additional check: Some chapters jump to index 30
                # so we reset and jump if max_err is reached
                if ts.err == ts.max_err and ts.index < 30:
                    ts.index = 30
                    ts.err = 0
        ts.finish()
        # all tasks for this chapter finished
        # the last one is in charge of cleaning it up
        if ts.finished and len(existing) > 0:
            data = self.data[index] # reference
            # if data has changed (or we have matches and no data in index)
            result : list[str] = self.chapter_file_map_to_list(existing)
            if (len(result) > 0 and element_id not in data) or (element_id in data and len(result) > len(data[element_id][idx])):
                # create data if not initialized
                if element_id not in data:
                    match index:
                        case "events":
                            data[element_id] = self.create_event_container()
                        case "free"|"story0"|"story1":
                            data[element_id] = [[]]
                        case "fate":
                            data[element_id] = [[],[],[],[],None]
                # set data
                data[element_id][idx] = result
                # add to changelog (and set flag) if not done yet (using self.addition to check)
                if element_id not in self.addition:
                    match index:
                        case "events":
                            if data[element_id][EVENT_CHAPTER_COUNT] == -1:
                                data[element_id][EVENT_CHAPTER_COUNT] = 0
                            if not self.add(element_id, ADD_EVENT):
                                print("Updated:", element_id, "for index:", index)
                            self.raise_flag("found_event")
                        case "free":
                            if not self.add(element_id, ADD_FREE):
                                print("Updated:", element_id, "for index:", index)
                        case "story0":
                            if not self.add(element_id, ADD_STORY0):
                                print("Updated:", element_id, "for index:", index)
                        case "story1":
                            if not self.add(element_id, ADD_STORY1):
                                print("Updated:", element_id, "for index:", index)
                        case "fate":
                            if not self.add(element_id, ADD_FATE):
                                print("Updated:", element_id, "for index:", index)
                            self.raise_flag("found_fate")
                # raise modified flag
                self.modified = True

    ### Event #################################################################################################################
    
    # Use the wiki to build a list of existing events with their start date. Note: It needs to be updated for something more efficient
    async def get_event_list(self : Updater) -> list[str]:
        try:
            l = MISSING_EVENTS # missing events
            # add our special events
            for k in SPECIAL_EVENTS:
                l.append(k)
            # try to access the wiki
            if not self.use_wiki:
                raise Exception()
            data = await self.get_wiki("https://gbf.wiki/index.php?title=Special:CargoExport&tables=event_history&fields=time_start,name&format=json&limit=20000", get_json=True)
            # retrieve the start date from each event
            for e in data:
                t = e['time start'].split(' ', 1)[0].split('-')
                t = f"{t[0][2:]}{t[1]:02}{t[2]:02}" # and create a date from it
                l.append(t)
        except:
            pass
        # remove dupes and sort
        l = list(set(l))
        l.sort()
        return l
    
    # convert event id string to day count integer ((year x 12 + month) x 31 + day), used for comparison purposes
    def ev2daycount(self : Updater, ev : str) -> int:
        return (int(ev[:2]) * 12 + int(ev[2:4])) * 31 + int(ev[4:6])
    
    # create the array containing the event data
    # the one for events is quite big, so I'm using a function to not miss a list somewhere
    def create_event_container(self : Updater) -> list:
        l = [-1, "", None, None]
        while len(l) < EVENT_CHAPTER_START:
            l.append([])
        for i in range(EVENT_MAX_CHAPTER):
            l.append([])
        l.append([])
        return l
    
    # exactly what the name implies. A specific list of events can also be provided to only update those
    def update_all_event(self : Updater, events : list[str], forceflag : bool = False) -> None:
        if len(events) == 0:
            if forceflag: # shouldn't be used without specific events
                return
            evt_data = self.data['events'] # reference
            events = [ev for ev in evt_data if (evt_data[ev][EVENT_CHAPTER_COUNT] >= 0 or evt_data[ev][EVENT_THUMB] is not None)]
        print("Updating", len(events), "event(s)...")
        for ev in events:
            self.tasks.add(self.update_event, parameters=(ev, forceflag))

    # also a pretty implicit name
    async def check_new_event(self : Updater) -> None:
        print("Searching new event data...")
        self.raise_flag("checking_event")
        evt_data = self.data['events'] # reference
        # get today date
        nowd : datetime = datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(seconds=32400)
        now : int = int(f"{str(nowd.year)[2:]}{nowd.month:02}{nowd.day:02}")
        now_day = self.ev2daycount(str(now))
        # and the event list
        known_events : list[str] = await self.get_event_list()
        # go over that list
        for ev in known_events:
            if not ev.isdigit(): # our special ids (such as babyl0)
                if ev not in evt_data: # not set, update this event
                    print("Checking special event:", ev)
                    evt_data[ev] = self.create_event_container()
                    evt_data[ev][EVENT_CHAPTER_COUNT] = 0
                    self.tasks.add(self.update_event, parameters=(ev,), priority=3)
            elif ev in evt_data: # this event already exists
                if now >= int(ev) and now_day - self.ev2daycount(ev) <= 14: # if happened in the last 14 days, we try to update again (mostly for daily skits)
                    print("Checking existing event:", ev)
                    self.tasks.add(self.update_event, parameters=(ev,), priority=3)
            else: # if the date is in the past, update, we skip anything else
                if now >= int(ev):
                    print("Checking new event:", ev)
                    self.tasks.add(self.check_event_exist, parameters=(ev,), priority=3)

    # we check if we can access voice lines to detect if an event is accessible and its number of chapters. This solution isn't perfect
    async def check_event_exist(self : Updater, element_id : str) -> None:
        highest : int = -1
        evt_data = self.data['events'] # reference
        # load data set by user with the scene reader script
        try:
            with open(f"tools/scene/{element_id}.json", mode="r", encoding="utf-8") as f:
                images = json.load(f)
            container = self.create_event_container() if element_id not in evt_data else evt_data[element_id]
            modifieds : set[int] = set()
            for img in images:
                if "_cp" in img:
                    cp : int = int(img.split("_cp", 1)[1].split("_", 1)[0])
                    if cp > highest:
                        highest = cp
                    didx = EVENT_CHAPTER_START+cp-1 if cp > 0 else EVENT_INT
                    if img not in container[didx]:
                        container[didx].append(img)
                        modifieds.add(didx)
                elif "_ep" in img:
                    cp : int = int(img.split("_ep", 1)[1].split("_", 1)[0])
                    if cp > highest:
                        highest = cp
                    didx = EVENT_CHAPTER_START+cp-1 if cp > 0 else EVENT_INT
                    if img not in container[didx]:
                        container[didx].append(img)
                        modifieds.add(didx)
                elif "_op_" in img:
                    if img not in container[EVENT_OP]:
                        container[EVENT_OP].append(img)
                        modifieds.add(EVENT_OP)
                elif "_ed_" in img or "_ed2_" in img:
                    if img not in container[EVENT_ED]:
                        container[EVENT_ED].append(img)
                        modifieds.add(EVENT_ED)
                else:
                    print("Debug: Unknown image in json", img)
            if len(modifieds) > 0:
                for idx in modifieds:
                    container[idx].sort(key=lambda s: "_".join([w.zfill(8) if w.isdigit() else w for w in s.split("_")]))
                evt_data[element_id] = container
                if highest > 0 and highest > evt_data[element_id][EVENT_CHAPTER_COUNT]:
                    evt_data[element_id][EVENT_CHAPTER_COUNT] = highest + 1
        except:
            pass
        if element_id in COLLAB_MAX_CHAPTERS:
            # just bypass
            if element_id not in evt_data: # add container in index if it doesn't exist yet
                evt_data[element_id] = self.create_event_container()
            evt_data[element_id][EVENT_CHAPTER_COUNT] = 0
            self.tasks.add(self.update_event, parameters=(element_id,), priority=3)
        else:
            if highest < 0:
                highest = 0
            alt_format = (element_id.isdigit() and int(element_id) == 241017) # bandaid for this particular event
            ts : TaskStatus = TaskStatus(-1, 1, running=0) # used to share the highest number of chapter found
            ts.index = highest
            for i in range(highest, EVENT_MAX_CHAPTER): # create takes for each chapter and possible sub episode and quest
                for j in range(1, 3):
                    for k in range(1, 3):
                        self.tasks.add(self.check_event_voice_line, parameters=(ts, element_id, i, f"{VOICE}scene_evt{element_id}_cp{i}_q{j}_s{k}0"), priority=2)
                        ts.running += 1
                        if alt_format: # bandaid
                            self.tasks.add(self.check_event_voice_line, parameters=(ts, element_id, i, f"{VOICE}scene_evt20{element_id}_cp{i}_q{j}_s{k}0"), priority=2)
                            ts.running += 1

    # check voice line existence
    async def check_event_voice_line(self : Updater, ts : TaskStatus, element_id : str, cp : int, uri : str) -> None:
        # we look over the 20 first lines to check if one exists
        for m in range(1, 20):
            if cp <= ts.index:
                break
            if (await self.head(f"{uri}_{m}.mp3"))[0]:
                # note: we don't bother checking for variations, this function is simply trying to find ONE file
                if cp > ts.index:
                    ts.index = cp # we use the TaskStatus index variable to store the highest chapter we encountered
                break
        ts.finish()
        # the very last task is in charge of cleaning up
        if ts.finished:
            evt_data = self.data['events'] # reference
            if element_id not in evt_data: # add container in index if it doesn't exist yet
                evt_data[element_id] = self.create_event_container()
            if ts.index != -1: # if index not -1, we found a chapter
                evt_data[element_id][EVENT_CHAPTER_COUNT] = ts.index + 1 # set it
                self.tasks.add(self.update_event, parameters=(element_id,), priority=3)

    # Update an event data
    async def update_event(self : Updater, element_id : str, forceflag : bool = False) -> None:
        evt_data = self.data['events'] # reference
        TASK_SPREAD : int = 10
        if element_id not in evt_data: # add container to index if not set
            evt_data[element_id] = self.create_event_container()
        # we must have a valid chapter count (==0 : undefined but valid event, >=0 : chapter count)
        if forceflag or evt_data[element_id][EVENT_CHAPTER_COUNT] >= 0:
            name : str = SPECIAL_EVENTS.get(element_id, element_id) # retrieve file name id if special event
            prefix : str = "evt" if name.isdigit() else "" # and change prefix if the file name is special
            no_prefix : bool = element_id.startswith("arca") # only for arcarum assets
            existings : list[dict[str, list[str]]] = [ # generate maps of existing files
                self.generate_chapter_file_map(evt_data[element_id][i])
                for i in range(EVENT_OP, EVENT_SKY)
            ]
            ch_count : int = min(
                EVENT_MAX_CHAPTER,
                (
                    # get the number of chapter to check
                    evt_data[element_id][EVENT_CHAPTER_COUNT]
                    if not forceflag and evt_data[element_id][EVENT_CHAPTER_COUNT] > 0 and element_id not in COLLAB_MAX_CHAPTERS
                    else EVENT_MAX_CHAPTER
                )
            )
            ts : TaskStatus
            # chapters
            if not no_prefix:
                for i in range(0, ch_count+1):
                    fn = f"scene_{prefix}{name}_cp{i:02}"
                    ts = TaskStatus(200, 5, running=TASK_SPREAD)
                    didx = EVENT_CHAPTER_START+i-1 if i > 0 else EVENT_INT
                    for n in range(TASK_SPREAD):
                        self.tasks.add(self.update_chapter, parameters=(ts, 'events', element_id, didx, IMG_BODY, fn, existings[didx - EVENT_OP]), priority=2)
                    if i < 10:
                        fn = f"scene_{prefix}{name}_cp{i:}"
                        ts = TaskStatus(200, 5, running=TASK_SPREAD)
                        for n in range(TASK_SPREAD):
                            self.tasks.add(self.update_chapter, parameters=(ts, 'events', element_id, didx, IMG_BODY, fn, existings[didx - EVENT_OP]), priority=2)
                # opening
                fn = f"scene_{prefix}{name}_op"
                ts = TaskStatus(200, 5, running=TASK_SPREAD)
                for n in range(TASK_SPREAD):
                    self.tasks.add(self.update_chapter, parameters=(ts, 'events', element_id, EVENT_OP, IMG_BODY, fn, existings[EVENT_OP - EVENT_OP]), priority=2)
                # ending
                fn = f"scene_{prefix}{name}_ed"
                ts = TaskStatus(200, 5, running=TASK_SPREAD)
                for n in range(TASK_SPREAD):
                    self.tasks.add(self.update_chapter, parameters=(ts, 'events', element_id, EVENT_ED, IMG_BODY, fn, existings[EVENT_ED - EVENT_OP]), priority=2)
                # ending 2
                fn = f"scene_{prefix}{name}_ed2"
                ts = TaskStatus(200, 5, running=TASK_SPREAD)
                for n in range(TASK_SPREAD):
                    self.tasks.add(self.update_chapter, parameters=(ts, 'events', element_id, EVENT_ED, IMG_BODY, fn, existings[EVENT_ED - EVENT_OP]), priority=2)
                # others
                fn = f"scene_{prefix}{name}"
                ts = TaskStatus(200, 5, running=TASK_SPREAD)
                for n in range(TASK_SPREAD):
                    self.tasks.add(self.update_chapter, parameters=(ts, 'events', element_id, EVENT_INT, IMG_BODY, fn, existings[EVENT_INT - EVENT_OP]), priority=2)
                if element_id == "babyl0": # special exception (only for babyl right now)
                    for ss in range(1, 30):
                        fn = f"scene_babeel_01_ed{ss}"
                        ts = TaskStatus(200, 5, running=TASK_SPREAD)
                        for n in range(TASK_SPREAD):
                            self.tasks.add(self.update_chapter, parameters=(ts, 'events', element_id, EVENT_ED, IMG_BODY, fn, existings[EVENT_ED - EVENT_OP]), priority=2)
                        fn = f"scene_babeel_ed{ss}"
                        ts = TaskStatus(200, 5, running=TASK_SPREAD)
                        for n in range(TASK_SPREAD):
                            self.tasks.add(self.update_chapter, parameters=(ts, 'events', element_id, EVENT_ED, IMG_BODY, fn, existings[EVENT_ED - EVENT_OP]), priority=2)
                elif element_id == "solom0": # special exception (for evoker solomonis)
                    for i in range(0, ch_count+1):
                        fn = f"scene_{prefix}{name}_ep{i:01}"
                        ts = TaskStatus(200, 10, running=TASK_SPREAD)
                        didx = EVENT_CHAPTER_START+i-1 if i > 0 else EVENT_INT
                        for n in range(TASK_SPREAD):
                            self.tasks.add(self.update_chapter, parameters=(ts, 'events', element_id, didx, IMG_BODY, fn, existings[didx - EVENT_OP]), priority=2)
            else: # no prefix mode, only used for arcarum
                if element_id == "arca00": # special for main arca scene assets
                    if len(evt_data[element_id][EVENT_INT]) == 0:
                        evt_data[element_id][EVENT_INT] = ["arcarum_map.png", "arcarum_map_a.png"]
                        self.modified = True
                        print("Updated: arca00 for index: events")
                    return
                fn = name
                ts = TaskStatus(200, 5, running=TASK_SPREAD)
                for n in range(TASK_SPREAD):
                    self.tasks.add(self.update_chapter, parameters=(ts, 'events', element_id, EVENT_INT, IMG_BODY, fn, existings[EVENT_ED - EVENT_OP]), priority=2)

    ### Event Thumbnail #################################################################################################################

    async def update_all_event_thumbnail(self : Updater) -> None:
        # 70000 range: Normal events
        ts : TaskStatus = TaskStatus(2000, 50)
        for i in range(20):
            self.tasks.add(self.update_event_thumbnail, parameters=(7001, ts))
        # 90000 range: Special events
        ts = TaskStatus(800, 50)
        for i in range(20):
            self.tasks.add(self.update_event_thumbnail, parameters=(9001, ts))
        # Temp fix: Cygames seem to be running out of ID and moved newer events to 98XXX
        ts = TaskStatus(200, 50)
        for i in range(20):
            self.tasks.add(self.update_event_thumbnail, parameters=(9801, ts)) # 98000 range

    async def update_event_thumbnail(self : Updater, start : int, ts : TaskStatus) -> None:
        eventthumb = self.data['eventthumb'] # reference
        while not ts.complete:
            i : int = start+ts.get_next_index() # get next id
            f : str = f"{i}0"
            if f not in eventthumb:
                if (await self.head(f"{IMG_SP}archive/assets/island_m2/{f}.png"))[0]:
                    eventthumb[f] = 0 # set it in memory
                    self.modified = True
                    print("New event thumbnail", f)
                    ts.good()
                else:
                    ts.bad()
            else:
                ts.good()

    # function to import or export (controlled by in_or_out) manual_event_thumbnail.json
    def update_manual_event(self : Updater) -> None:
        evt_data = self.data['events'] # reference
        try:
            print("Checking manual_event.json...")
            with open("json/manual_event.json", mode="r", encoding="utf-8") as f:
                data = json.load(f)
            updated_lookup : dict[str, list[str]] = {}
            # check if must be updated
            updated : bool = False
            for event_id in self.data['eventthumb']:
                if event_id not in data:
                    data[event_id] = {
                        "name":"",
                        "event_ids":[],
                        "sidestory_id":None
                    }
                    updated = True
                    print("Added", event_id, "to json/manual_event.json")
            for element_id, evdata in evt_data.items():
                if evdata[EVENT_THUMB] is not None:
                    if str(evdata[EVENT_THUMB]) not in data:
                        data[str(evdata[EVENT_THUMB])] = {
                            "name":"",
                            "event_ids":[element_id],
                            "sidestory_id":evdata[EVENT_SIDE]
                        }
                        updated = True
            # check if data must be imported
            table : dict[str, list] = {}
            for element_id, evdata in evt_data.items():
                if not isinstance(evdata, int):
                    table[element_id] = [None, None, ""] # thumb_id, side_id
            for thumb_id, obj in data.items():
                # lookup string
                if (
                    len(obj["event_ids"]) > 0
                    and obj.get("name", None) is not None
                    and obj["name"] != ""
                ):
                    lookup_name : str = (
                        obj["name"]
                        .lower()
                        .replace(",", " ")
                        .replace(".", " ")
                        .replace("!", " ")
                        .replace("?", " ")
                        .replace(" - ", " ")
                        .replace("  ", " ")
                        .replace("  ", " ")
                        .strip()
                    )
                    if lookup_name not in updated_lookup:
                        updated_lookup[lookup_name] = []
                    updated_lookup[lookup_name].extend(obj["event_ids"])
                # processing data
                side_id : str|None = obj["sidestory_id"]
                ev_name : str = obj["name"]
                for element_id in obj["event_ids"]:
                    if element_id in table:
                        if table[element_id][0] is not None:
                            print("Warning:", element_id, "is set twice in json/manual_event.json")
                        else:
                            table[element_id][0] = thumb_id
                        if side_id is not None:
                            if table[element_id][1] is None:
                                # no point in repeating the warning above
                                table[element_id][1] = side_id
                        if ev_name != "":
                            if table[element_id][2] == "":
                                table[element_id][2] = ev_name
            for element_id, val in table.items():
                thumb_id, side_id, ev_name = val[0], val[1], val[2]
                if evt_data[element_id][EVENT_THUMB] != thumb_id:
                    evt_data[element_id][EVENT_THUMB] = thumb_id
                    self.modified = True
                    print("Updated thumbnail for", element_id)
                if evt_data[element_id][EVENT_SIDE] != side_id:
                    evt_data[element_id][EVENT_SIDE] = side_id
                    self.modified = True
                    print("Updated side story for", element_id)
                if evt_data[element_id][EVENT_NAME] != ev_name:
                    evt_data[element_id][EVENT_NAME] = ev_name
                    self.modified = True
                    print("Updated event name for", element_id)
            # update file
            if updated:
                keys = list(data.keys())
                keys.sort()
                data = {k:data[k] for k in keys}
                with open("json/manual_event.json", mode="w", encoding="utf-8") as f:
                    json.dump(data, f, separators=(',', ':'), ensure_ascii=False, indent=0)
                print("json/manual_event.json updated")
            # update event lookup
            keys : list[str] = list(updated_lookup.keys())
            keys.sort()
            updated_lookup = {k : sorted(updated_lookup[k]) for k in keys}
            if updated_lookup != self.data["evt_lookup"]:
                self.data["evt_lookup"] = updated_lookup
                self.modified = True
                print("Event lookup has been updated")
        except Exception as e:
            print(e)
            print("An unexpected error occured while processing json/manual_event.json")

    ### Story #################################################################################################################

    # Update every (unset) story chapters
    def update_all_story(self : Updater, arc : int, limit : int|None) -> None:
        if arc < -1 or arc > 1:
            return
        if arc >= 0:
            print(f"Searching new story arc {arc} data...")
        else:
            print("Searching new free quest data...")
        if limit is None or limit < 1: # upate limit accordingly
            try:
                limit = MSQ_LAST_CHAPTER[arc]
            except:
                print("An error occured while reading the Chapter count")
                return
        existing : dict[str, list[str]]
        ts : TaskStatus
        # special recap chapters
        index : str = (f"story{arc}") if arc >= 0 else "free"
        msq_data = self.data[index] # reference
        for k in MSQ_SPECIALS[arc]:
            if k not in msq_data:
                if k not in msq_data:
                    msq_data[k] = [[]]
                existing = self.generate_chapter_file_map(msq_data[k][STORY_CONTENT])
                ts : TaskStatus
                f : str
                match k[0]:
                    case "r":
                        ts = TaskStatus(200, 10, running=10)
                        f = "_skip" + MSQ_SPECIALS[arc][k]
                    case "c":
                        ts = TaskStatus(200, 10, running=10)
                        f = MSQ_SPECIALS[arc][k]
                    case _:
                        match k:
                            case "191": # ending I
                                ts = TaskStatus(200, 10, running=10)
                                f = MSQ_SPECIALS[arc][k]
                            case _:
                                continue
                for n in range(10):
                    self.tasks.add(self.update_chapter, parameters=(ts, index, k, STORY_CONTENT, IMG_BODY, "scene" + f, existing), priority=2)
        # chapters
        start : int = (
            1 if arc < 0 else 0
        )
        for i in range(start, limit + 1):
            element_id = f"{i:03}"
            if element_id not in msq_data and element_id not in MSQ_SPECIALS[arc]:
                if element_id not in msq_data:
                    msq_data[element_id] = [[]]
                # set file name
                match arc:
                    case 1:
                        if i == 0:
                            fn = "scene_pt02_cpop"
                        else:
                            fn = "scene_pt02_cp" + element_id
                    case 0:
                        if i == 0:
                            fn = "tuto_scene"
                        else:
                            fn = f"scene_cp{i}"
                    case -1:
                        fn = f"scene_free{i}"
                    case _:
                        break
                existing = self.generate_chapter_file_map(msq_data[element_id][STORY_CONTENT])
                ts = TaskStatus(200, 10, running=10)
                for n in range(10):
                    self.tasks.add(self.update_chapter, parameters=(ts, index, element_id, STORY_CONTENT, IMG_BODY, fn, existing), priority=2)
                if arc > -1: # not for free quests
                    for q in range(1, 6):
                        ts = TaskStatus(200, 10, running=10)
                        for n in range(10):
                            self.tasks.add(self.update_chapter, parameters=(ts, index, element_id, STORY_CONTENT, IMG_BODY, fn + "_q" + str(q), existing), priority=2)

    ### Fate #################################################################################################################

    # load manual_fate.json, update it if needed and load/use its content if needed
    def update_manual_fate(self : Updater) -> None:
        try:
            with open("json/manual_fate.json", mode="r", encoding="utf-8") as f:
                data = json.load(f)
            print("Checking manual_fate.json...")
            modified = False
            # checking matching
            fate_data = self.data['fate'] # reference
            for k, v in data.items():
                if v is not None:
                    if k not in fate_data:
                        fate_data[k] = [[], [], [], [], v]
                        self.modified = True
                    elif fate_data[k][FATE_LINK] == None:
                        fate_data[k][FATE_LINK] = v
                        self.modified = True
                    else:
                        if v != fate_data[k][FATE_LINK]:
                            print("Mismatched ID for fate", k)
                else:
                    if k in fate_data and fate_data[k][FATE_LINK] is not None:
                        data[k] = fate_data[k][FATE_LINK]
                        modified = True
            # checking missing slots
            try:
                max_id = max([int(k) for k in list(fate_data.keys())])
                for i in range(1, max_id+1):
                    fi = f"{i:04}"
                    if fi not in data:
                        if fi in fate_data and fate_data[fi][FATE_LINK] is not None:
                            data[fi] = fate_data[fi][FATE_LINK]
                        else:
                            data[fi] = None
                        modified = True
            except:
                pass
            if modified:
                keys = list(data.keys())
                keys.sort()
                data = {k:data[k] for k in keys}
                with open("json/manual_fate.json", mode="w", encoding="utf-8") as f:
                    json.dump(data, f, separators=(',', ':'), ensure_ascii=False, indent=0)
                print("manual_fate.json updated")
        except Exception as e:
            print("Error checking manual_fate.json")
            print("Exception:", e)

    # get the latest/highest fate id
    def get_latest_fate(self : Updater) -> int:
        try:
            return max([int(k) for k in self.data['fate']]) # highest id in the index
        except:
            try:
                return len(self.data['characters']) # else the number of characters
            except:
                return 999 # else a placeholder

    # start tasks to check for a fate content
    # can set up to two file names to check, for an uncap level (see update_all_fate)
    async def check_fate(self : Updater, element_id : str, index : int, fid : str, nameA : str|None, epA_check : bool, nameB : str|None, epB_check : bool) -> None:
        ts : TaskStatus
        existing = self.generate_chapter_file_map(self.data['fate'].get(fid, [[], [], [], [], None])[index])
        MAX_ERR : int = 30
        if nameA is not None:
            # nameA
            ts = TaskStatus(200, MAX_ERR, running=10)
            for n in range(10):
                self.tasks.add(self.update_chapter, parameters=(ts, 'fate', fid, index, IMG_BODY, nameA, existing), priority=2)
            if epA_check:
                for q in range(1, 5):
                    ts = TaskStatus(200, MAX_ERR, running=10)
                    for n in range(10):
                        self.tasks.add(self.update_chapter, parameters=(ts, 'fate', fid, index, IMG_BODY, f"{nameA}_ep{q}", existing), priority=2)
        if nameB is not None:
            # nameB
            ts = TaskStatus(200, MAX_ERR, running=10)
            for n in range(10):
                self.tasks.add(self.update_chapter, parameters=(ts, 'fate', fid, index, IMG_BODY, nameB, existing), priority=2)
            if epB_check:
                for q in range(1, 5):
                    ts = TaskStatus(200, MAX_ERR, running=10)
                    for n in range(10):
                        self.tasks.add(self.update_chapter, parameters=(ts, 'fate', fid, index, IMG_BODY, f"{nameB}_ep{q}", existing), priority=2)

    # Update all fate data (or the ones specified)
    # param can be:
    # None : Every fates are checked
    # a number : The corresponding fate is checked
    # a range (START-END included, format) : To check multiple episodes
    # last (a string) : To check most recent fates
    async def update_all_fate(self : Updater, param : str|None = None) -> None:
        # parse param
        try:
            if param is None or param == "":
                raise Exception()
            elif param == "last":
                self.raise_flag("checking_event")
                max_chapter = self.get_latest_fate() + 5
                min_chapter = max_chapter - 8
            else:
                try:
                    min_chapter = int(param)
                    max_chapter = min_chapter
                except:
                    min_chapter, max_chapter = param.split("-")
                    min_chapter = int(min_chapter)
                    max_chapter = int(max_chapter)
        except:
            max_chapter = self.get_latest_fate() + 5
            min_chapter = 1
        min_chapter = max(1, min_chapter)
        if max_chapter < min_chapter:
            return
        if max_chapter == min_chapter:
            print("Checking fate episode:", min_chapter)
        else:
            print("Checking fate episode", min_chapter, "to", max_chapter)
        # check unique fates added via manual_fate.json (currently for baha and lucifer)
        fate_data = self.data['fate'] # reference
        for fid, v in fate_data.items():
            if not fid.isdigit() and len(v[0])+len(v[1])+len(v[2])+len(v[3]) == 0: # id not digit and data empty
                self.tasks.add(self.check_fate, parameters=(fid, FATE_UNCAP_CONTENT, fid, f"scene_ult_{fid}", True, None, False)) # only check this one for now
        # chapters
        chara_data = self.data['characters'] # reference
        for i in range(min_chapter, max_chapter+1):
            element_id = f"{i:03}"
            fid = f"{i:04}"
            # check base level
            self.tasks.add(self.check_fate, parameters=(element_id, FATE_CONTENT, fid, f"scene_chr{element_id}", False, f"scene_fate_chr{element_id}", False))
            # check uncaps (only if corresponding chara exists in memory and is set via manual_fate.json)
            if fid in fate_data and fate_data[fid][FATE_LINK] is not None:
                cid = fate_data[fid][FATE_LINK]
                if cid in chara_data:
                    if chara_data[cid]  == 0:
                        continue
                    uncap = 0
                    # calculate uncap
                    for entry in chara_data[cid][CHARA_GENERAL]:
                        if entry.endswith("_03"):
                            uncap = max(uncap, 1)
                        elif entry.endswith("_04"):
                            uncap = max(uncap, 2)
                    if uncap >= 1: # uncap
                        self.tasks.add(self.check_fate, parameters=(element_id, FATE_UNCAP_CONTENT, fid, f"scene_ult_chr{element_id}", True, None, False))
                    if uncap >= 2: # transcendence
                        self.tasks.add(self.check_fate, parameters=(element_id, FATE_TRANSCENDENCE_CONTENT, fid, f"scene_ult2_chr{element_id}", True, None, False))
                # evokers
                if cid in ("3040160000", "3040161000", "3040162000", "3040163000", "3040164000", "3040165000", "3040166000", "3040167000", "3040168000", "3040169000"):
                    self.tasks.add(self.check_fate, parameters=(element_id, FATE_UNCAP_CONTENT, fid, f"scene_ult_chr{element_id}_world", True, None, False))

    ### Sound #################################################################################################################

    # update npc/character/skin scene files for given IDs
    def update_all_sound_for_ids(self : Updater, ids : list[str] = []) -> None:
        print("Updating sound data...")
        # references
        characters = self.data["characters"]
        skins = self.data["skins"]
        npcs = self.data["npcs"]
        
        start = self.tasks.total
        for element_id in ids:
            if element_id in characters:
                self.tasks.add(self.update_sound_of, parameters=(element_id, "characters"))
            elif element_id in skins:
                self.tasks.add(self.update_sound_of, parameters=(element_id, "skins"))
            elif element_id in npcs:
                self.tasks.add(self.update_sound_of, parameters=(element_id, "npcs"))
        print(f"Updating sounds for {self.tasks.total - start} elements...")

    # the functions are similar to scene ones
    # this one update the sound data of all elements and support resuming and filtering
    def update_all_sound(self : Updater, filters : list[str] = []) -> None:
        self.raise_flag("use_resume")
        self.raise_flag("update_all_sound")
        if len(filters) > 0:
            print(f"Note: {len(filters)} filter(s) in use. Not matching filenames will be ignored.")
        start = self.tasks.total
        for index in ("characters", "skins", "npcs"):
            for element_id in self.data[index]:
                self.tasks.add(self.update_sound_of, parameters=(element_id, index, filters))
        print(f"Updating sounds for {self.tasks.total - start} elements...")
        if len(self.resume["sound"]) != 0:
            print("Note: Resuming the previous update_all_sound() run...")

    # cache sound strings if needed and return them
    def get_sound_strings(self : Updater) -> list[tuple[str, list[str], int, int, int]]:
        if len(self.sound_base_strings) == 0:
            suffixes : list[str]
            A : int
            max_err : int
            for mid, Z in (("_", 3), ("_introduce", 1), ("_formation", 2), ("_evolution", 2), ("_archive", 2), ("_zenith_up", 2), ("_zenith_lankup", 2), ("_kill", 2), ("_ready", 2), ("_damage", 2), ("_healed", 2), ("_dying", 2), ("_power_down", 2), ("_cutin", 1), ("_attack", 1), ("_attack", 2), ("_ability_them", 1), ("_ability_us", 1), ("_mortal", 1), ("_win", 1), ("_lose", 1), ("_hp_down", 2), ("_to_player", 1), ("d_boss_v_", 1)):
                match mid: # opti
                    case "_":
                        suffixes = ["", "a", "b"]
                        A = 1
                        max_err = 2
                    case "d_boss_v_": # athena militis only ?...
                        suffixes = [""]
                        A = 1
                        max_err = 5
                    case _:
                        suffixes = ["", "a", "_a", "_1", "b", "_b", "_2", "_mix"]
                        A = 0 if mid == "_cutin" else 1
                        max_err = 2
                self.sound_base_strings.append((mid + "{}", suffixes, A, Z, max_err))
            for i in range(0, 10): # break down _navi for speed, up to 100
                self.sound_base_strings.append(("_boss_v_" + ("" if i == 0 else str(i)) + "{}", ["", "a", "_a", "_1", "b", "_b", "_2", "_mix"], 0, 1, 6))
            for i in range(0, 65): # break down _v_ for speed, up to 650
                self.sound_base_strings.append((f"_v_{i:02}{{}}", ["", "a", "_a", "_1", "b", "_b", "_2", "c", "_c", "_3"], 0, 1, 6))
            # chain burst
            self.sound_base_strings.append(("_chain_start", [], None, None, None))
            for A in range(2, 5):
                self.sound_base_strings.append((f"_chain{{}}_{A}", [], 1, 1, 1))
            # seasonal
            for mid, Z in (("_birthday", 1), ("_Birthday", 1), ("_newyear", 1), ("_Newyear", 1), ("_valentine", 1), ("_Valentine", 1), ("_whiteday", 1), ("_Whiteday", 1), ("_WhiteDay", 1), ("_halloween", 1), ("_Halloween", 1), ("_christmas", 1), ("_Christmas", 1), ("_xmas", 1), ("_Xmas", 1)):
                #self.sound_base_strings.append((mid + "{}", [], 1, Z, 5))
                # 2014 exception
                self.sound_base_strings.append((mid + "_2nd_{}", [], 1, Z, 5))
                # 2014 & 2015 exception (what a mess)
                self.sound_base_strings.append((mid + "{}a", [], 2, 1, 1))
                self.sound_base_strings.append((mid + "{}b", [], 2, 1, 1))
            # seasonal scenes
            for suffix in ("white","newyear","valentine","christmas","halloween","birthday"):
                for s in range(1, 6):
                    self.sound_base_strings.append((f"_s{s}_{suffix}{{}}", [], 1, 1, 5))
            # my page
            for mid in ("_mypage", "_halloween_mypage", "_birthday_mypage", "_newyear_mypage", "_valentine_mypage", "_white_mypage", "_christmas_mypage"):
                self.sound_base_strings.append((mid + "{}", [], 1, 1, 3))
                # gotta look with a leading 0 too
                self.sound_base_strings.append((mid + "{}", [], 1, 2, 3))
        return self.sound_base_strings

    # Execution flow
    #
    #   update_sound_of
    #       v
    #   update_sound_end & update_sound_banter (one) & update_sound (for each string and uncap)
    #

    async def update_sound_of(self : Updater, element_id : str, index : str, filters : list[str] = []) -> None:
        if element_id in self.resume["sound"]:
            return
        u : str
        uncaps : list[str]
        idx : int
        try: # first retrieve index, index in data, uncaps and existing strings
            data : list[Any] = self.data[index][element_id]
            match index:
                case 'characters'|'skins':
                    idx = CHARA_SOUND
                    uncaps= []
                    for u in data[CHARA_GENERAL]:
                        uu = u.replace(element_id+"_", "")
                        if "_" not in uu and uu.startswith("0") and uu != "02": # 02 unused(?)
                            uncaps.append(uu)
                    if len(uncaps) == 0:
                        uncaps.append("")
                case 'npcs':
                    idx = NPC_SOUND
                    uncaps = [""]
                case _:
                    return
            existing : set[str] = set(data[idx])
        except:
            return
        # retrieve suffix strings to be used
        bs = self.get_sound_strings()
        # TaskStatus for all tasks
        ts = TaskStatus(1, 1, running=(len(bs) * len(uncaps) + 1))
        # banter files
        # don't start this task if it doesn't match filter
        if len(filters) == 0 or self.file_is_matching("_pair_", filters):
            self.tasks.add(self.update_sound_banter, parameters=(index, element_id, idx, existing, ts, filters), priority=0)
        else:
            ts.finish()
        # other files (per uncap)
        for u in uncaps:
            if u in ("", "01"):
                u = ""
            else:
                u = "_" + u
            for sound_string in bs: # for each string
                # don't start this task if it doesn't match filter
                if len(filters) == 0 or self.file_is_matching(sound_string[0], filters):
                    self.tasks.add(self.update_sound, parameters=(index, element_id, idx, existing, ts, u, sound_string), priority=0)
                else:
                    ts.finish()
        # call final step (if needed)
        if not ts.finished:
            self.tasks.add(self.update_sound_end, parameters=(index, element_id, idx, existing, ts), priority=0)

    # Updae sound data for given suffix and uncap
    async def update_sound(self : Updater, index : str, element_id : str, idx : int, existing : set[str], ts : TaskStatus, uncap : str, sound_string : tuple[str, list[str], int, int, int]) -> None:
        # unpack sound_string
        suffix, post, current, zfill, max_err = sound_string
        # don't test uncaps for those suffixes
        if uncap != "" and suffix in ("_", "d_boss_v_", "_boss_v_"):
            ts.finish()
            return
        # post suffix not set
        if len(post) == 0:
            post = [""]
        # there are two possible mode, used depending on the file
        if current is None: # simple mode
            for p in post:
                f = uncap + suffix + p
                if f in existing:
                    existing.add(f)
                else:
                    if (await self.head(f"{VOICE}{element_id}{f}.mp3"))[0]:
                        existing.add(f)
        else: # complex mode
            err = 0
            is_z_limited = suffix.startswith('_v_') or suffix.startswith('_boss_v_')
            while not is_z_limited or (is_z_limited and len(str(current)) <= zfill):
                found = False
                fsf = uncap + suffix.format(f"{current:0{zfill}}")
                for p in post: # check if already processed in the past
                    f = fsf + p
                    if f in existing:
                        found = True
                        err = 0
                        break
                if not found: # if not
                    for p in post:
                        f = fsf + p
                        if f not in existing:
                            if (await self.head(f"{VOICE}{element_id}{f}.mp3"))[0]:
                                found = True
                                existing.add(f)
                        else:
                            found = True
                    if not found:
                        err += 1
                        if err >= max_err and current > 0:
                            break
                    else:
                        err = 0
                current += 1
        ts.finish()

    # special one for banter files
    async def update_sound_banter(self : Updater, index : str, element_id : str, idx : int, existing : set, ts : TaskStatus, filters : list[str] = []) -> None:
        A : int = 1
        B : int = 1
        Z : int|None = None
        while True:
            success = False
            for i in range(1, 3):
                if Z is None or Z == i:
                    f = f"_pair_{A}_{B:0{i}}"
                    if f in existing or (await self.head(f"{VOICE}{element_id}{f}.mp3"))[0]:
                        existing.add(f)
                        success = True
                        Z = i
                        break
            if success:
                B += 1
            else:
                if B == 1:
                    break
                else:
                    A += 1
                    B = 1
        ts.finish()

    # final step
    async def update_sound_end(self : Updater, index : str, element_id : str, idx : int, existing : set[str], ts : TaskStatus) -> None:
        # Wait tasks to finish
        while not ts.finished:
            await asyncio.sleep(1)
        # If modified
        elem_data = self.data[index][element_id] # reference
        if len(existing) > len(elem_data[idx]):
            elem_data[idx] = list(existing) # no need to sort
            self.modified = True
            print("Sound file list updated for", element_id)
        # Add to resume file
        self.resume["sound"][element_id] = 0

    ### Lookup ##################################################################################################################

    # Check for new elements to lookup on the wiki, to update the lookup list
    # Gigantic function but nothing complicated
    async def lookup(self : Updater) -> None:
        await self.init_wiki()
        if not self.use_wiki or "lookup_updated" in self.flags:
            return
        self.raise_flag("lookup_updated")
        npcs = self.data['npcs'] # reference
        lookup_data = self.data['lookup'] # reference
        modified = set()
        relations : dict[str, str] = {}
        # Special delimiter/tag Note:
        # /a rarity
        # /b race
        # /c series
        # /e element
        # /f boss fight type
        # /k outfit name
        # /m main character class indicator
        # /n name
        # /p proficiency
        # /s gender
        # /t character/weapon type
        # /w wiki
        # /x relation
        # /y metadata
        # /_ young marker
        # /! voice mode
        # /!! voice-only mode
        # /1 rising tag
        # /2 relink tag
        # /$ missing data
        # /% multi npc support
        try:
            print("Importing manual_lookup.json ...")
            with open("json/manual_lookup.json", mode="r", encoding="utf-8") as f:
                data = json.load(f)
            # check entries
            empty_manual_entry : int = 0
            to_save : int = False
            for t in ('npcs', "enemies"):
                for k in self.data[t]:
                    s = lookup_data.get(k, None)
                    valid = s is not None and s != "" and not s.startswith("/$")
                    mdata = data.get(k, None)
                    if mdata is None:
                        empty_manual_entry += 1
                    else:
                        # those three npcs are unknown
                        if k not in {"3990310000", "3990379000", "3990380000"}:
                            if mdata.count("/x ") > 1:
                                print(f"Element {k} has multiple '/x' tokens")
                            elif mdata.find("/n ") == -1:
                                print(f"Element {k} has no '/n' token")
                    if valid and mdata is None:
                        if "/w " in s:
                            s = s.split("/w ", 1)[1].split(" ", 1)[1]
                        data[k] = s
                        to_save = True
                        continue
                    elif not valid and k not in data:
                        data[k] = None
                        to_save = True
                        continue
                    # relations
                    if t == "npcs" and mdata is not None:
                        if "/x " in mdata:
                            r = mdata.split("/x ", 1)[1].split(" /", 1)[0]
                            relations[k] = r
            if to_save:
                keys = list(data.keys())
                keys.sort(key=lambda s : (10 - len(s), s))
                data = {k : data[k] for k in keys}
                with open("json/manual_lookup.json", mode="w", encoding="utf-8") as f:
                    json.dump(data, f, separators=(',', ':'), ensure_ascii=False, indent=0)
                print("json/manual_lookup.json updated with new entries")
            if empty_manual_entry > 0:
                print(f"{empty_manual_entry} empty entries remain in manual_lookup.json")
        except OSError as e:
            print("Couldn't open json/manual_lookup.json, using empty data")
            print("".join(traceback.format_exception(type(e), e, e.__traceback__)))
            data = {}
        except Exception as e:
            print("Couldn't load json/manual_lookup.json")
            print("".join(traceback.format_exception(type(e), e, e.__traceback__)))
            return
        try:
            for k, v in data.items():
                try:
                    voice = (len(k) == 10 and npcs.get(k, 0) != 0 and len(npcs[k][NPC_SOUND]) > 0)
                    voice_only = voice and not npcs[k][NPC_JOURNAL] and len(npcs[k][NPC_SCENE]) == 0
                    if v is None or v == "":
                        if lookup_data.get(k, "/$").startswith("/$"):
                            l = "/$"
                            if voice:
                                l += " /!"
                                if voice_only:
                                    l += " /!!"
                            if l != lookup_data.get(k, None):
                                lookup_data[k] = l
                                modified.add(k)
                        continue
                    prepend = ""
                    match len(k):
                        case 10: # npc
                            if "/w " in lookup_data.get(k, ""):
                                continue
                        case 7: # enemy
                            if "/e" not in v:
                                print("Missing Element for", k, "in manual_lookup.json")
                            prepend = "/f "
                            match k[:2]:
                                case "11":
                                    prepend += "flying-boss"
                                case "12":
                                    prepend += "beast-boss"
                                case "13":
                                    prepend += "monster-boss"
                                case "21":
                                    prepend += "plant-boss"
                                case "22":
                                    prepend += "insect-boss"
                                case "31":
                                    prepend += "fish-boss"
                                case "41":
                                    prepend += "golem-boss"
                                case "42":
                                    prepend += "aberration-boss"
                                case "43":
                                    prepend += "machine-boss"
                                case "51":
                                    prepend += "otherworld-boss"
                                case "52":
                                    prepend += "undead-boss"
                                case "61":
                                    prepend += "goblin-boss"
                                case "62":
                                    prepend += "people-boss"
                                case "63":
                                    prepend += "fairy-boss"
                                case "71":
                                    prepend += "wyvern-boss"
                                case "72":
                                    prepend += "reptile-boss"
                                case "73":
                                    prepend += "dragon-boss"
                                case "81":
                                    prepend += "primal-boss"
                                case "82":
                                    prepend += "elemental-boss"
                                case "83":
                                    prepend += "core-boss"
                                case "91":
                                    prepend += "other-boss"
                                case _:
                                    prepend += "unknown-boss"
                    if prepend != "":
                        prepend += " "
                    l = (prepend + v).split(" ")
                    end_index = 0
                    # remove special delimiters
                    while end_index < len(l):
                        if l[end_index] in {"/!", "/!!", "/1", "/2"}:
                            break
                        end_index += 1
                    l = " ".join(l[:end_index])
                    if voice:
                        l += " /!"
                        if voice_only:
                            l += " /!!"
                    # spin off game tags
                    lk = lookup_data.get(k, "")
                    for gt in (" /1", " /2"):
                        if gt in lk and gt not in l:
                            l += gt
                    l = l.lower().strip().replace('(', ' ').replace(')', ' ').replace('（', ' ').replace('）', ' ').replace(',', ' ').replace('、', ' ').replace('  ', ' ').replace('  ', ' ')
                    if l != lk:
                        lookup_data[k] = l
                        modified.add(k)
                except:
                    pass
        except Exception as e:
            print("An error occured while updating the lookup table with json/manual_lookup.json")
            print("".join(traceback.format_exception(type(e), e, e.__traceback__)))
        # Wiki stuff
        premium_lookup = {}
        weapon_associations = {}
        tables = {'job':['classes', 'mc_outfits'], 'skins':['character_outfits'], 'npcs':['npc_characters']} # table of data index == wiki cargo tables
        fields = {
            'characters':'style_id,id,element,rarity,name,series,race,gender,type,weapon,jpname,va,jpva,release_date,obtain,join_weapon',
            'weapons':'id,element,type,rarity,name,series,jpname,release_date,character_unlock',
            'summons':'id,element,rarity,name,series,jpname,release_date,obtain',
            'classes':'id,name,jpname,release_date',
            'mc_outfits':'outfit_id,outfit_name,release_date',
            'character_outfits':'outfit_id,outfit_name,character_name,release_date',
            'npc_characters':'id,name,series,race,gender,jpname,va,jpva,release_date'
        }
        # table used to ensure we're checking fields in a specific order
        possible_fields = {}
        for k, v in fields.items():
            possible_fields[k] = [None] + v.split(",")
            for i in range(1, len(possible_fields[k])):
                possible_fields[k][i] = possible_fields[k][i].replace("_", " ")
            possible_fields[k][0] = "_pageName"
        # above are the cargo table to access and the fields we want for each of them
        for t in LOOKUP_TYPES:
            for table in tables.get(t, [t]):
                try:
                    print("Checking", table, "wiki cargo table for", t, "lookup...")
                    data = (await self.get_wiki(f"https://gbf.wiki/index.php?title=Special:CargoExport&tables={table}&fields=_pageName,{fields.get(table)}&format=json&limit=20000", get_json=True))
                    await asyncio.sleep(0.2)
                    # read items in the table
                    id_seen : set[str] = set()
                    for item in data:
                        # check main infos
                        match table:
                            case "classes"|"mc_outfits":
                                # init directly with relation tag
                                looks = ["/x", "main", "character"]
                            case _:
                                looks = []
                        try:
                            eid = str(item['id']).split('_', 1)[0]
                        except:
                            eid = str(item['outfit id']).split('_', 1)[0]
                        if eid == "2020006000": # deleted summon
                            # https://gbf.wiki/Spearsting
                            continue
                        if t == "characters":
                            if item.get("style id", "1") == 2:
                                # to ignore character styles
                                continue
                            if len(eid) != 10 or not eid.startswith(("301", "302", "303", "304")):
                                # to ignore wiki april fool characters
                                continue
                        elif item.get('element', '') == 'any':
                            # for superlatives and other multi element weapons
                            continue
                        if eid in id_seen:
                            continue
                        id_seen.add(eid)
                        # read all infos
                        wiki : str = ""
                        metadata_flag : bool = False
                        for k in possible_fields.get(table):
                            v = item.get(k, None)
                            match v:
                                case str():
                                    match k:
                                        case "outfit id":
                                            continue
                                        case "id":
                                            continue
                                        case "gender":
                                            looks.append("/s")
                                            if v.lower() in {"other", "male", "female"}:
                                                looks.append(v.lower())
                                            else:
                                                for c in v:
                                                    looks.append({"o":"other", "m":"male", "f":"female"}.get(c.lower(), c.lower()))
                                        case "_pageName":
                                            wiki = "/w " + html.unescape(v).replace(' ', '_') + " "
                                        case "rarity":
                                            looks.append("/a")
                                            looks.append(v.lower())
                                        case "race":
                                            looks.append("/b")
                                            if v == "Other":
                                                looks.append("unknown")
                                            else:
                                                looks.append(v.lower())
                                        case "series":
                                            looks.append("/c")
                                            looks.append(v.lower().replace(';', ' ').replace("tie-in", "collab"))
                                        case "join weapon":
                                            if len(item.get("obtain", [])) > 0:
                                                obtain = set(item["obtain"][0].split(","))
                                                for banner in obtain:
                                                    if banner.startswith(("classic","flash","premium","gala")):
                                                        weapon_associations[v] = eid
                                                        premium_lookup[str(eid)] = None
                                                        break
                                        case "character unlock":
                                            if item["name"] in weapon_associations:
                                                premium_lookup[str(weapon_associations[item["name"]])] = str(eid) # character id = weapon id
                                                premium_lookup[str(eid)] = str(weapon_associations[item["name"]]) # weapon id = character id
                                        case "obtain": # summon
                                            if table == "summons" and v is not None and v != "":
                                                obtain = set(v.split(","))
                                                for banner in obtain:
                                                    if banner.startswith("classic") or banner in {"flash", "premium"}:
                                                        premium_lookup[str(eid)] = None
                                                        break
                                        case _:
                                            match k:
                                                case "element":
                                                    looks.append("/e")
                                                case "va"|"jpva"|"jpname"|"release date":
                                                    if not metadata_flag:
                                                        looks.append("/y")
                                                        metadata_flag = True
                                                case "outfit name":
                                                    if metadata_flag:
                                                        raise Exception(k)
                                                    looks.append("/k")
                                                case "type":
                                                    looks.append("/t")
                                                case "name":
                                                    looks.append("/n")
                                                case "character name":
                                                    if table == "character_outfits":
                                                        looks = ["/x", v.lower()] + looks
                                                    looks.append("/n")
                                                case _:
                                                    raise Exception(f"Unknown tag {k}")
                                            looks.append(v.lower())
                                            if table == "classes" and k == "name":
                                                looks.append("/m")
                                                looks.append("class")
                                case list():
                                    if len(v) > 0:
                                        match k:
                                            case "va"|"jpva"|"jpname":
                                                if not metadata_flag:
                                                    looks.append("/y")
                                                    metadata_flag = True
                                            case "weapon":
                                                looks.append("/p")
                                            case "race":
                                                looks.append("/b")
                                            case "obtain":
                                                continue
                                        for e in v:
                                            if k == "race" and e == "Other":
                                                looks.append("unknown")
                                            elif e != "-":
                                                looks.append(e.lower())
                                case _:
                                    pass
                        # prepare lookup string
                        lookup_string : str = (
                            html.unescape(" ".join(looks))
                            .replace('　', ' ') # IDSP character
                            .replace('(', ' ').replace(')', ' ').replace('（', ' ').replace('）', ' ')
                            .replace(',', ' ').replace('、', ' ').replace('<br />', ' ')
                            .replace('  ', ' ').replace('  ', ' ').strip().lower()
                        )
                        lookup_string = wiki + lookup_string
                        # relations
                        if eid in relations:
                            lookup_string = "/x " + relations[eid] + " " + lookup_string
                        # voice
                        if len(eid) == 10 and npcs.get(eid, 0) != 0 and len(npcs[eid][NPC_SOUND]) > 0: # npc sound
                            lookup_string += " /!"
                            if not npcs[eid][NPC_JOURNAL] and len(npcs[eid][NPC_SCENE]) == 0:
                                lookup_string += " /!!"
                        # spin off tags
                        lk = lookup_data.get(eid, "")
                        for st in (" /1", " /2"):
                            if st in lk and st not in lookup_string:
                                lookup_string += st
                        if eid not in lookup_data or lk != lookup_string:
                            lookup_data[eid] = lookup_string
                            modified.add(eid)
                except Exception as e:
                    print("Error for wiki cargo entry")
                    print(item)
                    print("".join(traceback.format_exception(type(e), e, e.__traceback__)))
                    pass
        # update premium table if different
        if premium_lookup != self.data['premium']:
            self.data['premium'] = premium_lookup
            self.modified = True
        # cur content
        for eid in OTHER_CUT_CONTENT: ####
            if eid not in lookup_data:
                lookup_data[eid] = "/c cut-content"
                modified.add(eid)
        # tag for relink / rising
        for eid, v in lookup_data.items():
            if eid in SPECIAL_LOOKUP:
                continue
            if len(eid) != 6 and (len(eid) != 10 or not eid.startswith("10")): # ignore job, weapons
                if "collab" not in v:
                    try:
                        s = v.split("/n ", 1)[1].split(" /")[0]
                    except:
                        # no name
                        continue
                    if " /1" not in v:
                        if s in RISING:
                            lookup_data[eid] += " /1"
                            modified.add(eid)
                    if " /2" not in v:
                        if s in RELINK:
                            lookup_data[eid] += " /2"
                            modified.add(eid)
            elif len(eid) == 6: # classes are done below, so we remove any
                if eid not in RISING_MC and " /1" in lookup_data[eid]:
                    lookup_data[eid] = lookup_data[eid].replace(" /1", "")
                    modified.add(eid)
                if eid not in RELINK_MC and " /2" in lookup_data[eid]:
                    lookup_data[eid] = lookup_data[eid].replace(" /2", "")
                    modified.add(eid)
            elif " /1" in v:
                lookup_data[eid] = lookup_data[eid].replace(" /1", "")
                modified.add(eid)
            elif " /2" in v:
                lookup_data[eid] = lookup_data[eid].replace(" /2", "")
                modified.add(eid)
        for eid in RISING_MC:
            s = lookup_data.get(eid, None)
            if s is not None and " /1" not in s:
                lookup_data[eid] += " /1"
                modified.add(eid)
        for eid in RELINK_MC:
            s = lookup_data.get(eid, None)
            if s is not None and " /2" not in s:
                lookup_data[eid] += " /2"
                modified.add(eid)
        # Second pass, correcting stuff
        if len(modified) > 0:
            print(len(modified), "element lookup(s) added/updated")
            self.modified = True
            count = 0
            # second pass
            for t in LOOKUP_TYPES:
                for k in self.data[t]:
                    check_shared = False
                    if k not in lookup_data or lookup_data[k] is None:
                        if k in SPECIAL_LOOKUP:
                            lookup_data[k] = SPECIAL_LOOKUP[k].lower()
                        else:
                            check_shared = True
                    else:
                        if k not in modified and k in SPECIAL_LOOKUP and lookup_data[k] != SPECIAL_LOOKUP[k]:
                            lookup_data[k] = SPECIAL_LOOKUP[k].lower()
                        check_shared = True
                    if check_shared:
                        for l in SHARED_LOOKUP:
                            if k not in l: continue
                            for m in l:
                                if m != k and m in lookup_data and m is not None and lookup_data[m] is not None:
                                    lookup_data[k] = lookup_data[m].replace(m, k)
                                    break
                                break
                    if not check_shared:
                        count += 1
            print(count, "element(s) remaining without lookup data")
        print("Done")

    ### Maintenance #################################################################################################################

    # Called by maintenancebuff
    async def maintenance_buff(self : Updater, buff_set : bool = True) -> None:
        if "maintenance_buff" in self.flags:
            return
        self.raise_flag("maintenance_buff")
        self.tasks.add(self.maintenance_compare_wiki_buff)
        if buff_set:
            print("Starting tasks to update some Buffs...")
            for element_id in self.data['buffs']:
                if element_id.startswith(("1", "6", "7")):
                    await self.prepare_update_buff(element_id)
            await self.prepare_update_buff("3000")
        else:
            print("Starting tasks to update known Buffs...")
            for element_id in self.data['buffs']:
                await self.prepare_update_buff(element_id)

    # Called by maintenancebuff, maintenance or raise_flag
    async def maintenance_compare_wiki_buff(self : Updater) -> None:
        try:
            if not self.use_wiki or "maintenance_buff_wiki" in self.flags:
                return
            self.raise_flag("maintenance_buff_wiki")
            buffs = self.data['buffs'] # reference
            print("Comparing data with gbf.wiki buff list...")
            checked : set[str] = set()
            data = await self.get_wiki("https://gbf.wiki/api.php?action=query&prop=revisions&titles=Module:StatusList&rvslots=main&rvprop=content&formatversion=2&format=json", get_json=True)
            bid : str
            ext : str
            count : int = 0
            for line in data['query']['pages'][0]['revisions'][0]['slots']['main']['content'].split('\n'):
                if line.strip().startswith('status ='):
                    icon : str = line.split("'")[1].strip()
                    if icon == "":
                        continue
                    elif "_" in icon:
                        bid = icon.split('_', 1)[0].zfill(4)
                        ext = '_' + icon.split('_', 1)[1]
                    elif icon.isdigit() and len(icon) >= 5:
                        bid = icon[:4]
                        ext = icon[4:]
                    else:
                        bid = icon.zfill(4)
                        ext = ""
                    if len(bid) >= 5:
                        ext = bid[4:] + ext
                        bid = bid[:4]
                    if " " in icon:
                        continue
                    if isinstance(buffs.get(bid, None), int): # uninitialized buff, skip
                        continue
                    if bid not in buffs:
                        # check if icon exists
                        if not (await self.head(f"{IMG_SP}/ui/icon/status/x64/status_{icon}.png"))[0]:
                            continue
                        buffs[bid] = [[str(int(bid))], [ext]]
                        self.modified = True
                        self.add(bid, ADD_BUFF)
                        count += 1
                    elif ext not in buffs[bid][1]:
                        if not (await self.head(f"{IMG_SP}/ui/icon/status/x64/status_{icon}.png"))[0]:
                            continue
                        buffs[bid][1].append(ext)
                        buffs[bid][1].sort(key=lambda x: str(x.count('_')) + "".join([j.zfill(3) for j in x.split('_')]))
                        self.modified = True
                        self.add(bid, ADD_BUFF)
                        # do a full check of that buff (if it hasn't been done)
                        if bid not in checked:
                            checked.add(bid)
                            self.tasks.add(self.prepare_update_buff, parameters=(bid,))
                        count += 1
            if count > 0:
                print("Updated", count, "buff(s)")
        except Exception as e:
            print("An error occured while comparing with gbf.wiki buff list")
            print("".join(traceback.format_exception(type(e), e, e.__traceback__)))

    # Called by maintenancenpcthumbnail, maintenance or raise_flag
    async def maintenance_npc_thumbnail(self : Updater) -> None:
        if "maintenance_npc_thumbnail" in self.flags:
            return
        self.raise_flag("maintenance_npc_thumbnail")
        print("Starting tasks to update known NPC thumbnails...")
        for element_id in self.data['npcs']:
            if not isinstance(self.data['npcs'][element_id], int) and not self.data['npcs'][element_id][NPC_JOURNAL]:
                self.tasks.add(self.update_npc_thumb, parameters=(element_id,))

    # maintenance_npc_thumbnail() subroutine
    async def update_npc_thumb(self : Updater, element_id : str) -> None: # subroutine
        if (await self.head(f"{IMG_SP}assets/npc/m/{element_id}_01.jpg"))[0]:
            self.data['npcs'][element_id][NPC_JOURNAL] = True
            self.modified = True

    # Called by maintenanceraidappear, maintenance or raise_flag
    async def maintenance_raid_appear(self : Updater) -> None:
        if "maintenanceraidappear" in self.flags:
            return
        self.raise_flag("maintenanceraidappear")
        print("Starting tasks to update known enemies raid appear animations...")
        for element_id in self.data['enemies']:
            if not isinstance(self.data['enemies'][element_id], int):
                self.tasks.add(self.update_enemy_appear, parameters=(element_id,))

    # maintenance_raid_appear() subroutine
    async def update_enemy_appear(self : Updater, element_id : str) -> None: # subroutine
        existing : list[str] = self.data["enemies"][element_id][BOSS_APPEAR]
        appear : list[str] = []
        for k in ("", "_2", "_3", "_4", "_5", "_6", "_7", "_8", "_9", "_shade"):
            try:
                fn = f"raid_appear_{element_id}{k}"
                lfn = len(fn)
                found = False
                for f in existing:
                    if f.startswith(fn) and f[lfn:lfn+2] in {".p", "_a", "_b", "_c", "_d", "_e", "_f", "_g", "_h", "_i", "_j"}: # to ensure raid_appear isn't matching raid_appear_2
                        found = True
                        appear.append(f)
                if not found:
                    appear += await self.processManifest(fn)
            except:
                pass
        if len(appear) != len(existing):
            self.data["enemies"][element_id][BOSS_APPEAR] = appear
            self.add(element_id, ADD_BOSS)
            self.modified = True
            print("New appear animations for", element_id)

    # Called by maintenancesky, maintenance or raise_flag
    async def maintenance_event_skycompass(self : Updater) -> None:
        if "maintenance_event_skycompass" in self.flags:
            return
        self.raise_flag("maintenance_event_skycompass")
        print("Starting tasks to update known Events Skycompass Arts...")
        for ev in self.data['events']:
            if self.data['events'][ev][EVENT_THUMB] is not None:
                self.tasks.add(self.update_event_skycompass, parameters=(ev,))
        self.tasks.add(self.update_all_event_thumbnail)

    # Called by maintenance or raise_flag
    async def maintenance_generic_background(self : Updater) -> None:
        if "maintenance_generic_background" in self.flags:
            return
        self.raise_flag("maintenance_generic_background")
        print("Starting tasks to update known generic backgrounds...")
        for k in self.data["background"]:
            if not k.startswith(("event_", "main_", "common_")):
                self.tasks.add(self.update_background, parameters=(k,), priority=0)

    # Check if an event got skycompass art. Note: The event must have a valid thumbnail ID set
    async def update_event_skycompass(self : Updater, ev : str) -> None:
        known = set(self.data['events'][ev][EVENT_SKY])
        evid = self.data['events'][ev][EVENT_THUMB]
        try:
            i = max(self.data['events'][ev][EVENT_SKY]) + 1
        except:
            i = 1
        modified = False
        while True:
            if i not in known:
                if (await self.head(f"https://media.skycompass.io/assets/archives/events/{evid}/image/{i}_free.png"))[0]:
                    known.add(i)
                    modified = True
                else:
                    break
            i+=1
        if modified:
            self.modified = True
            known = list(known)
            known.sort()
            self.data['events'][ev][EVENT_SKY] = known

    # rebuild valentine/white day index
    def rebuild_valentine(self : Updater) -> None:
        table : dict[str, int] = {}
        for t, idx in (("characters", CHARA_SCENE), ("npcs", NPC_SCENE)):
            for eid, v in self.data[t].items():
                if isinstance(v, list) and eid not in VALENTINE_EXCLUDE:
                    for s in VALENTIVEWHITE_SUFFIX:
                        if s in v[idx]:
                            table[eid] = 0
                            break
        if len(table) != self.data["valentines"]:
            self.data["valentines"] = table
            self.modified = True

    ### Other #################################################################################################################

    # check file existence for npcs ids without any data
    def search_missing_npc(self : Updater) -> None:
        npcs = self.data['npcs'] # reference
        try:
            highest : int = (max([int(k) for k in npcs if k.startswith('399')]) // 1000) % 10000
        except:
            return
        print("Searching for missing NPC data...")
        # scene
        base_target, main_x, _ = self.generate_scene_file_list()
        scene_strings : list[str] = base_target + main_x
        for k in SCENE_SUFFIXES: # add exclusive ones to ensure thorough search
            if k != "default":
                scene_strings.extend(SCENE_SUFFIXES[k].get("base", []))
                scene_strings.extend(SCENE_SUFFIXES[k].get("main", []))
                scene_strings.extend(SCENE_SUFFIXES[k].get("unique", []))
        scene_strings = list(set(scene_strings))
        # sound
        sound_strings : list[str] = ([f"_v_{i:03}" for i in range(5, 200, 5)] + ["_v_001", "_boss_v_1", "_boss_v_2", "_boss_v_3", "_boss_v_4", "_boss_v_5", "_boss_v_10", "_boss_v_15", "_boss_v_20", "_boss_v_25", "_boss_v_30", "_boss_v_35", "_boss_v_45", "_boss_v_50", "_boss_v_55", "_boss_v_60", "_boss_v_65", "_boss_v_70", "_boss_v_75", "d_boss_v_1"])
        # concat
        uris : list[tuple[str, int]] = []
        # other
        count : int = 0
        for s in scene_strings:
            uris.append((f"{IMG_BODY}{{}}{s}.png", NPC_SCENE))
            uris.append((f"{IMG_SP}raid/navi_face/{{}}{s}.png", NPC_SCENE))
        for s in sound_strings:
            uris.append((f"{SOUND}voice/{{}}{s}.mp3", NPC_SOUND))
        for i in range(0, highest+5):
            fid : str = f"399{i:04}000"
            if npcs.get(fid, 0) == 0:
                count += 1
                ts : TaskStatus = TaskStatus(len(uris), 1)
                for n in range(50):
                    self.tasks.add(self.test_missing_npc, parameters=(fid, ts, uris))
        print("Testing", count, "NPCs...")

    async def test_missing_npc(self : Updater, element_id : str, ts : TaskStatus, uris : list[str]) -> None:
        npcs = self.data['npcs'] # reference
        while not ts.complete:
            uri, idx = uris[ts.get_next_index()]
            if element_id in npcs:
                break
            url = uri.format(element_id)
            if (await self.head(url))[0]:
                self.modified = True
                npcs[element_id] = [False, [], []]
                npcs[element_id][idx].append(url.rsplit('/', 1)[-1].split('.')[0])
                self.tasks.add(self.update_scenes_of, parameters=(element_id, 'npcs'))
                self.tasks.add(self.update_sound_of, parameters=(element_id, 'npcs'))
                self.add(element_id, ADD_NPC)
                self.raise_flag("found_character")
                print("Found NPC:", element_id, "(Queuing secondary updates...)")
                ts.bad() # to force stop the other tasks

    # simply call update_element on each partner id
    def update_all_partner(self : Updater) -> None:
        print("Updating all partner data...")
        for element_id in self.data['partners']:
            self.tasks.add(self.update_element, parameters=(element_id, None))

    # Update changelog.json stat string
    def make_stats(self) -> None:
        try:
            entity_count = 0
            scene_count = 0
            sound_count = 0
            file_estimation = 0
            for t in (
                "characters", "partners", "summons", "weapons", "enemies", "skins", "job", "npcs",
                "profile_npcs", "profile_stickers", "profile_arts", "profile_bgs",
                "arca3_maps", "arca3_specials",
                "story_memory", "title", "stamp", "sky_title", "suptix",
                "events", "skills", "subskills", 'buffs', "story", "background", "mypage_bg"
            ):
                ref = self.data.get(t, {})
                entity_count += len(ref.keys())
                for k, v in ref.items():
                    match t:
                        case "characters"|"skins"|"partners":
                            if v is None or v == 0: continue
                            file_estimation += len(v[CHARA_SPRITE])
                            file_estimation += len(v[CHARA_PHIT])
                            file_estimation += len(v[CHARA_SP])
                            file_estimation += len(v[CHARA_AB_ALL])
                            file_estimation += len(v[CHARA_AB])
                            file_estimation += len(v[CHARA_GENERAL]) * 33
                            if t != "partners":
                                file_estimation += len(v[CHARA_SD]) * 5
                                file_estimation += len(v[CHARA_SCENE])
                                file_estimation += len(v[CHARA_SOUND])
                                
                                scene_count += len(v[CHARA_SCENE])
                                sound_count += len(v[CHARA_SOUND])
                                sound_count += len(v[CHARA_MYPAGE])
                        case "summons":
                            if v is None or v == 0: continue
                            file_estimation += len(v[SUM_GENERAL]) * 12
                            file_estimation += len(v[SUM_CALL])
                            file_estimation += len(v[SUM_DAMAGE])
                        case "weapons":
                            if v is None or v == 0: continue
                            file_estimation += len(v[WEAP_GENERAL]) * 9
                            file_estimation += len(v[WEAP_PHIT])
                            file_estimation += len(v[WEAP_SP])
                        case "shields"|"manaturas":
                            if v is None or v == 0: continue
                            file_estimation += 3
                        case "job":
                            if v is None or v == 0: continue
                            file_estimation += len(v[JOB_ID]) * 5
                            file_estimation += len(v[JOB_ALT]) * 3
                            file_estimation += len(v[JOB_DETAIL]) * 4
                            file_estimation += len(v[JOB_DETAIL_ALT]) * 17
                            file_estimation += len(v[JOB_DETAIL_ALL])
                            
                            file_estimation += len(v[JOB_SPRITE])
                            file_estimation += len(v[JOB_PHIT])
                            file_estimation += len(v[JOB_SP])
                            file_estimation += len(v[JOB_UNLOCK])
                            file_estimation += len(v[JOB_MYPAGE])
                        case "enemies":
                            if v is None or v == 0: continue
                            file_estimation += len(v[BOSS_GENERAL])
                            file_estimation += len(v[BOSS_SPRITE])
                            file_estimation += len(v[BOSS_APPEAR])
                            file_estimation += len(v[BOSS_HIT])
                            file_estimation += len(v[BOSS_SP])
                            file_estimation += len(v[BOSS_SP_ALL])
                        case 'events':
                            if v is None or v == 0: continue
                            if v[EVENT_THUMB] is not None:
                                file_estimation += 1
                            if v[EVENT_SIDE] is not None:
                                file_estimation += 3
                            for i in range(EVENT_OP, EVENT_SKY+1):
                                file_estimation += len(v[i])
                        case "free"|"story0"|"story1":
                            if v is None or v == 0: continue
                            file_estimation += len(v[STORY_CONTENT])
                        case "fate":
                            if v is None or v == 0: continue
                            file_estimation += len(v[FATE_CONTENT])
                            file_estimation += len(v[FATE_UNCAP_CONTENT])
                            file_estimation += len(v[FATE_TRANSCENDENCE_CONTENT])
                            file_estimation += len(v[FATE_OTHER_CONTENT])
                        case "npcs":
                            if v is None or v == 0: continue
                            if v[NPC_JOURNAL]: file_estimation += 1
                            file_estimation += len(v[NPC_SCENE])
                            file_estimation += len(v[NPC_SOUND])
                            
                            scene_count += len(v[NPC_SCENE])
                            sound_count += len(v[NPC_SOUND])
                        case "buffs":
                            if v is None or v == 0: continue
                            file_estimation += len(v[1])
                        case "background":
                            if v is None or v == 0: continue
                            file_estimation += len(v[0])
                        case "mypage_bg":
                            file_estimation += 1
                        case "profile_npcs"|"profile_stickers"|"profile_arts"|"profile_bgs"|"arca3_maps"|"arca3_specials"|"title"|"stamp"|"story_memory"|"sky_title":
                            file_estimation += 1
                        case _:
                            file_estimation += 2
            self.stat_string = "{:,} indexed elements, for ~{:.1f}K files".format(entity_count, file_estimation / 1000).replace(".0K", "K")
        except Exception as e:
            print("An unexpected error occured, can't update stats")
            print("".join(traceback.format_exception(type(e), e, e.__traceback__)))

    # load resume file
    def load_resume(self : Updater) -> None:
        try:
            if not self.use_resume:
                raise Exception()
            with open("resume", mode="r", encoding="utf-8") as f:
                self.resume = json.load(f)
                self.raise_flag("resume_loaded")
                for k in ("scene","sound"):
                    if k not in self.resume:
                        self.resume[k] = {}
        except:
            self.resume = {"scene":{}, "sound":{}}

    # save resume file
    def save_resume(self : Updater) -> None:
        try:
            if not self.use_resume:
                return
            if "use_resume" in self.flags:
                with open("resume", mode="w", encoding="utf-8") as f:
                    json.dump(self.resume, f)
                print("The resume file has been updated")
        except:
            pass

    # clear resume file
    def clear_resume(self : Updater) -> None:
        try:
            if not self.use_resume:
                return
            if "resume_loaded" in self.flags:
                if "update_all_scene" in self.flags:
                    self.resume["scene"] = {}
                if "update_all_sound" in self.flags:
                    self.resume["sound"] = {}
                if len(self.resume["scene"]) + len(self.resume["sound"]) == 0:
                    os.remove("resume")
                    print("The resume file has been cleared")
        except:
            pass

    # raised flags and start tasks accordingly
    def raise_flag(self : Updater, flag : str) -> None:
        self.flags.add(flag)
        if "run_process" in self.flags:
            if (
                (
                    "found_buff" in self.flags
                    and "found_character" in self.flags
                )
                and "checking_buff" not in self.flags
            ):
                self.flags.add("checking_buff")
                self.tasks.add(self.maintenance_buff, parameters=(True,), priority=1)
            if "found_character" in self.flags and "checking_event" not in self.flags:
                self.flags.add("checking_event")
                print("Adding tasks to check for new events and fate episodes...")
                self.tasks.add(self.check_new_event)
                self.tasks.add(self.update_all_fate, parameters=('last',))
            if "found_event" in self.flags and "checking_event_related" not in self.flags:
                self.flags.add("checking_event_related")
                self.tasks.add(self.maintenance_npc_thumbnail, priority=0)
                self.tasks.add(self.maintenance_raid_appear, priority=0)
                self.tasks.add(self.maintenance_event_skycompass, priority=0)
                self.tasks.add(self.maintenance_compare_wiki_buff, priority=0)
                self.tasks.add(self.maintenance_generic_background)
                for element_id in ("1019", "6579"): # buffs to check for updates
                    self.tasks.add(self.prepare_update_buff, parameters=(element_id,), priority=0)

    # return True if the file name passes the  filters
    # don't call it if filters is empty
    def file_is_matching(self : Updater, name : str, filters : list[str]) -> bool:
        return any(filter_string in name for filter_string in filters)

    # count file in data container
    def count_file(self : Updater, data : list[Any]) -> Any:
        c : int = 0
        for sub in data:
            if isinstance(sub, list):
                c += len(sub)
        return c

    def load_uncap_queue(self : Updater) -> None:
        if len(self.data['uncap_queue']) > 0:
            for k in self.data['uncap_queue']:
                self.tasks.add(self.update_element, parameters=(k, None))
            print("Note:", len(self.data['uncap_queue']), "element(s) set to be updated, from the Uncap Queue")

    def remove_from_uncap_queue(self : Updater, element_id : str) -> None:
        i : int = 0
        while i < len(self.data['uncap_queue']):
            if self.data['uncap_queue'][i] == element_id:
                self.data['uncap_queue'].pop(i)
            else:
                i += 1

    def import_gbfdaio(self : Updater, path : str) -> None:
        if not path.endswith('index.json'):
            if not path.endswith('/'):
                path += '/'
            path += 'index.json'
        try:
            with open(path, mode="r", encoding="utf-8") as f:
                data : dict[str, Any] = json.load(f)
            i : int
            fi : str
            s : str
            a : int
            b : int
            count : int = 0
            for s in data['classes']:
                if s not in self.data['job']:
                    self.data['job'][s] = 0
                    count += 1
            for i in data['npc']:
                fi = f"399{i:04}000"
                if fi not in self.data['npcs']:
                    self.data['npcs'][fi] = 0
                    count += 1
            for a in range(1, 10):
                for b in range(1, 4):
                    k : str = 'enemy'+str(a)+str(b)
                    for i in data[k]:
                        fi = f"{a}{b}{i:05}"
                        if fi not in self.data['enemies']:
                            self.data['enemies'][fi] = 0
                            count += 1
            for e in (('r', '2'), ('sr', '3'), ('ssr', '4')):
                k : str = e[0]+'char'
                if k in data:
                    for i in data[k]:
                        fi = f"30{e[1]}{i:04}000"
                        if fi not in self.data['characters']:
                            self.data['characters'][fi] = 0
                            count += 1
                k : str = e[0]+'sumn'
                if k in data:
                    for i in data[k]:
                        fi = f"20{e[1]}{i:04}000"
                        if fi not in self.data['summons']:
                            self.data['summons'][fi] = 0
                            count += 1
            for i in data['skin']:
                fi = f"371{i:04}000"
                if fi not in self.data['skins']:
                    self.data['skins'][fi] = 0
                    count += 1
            for b in data:
                if len(b) == 6 and b.startswith('icon'):
                    for i in data[b]:
                        fi = f"{i:04}"
                        if fi not in self.data['buffs']:
                            self.data['buffs'][fi] = 0
                            count += 1
            if count > 0:
                print(count, "element(s) imported from GBFDAIO. Use -r/--run to update them")
                self.modified = True
        except Exception as e:
            print("Couldn't import GBFDAIO index.json, verify the path is correct")
            print("Exception:", e)

    async def test_fate(self : Updater, k) -> None:
        for i in range(0, FATE_LINK):
            for e in self.data["fate"][k][i]:
                s = e + "a"
                if s not in self.data["events"][k][i]:
                    if (await self.head(f"{IMG_BODY}{s}.png"))[0]:
                        print("fate", k, "found", s)
                        self.data["fate"][k][i].append(s)

    def read_npc_data(self : Updater) -> None:
        data = json.loads(pyperclip.paste())
        if (
            "ids" not in data
            or "suffixes" not in data
            or "names" not in data
            or "images" not in data
        ):
            raise Exception("Invalid data")
        self.pending_npc_data = data

    def process_npc_data(self : Updater) -> None:
        if len(self.pending_npc_data["suffixes"]) == 0:
            return
        print("Processing NPC data...")
        table : dict[str, list[str]] = {}
        alt_set : dict[str, str] = {}
        # read suffixes
        for suffix, ids in self.pending_npc_data["suffixes"].items():
            for element_id in ids:
                if element_id not in table:
                    try:
                        name = self.data["lookup"][element_id].split("/n ", 1)[1].split(" /", 1)[0]
                        if name == "gran":
                            test_id : str = str(int(element_id) + 1000)
                            if (
                                test_id in self.data["lookup"]
                                and self.data["lookup"][test_id].split("/n ", 1)[1].split(" /", 1)[0] == "djeeta"
                            ):
                                alt_set[element_id] = test_id
                        elif name == "djeeta":
                            test_id : str = str(int(element_id) - 1000)
                            if (
                                test_id in self.data["lookup"]
                                and self.data["lookup"][test_id].split("/n ", 1)[1].split(" /", 1)[0] == "gran"
                            ):
                                alt_set[element_id] = test_id
                    except:
                        pass
                    table[element_id] = []
                table[element_id].append(suffix)
        # set gran/djeeta
        for element_id, alt_id in alt_set.items():
            table[alt_id] = table[element_id]
        # apply suffix
        index : str
        idx : int
        add_type : id
        added : set[str] = set()
        for element_id, suffixes in table.items():
            if len(element_id) != 10:
                print(f"Warning: Invalid ID for {element_id}")
                continue
            if element_id.startswith(("302","303","304")):
                index = "characters"
                idx = CHARA_SCENE
                add_type = ADD_CHAR
            elif element_id.startswith(("371")):
                index = "skins"
                idx = CHARA_SCENE
                add_type = ADD_CHAR
            elif element_id.startswith(("399","305")):
                index = "npcs"
                idx = NPC_SCENE
                add_type = ADD_NPC
            else:
                print(f"Warning: Can't determine element type for {element_id}")
                continue
            if element_id not in self.data[index]:
                print(f"Warning: Element {element_id} isn't indexed")
                continue
            data = self.data[index][element_id] # reference
            count : int = 0
            for suffix in suffixes:
                if suffix not in data[idx]:
                    data[idx].append(suffix)
                    added.add(suffix)
                    count += 1
                    self.add(element_id, add_type)
            if count > 0:
                print(f"Added {count} scene files to {element_id}")
                self.data[index][element_id][idx].sort(key=lambda e: (int(e.split("_")[1]) if ("_" in e and e.split("_")[1].isnumeric()) else 0, e, len(e)))
                self.modified = True
        if len(added) > 0:
            added = list(added)
            added.sort()
            print("List of added suffixes:", " ".join(added))
        else:
            print("Done")

    ### Entry Point #################################################################################################################

    # To be called if needed before anything
    async def init_wiki(self : Updater) -> None:
        if "tested_wiki" in self.flags:
            return
        self.raise_flag("tested_wiki")
        self.use_wiki = await self.test_wiki()
        if not self.use_wiki:
            print("WARNING: Use of gbf.wiki is currently impossible")
        
    async def init_job(self : Updater) -> None:
        if "tested_job" in self.flags:
            return
        self.raise_flag("tested_job")
        await self.init_job_list()

    # HTTP client factory
    def init_http_client(self : Updater) -> httpcore2.AsyncConnectionPool:
        return httpcore2.AsyncConnectionPool(
            http2=True,
            max_connections=200,
            max_keepalive_connections=40,
            keepalive_expiry=60.0,
            socket_options=[
                (socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            ]
        )

    @asynccontextmanager
    async def init_all_http(self : Updater):
        global HTTP2_IMPORTED
        try:
            self.client = self.init_http_client()
            if HTTP2_IMPORTED:
                try:
                    http2.init(MAX_REQUEST, BASE_USER_AGENT)
                    self.get = self.get_http2
                    self.head = self.head_http2
                    print(f"Note: http2.pyd/so v{http2.version()} has been loaded and set")
                except Exception as e:
                    print("Failed to initialize http2.pyd/so:", e)
                    HTTP2_IMPORTED = False
                    self.get = self.get_httpcore
                    self.head = self.head_httpcore
            else:
                self.get = self.get_httpcore
                self.head = self.head_httpcore
            yield
        finally:
            await self.client.aclose()
            if HTTP2_IMPORTED:
                http2.close()

    # Start function
    async def start(self : Updater) -> None:
        print(f"GBFAL Updater v{VERSION}")
        # set Ctrl+C
        try: # unix
            asyncio.get_event_loop().add_signal_handler(signal.SIGINT, self.tasks.interrupt)
        except: # windows fallback
            signal.signal(signal.SIGINT, self.tasks.interrupt)
        # parse parameters
        prog_name : str
        try: prog_name = sys.argv[0].replace('\\', '/').split('/')[-1]
        except: prog_name = "updater.py" # fallback to default
        # Set Argument Parser
        parser : argparse.ArgumentParser = argparse.ArgumentParser(prog=prog_name, description=f"Asset Updater v{VERSION} for GBFAL https://mizagbf.github.io/GBFAL/")
        
        job = parser.add_mutually_exclusive_group()
        job.add_argument('-ij', '--importjob', help="import data from job_data_export.json.", action='store_const', const=True, default=False, metavar='')
        job.add_argument('-ej', '--exportjob', help="export data to job_data_export.json.", action='store_const', const=True, default=False, metavar='')
        
        primary = parser.add_argument_group('primary', 'main commands to update the data.')
        primary.add_argument('-r', '--run', help="search for new content.", action='store_const', const=True, default=False, metavar='')
        primary.add_argument('-u', '--update', help="update given elements.", nargs='+', default=None)
        primary.add_argument('-j', '--job', help="detailed job search. Add 'full' to trigger a full search.", action='store', nargs='?', default=False, metavar='FULL')
        primary.add_argument('-jq', '--jobquick', help="search for unused job secondary IDs. Can specify mainhand keys.", action='store', nargs='*', default=False, metavar='FULL')
        
        secondary = parser.add_argument_group('secondary', 'commands to update some specific data.')
        secondary.add_argument('-sc', '--scene', help="update scene content. Add optional strings to match.", nargs='*', default=None)
        secondary.add_argument('-si', '--sceneid', help="update scene content for given IDs.", nargs='+', default=None)
        secondary.add_argument('-lsc', '--lookscene', help="basic search of elements with given file suffix", nargs='+', default=None)
        secondary.add_argument('-sd', '--sound', help="update sound content. Add optional strings to match.", nargs='*', default=None)
        secondary.add_argument('-sdi', '--soundid', help="update sound content for given IDs.", nargs='+', default=None)
        secondary.add_argument('-ev', '--event', help="update event content. Add optional event IDs to update specific events.", nargs='*', default=None)
        secondary.add_argument('-fe', '--forceevent', help="force update event content for given event IDs.", nargs='+', default=None)
        secondary.add_argument('-ne', '--newevent', help="check new event content.", action='store_const', const=True, default=False, metavar='')
        secondary.add_argument('-fr', '--free', help="update story free quest content. Add an optional chapter to stop at.", action='store', nargs='?', type=int, default=0, metavar='LIMIT')
        secondary.add_argument('-st1', '--story1', help="update story arc 1 content. Add an optional chapter to stop at.", action='store', nargs='?', type=int, default=0, metavar='LIMIT')
        secondary.add_argument('-st2', '--story2', help="update story arc 2 content. Add an optional chapter to stop at.", action='store', nargs='?', type=int, default=0, metavar='LIMIT')
        secondary.add_argument('-ft', '--fate', help="update fate content. Add an optional fate ID to update or a range (START-END) or 'last' to update the latest.", action='store', nargs='?', default="", metavar='FATES')
        secondary.add_argument('-pt', '--partner', help="update all parner content. Time consuming.", action='store_const', const=True, default=False, metavar='')
        secondary.add_argument('-mn', '--missingnpc', help="search for missing NPCs. Time consuming.", action='store_const', const=True, default=False, metavar='')
        
        maintenance = parser.add_argument_group('maintenance', 'commands to perform specific maintenance tasks.')
        maintenance.add_argument('-lk', '--lookup', help="import and update manual_lookup.json and fetch the wiki to update the lookup table.", action='store_const', const=True, default=False, metavar='')
        maintenance.add_argument('-fj', '--fatejson', help="import and update manual_fate.json.", action='store_const', const=True, default=False, metavar='')
        maintenance.add_argument('-evj', '--eventjson', help="import and update manual_event.json.", action='store_const', const=True, default=False, metavar='')
        maintenance.add_argument('-mb', '--maintenancebuff', help="maintenance task to check existing buffs for new icons.", action='store_const', const=True, default=False, metavar='')
        maintenance.add_argument('-ms', '--maintenancesky', help="maintenance task to check sky compass arts for existing events.", action='store_const', const=True, default=False, metavar='')
        maintenance.add_argument('-mu', '--maintenancenpcthumbnail', help="maintenance task to check NPC thumbnails for existing NPCs.", action='store_const', const=True, default=False, metavar='')
        maintenance.add_argument('-mr', '--maintenanceraidappear', help="maintenance task to check Enemy Raid Appear spritesheets.", action='store_const', const=True, default=False, metavar='')
        maintenance.add_argument('-mbg', '--maintenancebackground', help="maintenance task to update generic backgrounds.", action='store_const', const=True, default=False, metavar='')
        maintenance.add_argument('-vl', '--valentine', help="rebuild valentine/white day list.", action='store_const', const=True, default=False, metavar='')
        
        settings = parser.add_argument_group('settings', 'commands to alter the updater behavior.')
        settings.add_argument('-au', '--adduncap', help="add elements to be updated during the next run.", nargs='*', default=None)
        settings.add_argument('-nc', '--nochange', help="disable update of the New category of changelog.json.", action='store_const', const=True, default=False, metavar='')
        settings.add_argument('-nr', '--noresume', help="disable the use of the resume file.", action='store_const', const=True, default=False, metavar='')
        settings.add_argument('-if', '--ignorefilecount', help="ignore known file count when updating elements.", action='store_const', const=True, default=False, metavar='')
        settings.add_argument('-da', '--gbfdaio', help="import index.json from GBFDAIO.", action='store', nargs=1, type=str, metavar='PATH')
        args : argparse.Namespace = parser.parse_args()
        
        async with self.init_all_http():
            # load self.data NOW
            self.load()
            # settings
            run_help : bool = True
            exit_on_fail : bool = False
            if args.nochange:
                self.update_changelog = False
            if args.noresume:
                self.use_resume = False
            else:
                self.load_resume()
            if args.ignorefilecount:
                self.ignore_file_count = True
            if args.adduncap is not None:
                for k in args.adduncap:
                    self.data['uncap_queue'].append(k)
                    self.modified = True
                run_help = False
            if args.gbfdaio is not None:
                self.import_gbfdaio(args.gbfdaio[0])
                run_help = False
            # run
            if args.run:
                await self.init_wiki()
                await self.init_job()
                self.run()
                run_help = False
            if args.update is not None and len(args.update) > 0:
                self.update_all(list(set(args.update)))
                run_help = False
            if args.job is not False:
                await self.init_job()
                self.search_job_detail(args.job == "full")
                run_help = False
            if args.jobquick is not False:
                self.search_job_second_id(args.jobquick)
                run_help = False
            if args.scene is not None:
                self.update_all_scene(list(set(args.scene)))
                run_help = False
            if args.sceneid is not None and len(args.sceneid) > 0:
                await self.update_all_scene_for_ids(list(set(args.sceneid)))
                run_help = False
            if args.lookscene is not None and len(args.lookscene) > 0:
                self.search_scene_files(list(set(args.lookscene)))
                run_help = False
            if args.sound is not None:
                self.update_all_sound(list(set(args.sound)))
                run_help = False
            if args.soundid is not None and len(args.soundid) > 0:
                self.update_all_sound_for_ids(list(set(args.soundid)))
                run_help = False
            if args.event is not None:
                self.update_all_event(args.event)
                run_help = False
            if args.forceevent is not None and len(args.forceevent) > 0:
                self.update_all_event(list(set(args.forceevent)), True)
                run_help = False
            if args.newevent:
                await self.init_wiki()
                await self.check_new_event()
                run_help = False
            if args.free is None or args.free > 0:
                self.update_all_story(-1, args.free)
                run_help = False
            if args.story1 is None or args.story1 > 0:
                self.update_all_story(0, args.story1)
                run_help = False
            if args.story2 is None or args.story2 > 0:
                self.update_all_story(1, args.story2)
                run_help = False
            if args.fate is None or args.fate != "":
                await self.update_all_fate(args.fate)
                run_help = False
            if args.partner:
                self.update_all_partner()
                run_help = False
            if args.missingnpc:
                self.search_missing_npc()
                run_help = False
            if args.importjob:
                self.importjob()
                exit_on_fail = True
                run_help = False
            elif args.exportjob:
                self.exportjob()
                run_help = False
            if args.lookup:
                await self.lookup()
                run_help = False
            if args.fatejson:
                self.update_manual_fate()
                run_help = False
            if args.eventjson:
                self.update_manual_event()
                run_help = False
            if args.maintenancebuff:
                await self.init_wiki()
                await self.maintenance_buff(False)
                run_help = False
            if args.maintenancesky:
                await self.maintenance_event_skycompass()
                run_help = False
            if args.maintenancenpcthumbnail:
                await self.maintenance_npc_thumbnail()
                run_help = False
            if args.maintenanceraidappear:
                await self.maintenance_raid_appear()
                run_help = False
            if args.maintenancebackground:
                await self.maintenance_generic_background()
                run_help = False
            if args.valentine:
                self.rebuild_valentine()
                run_help = False
            if run_help:
                parser.print_help()
                return
            if not await self.tasks.start() and exit_on_fail:
                print("An error occured, exiting to not compromise the data")
                return
            # clean up
            if self.use_resume:
                self.clear_resume()
            # post process
            if self.added: # we found stuff
                await self.lookup() # update the lookup
                # update other manual json files if needed
                if "found_event" in self.flags:
                    self.update_manual_event()
                if "found_fate" in self.flags:
                    self.update_manual_fate()
            if self.pending_npc_data is not None:
                self.process_npc_data()
            if self.modified:
                self.make_stats()
                self.save()

if __name__ == "__main__":
    asyncio.run(Updater().start())