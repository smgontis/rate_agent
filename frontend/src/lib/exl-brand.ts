/**
 * EXL Brand Design System constants
 * Source: EXL Brand Guidelines v.01 (September 2023)
 *
 * Legend:
 *   BRAND  — directly from EXL Brand Guidelines
 *   DERIVED — mathematically calculated from brand values
 *   SYSTEM — design-system extension (spacing, radii, breakpoints)
 */

// ─── Colors ───────────────────────────────────────────────────────────────────

/** BRAND · Pantone 172 C · Primary CTA, buttons, active states, icon default */
export const EXL_ORANGE        = "#FB4E0B";
/** DERIVED · Hover state for EXL Orange */
export const EXL_ORANGE_HOVER  = "#E04409";
/** DERIVED · Press/active state for EXL Orange */
export const EXL_ORANGE_PRESS  = "#C73A07";

/** BRAND · Pantone 3025 C · Primary text, headings, dark surfaces, navigation */
export const EXL_MIDNIGHT      = "#005071";
/** DERIVED · Midnight Blue 70% tint */
export const EXL_MIDNIGHT_70   = "#4D8BA5";
/** DERIVED · Midnight Blue 40% tint */
export const EXL_MIDNIGHT_40   = "#99B8C9";

/** BRAND · Pantone 433 C · Secondary text, supporting elements */
export const EXL_SLATE         = "#2E3643";
/** DERIVED · Slate Gray 70% tint */
export const EXL_SLATE_70      = "#636B76";
/** DERIVED · Slate Gray 40% tint · Placeholder, disabled states */
export const EXL_SLATE_40      = "#A9AEB5";

/** BRAND · Pantone 628 C · Tinted section backgrounds */
export const EXL_LIGHT_BLUE    = "#DCF3FA";
/** DERIVED · Light Blue 50% · Lightest surface tint */
export const EXL_LIGHT_BLUE_50 = "#EDF9FC";

/** BRAND · Pure White · Page background, card surfaces */
export const EXL_WHITE         = "#FFFFFF";
/** BRAND · Black · Sparingly — bold labels only, never headings */
export const EXL_BLACK         = "#000000";

/** SYSTEM · Border color for surfaces */
export const EXL_BORDER        = "#E5E7EB";

// Orange scale (brand-N Tailwind aliases)
export const EXL_ORANGE_SCALE = {
  50:  "#FFF2EE",
  100: "#FFE0D5",
  200: "#FFBDAA",
  300: "#FF9980",
  400: "#FF7A5C",
  500: "#FB4E0B",  // = EXL_ORANGE
  600: "#FB4E0B",  // semantic alias — primary CTA token
  700: "#E04409",  // = EXL_ORANGE_HOVER
  900: "#7A1E00",
} as const;

// Semantic color roles
export const EXL_COLORS = {
  /** Page & card surface */
  surface:       EXL_WHITE,
  /** Tinted surface (alternating sections) */
  surfaceSunken: EXL_LIGHT_BLUE_50,
  /** Card border */
  border:        EXL_BORDER,
  /** Primary heading + body text */
  ink:           EXL_MIDNIGHT,
  /** Muted / secondary text */
  inkMuted:      EXL_SLATE_70,
  /** Placeholder / disabled text */
  inkFaint:      EXL_SLATE_40,
  /** Success green */
  success:       "#16a34a",
  /** Warning amber */
  warning:       "#d97706",
  /** Danger red */
  danger:        "#dc2626",
} as const;

// ─── Typography ───────────────────────────────────────────────────────────────

/** BRAND · Primary typeface — available via Google Fonts */
export const EXL_FONT_FAMILY    = "'Yantramanav', 'Calibri', 'Helvetica Neue', Arial, sans-serif";
/** SYSTEM · Monospace font for code/numeric data */
export const EXL_FONT_MONO      = "'JetBrains Mono', ui-monospace, monospace";

/** BRAND · Global letter-spacing for all Yantramanav text */
export const EXL_LETTER_SPACING = "-0.01em";

