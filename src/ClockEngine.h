#pragma once
#include <juce_audio_basics/juce_audio_basics.h>
#include <cmath>

// Converts the host transport (playing, position in quarter notes, tempo) into
// MIDI Clock (24 per quarter) + Song Position Pointer + Continue/Stop.
// emit(sampleOffsetInBlock, message) receives each message.
struct ClockEngine
{
    struct Transport { bool playing; double ppq; double bpm; };

    template <typename Emit>
    void process (Transport t, int numSamples, double sampleRate, Emit&& emit)
    {
        if (! t.playing || t.bpm <= 0)
        {
            if (running)
                emit (0, juce::MidiMessage::midiStop());
            running = false;
            return;
        }

        const double beatsPerSample = t.bpm / 60.0 / sampleRate;
        const double end = t.ppq + numSamples * beatsPerSample;

        if (! running && t.ppq < 0)
            return; // pre-roll before bar 1: wait

        // The host jumped (locate while playing, cycle): restart the slave there.
        const bool jumped = running && std::abs (t.ppq - expectedPpq) > 0.5;

        if (! running || jumped)
        {
            if (running)
                emit (0, juce::MidiMessage::midiStop());
            const int sixteenth = juce::jlimit (0, 16383, (int) std::floor (t.ppq * 4.0 + 1e-9));
            emit (0, juce::MidiMessage::songPositionPointer (sixteenth));
            emit (0, juce::MidiMessage::midiContinue());
            nextTick = (long long) sixteenth * 6;
            running = true;
        }

        while (nextTick / 24.0 < end)
        {
            const int offset = juce::jlimit (0, numSamples - 1,
                                             (int) ((nextTick / 24.0 - t.ppq) / beatsPerSample));
            emit (offset, juce::MidiMessage::midiClock());
            ++nextTick;
        }

        expectedPpq = end;
    }

    bool running = false;
    long long nextTick = 0;
    double expectedPpq = 0;
};
