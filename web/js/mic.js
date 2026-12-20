const BEEP_HZ = 880;
const BEEP_S = 0.09;

export async function openMic(onChunk) {
  if (!navigator.mediaDevices?.getUserMedia) throw new Error("The microphone isn't available on this connection");
  const stream = await navigator.mediaDevices.getUserMedia({
    audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true, autoGainControl: true },
  });
  const context = new AudioContext();
  await context.audioWorklet.addModule(new URL("./mic-worklet.js", import.meta.url));
  const source = context.createMediaStreamSource(stream);
  const pcm = new AudioWorkletNode(context, "pcm16");
  const silent = context.createGain();
  silent.gain.value = 0;
  pcm.port.onmessage = (e) => onChunk(e.data);
  source.connect(pcm).connect(silent).connect(context.destination);
  return {
    beep() {
      const tone = context.createOscillator();
      const level = context.createGain();
      tone.frequency.value = BEEP_HZ;
      level.gain.setValueAtTime(0.2, context.currentTime);
      level.gain.exponentialRampToValueAtTime(0.001, context.currentTime + BEEP_S);
      tone.connect(level).connect(context.destination);
      tone.start();
      tone.stop(context.currentTime + BEEP_S);
    },
    close() {
      pcm.port.onmessage = null;
      source.disconnect();
      stream.getTracks().forEach((track) => track.stop());
      context.close();
    },
  };
}
