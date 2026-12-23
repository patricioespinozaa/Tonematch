/* Metronome and note tones on the Web Audio clock. Sound is scheduled a little ahead of time and
   the screen only follows what already sounded, so a slow drawing never bends the rhythm. */
import { nextSlot, notesAt, slotSeconds } from "./song.js";
import { SLOTS_PER_BEAT } from "./schema.js";

const COUNT_IN = 4;
const TICK_MS = 25;
const AHEAD_S = 0.12;
const AHEAD_HIDDEN_S = 1.5; // browsers slow down the timers of a hidden tab to one per second
const START_DELAY_S = 0.08;
const MUTE_S = 0.12;
const DEAD_S = 0.05;

/* Schedules an oscillator that decays from `level` to silence. */
function tone(ctx, out, { type, hz, at, seconds, level, cutoff }) {
  const osc = ctx.createOscillator();
  const gain = ctx.createGain();
  const filter = ctx.createBiquadFilter();
  osc.type = type;
  osc.frequency.value = hz;
  filter.type = "lowpass";
  filter.frequency.value = cutoff;
  gain.gain.setValueAtTime(0.0001, at);
  gain.gain.exponentialRampToValueAtTime(level, at + 0.003);
  gain.gain.exponentialRampToValueAtTime(0.0001, at + Math.max(seconds, 0.01));
  osc.connect(filter).connect(gain).connect(out);
  osc.start(at);
  osc.stop(at + seconds + 0.02);
}

export class Player {
  #ctx = null;
  #out = null; // what is scheduled goes through here, so that it can be silenced at once
  #timer = null;
  #frame = null;
  #events = []; // what the screen must show, and when
  #next = null; // next position to schedule; null when the song has ended
  #countIn = 0; // clicks left to schedule
  #started = false; // the first note after the count-in is scheduled
  #time = 0;

  /* `options()` returns {song, track, tempo, loop, click, notes} and is read on every step, so a
     change is heard right away. `on` has count(left), slot(position) and end(). */
  constructor(options, on) {
    this.options = options;
    this.on = on;
  }

  get playing() { return this.#timer !== null; }

  /* Starts with a count-in. Call it from a user gesture: browsers block audio until then. */
  play(position) {
    if (this.playing) return;
    this.#ctx ??= new AudioContext();
    this.#ctx.resume();
    this.#countIn = COUNT_IN;
    this.#started = false;
    this.#restart(position);
    this.#timer = setInterval(() => { this.#schedule(); this.#show(); }, TICK_MS);
    const draw = () => {
      this.#show();
      if (this.playing) this.#frame = requestAnimationFrame(draw);
    };
    this.#frame = requestAnimationFrame(draw);
  }

  pause() {
    clearInterval(this.#timer);
    cancelAnimationFrame(this.#frame);
    this.#timer = null;
    this.#events = [];
    this.#out?.disconnect();
  }

  /* Goes on from another position; a count-in under way is not cut. */
  seek(position) {
    if (!this.playing) return;
    if (this.#started) this.#restart(position);
    else this.#next = position;
  }

  #restart(position) {
    this.#out?.disconnect();
    this.#out = this.#ctx.createGain();
    this.#out.connect(this.#ctx.destination);
    this.#events = [];
    this.#next = position;
    this.#time = this.#ctx.currentTime + START_DELAY_S;
  }

  #schedule() {
    const now = this.#ctx.currentTime;
    // After a stall, go on from here instead of playing everything that was missed at once.
    if (this.#time < now) this.#time = now + START_DELAY_S / 2;
    const limit = now + (document.hidden ? AHEAD_HIDDEN_S : AHEAD_S);
    while (this.#next && this.#time < limit) {
      if (this.#countIn > 0) this.#scheduleCount();
      else this.#scheduleSlot();
    }
  }

  #scheduleCount() {
    const { song, tempo } = this.options();
    const left = this.#countIn--;
    this.#click(left === COUNT_IN);
    this.#events.push({ at: this.#time, run: () => this.on.count(left) });
    this.#time += slotSeconds(song, this.#next.measure, tempo) * SLOTS_PER_BEAT;
  }

  #scheduleSlot() {
    const { song, track, tempo, loop, click, notes } = this.options();
    const position = this.#next;
    this.#started = true;
    const seconds = slotSeconds(song, position.measure, tempo);
    if (click && position.slot % SLOTS_PER_BEAT === 0) this.#click(position.slot === 0);
    if (notes) {
      const note = notesAt(song, position.measure, track).find((n) => n.slot === position.slot);
      if (note && !note.tie) this.#pluck(song, note, seconds);
    }
    this.#events.push({ at: this.#time, run: () => this.on.slot(position) });
    this.#time += seconds;
    this.#next = nextSlot(song, position, loop);
    if (!this.#next) this.#events.push({ at: this.#time, run: () => { this.pause(); this.on.end(); } });
  }

  #click(accent) {
    tone(this.#ctx, this.#out, {
      type: "square", hz: accent ? 1500 : 1000, at: this.#time, seconds: 0.05, level: 0.2, cutoff: 6000,
    });
  }

  #pluck(song, note, slot) {
    for (const { string, fret } of note.frets) {
      const dead = fret === "x";
      const midi = song.openStrings[song.openStrings.length - string] + (dead ? 0 : Number(fret));
      tone(this.#ctx, this.#out, {
        type: "sawtooth",
        hz: 440 * 2 ** ((midi - 69) / 12),
        at: this.#time,
        seconds: dead ? DEAD_S : note.mute ? MUTE_S : Math.max(MUTE_S, note.ring * slot),
        level: 0.25 / Math.sqrt(note.frets.length),
        cutoff: dead || note.mute ? 700 : 1600,
      });
    }
  }

  /* Runs the events that are already heard; outputLatency covers headphones and speakers. */
  #show() {
    if (!this.playing) return;
    const heard = this.#ctx.currentTime - (this.#ctx.outputLatency || 0);
    while (this.#events.length && this.#events[0].at <= heard) this.#events.shift().run();
  }
}
