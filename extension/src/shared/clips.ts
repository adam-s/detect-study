// Bundled "recordings" — stand-ins for the clips a tech would capture for each car.
// They ship inside the extension (extension/clips/, copied to dist/clips/ at build) and are
// played + "attached" (uploaded to /sound/upload) from the side panel, exactly as if the user
// had recorded and uploaded them. Keyed by ro_number, which the panel already scrapes.
//
// `file` is a packaged path → resolve at runtime with chrome.runtime.getURL(file).

export type ClipMeta = {
  file: string;   // path under the bundled clips/ dir
  label: string;  // shown in the panel's player row
  fault: string;  // what it should diagnose as — handy for demo narration
};

export const CLIPS: Record<string, ClipMeta[]> = {
  'RO-1001': [{ file: 'clips/civic_brakes.wav',  label: 'Brake grind (idle)',        fault: 'brakes' }],
  'RO-1002': [{ file: 'clips/f150_belt.wav',     label: 'Belt squeal (cold start)',  fault: 'belt' }],
  'RO-1003': [{ file: 'clips/camry_knock.wav',   label: 'Knock under accel',         fault: 'low_oil' }],
  'RO-1004': [{ file: 'clips/outback_whine.wav', label: 'Steering whine (turning)',  fault: 'power_steering' }],
  'RO-1005': [{ file: 'clips/jetta_tick.wav',    label: 'Idle tick',                 fault: 'low_oil' }],
};

// Convenience: the clips for an RO (empty list if none mapped).
export const clipsFor = (roNumber: string): ClipMeta[] => CLIPS[roNumber] ?? [];
