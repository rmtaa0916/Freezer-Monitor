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


## Pass 05 — 2026-12-08, manual continuation

Baseline: main blob b33fb0b862a27909e82d24573bf4e2189765488e; branch blob 5f8f1d47aa19b76ed7a0672658fae00ecf6ac442; draft PR #1. 15 new evidence origins relative to the persisted ledger, seven categories, multiple independent publishers. Query families: snapshot/live semantics and caching; source-code implementations; numeric typography; industrial/dashboard hierarchy and human factors; CSS gradient/animation demos and failure/tradeoffs. Excluded inaccessible DOI WCAS-D-23-0107.1, ScienceDirect paper, three inaccessible Reddit pages and documentation mirrors. P05-04 and P05-01 are same HA publisher, not independent corroboration of the same claim. No new portfolio item; demo code inspected but external demos not executed. No convergence credit; meaningful new techniques continue.

### Evidence origins
- P05-01 | official | https://contributors.home-assistant.io/design/dashboards/picture-entity-card/ | Snapshot/live modes, state mapping and fit options; keep actual saved frame identity
- P05-02 | official | https://www.home-assistant.io/dashboards/glance | Compact sensor grouping and time since last change (not equivalent to capture time)
- P05-03 | official | https://grafana.com/docs/grafana/latest/visualizations/panels-visualizations/visualizations/state-timeline/ | Explicit timestamped states, null gaps, connect/disconnect policy; Grafana Play linked but not executed
- P05-04 | GitHub implementation | https://github.com/home-assistant/frontend/blob/dev/src/panels/lovelace/cards/hui-picture-glance-card.ts | Inspected implementation passing cameraView, stateImage, stateFilter and fitMode into hui-image; same HA origin as docs for corroboration
- P05-05 | GitHub implementation | https://github.com/sempervent/sci-fi-dashboard/blob/main/styles.css | Inspected CSS panel/chip gradients and animation; reject continuous sheen, blur, and invented telemetry; README not counted separately
- P05-06 | academic | https://red.library.usd.edu/diss-thesis/449/ | 2026 thesis repository abstract: spatial hierarchy and chartjunk research; full thesis not inspected
- P05-07 | official | https://rendata.nl/style-guide/docs/typography/ | Independent visualization style guide: numerals and scale hierarchy
- P05-08 | Reddit | https://www.reddit.com/r/homeassistant/comments/1rrs7vx/slow_loading_when_open_camera_view_dashboard/ | Anecdotal snapshot vs live subview load problems; not reproduced
- P05-09 | official | https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/Properties/font-variant-numeric | Numeric glyph spacing and lining figures; font support matters
- P05-10 | engineering blog | https://kevin-wiki.vercel.app/wiki/design/dashboard-design-system | Personal design guide: restrained weights, tabular digits and compact status labels; opinion, not empirical
- P05-11 | official | https://docs.cameraui.com/home-assistant/card | Snapshot default, explicit live mode and contain/cover tradeoffs
- P05-12 | demo | https://snapshotui.com/docs/components/typography | Component examples with independent semantic heading level and visual scale; code examples inspected, not executed
- P05-13 | academic | https://journals.sagepub.com/doi/full/10.1177/10711813261484494 | Proximity Compatibility study, 26 participants; reported faster task completion and orienting, map-dashboard context not freezer-specific
- P05-14 | community | https://community.home-assistant.io/t/why-is-my-picture-i-have-take-as-a-snapshot-from-my-camera-not-updating-on-my-dashboard/871715 | Community discussion of stale cached snapshot URLs; Coldwatch already uses fingerprint keyed base64, no cache change proposed
- P05-15 | demo | https://codepen.io/INM0RTAl/pen/NPGvjzd | HUD CSS actual code: continuous box-shadow alarm animations and filters; negative design example, not executed

### Cumulative scoring evidence (rubric v1, eight fixed questions/domain)
- Home Assistant design architecture: new origins P05-01, P05-02, P05-04, P05-11. Q3 depth 3→4? no; Q8 depth 2→3: compare snapshot and live modes, retain plain CSS/native camera card and no HA runtime. HA docs/code treated as one publisher for corroboration. Gap Q4 runtime costs. Cumulative answered 5/8, depth sum 12/32, independently corroborated 3/5 (rubric judgments; not empirical proof).
- CSS animations/transitions: new origins P05-05, P05-15. Q8 d3: 180ms one-cycle transform on decorative good-state marker, opt-in media query, static text and bad/warn states unchanged; exact fixture. P05-05/15 illustrate continuously animated alternative rejected; existing W1/W2/M1 corroborate motion constraints. Gap Q3 WAAPI vs CSS. Cumulative answered 5/8, depth sum 13/32, independently corroborated 4/5 (rubric judgments; not empirical proof).
- Micro-interactions/state transitions: new origins P05-05, P05-15. Q4 d3: a perpetually pulsing marker can imply live activity; static warning shape and bounded good-state transform avoid false liveness. P05-05/15 plus fixture and earlier A2. Gap Q5 interrupted transitions. Cumulative answered 6/8, depth sum 16/32, independently corroborated 4/6 (rubric judgments; not empirical proof).
- Futuristic visual design: new origins P05-05, P05-10, P05-06, P05-13, P05-15. Q1 d2: restrained visual grammar (P05-05/10); Q4 d3: proximity and cognitive work vs fictional telemetry (P05-06/13,05/15); Q8 d2: neutral readout panel and limited status motion in patch. Gap Q2 full coherent token system. Cumulative answered 3/8, depth sum 7/32, independently corroborated 2/3 (rubric judgments; not empirical proof).
- Glassmorphism/lighting/depth: new origins P05-05, P05-15. Q2 d3: CSS layered translucent surfaces vs opaque theme-token gradient (P05-05/15, local patch); Q3 d2: static gradient alternative to animated sheen; Q8 d2: apply only to reading panel with contrast endpoints. Gap Q7 real paint cost. Cumulative answered 3/8, depth sum 7/32, independently corroborated 1/3 (rubric judgments; not empirical proof).
- Bento/responsive layout: new origins P05-02, P05-13. Q1 depth 2→3: proximity compatibility supports grouped related measures, not extra cards (P05-13); compact grouped sensors P05-02. Gap Q6 reading/tab order. Cumulative answered 2/8, depth sum 5/32, independently corroborated 1/2 (rubric judgments; not empirical proof).
- Temperature gauges/visualization: new origins P05-03. Q1 d3: current repo exposes integer 0–99 advisory digits only; sign not verified; no unit/range invented; preserve numeric text, compare historical gaps (P05-03 and inspected render/usable contract). Gap Q6 accessible gauge alternative. Cumulative answered 3/8, depth sum 7/32, independently corroborated 1/3 (rubric judgments; not empirical proof).
- Interactive charts/telemetry: new origins P05-03. Q3 d2: state timeline versus measurement trace; Q5 d3: timestamped missing values as gaps rather than interpolated line, compare connect policy; existing chart has explicit gap note. Gap Q6 actual accessible chart keyboard review. Cumulative answered 2/8, depth sum 5/32, independently corroborated 0/2 (rubric judgments; not empirical proof).
- Camera monitoring UI: new origins P05-01, P05-02, P05-04, P05-08, P05-11, P05-14. Q1 d3: distinguish saved image, latest image, missing and previous; snapshot vs live modes P05-01/11 and current camera contract. Q2 d2: use actual capture/saved time, not last-change alone P05-02 plus current renderCamera. Q3 d2: contain vs cover, dialog versus streaming P05-01/04/11. Q4 d3: anecdotal load tradeoff P05-08 and documented snapshot modes P05-11, no streaming added. Q5 d3: cache-age discussion P05-14; existing fingerprint, failed-state labels retained, fixture exercises labels. Gap Q7 real decode overhead. Cumulative answered 5/8, depth sum 13/32, independently corroborated 3/5 (rubric judgments; not empirical proof).
- Typography/hierarchy: new origins P05-06, P05-07, P05-09, P05-10, P05-12, P05-13. Q1 d3: spatial hierarchy and task-relevant proximity P05-06/13; Q2 d2: shared type hierarchy P05-07/10/12; Q3 d3: lining and tabular numerals P05-07/09/10; Q5 d3: clamp/wrap on isolated 4-width fixture and inspected existing header. Gap Q6 full zoom/reflow. Cumulative answered 4/8, depth sum 11/32, independently corroborated 3/4 (rubric judgments; not empirical proof).
- Color/adaptive themes: new origins P05-05, P05-10. Q2 d3: theme-token gradient and state-specific chip; P05-05/10 plus prior P04-07 and computed contrast. Gap Q7 actual theme repaint measurement. Cumulative answered 4/8, depth sum 10/32, independently corroborated 3/4 (rubric judgments; not empirical proof).
- Mobile/tablet optimization: new origins none. No additional external qualifying sources assigned; fixture widths tested but not actual app. Cumulative answered 3/8, depth sum 8/32, independently corroborated 1/3 (rubric judgments; not empirical proof).
- Rendering performance/efficiency: new origins P05-05, P05-15. Q2 d3: avoid continuously animated shadows/filters (P05-05/15 code contrasted with W1); transform only decorative marker in fixture, no perf trace. Gap Q7 actual frame timing. Cumulative answered 4/8, depth sum 10/32, independently corroborated 2/4 (rubric judgments; not empirical proof).
- Accessibility/reduced motion: new origins none. No new checklist question closed; fixture verifies motion name disabled under reduce; earlier evidence retained. Cumulative answered 7/8, depth sum 19/32, independently corroborated 5/7 (rubric judgments; not empirical proof).
- Critical alerts/error-state UX: new origins P05-01, P05-11, P05-15. Q5 d3: separate stale/previous/missing snapshot and current reading unavailability; P05-01/11 plus current render; warning remains static instead of pulsing (P05-15 negative example). Gap Q7 actual logic state tests. Cumulative answered 4/8, depth sum 10/32, independently corroborated 3/4 (rubric judgments; not empirical proof).
- Reddit/open-source community techniques: new origins P05-04, P05-05, P05-08, P05-14. Q2 d2: inspect source implementation vs anecdotes; P05-04/05/08/14; no performance claims accepted from community. Gap Q4 maintenance/license review. Cumulative answered 4/8, depth sum 8/32, independently corroborated 1/4 (rubric judgments; not empirical proof).
- Scientific/industrial monitoring UX: new origins P05-06, P05-13. Q7 d3: study methods use task completion and orienting eye movements P05-13, knowledge-retention experiments P05-06 abstract; propose coldwatch-specific timed recognition tests, not yet performed. Gap Q5 monitoring loss study. Cumulative answered 4/8, depth sum 9/32, independently corroborated 3/4 (rubric judgments; not empirical proof).

| Domain | Previous % | Current % | Delta pp | Target | Sources | C | D | V | R | Maturity % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|Home Assistant design architecture|47.5|52.13|4.63|95|17|0.625|0.375|0.600|0|50|
|CSS animations/transitions|39.75|47.75|8|95|8|0.625|0.406|0.800|0|75|
|Micro-interactions/state transitions|43.75|52.08|8.33|95|10|0.750|0.500|0.667|0|75|
|Futuristic visual design|—|32.08|—|90|5|0.375|0.219|0.667|0|50|
|Glassmorphism/lighting/depth|—|22.42|—|90|2|0.375|0.219|0.333|0|50|
|Bento/responsive layout|22.75|25.38|2.63|95|6|0.250|0.156|0.500|0|25|
|Temperature gauges/visualization|20.75|23.42|2.67|95|3|0.375|0.219|0.333|0|50|
|Interactive charts/telemetry|—|10.38|—|95|1|0.250|0.156|0.000|0|25|
|Camera monitoring UI|—|41.75|—|95|6|0.625|0.406|0.600|0|75|
|Typography/hierarchy|—|40.38|—|90|6|0.500|0.344|0.750|0|75|
|Color/adaptive themes|30.08|38.75|8.67|90|5|0.500|0.313|0.750|0|50|
|Mobile/tablet optimization|24.04|24.04|0|95|3|0.375|0.250|0.333|0|75|
|Rendering performance/efficiency|24.42|34.75|10.33|95|6|0.500|0.313|0.500|0|25|
|Accessibility/reduced motion|61.04|61.04|0|95|13|0.875|0.594|0.714|0|75|
|Critical alerts/error-state UX|30.08|39.75|9.67|100|6|0.500|0.313|0.750|0|50|
|Google Apps Script compatibility|22.42|22.42|0|100|2|0.375|0.219|0.333|0|25|
|Reddit/open-source community techniques|23.79|30.5|6.71|90|8|0.500|0.250|0.250|0|25|
|Scientific/industrial monitoring UX|31.46|40.13|8.67|95|7|0.500|0.281|0.750|0|25|

Portfolio lower bound 35.51%; assessed mean 35.51%; 18/18 assessed. E=min(1,sources/20). Rolling three persisted passes, 49 origins: official 19 (38.8%); GitHub implementation 6 (12.2%); engineering blog 7 (14.3%); Reddit 4 (8.2%); community 3 (6.1%); portfolio 2 (4.1%); academic 3 (6.1%); demo 5 (10.2%). Target distribution remains 15/20/10/10/10/10/10/15 across official/code/blog/Reddit/community/portfolio/academic/demo. Prioritize underrepresented source code, portfolios, academic research and executed demos; official sources overrepresented. No high-saturation diversity gate reached.

### Engineering and validation
Commit 9f90ea9dacb9dfaa7583778a2a41abd67bfdeb11: CSS only; neutral theme gradient on readout, 72–112px clamp with lining/tabular numerals, 13px supporting labels, wrapping heading, camera-state pill with redundant circle/diamond shape and explicit original text. 180ms single-cycle transform only on good-state decorative marker, only prefers-reduced-motion:no-preference; no animation of numeric value or warning state, no implied live feed, no new dependencies. The good marker animation denotes styling state entry only, not each new image. Main HTML/JS byte parity and exact CSS removal check passed. Calculated readout contrast 4.78–8.71:1; badge 5.11–8.42:1. Chromium 144.0.7559.96/Playwright reconstructed isolated component fixture: 4 widths (360/768/1024/1440) × 2 themes × 2 motion preferences × 6 synthetic state combinations = 96/96; verified no fixture document overflow or badge clipping, visible badge, original text, tone-specific number color, animation eligibility and one iteration. tinycss2 top-level patch parse passed. Synthetic states manually assigned, not generated by actual healthFor/renderCamera; full page, Android, real performance/frame timing, camera image display, live Apps Script and full keyboard/assistive tech tests NOT performed. Direct GitHub raw download into sandbox DNS failed again. No production change. Rollback: revert UI commit on review branch. Next: full dashboard synthetic-state harness with approved local file retrieval; chart keyboard and gaps, actual state matrix and measured performance; deliberate static bento/metric refinement. No merge/deploy.


