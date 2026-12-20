// Choosing the audio input (an audio interface), pure. See docs/frontend.md §listen.

/** getUserMedia constraints; processing off, deviceId only when non-empty (L22). */
export function inputConstraints(deviceId) {
  throw new Error("not implemented: L22");
}

/** [{value, label}] for kind "audioinput"; empty label -> "Input N" counting inputs from 1 (L22). */
export function inputOptions(devices) {
  throw new Error("not implemented: L22");
}

/** savedId when an option has that value, else "" (L22). */
export function chooseDevice(options, savedId) {
  throw new Error("not implemented: L22");
}

/** Text for a getUserMedia error, by error.name (L23). */
export function errorMessage(error) {
  throw new Error("not implemented: L23");
}
