# UI evolution research ledger — pass 01

2026-12-08 (Asia/Manila). Rubric v1; convergence R=0 for all assessed domains. Initial manual pass, not a proof of saturation. Sources inspected via retrieved page/code excerpts; interactive demo execution not verified. Academic and portfolio coverage absent. One additional Reddit link inaccessible, excluded. Source categories: official 6; engineering blogs 5; GitHub 2; Reddit 1; community 1; demo 1. Query families: dashboard architecture, animation implementation, community examples, rendering/accessibility failure modes, monitoring hierarchy, Apps Script constraints.

## Evidence origins
- H1 | engineering blog | https://www.home-assistant.io/blog/2024/03/04/dashboard-chapter-1 | Responsive section grid and card sizing
- H2 | engineering blog | https://www.home-assistant.io/blog/2024/07/26/dashboard-chapter-2 | Tile design consistency and grid evolution
- G1 | GitHub implementation | https://github.com/byteofgeek/ha-animated-icons | Purposeful state-related icon motion
- G2 | GitHub implementation | https://github.com/alws34/liquid-glass-homeassistant-theme | Shared surface variables, tactile press effects
- W1 | engineering blog | https://web.dev/articles/animations-guide | Transform/opacity compositing, DevTools dropped frames and paint profiling
- W2 | engineering blog | https://web.dev/articles/prefers-reduced-motion | CSS media preferences and JS adaptation
- A1 | official documentation | https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast | Relevant UI boundary and icon contrast
- A2 | official documentation | https://www.w3.org/WAI/WCAG22/Understanding/use-of-color | Color cannot be sole carrier of information
- R1 | Reddit | https://www.reddit.com/r/homeassistant/comments/1scp35h/material_bubble_dashboard/ | Community theme radius alignment and CSS customization
- D1 | interactive demo | https://codepen.io/stoumann/pen/WNGEybO | IntersectionObserver animation control example; code inspected, execution unverified
- H3 | official documentation | https://contributors.home-assistant.io/architecture/frontend/dashboards/ | Section/card hierarchy and web components
- S1 | official documentation | https://developers.google.com/apps-script/guides/html/restrictions | Iframe restrictions and HTTPS resources
- S2 | official documentation | https://developers.google.com/apps-script/guides/html/best-practices | Asynchronous data loading, script placement, doctype
- C1 | technical community | https://community.home-assistant.io/t/mushroom-cards-card-mod-styling-config-guide/600472/1 | Scoped CSS, keyframe icon animation; avoid continuous box-shadow ping for this dashboard
- F1 | engineering blog | https://grafana.com/blog/getting-started-with-grafana-best-practices-to-design-your-first-dashboard/ | Metric priority, sizing, alignment and color hierarchy
- M1 | official documentation | https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/At-rules/@media/prefers-reduced-motion | Media query syntax and adaptation

## Fixed domain checklists (8 questions each)
### 1. Home Assistant design architecture (target 95%)
1. What is the view-section-card hierarchy?
2. How is responsive sizing implemented?
3. Which variants and custom components exist?
4. What costs/limitations arise from custom cards?
5. What breaks across versions?
6. How are cards accessible?
7. What is lazy-load/render cost?
8. Which patterns apply without HA runtime?

### 2. CSS animations/transitions (target 95%)
1. What properties are suitable?
2. How implement bounded transitions?
3. When use keyframes vs transition vs WAAPI?
4. What rendering tradeoffs exist?
5. What causes animation failure?
6. How honor reduced motion?
7. How benchmark frame pacing?
8. How integrate safely into Index.html?

### 3. Micro-interactions/state transitions (target 95%)
1. What interactions need feedback?
2. How implement pressed/focus states?
3. What alternative feedback patterns exist?
4. When does motion mislead?
5. How handle interrupted transitions?
6. How support keyboard and reduced motion?
7. How avoid rendering overhead?
8. Which controls/states should change in Index.html?

### 4. Futuristic visual design (target 90%)
1. What defines calm futuristic style?
2. How implement a coherent visual system?
3. What visual variants exist?
4. How balance novelty with trust?
5. What patterns undermine readability?
6. How adapt for accessibility?
7. What effects have rendering cost?
8. Which dashboard surfaces fit?

