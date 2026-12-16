// Self-check for TempoMap and ClockEngine. Build target: DoricoAbletonBridgeTests.
#include "../src/ClockEngine.h"
#include "../src/TempoMap.h"
#include <cassert>
#include <iostream>

static bool near (double a, double b) { return std::abs (a - b) < 1e-9; }

int main()
{
    // 120 bpm for 4 quarters, then 60 bpm.
    auto map = TempoMap::fromEvents ({ { 4.0, 1.0 }, { 0.0, 0.5 } });
    assert (near (map.beatAt (1.0), 2.0));
    assert (near (map.beatAt (2.0), 4.0));
    assert (near (map.beatAt (3.0), 5.0));
    assert (near (map.beatAt (-0.25), -0.5)); // pre-roll
    assert (near (map.bpmAt (2.5), 60.0));

    // Play 2 s at 120 bpm from beat 1 (sixteenth 4) in 512-sample blocks.
    ClockEngine engine;
    const double sr = 48000;
    std::vector<juce::MidiMessage> sent;
    auto emit = [&] (int, const juce::MidiMessage& m) { sent.push_back (m); };
    double sec = 0.5;
    for (int i = 0; i < 188; ++i, sec += 512 / sr)
        engine.process ({ true, map.beatAt (sec), map.bpmAt (sec) }, 512, sr, emit);
    assert (sent[0].isSongPositionPointer() && sent[0].getSongPositionPointerMidiBeat() == 4);
    assert (sent[1].isMidiContinue());
    const auto clocks = std::count_if (sent.begin(), sent.end(), [] (auto& m) { return m.isMidiClock(); });
    // 0.5 s -> 2.505 s crosses the change at 2 s: beats 1.0 -> 4.505, ticks 24..108 => 85 clocks
    assert (clocks == 85);

    // Jump (locate while playing) -> Stop, new SPP, Continue.
    sent.clear();
    engine.process ({ true, 13.0, 120 }, 512, sr, emit);
    assert (sent[0].isMidiStop() && sent[1].isSongPositionPointer() && sent[2].isMidiContinue());
    assert (sent[1].getSongPositionPointerMidiBeat() == 52);

    // Stop.
    sent.clear();
    engine.process ({ false, 0, 120 }, 512, sr, emit);
    assert (sent.size() == 1 && sent[0].isMidiStop());

    std::cout << "tests ok\n";
}
