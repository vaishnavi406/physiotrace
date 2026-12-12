// TrustPose settings in one place. The research picked these (see PROGRESS.md).

// A frame-joint is trusted when the detector's bad-frame score is below this.
// Same value as "threshold" in detector.json; a test checks they match.
export const DETECTOR_THRESHOLD = 0.2668973591814431;

// A rep joint is Trusted when at least this share of its frames are trusted.
export const TRUSTED_SHARE = 0.5;

// Consent-based clip upload from the original PhysioTrace. Off: video stays on the device.
export const CLIP_UPLOAD = false;
