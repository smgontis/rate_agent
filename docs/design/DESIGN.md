# Design System: EXL

> **Specification source legend**
> - 🔵 **Brand-sourced** — directly from EXL Brand Guidelines v.01 (September 2023)
> - 🟡 **Derived** — mathematically calculated from brand-sourced values (tints, CSS unit conversions)
> - 🟢 **Design system extension** — author-added to fill implementation gaps not covered by brand guidelines (spacing scale, border-radius, hover states, breakpoints, shadows, component CSS, max-width)
>
> Values marked 🟢 carry implementation-level authority, not brand authority. When EXL brand team reviews assets, only 🔵 values are auditable against the official guidelines.

## 1. Visual Theme & Atmosphere

EXL's website is the visual expression of a data analytics and digital operations company that positions itself as a forward-driving partner — not a cold technology vendor, but an enthusiastic collaborator that makes sense of complexity. The design system is built on a striking duality: clean white canvases with generous airiness, punctuated by a bold, unmistakable orange (`#FB4E0B`) that functions as both brand anchor and call-to-action accelerant. This isn't the playful orange of consumer tech; it's a confident, high-saturation vermillion-orange (Pantone 172 C) that reads as energetic, progressive, and decisive — the visual equivalent of EXL's brand trajectory: "Brave moves to create meaningful value."

The Yantramanav font family is the defining typographic element. A free Google Font with geometric precision and approachable warmth, Yantramanav at Light weight (300) creates the signature EXL headline treatment — oversized, sentence-case, flush-left headlines with -0.01em tracking that feel bold through scale rather than weight. This is the typographic expression of EXL's visual philosophy: "Bold, simple and to-the-point." At display sizes (52px-72px), Yantramanav Light creates statements that breathe — airy letterforms at heroic scale, making the message itself the visual hero rather than relying on decorative chrome.

What truly distinguishes EXL's visual system is its proprietary graphic symbols — the Forward Progress Arrow and Growth Triangle — both extracted from the negative space of the EXL logo itself. These aren't generic geometric decorations; they're brand DNA made visual. The Forward Progress Arrow (right-pointing chevron) and Growth Triangle (upward-pointing triangle) serve as compositional devices, image masks, and structural elements across all touchpoints. When combined with photography at varying transparency levels (25-50% background, 100% within the symbol), they create a distinctive layered imagery system that is immediately recognizable as EXL.

> **Shape note:** The Forward Progress Arrow is an open chevron shape (not a filled triangle) derived from the negative space of the EXL logo. The Growth Triangle is the only filled triangle in the system. These two symbols are not interchangeable.

**Key Characteristics:**
- Yantramanav Light (300) as the signature headline weight — bold through scale, not through weight
- Global -0.01em letter tracking across all typographic levels — tight, engineered, purposeful
- EXL Orange (`#FB4E0B`) as the singular hero accent — every CTA, every emphasis, every brand moment
- EXL Midnight Blue (`#005071`) for structural text — headings and body that feel corporate yet warm
- Sentence case universally — no Title Case, no ALL CAPS, ever
- Forward Progress Arrow (right-pointing chevron) and Growth Triangle (upward-pointing triangle) as proprietary compositional devices
- Motion-blur photography at Level 1, people-and-moments photography at Level 2
- White and EXL Light Blue (`#DCF3FA`) alternating backgrounds — dimension through tint, not shadow
- Outline-style iconography primarily in orange — never filled, never skewed
- Calibri as the system font fallback for MS Office applications (PPT, Word, Excel, Outlook)

## 2. Color Palette & Roles

### Primary
- **EXL Orange** (`#FB4E0B`): Pantone PMS 172 C *(verify against brand guidelines PDF pp.38–39 before print production)*. THE hero brand color. CTAs, buttons, active states, headline accents, emphasis, icon default color. A high-saturation vermillion-orange (R251 G78 B11) that anchors the entire system. Use thoughtfully — this color creates emphasis.
- **EXL Midnight Blue** (`#005071`): Pantone PMS 3025 C. Primary text color for headings, subheadings, body copy, and structural elements. A deep corporate teal-blue (R0 G80 B113) that adds warmth and authority without the coldness of pure black.
- **EXL Slate Gray** (`#2E3643`): Pantone PMS 433 C. Dark neutral for secondary text, supporting elements, and dark UI surfaces. A blue-tinted near-black (R46 G54 B67) that provides depth.
- **Pure White** (`#FFFFFF`): Page background, card surfaces, footer background, button text on dark. The dominant canvas color.