## Pass 06 — 2026-12-08, manual continuation

Baseline: main blob b33fb0b862a27909e82d24573bf4e2189765488e, development blob 2d71fb7347a5c6aeab46f8f8e202e9fe1d0717bd, existing draft PR #1 head 8c03831572a59c49ccbc00ad24ebb3e36011f229. 15 additional unique evidence items across seven categories and multiple publishers. Search families: SVG pointer/viewBox coordinate implementation; keyboard/chart accessibility; HA history/mini graph card community issues; academic missing-data visualization; touch/tooltip tradeoffs and interactive examples. Count MDN SVG guide once (getScreenCTM reference excluded as overlapping), Wiley paper once, D3 source modules separately for distinct techniques but same publisher, EU Highcharts example not independent of Highcharts implementation. Excluded inaccessible Reddit 1lmgiak/1i6cvtn, PubMed browser challenge, Wiley AutoVizuA11y page, raw GitHub pages and inaccessible mini-graph source. No external demo execution. New actionable discoveries: inverse coordinate transform; persistent non-overlapping readout; explicit native navigation controls; use Home/End/Escape; valid-only selected ring; skip repeated index updates; preserve native touch zoom/scroll. R=0 for all domains, no convergence claimed.

### Evidence origins
- P06-01 | official | https://developer.mozilla.org/en-US/docs/Web/SVG/Guides/Scripting | Inverse SVG screen matrix maps client coordinates through viewBox and scaling; inspected working code example
- P06-02 | official | https://www.highcharts.com/docs/accessibility/accessibility-module-feature-overview | Chart information region, keyboard navigation, data table, dynamic announcement and redundant symbols
- P06-03 | official | https://data.europa.eu/apps/data-visualisation-guide/accessible-interactive-data-visualisation | EU guide favors semantic controls and equivalent keyboard navigation; cites Highcharts demo (not independent corroboration of its features)
- P06-04 | academic | https://onlinelibrary.wiley.com/doi/full/10.1111/cgf.14833 | 2023 comparative analysis of 30 libraries and 9 tools, section 3.3.3 inspected: SVG/canvas keyboard differences and diverse accessibility patterns
- P06-05 | official | https://www.home-assistant.io/dashboards/history-graph/ | Graph supports unitless sensors and long-term aggregates; retain advisory digits and avoid undisclosed aggregation
- P06-06 | portfolio | https://www.dinil.app/crafts/interactive-line-chart | Design craft explains plot-aware pointer mapping, equivalent keyboard input, restrained area fill; demo page inspected, not executed
- P06-07 | demo | https://tradingview.github.io/lightweight-charts/plugin-demos/accessibility/ | Keyboard-focusable chart panes, shortcut hints and controlled live announcements; example page inspected, not executed
- P06-08 | community | https://community.home-assistant.io/t/history-graph-card-no-more-direct-link-to-entity-history/862041 | Anecdotal iOS tooltip dismissal issue and lost history navigation; not reproduced
- P06-09 | Reddit | https://www.reddit.com/r/homeassistant/comments/1qz5xti/graphs_not_working_since_202621/ | Anecdotal flat-line history regression after update; alternative recorder configuration discussion, root cause unverified
- P06-10 | demo | https://design.tollerud.dev/charts/ | Chart keyboard controls, Home/End and Escape, readout and accessible table; documentation inspected, demo not executed
- P06-11 | GitHub implementation | https://github.com/d3/d3-selection/blob/main/src/pointer.js | Actual source lines 218–227 use SVG point inverse CTM; independent implementation evidence
- P06-12 | GitHub implementation | https://github.com/d3/d3-shape/blob/main/src/line.js | Actual source lines 309–354 start/end line segments on defined predicate; same publisher as P06-11, different implementation question
- P06-13 | demo | https://mochart.org/guide/interaction | Pointer versus tap distinctions and equivalent keyboard controls; interactive documentation/code examples inspected, not executed
- P06-14 | academic | https://cmci.colorado.edu/visualab/MissingData/ | 2019 Song/Szafir research repository abstract and study data description: missing-data encodings and confidence/trend estimation; full paper not inspected
- P06-15 | official | https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/Properties/touch-action | Browser touch scrolling and pinch zoom default; no touch-action restriction introduced; distinct MDN technical question

### Cumulative scoring evidence (rubric v1, fixed eight questions/domain)
- Home Assistant design architecture: new origins P06-05, P06-08, P06-09. Existing Q3/5 evidence expanded by graph variants and community regression reports; no new checklist closure. Gap runtime cost. Cumulative answered 5/8, depth sum 12/32, independently corroborated 3/5 (provisional evidence rubric judgments).
- Micro-interactions/state transitions: new origins P06-06, P06-07, P06-10, P06-13. Q3 depth +1: pointer hover vs tap vs explicit keyboard controls and persistent non-overlay readout; P06-06/10/13 and fixture. Gap interruption handling. Cumulative answered 6/8, depth sum 17/32, independently corroborated 4/6 (provisional evidence rubric judgments).
- Futuristic visual design: new origins P06-06. Additional Q1 restrained gradients and hierarchy P06-06; no depth upgrade. Gap reusable design tokens. Cumulative answered 3/8, depth sum 7/32, independently corroborated 2/3 (provisional evidence rubric judgments).
- Glassmorphism/lighting/depth: new origins P06-06. Existing Q3 static restrained chart depth supported by portfolio design; no blur experiment. Gap paint cost. Cumulative answered 3/8, depth sum 7/32, independently corroborated 1/3 (provisional evidence rubric judgments).
- Temperature gauges/visualization: new origins P06-05, P06-12, P06-14. Q3 d3: raw digit trend versus gauge or aggregated history; P06-05/12/14 plus current graph. Preserve explicit missing observations; no signed temperatures. Gap gauge labels. Cumulative answered 4/8, depth sum 10/32, independently corroborated 2/4 (provisional evidence rubric judgments).
- Interactive charts/telemetry: new origins P06-01, P06-02, P06-03, P06-04, P06-05, P06-06, P06-07, P06-08, P06-09, P06-10, P06-11, P06-12, P06-13, P06-14, P06-15. Q2 d3: persistent readout vs overlay tooltip, native controls (P06-02/03/06/08). Q3 d3 (upgrade): line vs state timeline and unitless history (P05-03/P06-05/12). Q4 d2: Home Assistant aggregated history vs original raw digit chart P06-05; no new aggregation. Q5 d3 retained: missing values and time discontinuities remain gaps, source P06-12/14 and reproducible test. Q6 d3: keyboard, tap, native controls, compare accessible table and interactive navigation P06-02/03/04/07/10; fixture passes, screen reader not tested. Q8 d3: corrected inverse CTM mapping P06-01/11 plus fixture, persistent readout and point ring. Corroborated Q2, Q5, Q6, Q8. Gap Q1 operational trend questions and Q7 large dataset profiling. 75 maturity for tested chart inspection aspects only, not entire domain. Cumulative answered 6/8, depth sum 17/32, independently corroborated 4/6 (provisional evidence rubric judgments).
- Mobile/tablet optimization: new origins P06-13, P06-15. Q1 d3: tap selection versus hover; preserve native zoom/scroll with no gesture interception, P06-13/15 and fixture. Gap real Android hardware and orientation. Cumulative answered 4/8, depth sum 11/32, independently corroborated 2/4 (provisional evidence rubric judgments).
- Rendering performance/efficiency: new origins P06-01, P06-11. Robust pointer transform source inspected, skip redundant same-point DOM rebuild; no measured rendering trace or large-data result, no depth increase. Cumulative answered 4/8, depth sum 10/32, independently corroborated 2/4 (provisional evidence rubric judgments).
- Accessibility/reduced motion: new origins P06-02, P06-03, P06-04, P06-07, P06-10, P06-15. Q6 depth +1: native chart buttons, keyboard navigation and data-table alternatives, P06-02/03/04/07/10 and browser fixture; no screen reader test. Gap motion/contrast tradeoff. Cumulative answered 7/8, depth sum 20/32, independently corroborated 5/7 (provisional evidence rubric judgments).
- Critical alerts/error-state UX: new origins P06-12, P06-14. Q5 supporting missing-data evidence; existing gap logic unchanged; no new full state matrix. Gap Q7 actual health state tests. Cumulative answered 4/8, depth sum 10/32, independently corroborated 3/4 (provisional evidence rubric judgments).
- Reddit/open-source community techniques: new origins P06-08, P06-09, P06-11, P06-12. Q2 depth +1: contrast community anecdote with actual source code and local reproduction; corroboration of inverse mapping by MDN plus D3 (independent publishers). Gap license/maintenance. Cumulative answered 4/8, depth sum 9/32, independently corroborated 2/4 (provisional evidence rubric judgments).
- Scientific/industrial monitoring UX: new origins P06-04, P06-14. Q5 d2: explicitly represent missing data rather than invent a value; academic study repository describes effects on perceived quality and trend estimates, source P06-14 and current gap behavior. Gap operational recognition task. Cumulative answered 5/8, depth sum 11/32, independently corroborated 3/5 (provisional evidence rubric judgments).

| Domain | Previous % | Current % | Delta pp | Target | Sources | C | D | V | R | Maturity % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|Home Assistant design architecture|52.13|55.13|3|95|20|0.625|0.375|0.600|0|50|
|CSS animations/transitions|47.75|47.75|0|95|8|0.625|0.406|0.800|0|75|
|Micro-interactions/state transitions|52.08|56.71|4.63|95|14|0.750|0.531|0.667|0|75|
|Futuristic visual design|32.08|33.08|1|90|6|0.375|0.219|0.667|0|50|
|Glassmorphism/lighting/depth|22.42|23.42|1|90|3|0.375|0.219|0.333|0|50|
|Bento/responsive layout|25.38|25.38|0|95|6|0.250|0.156|0.500|0|25|
|Temperature gauges/visualization|23.42|34.75|11.33|95|6|0.500|0.313|0.500|0|50|
|Interactive charts/telemetry|10.38|58.71|48.33|95|16|0.750|0.531|0.667|0|75|
|Camera monitoring UI|41.75|41.75|0|95|6|0.625|0.406|0.600|0|75|
|Typography/hierarchy|40.38|40.38|0|90|6|0.500|0.344|0.750|0|75|
|Color/adaptive themes|38.75|38.75|0|90|5|0.500|0.313|0.750|0|50|
|Mobile/tablet optimization|24.04|34.38|10.34|95|5|0.500|0.344|0.500|0|75|
|Rendering performance/efficiency|34.75|36.75|2|95|8|0.500|0.313|0.500|0|25|
|Accessibility/reduced motion|61.04|67.66|6.62|95|19|0.875|0.625|0.714|0|75|
|Critical alerts/error-state UX|39.75|41.75|2|100|8|0.500|0.313|0.750|0|50|
|Google Apps Script compatibility|22.42|22.42|0|100|2|0.375|0.219|0.333|0|25|
|Reddit/open-source community techniques|30.5|40.13|9.63|90|12|0.500|0.281|0.500|0|25|
|Scientific/industrial monitoring UX|40.13|43.5|3.37|95|9|0.625|0.344|0.600|0|25|

Portfolio lower bound and assessed mean 41.24%, 18/18 assessed. E=min(1,sources/20). Rolling four persisted passes, 64 origins: official 24 (37.5%); GitHub implementation 8 (12.5%); engineering blog 7 (10.9%); Reddit 5 (7.8%); community 4 (6.3%); portfolio 3 (4.7%); academic 5 (7.8%); demo 8 (12.5%). Categories target 15/20/10/10/10/10/10/15 (official/code/blog/Reddit/community/portfolio/academic/demo). Official documentation still overrepresented; code, design portfolios and live demos underrepresented. Academic sources include abstract/repository level evidence, not all full text. No high-saturation gate reached.

### Engineering and validation
Commit 888ccf2688cd2ee209f59228615e8a800c75269b. Scoped chart UI: gradient, persistent readout, Previous/Next native controls, Home/End/Escape keyboard support, tap selection, inverse SVG transformation coordinate mapping, selected valid-point ring, avoid duplicate selected-point updates, no floating tooltip. Existing chart range, row inclusion, threshold, plotting, gap cutoff (450000 ms), series and non-chart script byte parity checked against main; reversible replacement anchors checked; no added network/dependencies. Tested exact chart-drawing function and new chart functions in reconstructed isolated fixture with synthetic rows, original usable predicate and simplified fixture formatting/layout. Chromium 144.0.7559.96, Playwright; 4 widths × 2 themes × 2 input modes × 3 data states (mixed/only unavailable/empty) = 48/48. In mixed mode six rows: 82,81,null,79,80,83, final point separated by 15 min; path three M segments; unavailable-only path empty. All 128 selected-point checks selected intended index by actual pointer movement or touch tap; old ratio mapping had >0.5 SVG-unit discrepancies on 128 checks, maximum 13.91 units (coordinate error, not count of wrong reading selections). Tested Home/ArrowRight/End/Escape, Prev/Next clamping, cursor cleared, only valid rows receive ring, empty state disables buttons, 44px coarse targets, no fixture document overflow or uncaught page errors. Node --check passed new chart code and extracted chart render; tinycss2 top-level patch parse passed. Full dashboard not loaded; no screen reader, actual Android, live Apps Script/camera or full monitoring state matrix tests. No frame timings or long-task trace. Production unchanged. Rollback: revert 888ccf2 on review branch. Remaining issue: chart selection resets on existing periodic re-render; next pass may preserve selected timestamp if still in range without altering data acquisition. Other priorities: full dashboard synthetic fixture, SVG large-data performance, responsive bento layout and visual depth. No merge/deploy.


