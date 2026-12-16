// Loads the built Dorico-Ableton Bridge VST3 and plays it like Dorico does (play flag + real
// seconds only), in real time, so a MIDI monitor on "Dorico-Ableton Bridge" can check the output.
// Usage: DoricoAbletonBridgeHostCheck <plugin.vst3> <startSeconds> <durationSeconds>
#include <juce_audio_processors/juce_audio_processors.h>
#include <iostream>

struct FakeDorico : juce::AudioPlayHead
{
    double seconds = 0;
    bool playing = false;
    juce::Optional<PositionInfo> getPosition() const override
    {
        PositionInfo p;
        p.setIsPlaying (playing);
        p.setTimeInSeconds (seconds);
        p.setTimeInSamples ((juce::int64) (seconds * 48000.0)); // what VST3 actually carries
        p.setBpm (162.0);                    // what Dorico reports: fixed, wrong
        p.setPpqPosition (seconds * 162 / 60);
        return p;
    }
};

int main (int argc, char** argv)
{
    if (argc < 4) { std::cerr << "usage: host <plugin.vst3> <start> <duration>\n"; return 1; }
    juce::ScopedJuceInitialiser_GUI init;
    juce::VST3PluginFormat format;
    juce::OwnedArray<juce::PluginDescription> found;
    format.findAllTypesForFile (found, argv[1]);
    if (found.isEmpty()) { std::cerr << "plugin not found\n"; return 1; }
    juce::String error;
    const double sr = 48000; const int block = 512;
    auto plugin = format.createInstanceFromDescription (*found[0], sr, block, error);
    if (plugin == nullptr) { std::cerr << error << "\n"; return 1; }

    FakeDorico dorico;
    plugin->setPlayHead (&dorico);
    plugin->prepareToPlay (sr, block);
    juce::AudioBuffer<float> audio (2, block);
    juce::MidiBuffer midi;

    juce::Thread::sleep (1500); // let a MIDI monitor connect to the new port
    dorico.seconds = std::atof (argv[2]);
    dorico.playing = true;
    const auto t0 = juce::Time::getMillisecondCounterHiRes();
    const int blocks = (int) (std::atof (argv[3]) * sr / block);
    for (int i = 0; i < blocks; ++i)
    {
        plugin->processBlock (audio, midi);
        dorico.seconds += block / sr;
        while (juce::Time::getMillisecondCounterHiRes() < t0 + (i + 1) * block / sr * 1000.0)
            juce::Thread::sleep (1);
    }
    dorico.playing = false;
    plugin->processBlock (audio, midi);
    juce::Thread::sleep (500);
    plugin->releaseResources();
    std::cout << "played " << argv[3] << " s from " << argv[2] << " s\n";
}
