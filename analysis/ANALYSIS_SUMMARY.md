# Voynich investigation — methods & conclusions (for adversarial review)

Data: ZL3b IVTFF transliteration (EVA), 37,461 tokens, 8,142 types, 226 folios,
Currier A (herbal, scribe 1) vs B (rest). All analysis on the EVA token sequence.

## What we measured (established facts)
- Word-length ~binomial, mean 5.06, var/mean 0.75 (under-dispersed).
- Zipf slope ≈ −1.0; 70% hapax.
- Conditional char entropy h2 ≈ 1.93 bits — FAR below any natural language (2.5–3.7).
- Rigid slot grammar [prefix|core|suffix] covers 95% of tokens; rejects 74% of shuffled words.
- Currier A vs B are distinct "dialects" (qok-/-edy words dominate B; chol/daiin dominate A).
- Sukhotin: o,e,a,y behave as vowels; gallows/benches as consonants (CV alternation).
- Strong local self-citation: adjacent words ED≤1 at 2× chance; 44% of words within ED≤1
  of one of 25 previous (vs 33% shuffled).
- LAAFU: word morphology depends on line position (y- words 13.7% line-initial vs 3.6% mid).
- Section vocabulary divergence (herbal/astro/bio/pharma/recipes): JS 0.489 vs 0.32 shuffle.

## Decipherment hypotheses tested (~800), all NEGATIVE
Built a hill-climb substitution solver + char-trigram language models for 15 languages
(latin, italian, german, english, spanish, french, finnish, portuguese, polish, czech,
croatian, hungarian, norwegian, swedish, welsh). Control: enciphered Latin cracked to
−2.70 bits (100% letters). 
- Monoalphabetic substitution × 15 langs × 19 reading-order transforms × char/unit seg
  × polyalphabet K=1–4: best ≈ −3.9 to −4.4 (language self ≈ −2.7, random ≈ −5.6). No hit.
- Abjad (vowel-drop): best −3.47. Verbose (glyph-groups→letter): −4.7.
- Word-level frequency substitution (rank→rank): real order ≈ shuffled order.
- Stego (first/last glyph channel), vertical/columnar reading: no signal.
- Learned verbose expansion: reached latin trigram −2.99 (near real!) BUT only 10.9% real
  Latin words → FALSE POSITIVE (flexible expansion forges language stats). Key lesson:
  trigram score insufficient; must check real-word fraction.
- Tironian abbreviation (hand table): −3.69, 90% "latin endings" but inflated by table design.
- Bax 2014 mapping: whole text = noise (−5.5); anchors don't reproduce. Cheshire 2019:
  assigns frequent sound to rarest glyph (x, 31 occurrences) — impossible.
- Fingerprint: Voynich h2=1.90 is BELOW all 15 languages → no natural language is this
  predictable → info-theoretic barrier to being a 1:1 cipher.

## Meaning-vs-generation battery, all structural features REPRODUCED by generation
Built 4 self-citation generators (free-edit; snap-to-vocab; graph-walk on ED≤1 word graph;
positional). Battery on REAL vs GENERATOR vs marginal-preserving SHUFFLE:
- secJS (topicality): reproduced/exceeded by all generators (0.61–0.99 ≥ real 0.49 ≫ shuf 0.32).
- long-range word clustering: reproduced (1.46–2.07 ≥ real 1.30).
- burstiness: reproduced (overshoots).
- LAAFU: reproduced exactly by positional generator (0.324 = 0.324).
- Conclusion: NO structural feature requires meaning; all reproducible mechanically.

## Data-hypothesis (table/records), NEGATIVE
Line-as-record test: positional entropy HIGHER than Latin (not narrow fields); field
stability lower; line-width MORE variable than Latin sentences. Not tabular.

## Text-image (via published plant IDs), NEGATIVE/weak
Tucker&Talbert genus groups (Dioscorea f17v/f96v/f99r, Ipomoea f1v/f32v, etc): same-genus
folio pairs share content-words at Jaccard 0.0105 vs 0.0028 baseline, z=+1.25 (n.s., 6 pairs).
Matches published forum audits (effect weak/nonexistent).

## Current overall conclusion (the claim to attack)
Voynichese is most consistent with structured-but-meaningless generation (Timm-Schinner
self-citation on a rigid positional slot template). No decipherment survives; no structural
feature requires meaning; text↔image link is not statistically supported. Meaning, if any,
lives in the IMAGES, not the text.