### 5. Glassmorphism/lighting/depth (target 90%)
1. What visual hierarchy benefits from depth?
2. How implement translucent or opaque layering?
3. What alternatives exist?
4. How balance clarity with depth?
5. Where do blur/contrast failures occur?
6. How maintain contrast and reduced transparency?
7. What is paint/composite cost?
8. Which surfaces can use depth safely?

### 6. Bento/responsive layout (target 95%)
1. How group related information?
2. How implement flexible grid tracks?
3. What alternatives to grid exist?
4. What are ordering tradeoffs?
5. Where does overflow occur?
6. How preserve reading/tab order?
7. How test layout performance?
8. How adapt actual breakpoints?

### 7. Temperature gauges/visualization (target 95%)
1. Which readings and units are meaningful?
2. How implement honest gauge scaling?
3. What chart/gauge alternatives exist?
4. What are interpretation tradeoffs?
5. How represent missing/stale data?
6. How label accessibly?
7. How benchmark updates?
8. How preserve actual readings and thresholds?

### 8. Interactive charts/telemetry (target 95%)
1. What historical trends matter?
2. How implement accessible tooltips?
3. What chart encodings are suitable?
4. How handle scale/aggregation tradeoffs?
5. How show gaps/errors?
6. How support keyboard/screen readers?
7. How benchmark large datasets?
8. How improve existing SVG chart?

### 9. Camera monitoring UI (target 95%)
1. What camera status must be explicit?
2. How display capture time/freshness?
3. What zoom/layout alternatives exist?
4. How balance resolution and load?
5. How represent unavailable/stale snapshots?
6. How provide accessible controls?
7. How avoid excessive image decode?
8. How preserve existing authorization and snapshot contracts?

### 10. Typography/hierarchy (target 90%)
1. Which information deserves prominence?
2. How define typography tokens?
3. What scales and number styles exist?
4. How balance density and readability?
5. Where can truncation occur?
6. How support zoom/contrast?
7. What fonts add load?
8. Which dashboard labels need refinement?

### 11. Color/adaptive themes (target 90%)
1. Which semantic colors are required?
2. How implement theme tokens?
3. What light/dark variants exist?
4. How balance brand and severity?
5. Where does contrast fail?
6. How avoid color-only meaning?
7. What theme updates repaint?
8. How preserve existing tone mapping?

### 12. Mobile/tablet optimization (target 95%)
1. What touch-first tasks matter?
2. How implement responsive controls?
3. What layouts fit orientation changes?
4. What density tradeoffs exist?
5. Where do sticky/overflow failures occur?
6. How support zoom and touch targets?
7. How test on Android?
8. How adapt 360/768/1024/1440 widths?

### 13. Rendering performance/efficiency (target 95%)
1. What causes rendering cost?
2. How avoid expensive animated properties?
3. Which visibility controls exist?
4. What are layer/memory tradeoffs?
5. How detect jank?
6. How limit motion for user preferences?
7. How measure p95 and long tasks?
8. How benchmark Index.html safely?

### 14. Accessibility/reduced motion (target 95%)
1. Which visual accessibility criteria apply?
2. How implement motion preference?
3. What alternative cues exist?
4. What motion/contrast tradeoffs exist?
5. How identify color-only/low contrast failures?
6. How support keyboard/screen readers?
7. How test accessibility and motion?
8. How apply safeguards to Index.html?

### 15. Critical alerts/error-state UX (target 100%)
1. Which existing states must be distinguishable?
2. How present actionable alerts?
3. What severity encodings exist?
4. How avoid alert fatigue?
5. How handle stale/missing/error states?
6. How ensure non-color and assistive cues?
7. How test state updates?
8. How preserve existing threshold logic?

### 16. Google Apps Script compatibility (target 100%)
1. What is the HTML Service sandbox?
2. How load data asynchronously?
3. What alternatives to external dependencies exist?
4. What deployment constraints apply?
5. What iframe/HTTPS restrictions cause failures?
6. How maintain accessibility in sandbox?
7. How measure Apps Script responsiveness?
8. How preserve current bridge calls?

### 17. Reddit/open-source community techniques (target 90%)
1. Which communities yield useful evidence?
2. How verify shared snippets?
3. What implementation variants exist?
4. How assess maintenance/license tradeoffs?
5. How detect outdated or incompatible advice?
6. How validate accessibility claims?
7. How reproduce claimed performance?
8. Which techniques transfer to Coldwatch?

