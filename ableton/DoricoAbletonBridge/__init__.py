# Ableton Live control surface for Dorico-Ableton Bridge.
# The helper writes a command ("prepare" or "finish") to live_cmd; this answers in live_reply (JSON).
#   prepare: refuse if Live is playing; otherwise select an empty MIDI track "Dorico-Ableton Bridge" in the
#            Arrangement at bar 1, ready for Create > Import MIDI File.
#   finish:  report the imported clip(s) on that track and delete them.
import json
import os

import Live
from _Framework.ControlSurface import ControlSurface

DIR = os.path.expanduser("~/Library/Application Support/Dorico-Ableton Bridge")
CMD = os.path.join(DIR, "live_cmd")
REPLY = os.path.join(DIR, "live_reply")
TRACK = "Dorico-Ableton Bridge"


class DoricoAbletonBridge(ControlSurface):
    def __init__(self, c_instance):
        ControlSurface.__init__(self, c_instance)
        self.schedule_message(1, self._tick)

    def _tick(self):
        if os.path.exists(CMD):
            try:
                with open(CMD) as f:
                    cmd = f.read().strip()
                os.remove(CMD)
                reply = {"prepare": self._prepare, "finish": self._finish}[cmd]()
            except Exception as e:
                reply = {"ok": False, "why": repr(e)}
            tmp = REPLY + ".tmp"
            with open(tmp, "w") as f:
                json.dump(reply, f)
            os.replace(tmp, REPLY)
        self.schedule_message(1, self._tick)

    def _track(self):
        for t in self.song().tracks:
            if t.name == TRACK:
                return t
        return None

    @staticmethod
    def _clear(track):
        for clip in list(track.arrangement_clips):
            track.delete_clip(clip)

    def _prepare(self):
        song = self.song()
        if song.is_playing:
            return {"ok": False, "why": "Live is playing"}
        track = self._track()
        if track is None:
            song.create_midi_track(-1)
            track = song.tracks[-1]
            track.name = TRACK
        self._clear(track)
        song.view.selected_track = track
        view = Live.Application.get_application().view
        view.show_view("Arranger")
        view.focus_view("Arranger")
        song.current_song_time = 0.0
        return {"ok": True}

    def _finish(self):
        track = self._track()
        if track is None:
            return {"ok": False, "why": "no Dorico-Ableton Bridge track"}
        clips = [[c.start_time, c.end_time] for c in track.arrangement_clips]
        self._clear(track)
        return {"ok": True, "clips": clips}


def create_instance(c_instance):
    return DoricoAbletonBridge(c_instance)
