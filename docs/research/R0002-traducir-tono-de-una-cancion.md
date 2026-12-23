# R0002 — How do you turn the tone of a song into a repeatable setup for my gear?

| field | value |
|---|---|
| **Status** | `concluded` |
| **Author** | p.bastian.2021@gmail.com |
| **Date** | 2026-11-29 to 2026-12-23 |
| **Time budget** | no fixed limit: done song by song while playing them |
| **Feeds** | F0011 (song sheets), F0012 (tab practice), F0002 (G1X Four catalog) |

## 1. Question

What steps and what data does it take to go from "I want to sound like this song" to an
amplifier and pedal setup that can be saved, repeated and adjusted? The answer decides what
a song sheet stores (F0011) and what a tool for practicing the part needs (F0012).

## 2. What is already known

- **Gear used:** Ibanez GRX120SP (humbuckers), Zoom G1X Four (firmware 2.00, 50 memories,
  up to 5 effects per patch) and a Freeman GA-20RT amplifier (Gain, Volume, Treble, Middle,
  Bass, Reverb and a Clean/Drive channel; no memory).
- **Pedal editor:** ToneLib Zoom 4.3.1 (freeware) shows the chain, the parameters of each
  block and the memory use. Zoom Guitar Lab does the same, with more steps. The firmware is
  not an editor.
- **Sources for the original gear:** Equipboard, Premier Guitar (Rig Rundown), Guitar World,
  MusicRadar, Bonedo and Sound On Sound. They give the gear on the recording, almost never
  knob values.
- **Tablature:** Songsterr (with rhythm and a synchronized original-audio mode) and Ultimate
  Guitar (often without rhythm). Transcriptions belong to their authors: they are not copied
  to the repository.

## 3. Experiments

Six songs set up by hand, checked by ear against the recording. The full values become the
first example sheets of F0011.

| # | song | what was tried | result |
|---|---|---|---|
| 1 | Loser (Tame Impala) | fuzz + flanger + short delay + reverb, amp on Clean | works; phaser and flanger together buried the riff, so only the flanger stayed |
| 2 | Do I Wanna Know? (Arctic Monkeys) | soft overdrive + tremolo as the key effect | works; the tremolo Rate is set by ear to the pulse of the riff |
| 3 | R U Mine? (Arctic Monkeys) | NYC Muff with high Sustain + amp on Drive | too much noise when brushing the strings; the amp on Clean, Sustain 70 and a ZNR solved it |
| 4 | Master of Puppets (Metallica) | Comp + HG THRTTL with high MdCut + ZNR | works; two stacked drives (DIST 1 + HG THRTTL) added nothing, so one stayed |
| 5 | Delusions of Saviour (Slayer) | two variants: MS 800 with the amp on Clean, or HG THRTTL with the amp on Drive | both work; the ZNR had to go after the gain, with Detect on GTRIN |
| 6 | Call Me Little Sunshine (Ghost) | two patches (clean intro and riff) with the same amp | the Chorus did not fit in memory; it was replaced with TapeEcho, or space was freed |

## 4. Conclusion and recommendation

**Answer (medium-high confidence, based on 6 songs in different styles):** the process is
repeatable if each song is saved with this data, and if the same assembly rules are always
checked.

### 4.1 Minimum data of a sheet

1. Tuning per string (tabs do not always match: confirm by ear) and tempo, with its changes.
2. Recommended pickup per section.
3. Real amp: channel and every knob.
4. One or more patches (per section or as A/B variants): memory number, name and chain of
   blocks in order with all their parameters.
5. Fine adjustments of the form "if it sounds X, move Y".
6. Sources (links), never copied audio, lyrics or tablature.

### 4.2 Assembly rules (candidates for automatic validation in F0011)

