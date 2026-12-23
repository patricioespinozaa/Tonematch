/* Runs in the audio thread (F0006): hands over the input in blocks, with the channels
   interleaved. The server finds out which channel has the guitar. */
const FRAMES = 4096;
const MAX_CHANNELS = 8; // the limit of web/live.py

class Capture extends AudioWorkletProcessor {
  constructor() {
    super();
    this.reset(1);
  }

  reset(channels) {
    this.channels = channels;
    this.block = new Float32Array(FRAMES * channels);
    this.used = 0; // frames
  }

  process([input]) {
    if (!input.length) return true; // the input is not connected yet
    const channels = Math.min(input.length, MAX_CHANNELS);
    if (channels !== this.channels) this.reset(channels);
    for (let i = 0; i < input[0].length; i++) {
      for (let c = 0; c < channels; c++) this.block[this.used * channels + c] = input[c][i];
      this.used++;
      if (this.used === FRAMES) {
        this.port.postMessage({ samples: this.block, channels });
        this.reset(channels);
      }
    }
    return true;
  }
}

registerProcessor("capture", Capture);
