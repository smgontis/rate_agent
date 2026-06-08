# How to Use EXL DESIGN.md with Claude Code & Compound Engineering

This guide covers two methods for applying the EXL brand design system to any project using AI coding agents.

---

## Setup (Do This Once Per Project)

### Step 1: Copy DESIGN.md into your project root

```
your-project/
├── DESIGN.md          ← copy from Desktop/DESIGN/DESIGN.md
├── CLAUDE.md          ← project instructions (already exists or create it)
├── frontend/
└── backend/
```

### Step 2: Tell CLAUDE.md about DESIGN.md

Open your project's `CLAUDE.md` and add this block:

```markdown
## Design System

All UI work must follow DESIGN.md in the project root.

Key rules:
- Primary accent: EXL Orange (#FB4E0B) — all CTAs, buttons, active states
- Heading text: EXL Midnight Blue (#005071)
- Body text: EXL Slate Gray (#2E3643)
- Font: Yantramanav (Google Fonts, weight 300 for headlines/body, 700 for buttons)
- Letter-spacing: -10pt globally on all Yantramanav text
- Sentence case everywhere — no Title Case, no ALL CAPS
- Background: White (#FFFFFF) alternating with Light Blue (#EDF9FC)
- Button radius: 4px. Card radius: 8px.
- Never use B&W photography. Never use dark secondary colors as page backgrounds.
```

This ensures **every future Claude Code session** in this project automatically enforces the brand — without you needing to remind it.

---

## Method 1: Claude Code CLI (Direct)

Use this when you want to build or modify UI directly in conversation.

### Basic pattern

```
Read DESIGN.md then [build/fix/update] [what you want].
```

### Examples — copy and paste these

**Build a new page:**
```
Read DESIGN.md then build a dashboard page. Use EXL Orange for all
CTAs, Yantramanav Light (300) for headings at 80px, Midnight Blue
(#005071) for heading text, and alternating White/#EDF9FC section
backgrounds.
```

**Build a component:**
```
Read DESIGN.md then create a React Button component with three
variants: primary (orange fill), secondary (midnight blue outline),
and ghost (orange text). Use the exact values from the Component
Stylings section.
```

**Restyle existing UI to EXL brand:**
```
Read DESIGN.md then update the existing UI to match the EXL brand.
Replace all fonts with Yantramanav, replace all primary colors with
EXL Orange (#FB4E0B), and update headings to Midnight Blue (#005071).
Follow the Do's and Don'ts section.
```

**Fix a specific component:**
```
Read DESIGN.md then restyle the navigation header to match the EXL
brand: Midnight Blue (#005071) background, white logo, white nav
links that turn orange on hover, orange CTA button right-aligned.
```

**Generate CSS design tokens:**
```
Read DESIGN.md then generate a CSS custom properties file (tokens.css)
with all colors, font weights, spacing values, and border radius
values from the design system.
```

**Review for brand compliance:**
```
Read DESIGN.md then review the current frontend code. List every
place where colors, fonts, or spacing deviate from the EXL brand
spec. Group findings by severity: critical (wrong brand color used),
medium (wrong font weight), minor (spacing inconsistency).
```

### Pro tip — paste Section 9 for speed

When you need a fast answer without DESIGN.md reading overhead, paste
the Agent Prompt Guide directly from DESIGN.md Section 9:

```
Use these exact EXL brand tokens:
- CTA: #FB4E0B | CTA hover: #E04409
- Heading: #005071 | Body: #2E3643 | Muted: #636B76
- Background: #FFFFFF | Tint: #EDF9FC | Dark: #005071
- Font: Yantramanav (Google Fonts) | Headline weight: 300 | Button weight: 700
- Letter-spacing: -10pt on all text | Sentence case everywhere
- Button: 4px radius, 12px 32px padding | Card: 8px radius

Now build: [what you want]
```

---

## Method 2: Compound Engineering Frontend Skill

Use this for serious UI work — the skill runs a full design workflow:
detect → plan → build → verify visually.

### Invoke the skill

```
/compound-engineering:ce-frontend-design [your request]
```

### How it works with DESIGN.md

The skill's **Layer 0 context detection** automatically reads DESIGN.md
and classifies your project as an **Existing System** (4+ design signals
detected). This means it defers to your EXL tokens instead of inventing
new design choices.

What it detects from DESIGN.md:
- Color tokens → EXL Orange, Midnight Blue, Slate Gray
- Typography → Yantramanav family, weights, tracking
- Component patterns → Button variants, card specs, nav specs
- Layout rules → Spacing scale, max-width, grid system
- Do's and Don'ts → Hard constraints enforced automatically