### 18. Scientific/industrial monitoring UX (target 95%)
1. What operational tasks take priority?
2. How encode primary versus supporting metrics?
3. What industrial dashboard patterns exist?
4. How balance alarm salience and density?
5. How show monitoring loss?
6. How maintain accessible severity cues?
7. How test time-to-understanding/performance?
8. Which patterns apply to freezer monitoring?

## Baseline scoring evidence
### Home Assistant design architecture
Evidence: H1, H2, H3, G1, G2, R1, C1. 4/8 answered; 3 independently corroborated (provisional rubric judgment); remaining questions unassessed. Depth per answered question:
- Q1 depth 2/4: H1,H3: hierarchy
- Q2 depth 2/4: H1,H2: section grid
- Q3 depth 3/4: H3,G1,G2,C1: native and custom variants
- Q8 depth 2/4: G2,R1: radius tokens without importing runtime
Implementation maturity: 50%.

### CSS animations/transitions
Evidence: G1, W1, W2, D1, C1, M1. 4/8 answered; 3 independently corroborated (provisional rubric judgment); remaining questions unassessed. Depth per answered question:
- Q1 depth 3/4: W1,C1: transform/opacity versus paint-heavy shadow
- Q2 depth 2/4: W1,G1: short bounded motion
- Q6 depth 3/4: W2,M1: media-gated motion and alternatives
- Q7 depth 2/4: W1: FPS meter and paint profiling
Implementation maturity: 50%.

### Micro-interactions/state transitions
Evidence: G2, W1, R1. 2/8 answered; 1 independently corroborated (provisional rubric judgment); remaining questions unassessed. Depth per answered question:
- Q1 depth 2/4: G2: tactile feedback on clickable controls
- Q2 depth 3/4: G2,W1: press feedback via transform rather than shadow animation
Implementation maturity: 50%.

### Rendering performance/efficiency
Evidence: W1, W2, D1, M1. 3/8 answered; 1 independently corroborated (provisional rubric judgment); remaining questions unassessed. Depth per answered question:
- Q1 depth 3/4: W1: paint/composite distinction
- Q3 depth 2/4: D1: IntersectionObserver example, execution unverified
- Q6 depth 2/4: W2,M1: user preference gate
Implementation maturity: 25%.

### Accessibility/reduced motion
Evidence: W1, W2, A1, A2, M1. 4/8 answered; 2 independently corroborated (provisional rubric judgment); remaining questions unassessed. Depth per answered question:
- Q1 depth 3/4: A1,A2: meaningful boundaries and non-color cues
- Q2 depth 3/4: W2,M1: CSS preference and JS adaptation
- Q3 depth 2/4: A2,W2: static alternatives and labels
- Q5 depth 2/4: A1,A2: contrast and color-only risks
Implementation maturity: 50%.

### Google Apps Script compatibility
Evidence: S1, S2. 3/8 answered; 1 independently corroborated (provisional rubric judgment); remaining questions unassessed. Depth per answered question:
- Q1 depth 2/4: S1: iframe sandbox
- Q2 depth 2/4: S2: google.script.run async
- Q5 depth 3/4: S1,S2: HTTPS and iframe restrictions
Implementation maturity: 25%.

|Domain|Score|E|C|D|V|R|Implementation maturity|
|---|---:|---:|---:|---:|---:|---:|---:|
|Home Assistant design architecture|40.13|0.350|0.500|0.281|0.750|0|50|
|CSS animations/transitions|39.75|0.300|0.500|0.313|0.750|0|50|
|Micro-interactions/state transitions|22.38|0.150|0.250|0.156|0.500|0|50|
|Futuristic visual design|UNASSESSED|—|—|—|—|—|UNASSESSED|
|Glassmorphism/lighting/depth|UNASSESSED|—|—|—|—|—|UNASSESSED|
|Bento/responsive layout|UNASSESSED|—|—|—|—|—|UNASSESSED|
|Temperature gauges/visualization|UNASSESSED|—|—|—|—|—|UNASSESSED|
|Interactive charts/telemetry|UNASSESSED|—|—|—|—|—|UNASSESSED|
|Camera monitoring UI|UNASSESSED|—|—|—|—|—|UNASSESSED|
|Typography/hierarchy|UNASSESSED|—|—|—|—|—|UNASSESSED|
|Color/adaptive themes|UNASSESSED|—|—|—|—|—|UNASSESSED|
|Mobile/tablet optimization|UNASSESSED|—|—|—|—|—|UNASSESSED|
|Rendering performance/efficiency|24.42|0.200|0.375|0.219|0.333|0|25|
|Accessibility/reduced motion|33.75|0.250|0.500|0.313|0.500|0|50|
|Critical alerts/error-state UX|UNASSESSED|—|—|—|—|—|UNASSESSED|
|Google Apps Script compatibility|22.42|0.100|0.375|0.219|0.333|0|25|
|Reddit/open-source community techniques|UNASSESSED|—|—|—|—|—|UNASSESSED|
|Scientific/industrial monitoring UX|UNASSESSED|—|—|—|—|—|UNASSESSED|