## Pass 07 — 2026-12-08, manual continuation

Baseline: main blob b33fb0b862a27909e82d24573bf4e2189765488e, branch blob 3e4c4d2e7535197c026adbd99e56bd49d97b5b36, draft PR #1 prior head d245d802fb31902392764bd63dd1a66c03d2c485. 13 qualifying new origins, seven categories. Query families: HA section responsive layout; CSS grid implementation and working examples; glass depth and cost/contrast; update/selection identity in rolling charts; academic layout order and visual search; bento portfolios and community tablet issues. Dedup academic companion site and repositories of the same paper; uPlot code and legend docs one origin, Keerti README and source CSS one origin, Rachel Andrew explanation and linked demo one origin. Excluded inaccessible Taylor & Francis paper, Reddit iPad column discussion and Every Layout page. Stormsys README only, no plugin execution; external demo not executed. New techniques: same document/visual reading order, stacked tablet panels at <=900px, opaque layered metric surfaces, timestamp-keyed selection restoration, skip identical readout announcements, clear ambiguous or expired selection. R=0: meaningful novelty remains.

### Evidence origins
- P07-01 | official | https://www.home-assistant.io/dashboards/sections/ | Section width and max-column behavior; adapt layout without changing card content.
- P07-02 | academic | https://www.mdpi.com/1424-8220/24/18/5966 | 2024 eye-tracking study: effects of ordered layout and core-chart position on visual search; full-text sections inspected, freezer-specific effects untested.
- P07-03 | academic | https://eprints.gla.ac.uk/281864/ | Peer-reviewed dashboard pattern study abstract: review of 144 dashboards and 23-person workshop; companion site consulted, counted once.
- P07-04 | portfolio | https://apollostudio.design/work/bento-grid-analytics-for-internal-dashboard | 2025 bento analytics case study, dark aesthetic and KPI grouping; page inspected, images not independently evaluated.
- P07-05 | engineering blog | https://builder.aws.com/content/3JaXfmBTrdpdUBM2DOQFfpzJriU/building-an-apple-style-liquid-glass-ui-for-a-business-dashboard | Layered glass recipe and reported light-mode washout, higher-opacity remedy; no device benchmark reproduced.
- P07-06 | official | https://developer.chrome.com/docs/modern-web-guidance/guides/css/css-layout | Responsive grid sizing, definite container widths, named areas and subgrid fallback.
- P07-07 | official | https://developer.mozilla.org/en-US/docs/Learn_web_development/Core/CSS_layout/Grids | minmax and auto-fit mechanics with code examples; avoid rigid minimums in narrow cards.
- P07-08 | GitHub implementation | https://github.com/leeoniya/uPlot/blob/master/demos/stream-data.html | Actual sliding-window and growing-array update code; companion legend-selection docs considered within same origin. Positional indices shift; use unique timestamp identity in Coldwatch.
- P07-09 | Reddit | https://www.reddit.com/r/homeassistant/comments/1r1xuh0/dashboard_that_automatically_adjusts_based_on/ | Community discussion on smaller sections and screen-specific layout; anecdotal, reject hiding important monitoring information.
- P07-10 | demo | https://gridbyexample.com/examples/example28/ | Rachel Andrew's working minmax/auto-fill example, code description and full-page link inspected, external demo not executed.
- P07-11 | official | https://www.w3.org/WAI/WCAG22/Understanding/meaningful-sequence.html | Programmatically meaningful reading sequence; CSS visual ordering alone may differ, especially for assistive presentation.
- P07-12 | GitHub implementation | https://github.com/Keerti514/responsive-css-dashboard/blob/main/style.css | Actual CSS token definitions, responsive shell and glass backdrop recipe; avoid blanket overflow:hidden and expensive blur as safety fixes.
- P07-13 | GitHub implementation | https://github.com/Stormsys/sections-grid-layout | README configuration examples: named areas and breakpoints, alpha status and MIT license; actual engine not tested, no dependency adopted.

### Cumulative scoring evidence (rubric v1; fixed eight questions/domain)
- Home Assistant design architecture: new origins P07-01, P07-09, P07-13. Q4 d2: built-in sections versus extra custom layout plugin; alpha dependencies and scope documented, no plugin adopted (01/13). Gap Q6 accessibility within HA runtime. Cumulative answered 6/8, depth sum 14/32, independently corroborated 4/6 (provisional rubric judgments).
- Micro-interactions/state transitions: new origins P07-08. Q5 d3: selection interruption by redraw, timestamp identity versus array index, duplicate/missing timestamp clears; uPlot update example plus exact helper experiment. Gap Q7 actual redraw cost. Cumulative answered 7/8, depth sum 20/32, independently corroborated 5/7 (provisional rubric judgments).
- Futuristic visual design: new origins P07-02, P07-04, P07-05, P07-12. Q2 d3: token-based card spacing and opaque depth hierarchy versus blur-heavy effect; portfolio and source CSS compared to restrained implemented palette. Gap Q6 accessible futuristic styling. Cumulative answered 4/8, depth sum 10/32, independently corroborated 3/4 (provisional rubric judgments).
- Glassmorphism/lighting/depth: new origins P07-05, P07-12. Q5 d3: reported pale low-opacity light surfaces versus opaque gradient and controlled highlight; computed contrast plus fixture. Gap Q7 actual GPU paint cost. Cumulative answered 4/8, depth sum 10/32, independently corroborated 2/4 (provisional rubric judgments).
- Bento/responsive layout: new origins P07-01, P07-02, P07-03, P07-06, P07-07, P07-09, P07-10, P07-11, P07-12, P07-13. Q2 d3: minmax/flexible tracks versus rigid tracks (06/07/10). Q4 d2: consistent primary-to-secondary reading order instead of visual reordering (02/03/11). Q5 d2: avoid rigid minimums and hiding overflow; reconstructed grid checked. Q6 d3: source order aligns with visual order (11, DOM section byte-preservation and fixture). Q8 d3: choose stacked main panels through 900px and 2-column metrics, then two primary/4 metric columns; four widths × two themes fixture (06/07/12). Q1 and Q3 retained. Gap Q7 actual full-app performance. Cumulative answered 7/8, depth sum 18/32, independently corroborated 4/7 (provisional rubric judgments).
- Interactive charts/telemetry: new origins P07-08. Q8 supporting source and timestamp restore helper test; no new checklist closure, no browser redraw regression claim. Gap Q7 large-data profiling. Cumulative answered 6/8, depth sum 17/32, independently corroborated 4/6 (provisional rubric judgments).
- Color/adaptive themes: new origins P07-05, P07-12. Additional evidence for Q2: static opaque gradients preserve theme text contrast, 12 calculated endpoint combinations; no new checklist closure. Gap Q7 repaint cost. Cumulative answered 4/8, depth sum 10/32, independently corroborated 3/4 (provisional rubric judgments).
- Mobile/tablet optimization: new origins P07-01, P07-06, P07-07, P07-09, P07-12, P07-13. Q3 d3: stacked vs side-by-side layouts by available width and fixed two/four metric columns; responsive fixture at four widths. Gap Q7 actual Android hardware. Cumulative answered 5/8, depth sum 14/32, independently corroborated 3/5 (provisional rubric judgments).
- Accessibility/reduced motion: new origins P07-11. Additional meaningful-sequence evidence; document order verified, no actual screen reader or full tab order. Gap Q4 accessibility tradeoffs. Cumulative answered 7/8, depth sum 20/32, independently corroborated 5/7 (provisional rubric judgments).
- Reddit/open-source community techniques: new origins P07-09, P07-12, P07-13. Q4 d2: custom plugin alpha and MIT terms documented; avoid importing untested package. Gap Q7 reproduce community performance. Cumulative answered 5/8, depth sum 11/32, independently corroborated 2/5 (provisional rubric judgments).
- Scientific/industrial monitoring UX: new origins P07-02, P07-03, P07-04. Q1 d3: prioritize core operational reading and related context; eye-tracking study and pattern review inform layout, not freezer-specific validation. Gap Q8 user study for freezer dashboard. Cumulative answered 6/8, depth sum 14/32, independently corroborated 4/6 (provisional rubric judgments).

| Domain | Previous % | Current % | Delta pp | Target | Sources | C | D | V | R | Maturity % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|Home Assistant design architecture|55.13|60.83|5.7|95|23|0.750|0.438|0.667|0|50|
|CSS animations/transitions|47.75|47.75|0|95|8|0.625|0.406|0.800|0|75|
|Micro-interactions/state transitions|56.71|63.66|6.95|95|15|0.875|0.625|0.714|0|75|
|Futuristic visual design|33.08|43.75|10.67|90|10|0.500|0.313|0.750|0|50|
|Glassmorphism/lighting/depth|23.42|33.75|10.33|90|5|0.500|0.313|0.500|0|50|
|Bento/responsive layout|25.38|60.55|35.17|95|16|0.875|0.563|0.571|0|75|
|Temperature gauges/visualization|34.75|34.75|0|95|6|0.500|0.313|0.500|0|50|
|Interactive charts/telemetry|58.71|59.71|1|95|17|0.750|0.531|0.667|0|75|
|Camera monitoring UI|41.75|41.75|0|95|6|0.625|0.406|0.600|0|75|
|Typography/hierarchy|40.38|40.38|0|90|6|0.500|0.344|0.750|0|75|
|Color/adaptive themes|38.75|40.75|2|90|7|0.500|0.313|0.750|0|50|
|Mobile/tablet optimization|34.38|47.38|13|95|11|0.625|0.438|0.600|0|75|
|Rendering performance/efficiency|36.75|36.75|0|95|8|0.500|0.313|0.500|0|25|
|Accessibility/reduced motion|67.66|68.66|1|95|20|0.875|0.625|0.714|0|75|
|Critical alerts/error-state UX|41.75|41.75|0|100|8|0.500|0.313|0.750|0|50|
|Google Apps Script compatibility|22.42|22.42|0|100|2|0.375|0.219|0.333|0|25|
|Reddit/open-source community techniques|40.13|45.5|5.37|90|15|0.625|0.344|0.400|0|25|
|Scientific/industrial monitoring UX|43.5|52.83|9.33|95|12|0.750|0.438|0.667|0|25|

Portfolio lower bound and assessed mean 46.83%, 18/18 assessed. E=min(1,sources/20). Rolling five persisted passes, 77 evidence origins: official 28 (36.4%); GitHub implementation 11 (14.3%); engineering blog 8 (10.4%); Reddit 6 (7.8%); community 4 (5.2%); portfolio 4 (5.2%); academic 7 (9.1%); demo 9 (11.7%). Targets 15/20/10/10/10/10/10/15 across official/code/blog/Reddit/community/portfolio/academic/demo. Official documentation remains overrepresented; more actual code, other community, portfolios, and executed demos needed. No high-saturation gate achieved.

### Engineering and validation
Commit 74a7559e4610be7c54b3e1b0a16eed98ebad907f. CSS: reading-first layout, primary and analysis panels stack at <=900px, 2 metric columns at <=900px, desktop 2 panels and 4 metrics, shared gaps, opaque adaptive main/metric gradients and subtle inset highlights. Move existing hero section before camera in DOM, byte-identical section bodies, same element IDs. Chart: uniqueChartIndex matches finite timestamp only if unique in old and new window; restore selection after plotting, otherwise clear to summary; no intermediate summary flash and no identical text writes; refreshed row value comes from new chartRows, not previous cached value. No plot, threshold, gap, acquisition, auth or camera JS changes. Inverse patch and non-chart script byte parity with main verified; plot body identical. Actual browser test of isolated reconstructed layout, Chromium 144.0.7559.96 / Playwright, 4 widths × 2 themes = 8/8; checked document overflow, primary panel and analysis track counts, metric columns, source/visual reading order, gradient and computed shadow. CSS top-level tinycss2 parse passed. Exact uniqueChartIndex helper tested 12 cases in JS isolate: append, window slide, insertion, missing timestamp, duplicates old/new, cleared selection, empty, zero, reordering, non-finite, single row. These are helper tests, not actual browser chart redraw tests. Calculated foreground/background endpoint contrast minimum 5.19:1, maximum 15.90:1. Full repo download into sandbox still DNS blocked; full dashboard, physical Android, live Apps Script/camera, screen reader, keyboard order in actual app, p95 frame time and long tasks NOT tested. Maturity 75 on bento refers only to tested layout aspects. No merge/deployment. Rollback revert 74a7559 on review branch. Next: obtain full HTML safely through authorized route, actual synthetic health/state matrix and chart refresh integration, mobile header/overflow, chart performance; expand practical source and portfolio research.


## Pass 08 — 2026-12-08, manual continuation

Baseline main blob b33fb0b862a27909e82d24573bf4e2189765488e; branch blob fcdc861ce60f311a44ffd26d44e30ba2b91e274b; PR #1 prior head f78ecb7eeb400bb1f8537f1dfe45c3037992d09f. Twelve new URL-deduplicated evidence items across six categories and independent publishers. Query families: Apps Script async API and performance; high-frequency input and rAF implementation; Home Assistant graph source and regression reports; SVG/Canvas academic and interactive benchmarks. Excluded mirrors/parameter variants, prior ledger URLs, and inaccessible PMC8402270 browser challenge. HA source and related HA documents not independent origins for the same claim; Google docs one publisher. README-only descriptions not treated as executed tests. External benchmarks not executed, poster abstract only. No new Reddit or portfolio origin. New techniques: latest-pointer-per-frame queue, cancellation on redraw/immediate actions/pointer exit, skip pending callback if document hidden; evaluate rendering vs data pipeline separately; retain raw data. R=0 for all domains; meaningful novelty remains.

