/* Runs in the audio thread (F0006): mixes the input to mono and hands it over in blocks. */
const BLOCK = 4096;

class Capture extends AudioWorkletProcessor {
  constructor() {
    super();
    this.block = new Float32Array(BLOCK);
    this.used = 0;
  }

  process([channels]) {
    if (!channels.length) return true; // the input is not connected yet
    for (let i = 0; i < channels[0].length; i++) {
      let sum = 0;
      for (const c of channels) sum += c[i];
      this.block[this.used++] = sum / channels.length;
      if (this.used === BLOCK) {
        this.port.postMessage(this.block.slice());
        this.used = 0;
      }
    }
    return true;
  }
}

registerProcessor("capture", Capture);