/** Font weights */
export const EXL_WEIGHT = {
  thin:    100,
  light:   300,
  regular: 400,
  medium:  500,
  bold:    700,
} as const;

/** BRAND · Type scale (CSS px values) */
export const EXL_TYPE_SCALE = {
  displayHero:    { size: "72px",  weight: EXL_WEIGHT.light,   lineHeight: 1.05 },
  displayLarge:   { size: "58px",  weight: EXL_WEIGHT.light,   lineHeight: 1.10 },
  displayMedium:  { size: "52px",  weight: EXL_WEIGHT.light,   lineHeight: 1.12 },
  sectionHeading: { size: "36px",  weight: EXL_WEIGHT.light,   lineHeight: 1.15 },
  subHeadLarge:   { size: "32px",  weight: EXL_WEIGHT.light,   lineHeight: 1.20 },
  subHead:        { size: "28px",  weight: EXL_WEIGHT.light,   lineHeight: 1.20 },
  bodyHead:       { size: "20px",  weight: EXL_WEIGHT.regular, lineHeight: 1.40 },
  bodyLarge:      { size: "18px",  weight: EXL_WEIGHT.light,   lineHeight: 1.50 },
  body:           { size: "16px",  weight: EXL_WEIGHT.light,   lineHeight: 1.50 },
  bodyEmphasis:   { size: "16px",  weight: EXL_WEIGHT.bold,    lineHeight: 1.50 },
  button:         { size: "16px",  weight: EXL_WEIGHT.bold,    lineHeight: 1.20 },
  label:          { size: "14px",  weight: EXL_WEIGHT.medium,  lineHeight: 1.30 },
  nav:            { size: "14px",  weight: EXL_WEIGHT.medium,  lineHeight: 1.20 },
  caption:        { size: "12px",  weight: EXL_WEIGHT.bold,    lineHeight: 1.40 },
  eyebrow:        { size: "11px",  weight: EXL_WEIGHT.bold,    lineHeight: 1.20 },
  footerMin:      { size: "23px",  weight: EXL_WEIGHT.regular, lineHeight: 1.40 },
} as const;

/** Responsive hero headline clamp: 40px → 80px */
export const EXL_HERO_HEADLINE_CLAMP = "clamp(40px, 6vw, 80px)";

// ─── Spacing ──────────────────────────────────────────────────────────────────

/** SYSTEM · 8px base unit scale */
export const EXL_SPACING = {
  xs:  "4px",
  sm:  "8px",
  md:  "16px",
  lg:  "24px",
  xl:  "32px",
  "2xl": "48px",
  "3xl": "64px",
  "4xl": "80px",
} as const;

// ─── Border Radius ────────────────────────────────────────────────────────────

/** SYSTEM · Radius scale */
export const EXL_RADIUS = {
  /** Buttons, inputs */
  standard:    "4px",
  /** Cards, containers */
  comfortable: "8px",
} as const;

// ─── Elevation / Shadows ──────────────────────────────────────────────────────

/** SYSTEM · Card hover shadow */
export const EXL_SHADOW_CARD_HOVER = "0 4px 16px rgba(46, 54, 67, 0.12)";
/** SYSTEM · Focus ring — Midnight Blue */
export const EXL_FOCUS_RING = `2px solid ${EXL_MIDNIGHT}`;

// ─── Components ───────────────────────────────────────────────────────────────

