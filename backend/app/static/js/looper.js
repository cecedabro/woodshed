// A–B loop state, pure. See docs/frontend.md §ear.
export const MIN_LOOP = 0.5;

/** Returns {a, b, setA, setB, clear, active, wrap} (L16). Rules: docs/frontend.md §ear. */
export function createLooper() {
  let a = null;
  let b = null;

  return {
    get a() { return a; },
    get b() { return b; },

    setA(t) {
      a = t;
      // b earlier than a + 0.5 is cleared
      if (b !== null && b < a + MIN_LOOP) {
        b = null;
      }
    },

    setB(t) {
      // returns false (and changes nothing) when a is null or t < a + 0.5
      if (a === null || t < a + MIN_LOOP) {
        return false;
      }
      b = t;
      return true;
    },

    clear() {
      a = null;
      b = null;
    },

    active() {
      return a !== null && b !== null;
    },

    wrap(currentTime) {
      // the time to seek to (= a) when active and currentTime >= b, else null
      if (a !== null && b !== null && currentTime >= b) {
        return a;
      }
      return null;
    },
  };
}