### Examples — copy and paste these

**New feature page:**
```
/compound-engineering:ce-frontend-design
Build a rate analytics dashboard page for our insurance pricing tool.
DESIGN.md is in the project root — use it as the design authority.
The page needs: a hero section with KPI cards, a data table with
filters, and a sidebar with navigation.
```

**Landing / marketing page:**
```
/compound-engineering:ce-frontend-design
Create a landing page for EXL's AI-powered rate extraction feature.
Follow DESIGN.md strictly. Use the Module A (Landing Pages) pattern:
hero with motion imagery placeholder, feature section, proof section,
CTA section. All colors, fonts, and spacing from DESIGN.md.
```

**Component library:**
```
/compound-engineering:ce-frontend-design
Generate a complete UI component library based on DESIGN.md.
Include: Button (3 variants), Card, NavigationHeader, HeroSection,
FormInput, FormLabel, SectionDivider, Footer. Export as individual
React components with TypeScript props.
```

**Reskin existing UI:**
```
/compound-engineering:ce-frontend-design
Audit the existing frontend at ./frontend/src and reskin it to
match DESIGN.md. This is an existing codebase — follow Module C
(Components & Features). Match existing component structure but
replace all design values with EXL brand tokens.
```

**Iterative refinement (after first build):**
```
/compound-engineering:ce-design-iterator
Run 3 iterations on the dashboard page to improve brand alignment
with DESIGN.md. Screenshot → analyze → fix each time. Focus on:
typography hierarchy, orange accent usage, and whitespace airiness.
```

### What the skill produces

After running `/compound-engineering:ce-frontend-design`, you get:

1. **Visual thesis** — one-sentence mood/material description
2. **Content plan** — what goes on the page and in what order
3. **Interaction plan** — 2-3 motion ideas
4. **Implemented code** — HTML/CSS/React following DESIGN.md
5. **Screenshot verification** — visual check against your brand

---

## Method 3: Combined Workflow (Recommended for New Features)

Use brainstorm → plan → frontend-design → iterate for the best results.

```
Step 1 — Brainstorm
/compound-engineering:ce-brainstorm
We need a session management page for our rate analytics tool.
Constraint: must follow EXL brand (DESIGN.md in project root).
Users need to: create sessions, upload rate cards, view results.

Step 2 — Plan
/compound-engineering:ce-plan
Implement the session management page from our brainstorm.
All UI must follow DESIGN.md. Use React + our existing stack.

Step 3 — Build
/compound-engineering:ce-frontend-design
Execute the plan. Read DESIGN.md first. Build the session page.

Step 4 — Refine
/compound-engineering:ce-design-iterator
Run 2 iterations to tighten brand alignment with DESIGN.md.
```

---

## Quick Reference Card

| What you want | Command |
|---|---|
| Build a new page | `/ce-frontend-design Build [page]. Read DESIGN.md first.` |
| Restyle existing UI | `Read DESIGN.md then update [component] to EXL brand.` |
| Generate CSS tokens | `Read DESIGN.md then generate tokens.css` |
| Brand compliance audit | `Read DESIGN.md then audit frontend for brand deviations.` |
| Iterate on design | `/ce-design-iterator Run 3 iterations against DESIGN.md.` |
| Big new feature | Brainstorm → Plan → Frontend-design → Iterate |
| Fast one-off component | Paste Section 9 tokens directly in prompt |

---

## Common Mistakes to Avoid

**Mistake 1: Not copying DESIGN.md into the project root**
The skill reads from the project root. If DESIGN.md is only in your
Desktop/DESIGN folder, the agent won't find it automatically.

**Mistake 2: Asking to "use EXL colors" without DESIGN.md**
Without the file, the agent guesses. With it, the agent has exact
hex codes, font weights, and component specs.

**Mistake 3: Not adding DESIGN.md reference to CLAUDE.md**
Without this, every new session starts from scratch. With it, EXL
brand is enforced automatically from the first message.

**Mistake 4: Running ce-frontend-design without context**
Always tell the skill what kind of page you're building (landing,
dashboard, component) and mention DESIGN.md explicitly on first use
in a new project. After that, CLAUDE.md handles it.

**Mistake 5: Using the skill for tiny one-off changes**
For small fixes (change button color, fix font weight), just talk
to Claude Code directly — the full skill workflow is overkill.
Use the Section 9 quick-reference tokens instead.

---

*EXL DESIGN.md — Brand Guidelines v.01 (September 2023)*
*Guide created: April 2026*