### Evidence origins
- P08-01 | official | https://developers.google.com/apps-script/guides/html/communication | Client async responses may arrive out of order; callbacks, parameter constraints and concurrent call limit. Existing acquisition ticket/timeout unchanged.
- P08-02 | official | https://developers.google.com/apps-script/guides/support/best-practices | Avoid repeated short remote calls and unnecessary libraries, distinguishes server/API cost from client rendering. No backend modification.
- P08-03 | GitHub implementation | https://github.com/home-assistant/frontend/blob/dev/src/panels/lovelace/cards/hui-history-graph-card.ts | Inspected actual _redrawGraph/_setRedrawTimer and cleanup source; periodic axis redraw distinct from history subscription.
- P08-04 | GitHub implementation | https://github.com/stryczekk/long-term-chart-card | README describes fake hass browser harness and out-of-order/failed response, range and detach tests; actual test files not executed.
- P08-05 | community | https://community.home-assistant.io/t/graphs-performance-poor-in-2025-2/842821 | User reports Android history graph slowdown, statistics workaround; no causal proof, do not aggregate advisory values.
- P08-06 | engineering blog | https://nolanlawson.com/2019/08/11/high-performance-input-handling-on-the-web/ | Coalesce latest pointer position per animation frame; discusses read/write phases and layout thrash; code example inspected.
- P08-07 | official | https://developer.mozilla.org/en-US/docs/Learn_web_development/Extensions/Performance/JavaScript | Reduce DOM manipulation, batch updates, animation-frame scheduling and event costs.
- P08-08 | demo | https://qip.dev/svg-dom-update-benchmark | Interactive benchmark compares tree replacement, morphing and React updates, discusses timing fairness; page inspected, not executed.
- P08-09 | GitHub implementation | https://github.com/ChrisWhealy/svg-dom/blob/main/docs/design_notes/performance.md | Code-oriented design notes discuss allocation and DOM writes at hardware polling rate; coalesce before paint.
- P08-10 | academic | https://tom-horak.de/publications/2018/graph-performance/ | IEEE VIS 2018 poster abstract: SVG/Canvas similar in tested tree scenario, slowdown at about 10k elements. Not a Coldwatch benchmark.
- P08-11 | demo | https://www.canvasxpress.org/benchmarks.html | Vendor benchmark distinguishes decimated and full-fidelity scatter, rendering versus pipeline cost; external benchmark not executed.
- P08-12 | GitHub implementation | https://github.com/KipK/a-better-history-card | README: display downsampling and point markers preserve retained curve points; do not adopt downsampling without validating semantics.

### Cumulative scoring evidence (rubric v1; fixed eight questions/domain)
- Home Assistant design architecture: new origins P08-03, P08-04, P08-05, P08-12. Q7 d3: compare periodic axis redraw, raw history and display downsampling; actual HA source and component README, community reports not causal evidence. No imported library. Gap HA-specific accessibility. Cumulative answered 7/8, depth sum 17/32, independently corroborated 4/7 (provisional rubric judgment).
- CSS animations/transitions: new origins P08-06, P08-07, P08-09. Q3 d3: rAF input scheduling vs immediate events/timers, latest-event policy; not a CSS/WAAPI animation benchmark. Reproducible isolated test corroborates input batching. Gap animation failure modes. Cumulative answered 6/8, depth sum 16/32, independently corroborated 5/6 (provisional rubric judgment).
- Micro-interactions/state transitions: new origins P08-06, P08-07, P08-09. Q7 d3: coalesce hover, cancel stale callback before immediate input and redraw, preserve existing selection identity. Exact handler fixture tested cancellation. No claim of full lifecycle integration. Cumulative answered 8/8, depth sum 23/32, independently corroborated 6/8 (provisional rubric judgment).
- Temperature gauges/visualization: new origins P08-10, P08-11, P08-12. Additional Q3 evidence for SVG vs Canvas and decimation tradeoffs; no new checklist closure, no data discarded. Cumulative answered 4/8, depth sum 10/32, independently corroborated 2/4 (provisional rubric judgment).
- Interactive charts/telemetry: new origins P08-03, P08-04, P08-05, P08-06, P08-08, P08-10, P08-11, P08-12. Q7 d3: chart benchmark tradeoffs, 1000-row stress fixture measures 240 input events before/after coalescing, no actual large-data chart-render or p95 trace. Gap operational trend question. Cumulative answered 7/8, depth sum 20/32, independently corroborated 5/7 (provisional rubric judgment).
- Mobile/tablet optimization: new origins P08-05, P08-06. Community Android performance anecdote and frame-based input strategy add evidence; no hardware test or question closure. Cumulative answered 5/8, depth sum 14/32, independently corroborated 3/5 (provisional rubric judgment).
- Rendering performance/efficiency: new origins P08-03, P08-06, P08-07, P08-08, P08-09, P08-10, P08-11, P08-12. Q5 d3: event handler churn and synthetic stress timing, distinguish dispatch from deferred work. Q7 d3: independent benchmark methods and local 1000-row case, actual p95 frame trace unmeasured; no claim of animation compliance. Implementation maturity applies only to tested coalescing aspect; gap layer/memory tradeoffs and full app benchmark. Cumulative answered 6/8, depth sum 16/32, independently corroborated 4/6 (provisional rubric judgment).
- Google Apps Script compatibility: new origins P08-01, P08-02. Q3 d3: native APIs avoid external chart libraries and repeated backend calls, current patch adds zero calls. Q8 d3: existing acquisition/ticket/error handlers stay unchanged; verified non-chart content equality with prior branch. Both Google docs same publisher; reproducible invariant supports Q8, not live deployment. Cumulative answered 5/8, depth sum 13/32, independently corroborated 2/5 (provisional rubric judgment).
- Reddit/open-source community techniques: new origins P08-03, P08-04, P08-05, P08-09, P08-12. Q2 depth +1: distinguish inspected HA source, README test descriptions and unverified community reports; no new maintenance/performance closure. Cumulative answered 5/8, depth sum 12/32, independently corroborated 2/5 (provisional rubric judgment).

| Domain | Previous % | Current % | Delta pp | Target | Sources | C | D | V | R | Maturity % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|Home Assistant design architecture|60.83|63.93|3.1|95|27|0.875|0.531|0.571|0|50|
|CSS animations/transitions|47.75|56.42|8.67|95|11|0.750|0.500|0.833|0|75|
|Micro-interactions/state transitions|63.66|72.38|8.72|95|18|1.000|0.719|0.750|0|75|
|Futuristic visual design|43.75|43.75|0|90|10|0.500|0.313|0.750|0|50|
|Glassmorphism/lighting/depth|33.75|33.75|0|90|5|0.500|0.313|0.500|0|50|
|Bento/responsive layout|60.55|60.55|0|95|16|0.875|0.563|0.571|0|75|
|Temperature gauges/visualization|34.75|37.75|3|95|9|0.500|0.313|0.500|0|50|
|Interactive charts/telemetry|59.71|68.66|8.95|95|25|0.875|0.625|0.714|0|75|
|Camera monitoring UI|41.75|41.75|0|95|6|0.625|0.406|0.600|0|75|
|Typography/hierarchy|40.38|40.38|0|90|6|0.500|0.344|0.750|0|75|
|Color/adaptive themes|40.75|40.75|0|90|7|0.500|0.313|0.750|0|50|
|Mobile/tablet optimization|47.38|49.38|2|95|13|0.625|0.438|0.600|0|75|
|Rendering performance/efficiency|36.75|58.08|21.33|95|16|0.750|0.500|0.667|0|75|
|Accessibility/reduced motion|68.66|68.66|0|95|20|0.875|0.625|0.714|0|75|
|Critical alerts/error-state UX|41.75|41.75|0|100|8|0.500|0.313|0.750|0|50|
|Google Apps Script compatibility|22.42|35.75|13.33|100|4|0.625|0.406|0.400|0|25|
|Reddit/open-source community techniques|45.5|51.13|5.63|90|20|0.625|0.375|0.400|0|25|
|Scientific/industrial monitoring UX|52.83|52.83|0|95|12|0.750|0.438|0.667|0|25|

Portfolio coverage and assessed mean 50.98%, 18/18 assessed. E=min(1,sources/20). Rolling six persisted passes, 89 origins: official 31 (34.8%); GitHub implementation 15 (16.9%); engineering blog 9 (10.1%); Reddit 6 (6.7%); community 5 (5.6%); portfolio 4 (4.5%); academic 8 (9.0%); demo 11 (12.4%). Targets 15/20/10/10/10/10/10/15 across official/code/blog/Reddit/community/portfolio/academic/demo. Official docs overrepresented; especially prioritize portfolios, independent community and executed demonstrations. No high-saturation gates met.

### Engineering and validation
Commit 87905a1d2e7b25be867a8073756afb90e027414a. Only chart interaction JS changed: latest non-touch movement queued in requestAnimationFrame, click and keyboard/button navigation remain immediate; cancel pending pointer on redraw, selection clear, pointerleave and pointercancel, skip callback if document hidden. No new external resources, acquisition or monitoring changes. Inverse patch, non-chart byte parity with prior branch, original plot body parity with main and unchanged pointer coordinate-mapping function verified. Browser fixture in Chromium 144.0.7559.96/Playwright used exact queue/handler code and original pointer-mapping function with an instrumented call counter; simplified SVG markup, synthetic 1,000 rows and stubbed inspectPoint, redraw and keyboard handlers. 4 widths (360/768/1024/1440) × 2 versions × 5 bursts = 40/40; each 240 dispatched mouse moves in one synchronous burst, final selected index 717, original 240 mapping calls vs revised 1 after two frame waits. 24/24 cancellation/priority cases (6 actions × 4 widths), including click, redraw, Escape, pointerleave/cancel and Previous. Click allows ±2 indices for integer client-coordinate rounding at dense 1000-point scale. Initial harness redeclaration failure fixed by fresh page per version; initial exact click expectation relaxed for coordinate rounding, no claim of exact click precision beyond existing mapping. Median synchronous dispatch ms old/new: 360px 22.4/2.4; 768px 23.4/2.4; 1024px 23.1/2.6; 1440px 24.0/1.7. Dispatch timing excludes deferred callback and actual plot/paint, so no whole-UI speedup claim. No real pointer-event rate, p95 frame intervals, long-task trace, physical Android, screen reader, real data or live Apps Script integration tested. Direct raw GitHub download failed DNS again; actual full dashboard not loaded. No major visual revision this pass; rendering reliability prioritized. Rollback revert 87905a1 on review branch. Next: obtain actual file via approved connector-to-local workflow, run full synthetic bridge/state matrix and measure p95 frame/long tasks; improve visually cohesive surfaces after validation. No production merge/deploy.


## Pass 09 — 2026-12-08, multilayer continuation

Baseline main blob b33fb0b862a27909e82d24573bf4e2189765488e, branch blob ead577e57b7e158f92750e4c9cdb1ad9e5c89760, draft PR #1 prior head 0b2dc6865ad333d3f953a681dfb4943f46034a15. Fifteen new URL-deduplicated origins across eight categories. Query families: HA gradient/glass themes; community theme usability and low-end tablet performance; reduced transparency and forced colors implementations; dashboard case studies and glass demo tradeoffs; control-room alert encoding academic research. Count drmogie repository README and YAML once; exclude inaccessible Reddit 1p85eue, previous ICIS paper duplicate, search-only snippets and derivative theme reports. External demos not executed; repository README-only evidence explicitly qualified. New techniques: coordinated top-edge lighting, opaque data surfaces, state-specific hero border, forced-color selection and chip borders, optional reduced-transparency simplification; exact health function state test. No new recurring animation. R=0 across all domains.

### Evidence origins
- P09-01 | GitHub implementation | https://github.com/kjanko/lumina-homeassistant-theme | README describes coordinated palette, upper-left light, state edge and common glass cards; dependencies noted, actual theme not executed.
- P09-02 | GitHub implementation | https://github.com/drmogie/ha-transparent-theme | README and actual themes/ha-transparent-theme.yaml inspected via GitHub connector (blob f78084a9f8177057745dfb6c650fe13cb336e3c5): separate transparent card token from opaque menu/dialog tokens; preserve theme modes.
- P09-03 | GitHub implementation | https://github.com/mycrouch/gradient-themes | README describes separate light/dark gradients and shared --card-gradient variable; no device performance proof.
- P09-04 | Reddit | https://www.reddit.com/r/homeassistant/comments/1qpomlg/dashboard_update_dark_mode_light_mode_and_more/ | Community author describes reworking chip/button color logic for both themes; anecdotal.
- P09-05 | demo | https://codepen.io/web-dot-dev/pen/poGJZmP | Inspected page/code for reduced-transparency comparison; external demo not executed.
- P09-06 | demo | https://getdom.studio/experiments/liquid-glass | Local refraction experiment with blur fallback and opaque reduced-transparency fallback; external demo not executed.
- P09-07 | academic | https://doi.org/10.1111/cgf.70458 | 2026 power-system control-room design study, full-text intro inspected: 15 guidelines, shared situational awareness, visual alert encoding and operator mental models; not tested for cold-chain generalizability.
- P09-08 | official | https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/At-rules/@media/prefers-reduced-transparency | Limited availability, experimental; opaque base remains usable without support.
- P09-09 | official | https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/At-rules/@media/forced-colors | Forced palette and suppressed shadows, use system-color borders, avoid global opt-out.
- P09-10 | portfolio | https://ipulidosoto.es/dashboard-data-visualization-case-study | Real dashboard design case report balances aesthetic with decision-making and constraints; self-report not empirical.
- P09-11 | community | https://community.home-assistant.io/t/houseview-glass-style-widgets-screensavers-and-full-screen-displays-for-wall-tablets-hacs-mit/1028994 | Author describes opaque glass and still scenes for low-end Android, no per-frame JS; no independently measured hardware speedup.
- P09-12 | community | https://community.home-assistant.io/t/aurora-glass-a-modern-responsive-glassmorphism-dashboard-for-home-assistant-hacs/1034385 | Author describes tablet/mobile glass cards and ambient backdrops; no framework adopted.
- P09-13 | portfolio | https://dribbble.com/shots/27245431-Case-Study-Glass-Archive | Translucent dashboard concept with busy photography; negative contrast-risk example, visuals not tested.
- P09-14 | official | https://www.home-assistant.io/integrations/frontend/ | Native layered theme variables and light/dark mode overrides; no HA dependency.
- P09-15 | engineering blog | https://liquidglassdesign.com/blog/glassmorphism-dashboard-design | Design critique separates opaque data panels from decorative glass chrome; secondary examples not separately counted.

