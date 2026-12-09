---
name: compose-design-taste
description: Anti-slop design skill for Compose Multiplatform UIs (Wasm/JS web, Android, iOS, desktop) - portfolios, landing-style screens and redesigns. Reads the brief, infers a design direction, sets variance/motion/density dials, and ships MaterialTheme-driven Compose UI that does not look like a default Material 3 template. Use when designing, building or polishing any Compose (Multiplatform or Android) screen whose look matters.
---

# Compose Design Taste

Adapted from tasteskill (Leonxlnx/taste-skill, MIT License, a copy is in `third-party/taste-skill-LICENSE` of this skill's repository; `design-taste-frontend`) for a Kotlin / Compose Multiplatform stack. The design judgement is the same; every HTML/CSS/React/Tailwind mechanic has been replaced by its Compose equivalent.

> Portfolios, landing-style screens, about/marketing surfaces and redesigns. Not dense product UI, admin tables or multi-step forms.
> Every rule is **contextual**. Read the brief first, then pull only what fits.

## Ground rules

- Assume the user knows Android, Kotlin and Compose. Skip Compose basics. Spend explanation only on web-specific concerns (Wasm vs JS, canvas rendering, browser quirks, SEO, routing).
- The repo's own `AGENTS.md` / `CLAUDE.md` always wins over this skill. Read it first.
- **No code comments.** Never add `//`, `/* */` or KDoc. Clear names instead.
- Shared UI, theme and content live in `commonMain`. Platform modules only wire entry points; platform differences go through `expect`/`actual`.
- **No hardcoded colors in composables.** Every color comes from `MaterialTheme.colorScheme` or a theme-level extended token exposed through a `CompositionLocal`. Dark mode is native, through the color scheme.
- Non-trivial design changes are planned in the project's process (e.g. OpenSpec change with `design.md`) before implementation when the repo uses one.
- Never add a dependency without checking `gradle/libs.versions.toml` first and confirming it supports **every** target the module declares (wasmJs, js, android, iosArm64/iosSimulatorArm64, jvm). A library missing a Wasm artifact breaks the build.

---

## 0. Brief inference (read the room first)

### 0.A Signals
1. **Surface kind** - portfolio (developer / designer), landing, redesign (preserve vs overhaul), editorial.
2. **Vibe words** - "clean", "technical", "structured", "modern", "Linear-style", "editorial", "dark tech", "playful".
3. **References** - URLs, screenshots, named products.
4. **Audience** - for a developer portfolio this is recruiters and engineering leads scanning in under a minute. The audience picks the aesthetic.
5. **Existing brand assets** - logo, palette in `Color.kt`, typography in `Typography.kt`, photos in `composeResources`. In redesigns these are starting material.
6. **Quiet constraints** - accessibility, multiple locales (copy length varies), multiple platforms rendering the same composables.

### 0.B One-line Design Read before any code
"Reading this as: \<surface> for \<audience>, with a \<vibe> language, leaning toward \<aesthetic family> on a customised Material 3 base."

### 0.C Ambiguity
Ask exactly one question only if the read genuinely diverges. Otherwise declare the read and proceed.

### 0.D Anti-default discipline
Do not default to: the Material 3 baseline purple scheme, `Typography()` defaults, `Card` with default elevation wrapping everything, a centered hero over a gradient blob, three equal feature cards in a `Row`, `Icons.Default.*` sprinkled everywhere, infinite animations on every element.

---

## 1. The three dials

* `DESIGN_VARIANCE` - 1 symmetric ... 10 artsy chaos
* `MOTION_INTENSITY` - 1 static ... 10 cinematic
* `VISUAL_DENSITY` - 1 gallery-airy ... 10 cockpit

| Use case | VARIANCE | MOTION | DENSITY |
|---|---|---|---|
| Portfolio (developer) | 6 | 5 | 4 |
| Portfolio (designer / studio) | 8 | 7 | 3 |
| Landing (product) | 7 | 6 | 4 |
| Editorial / blog | 6 | 4 | 3 |
| "clean / technical / calm / Linear-style" | 5-6 | 3-4 | 3-4 |
| Redesign - preserve | match | match+1 | match |
| Redesign - overhaul | +2 | +2 | match |

Declare the dial values with the Design Read. Overrides happen conversationally.

### Dial mechanics in Compose
- **VARIANCE 1-3:** symmetric `Row`s with equal `weight`s, centered `Column`s, equal paddings.
- **VARIANCE 4-7:** unequal weights (`weight(1.4f)` next to `weight(1f)`), mixed image aspect ratios, `Modifier.offset` overlaps for depth, left-aligned headings over centered content.
- **VARIANCE 8-10:** `LazyVerticalStaggeredGrid` / custom `Layout` for asymmetric tiles, large deliberate empty zones.
- **Compact override:** at `VARIANCE >= 4`, every asymmetric layout collapses to a single column at compact width (< 600dp).
- **MOTION 1-3:** hover/press feedback only.
- **MOTION 4-7:** spring-based state transitions, staggered entry on first appearance, `AnimatedContent` for content swaps.
- **MOTION 8-10:** scroll-linked transforms, pinned sections, shared element transitions.
- **DENSITY 1-3:** section gaps 96-160dp. **4-7:** 48-96dp. **8-10:** tight paddings, dividers instead of containers, tabular figures for all numbers.

---

## 2. Foundation: customised Material 3, never default Material 3

Compose's design system is Material 3 via `MaterialTheme`. That is the right foundation on every target, but **stock M3 is the Compose equivalent of the AI-purple template**. The fingerprints of an unstyled M3 app:

- Baseline scheme (`#6750A4` primary, lavender containers), or a scheme generated from a single seed without hand-tuning.
- `Typography()` defaults: default font, default scale, default letter spacing.
- `Card` / `ElevatedCard` with default tonal elevation around every block.
- `TopAppBar` + `Scaffold` + FAB on a web portfolio.
- `HorizontalDivider()` between every row.
- Pill buttons, 12dp cards and 28dp dialogs all at once because those are the defaults, not a decision.

Rules:
- Own the three theme pillars: `ColorScheme` (light + dark, hand-tuned), `Typography` (custom `FontFamily`, tuned scale), `Shapes` (one radius system, see 4.4).
- Extra semantic tokens (spacing scale, extended colors, motion durations) live in theme objects or `CompositionLocal`s next to the theme, never as literals inside screens.
- Use Material components for behaviour (accessibility, focus, ripple, semantics) but restyle them via theme and component `colors`/`shape` parameters. Do not rebuild a `Button` from a `Box` to get a look.
- Do not use dynamic color (Material You) on a branded portfolio. The brand must look identical on every platform.

---

## 3. Compose Multiplatform mechanics

### 3.A Fonts
- Bundle fonts in `composeResources/font` and build the `FontFamily` with `Font(Res.font.x, FontWeight.Y)` inside a `@Composable` theme function.
- On Wasm/JS there are **no system fonts**. Whatever is not bundled does not exist. Emoji and non-Latin glyphs need an explicitly bundled fallback.
- Every font file is downloaded before text renders correctly. Ship at most 2 families and only the weights actually used. Prefer a variable font or subsetted files.
- On web, avoid the flash of fallback text: preload fonts (`preloadFont` from compose resources, where available in the project's CMP version) and keep the HTML loading screen up until they resolve.
- **Inter / Roboto as the default is discouraged.** Pick something with character that still reads technical: `Geist` + `Geist Mono`, `Satoshi` + `JetBrains Mono`, `Space Grotesk` + `IBM Plex Mono`, `Manrope`, `Outfit`, `General Sans`. Inter is fine only when the brief explicitly wants neutral.
- Serif is very discouraged as a default. Only for a genuinely editorial brief with a stated reason. `Fraunces` and `Instrument Serif` are banned as defaults.
- Emphasis inside a headline uses italic or bold of the same family, never a second family.

### 3.B Typography mechanics
- Display: tighter tracking (`letterSpacing = (-0.02).em` to `(-0.04).em`), `lineHeight` 1.0-1.1x. Italic display with descenders (`y g j p q`) needs line height >= 1.1x plus bottom padding.
- Body: `Modifier.widthIn(max = 640.dp)` (about 65ch), line height 1.5-1.6x.
- Use 500 and 600 weights for hierarchy, not only 400/700.
- Numbers in data contexts: `TextStyle(fontFeatureSettings = "tnum")` or the mono family.
- Headlines: `lineBreak = LineBreak.Heading`; paragraphs: `LineBreak.Paragraph` to reduce orphans. Verify on the Wasm target, Skia text layout can differ from Android.
- Small labels: positive tracking. Large headers: negative tracking.

### 3.C Responsive layout
- Breakpoints by available width: compact < 600dp, medium 600-840dp, expanded 840-1200dp, large >= 1200dp. Read them with `BoxWithConstraints` or `currentWindowAdaptiveInfo()` (material3-adaptive) and drive layout from one place.
- Content container: `Modifier.fillMaxWidth().widthIn(max = 1200.dp to 1440.dp)` centered. Nothing stretches edge-to-edge on a 2560px monitor.
- Full-height hero: size from `BoxWithConstraints.maxHeight` (or `fillParentMaxHeight` inside a lazy list) with a minimum, never a fixed dp height.
- Multi-column: `Row` + `weight`, `FlowRow` for wrapping chips, `LazyVerticalGrid` / `LazyVerticalStaggeredGrid` for grids. No manual width arithmetic.
- **Every multi-column composable declares its compact fallback in the same composable.**
- Test at 360, 768, 1280 and 1920dp wide, and on at least one non-web target.

### 3.D Icons and vector assets
- One icon family per project. Material Symbols (outlined or rounded, one style) imported as vector drawables in `composeResources/drawable`, or a KMP icon library that publishes Wasm artifacts (verify before adding).
- Do not sprinkle `Icons.Default.*` / `Icons.Filled.*`: it is the default-template look, and `material-icons-extended` is heavy for a Wasm bundle.
- **Never hand-write `ImageVector` path data.** Import real SVGs (convert to vector drawable XML or ImageVector with a converter such as Valkyrie) from a real source: the icon family, Simple Icons for brand logos, devicon for tech-stack logos.
- One stroke weight across the set. Tint via `Icon(tint = ...)` / `ColorFilter.tint` from the color scheme so logos work in both themes.

### 3.E Images
- Local: `painterResource(Res.drawable.x)`. On web, resources are fetched over HTTP on first use; reserve their space (`aspectRatio`, fixed size) so nothing jumps when they load.
- Remote: Coil 3 (`coil-compose` + a Ktor network engine) supports Wasm. Check before adding.
- Compress: WebP/JPEG at the size actually displayed. The hero photo is the largest asset of the first frame.
- Always `contentDescription` on meaningful images, `null` on decorative ones.

### 3.F Emoji
Discouraged in UI text. On Wasm they also require a bundled emoji font. Use icons.

---

## 4. Design engineering directives

### 4.1 Typography
See 3.A and 3.B. Hierarchy comes from weight + color + spacing, not raw size. No screaming 96sp headlines.

### 4.2 Color
- Max one accent. Saturation below ~80%. Neutral base (zinc / slate / stone families) with one decisive accent (electric blue, emerald, burnt orange, deep rose...).
- **Lila rule:** no purple/blue AI glow by default, and that includes the M3 baseline purple.
- One gray family, all grays tinted with the same hue. Map them into `surface`, `surfaceContainer*`, `onSurfaceVariant`, `outline`, `outlineVariant` deliberately.
- **Color consistency lock:** the accent chosen is used identically across every section. No stray teal badge in the footer.
- No pure `Color.Black` / `Color.White` for surfaces or text. Off-black (`#0B0B0C`-ish) and off-white.
- Premium-consumer default palette (cream + brass + espresso) is banned as a default.

### 4.3 Layout diversification
- At `VARIANCE > 4`, avoid the centered hero. Split (text + asset), left-aligned text with right asset, or asymmetric whitespace.
- Centered hero is fine for a manifesto-style statement where the message is the design.

### 4.4 Surfaces, shadows, shapes
- Use `Card`/`Surface` containers only when elevation communicates hierarchy. Otherwise group with spacing, a single divider, or a tonal background shift (`surfaceContainerLow` vs `surface`).
- Shadows: tint them (`Modifier.shadow(elevation, shape, ambientColor = ..., spotColor = ...)` with colors from the scheme), or the newer `dropShadow`/`innerShadow` modifiers if the Compose version has them. No pure black shadows on light surfaces.
- **Shape consistency lock:** one radius system, declared in `Shapes` and followed everywhere. Options: all sharp (0-4dp), all soft (12-16dp), or a documented mix ("buttons full pill, containers 16dp, inputs 8dp"). Inner radius < outer radius when nesting.
- Glass: `Modifier.blur` blurs the composable itself, not what is behind it. Real backdrop blur needs a library like Haze (KMP, check Wasm support) and a solid fallback. Use only when the brief calls for it.
- Grain/noise: draw a tiled noise `ImageBitmap` in `drawWithCache` on a **fixed overlay outside the scrolling container**, never inside scrolled content.

### 4.5 Interactive states
Compose on web does not give hover/cursor/focus styling for free. Implement full cycles:
- **Hover:** `MutableInteractionSource` + `collectIsHoveredAsState()`; shift background/elevation or translate slightly. Add `Modifier.pointerHoverIcon(PointerIcon.Hand)` on everything clickable, otherwise the web cursor stays an arrow.
- **Pressed:** `collectIsPressedAsState()` -> scale 0.98 via `graphicsLayer`.
- **Focus:** visible focus indicator for keyboard users (`collectIsFocusedAsState()` -> outline). Check Tab order on web.
- **Loading:** skeletons shaped like the final layout, not a lone `CircularProgressIndicator`.
- **Empty / error:** composed, inline, specific copy. No "Oops!".
- **Contrast check:** every button label and form text passes WCAG AA (4.5:1 body, 3:1 large) in both color schemes.
- **CTA wrap ban:** no button label wraps at desktop width, **in every supported locale** (Spanish/German run 20-35% longer than English).
- **No duplicate CTA intent:** one label per intent across nav, hero and footer.
- Links: open with `LocalUriHandler` or `LinkAnnotation.Url` in an `AnnotatedString`. On web, remember canvas links do not support middle-click / "open in new tab" natively; keep external links obviously external.
- Text people may want to copy (email, name) goes inside `SelectionContainer`; canvas text is not selectable by default.

```kotlin
@Composable
fun Modifier.pressFeedback(interactionSource: MutableInteractionSource): Modifier {
    val pressed by interactionSource.collectIsPressedAsState()
    val hovered by interactionSource.collectIsHoveredAsState()
    val scale by animateFloatAsState(
        targetValue = if (pressed) 0.98f else 1f,
        animationSpec = spring(stiffness = Spring.StiffnessMediumLow),
        label = "pressScale",
    )
    val lift by animateDpAsState(if (hovered) (-2).dp else 0.dp, label = "hoverLift")
    return this
        .pointerHoverIcon(PointerIcon.Hand)
        .graphicsLayer {
            scaleX = scale
            scaleY = scale
            translationY = lift.toPx()
        }
}
```

### 4.6 Forms
Label above input, helper/error below, no placeholder-as-label. Validate inline.

### 4.7 Layout discipline (hard rules)
- **Hero fits the first viewport** at 1280x720: headline <= 2 lines, subtext <= 20 words and <= 4 lines, CTAs visible without scrolling. Plan font size and image size together.
- Hero top padding <= ~96dp at desktop.
- **Hero stack max 4 text elements:** optional eyebrow, headline, subtext, CTAs (1 primary + max 1 secondary). No taglines under CTAs, no trust strips, no tech-stack chips in the hero.
- Navigation on one line at desktop, height 64-80dp.
- **Eyebrow restraint:** max one small uppercase tracked label per 3 sections. The hero counts.
- **Split-header ban:** no "big headline left + tiny paragraph right" section headers. Stack them.
- **Section-layout repetition ban:** each layout family appears once per page; zigzag (image+text split) max 2 sections in a row.
- **Bento:** exactly as many cells as content items, with rhythm, and at least 2-3 cells with real visual variation (image, tinted surface, pattern).
- No three equal cards in a row.

### 4.8 Visual assets
- A portfolio is a visual product. A real photo, real project screenshots and real logos beat composable-built fake screenshots.
- **Composable fake screenshots are banned:** no fake phone frames filled with `Box` rectangles, fake terminals, fake dashboards. For a mobile developer the strongest asset is a real screenshot or screen recording of shipped apps.
- If no real asset exists, leave an explicit slot and tell the user exactly which images are needed (placement + size).
- Logo walls: real SVG logos only (Simple Icons/devicon converted to vector drawables), no category labels under logos, tinted from the scheme.

### 4.9 Content density and copy
- Default section shape: headline <= 8 words, sub-paragraph <= 25 words, one visual or one CTA.
- More than 5 items is a different component, not a longer list: grouped columns, `FlowRow` chips, `HorizontalPager`/`LazyRow` with snapping, tabs, or featured-3 + "see all".
- No dividers under every row of a long list.
- **Copy self-audit before done:** re-read every visible string in every locale. Rewrite anything grammatically off, vague, or cute-AI ("crafting seamless experiences"). Boring and clear beats clever and wrong.
- Banned verbs: elevate, seamless, unleash, next-gen, revolutionize, delve, tapestry, game-changer.
- No fake-precise numbers. Metrics must be real ("cut cold start 38%" only if it happened).
- Sentence case for headings.

### 4.10 Quotes
Max 3 lines, attribution = name + role + company, typographic quotes.

### 4.11 Theme lock
One theme per screen, following the system (`isSystemInDarkTheme()` works on Wasm through `prefers-color-scheme`). No section flips to the inverse theme mid-page. Tonal shifts inside the same scheme are fine.

---

## 5. Motion in Compose

- **Motion must be motivated:** hierarchy, sequence/storytelling, feedback, or state change. "It looks cool" is not a reason.
- Springs over linear (`spring(dampingRatio = Spring.DampingRatioNoBouncy, stiffness = Spring.StiffnessLow)` for entries, medium-low for feedback). Tweens use an ease-out curve such as `CubicBezierEasing(0.16f, 1f, 0.3f, 1f)`.
- **Phase discipline (Compose's "transform + opacity only"):** animated values are read inside `graphicsLayer { }`, `Modifier.offset { }` or `drawBehind { }` lambdas so frames only hit layout/draw, not recomposition. Never animate `padding`, `size` or `width` per frame on large subtrees.
- **Scroll-linked effects** read `ScrollState.value` / `LazyListState.firstVisibleItemScrollOffset` inside `graphicsLayer` lambdas or through `derivedStateOf`. Never copy the scroll offset into a `mutableStateOf` every frame.
- **Entry reveal:** inside a `LazyColumn`, items compose when they enter the viewport, so a one-shot `Animatable` in `LaunchedEffect` works. Hoist "already revealed" keys outside the item so scrolling back does not replay. In a plain scrolling `Column`, everything composes upfront: detect visibility (`onFirstVisible`/`onVisibilityChanged` if the Compose version has them, otherwise `onGloballyPositioned` against viewport bounds).
- Content swaps: `AnimatedContent` with a `contentKey`. Shared elements: `SharedTransitionLayout`.
- **Max one marquee per page.** No perpetual animations on informational content.
- If `MOTION_INTENSITY > 4`, the page must actually move (hero entry, section reveals, hover physics). If motion cannot be shipped cleanly, drop the dial to 3.

```kotlin
@Composable
fun RevealOnFirstComposition(
    index: Int,
    reduceMotion: Boolean,
    content: @Composable () -> Unit,
) {
    val progress = remember { Animatable(if (reduceMotion) 1f else 0f) }
    LaunchedEffect(Unit) {
        if (!reduceMotion) {
            delay(index * 60L)
            progress.animateTo(1f, tween(600, easing = CubicBezierEasing(0.16f, 1f, 0.3f, 1f)))
        }
    }
    Box(
        Modifier.graphicsLayer {
            alpha = progress.value
            translationY = (1f - progress.value) * 24.dp.toPx()
        },
    ) { content() }
}
```

### 5.A Reduced motion (mandatory above MOTION 3)
Compose has no common API for it. Provide one via `expect`/`actual` and a `CompositionLocal`:
- wasmJs/js: `window.matchMedia("(prefers-reduced-motion: reduce)").matches`
- Android: `Settings.Global.ANIMATOR_DURATION_SCALE == 0f`
- iOS: `UIAccessibilityIsReduceMotionEnabled()`
- desktop: `false`

Infinite loops, parallax and scroll-linked transforms collapse to static under reduced motion.

---

## 6. Performance and accessibility

### 6.A Web (Wasm) specifics
- The whole UI is drawn into a `<canvas>`. Consequences to design around:
  - **SEO and link previews come only from `index.html`**: `<title>`, meta description, Open Graph/Twitter tags, JSON-LD `Person`, and ideally a `<noscript>` text version. Keep them in sync with the visible content.
  - **First impression is the HTML loading screen** while the Wasm bundle, fonts and first images download. Style it like the site (same background in both color schemes, no layout jump into the first frame).
  - Bundle weight: every font, image and library ships to the browser. Avoid `material-icons-extended`, oversized images and unused font weights.
  - Browser find-in-page, native text selection, right-click menus and middle-click don't behave like DOM. Compensate where it matters (SelectionContainer, obvious links).
  - Accessibility semantics on canvas depend on the CMP version. Still set `contentDescription`, `semantics { heading() }` on headings and roles on custom clickables.
- Targets: first meaningful frame fast on a mid laptop, 60fps scroll, no layout shift when fonts/images resolve.

### 6.B Recomposition hygiene
- Content models are immutable (`data class` with `List` from `kotlinx.collections.immutable` or `@Immutable`), stable lambdas, keys on lazy items.
- No allocations or `remember`-less object creation in hot paths inside scroll.

### 6.C Dark mode
Both schemes designed from the start, both tested. Contrast AA minimum in both. Hierarchy parity: what pops in light pops in dark. The accent stays recognisable.

### 6.D Z-order
`zIndex` only for systemic layers (sticky nav, overlays, grain). No arbitrary values.

---

## 7. AI tells (forbidden unless the brief asks)

**Visual**
- Neon/outer glows, gradient text on headlines, pure black, oversaturated accents, custom cursors.
- Stock M3 look (see section 2).
- Three equal cards, `Divider` under every row, `Card` around everything.

**Typography**
- Inter/Roboto by default, oversized screaming H1s, serif by reflex, mixed-family emphasis.

**Content**
- Generic names (John Doe), fake-round numbers, startup-slop names, filler verbs, Lorem Ipsum, Title Case Everywhere, exclamation marks in confirmations.

**Production-test tells**
- Version labels or "BETA" in the hero, section-number eyebrows (`01 / About`, `002 · Skills`), `01 / 4` pagination on tiles.
- Decorative status dots before every item (an "Available for work" dot is fine only if it is true and appears once).
- Scroll cues ("Scroll", animated mouse icon).
- Decoration text strips (`BUILD · SHIP · SCALE`) at the bottom of the hero.
- Locale/time/weather strips ("Lisbon 14:23 · 18°C").
- Fake version footers (`v1.4.2 · last sync 4s ago`). Note: a real build/version line is acceptable only in a deliberately "dev tool" themed footer the user asked for.
- Poetic micro-labels ("Field notes", "Currently on the bench"), micro-meta sentences under headings.
- Pills overlaid on images, decorative photo credits.
- Progress bars with filled tracks for "skill levels" (Kotlin 90%). Especially banned on developer portfolios.
- Floating tiny paragraph in the top-right of a section header.

**Em-dash ban (visible UI text)**
No `—` and no `–` as separators anywhere visible: headlines, labels, buttons, body, quotes, alt text, string resources in every locale. Use a period, comma, colon, parentheses or a hyphen with spaces. Ranges use a hyphen (`2019-2024`).

---

## 8. Reference vocabulary
Know the names, build them only when the read calls for them.
- Hero: asymmetric split, editorial manifesto, kinetic type, scroll-pinned.
- Layout: bento, masonry (`LazyVerticalStaggeredGrid`), split-screen, sticky-stack (`stickyHeader` / pinned items + graphicsLayer scale).
- Cards: tilt (pointer position -> `rotationX/Y` in graphicsLayer), spotlight border (pointer position -> radial `Brush` in `drawWithCache`), morphing container (`SharedTransitionLayout`).
- Text: marquee (`Modifier.basicMarquee`), text scramble, outlined-to-fill.
- Effects: mesh gradient (stacked `Brush.radialGradient`), grain overlay, skeleton shimmer (animated `Brush.linearGradient` offset).

---

## 9. Redesign protocol
1. **Detect mode:** greenfield, redesign-preserve, or redesign-overhaul. Ask once if unclear.
2. **Audit before touching:** theme tokens (`Color.kt`, `Typography.kt`, `Shape.kt`, spacing object), section structure and navigation, content blocks, what to preserve, what to retire, current dial reading, SEO baseline in `index.html`.
3. **Never change silently:** routes/anchors/section ids, nav labels, the name/wordmark, string resource keys used elsewhere, tests that assert on structure. Update tests deliberately when structure must change.
4. **Levers in order:** typography -> spacing/rhythm -> color recalibration -> interaction states/motion -> hero and key-section recomposition -> full block replacement only if unsalvageable.

For a deeper audit checklist use the companion skill `compose-redesign`.

---

## 10. Out of scope
Dense product UI, data tables, multi-step wizards, editors, realtime collaboration. Say so and apply only the parts that fit.

---

## 11. Pre-flight check (mandatory before declaring done)

- [ ] Design Read one-liner and dial values declared and reasoned.
- [ ] Repo `AGENTS.md` rules respected: no comments, `commonMain` UI, no hardcoded colors, no new dependency without multi-target check.
- [ ] Theme owns color (light + dark), typography (custom family) and shapes. No stock M3 baseline look.
- [ ] Fonts bundled, max 2 families, only used weights, no fallback flash on web.
- [ ] One accent, used consistently. No pure black/white. One gray family.
- [ ] One radius system, followed everywhere.
- [ ] Hero fits 1280x720: headline <= 2 lines, subtext <= 20 words, CTAs visible, <= 4 text elements, top padding <= ~96dp.
- [ ] Nav one line at desktop, 64-80dp.
- [ ] Eyebrows <= ceil(sections / 3). No section-number eyebrows.
- [ ] No split-header, no three equal cards, no layout family repeated, zigzag <= 2 in a row.
- [ ] Bento cell count = item count, with visual variation.
- [ ] Lists > 5 items use a better component. No divider under every row.
- [ ] Real images/screenshots/logos or explicit slots reported to the user. No composable fake screenshots, no hand-written vector paths.
- [ ] Hover (+ hand cursor), pressed, focus states on every clickable. Loading/empty/error states where applicable.
- [ ] Contrast AA for every label and button in both schemes.
- [ ] No CTA wraps at desktop in any locale. One label per CTA intent.
- [ ] Copy self-audit done in every locale. Zero em/en-dashes in visible strings. No banned verbs, no fake numbers, no skill-percentage bars.
- [ ] Motion motivated, springs/ease-out, animated values read in graphicsLayer/offset/draw lambdas, no per-frame scroll state copies.
- [ ] Reduced motion honoured via expect/actual.
- [ ] Compact (< 600dp) fallback explicit for every multi-column layout. Checked at 360/768/1280/1920dp.
- [ ] Web: `index.html` title/meta/OG/JSON-LD match content, loading screen matches both schemes, bundle weight sane, selectable contact text, obvious external links.
- [ ] Ran it: web target in both color schemes plus at least one other target, and the project's tests pass.

If any box cannot be honestly ticked, the work is not done.
