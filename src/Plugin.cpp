#include <juce_audio_processors/juce_audio_processors.h>
#include <juce_audio_devices/juce_audio_devices.h>
#include "ClockEngine.h"
#include "TempoMap.h"
#include <mutex>
#include <spawn.h>
#include <sys/wait.h>
#include <unistd.h>

extern char** environ;

// Starts the helper once per process, detached, logging to ~/Library/Logs/DoricoAbletonBridge-helper.log.
// It gets this process's pid so it quits with Dorico, and it exits by itself if another copy already runs.
// The helper path is this source tree's (baked in by CMake): moving the folder needs a rebuild.
static void startHelper()
{
    static std::once_flag once;
    std::call_once (once, []
    {
        const juce::File helper (DORICO_ABLETON_BRIDGE_HELPER);
        const auto home = juce::File::getSpecialLocation (juce::File::userHomeDirectory);
        juce::File uv;
        for (auto f : { juce::File ("/opt/homebrew/bin/uv"), juce::File ("/usr/local/bin/uv"), home.getChildFile (".local/bin/uv") })
            if (f.existsAsFile()) { uv = f; break; }
        if (! helper.existsAsFile() || uv == juce::File())
            return;

        auto quote = [] (const juce::String& s) { return "'" + s.replace ("'", "'\\''") + "'"; };
        const auto log = home.getChildFile ("Library/Logs/DoricoAbletonBridge-helper.log");
        // "( ... & )": the subshell exits at once, so the helper is not left as our child.
        const auto cmd = "( exec " + quote (uv.getFullPathName()) + " run " + quote (helper.getFullPathName())
                       + " --parent " + juce::String ((int) getpid()) + " >> " + quote (log.getFullPathName()) + " 2>&1 & )";
        const char* argv[] = { "/bin/sh", "-c", cmd.toRawUTF8(), nullptr };
        pid_t pid;
        if (posix_spawn (&pid, "/bin/sh", nullptr, nullptr, const_cast<char**> (argv), environ) == 0)
            waitpid (pid, nullptr, 0);
    });
}

// Silent instrument for Dorico's rack. Dorico only gives plugins play/stop and the
// real playback time in seconds (its tempo/ppq are fixed), so the musical position
// comes from the tempo map the helper exports. Sends MIDI Clock + Song Position
// through its own virtual MIDI port "Dorico-Ableton Bridge".
class DoricoAbletonBridgeProcessor : public juce::AudioProcessor, private juce::Timer
{
public:
    DoricoAbletonBridgeProcessor()
        : AudioProcessor (BusesProperties().withOutput ("Out", juce::AudioChannelSet::stereo(), true))
    {
        // DORICO_ABLETON_BRIDGE_PORT: other port name, for tests (two virtual ports can't share a name).
        midiOut = juce::MidiOutput::createNewDevice (juce::SystemStats::getEnvironmentVariable ("DORICO_ABLETON_BRIDGE_PORT", "Dorico-Ableton Bridge"));
        if (midiOut != nullptr)
            midiOut->startBackgroundThread(); // sendBlockOfMessages only delivers with this running
        timerCallback();
        startTimerHz (2);
        startHelper();
    }

    ~DoricoAbletonBridgeProcessor() override { stopTimer(); }

    void prepareToPlay (double sr, int) override { sampleRate = sr; }
    void releaseResources() override {}

    void processBlock (juce::AudioBuffer<float>& audio, juce::MidiBuffer&) override
    {
        audio.clear();
        ClockEngine::Transport t { false, 0.0, 0.0 };
        double sec = 0;
        if (auto* head = getPlayHead())
            if (auto pos = head->getPosition())
            {
                t.playing = pos->getIsPlaying();
                sec = pos->getTimeInSeconds().orFallback (0.0);
            }

        const TempoMap* map = current.load();
        if (map == nullptr)
            t.playing = false; // no tempo map yet: stay silent rather than send a wrong bar
        else
        {
            t.ppq = map->beatAt (sec);
            t.bpm = map->bpmAt (sec);
        }
        debugPlaying = t.playing; debugSec = sec; debugPpq = t.ppq; debugBpm = t.bpm;

        out.clear();
        engine.process (t, audio.getNumSamples(), sampleRate,
                        [this] (int offset, const juce::MidiMessage& m) { out.addEvent (m, offset); });
        if (midiOut != nullptr && ! out.isEmpty())
            // ponytail: JUCE schedules these on its own thread (ms resolution, allocates);
            // switch to CoreMIDI timestamps if Ableton shows jitter.
            midiOut->sendBlockOfMessages (out, juce::Time::getMillisecondCounterHiRes(), sampleRate);
    }

    // Message thread: reload the tempo map when the helper rewrites it.
    void timerCallback() override
    {
        const auto mtime = mapFile.getLastModificationTime();
        if (mapFile.existsAsFile() && mtime != loadedTime)
            if (auto loaded = TempoMap::fromMidiFile (mapFile))
            {
                loadedTime = mtime;
                retired = std::move (live);                 // swapped out >= 0.5 s ago: no block uses it
                live = std::make_unique<TempoMap> (std::move (*loaded));
                current.store (live.get());
            }

        if (logFile.existsAsFile()) // debug: create ~/Library/Logs/DoricoAbletonBridge.log to enable
            logFile.appendText (juce::String::formatted ("%.3f playing=%d sec=%.4f beat=%.4f bpm=%.3f map=%d\n",
                juce::Time::getMillisecondCounterHiRes() / 1000.0, (int) debugPlaying.load(), debugSec.load(),
                debugPpq.load(), debugBpm.load(), (int) (live != nullptr)));
    }

    const juce::String getName() const override { return "Dorico-Ableton Bridge"; }
    bool acceptsMidi() const override { return false; }
    bool producesMidi() const override { return false; }
    double getTailLengthSeconds() const override { return 0; }
    juce::AudioProcessorEditor* createEditor() override { return nullptr; }
    bool hasEditor() const override { return false; }
    int getNumPrograms() override { return 1; }
    int getCurrentProgram() override { return 0; }
    void setCurrentProgram (int) override {}
    const juce::String getProgramName (int) override { return {}; }
    void changeProgramName (int, const juce::String&) override {}
    void getStateInformation (juce::MemoryBlock&) override {}
    void setStateInformation (const void*, int) override {}

private:
    std::unique_ptr<juce::MidiOutput> midiOut;
    ClockEngine engine;
    juce::MidiBuffer out;
    double sampleRate = 48000;

    const juce::File home { juce::File::getSpecialLocation (juce::File::userHomeDirectory) };
    const juce::File mapFile { home.getChildFile ("Library/Application Support/Dorico-Ableton Bridge/tempo.mid") };
    const juce::File logFile { home.getChildFile ("Library/Logs/DoricoAbletonBridge.log") };
    juce::Time loadedTime;
    std::unique_ptr<TempoMap> live, retired;
    std::atomic<const TempoMap*> current { nullptr };

    std::atomic<bool> debugPlaying { false };
    std::atomic<double> debugSec { 0 }, debugPpq { 0 }, debugBpm { 0 };
};

juce::AudioProcessor* JUCE_CALLTYPE createPluginFilter() { return new DoricoAbletonBridgeProcessor(); }