### Cumulative scoring evidence (rubric v1, fixed eight questions/domain)
- Home Assistant design architecture: new origins P09-01, P09-02, P09-03, P09-14. Q8 depth +1: actual theme source demonstrates scoped tokens without global dependency; native layered theme modes and contrast checks inform our standalone CSS. Cumulative answered 7/8, depth sum 18/32, independently corroborated 4/7 (provisional rubric judgment).
- Futuristic visual design: new origins P09-01, P09-03, P09-07, P09-10, P09-11, P09-12, P09-13, P09-15. Q5 d3: busy photographic glass and translucent data surfaces threaten legibility; opaque plates preserve important information (10/13/15). Q6 d3: forced colors and reduced transparency, static hierarchy, tested fixture (07/11,08/09 as cross-tag references). Maturity only for tested component styling. Cumulative answered 6/8, depth sum 16/32, independently corroborated 4/6 (provisional rubric judgment).
- Glassmorphism/lighting/depth: new origins P09-01, P09-02, P09-03, P09-05, P09-06, P09-08, P09-09, P09-10, P09-11, P09-13, P09-15. Q1 d3: separate decorative chrome from opaque data; consistent top-edge lighting versus heavy refraction (01/02/10/15). Q6 d3: accessibility fallback, limited media feature support, native forced palette and border retention (05/06/08/09 plus fixture). Q7 GPU performance unmeasured. Cumulative answered 6/8, depth sum 16/32, independently corroborated 4/6 (provisional rubric judgment).
- Typography/hierarchy: new origins P09-10, P09-15. Additional Q1/Q4 evidence for stable primary data typography and contrast, no checklist closure. Cumulative answered 4/8, depth sum 11/32, independently corroborated 3/4 (provisional rubric judgment).
- Color/adaptive themes: new origins P09-01, P09-02, P09-03, P09-04, P09-08, P09-09, P09-14, P09-15. Q3 d3: separate theme variants versus token-based inherited modes (02/03/04/14). Q8 d3: retain severity tokens and existing state mapping, system palette fallback (09) with exact health function and CSS fixture. Q7 theme repaint cost remains open. Cumulative answered 6/8, depth sum 16/32, independently corroborated 4/6 (provisional rubric judgment).
- Mobile/tablet optimization: new origins P09-11, P09-12. Additional practical tablet design evidence; author performance claims not reproduced. Cumulative answered 5/8, depth sum 14/32, independently corroborated 3/5 (provisional rubric judgment).
- Rendering performance/efficiency: new origins P09-06, P09-11. Supplementary no-blur/opaque fallback and low-end design approach; no GPU measurements or new checklist closure. Cumulative answered 6/8, depth sum 16/32, independently corroborated 4/6 (provisional rubric judgment).
- Accessibility/reduced motion: new origins P09-05, P09-06, P09-08, P09-09. Q4 d3: contrast versus aesthetic layers; limited transparency support and forced palette suppress shadows, test component fallback without disabling UA behavior. No screen-reader/full app verification. Cumulative answered 8/8, depth sum 23/32, independently corroborated 6/8 (provisional rubric judgment).
- Critical alerts/error-state UX: new origins P09-07, P09-09. Q1 d3: exact health function covers explicit states including both recovering/unavailable mapping to reading unavailable; Q7 d3: 20 exact function cases plus four synthetic CSS state combinations; Q8 d3: threshold equality and both sides preserved, source parity main; no production logic change. Q4 alarm fatigue still open. Component/logic maturity only. Cumulative answered 7/8, depth sum 19/32, independently corroborated 4/7 (provisional rubric judgment).
- Reddit/open-source community techniques: new origins P09-01, P09-02, P09-03, P09-04, P09-11, P09-12. Q2 depth +1: compare actual YAML to README-only and community self-reports; no community hardware performance claimed. Cumulative answered 5/8, depth sum 13/32, independently corroborated 2/5 (provisional rubric judgment).
- Scientific/industrial monitoring UX: new origins P09-07, P09-10, P09-15. Q4 depth +1: control-room study discusses incremental encoding changes and established mental models; operational recognition test still needed. Cumulative answered 6/8, depth sum 15/32, independently corroborated 4/6 (provisional rubric judgment).

| Domain | Previous % | Current % | Delta pp | Target | Sources | C | D | V | R | Maturity % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|Home Assistant design architecture|63.93|64.55|0.62|95|31|0.875|0.563|0.571|0|50|
|CSS animations/transitions|56.42|56.42|0|95|11|0.750|0.500|0.833|0|75|
|Micro-interactions/state transitions|72.38|72.38|0|95|18|1.000|0.719|0.750|0|75|
|Futuristic visual design|43.75|60.08|16.33|90|18|0.750|0.500|0.667|0|75|
|Glassmorphism/lighting/depth|33.75|58.08|24.33|90|16|0.750|0.500|0.667|0|75|
|Bento/responsive layout|60.55|60.55|0|95|16|0.875|0.563|0.571|0|75|
|Temperature gauges/visualization|37.75|37.75|0|95|9|0.500|0.313|0.500|0|50|
|Interactive charts/telemetry|68.66|68.66|0|95|25|0.875|0.625|0.714|0|75|
|Camera monitoring UI|41.75|41.75|0|95|6|0.625|0.406|0.600|0|75|
|Typography/hierarchy|40.38|42.38|2|90|8|0.500|0.344|0.750|0|75|
|Color/adaptive themes|40.75|57.08|16.33|90|15|0.750|0.500|0.667|0|75|
|Mobile/tablet optimization|49.38|51.38|2|95|15|0.625|0.438|0.600|0|75|
|Rendering performance/efficiency|58.08|60.08|2|95|18|0.750|0.500|0.667|0|75|
|Accessibility/reduced motion|68.66|74.38|5.72|95|24|1.000|0.719|0.750|0|75|
|Critical alerts/error-state UX|41.75|55.18|13.43|100|10|0.875|0.594|0.571|0|75|
|Google Apps Script compatibility|35.75|35.75|0|100|4|0.625|0.406|0.400|0|25|
|Reddit/open-source community techniques|51.13|51.75|0.62|90|26|0.625|0.406|0.400|0|25|
|Scientific/industrial monitoring UX|52.83|56.46|3.63|95|15|0.750|0.469|0.667|0|25|

Portfolio coverage/assessed mean 55.81%, 18/18 assessed. E=min(1,sources/20). Rolling seven persisted passes, 104 origins: official 34 (32.7%); GitHub implementation 18 (17.3%); engineering blog 10 (9.6%); Reddit 7 (6.7%); community 7 (6.7%); portfolio 6 (5.8%); academic 9 (8.7%); demo 13 (12.5%). Targets 15/20/10/10/10/10/10/15 across official/code/blog/Reddit/community/portfolio/academic/demo. Official sources still overrepresented, prioritize independent community, portfolios and executed demos. No convergence or high-saturation claim.

### Engineering and validation
Commit 2c41d1d037b530f4322a1093546d706f6d0c6c6b. CSS-only opaque frost surfaces, static highlights and shadows, hero 3px top edge with original warn/bad tokens, health gradient and wrapping, reduced transparency fallback and targeted forced colors adjustments. No blur, additional animation, network or dependency. Exact inverse patch and unchanged complete non-CSS content compared with previous branch; exact healthFor and usable predicate source compared to actual repository, healthFor also identical to main. 20/20 exact JS function cases in JS isolate: normal, threshold equality/above/below, value bounds, recovering, temporarily unavailable, failed and empty, clock skew, 10/15-min boundaries, invalid/noninteger/string values. Both RECOVERING and TEMPORARILY_UNAVAILABLE correctly map to the existing UI Reading unavailable (not separate new logic). This is function-level, not actual full render or live source verification. Calculated light/dark text+severity contrast 5.29–13.68:1 against opaque surface endpoints. Reconstructed component fixture, Chromium 144.0.7559.96/Playwright: 4 widths × 2 themes × 2 forced-color modes × 4 synthetic display states = 64/64, no document overflow, preserved labels/values, correct severity border, default gradient/shadow, forced-color no shadows and selected range outline. Additional CDP reduced-transparency emulation matched and confirmed solid health background/no shadow. tinycss2 top-level patch parse passed. Direct GitHub raw download again failed DNS. No full actual dashboard, camera/bridge integration, physical Android, screen reader, p95/long task or paint-cost measurement. Maturity 75 means tested scoped components only. No additional animation or fake gauge. Rollback revert 2c41d1d on review branch. Next: full actual HTML test harness, camera stale/recovering and historical chart refresh integration, source-diversified design research, measure GPU/paint and Android performance before expensive motion. No production merge/deploy.


## Pass 10 — 2026-12-08, asset-enabled multilayer continuation

Baseline main blob b33fb0b862a27909e82d24573bf4e2189765488e, branch blob ed0ec9249f602bc1ac220c47c4ea8d53f4f13dc4, draft PR #1 prior head 0843a49ebd155347cbf042ed39310c2ab889b81b. Thirteen new URL-deduplicated origins across all eight categories. Query families: Home Assistant icon/state animations and dependencies; inline SVG accessibility, licensing and implementation; Playwright emulation and camera-state testing; industrial sensor dashboard portfolio and icon research; community tablet and animation tradeoffs. Excluded duplicate Mushroom Card Mod styling guide, existing Synergy portfolio, inaccessible Chrome icon guidance, inaccessible NN article variants/portfolio pages/other icon-study DOI, PubMed challenge; screenshot of CHI PDF failed, parsed text inspected only. Lucide license/files count one origin; NN/G related guidance one origin; community-derived Mushroom collection not independent of any identical snippets. External demos not executed. New actionable discoveries: licensed static local assets, visible labels plus decorative SVG, actual camera-state function fixture with synthetic image, hide saved-image overlay when img hidden, scope motion to validated activity. R=0 across all domains.

### Evidence origins
- P10-01 | GitHub implementation | https://github.com/lucide-icons/lucide | Actual six SVG files and ISC license fetched from main; recorded blob hashes, no runtime library. Upstream README/license/icon files counted as one origin.
- P10-02 | GitHub implementation | https://github.com/iMrLopez/mushroom_cards_animations | Actual README YAML: camera scanning/flip and battery keyframes; reject infinite camera motion as it falsely implies live activity; community-derived collection, no attribution of independent validation.
- P10-03 | GitHub implementation | https://github.com/custom-cards/button-card | README supports custom state colors, icon and CSS; no HA runtime dependency adopted.
- P10-04 | official | https://playwright.dev/docs/emulation | Viewport, touch, forced colors, reduced motion and offline emulation; actual local Chromium available, not physical Android.
- P10-05 | technical community | https://community.home-assistant.io/t/mushroom-template-card-with-icon-animation/714663 | Thread includes nested mod-card and template badge selector examples; component-specific selectors can break; no external package installed.
- P10-06 | demo | https://codepen.io/yoksel/pen/NWGbbE | SVG in HTML/CSS code example compares inline, data URI, sprite, font; code inspected, external demo not executed.
- P10-07 | Reddit | https://www.reddit.com/r/homeassistant/comments/1sst97u/updated_mobile_dashboard/ | Author reports Button Card/CSS fan rotation only when actually active; no evidence freezer compressor activity is available.
- P10-08 | Reddit | https://www.reddit.com/r/homeassistant/comments/1r8ha52/upcoming_mdi_3_inspired_tablet_dashboard_v5/ | Author's staggered card animations and commenter concern about slow pop-in; anecdote, avoid delayed alert entry.
- P10-09 | official | https://design-system.w3.org/styles/svg-icons.html | Inline SVG eliminates separate request; fixed dimensions, em sizing, aria-hidden/focusable=false for decorative icons with visible labels; inline not separately cached.
- P10-10 | engineering blog | https://www.nngroup.com/articles/how-to-test-digital-icons/ | 2024 icon recognition vs interpretation research methods; visible text guidance from same publisher's 2014 icon article, not counted separately.
- P10-11 | portfolio | https://uxinity.com/industrial-iot-monitoring-dashboard/ | Industrial dashboard case-study description: hierarchy, readable sensor and alert groups, responsive views; images not independently evaluated.
- P10-12 | portfolio | https://www.mikehurstdesign.com/data-intelligence-and-signal-reduction | Industrial telematics portfolio report describes operational hierarchy and exception-driven alerts over constant signalling; not independent operational validation.
- P10-13 | academic | https://docs-assets.developer.apple.com/ml-research/papers/icon-labelling-mobile-apps-chi-22.pdf | CHI 2022 paper DOI 10.1145/3491102.3502073. Text sections 1, 4.4, 5 inspected: 327,879 icon dataset; nearby labels and modifiers support semantic interpretation. Study validation participants without disabilities; not a Coldwatch accessibility evaluation. PDF screenshot request failed; no visual figures independently verified.

