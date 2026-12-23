/* Plays the range of one of two tracks and switches between them (F0008).
   It knows nothing about files or the page: listen.js gives it decoded audio. */
import { carryOver, keepPlace } from "./range.js";

const FADE_S = 0.015; // avoids a click when a sound is cut

export class RangePlayer {
  /** `onChange` runs when playback starts, stops or reaches the end. */
  constructor(onChange) {
    this.onChange = onChange;
    this.tracks = { mine: null, ref: null };
    this.side = "mine";
    this.loop = true;
    this.context = null; // created on the first play: browsers ask for a gesture
    this.voice = null; // what is sounding: { source, volume, startedAt }
    this.waiting = false; // it was playing and the active side has no audio yet
    this.offset = 0; // seconds from the start of the range, when `voice` started or stopped
  }

  /** True also while it waits for the audio of the active side. */
  get playing() { return this.voice !== null || this.waiting; }
  get track() { return this.tracks[this.side]; }

  /** Seconds from the start of the range of the active side. */
  get position() {
    if (!this.track) return this.offset;
    const { length } = this.track.range;
    if (!this.voice) return Math.min(this.offset, length);
    const at = this.offset + Math.max(0, this.context.currentTime - this.voice.startedAt);
    return this.loop ? at % length : Math.min(at, length);
  }

  /** `track` is { buffer, range: { start, end, length }, gain }, or null if it cannot sound yet.
      If the active side was playing, it continues with the new track as soon as there is one. */
  setTrack(side, track) {
    const before = this.tracks[side];
    if (side !== this.side) {
      this.tracks[side] = track;
      return;
    }
    const at = this.position;
    const wasPlaying = this.playing;
    this.#silence();
    this.tracks[side] = track;
    if (!track) this.offset = at;
    else if (before?.buffer === track.buffer) this.offset = keepPlace(at, before.range, track.range);
    else this.offset = carryOver(at, track.range.length);
    if (wasPlaying) this.#sound();
  }

  setGain(side, gain) {
    const track = this.tracks[side];
    if (!track || track.gain === gain) return;
    track.gain = gain;
    if (this.voice && side === this.side) {
      const now = this.context.currentTime;
      this.voice.volume.gain.cancelScheduledValues(now); // the fade-in may not have finished
      this.voice.volume.gain.setTargetAtTime(gain, now, FADE_S);
    }
  }

  setLoop(loop) {
    const at = this.position;
    this.loop = loop;
    this.#moveTo(at);
  }

  /** Change sides at the same distance from the start of the range. */
  switchTo(side) {
    if (side === this.side) return;
    const at = this.position;
    const wasPlaying = this.playing;
    this.#silence();
    this.side = side;
    this.offset = this.track ? carryOver(at, this.track.range.length) : at;
    if (wasPlaying) this.#sound();
    this.onChange();
  }

  seek(offset) {
    if (this.track) this.#moveTo(offset);
  }

  play() {
    if (!this.track || this.playing) return;
    if (this.offset >= this.track.range.length) this.offset = 0;
    this.context ??= new AudioContext();
    this.context.resume();
    this.#sound();
    this.onChange();
  }

  pause() {
    if (!this.playing) return;
    this.offset = this.position;
    this.#silence();
    this.onChange();
  }

  /** Stop and go back to the start of the range. */
  stop() {
    this.pause();
    this.offset = 0;
  }

  #moveTo(offset) {
    const wasPlaying = this.playing;
    this.#silence();
    this.offset = offset;
    if (wasPlaying) this.#sound();
  }

  #sound() {
    this.waiting = !this.track;
    if (this.waiting) return;
    const { buffer, range, gain } = this.track;
    const now = this.context.currentTime;
    const source = this.context.createBufferSource();
    const volume = this.context.createGain();
    source.buffer = buffer;
    source.connect(volume).connect(this.context.destination);
    volume.gain.setValueAtTime(0, now);
    volume.gain.linearRampToValueAtTime(gain, now + FADE_S);
    if (this.loop) {
      source.loop = true;
      source.loopStart = range.start;
      source.loopEnd = range.end;
      source.start(now, range.start + this.offset);
    } else {
      source.start(now, range.start + this.offset, range.length - this.offset);
    }
    const voice = { source, volume, startedAt: now };
    source.onended = () => {
      if (this.voice !== voice) return; // it was replaced, it did not reach the end
      this.voice = null;
      this.offset = 0;
      this.onChange();
    };
    this.voice = voice;
  }

  #silence() {
    this.waiting = false;
    if (!this.voice) return;
    const { source, volume } = this.voice;
    const now = this.context.currentTime;
    this.voice = null;
    volume.gain.cancelScheduledValues(now);
    volume.gain.setTargetAtTime(0, now, FADE_S / 3);
    source.stop(now + FADE_S);
  }
}
