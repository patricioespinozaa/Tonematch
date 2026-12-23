/* Runs in the audio thread (F0006): hands over the input channel with the guitar, in blocks.
   The average of the channels would add the noise of the empty ones and hide clipping. */
const BLOCK = 4096;
const SILENCE = 1e-6 * BLOCK; // energy of a block at -60 dB
const CHOOSE_S = 3; // of sound, to decide which channel has the guitar
const GIVE_UP_S = 10; // without sound in it, the cable may be in another channel

class Capture extends AudioWorkletProcessor {
  constructor() {
    super();
    this.blocks = []; // one per channel
    this.used = 0;
    this.current = 0;
    this.choose();
    this.port.onmessage = () => this.choose(); // the user starts again
  }

  choose() {
    this.energy = []; // of each channel, while it chooses
    this.heard = 0; // seconds of sound since it started to choose
    this.silent = 0; // seconds of silence in the chosen channel
  }

  pickChannel() {
    const block = this.blocks.map((b) => b.reduce((sum, v) => sum + v * v, 0));
    const seconds = BLOCK / sampleRate;
    if (this.heard < CHOOSE_S) {
      if (Math.max(...block) < SILENCE) return;
      this.heard += seconds;
      block.forEach((e, c) => { this.energy[c] = (this.energy[c] ?? 0) + e; });
      this.current = this.energy.indexOf(Math.max(...this.energy));
      return;
    }
    // Once chosen it stays: in a pause, a microphone on another channel would be louder.
    this.silent = block[this.current] < SILENCE ? this.silent + seconds : 0;
    if (this.silent > GIVE_UP_S) this.choose();
  }

  process([channels]) {
    if (!channels.length) return true; // the input is not connected yet
    channels.forEach((samples, c) => {
      this.blocks[c] ??= new Float32Array(BLOCK);
      this.blocks[c].set(samples, this.used);
    });
    this.used += channels[0].length;
    if (this.used >= BLOCK) {
      this.pickChannel();
      this.port.postMessage(this.blocks[this.current].slice());
      this.used = 0;
    }
    return true;
  }
}

registerProcessor("capture", Capture);
