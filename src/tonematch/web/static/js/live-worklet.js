/* Runs in the audio thread (F0006): hands over the input channel with the guitar, in blocks.
   The average of the channels would add the noise of the empty ones and hide clipping. */
const BLOCK = 4096;
const MEMORY = 0.95; // of the energy of the previous blocks: about 2 s
const MARGIN = 2; // another channel has to be clearly louder to change

class Capture extends AudioWorkletProcessor {
  constructor() {
    super();
    this.blocks = []; // one per channel
    this.energy = []; // of each channel, in the last blocks
    this.used = 0;
    this.current = 0;
  }

  process([channels]) {
    if (!channels.length) return true; // the input is not connected yet
    channels.forEach((samples, c) => {
      this.blocks[c] ??= new Float32Array(BLOCK);
      this.blocks[c].set(samples, this.used);
      this.energy[c] = samples.reduce((sum, v) => sum + v * v, this.energy[c] ?? 0);
    });
    this.used += channels[0].length;
    if (this.used >= BLOCK) {
      const loudest = this.energy.indexOf(Math.max(...this.energy));
      if (this.energy[loudest] > MARGIN * this.energy[this.current]) this.current = loudest;
      this.port.postMessage(this.blocks[this.current].slice());
      this.energy = this.energy.map((e) => e * MEMORY);
      this.used = 0;
    }
    return true;
  }
}

registerProcessor("capture", Capture);
