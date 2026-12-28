# Design

## Context

The practice view (F0012) already has a clock, a cursor and a song model with strings and frets.
The requirements are in `specs/`.

## Goals / Non-Goals

**Goals:** one place that says what the hand does at each position, which another drawing, such
as the 3D guitar, can use too.

**Non-Goals:** a real neck with frets to scale. Even spaces leave room for the numbers on a phone.

## Architecture

```
position, guitar, repetition ─▶ neck.js handAt() ─▶ {held, struck, next} ─▶ fretboard.js show()
section, guitar, repetition ─▶ neck.js fretWindow() ─▶ {first, last} ─────▶ fretboard.js drawFretboard()
```

- `neck.js` decides. It imports only `song.js`, without DOM or sound.
- `fretboard.js` draws in SVG. It knows nothing about songs.
- `view.js` connects them each time the position, the guitar or the repetition changes.

Nothing is stored between steps: the same position always gives the same drawing.

## Contracts and Data

- `handAt(song, {measure, slot}, track, loop)` returns `{held, struck, next}`. `held` and `next`
  are notes of `song.js`, or null.
- The preference `neck` (true by default) joins the ones saved in `localStorage`.
- CLI, API, tab format and JSON report: N/A.

## Audio and Heuristics

N/A. A note is shown for as long as `song.js` says that it rings, up to 16 slots, as in the
player. A palm muted note stays until the next one, because the hand does.

## Security, Rights and Gear

The tab still never leaves the browser, and its texts are written with `textContent`. Nothing is
sent to the pedal.

## User Experience

| state | what is shown |
|---|---|
| no tab | no fretboard |
| stopped, on a note | that note filled, the next one with a dashed ring |
| playing | the same, following the cursor; a note that keeps ringing is outlined |
| silence | only the next one |
| end of the song | "Sigue: nada más" |
| hidden | nothing; the "Mástil" box brings it back |

Components of the ToneMatch design system: Fretboard (new, added for this feature), Card, Transport
(the "Mástil" box and the position bar) and the legend. Tokens: `mine` for what sounds, as in the
tab, and `text` for what comes next. Amber is not used, because in the tab it means an open note.

A tab opens with the fretboard under it. Playing, moving with the keyboard or picking a place on the
tab makes it sticky at the bottom and scrolls to the current measure. With the fretboard in
view, the position bar always shows the measure and the beat, and two lines at most for the note. The other controls put it back,
because scrolling would move them away from the pointer, and so does scrolling up to the controls: the
page does not follow the music until the user goes back to the tab or touches nothing for 5 seconds.
Then the fretboard comes back, and the page scrolls when a new measure starts. It never leaves the block that it shares with
the tab, so it does not cover the controls. On screens lower than 660 px it is never sticky, because
both would not fit.

## Decisions

| # | decision | discarded alternative | why |
|---|---|---|---|
| 1 | Under the tab, and sticky while practicing | above the tab, or sticky always | it is in view during long sections and covers nothing when a tab opens |
| 2 | 1st string on top | as the player sees the neck | same order as the tab above it |
| 3 | Positions in percentages and text in pixels | an SVG with `viewBox` | the numbers do not shrink on a phone |
| 4 | Window of frets per section | the 24 frets always | on a phone a fret would be 13 px wide |
| 5 | Always the next note, even if it repeats the position | the next different one | it would hide how many times to play it; the ring stays visible around the mark |
| 6 | Muted and open strings have a column each | one place for both | when one follows the other, both can be read |
| 7 | Nothing is held across the start of a loop | remember what was played | the first pass would show a note that nobody played |

## Risks / Trade-offs

- [A section that uses the whole neck gives narrow frets on a phone] → the current note is drawn on
  top, and the next one is also in text.
- [The format accepts frets up to 99] → the neck grows up to the highest one; no note is moved or
  left out.
- [On later passes of a loop, the tail of its last note is not shown] → it only happens if the loop
  starts with a silence; see decision 7.