### Secondary
- **EXL Light Blue** (`#DCF3FA`): Pantone equivalent TBD — confirm with EXL brand team before print production. Subtle background tint for alternating sections, card surfaces, and dimensional separation. A very light cyan (R220 G243 B250) — the "airiness" color.

### Tints (Secondary Variants) 🟡
> **Note:** These hex values are implementation design choices. Standard tint formula (blend toward white: `result = base + (255 − base) × tint%`) yields different values — e.g., Slate Gray 70% formula = `#C0C3C6`, Midnight Blue 70% formula = `#B2CBD5`. The values below were chosen for visual intent. Confirm with design lead before production use.

- **Slate Gray 70%** (`#636B76`): Secondary body text, muted descriptions.
- **Slate Gray 40%** (`#A9AEB5`): Placeholder text, disabled states, borders.
- **Midnight Blue 70%** (`#4D8BA5`): Supporting headlines, link hover states.
- **Midnight Blue 40%** (`#99B8C9`): Subtle accents, light borders on dark backgrounds.
- **Light Blue 50%** (`#EDF9FC`): Lightest surface tint — alternating section backgrounds.

### Neutrals
- **Black** (`#000000`): Sparingly used — bold labels, certain caption text. Not used for headings.
- **White** (`#FFFFFF`): Primary canvas, footer, card surfaces.

### Semantic Usage

| Role | Token | Hex | Usage |
|------|-------|-----|-------|
| Primary CTA | `--exl-orange` | `#FB4E0B` | Buttons, links, active states, emphasis |
| Primary heading | `--exl-midnight-blue` | `#005071` | H1-H3, body copy on light backgrounds |
| Secondary text | `--exl-slate-gray` | `#2E3643` | Supporting text, descriptions, meta |
| Surface tint | `--exl-light-blue` | `#DCF3FA` | Alternating section backgrounds |
| Surface subtle | `--exl-light-blue-50` | `#EDF9FC` | Lightest background differentiation |
| Dark surface | `--exl-midnight-blue` | `#005071` | Hero sections, navigation header |
| Muted text | `--exl-slate-gray-70` | `#636B76` | Helper text, secondary descriptions |
| Disabled | `--exl-slate-gray-40` | `#A9AEB5` | Disabled states, placeholder text |
| Accent headline | `--exl-orange` | `#FB4E0B` | Display headlines in orange for impact |

### Color Hierarchy Rules
- **EXL Orange is the hero.** It creates emphasis and highlights important information. Use it for CTAs, accent headlines, and brand moments — but not as a background fill for large areas.
- **Midnight Blue carries the structure.** All primary text, headings, and body copy default to Midnight Blue — never pure black.
- **Secondary colors are supporting cast.** Slate Gray, Midnight Blue tints, and Light Blue add dimension without competing with Orange.
- **Light Blue at 50% tint** is the go-to alternating section background for web.
- **Darker secondary colors (Slate Gray, Midnight Blue) should NOT be used as full-page backgrounds** on web — only for navigation headers, hero sections, and contained dark panels.

## 3. Typography Rules

