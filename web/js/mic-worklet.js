const RATE = 16000;
const SEND_EVERY = RATE / 10;

class Pcm16 extends AudioWorkletProcessor {
  constructor() {
    super();
    this.step = sampleRate / RATE;
    this.phase = 0;
    this.sum = 0;
    this.count = 0;
    this.out = new Int16Array(SEND_EVERY);
    this.filled = 0;
  }

  process([input]) {
    const samples = input[0];
    if (!samples) return true;
    for (const sample of samples) {
      this.sum += sample;
      this.count += 1;
      this.phase += 1;
      if (this.phase < this.step) continue;
      this.phase -= this.step;
      const value = Math.max(-1, Math.min(1, this.sum / this.count));
      this.out[this.filled++] = value * 0x7fff;
      this.sum = 0;
      this.count = 0;
      if (this.filled === SEND_EVERY) {
        this.port.postMessage(this.out.buffer, [this.out.buffer]);
        this.out = new Int16Array(SEND_EVERY);
        this.filled = 0;
      }
    }
    return true;
  }
}

registerProcessor("pcm16", Pcm16);