### Cumulative scoring evidence (rubric v1; fixed eight questions/domain)
- Home Assistant design architecture: new origins P10-02, P10-03, P10-05, P10-07, P10-08. Q3 adds state-aware icon and YAML variants; Q5 adds component-specific selector fragility. No HA runtime accessibility closure. Novel: use actual SVG assets with standalone CSS, not HACS. Cumulative answered 7/8, depth sum 18/32, independently corroborated 4/7 (provisional rubric judgments).
- CSS animations/transitions: new origins P10-02, P10-05, P10-07, P10-08. Q5 d2: perpetual camera scan falsely implies live activity; staggered entry delays important information, user discussion and code. Corroboration from distinct community publishers; no animation added this pass. Gap WAAPI failure and frame trace. Cumulative answered 7/8, depth sum 18/32, independently corroborated 6/7 (provisional rubric judgments).
- Micro-interactions/state transitions: new origins P10-07, P10-08. Additional evidence Q4 motion tied to actual equipment activity vs delayed visibility; no new depth or convergence credit. Cumulative answered 8/8, depth sum 23/32, independently corroborated 6/8 (provisional rubric judgments).
- Futuristic visual design: new origins P10-01, P10-03, P10-11, P10-12. Q2 depth +1: consistent locally embedded stroke iconography and heading labels tested; restrained design avoids false activity. Gap rendering cost. Cumulative answered 6/8, depth sum 17/32, independently corroborated 4/6 (provisional rubric judgments).
- Temperature gauges/visualization: new origins P10-01, P10-09. Decorative thermometer-snowflake identifies instrument category without inventing gauge scale, signed units or values; no additional checklist closure. Cumulative answered 4/8, depth sum 10/32, independently corroborated 2/4 (provisional rubric judgments).
- Camera monitoring UI: new origins P10-04, P10-09, P10-13. Q6 d3: actual camera zoom/dialog handlers tested, retained accessible names, hidden image disables controls, W3C and local browser fixture. Q8 d3: exact original renderCamera/handlers byte parity with main, FNV checked against fixture; synthetic valid/invalid snapshots, no live access changes. Q5 supporting fix: hide contradictory overlay only when existing img hidden. Gap Q7 real image decoding and device performance. Cumulative answered 7/8, depth sum 19/32, independently corroborated 5/7 (provisional rubric judgments).
- Typography/hierarchy: new origins P10-01, P10-09, P10-10, P10-11, P10-13. Q4 d3: compact consistently styled icon+visible heading vs icons alone, W3C/NNG and CHI semantics research; fixture checks accessible headings and overflow. Gap Q6 full-app zoom/reflow. Cumulative answered 5/8, depth sum 14/32, independently corroborated 4/5 (provisional rubric judgments).
- Color/adaptive themes: new origins P10-01, P10-06, P10-09. Q2 depth +1: currentColor outline assets in both themes and forced-colors system palette, actual fixture. Gap repaint measurement. Cumulative answered 6/8, depth sum 17/32, independently corroborated 4/6 (provisional rubric judgments).
- Mobile/tablet optimization: new origins P10-04, P10-08, P10-10. Additional mobile context and viewport testing; no new question closure or hardware validation. Cumulative answered 5/8, depth sum 14/32, independently corroborated 3/5 (provisional rubric judgments).
- Rendering performance/efficiency: new origins P10-01, P10-06, P10-09. Compare inline SVG vs icon font/remote sprite; inline avoids separate request but increases HTML size. No frame timing or paint cost measurement. Cumulative answered 6/8, depth sum 16/32, independently corroborated 4/6 (provisional rubric judgments).
- Accessibility/reduced motion: new origins P10-04, P10-09, P10-10, P10-13. Q6 depth +1: tested exact visible accessible heading names with decorative aria-hidden/focusable=false SVGs; W3C and empirical icon interpretation evidence, browser role checks (not screen reader). Q7 test harness coverage strengthened, no new depth. Cumulative answered 8/8, depth sum 24/32, independently corroborated 7/8 (provisional rubric judgments).
- Critical alerts/error-state UX: new origins P10-02, P10-08, P10-12. Q4 d2: reserve motion for confirmed activity, avoid delayed warning pop-in, exception-based signalling; source-code/community and industrial case report. No change to alert frequency or threshold. Cumulative answered 8/8, depth sum 21/32, independently corroborated 5/8 (provisional rubric judgments).
- Google Apps Script compatibility: new origins P10-01, P10-09. Inline asset alternative to remote runtime dependency; no new Apps Script integration tests, no depth increase. Cumulative answered 5/8, depth sum 13/32, independently corroborated 2/5 (provisional rubric judgments).
- Reddit/open-source community techniques: new origins P10-01, P10-02, P10-03, P10-05, P10-07, P10-08. Q3 d3: compare HACS template icon rotation, state-colored button cards, standalone SVG assets; actual licensed paths, source code and anecdote quality recorded. Q4 depth +1: actual ISC upstream license preserved and no dependency adopted. Gap reproduce performance on devices. Cumulative answered 6/8, depth sum 16/32, independently corroborated 3/6 (provisional rubric judgments).
- Scientific/industrial monitoring UX: new origins P10-11, P10-12, P10-13. Q8 d3: apply explicit labels, exception-driven severity and verified camera-empty UI to existing freezer workflow; no operator study, no monitoring logic changed. Gap operational time-to-understanding validation. Cumulative answered 7/8, depth sum 18/32, independently corroborated 5/7 (provisional rubric judgments).

| Domain | Previous % | Current % | Delta pp | Target | Sources | C | D | V | R | Maturity % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|Home Assistant design architecture|64.55|64.55|0|95|36|0.875|0.563|0.571|0|50|
|CSS animations/transitions|56.42|65.27|8.85|95|15|0.875|0.563|0.857|0|75|
|Micro-interactions/state transitions|72.38|74.38|2|95|20|1.000|0.719|0.750|0|75|
|Futuristic visual design|60.08|62.71|2.63|90|22|0.750|0.531|0.667|0|75|
|Glassmorphism/lighting/depth|58.08|58.08|0|90|16|0.750|0.500|0.667|0|75|
|Bento/responsive layout|60.55|60.55|0|95|16|0.875|0.563|0.571|0|75|
|Temperature gauges/visualization|37.75|39.75|2|95|11|0.500|0.313|0.500|0|50|
|Interactive charts/telemetry|68.66|68.66|0|95|25|0.875|0.625|0.714|0|75|
|Camera monitoring UI|41.75|57.04|15.29|95|9|0.875|0.594|0.714|0|75|
|Typography/hierarchy|42.38|53.38|11|90|13|0.625|0.438|0.800|0|75|
|Color/adaptive themes|57.08|60.71|3.63|90|18|0.750|0.531|0.667|0|75|
|Mobile/tablet optimization|51.38|54.38|3|95|18|0.625|0.438|0.600|0|75|
|Rendering performance/efficiency|60.08|62.08|2|95|21|0.750|0.500|0.667|0|75|
|Accessibility/reduced motion|74.38|77.5|3.12|95|28|1.000|0.750|0.875|0|75|
|Critical alerts/error-state UX|55.18|63.63|8.45|100|13|1.000|0.656|0.625|0|75|
|Google Apps Script compatibility|35.75|37.75|2|100|6|0.625|0.406|0.400|0|25|
|Reddit/open-source community techniques|51.75|58.75|7|90|32|0.750|0.500|0.500|0|25|
|Scientific/industrial monitoring UX|56.46|65.41|8.95|95|18|0.875|0.563|0.714|0|25|

Portfolio coverage and assessed mean 60.25%, 18/18 assessed. E=min(1,sources/20). Rolling eight persisted passes, 117 origins: official 36 (30.8%); GitHub implementation 21 (17.9%); engineering blog 11 (9.4%); Reddit 9 (7.7%); technical community 8 (6.8%); portfolio 8 (6.8%); academic 10 (8.5%); demo 14 (12.0%). Target 15/20/10/10/10/10/10/15 across official/code/blog/Reddit/community/portfolio/academic/demo. Official sources still overrepresented; prioritize actual code, portfolios, community and executed demonstrations. No convergence/high saturation gates claimed.

### Engineering, asset provenance and verification
Commit dfee9be7551c429ab62bba8e99154860e579ef7d, updated Index.html blob 84da8f7a33f3ab97ac6969dff8515ea657455dab. Six individually retrieved Lucide assets, source repo lucide-icons/lucide, main at retrieval (2026-12-08), exact SVG blobs: thermometer-snowflake d55f8371547ff25851497f7812234b51b368a82f; activity 629b81c9fd020f3afec659daa5c9c7e5a1d07445; camera 1e82bf45f3c522db0e22f16e0a5fc8fd00b79b7e; chart-no-axes-combined ca3fabf753c5a9c55a2094c8214b7e40c212bfc7; bell 0345ca35bc8cead87cf05857545e24de031e7779; calendar-clock f1cd9ee2b69e1323ea67fda5b8500c6c04ff0ad4. License blob 718bb3f0e44153809972abed31839375804bf652; ISC text preserved in HTML comment, none of six names on upstream Feather-derived list. SVG paths retained, width/height and currentColor, aria-hidden/focusable=false, existing labels unchanged, no script/image/external href. No runtime CDN, font, library, new recurring animation, install or API calls. 5284 added characters including license. CSS-only camera overlay hide rule when img[hidden]; no change to actual camera logic, whole existing script and IDs preserved, camera fragment byte parity with main, inverse patch verified.

Local Chromium 144.0.7559.96 / Python Playwright and tinycss2 already installed. Reconstructed section fixture, actual exact renderCamera and zoom/expand/close handlers copied and FNV-1a 489f14b4 verified against retrieved source; CSS patch FNV e99687f4; normalized upstream asset path FNV [4b328f04,563b29e8,1caddb4d,bf3107e5,ff47ba18,8b1afdd8] matches local tests. Eight synthetic snapshot cases × four widths (360,768,1024,1440) × two themes × two forced-color modes = 128/128; no fixture document overflow or JS errors; exact original status labels, image/overlay visibility and control disabled state. 16/16 zoom toggle and dialog open/close cases, six accessible heading names retained each combination; synthetic 48×27 JPEG generated locally, no real image or live connection. Mock data and simplified fixture formatting/layout, not complete app. CSS top-level parse passed. No physical Android, full dashboard, live Apps Script/auth, actual camera, p95/long tasks, screen-reader or device decode measurement. No new performance claim. Canonical ECLIPSE Bridge instructions loaded from authorized control document; independent query panel already at eight entries and visible reply set stale relative to queries, no live idle confirmation; no local Bridge dispatch, installs or production activation. Local test tools sufficient for this scoped pass; direct full repo transfer unresolved. Rollback revert dfee9be on review branch. Next: reproducible full-page local clone/browser harness with mocked google.script.run, possibly Bridge after current status/worker admission confirmed, test-only Playwright dependencies if needed; font and icon licensing, visual coherence and camera freshness tests. No merge/deploy.


## Pass 11 — 2026-12-08, multilayer continuation

Baseline main blob b33fb0b862a27909e82d24573bf4e2189765488e, prior branch blob 84da8f7a33f3ab97ac6969dff8515ea657455dab, draft PR #1 head 587ab8a3d89b5156fd4c6b2d7d2e75080c6e5f0b. Fourteen new URL-deduplicated evidence origins across six categories. Query families: HA gauge normalization/source and visibility regressions; conventional/segmented numerals and dashboard text; native WAAPI cancel and dynamic preferences; Apps Script mock browser implementations and frozen time; dashboard design examples and community. Playwright docs and GitHub mirrors count as one origin per underlying topic; HA actual code and issue/forum reports separate evidence artifacts, not automatically independent corroboration. Inaccessible Reddit 1g2742a/1mqrjb2, Sage/Taylor & Francis/MDPI academic pages, IEEE text unavailable, inaccessible SAP/Municipio and CodePen gauge example excluded; no qualifying academic or portfolio additions this run. External demo not executed. New actionable techniques: preserve numeric text outside gauge animation; timestamp high-water mark gates acknowledgment, cancel decorative motion when critical/unavailable/hidden or preference changes; offline test runner with fixed time and mocked Apps Script callback chain, no live data. R=0 all domains.

### Evidence origins
- P11-01 | GitHub implementation | https://github.com/home-assistant/frontend/blob/dev/src/components/ha-gauge.ts | Actual gauge source: normalized min/max angle, SVG value text, segment labels and one-second transition. No dial without justified scale.
- P11-02 | technical community | https://github.com/home-assistant/frontend/issues/53320 | Reported missing numeric values when hidden gauge cards become visible (July 2026, closed issue); failure case, not reproduced.
- P11-03 | technical community | https://community.home-assistant.io/t/change-content-of-gauge/693168 | Community YAML example: segment label replaces number and changed range/segment positions alter needle interpretation. Anecdote, not operational validation.
- P11-04 | official | https://developer.mozilla.org/en-US/docs/Web/API/Web_Animations_API/Using_the_Web_Animations_API | Native animation handles and cancellation, finished promise rejection; no dependency on animation completion for data.
- P11-05 | engineering blog | https://webkit.org/blog/7551/responsive-design-for-motion/ | matchMedia and preference-change listener for script-driven motion; separate from CSS-only preference.
- P11-06 | engineering blog | https://www.nngroup.com/articles/animation-purpose-ux/ | Motion for meaningful feedback and state changes, distinguish functional from ornamental motion.
- P11-07 | GitHub implementation | https://github.com/thinkle/google-apps-script-run-ts-mocks | README describes generating browser mock library for google.script.run without deploying; no package installed.
- P11-08 | official | https://playwright.dev/docs/mock-browser-apis | Preload mocks before app code and trigger mock state updates; local fixture injection chosen instead of navigation.
- P11-09 | demo | https://codepen.io/web-strategist/pen/ZYOJpzb | WAAPI cancel/play control code example; page inspected, external demo not executed.
- P11-10 | GitHub implementation | https://github.com/Younes-Alaoui-Ismaili/Industrial-telemetry-dashboard | README architecture separates simulated telemetry and live adapter; preserve wire contracts and simulator isolation.
- P11-11 | GitHub implementation | https://github.com/edumserrano/playwright-adventures/blob/main/demos/fixtures/README.md | Documented date control, screenshot determinism, uncaught page error assertions and fixture composition; README not executed.
- P11-12 | GitHub implementation | https://github.com/google-marketing-solutions/adios | Development guide describes separate API mock service for local UI without Apps Script backend; no external service contacted for our tests.
- P11-13 | Reddit | https://www.reddit.com/r/homeassistant/comments/1s0jas1/i_tried_to_create_the_perfect_overview_dashboard/ | Overview groups related sensor data and state-specific symbols; author explicitly reports placeholder sensor values; do not use placeholders in operational UI.
- P11-14 | official | https://design.sis.gov.uk/styles/motion/ | Motion as supplemental feedback, brief duration tokens (100/300ms), user-controlled reduced motion, no decorative/parallax or motion-only signals.

