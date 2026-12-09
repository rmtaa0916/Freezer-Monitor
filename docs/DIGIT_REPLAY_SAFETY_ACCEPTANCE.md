# Digit replay and consensus safety checkpoint

Based on experimental `13f33000e84f0f9f2a90206b1c02f1222da67296`.

Fresh byte-distinct JPEGs now also need strictly increasing camera timestamps
within four seconds before entering the adaptive sequence. Repeated, reversed,
invalid and widely spaced clocks abstain without changing legacy selection.
Every matched profile's explicit crop/digit conflict vetoes the adaptive vote;
a higher alignment score cannot hide conflicting recognition evidence. A
conflicting third frame also vetoes two otherwise agreeing candidates.

`experiments/perspective/evaluate_labeled_replay.py` accepts a private JSON
manifest with a reference JPEG and sample JPEGs, each bound by SHA-256. An optional
`confirmed_temperature` must be an independently observed integer from -99 to 0.
Duplicate images and use of the reference as a test sample are rejected. Keep
private manifests, images and reference data outside this repository.

The report exposes sample counts, localization, acceptance, labeled candidate
correctness, abstentions and each crop's contrast, fit error and margin. It
exposes no image paths, pixels, digit hypotheses or temperatures. Accuracy is
null without accepted independently labeled samples; the accepted-only metric
must be read alongside candidate coverage and labeled sample count. Labels are
operator-supplied evidence, not independently verified by the tool. Run with:

```
python experiments/perspective/evaluate_labeled_replay.py /private/manifest.json
```

No classifier thresholds or shape templates changed. Crop diagnostics are
opt-in for offline replay and do not add work to the default live worker.
No Apps Script alert, recipient, threshold or delivery setting changed.
Synthetic tests are not evidence of physical temperature accuracy or live
notification delivery. Real-image validation, Render timing and physical
delivery/recovery acceptance remain required before production activation.
