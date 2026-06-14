/// <reference types="vite/client" />
// Declares Vite's module types for side-effect/asset imports (CSS, SVG, etc.),
// which TS otherwise can't resolve — `"types": ["chrome"]` in tsconfig.json scopes
// ambient types to chrome only, so this reference re-adds vite's.