### Cumulative scoring evidence (rubric v1; fixed eight questions/domain)
- Home Assistant design architecture: new origins P11-01, P11-02, P11-03, P11-13. Q5 depth +1: inspect actual gauge normalization and issue reporting hidden-card numerical label failure; no HA-specific screen reader claim. Cumulative answered 7/8, depth sum 19/32, independently corroborated 4/7 (provisional rubric judgments).
- CSS animations/transitions: new origins P11-04, P11-05, P11-06, P11-09, P11-14. Q3/Q5/Q6 depth +1 each: compare native WAAPI with CSS transitions; handle cancellation without waiting for finished promise; matchMedia live changes; actual helper tested. No frame benchmark. Cumulative answered 7/8, depth sum 21/32, independently corroborated 7/7 (provisional rubric judgments).
- Micro-interactions/state transitions: new origins P11-04, P11-05, P11-06, P11-14. Q5 depth +1: interrupt decorative acknowledgment on critical/unavailable/reduced-motion, prevent timestamp replay; independently supported by WAAPI and WebKit guidance plus browser fixture. Cumulative answered 8/8, depth sum 24/32, independently corroborated 7/8 (provisional rubric judgments).
- Futuristic visual design: new origins P11-06, P11-10, P11-13, P11-14. Q4 depth +1: static digital number and bounded feedback versus simulated values or ornamental gauges, retain labels and source distinction. No new closure. Cumulative answered 6/8, depth sum 18/32, independently corroborated 4/6 (provisional rubric judgments).
- Bento/responsive layout: new origins P11-13. Supporting Q1 evidence: at-a-glance group arrangement in community dashboard, no layout change. Cumulative answered 7/8, depth sum 18/32, independently corroborated 4/7 (provisional rubric judgments).
- Temperature gauges/visualization: new origins P11-01, P11-02, P11-03, P11-13. Q4 d3: compare numerical display, normalized gauge and segment labels; reported hidden numeric labels/scale interpretation issues; choose static digits and preserve meaning, no signed units. Q8 d3: actual source parity and tested normal/critical/unavailable rendering values; no intermediate animation values. Maturity refers only to readout fixture. Cumulative answered 6/8, depth sum 16/32, independently corroborated 3/6 (provisional rubric judgments).
- Typography/hierarchy: new origins P11-01, P11-02. Supplementary Q3 evidence: SVG text may be hidden by gauge visibility behavior; prefer stable text, no new typography closure. Cumulative answered 5/8, depth sum 14/32, independently corroborated 4/5 (provisional rubric judgments).
- Rendering performance/efficiency: new origins P11-04, P11-05, P11-08, P11-09, P11-11. Q6 depth +1: native finite transform, cancel when hidden or preference changes; no actual frame/long-task or GPU measurement. Cumulative answered 6/8, depth sum 17/32, independently corroborated 4/6 (provisional rubric judgments).
- Accessibility/reduced motion: new origins P11-04, P11-05, P11-06, P11-08, P11-14. Q2 depth +1: native preference listener and actual emulation toggle cancellation; full assistive technology untested. Cumulative answered 8/8, depth sum 25/32, independently corroborated 7/8 (provisional rubric judgments).
- Critical alerts/error-state UX: new origins P11-02, P11-06, P11-10, P11-14. Q4 depth +1: no motion on critical/unavailable, no delayed data updates, bounded feedback only normal newer samples. Function-level health parity remains; full app pending. Cumulative answered 8/8, depth sum 22/32, independently corroborated 6/8 (provisional rubric judgments).
- Google Apps Script compatibility: new origins P11-07, P11-08, P11-10, P11-11, P11-12. Q8 depth +1: offline runner isolates a synthetic google.script.run callback chain, frozen time, blocks network; mock-only runner self-test, not live bridge or actual full HTML. Existing load() unchanged. Q7 real Apps Script responsiveness remains unassessed. Cumulative answered 5/8, depth sum 14/32, independently corroborated 3/5 (provisional rubric judgments).
- Reddit/open-source community techniques: new origins P11-01, P11-02, P11-03, P11-07, P11-10, P11-11, P11-12, P11-13. Q5 depth +1: source vs reported issue, read actual normalization code and avoid reliance on visibility-sensitive gauge. Mock projects README evidence only; no runtime package installed. Cumulative answered 6/8, depth sum 17/32, independently corroborated 3/6 (provisional rubric judgments).
- Scientific/industrial monitoring UX: new origins P11-06, P11-10, P11-13, P11-14. Additional support for Q3/Q4: simulation separate from operational displays and state feedback supplemental; no new operator study. Cumulative answered 7/8, depth sum 18/32, independently corroborated 5/7 (provisional rubric judgments).

| Domain | Previous % | Current % | Delta pp | Target | Sources | C | D | V | R | Maturity % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|Home Assistant design architecture|64.55|65.18|0.63|95|40|0.875|0.594|0.571|0|50|
|CSS animations/transitions|65.27|75|9.73|95|20|0.875|0.656|1.000|0|75|
|Micro-interactions/state transitions|74.38|77.5|3.12|95|24|1.000|0.750|0.875|0|75|
|Futuristic visual design|62.71|63.33|0.62|90|26|0.750|0.563|0.667|0|75|
|Glassmorphism/lighting/depth|58.08|58.08|0|90|16|0.750|0.500|0.667|0|75|
|Bento/responsive layout|60.55|61.55|1|95|17|0.875|0.563|0.571|0|75|
|Temperature gauges/visualization|39.75|53.75|14|95|15|0.750|0.500|0.500|0|75|
|Interactive charts/telemetry|68.66|68.66|0|95|25|0.875|0.625|0.714|0|75|
|Camera monitoring UI|57.04|57.04|0|95|9|0.875|0.594|0.714|0|75|
|Typography/hierarchy|53.38|55.38|2|90|15|0.625|0.438|0.800|0|75|
|Color/adaptive themes|60.71|60.71|0|90|18|0.750|0.531|0.667|0|75|
|Mobile/tablet optimization|54.38|54.38|0|95|18|0.625|0.438|0.600|0|75|
|Rendering performance/efficiency|62.08|62.71|0.63|95|26|0.750|0.531|0.667|0|75|
|Accessibility/reduced motion|77.5|78.13|0.63|95|33|1.000|0.781|0.875|0|75|
|Critical alerts/error-state UX|63.63|70.75|7.12|100|17|1.000|0.688|0.750|0|75|
|Google Apps Script compatibility|37.75|47.38|9.63|100|11|0.625|0.438|0.600|0|25|
|Reddit/open-source community techniques|58.75|59.38|0.63|90|40|0.750|0.531|0.500|0|25|
|Scientific/industrial monitoring UX|65.41|67.41|2|95|22|0.875|0.563|0.714|0|25|

Portfolio coverage and assessed mean 63.13%, 18/18 assessed. E=min(1,sources/20). Rolling nine persisted substantive passes, 131 origins: official 39 (29.8%); GitHub implementation 26 (19.8%); engineering blog 13 (9.9%); Reddit 10 (7.6%); technical community 10 (7.6%); portfolio 8 (6.1%); academic 10 (7.6%); demo 15 (11.5%). Target allocation 15/20/10/10/10/10/10/15 across official/code/blog/Reddit/community/portfolio/academic/demo. Official docs still overrepresented, portfolio/academic and actual executed demos need priority; no high-saturation or convergence credit.

### Engineering and validation
UI commit 4e1fc1ef4e47e0bed57302d95aa28af030e8e16d, blob 41540aa60384b972550c1f1b9102b78b464293b3. Added 1684 characters. Stable framed readout and optional bounded 200ms transform on existing decorative hero icon only for a strictly newer normal advisory sample (not initial, duplicate, older, demo, critical, unavailable, hidden or reduced-motion). Timestamp high-water mark prevents replay. Cancels on bad/noncurrent, hidden or preference change; no interpolated number, no new runtime dependencies, no changes to original markup, healthFor or camera functions; exact inverse patch and health/camera parity with main. Native animate feature check and catch, no dependence on finished promise. CSS/motion source FNV-1a 67e09e88/b8ccdc1f matched actual committed patch. Chromium 144.0.7559.96 on Debian / Python Playwright 1.57.0 isolated reconstructed fixture: 4 widths × 2 themes × 2 motion preferences = 16/16; ten synthetic observations per case = 160. Tests first/duplicate/newer/critical/unavailable/same timestamp recovery/older/next update/reduced-motion toggle, immediate original digits, no overflow or page errors. Hidden tab, demo, unsupported animation and full render lifecycle not independently exercised in browser this pass; code inspection only. Node --check and tinycss2 parsing passed. No actual animation frame intervals or long-task trace. No camera or live Apps Script calls.

