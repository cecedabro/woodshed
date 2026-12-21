// Choosing the audio input (an audio interface), pure. See docs/frontend.md §listen.

/** getUserMedia constraints; processing off, deviceId only when non-empty (L22). */
export function inputConstraints(deviceId) {
  if (deviceId === "" || deviceId == null) {
    return { audio: { echoCancellation: false, noiseSuppression: false, autoGainControl: false } };
  }
  return {
    audio: {
      echoCancellation: false,
      noiseSuppression: false,
      autoGainControl: false,
      deviceId: { exact: deviceId }
    }
  };
}

/** [{value, label}] for kind "audioinput"; empty label -> "Input N" counting inputs from 1 (L22). */
export function inputOptions(devices) {
  const audioInputs = devices.filter(d => d.kind === "audioinput");
  return audioInputs.map((d, i) => ({
    value: d.deviceId,
    label: d.label || `Input ${i + 1}`
  }));
}

/** savedId when an option has that value, else "" (L22). */
export function chooseDevice(options, savedId) {
  return options.some(o => o.value === savedId) ? savedId : "";
}

/** Text for a getUserMedia error, by error.name (L23). */
export function errorMessage(error) {
  if (!error) {
    return "Could not start the input.";
  }
  if (error.name === "NotAllowedError" || error.name === "SecurityError") {
    return "No access to the input. Check the browser's microphone permission.";
  }
  if (error.name === "NotFoundError" || error.name === "OverconstrainedError") {
    return "That input is not available.";
  }
  return "Could not start the input.";
}
