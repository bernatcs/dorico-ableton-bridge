# /// script
# requires-python = ">=3.10"
# dependencies = ["websockets>=12", "mido>=1.3"]
# ///
"""Keeps the Dorico-Ableton Bridge plugin's tempo map up to date.

Each time the open Dorico project is saved (and at start), it runs Dorico's
File > Export > Tempo Track through Dorico's Remote Control API, presses OK in
the dialog, and copies the exported MIDI of the first flow to
~/Library/Application Support/Dorico-Ableton Bridge/tempo.mid, which the plugin reloads.
It also leaves a copy in ~/Music/Dorico-Ableton Bridge/ to drag into Ableton's Arrangement
(Live then offers to import the tempo and time signature changes).

The plugin starts it by itself when Dorico loads it (with --parent <Dorico's pid>, so it
quits with Dorico); it can also be run by hand:  uv run helper/dorico_ableton_bridge_helper.py
Only one copy runs at a time. Needs Accessibility permission for the app that starts it
(Dorico, or Terminal when run by hand) to press OK.
"""
import asyncio
import csv
import fcntl
import json
import os
import shutil
import sys
import subprocess
import tempfile
import time
from pathlib import Path

import mido
import websockets

DORICO = "ws://127.0.0.1:4560"
APP_DIR = Path.home() / "Library/Application Support/Dorico-Ableton Bridge"
MAP_FILE = APP_DIR / "tempo.mid"
TOKEN_FILE = APP_DIR / "token"
LIVE_DIR = Path.home() / "Music/Dorico-Ableton Bridge"
DIALOG = "Export Tempo Track"
LIVE_SIGS = APP_DIR / "live_signatures.json"  # time signatures last imported into Live


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def osa(script):
    r = subprocess.run(["osascript", "-e", script], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(r.stderr.strip())
    return r.stdout.strip()


def dialog_open():
    return DIALOG in osa('tell application "System Events" to tell process "Dorico 6" to get name of every window')


def dialog_export_dir():
    # The "Export to:" path is the 4th static text of the dialog.
    return Path(osa(f'tell application "System Events" to tell process "Dorico 6" '
                    f'to get value of static text 4 of window "{DIALOG}"'))


def dialog_ok():
    osa(f'tell application "System Events" to tell process "Dorico 6" '
        f'to click button "OK" of group 1 of window "{DIALOG}"')


CONFIRM_OVERWRITE = '''
tell application "System Events" to tell process "Dorico 6"
    repeat with w in windows
        if name of w is "" and (count of groups of w) > 0 then
            if exists button "OK" of group 1 of w then
                click button "OK" of group 1 of w
                return "yes"
            end if
        end if
    end repeat
    return "no"
end tell'''


def confirm_overwrite():
    """Dorico asks before replacing last time's export: an untitled window with OK/Cancel."""
    return osa(CONFIRM_OVERWRITE) == "yes"


def write_live_midi(tempo_map, dst):
    """Live only imports a MIDI file's tempo and time signatures if a note spans them:
    add a track with one note from the start to the end of the tempo track."""
    midi = mido.MidiFile(tempo_map)
    end = max(sum(m.time for m in t) for t in midi.tracks)
    end = max(end, midi.ticks_per_beat)  # never a zero-length note
    note = mido.MidiTrack([
        mido.MetaMessage("track_name", name="Dorico-Ableton Bridge (borrar)", time=0),
        mido.Message("note_on", note=60, velocity=1, time=0),
        mido.Message("note_off", note=60, velocity=0, time=end),
    ])
    # One track (SMF 0), like most DAW tempo-map exports.
    out = mido.MidiFile(type=0, ticks_per_beat=midi.ticks_per_beat)
    out.tracks.append(mido.merge_tracks([*midi.tracks, note]))
    out.save(dst)


def signatures(midi_file):
    """[[beat, numerator, denominator], ...] of a MIDI file, and its length in beats."""
    midi = mido.MidiFile(midi_file)
    sigs, tick = [], 0
    for msg in mido.merge_tracks(midi.tracks):
        tick += msg.time
        if msg.type == "time_signature":
            sigs.append([tick / midi.ticks_per_beat, msg.numerator, msg.denominator])
    return sigs, tick / midi.ticks_per_beat


def notify(text):
    osa(f'display notification {json.dumps(text, ensure_ascii=False)} with title "Dorico-Ableton Bridge"')


async def live_ask(cmd, timeout=3):
    """Send a command to the DoricoAbletonBridge control surface in Live; None if it does not answer."""
    reply = APP_DIR / "live_reply"
    reply.unlink(missing_ok=True)
    (APP_DIR / "live_cmd").write_text(cmd)
    for _ in range(int(timeout * 10)):
        await asyncio.sleep(0.1)
        if reply.exists():
            return json.loads(reply.read_text())
    (APP_DIR / "live_cmd").unlink(missing_ok=True)
    return None


# Create > Import MIDI File, type the path in the Open panel, answer Yes to importing tempo and
# time signatures, then give the focus back to the app that had it.
LIVE_IMPORT = '''
on run {midiPath}
    tell application "System Events" to set prev to bundle identifier of first process whose frontmost is true
    tell application id "com.ableton.live" to activate
    tell application "System Events" to tell process "Live"
        repeat 30 times
            if frontmost then exit repeat
            delay 0.1
        end repeat
        if not frontmost then return "Live did not come to the front"
        click (first menu item of menu 1 of menu bar item "Create" of menu bar 1 whose name starts with "Import MIDI")
        repeat 30 times
            if exists window "Open" then exit repeat
            delay 0.1
        end repeat
        if not (exists window "Open") then return "the Open panel did not appear"
        delay 1 -- the panel takes a moment before it accepts keys
        repeat 5 times
            keystroke "g" using {command down, shift down}
            delay 0.6
            if exists sheet 1 of window "Open" then exit repeat
        end repeat
        if not (exists sheet 1 of window "Open") then
            key code 53 -- Escape: close the panel
            tell application id prev to activate
            return "the Go to Folder box did not open"
        end if
        -- Set the path in one go: typing it races the box's autocompletion.
        try
            set value of text field 1 of sheet 1 of window "Open" to midiPath
        on error
            try
                set value of combo box 1 of sheet 1 of window "Open" to midiPath
            on error
                keystroke midiPath
            end try
        end try
        delay 0.5
        key code 36 -- Return: go to the file
        repeat 20 times
            delay 0.1
            if not (exists sheet 1 of window "Open") then exit repeat
        end repeat
        if exists window "Open" then
            delay 0.4
            key code 36 -- Return: Open
        end if
        repeat 30 times
            if not (exists window "Open") then exit repeat
            delay 0.1
        end repeat
        if exists window "Open" then
            key code 53
            tell application id prev to activate
            return "the Open panel did not take the file"
        end if
        -- Live draws the question itself (no buttons for accessibility): it is a small untitled
        -- window whose default button, Yes, answers to Return.
        set answer to "Live did not ask to import the tempo"
        repeat 100 times
            delay 0.1
            repeat with w in windows
                if (name of w as text) is "" and item 2 of (get size of w) < 300 then
                    set frontmost to true
                    delay 0.2
                    key code 36
                    set answer to "ok"
                    exit repeat
                end if
            end repeat
            if answer is "ok" then exit repeat
        end repeat
    end tell
    tell application id prev to activate
    return answer
end run'''


async def update_live(midi_file):
    """Import the time signatures into Live's Arrangement when they changed; tell the user if it can't."""
    sigs, beats = signatures(midi_file)
    if LIVE_SIGS.exists() and json.loads(LIVE_SIGS.read_text()) == sigs:
        return
    if subprocess.run(["pgrep", "-x", "Live"], capture_output=True).returncode:
        return  # Live closed: try again on the next save
    manual = f"Importa a mano {midi_file.name} en Live"
    ready = await live_ask("prepare")
    if not ready or not ready.get("ok"):
        why = ready["why"] if ready else "elige DoricoAbletonBridge como Control Surface en Live"
        why = {"Live is playing": "Live está sonando"}.get(why, why)
        notify(f"Compases sin pasar a Live ({why}). {manual}.")
        log("Live not updated:", why)
        return
    r = subprocess.run(["osascript", "-", str(midi_file)], input=LIVE_IMPORT, capture_output=True, text=True)
    answer = r.stdout.strip() or r.stderr.strip()
    done = await live_ask("finish")
    clips = done.get("clips", []) if done else []
    # Live rounds the clip up to the end of its bar.
    if answer == "ok" and len(clips) == 1 and clips[0][0] == 0 and 0 <= clips[0][1] - beats < 8:
        LIVE_SIGS.write_text(json.dumps(sigs))
        log("Time signatures imported into Live.")
    else:
        notify(f"No he podido pasar los compases a Live. {manual}.")
        log("Live import failed:", answer, clips)


class Dorico:
    def __init__(self, ws):
        self.ws = ws
        self.status = {}

    @classmethod
    async def connect(cls):
        ws = await websockets.connect(DORICO, max_size=None, ping_interval=None)  # Dorico ignores pings
        hello = {"message": "connect", "clientName": "dorico-ableton-bridge", "handshakeVersion": "1.0"}
        if TOKEN_FILE.exists():
            hello["sessionToken"] = TOKEN_FILE.read_text().strip()
        await ws.send(json.dumps(hello))
        log("Connecting to Dorico (accept the request in Dorico the first time)...")
        while True:
            msg = json.loads(await ws.recv())
            if msg.get("message") == "sessiontoken":
                TOKEN_FILE.write_text(msg["sessionToken"])
                await ws.send(json.dumps({"message": "acceptsessiontoken", "sessionToken": msg["sessionToken"]}))
            elif msg.get("message") == "response":
                if msg.get("code") != "kConnected":
                    raise RuntimeError(f"Dorico refused the connection: {msg}")
                break
        d = cls(ws)
        d.reader = asyncio.get_running_loop().create_task(d._read())
        return d

    @property
    def alive(self):
        return not self.reader.done()

    async def _read(self):
        async for raw in self.ws:
            msg = json.loads(raw)
            if msg.get("message") == "status":
                self.status.update(msg)

    async def command(self, cmd):
        await self.ws.send(json.dumps({"message": "command", "command": cmd}))

    async def project_path(self):
        """Path of the open .dorico file, from a silent Text CSV export."""
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "text.csv"
            await self.command(f"File.Export.Text?File={out}&Show=false")
            for _ in range(50):
                await asyncio.sleep(0.1)
                if out.exists() and out.stat().st_size:
                    break
            else:
                return None
            await asyncio.sleep(0.2)
            rows = list(csv.DictReader(out.open(encoding="utf-8-sig")))
            return Path(rows[0]["Path"]) if rows and rows[0].get("Path") else None

    async def export_tempo_track(self, project_name):
        started = time.time()
        await self.command("File.Export?FilterID=TempoTrackExportFilter")
        for _ in range(50):
            await asyncio.sleep(0.1)
            if dialog_open():
                break
        else:
            raise RuntimeError("the Export Tempo Track dialog did not open")
        export_dir = dialog_export_dir()
        dialog_ok()
        for _ in range(100):
            await asyncio.sleep(0.1)
            confirm_overwrite()
            new = sorted(p for p in export_dir.rglob("*.mid") if p.stat().st_mtime >= started - 1)
            if new:
                await asyncio.sleep(0.3)  # let Dorico finish writing
                # ponytail: first flow only; multi-flow projects need the playing flow's map.
                tmp = MAP_FILE.with_suffix(".tmp")
                shutil.copyfile(new[0], tmp)
                tmp.replace(MAP_FILE)  # atomic: the plugin never sees half a file
                write_live_midi(MAP_FILE, LIVE_DIR / f"{project_name} - tempo y compases.mid")
                return new[0]
        raise RuntimeError(f"no tempo MIDI appeared in {export_dir}")


async def quit_with(pid):
    """Exit once the process that started us (Dorico) is gone."""
    while True:
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            log("Dorico closed.")
            os._exit(0)
        await asyncio.sleep(2)


async def main():
    APP_DIR.mkdir(parents=True, exist_ok=True)
    LIVE_DIR.mkdir(parents=True, exist_ok=True)
    lock = open(APP_DIR / "helper.lock", "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)  # released when this process ends
    except BlockingIOError:
        log("Already running.")
        return
    if "--parent" in sys.argv:
        watcher = asyncio.get_running_loop().create_task(quit_with(  # noqa: F841 (keep a reference)
            int(sys.argv[sys.argv.index("--parent") + 1])))
    while True:
        try:
            dorico = await Dorico.connect()
            log("Connected.")
            project, saved_at, score_id = None, None, None
            while dorico.alive:
                if dorico.status.get("activeOpenScoreID") != score_id:  # opened/switched project
                    score_id = dorico.status.get("activeOpenScoreID")
                    project = await dorico.project_path()
                    saved_at = None
                    log("Project:", project)
                mtime = project.stat().st_mtime if project and project.exists() else None
                if mtime and mtime != saved_at and not dorico.status.get("inPlayback"):
                    try:
                        src = await dorico.export_tempo_track(project.stem)
                        log("Tempo map updated from", src.name)
                        await update_live(LIVE_DIR / f"{project.stem} - tempo y compases.mid")
                    except Exception as e:  # keep running: next save retries
                        log("Export failed:", e)
                    saved_at = mtime
                await asyncio.sleep(1)
            log("Lost the connection to Dorico.")
        except (OSError, websockets.ConnectionClosed) as e:
            log("Dorico not reachable, retrying in 5 s:", e)
            await asyncio.sleep(5)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
