import { describe, it } from "node:test";
import assert from "node:assert/strict";
import { inputConstraints, inputOptions, chooseDevice, errorMessage } from "../../app/static/js/audio-input.js";

describe("inputConstraints", () => {
  it('empty string returns {audio: {echoCancellation:false, noiseSuppression:false, autoGainControl:false}} without deviceId key', () => {
    const result = inputConstraints("");
    assert.deepStrictEqual(result, {
      audio: { echoCancellation: false, noiseSuppression: false, autoGainControl: false }
    });
    assert.strictEqual("deviceId" in result.audio, false);
  });

  it("undefined behaves like empty string", () => {
    const result = inputConstraints(undefined);
    assert.deepStrictEqual(result, {
      audio: { echoCancellation: false, noiseSuppression: false, autoGainControl: false }
    });
    assert.strictEqual("deviceId" in result.audio, false);
  });

  it('non-empty string adds {exact: deviceId}', () => {
    const result = inputConstraints("abc");
    assert.deepStrictEqual(result.audio.deviceId, { exact: "abc" });
  });
});

describe("inputOptions", () => {
  it("filters only audioinput devices and maps them", () => {
    const devices = [
      { kind: "audioinput", deviceId: "d1", label: "Scarlett 2i2" },
      { kind: "videoinput", deviceId: "v", label: "Cam" },
      { kind: "audiooutput", deviceId: "o", label: "Spk" },
      { kind: "audioinput", deviceId: "d2", label: "" }
    ];
    const result = inputOptions(devices);
    assert.deepStrictEqual(result, [
      { value: "d1", label: "Scarlett 2i2" },
      { value: "d2", label: "Input 2" }
    ]);
  });

  it("returns empty array for empty input", () => {
    assert.deepStrictEqual(inputOptions([]), []);
  });
});

describe("chooseDevice", () => {
  it("returns savedId when it matches an option", () => {
    const options = [{ value: "d1" }, { value: "d2" }];
    assert.strictEqual(chooseDevice(options, "d2"), "d2");
  });

  it('returns "" when savedId is not in options', () => {
    const options = [{ value: "d1" }, { value: "d2" }];
    assert.strictEqual(chooseDevice(options, "gone"), "");
  });

  it('returns "" when savedId is empty', () => {
    const options = [{ value: "d1" }, { value: "d2" }];
    assert.strictEqual(chooseDevice(options, ""), "");
  });
});

describe("errorMessage", () => {
  it("NotAllowedError returns permission text", () => {
    assert.strictEqual(errorMessage({ name: "NotAllowedError" }), "No access to the input. Check the browser's microphone permission.");
  });

  it("SecurityError returns permission text", () => {
    assert.strictEqual(errorMessage({ name: "SecurityError" }), "No access to the input. Check the browser's microphone permission.");
  });

  it("NotFoundError returns unavailable text", () => {
    assert.strictEqual(errorMessage({ name: "NotFoundError" }), "That input is not available.");
  });

  it("OverconstrainedError returns unavailable text", () => {
    assert.strictEqual(errorMessage({ name: "OverconstrainedError" }), "That input is not available.");
  });

  it("null returns default text", () => {
    assert.strictEqual(errorMessage(null), "Could not start the input.");
  });

  it("unknown error name returns default text", () => {
    assert.strictEqual(errorMessage({ name: "SomeUnknownError" }), "Could not start the input.");
  });

  it("empty object returns default text", () => {
    assert.strictEqual(errorMessage({}), "Could not start the input.");
  });
});