export const EXL_BUTTON = {
  primary: {
    background:  EXL_ORANGE,
    hover:       EXL_ORANGE_HOVER,
    press:       EXL_ORANGE_PRESS,
    text:        EXL_WHITE,
    padding:     "12px 32px",
    radius:      EXL_RADIUS.standard,
    fontSize:    "16px",
    fontWeight:  EXL_WEIGHT.bold,
    letterSpacing: EXL_LETTER_SPACING,
  },
  secondary: {
    background:  "transparent",
    hover:       EXL_MIDNIGHT,
    text:        EXL_MIDNIGHT,
    hoverText:   EXL_WHITE,
    border:      `2px solid ${EXL_MIDNIGHT}`,
    padding:     "10px 30px",
    radius:      EXL_RADIUS.standard,
    fontSize:    "16px",
    fontWeight:  EXL_WEIGHT.medium,
    letterSpacing: EXL_LETTER_SPACING,
  },
  ghost: {
    background:  "transparent",
    text:        EXL_ORANGE,
    padding:     "8px 16px",
    radius:      EXL_RADIUS.standard,
    fontSize:    "16px",
    fontWeight:  EXL_WEIGHT.medium,
    letterSpacing: EXL_LETTER_SPACING,
  },
} as const;

export const EXL_NAV = {
  background: EXL_MIDNIGHT,
  height:     "64px",
  padding:    "0 64px",
  linkColor:  EXL_WHITE,
  linkHover:  EXL_ORANGE,
  linkActive: EXL_ORANGE,
  linkSize:   "14px",
  linkWeight: EXL_WEIGHT.medium,
} as const;

export const EXL_CARD = {
  background:     EXL_WHITE,
  border:         `1px solid ${EXL_BORDER}`,
  radius:         EXL_RADIUS.comfortable,
  padding:        EXL_SPACING.lg,
  shadowHover:    EXL_SHADOW_CARD_HOVER,
  titleColor:     EXL_MIDNIGHT,
  titleSize:      "24px",
  titleWeight:    EXL_WEIGHT.light,
  bodyColor:      EXL_SLATE,
  bodySize:       "16px",
} as const;

export const EXL_INPUT = {
  background:     EXL_WHITE,
  border:         "1px solid #B0B7C3",
  radius:         EXL_RADIUS.standard,
  padding:        "12px 16px",
  fontSize:       "16px",
  fontWeight:     EXL_WEIGHT.regular,
  color:          EXL_SLATE,
  placeholder:    EXL_SLATE_40,
  focusBorder:    EXL_MIDNIGHT,
  focusRing:      `2px solid rgba(0, 80, 113, 0.25)`,
  labelColor:     EXL_MIDNIGHT,
  labelSize:      "14px",
  labelWeight:    EXL_WEIGHT.medium,
  errorColor:     "#DA1E28",
  successColor:   "#2E7D32",
  disabledBg:     "#F5F5F5",
} as const;

// ─── Layout ───────────────────────────────────────────────────────────────────

export const EXL_LAYOUT = {
  maxWidth:   "1152px",
  heroPaddingV: EXL_SPACING["4xl"],
  heroPaddingH: EXL_SPACING["3xl"],
  sectionPaddingV: EXL_SPACING["2xl"],
  contentPaddingH: EXL_SPACING["3xl"],
  textColumnMax: "720px",
} as const;

/** SYSTEM · Responsive breakpoints */
export const EXL_BREAKPOINTS = {
  mobile:       "640px",
  tablet:       "1024px",
  desktop:      "1280px",
} as const;

// ─── Section backgrounds ──────────────────────────────────────────────────────

export const EXL_SECTION = {
  white:  EXL_WHITE,
  tint:   EXL_LIGHT_BLUE_50,
  tintMd: EXL_LIGHT_BLUE,
  dark:   EXL_MIDNIGHT,
} as const;

// ─── Hero ─────────────────────────────────────────────────────────────────────

export const EXL_HERO = {
  darkBg:          EXL_MIDNIGHT,
  headlineColor:   EXL_WHITE,
  headlineClamp:   EXL_HERO_HEADLINE_CLAMP,
  headlineWeight:  EXL_WEIGHT.light,
  headlineLH:      1.1,
  subheadColor:    EXL_LIGHT_BLUE,
  subheadClamp:    "clamp(18px, 2vw, 22px)",
  subheadWeight:   EXL_WEIGHT.light,
  headlineMaxWidth: EXL_LAYOUT.textColumnMax,
} as const;
