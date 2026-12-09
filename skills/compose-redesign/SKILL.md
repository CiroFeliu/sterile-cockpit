---
name: compose-redesign
description: Audits and upgrades an existing Compose Multiplatform (or Android Compose) UI to premium quality without breaking functionality. Scans the theme and screens, lists generic/default-Material patterns and missing states, then applies targeted, reviewable fixes inside the existing stack. Use when asked to improve, polish, modernise or redesign an existing Compose app or web (Wasm/JS) portfolio.
---

# Compose Redesign

Adapted from tasteskill (Leonxlnx/taste-skill, MIT License, a copy is in `third-party/taste-skill-LICENSE` of this skill's repository; `redesign-existing-projects`) for Kotlin / Compose Multiplatform. Companion of `compose-design-taste`, which holds the full design rules (dials, motion, pre-flight). This skill is the audit-and-fix workflow.

## Ground rules

- The repo's `AGENTS.md` / `CLAUDE.md` wins. Read it first. If it uses OpenSpec or a similar process, propose the redesign as a scoped change before editing.
- No code comments. No hardcoded colors in composables. Shared UI in `commonMain`.
- Work with the existing stack. No new dependency without checking `libs.versions.toml` and that it ships artifacts for every declared target (wasmJs included).
- Small, reviewable steps. Run the app and the tests after each step.
- Assume the user knows Compose. Explain only web-specific consequences.

## Workflow

1. **Scan** - read the theme (`Color.kt`, `Typography.kt`, `Shape.kt`, spacing/tokens object, the `MaterialTheme` wrapper), the shell/navigation, each section composable, `composeResources`, the web entry (`index.html`, loading screen) and the tests that assert on UI structure.
2. **Diagnose** - run the audit below. Produce a concise list grouped by category, each item with file:line and the concrete fix. Note the current dial reading (variance/motion/density).
3. **Agree scope** - preserve vs overhaul. Ask once if unclear.
4. **Fix** - apply in the priority order at the end. Do not rewrite from scratch.
5. **Verify** - web target in light and dark, widths 360/768/1280/1920dp, at least one other target, tests green. Then run the `compose-design-taste` pre-flight.

## Design audit

### Theme and typography
- Default/stock fonts (Roboto, Inter, `Typography()` defaults) -> bundled family with character (`Geist`, `Satoshi`, `Space Grotesk`, `Manrope`) + a mono for code/data.
- Missing `fontFamily` on some styles so they fall back to default.
- Headlines lack presence: raise display sizes, negative tracking (`-0.02em` to `-0.04em`), line height 1.0-1.1x.
- Body too wide: `widthIn(max = ~640.dp)`, line height 1.5-1.6x.
- Only 400/700 used: introduce 500/600.
- Numbers not tabular in data contexts: `fontFeatureSettings = "tnum"`.
- Orphans in headings: `LineBreak.Heading` (verify on Wasm).
- ALL CAPS subheaders everywhere -> sentence case.
- On web: font flash or invisible text on first frame -> preload fonts, keep the HTML loader until ready.
- Too many weights/families bundled -> trim, the Wasm download pays for each.

### Color and surfaces
- M3 baseline purple or a seed-generated scheme left untuned.
- Literal `Color(0xFF...)`, `Color.Black`, `Color.White`, `Color.Gray` inside composables -> scheme roles or extended theme tokens.
- Pure black/white surfaces -> off-black / off-white.
- More than one accent, oversaturated accent, warm and cool grays mixed.
- Shadows in pure black -> tinted `ambientColor`/`spotColor`, or remove and use tonal surfaces.
- `Card` with default tonal elevation around every block -> spacing, one divider, or a `surfaceContainer*` shift.
- One section in an inverted theme mid-page.
- Flat, empty sections with nothing visual -> real imagery, subtle tinted surface, or a grain overlay on a fixed layer (never inside the scrolled content).
- Dark scheme as an afterthought (contrast or hierarchy breaks in dark).

### Layout
- Everything centered and symmetric -> offsets, unequal weights, left-aligned headings.
- Three equal cards in a `Row` -> zigzag, asymmetric grid, `LazyRow` with snapping, bento.
- Fixed dp heights for full-screen sections -> derive from `BoxWithConstraints.maxHeight` with a minimum.
- No max-width container -> centered `widthIn(max = 1200-1440.dp)`.
- Manual width math -> `weight`, `FlowRow`, grids.
- No compact (< 600dp) fallback for multi-column layouts.
- Same radius on everything, or radii mixed without a rule -> one system in `Shapes`, inner < outer.
- Identical top/bottom padding everywhere -> optical adjustment, bottom usually slightly larger.
- Cramped spacing -> double it for portfolio/landing surfaces. Spacing comes from the spacing token object, not literals.
- Misaligned CTAs and titles across side-by-side cards -> align shared baselines, pin buttons to the bottom.
- Icons next to text optically off-center -> 1-2dp nudges.

### Interactivity and states (Compose web does not do these for you)
- No hover feedback and arrow cursor on clickables -> `collectIsHoveredAsState()` + `pointerHoverIcon(PointerIcon.Hand)`.
- No pressed feedback -> scale 0.98 in `graphicsLayer`.
- No visible focus for keyboard navigation; broken Tab order.
- Instant state changes -> 200-300ms springs or ease-out tweens.
- Lone spinners -> skeletons shaped like the content.
- Missing empty/error states, `"Oops!"` copy.
- Links that do nothing or are not obviously links; external links not marked as external.
- No current-section indication in navigation.
- Section jumps that teleport -> `animateScrollToItem` / `animateScrollTo`.
- Copyable info (email) not in a `SelectionContainer`.
- Animating `padding`/`size` per frame, scroll offset copied into state every frame -> read in `graphicsLayer`/`offset {}` lambdas or `derivedStateOf`.
- No reduced-motion support -> expect/actual + `CompositionLocal`.

### Content
- Generic names, fake round numbers, filler verbs (elevate, seamless, unleash, next-gen), Lorem Ipsum, Title Case Everywhere, exclamation marks.
- Skill-level progress bars ("Kotlin 90%") on a developer portfolio -> remove; show real projects, years, or grouped chips.
- Em-dashes or en-dashes in visible string resources (any locale) -> period, comma, colon, parentheses or spaced hyphen.
- Copy that wraps CTAs or overflows in longer locales.
- Strings inconsistent across locales (one translation outdated).

### Components
- Stock `TopAppBar` + `Scaffold` + FAB on a portfolio.
- Always filled + outlined button pairs -> add text-link/tertiary styles.
- Pill "New" badges, avatar circles everywhere, sun/moon toggle as the only theme control.
- Accordions for everything, modals/dialogs for simple actions.
- Footer link farm.

### Iconography and assets
- `Icons.Default.*` everywhere / `material-icons-extended` dependency -> one imported icon family as vector drawables.
- Hand-written `ImageVector` paths -> real SVGs converted.
- Mixed stroke weights or mixed filled/outlined styles.
- Composable fake screenshots (Box rectangles in a phone frame) -> real screenshots or recordings.
- Images without reserved size (layout jumps when they load on web), oversized images, missing `contentDescription`.
- Missing favicon / app icons per platform.

### Code quality
- Magic dp/sp/color literals in screens -> theme tokens.
- Giant section composables -> extract stateless pieces with clear names.
- Unstable content models causing recomposition in lists; missing keys on lazy items.
- Dead or commented-out code.
- Imports or libraries without a Wasm artifact.
- Missing `semantics { heading() }` on section headings and roles on custom clickables.

### Web (Wasm) specifics people forget
- `index.html` title, meta description, Open Graph/Twitter tags and JSON-LD missing or stale versus the content.
- No `<noscript>` fallback or text alternative for crawlers.
- HTML loading screen that does not match the site's background in both color schemes, or that disappears before the first frame is ready.
- Deep links to sections (URL hash) not handled; browser back does nothing.
- No 404 handling on the server for unknown paths.
- Bundle weight: unused fonts, extended icon packs, heavy images.

## Upgrade techniques (use when the dials allow)

- **Typography:** variable-weight interpolation on hover, outline-to-fill text via `drawWithContent` + `BlendMode`, oversized display type with tight tracking.
- **Layout:** broken grid with `offset` overlaps, aggressive whitespace around one focal element, sticky-stack sections, split-screen.
- **Motion:** staggered entry on first appearance, spring physics on every interactive element, scroll-linked transforms in `graphicsLayer`, `SharedTransitionLayout` between list and detail.
- **Surface:** spotlight border following the pointer (`pointerInput` + radial `Brush`), tinted shadows, grain on a fixed overlay, backdrop blur only via a Wasm-capable library with a solid fallback.

## Fix priority

1. Font swap and type scale.
2. Color scheme cleanup (both schemes) and removal of literal colors.
3. Hover, pressed, focus states and hand cursor.
4. Layout and spacing: container width, rhythm, compact fallbacks.
5. Replace generic components and fake visuals with real assets.
6. Loading, empty and error states; reduced motion.
7. Web shell: `index.html` metadata, loader, deep links.
8. Final typography and spacing polish, then the `compose-design-taste` pre-flight.

## Rules

- Do not migrate frameworks or swap Material 3 for something else.
- Do not change routes/anchors/section ids, navigation labels, the name/wordmark or string resource keys without explicit approval.
- Update tests deliberately when structure changes; never delete assertions to make them pass.
- Keep each step focused enough to review on its own.
