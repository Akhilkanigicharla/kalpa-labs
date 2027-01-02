// Microphone side of the practice call: collects 20 ms of sound at a time and hands it to the page.
class MicSender extends AudioWorkletProcessor {
  constructor() {
    super();
    this.buf = new Float32Array(320); // 20 ms at 16 kHz
    this.n = 0;
  }

  process(inputs) {
    const ch = inputs[0] && inputs[0][0];
    if (!ch) return true;
    for (let i = 0; i < ch.length; i++) {
      this.buf[this.n++] = ch[i];
      if (this.n === this.buf.length) {
        const pcm = new Int16Array(this.n);
        let peak = 0;
        for (let j = 0; j < this.n; j++) {
          const s = Math.max(-1, Math.min(1, this.buf[j]));
          pcm[j] = s < 0 ? s * 0x8000 : s * 0x7fff;
          if (Math.abs(s) > peak) peak = Math.abs(s);
        }
        this.port.postMessage({ pcm: pcm.buffer, peak }, [pcm.buffer]);
        this.n = 0;
      }
    }
    return true;
  }
}
registerProcessor('mic-sender', MicSender);