Test-only commit 8b516805d424b83bc34fba99d653721063691032: tests/coldwatch_ui_smoke.py (outside webapp) exact local tested runner FNV 16937ebc. Frozen Date and synthetic callback chain, 9 states × 4 widths × 2 themes × 2 motion settings, assertions for health, reading, tone, no-image visibility, disabled zoom, overflow and page errors, all external requests blocked by route. Optional local synthetic screenshots. Initial synthetic hostname navigation blocked by browser policy; replaced with local in-memory HTML set_content with mock injected immediately after head (no external navigation). Python py_compile passed; runner self-test against deliberately minimal synthetic mock page 144/144. **Actual repository full Index.html not yet run**: direct raw.githubusercontent.com DNS failure remains; no local checkout supplied. No full-page screenshots generated, no hardware/actual camera/real Apps Script/auth or screen-reader validation. Run from review checkout: python tests/coldwatch_ui_smoke.py --chromium /usr/bin/chromium (Playwright 1.57.0 available in sandbox, not an installation on user's tablet). No Bridge dispatch this pass; prior control-panel constraint not reverified. No new external dependencies/installs. Rollback revert UI commit and optionally test-only commit on review branch. Next run should prioritize authorized local checkout and actual runner execution, then expand to camera snapshot/refresh/keyboard and performance trace; improve lower scored Apps Script and instrument domains only with actual evidence. No merge/deploy.


## Pass 12 — 2026-12-08, full-dashboard synthetic validation and responsive navigation

Baseline main blob b33fb0b862a27909e82d24573bf4e2189765488e; review blob 41540aa60384b972550c1f1b9102b78b464293b3; draft PR #1 head 338ac27a33fc4b06146a07cfc15973d58c40a7e8. Thirteen new URL-deduplicated references, six categories, multiple publishers. Search families: sticky header focus/reflow; responsive toolbar/native grid implementation; Home Assistant mobile header/rail failure reports and Reddit tablet cases; code demos; industrial responsive dashboard case studies and usability tradeoffs. W3C C34/C43 distinct techniques but one publisher; demo 07 explicitly derivative of related scroll-padding technique, not counted as independent corroboration. HA issues 03/13 distinct defects but same repo; no claim reproduction on Samsung. Excluded inaccessible Chrome guidance, NN/G query-string variant (canonical accessible), GE/Alle portfolio and academic SCITEPRESS HTML; no qualifying academic or GitHub implementation category additions. External demos inspected, not run. Novel: full source reconstruction with verified checksums despite DNS; compact non-sticky mobile/tablet/short header; wrapping three-column rail; 44px coarse-pointer targets; hit-test correction for focus assessment. R=0, novelty persists.

### Evidence origins
- P12-01 | official | https://www.w3.org/WAI/WCAG22/Techniques/css/C34 | Unfix sticky regions at constrained viewport dimensions and high zoom; normative technique example, not complete compliance.
- P12-02 | official | https://www.w3.org/WAI/WCAG22/Techniques/css/C43 | Scroll padding reserves space for focused controls obscured by fixed regions; distinct technique from C34, same publisher.
- P12-03 | technical community | https://github.com/home-assistant/frontend/issues/29492 | Samsung S25 report: gradient scroll-control spills below tabs; unverified device report, avoid unnecessary scrolling chrome.
- P12-04 | technical community | https://community.home-assistant.io/t/lovelace-sections-header-sizing-layout-issues-with-badges-chips/928953 | Tablet/phone chip wrapping and section-header sizing reported; no reproduction in Home Assistant.
- P12-05 | Reddit | https://www.reddit.com/r/homeassistant/comments/1sowijr/is_there_any_way_to_completely_disableremove_the/ | Wall-panel user reports title/badge sizing displaced content, suggests reducing spacing; retain all Coldwatch monitoring controls.
- P12-06 | official | https://www.patternfly.org/components/toolbar/ | Responsive rowWrap and grouping modifiers; native CSS grid/flex alternative, no library installation.
- P12-07 | demo | https://codepen.io/seiichi-yoshimune/pen/gOEKOpM | Inspectable example of scroll padding and breakpoint-based unfixing; derived from Campbell example, not independent corroboration of C43; not externally executed.
- P12-08 | portfolio | https://www.kyraassaad.com/case-study/responsive-navigation-design | Responsive navigation case report consolidates mobile controls; do not hide critical monitoring status.
- P12-09 | demo | https://codepen.io/havardob/pen/KKgEJep | Actual CSS nested sticky surfaces and negative offset; compare complex collapsing chrome against simple static mobile header; external demo not executed.
- P12-10 | engineering blog | https://vispero.com/resources/prevent-focused-elements-from-being-obscured-by-sticky-headers/ | Explains static scroll-padding and dynamic measured-header/focus boundary alternatives, browser limitations and high zoom. Canonical redirect counted once.
- P12-11 | engineering blog | https://www.nngroup.com/articles/sticky-headers/ | Keep persistent chrome small, readable, minimally animated; use only when useful; no user study on Coldwatch.
- P12-12 | portfolio | https://nextpageit.com/portfolio/heatpilot | Industrial dashboard case report: responsive chart sizing and operator signal grouping, distinguishes replayable telemetry from real control; self-reported.
- P12-13 | technical community | https://github.com/home-assistant/frontend/issues/25562 | Mobile navigation padding regression and spurious overflow chevron; distinct issue from 03, same repository; no HA reproduction.

### Cumulative scoring evidence (rubric v1, fixed eight questions/domain)
- Home Assistant design architecture: new origins P12-03, P12-04, P12-05, P12-13. Q5 additional independently reported navigation regressions; source adaptation to Coldwatch only, no HA runtime reproduction. Cumulative answered 7/8, depth sum 19/32, independently corroborated 4/7 (provisional rubric judgments).
- Futuristic visual design: new origins P12-08, P12-11, P12-12. Supporting evidence for restrained chrome and operational visual hierarchy; no new closure. Cumulative answered 6/8, depth sum 18/32, independently corroborated 4/6 (provisional rubric judgments).
- Bento/responsive layout: new origins P12-01, P12-02, P12-04, P12-06, P12-07, P12-08, P12-10, P12-11, P12-13. Q5/Q6 depth +1 each: actual baseline rail overflow in 4/16 sampled configurations; grid reflow resolves all four; inset focus and geometric+hit-test audit. C34/C43 same publisher; PatternFly and actual experiment corroborate wrapping. Q7 layout performance trace remains open. Cumulative answered 7/8, depth sum 20/32, independently corroborated 5/7 (provisional rubric judgments).
- Typography/hierarchy: new origins P12-06, P12-08, P12-11. Additional evidence about readable navigation labels and compact chrome, no typography token change. Cumulative answered 5/8, depth sum 14/32, independently corroborated 4/5 (provisional rubric judgments).
- Mobile/tablet optimization: new origins P12-01, P12-03, P12-04, P12-05, P12-06, P12-07, P12-08, P12-10, P12-11, P12-13. Q5 d3: sticky header viewport tradeoff and overflow with actual source, native grid labels wrap and header un-sticks <=1100px or <=480px height. Test 320x256, short landscape and desktop, actual Chromium pointer emulation not hardware. Q7 physical Android remains open. Cumulative answered 6/8, depth sum 17/32, independently corroborated 4/6 (provisional rubric judgments).
- Accessibility/reduced motion: new origins P12-01, P12-02, P12-07, P12-10, P12-11. Q7 depth +1: actual page keyboard traversal (16 forward and 16 backward per configuration); geometric-only apparent coverage false-positive skip link corrected with hit-testing, 0 header-obscured focus baseline/revised in sampled test. Real screen reader/zoom and exhaustive WCAG not tested. Separate evidence publishers and experiment. Cumulative answered 8/8, depth sum 26/32, independently corroborated 8/8 (provisional rubric judgments).
- Critical alerts/error-state UX: new origins actual experiment, no new external reference. Q7 depth +1: actual full dashboard, 144-case synthetic bridge responses test health/value/tone, no-image state and disabled controls; not live monitoring. Prior function/component evidence corroborated by distinct integrated experiment. Cumulative answered 8/8, depth sum 23/32, independently corroborated 7/8 (provisional rubric judgments).
- Google Apps Script compatibility: new origins actual experiment, no new external reference. Q8 depth +1: actual complete HTML mock callback-chain smoke, network blocked, original load/camera script unchanged; real Google sandbox, login and latency not measured. Cumulative answered 5/8, depth sum 15/32, independently corroborated 3/5 (provisional rubric judgments).
- Reddit/open-source community techniques: new origins P12-03, P12-04, P12-05, P12-07, P12-09, P12-13. Additional examples and independent reports of layout failures, code inspection of two demos; no new question closure. Cumulative answered 6/8, depth sum 17/32, independently corroborated 3/6 (provisional rubric judgments).
- Scientific/industrial monitoring UX: new origins P12-08, P12-11, P12-12. Additional responsive operator navigation evidence, case reports not independent cold-chain performance studies. Cumulative answered 7/8, depth sum 18/32, independently corroborated 5/7 (provisional rubric judgments).

| Domain | Previous % | Current % | Delta pp | Target | Sources | E | C | D | V | R | Maturity % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|Home Assistant design architecture|65.18|65.18|0|95|44|1.000|0.875|0.594|0.571|0|50|
|CSS animations/transitions|75|75|0|95|20|1.000|0.875|0.656|1.000|0|75|
|Micro-interactions/state transitions|77.5|77.5|0|95|24|1.000|1.000|0.750|0.875|0|75|
|Futuristic visual design|63.33|63.33|0|90|29|1.000|0.750|0.563|0.667|0|75|
|Glassmorphism/lighting/depth|58.08|58.08|0|90|16|0.800|0.750|0.500|0.667|0|75|
|Bento/responsive layout|61.55|68.66|7.11|95|26|1.000|0.875|0.625|0.714|0|75|
|Temperature gauges/visualization|53.75|53.75|0|95|15|0.750|0.750|0.500|0.500|0|75|
|Interactive charts/telemetry|68.66|68.66|0|95|25|1.000|0.875|0.625|0.714|0|75|
|Camera monitoring UI|57.04|57.04|0|95|9|0.450|0.875|0.594|0.714|0|75|
|Typography/hierarchy|55.38|58.38|3|90|18|0.900|0.625|0.438|0.800|0|75|
|Color/adaptive themes|60.71|60.71|0|90|18|0.900|0.750|0.531|0.667|0|75|
|Mobile/tablet optimization|54.38|62.71|8.33|95|28|1.000|0.750|0.531|0.667|0|75|
|Rendering performance/efficiency|62.71|62.71|0|95|26|1.000|0.750|0.531|0.667|0|75|
|Accessibility/reduced motion|78.13|81.25|3.12|95|38|1.000|1.000|0.813|1.000|0|75|
|Critical alerts/error-state UX|70.75|73.88|3.13|100|17|0.850|1.000|0.719|0.875|0|75|
|Google Apps Script compatibility|47.38|48|0.62|100|11|0.550|0.625|0.469|0.600|0|25|
|Reddit/open-source community techniques|59.38|59.38|0|90|46|1.000|0.750|0.531|0.500|0|25|
|Scientific/industrial monitoring UX|67.41|67.41|0|95|25|1.000|0.875|0.563|0.714|0|25|

Portfolio coverage and assessed mean 64.54%, 18/18 assessed. Rolling ten persisted substantive passes, 144 origins: official 42 (29.2%); GitHub implementation 26 (18.1%); engineering blog 15 (10.4%); Reddit 11 (7.6%); technical community 13 (9.0%); portfolio 10 (6.9%); academic 10 (6.9%); demo 17 (11.8%). Targets 15/20/10/10/10/10/10/15 across official/code/blog/Reddit/community/portfolio/academic/demo. Official documentation remains overrepresented; academic, portfolios and actually executed demonstrations remain underrepresented. No convergence or high-saturation gate claimed.

### Engineering and validation
UI commit bbfa40004d031bbadc5c68e9a9b7f01be5b692fd; new blob 37bff1fd45e1558707f1e0ae7655af0c1c613e3f. CSS-only 915 characters: header static <=1100px width or <=480px height; grid header/three-column rail at <=720px; minmax single workbench track, wrap text, 44px coarse-pointer nav targets, inset rail focus. Full non-CSS content byte-identical, original institutional logo preserved, no monitoring logic/API/auth/camera changes. Exact inverse checked. Direct GitHub network DNS and download failed. Workaround: retrieved exact repository content via GitHub connector, reconstructed local page in three chunks with only embedded institutional logo replaced by harmless SVG placeholder in local test copy. Connector-derived FNV-1a per source part: head a2862f84, CSS 2b23b654, sanitized markup 884d8105, script 5e30d809, closing tags 27bd358a; full sanitized source 68012c46 (48,580 characters); final patch d07c8849. These matched local files and the connector's source at commit. Full source minus logo, not a reconstructed component approximation. Chromium 144.0.7559.96 / Python Playwright, actual Pass 11 smoke runner: baseline 144/144 and final candidate 144/144 (9 states × 4 widths × 2 themes × 2 motion preferences), mock google.script.run, fixed date, network blocked, no camera images, actual dashboard render, chart, table and camera-empty code. Intermediate candidate also passed 144/144 but not counted separately. Initial navigation sweep falsely flagged skip link as obscured based solely on geometry (skip link z-index higher); second sweep timed out and excluded. Final bounded full-page comparison 16 baseline + 16 revised configurations: 8 viewport sizes (320x256,360x800,768x400,768x900,1024x400,1024x900,1440x400,1440x900) each paired light/fine and dark/coarse, reduced motion. Document overflow 0→0, rail internal overflow 4→0, minimum coarse navigation height 33.39→44 CSS px, no page errors; 32 keyboard steps per case, header-obscured focus 0→0 after correcting hit-test to require actual header hit at focus center. Do not claim focus regression fixed: risk reduced and no observed sampled obstruction either version. Header still sticky on roomy desktop, controls remain accessible when scrolled to top on small/short screens. Full-page screenshots 360/1440 dark locally rendered and desktop inspected; synthetic single reading, logo placeholder, no live data. Screenshot note: no actual camera picture; table internal scroll expected. No real Android, live Apps Script/auth, screen-reader, comprehensive zoom, camera snapshot decode or p95/long-task trace. No Bridge dispatch: instructions read, panel still at eight queries and stale replies, no confirmed admission. No dependency install. Rollback revert bbfa400 on review branch. Next: extend actual dashboard test to synthetic snapshot/refresh/CSV, chart multi-row and frame timing; investigate typography, camera decode cost, mobile orientation and actual Apps Script iframe restrictions. No production merge/deploy.


## Pass 13 — 2026-12-08, user-requested visible redesign

User reported little visible change. Prioritize a distinctly different visual identity and explain separation between review branch and deployed Apps Script. UI commit 6417fbef582cb14fe134f9fdb7ce908a9dab7da4, blob 1d9a391148d466c3747d7bf1bcfaa65ab84bb429. CSS-only 3196 characters, patch FNV c3be8774 matched tested file. Deep navy/cyan dark theme and coordinated light palette, centered larger numeric instrument, static screen grid, distinct health tiles, more prominent metric typography, camera-empty icon treatment, navigation accent, reduced-transparency and forced-color rules. Actual original HTML and entire JS preserved; production untouched. Baseline full local source with placeholder logo FNV 51638692 matched connector sanitized source; full dashboard smoke suite 144/144 on candidate (Chromium 144.0.7559.96, mocked Apps Script, four widths, two themes, two motion preferences, nine states). Desktop and mobile dark screenshots generated with one synthetic normal reading, no camera image and placeholder logo; desktop visually inspected. No live integration, physical Android, new camera/CSV interaction or frame-time test. No full contrast/accessibility audit yet. Rollback: revert 6417fbe on review branch. Targeted web search identified relevant industrial dashboard case-study leads (Aircore https://avivluriadesign.com/work/aircore, Siemens HVAC https://designflyover.com/project/siemens-hvac-dashboard/, VigilYard https://uitop.design/case-studies/vigilyard); search excerpts only, not counted as new examined origins. This user-directed engineering pass did not meet 12-source research breadth target; all prior saturation factors and counts retained, 64.54% / 144 origins, R=0. No merge/deploy. Next prioritize side-by-side user review and then full integration validation before deployment; retain original monitoring safeguards.


## Pass 14 — 2026-12-08, compact operations deck and full-dashboard interactions

User requested visible progress rather than minor styling. Baseline main blob b33fb0b862a27909e82d24573bf4e2189765488e, Pass 13 review blob 1d9a391148d466c3747d7bf1bcfaa65ab84bb429, PR head 24e70b3421c9b115c70e717df1eb3cce887ba43f. CSS-only commit 5c16a6ced6cb18400f2f9c40e188454b28912d8f, updated blob 33a042a6b6a884c4f602b2d56a75ae8f63addf4b. 1984 characters added; patch FNV 62407b0d; complete test source with only embedded logo replaced FNV e5a6d425, baseline 876398a1, matched GitHub connector. All non-CSS source, including markup, camera, data, threshold, alert, auth and chart logic, byte-identical to Pass 13. Exact inverse verified. Desktop >=1180px equal-width primary panels, split numeric/health instrument with limit under reading, camera flex layout and aligned controls, slimmer metric band, broader trend card. Smaller viewports retain stacked instrument contents and prior responsive structure. No dependency or install, no live camera/data/auth changes.

### Research evidence
Four query families: operator overview hierarchy; compact industrial dashboard; HA responsive section layouts; industrial human factors and information density. 3 newly inspected URL-deduplicated origins:
- P14-01 | academic | https://link.springer.com/chapter/10.1007/978-3-030-47775-2_3 | Cognition and Operator Performance, section 3.5 principle on proximity and missing-signal awareness; chapter text inspected.
- P14-02 | official | https://www.home-assistant.io/dashboards/views | Section, masonry, panel and sidebar layout tradeoffs; dense sections option, original views preserved.
- P14-03 | GitHub implementation | https://github.com/bdunn44/kitchen-dashboard | README portrait-first vertical layout and touch-sized controls; multiple HACS dependencies, not adopted; no source execution.
Other search results and inaccessible ScienceDirect/MDPI academic papers, HA discussion, ha-smartdash, Reddit, industrial blogs, Aircore and VigilYard portfolio excluded from examined count. Prior 12-source breadth target not reached. User-directed visual engineering and actual end-to-end interaction checks prioritized; prior formal scores and denominator unchanged at 64.54% / 144 scored origins, plus 3 newly examined pending next formal scoring round. R=0. No invented saturation increase.

### Verification
Full source minus logo, Chromium 144.0.7559.96, Python Playwright, blocked external requests, mocked google.script.run and fixed clock. Existing 144-case smoke runner passed 144/144. Additional integrated actual page test: 8 candidate cases (360/768/1024/1440 × light/dark, reduced motion, touch emulation <=768), 1 baseline 1440 dark comparison; 24 synthetic historical rows with one unavailable, threshold crossing and recovery events; locally generated 640×360 JPEG explicitly labeled SYNTHETIC TEST IMAGE. All 8 candidate configurations passed: valid image decoded, latest image label, gap has two path segments, Home/End/Escape, selection persisted after appended newer row, current value updated, zoom toggle, dialog open/close, previous snapshot, connection loss retains previous image but clears current reading, recovery to missing snapshot hides overlay/disables expand, filter unavailable, downloaded CSV includes unavailable row, pagination, zero page overflow, no page errors or external requests. No real snapshot, camera auth, Android hardware, actual Apps Script, screen-reader, or p95/long-task timing. Baseline/candidate desktop same mock data and viewport 1440×900 dark: hero height 629.8→459.0px; trend top 1002.7→816.5px. Actual screenshots baseline/candidate desktop and candidate mobile; desktop candidate viewport inspected. These are geometry improvements, not a measured rendering-speed or operator-task-time improvement. Local integrated test script not committed (uses local fixture paths). No production deployment, merge or Bridge dispatch. Rollback revert 5c16a6c on review branch. Next: review actual visuals with user, test-only portable multi-row integration harness, real frame timings, authorized staging deployment if separately approved.