Portfolio coverage lower bound 10.16%; assessed-only mean 30.48%; assessed 6/18. First pass: no previous score or delta. No claim of convergence.

## Engineering evidence
UI-only commit b6b284775ce571b87424eac8acfa9a955926c358: shared surface/control radii, neutral theme gradient on instrument header, short transform press feedback only when motion preference permits. Seven static invariant checks passed: stylesheet-only delta, unchanged HTML/JS, balanced new braces, no infinite motion, motion preference guards, no external resources, original status rules unchanged. Computed endpoint contrast: normal text light 11.89–12.69, dark 11.67–13.68; warning light 5.81–6.20, dark 8.43–9.88; good light 5.47–5.84, dark 7.96–9.32. No browser render, keyboard, live Apps Script, performance trace, or responsive state matrix tested. Rollback: revert the UI commit on the review branch; never merge/deploy without review. Next: browser preview fixtures and systematic alert/state, mobile layout, academic human-factors research and portfolios. Do not add persistent animation without measurement.

## Pass 04 — 2026-12-08, manual continuation

Passes 02–03 did not persist evidence or revisions; continuity resumes from pass 01. Retrieved main blob b33fb0b862a27909e82d24573bf4e2189765488e, prior branch blob 766453f7661750d0a1af562f8a26a4adaa9ff4b4, draft PR #1. Fresh sources relative to persisted ledger (some discussed in unpersisted passes 02–03; not claimed novel to all conversations). 18 evidence items, 8 categories, multiple independent publishers. Search families: Home Assistant gauge/tile design; keyboard/focus/touch implementation; industrial alarm human factors; community examples and regression issues; portfolios and interactive demo code. Excluded inaccessible ISA article and Reddit 1fr4rp5; duplicate guideline editions, forks and duplicate snippets excluded. Academic abstract only; no external demo execution; no screenshot verification. New qualifying techniques: inset focus rings in clipping containers; named scroll-region focus; coarse pointer 44 px targets with wrapping; semantic alert border; avoid signed or ranged gauges where sign or natural range is not validated. No convergence credit (R=0).

### Evidence origins
- P04-01 | official | https://contributors.home-assistant.io/design/dashboards/gauge-card/ | Warning replaces dial for nonnumeric values; avoid arbitrary ranges
- P04-02 | official | https://contributors.home-assistant.io/design/dashboards/tile-card/ | State-aware tiles; common features reused, limit controls
- P04-03 | official | https://www.w3.org/WAI/WCAG22/Understanding/focus-not-obscured-minimum | Sticky UI cannot completely obscure focused control; scroll padding
- P04-04 | official | https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum | 24 CSS px AA minimum with exceptions; project uses 44 px coarse pointer target
- P04-05 | official | https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/Properties/outline-offset | Positive offset can clip; test inset and scroll container
- P04-06 | official | https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/Properties/overflow | Named scroll region and tabindex support keyboard scrolling
- P04-07 | official | https://www.carbondesignsystem.com/building-blocks/core/patterns/status-indicators | Pair shape/text with severity colors
- P04-08 | academic | https://aisel.aisnet.org/icis2023/hti/hti/4/ | Peer-reviewed proceedings abstract: 98 manufacturing-experienced participants; visual alarm comprehension/preferences; full paper not inspected
- P04-09 | Reddit | https://www.reddit.com/r/homeassistant/comments/1plmdos/dashboard_redesign_with_bubble_card/ | User reports compact flexible layout across web, iPad and mobile; anecdotal
- P04-10 | Reddit | https://www.reddit.com/r/homeassistant/comments/1max7zy/redid_my_ha_dashboard_for_2025_responsive_clean/ | Sections and navbar/Bubble Card reduce view proliferation; anecdotal
- P04-11 | community | https://github.com/Clooos/Bubble-Card/issues/2318 | Reported clipping/shadow regression following HA version change; not independently reproduced
- P04-12 | portfolio | https://www.synergycodes.com/portfolio/industrial-iot-dashboards-for-smart-manufacturing | Industrial sensor monitoring, overview and drill-down mockups; case-study self-report
- P04-13 | portfolio | https://contra.com/p/sBc7g3LF-designed-a-high-fidelity-io-t-dashboard | HVAC sensor hierarchy and scalable design system; concept/self-report
- P04-14 | demo | https://wicg.github.io/focus-visible/demo/ | Interactive keyboard vs mouse focus example; page inspected, demo not executed
- P04-15 | demo | https://vanilla-ui-kit.github.io/segmented/examples.html | Roving tabindex alternative and reduced-motion selection thumb; documentation/code excerpts, external demo not executed
- P04-16 | GitHub implementation | https://github.com/RedHat-UX/red-hat-design-system/blob/main/docs/foundations/interactions/focus-indicators/index.md?plain=1 | Concrete CSS inset focus example and contrast tokens
- P04-17 | engineering blog | https://www.currycontrols.com/controls/scada-hmi/hmi-design/high-performance-hmi/ | Quiet normal state, reserved alarm color, contextual analog limits
- P04-18 | GitHub implementation | https://github.com/Clooos/Bubble-Card | Primary customizable card collection README inspected; source-level performance not measured