### Font Family
- **Primary**: `Yantramanav`, with fallbacks: `'Helvetica Neue', Arial, sans-serif`
- **System fallback (MS Office)**: `Calibri` — Light, Regular, Bold for PPT, Word, Excel, Outlook
- **Source**: Free via [Google Fonts](https://fonts.google.com/specimen/Yantramanav)

### Hierarchy

| Role | Font | Size | Weight | Line Height | Letter Spacing | Notes |
|------|------|------|--------|-------------|----------------|-------|
| Display Hero | Yantramanav | 72px | 300 (Light) | 1.05 (tight) | -0.01em | Maximum impact — brand guidelines title size |
| Display Large | Yantramanav | 58px | 300 (Light) | 1.10 (tight) | -0.01em | Section divider titles, chapter headings |
| Display Medium | Yantramanav | 52px | 300 (Light) | 1.12 (tight) | -0.01em | Voice principle headlines |
| Section Heading | Yantramanav | 36px | 300 (Light) | 1.15 | -0.01em | Page section titles |
| Sub-heading Large | Yantramanav | 32px | 300 (Light) | 1.20 | -0.01em | Feature headings, voice principle names |
| Sub-heading | Yantramanav | 28px | 300 (Light) | 1.20 | -0.01em | Card headings, sub-sections |
| Body Head | Yantramanav | 20px | 400 (Regular) | 1.40 | -0.01em | Section introductions, emphasized body |
| Body Large | Yantramanav | 18px | 300 (Light) | 1.50 | -0.01em | Feature descriptions, intro paragraphs |
| Body | Yantramanav | 16px | 300 (Light) | 1.50 | -0.01em | Standard reading text |
| Body Emphasis | Yantramanav | 16px | 700 (Bold) | 1.50 | -0.01em | Inline emphasis within body copy |
| Button / CTA | Yantramanav | 16px | 700 (Bold) | 1.20 | -0.01em | Button text, call-to-action labels |
| Label | Yantramanav | 14px | 500 (Medium) | 1.30 | normal | Form labels, section labels, eyebrows |
| Caption | Yantramanav | 12px | 700 (Bold) | 1.40 | -0.01em | Image captions, metadata, annotations |
| Navigation | Yantramanav | 14px | 500 (Medium) | 1.20 | normal | Nav links, menu items — use flexbox align-items:center for vertical alignment |
| Eyebrow | Yantramanav | 11px | 700 (Bold) | 1.20 | normal | Category labels, small identifiers — requires 4.5:1 contrast (does NOT qualify for large-text 3:1 exception); use only on white or Light Blue backgrounds |
| Footer | Yantramanav | 23px+ | 400 (Regular) | 1.40 | normal | Footer text — minimum 23px (17pt) regular, 17px (13pt) bold |

### Web-Specific Type Scale

> **Unit note:** The brand guidelines express web sizes in `pt`. For CSS: `80pt ≈ 107px`. The responsive hero uses `clamp(40px, 6vw, 80px)` where **80px is the intentional web-adapted cap** (not 80pt/107px) — consistent with the Section 8 cascade (80px → 58px → 40px). The `80pt` in the table below is the brand reference value; treat 80px as the CSS implementation target.

| Context | Heading | Subhead | CTA | Body Min | Body Bold Min |
|---------|---------|---------|-----|----------|--------------|
| Main pages 🔵 | 80pt / **80px CSS** | 22pt Yantramanav Light | 16pt Yantramanav Bold | 17pt / 23px | 13pt / 17px |
| 2048px canvas 🔵 | 93pt / 86pt line-height | 57pt / 59pt line-height | — | 23pt / 30pt line-height | 27pt / 28pt line-height |
| OOH / Large format 🔵 | 215/226pt | 116/119pt | — | — | — |

### Principles
- **Light weight as signature**: Weight 300 (Light) is the defining EXL typographic choice. Headlines at 52-72px in Light weight create bold impact through scale — the type is so large it doesn't need heaviness to command attention. This mirrors EXL's brand philosophy: bold but balanced.
- **-0.01em tracking everywhere**: Global letter-spacing of -0.01em across all typographic levels is the unifying thread. This creates tight, engineered headline blocks that feel purposeful and precise.
- **Sentence case is law**: Every headline, subhead, button label, and caption uses sentence case (capitalize first word + proper nouns only). No Title Case. No ALL CAPS. This was an organizational shift documented in the brand guidelines — older materials may violate this rule.
- **Five-weight system**: Thin (100) for decorative numerals, Light (300) for headlines and body, Regular (400) for structural body text, Medium (500) for labels and navigation, Bold (700) for emphasis and CTAs.
- **Flush left alignment**: All text is left-aligned. No centered headlines, no justified body copy.
- **Airiness over density**: Typography should breathe — generous whitespace between text blocks, photography, graphics, and logo. Boldness through scale, balanced by surrounding space.

## 4. Component Stylings

### Buttons

**Primary CTA (Orange)**
- Background: `#FB4E0B` (EXL Orange)
- Text: `#FFFFFF` (White)
- Padding: 12px 32px
- Border: none
- Border-radius: 4px
- Font: 16px Yantramanav Bold (700), -0.01em tracking
- Hover: `#E04409` (darkened orange)
- Active: `#C73A07` (deeper press state)
- Focus: `2px solid #005071` outline, 2px offset
- Use: Primary actions — "Contact us", "Learn more", "Get started"

**Secondary (Outlined Midnight Blue)**
- Background: transparent
- Text: `#005071` (Midnight Blue)
- Padding: 10px 30px
- Border: 2px solid `#005071`
- Border-radius: 4px
- Font: 16px Yantramanav Medium (500)
- Hover: `#005071` background, `#FFFFFF` text
- Use: Secondary actions alongside primary CTA

**Ghost (Text Link Style)**
- Background: transparent
- Text: `#FB4E0B` (EXL Orange)
- Padding: 8px 16px
- Border: none
- Font: 16px Yantramanav Medium (500)
- Hover: underline decoration
- Use: Tertiary actions, inline CTAs

### Cards & Containers
- Background: `#FFFFFF` (White)
- Border: `1px solid #E5E7EB` (light gray)
- Border-radius: 8px
- Padding: 24px
- Shadow (hover): `0 4px 16px rgba(46, 54, 67, 0.12)` — Slate Gray-tinted shadow
- Card title: 24px Yantramanav Light (300), `#005071`
- Card body: 16px Yantramanav Light (300), `#2E3643`
- No shadow at rest — depth through border and background contrast
- **Empty state**: minimum height 120px, centered helper text at 14px Yantramanav Regular `#A9AEB5` (e.g., "No data available"), border style unchanged
- **Interaction**: full card is not a link by default — only explicit CTAs within are interactive; if card is fully clickable, add `cursor: pointer` and focus ring `2px solid #005071`

### Navigation
- Background: `#005071` (Midnight Blue) — dark masthead
- Logo: White EXL logotype, left-aligned, minimum 44px wide
- Links: 16px Yantramanav Regular (400), `#FFFFFF` text
- Link hover: `#FB4E0B` (Orange) text color transition
- Active link: `#FB4E0B` with Medium weight (500)
- CTA: Orange button right-aligned
- Menu icon: White hamburger on mobile
- Height: ~64px with 16px 32px padding
- **Mobile expanded state**: full-screen overlay `#005071` background; links stack vertically at 18px Yantramanav Regular, 48px min height each; close icon (✕) top-right; scroll-lock on body while open; tap outside or ✕ to dismiss

### Hero Section
> **Brand note:** Per brand guidelines, primary backgrounds should be white or EXL Light Blue. The Midnight Blue hero below is an approved dark variant — not the default. Default hero: white (`#FFFFFF`) or Light Blue (`#DCF3FA`) background with EXL Orange (`#FB4E0B`) as the accent color.

**Dark hero variant** (Midnight Blue):
- Background: `#005071` (Midnight Blue) — immersive dark surface
- Headline: `clamp(40px, 6vw, 80px)` Yantramanav Light (300), `#FFFFFF`, -0.01em tracking, line-height 1.1
- Subhead: `clamp(18px, 2vw, 22px)` Yantramanav Light (300), `#DCF3FA` (Light Blue)
- CTA: Orange primary button, margin-top 32px
- Max headline width: 720px
- Image treatment: Motion-blur photography with Forward Progress Arrow overlay at 25-50% transparency
- Padding: 80px 64px

### Inputs & Forms
- Background: `#FFFFFF`
- Border: `1px solid #B0B7C3`
- Border-radius: 4px
- Padding: 12px 16px
- Font: 16px Yantramanav Regular (400), `#2E3643`
- Focus: `1px solid #005071` border + `2px solid #005071` outline, 1px offset
- Label: 14px Yantramanav Medium (500), `#005071`, margin-bottom 4px
- Placeholder: `#A9AEB5` (Slate Gray 40%)
- **Error state** *(triggered on submit)*: `1px solid #DA1E28` border + error message 14px `#DA1E28` below field
- **Success/valid state**: `1px solid #2E7D32` border + checkmark icon `#2E7D32` at right edge
- **Disabled state**: background `#F5F5F5`, border `1px solid #E5E7EB`, text `#A9AEB5`, `cursor: not-allowed`
- **Read-only state**: background `#FAFAFA`, border `1px solid #E5E7EB`, text `#2E3643`, no focus ring

### Footer
- Background: `#FFFFFF` (White) — per brand guidelines
- Text: `#000000` (Black), Yantramanav Regular (400)
- Minimum font size: 23px (17pt) regular, 17px (13pt) bold
- Border-top: `1px solid #E5E7EB`
- Padding: 48px 64px
- Logo: EXL Orange logotype

### Section Alternating
- **White section**: `#FFFFFF` background, standard content
- **Tinted section**: `#EDF9FC` (Light Blue 50%) or `#DCF3FA` (Light Blue) background
- **Dark section**: `#005071` (Midnight Blue) background, white text — used sparingly for hero and emphasis
- **Orange accent section**: `#FB4E0B` background — used for primary impact moments only. ⚠️ White on orange = 3.21:1 contrast (passes 3:1 large text, fails 4.5:1 body text). Restrict to large text only (≥24px normal weight or ≥18.67px bold). For smaller body text use `#2E3643` (Slate Gray, ~4.7:1 on orange).

## 5. Layout Principles

### Spacing System
- Base unit: 8px
- Scale: 4px, 8px, 16px, 24px, 32px, 48px, 64px, 80px
- Component internal padding: 16px-24px
- Section vertical spacing: 48px-80px
- Hero padding: 80px vertical, 64px horizontal

```css
--spacing-xs:   4px;
--spacing-sm:   8px;
--spacing-md:   16px;
--spacing-lg:   24px;
--spacing-xl:   32px;
--spacing-2xl:  48px;
--spacing-3xl:  64px;
--spacing-4xl:  80px;
```

### Grid & Container
- Max content width: 1152px 🟢 (implementation choice — brand guidelines do not specify a web max-width)
- Content padding: 64px horizontal on desktop
- Hero and feature sections: single-column centered or asymmetric with image
- Feature grids: 2-3 columns for cards/tiles
- Text columns: max ~720px for optimal line length
- Full-width dark sections (Midnight Blue) for brand immersion moments

### Whitespace Philosophy
- **Airiness is the identity.** EXL explicitly calls out that typography, graphics, and logo should be surrounded by generous whitespace. Boldness is achieved through scale + space, not density.
- **Background-color zoning**: White → Light Blue 50% → White alternation creates visual rhythm and section separation without relying on borders or heavy shadows.
- **Message as hero**: The headline itself is the visual anchor. Photography and graphic symbols support the message — they don't compete with it. When designing a hero, the text column should sit in a "calm area" of the imagery.
- **Consistent gutters**: Maintain equal distances between headlines, body copy, graphic elements, and buttons within each section. Cross-section consistency is enforced across all touchpoints.

### Border Radius Scale
- Micro (0px): None used — EXL doesn't go sharp-rectangular like IBM
- Standard (4px): Buttons, inputs — the primary interactive radius
- Comfortable (8px): Cards, containers — the dominant surface radius
- EXL does not use pill shapes (9999px) or large rounding (16px+) on standard components

## 6. Depth & Elevation

| Level | Treatment | Use |
|-------|-----------|-----|
| Flat (Level 0) | No shadow, `#FFFFFF` background | Default page surface |
| Tinted (Level 1) | No shadow, `#DCF3FA` or `#EDF9FC` background | Alternating sections, card fills |
| Card (Level 2) | `1px solid #E5E7EB` border, no shadow | Standard cards at rest |
| Card Hover (Level 3) | `0 4px 16px rgba(46, 54, 67, 0.12)` | Hovered cards, interactive panels |
| Dark Surface | `#005071` background, no shadow | Hero, navigation, immersive sections |
| Focus Ring | `2px solid #005071` outline | Keyboard focus on interactive elements |

**Shadow Philosophy**: EXL's approach to depth is closer to IBM's restrained flatness than Stripe's atmospheric shadows. Depth is primarily communicated through background-color layering — white surfaces, Light Blue tinted surfaces, and Midnight Blue dark surfaces create a three-tier hierarchy without relying on box-shadows. Shadows appear only on interactive hover states, using Slate Gray-tinted values (`rgba(46, 54, 67, 0.12)`) that echo the brand's secondary color. This restraint means that when an element does cast a shadow (on hover or focus), it carries meaningful signal: this element is interactive. The Forward Progress Arrow and Growth Triangle graphic symbols add visual depth through their layered transparency technique — background imagery at 25-50% with the symbol at 100% — creating depth through photography rather than CSS.

## 7. Do's and Don'ts

### Do
- Use EXL Orange (`#FB4E0B`) as the singular hero accent color — every CTA, every emphasis
- Use Yantramanav Light (300) for all headlines and body text — lightness at scale is the brand voice
- Apply -0.01em letter tracking globally on all Yantramanav text
- Use sentence case everywhere — first word + proper nouns only, never Title Case or ALL CAPS
- Use Midnight Blue (`#005071`) for primary text instead of black — the warmth matters
- Alternate white and Light Blue (`#DCF3FA` / `#EDF9FC`) backgrounds for section rhythm
- Use Forward Progress Arrow and Growth Triangle from the logo's negative space as design elements
- Use motion-blur photography for Level 1 hero applications with graphic symbol overlays
- Use warm, full-color, diverse, modern photography showing real people in collaborative settings
- Maintain generous whitespace around typography and graphic elements — let the message breathe
- Meet WCAG AA contrast (4.5:1 regular text, 3:1 large text) on all color combinations
- Use Calibri for MS Office applications (PPT, Word, Excel, Outlook) as the system font fallback
- Use descriptive link text — never "Learn More" or "Click Here"
- Ensure all text is resizable to 200% without assistive technology
- Provide `alt` text on all informational images; use `alt=""` on decorative images

### Don't
- Don't use ALL CAPS or Title Case for headlines — sentence case is the brand standard
- Don't use black & white photography — all imagery must be warm, full-color
- Don't use digitally manipulated, abstract, fantasy, or futuristic imagery — EXL is grounded in real results
- Don't use images that look contrived, cliched, cartoonish, or overly computerized
- Don't stretch, rotate, distort, or recolor the EXL logo
- Don't place the black logo on an orange background
- Don't lock the logo with text or create sub-brand logos
- Don't use darker secondary colors (Slate Gray, Midnight Blue) as full-page web backgrounds
- Don't use B&W imagery on any web pages
- Don't create custom graphic symbols — only Forward Progress Arrow and Growth Triangle
- Don't use more than three Forward Progress Arrows or more than one Growth Triangle per composition
- Don't use the Growth Triangle as a forward progress icon (they serve different symbolic roles)
- Don't reverse graphic symbol direction (no backward arrows, no downward triangles)
- Don't skew, fill, or incorporate EXL graphic symbols into the iconography system
- Don't use fonts other than Yantramanav (or Calibri for MS Office)
- Don't rely solely on color to convey information — provide supplementary visual cues
- Don't use generic link phrases like "Learn More" or "Click More"

## 8. Responsive Behavior

### Breakpoints

| Name | Width | Key Changes |
|------|-------|-------------|
| Mobile | <640px | Single column, stacked cards, hamburger nav, reduced heading sizes |
| Tablet | 640-1024px | 2-column grids, moderate padding, condensed hero |
| Desktop | 1024-1280px | Full navigation, 2-3 column feature grids, full hero treatment |
| Large Desktop | >1280px | Centered content with generous margins, max-width 1152px |

### Touch Targets
- Button padding: 12px 32px vertical/horizontal for comfortable tap targets
- Navigation links: minimum 48px touch target height
- Input height: minimum 44px
- Logo minimum size: 44px wide on all screen sizes

### Collapsing Strategy
- Hero headline: 80px → 58px → 40px across breakpoints, weight 300 maintained
- Navigation: full horizontal links → hamburger with slide-out panel
- Feature cards: 3-column → 2-column → single column stacked
- Photography: Level 1 motion imagery with graphic symbols simplifies; symbols may be omitted on mobile
- Forward Progress Arrow overlays: maintain proportional scaling, crop dynamically for smaller viewports
- Section padding: 80px → 48px → 24px vertical
- Footer: multi-column → stacked single column
- Typography scale compresses proportionally while maintaining sentence case and -0.01em tracking

### Image Behavior
- Forward Progress Arrow and Growth Triangle scale proportionally — never stretch to different proportions
- Motion-blur hero images: maintain warm color treatment at all sizes
- People-and-moments photography: crop purposefully for mobile — macro or micro view, central or off-centered
- Graphic symbol overlays simplify on mobile but maintain discernible shape
- All images maintain `max-width: 100%` with responsive aspect ratios

## 9. Agent Prompt Guide

### Quick Color Reference
- Primary CTA: EXL Orange (`#FB4E0B`)
- CTA Hover: Dark Orange (`#E04409`)
- Background: Pure White (`#FFFFFF`)
- Heading text: Midnight Blue (`#005071`)
- Body text: Slate Gray (`#2E3643`) or Midnight Blue (`#005071`)
- Muted text: Slate Gray 70% (`#636B76`)
- Disabled: Slate Gray 40% (`#A9AEB5`)
- Border: Light Gray (`#E5E7EB`)
- Link: EXL Orange (`#FB4E0B`) or Midnight Blue (`#005071`)
- Section tint: Light Blue (`#DCF3FA`) or Light Blue 50% (`#EDF9FC`)
- Dark section: Midnight Blue (`#005071`)
- Accent headline: EXL Orange (`#FB4E0B`)

### Example Component Prompts
- "Create a hero section with Midnight Blue (`#005071`) background. Headline at 80px Yantramanav Light (300), letter-spacing -0.01em, color `#FFFFFF`, line-height 1.1, sentence case, max-width 720px. Subhead at 22px Yantramanav Light, color `#DCF3FA`. Orange CTA button (`#FB4E0B` background, white text, 4px radius, 12px 32px padding, Yantramanav Bold 700). Apply padding 80px 64px."
- "Design a card: white background, 1px solid `#E5E7EB` border, 8px radius, 24px padding. Hover shadow: `0 4px 16px rgba(46,54,67,0.12)`. Title at 24px Yantramanav Light (300), color `#005071`, letter-spacing -0.01em. Body at 16px Yantramanav Light (300), color `#2E3643`, line-height 1.6."
- "Build a navigation header: `#005071` background, 16px 32px padding. White EXL logo left-aligned (min 44px). Links at 16px Yantramanav Regular (400), white text. Hover: `#FB4E0B` color. Orange CTA button right-aligned."
- "Create an alternating-section layout: first section white (`#FFFFFF`), second section Light Blue 50% (`#EDF9FC`), third white. All sections use Yantramanav Light for headlines in `#005071`, body in `#2E3643`. Section padding 48px 64px. Orange accent buttons throughout."
- "Design a form: white background inputs with 1px solid `#B0B7C3` border, 4px radius, 12px 16px padding, Yantramanav Regular 16px in `#2E3643`. Focus state: 1px solid `#005071` border + 2px outline. Labels at 14px Yantramanav Medium (500) in `#005071`. Orange primary submit button."

### Iteration Guide
1. Always use `font-family: 'Yantramanav', sans-serif` with Google Fonts import — it's free and required
2. Weight 300 (Light) is the default for headlines AND body — use 700 (Bold) only for CTAs and emphasis
3. Letter-spacing: -0.01em globally on all Yantramanav text is non-negotiable
4. Sentence case on ALL text — no exceptions for headlines, buttons, or navigation
5. Heading color is `#005071` (Midnight Blue), body is `#2E3643` (Slate Gray), muted is `#636B76`
6. CTA buttons always use `#FB4E0B` orange with white text and 4px radius
7. Alternate section backgrounds between `#FFFFFF` and `#EDF9FC` for visual rhythm
8. Photography must be warm, full-color, diverse — no B&W, no abstract/AI-generated imagery
9. Forward Progress Arrow (→) and Growth Triangle (↑) are the only allowed graphic symbols
10. Footer always on white background with minimum 23px (17pt) body text

---

*Based on EXL Brand Guidelines v.01 (September 2023) — EXLService Holdings, Inc. Source PDF: 84 pages covering brand strategy, verbal identity, visual identity, web guidelines, and accessibility standards.*
