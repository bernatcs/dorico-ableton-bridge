#pragma once
#include <juce_audio_basics/juce_audio_basics.h>
#include <vector>

// Seconds -> quarter notes, from the tempo events of a MIDI file
// (Dorico's "Export Tempo Track": repeats unrolled, gradual tempos as steps).
struct TempoMap
{
    struct Segment { double sec, beat, secPerBeat; };
    std::vector<Segment> segments { { 0.0, 0.0, 0.5 } };

    // events: (quarter-note position, seconds per quarter), any order.
    static TempoMap fromEvents (std::vector<std::pair<double, double>> events)
    {
        TempoMap map;
        std::sort (events.begin(), events.end());
        if (events.empty() || events.front().first > 0)
            events.insert (events.begin(), { 0.0, events.empty() ? 0.5 : events.front().second });
        map.segments.clear();
        double sec = 0;
        for (size_t i = 0; i < events.size(); ++i)
        {
            if (i > 0)
                sec += (events[i].first - events[i - 1].first) * events[i - 1].second;
            map.segments.push_back ({ sec, events[i].first, events[i].second });
        }
        return map;
    }

    static std::optional<TempoMap> fromMidiFile (const juce::File& file)
    {
        juce::FileInputStream in (file);
        juce::MidiFile midi;
        if (! in.openedOk() || ! midi.readFrom (in) || midi.getTimeFormat() <= 0)
            return std::nullopt;
        const double tpq = midi.getTimeFormat();
        std::vector<std::pair<double, double>> events;
        for (int t = 0; t < midi.getNumTracks(); ++t)
            for (const auto* e : *midi.getTrack (t))
                if (e->message.isTempoMetaEvent())
                    events.push_back ({ e->message.getTimeStamp() / tpq, e->message.getTempoSecondsPerQuarterNote() });
        return fromEvents (std::move (events));
    }

    const Segment& at (double sec) const
    {
        auto it = std::upper_bound (segments.begin(), segments.end(), sec,
                                    [] (double s, const Segment& seg) { return s < seg.sec; });
        return it == segments.begin() ? segments.front() : *std::prev (it);
    }

    double beatAt (double sec) const { const auto& s = at (sec); return s.beat + (sec - s.sec) / s.secPerBeat; }
    double bpmAt (double sec) const  { return 60.0 / at (sec).secPerBeat; }
};