### Cumulative scoring changes (rubric v1, eight fixed questions/domain; depth/verification are provisional evidence judgments)
- Home Assistant design architecture: new sources P04-01, P04-02, P04-09, P04-10, P04-11, P04-18. Q5 d2: P04-11 reports version regression (not reproduced); Q3 retained d3. Cumulative answered 5/8, depth sum 11/32, corroborated 3/5.
- Micro-interactions/state transitions: new sources P04-02, P04-05, P04-14, P04-15, P04-16. Q3 d2: static inset ring vs animated selection thumb P04-15/16; Q6 d3: focus and reduced motion P04-05/15/16; Q8 d3: verified fixture applies inset focus to current segment and table. Cumulative answered 5/8, depth sum 13/32, corroborated 3/5.
- Bento/responsive layout: new sources P04-02, P04-09, P04-10, P04-12. Q1 d2: hierarchy and feature grouping P04-02/12; Q3 d2: sections and popups P04-09/10. Cumulative answered 2/8, depth sum 4/32, corroborated 1/2.
- Temperature gauges/visualization: new sources P04-01, P04-17. Q2 d2: meaningful range/limits P04-01/17; Q5 d2: hide gauge for nonnumeric P04-01. Cumulative answered 2/8, depth sum 4/32, corroborated 1/2.
- Color/adaptive themes: new sources P04-07, P04-16, P04-17. Q1 d2: reserve severity colors P04-07/17; Q6 d2: text/shape alongside color P04-07; Q5 d3: contrast for light/dark focus rings P04-16 and computed contrast experiment. Cumulative answered 3/8, depth sum 7/32, corroborated 2/3.
- Mobile/tablet optimization: new sources P04-04, P04-09, P04-10. Q2 d2: coarse pointer target and wrapping CSS fixture; Q6 d3: AA threshold vs 44px project target P04-04 plus fixture; Q8 d3: 4-width fixture, not full app. Cumulative answered 3/8, depth sum 8/32, corroborated 1/3.
- Accessibility/reduced motion: new sources P04-03, P04-04, P04-05, P04-06, P04-07, P04-14, P04-15, P04-16. Q6 d3: focusable named region, inset focus P04-05/06/16; Q7 d3: actual Tab traversal and contrast fixture P04-14/16; Q8 d3: exact patch applies to controls and scroll regions; Q5 remains d2. Cumulative answered 7/8, depth sum 19/32, corroborated 5/7.
- Critical alerts/error-state UX: new sources P04-07, P04-08, P04-17. Q2 d2: actionable textual alarms P04-07/08; Q3 d2: textual plus colored boundary P04-07/17; Q6 d3: redundant status encoding and computed border contrast P04-07 plus fixture. Cumulative answered 3/8, depth sum 7/32, corroborated 2/3.
- Reddit/open-source community techniques: new sources P04-09, P04-10, P04-11, P04-18. Q1 d2: primary community threads P04-09/10; Q5 d2: version-sensitive CSS issue P04-11; Q8 d2: adapt compact grouping without importing framework P04-09/10/18. Cumulative answered 3/8, depth sum 6/32, corroborated 1/3.
- Scientific/industrial monitoring UX: new sources P04-07, P04-08, P04-12, P04-13, P04-17. Q2 d2: overview and drill-down P04-12/13; Q4 d2: quiet normal/strong abnormal distinction P04-07/17; Q6 d2: alarm text and severity cues P04-07/08. Cumulative answered 3/8, depth sum 6/32, corroborated 2/3.