| rule | description | origin |
|---|---|---|
| L-01 | With an amp simulator in the patch (MS 800), the real amp goes on Clean: two stages of amp distortion sound muddy | Slayer, Ghost |
| L-02 | The ZNR goes after the last gain stage and before delay and reverb | Master of Puppets, Slayer |
| L-03 | Do not use two modulation blocks at once | Loser |
| L-04 | ZNR with Detect on GTRIN (EFXIN reacts to the distortion noise) | Slayer, Ghost |
| L-05 | At most 5 blocks per patch (G1X Four limit) and finite memory: an effect that is not installed may not fit | Ghost |
| L-06 | Delay that follows the tempo: quarter note = 60000/BPM ms, eighth note = 30000/BPM ms | Ghost |

### 4.3 Findings about parameters (feed F0002)

- **Comp · Attack:** Slow lets the pick attack through and Fast squeezes it. An initial
  suggestion that had it backwards was corrected.
- **HG THRTTL · MdCut:** higher = more scooped mids (65-70 for Metallica, 35-40 for Slayer).
  A suggestion to "raise MdCut so it sounds less scooped" was backwards.
- **TS Drive as a boost:** very low Gain (~10) and high Volume (~70). With high Gain it sounds
  nasal.
- **FD Spring · Lo/Hi:** at 100 it booms and sounds harsh; the starting point is 60/70.
- **NYC Muff · Balance:** 100 = full fuzz; lower mixes in clean signal.

Blocks and parameters surveyed with ToneLib Zoom (names, without confirmed ranges; the ranges
are completed in F0002 with the firmware):

| block | ToneLib category | parameters |
|---|---|---|
| Comp | Dynamics | Sense, Attack (Slow/Fast), Tone, Volume |
| ZNR | Dynamics | Detect (GTRIN/EFXIN), Depth, Threshold, Decay |
| NYC Muff | Overdrive / Distortion | Sustain, Tone, Balance, Volume |
| Zen O.DRV | Overdrive / Distortion | Gain, Tone, Voice, Volume |
| TS Drive | Overdrive / Distortion | Gain, Boost (Off/On), Tone, Volume |
| HG THRTTL | Overdrive / Distortion | Gain, Tone, MdCut, Volume |
| MS 800 | Amp simulator | Input (LO/HI), Bass, Middle, Treble, Presence, Gain, Volume |
| Chorus | Modulation | Depth, Rate, Tone, Mix |
| VinFLNGR | Modulation | PreD, Depth, Rate, Resonance |
| Phaser | Modulation | Color, Depth, Rate, Resonance |
| Tremolo | Modulation | Wave, Depth, Rate, Volume |
| TapeEcho | Delay | Time, F.B., Mix, Tail (Off/On) |
| AnalogDly | Delay | Time, F.B., Mix, Tail (Off/On) |
| Spring | Reverb | PreD, Decay, Mix, Tail (Off/On) |
| FD Spring | Reverb | Color (0/1), Lo, Hi, Mix |
| Room | Reverb | PreD, Decay, Mix, Tail (Off/On) |

### 4.4 For practicing the part (feeds F0012)

The hardest part was the rhythm, not the tone: reading eighth- and sixteenth-note beams,
partial palm mute (only under the P. M. line), the "1 e & a" count and alternate picking with
strokes in the air. A viewer with the tab, a cursor synchronized with a metronome, looping by
measure or section and note-by-note navigation answered those questions better than written
explanations.

**Next step:** create F0011 and F0012. Move the table in 4.3 to the catalog when F0002 is
implemented.

## 5. Risks found

- **Values set by ear:** they depend on the player's guitar, pickups and amp. A sheet is a
  starting point, not a truth; the tonematch comparison (F0009) serves to refine it.
- **Judgment errors that slip in:** two parameter suggestions were backwards (Comp Attack and
  MdCut). The rules have to be written and tested, not just remembered.
- **Copyrighted transcriptions:** tabs and their rhythms cannot live in the repository. The
  practice tool has to load them from the user's computer.
- **Pedal memory:** a sheet may ask for an effect that does not fit in someone else's pedal.