| Domain | Previous % | Current % | Delta pp | Target | Sources | C | D | V | R | Maturity % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|Home Assistant design architecture|40.13|47.5|7.37|95|13|0.625|0.344|0.600|0|50|
|CSS animations/transitions|39.75|39.75|0|95|6|0.500|0.313|0.750|0|50|
|Micro-interactions/state transitions|22.38|43.75|21.37|95|8|0.625|0.406|0.600|0|75|
|Futuristic visual design|—|UNASSESSED|—|90|—|—|—|—|—|—|
|Glassmorphism/lighting/depth|—|UNASSESSED|—|90|—|—|—|—|—|—|
|Bento/responsive layout|—|22.75|—|95|4|0.250|0.125|0.500|0|25|
|Temperature gauges/visualization|—|20.75|—|95|2|0.250|0.125|0.500|0|25|
|Interactive charts/telemetry|—|UNASSESSED|—|95|—|—|—|—|—|—|
|Camera monitoring UI|—|UNASSESSED|—|95|—|—|—|—|—|—|
|Typography/hierarchy|—|UNASSESSED|—|90|—|—|—|—|—|—|
|Color/adaptive themes|—|30.08|—|90|3|0.375|0.219|0.667|0|50|
|Mobile/tablet optimization|—|24.04|—|95|3|0.375|0.250|0.333|0|75|
|Rendering performance/efficiency|24.42|24.42|0|95|4|0.375|0.219|0.333|0|25|
|Accessibility/reduced motion|33.75|61.04|27.29|95|13|0.875|0.594|0.714|0|75|
|Critical alerts/error-state UX|—|30.08|—|100|3|0.375|0.219|0.667|0|50|
|Google Apps Script compatibility|22.42|22.42|0|100|2|0.375|0.219|0.333|0|25|
|Reddit/open-source community techniques|—|23.79|—|90|4|0.375|0.188|0.333|0|25|
|Scientific/industrial monitoring UX|—|31.46|—|95|5|0.375|0.188|0.667|0|25|

Portfolio lower bound 23.43%; assessed mean 32.45%; 13/18 domains. E=min(1,sources/20). New assessments have no numerical previous delta. Rolling persisted 2 passes, 34 origins: official 13 (38.2%); GitHub implementation 4 (11.8%); engineering blog 6 (17.6%); Reddit 3 (8.8%); community 2 (5.9%); portfolio 2 (5.9%); academic 1 (2.9%); demo 3 (8.8%). Underrepresented code, academic and live-demo categories remain priorities.

### Engineering and validation
Commit 61f11841b5c717dcf80b11551c47343103227fdd: CSS-only alert boundaries, inset keyboard focus for segmented controls and scroll table, 44x44px minimum touch targets on coarse pointers, wrapping camera controls. Exact patch tested in a locally reconstructed isolated HTML/CSS fixture using Chromium 144.0.7559.96 and Playwright, synthetic content only, 360/768/1024/1440 CSS px × light/dark × fine/coarse pointer (16 cases, reduced motion enabled). Each passed document-width overflow, keyboard Tab focus/inset offset for first segment and table, warning border width/color; touch cases passed target dimensions. tinycss2 top-level parse passed. Full repository file could not be downloaded into sandbox (DNS unavailable), so fixture is not full-page browser proof. GitHub-side exact removal invariant and main HTML/script parity passed. Calculated focus contrast 4.46–8.71:1 on relevant backgrounds; warning/error 5.44–8.42:1. No live data, camera image, state simulation against actual JS, Android hardware, p95 frames, long tasks, or production Apps Script validation. Maturity 75 only for tested focus/touch aspects, not full domain compliance. No backend changes. Rollback: revert UI commit on review branch. Next: test full actual dashboard via approved local workflow with synthetic state matrix; inspect gauge semantics without assigning sign/units, validate camera freshness UI and mobile sticky header. Research gaps: actual frontend source code, human factors full text, and demos executed locally. No merge/deploy.
