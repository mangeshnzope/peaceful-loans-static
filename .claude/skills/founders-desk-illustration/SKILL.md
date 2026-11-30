---
name: founders-desk-illustration
description: Create the editorial ink-and-watercolour explainer image (New Yorker-inspired) for a From Founder's Desk article, then wire it into the article, list card, search index and share tags. Use when adding or replacing an article image, or when asked for "an image like our other articles".
---

# From Founder's Desk illustration

House style for every article image in `assets/blogs/`: a single witty, metaphor-led editorial illustration in the spirit of New Yorker magazine art. Inspired by, never a copy: no mastheads, no lettering that says "New Yorker", no recognisable artist's signature.

## Style spec (put this in every prompt)

- Pen-and-ink linework with light cross-hatching, finished with loose watercolour washes.
- Warm cream paper background, softly mottled, no border.
- Muted palette: greys, sage, dusty blue, warm browns. At most one small accent in brand yellow (#FEBC00) or orange (#FF5900), e.g. a coin, a key, a roof tile.
- One clear visual metaphor for the article's single idea (a scale, a wave of paperwork, a door, a tightrope, a compass). One or two people at most, drawn as ordinary Indians in everyday clothes, expressive but not caricature.
- Square 1:1 composition, subject centred with breathing room, lots of white space. Quiet and dry humour, never cartoonish or corporate-stock.
- No text in the image. If a label is essential, one or two words maximum, in hand-lettered style. Never numbers, logos, bank names or the Peaceful Loans mark.

## Prompt template

```
Editorial illustration for a personal-finance article, in the style of a New Yorker magazine spot illustration: pen-and-ink linework with light cross-hatching and loose watercolour washes on warm cream paper. Square composition, generous empty space, muted palette (grey, sage, dusty blue, warm brown) with one small accent of golden yellow. Subject: <ONE-SENTENCE METAPHOR FOR THE ARTICLE'S IDEA>. <People: who, what they are doing, expression>. Dry, witty, understated mood. No text, no logos, no borders, no signature.
```

Write the metaphor from the article's single takeaway, not its topic. Example for the Section 54F note: "a family on a front step passing one large brass key hand to hand while a small coin sits unnoticed on one pan of a scale and a heavy sack of coins weighs down the other".

## Workflow

1. Read the article. State its one idea in a sentence and propose three metaphors. Pick the one no other article already uses (check the contact sheet below).
2. Draft the prompt from the template.
3. Generate. Preferred: the connected image tool (`gpt_image_2_6`, quality `high`, 1:1, 1k). Check `balance` first, `estimate_image_cost`, and get the user's go-ahead before spending credits. If there are no credits or no tool, hand the user the finished prompt and stop; do not hand-draw SVG substitutes (tried; rejected).
4. Look at the result before using it. Reject and regenerate if it has garbled text, extra fingers, a masthead, a logo, a watermark or a cropped subject.
5. Save as `assets/blogs/<article-slug>.png`, 1024x1024 PNG (resize with `sips --resampleWidth 1024`). Never reuse another article's file.
6. Wire it in (copy the newest article's pattern):
   - `from-founders-desk/<slug>/index.html`: `og:image` and `twitter:image` -> `https://peaceful-loans.com/assets/blogs/<slug>.png`; JSON-LD `image`; the in-article `<img class="featured-image" src="../../assets/blogs/<slug>.png" alt="...">` with a literal alt text describing the scene.
   - `from-founders-desk/index.html`: the card's `<img src="../assets/blogs/<slug>.png">`.
   - `from-founders-desk/search-index.json`: the entry's `image` field.
   - Regenerate the markdown twin: `generate_markdown_twins.py` helper `parse_and_convert_file`.
7. Verify in a browser: the card, the article header and the share image all show the same picture, nothing 404s.

## Known gaps to fix with this skill

- 36 articles share one "wave of paperwork" image (md5 `450f5897...`), e.g. credit score, floating vs fixed, documents checklist.
- 28 NRI articles share a stretched, cropped Peaceful logo strip (md5 `0f85a0d8...`, 1024x244) that reads as a broken image.
- One image has a "NEW YORKER" masthead drawn in: `can-i-get-a-plot-loan-as-a-single-...`. Replace it.
- Sizes are mixed (1024, 1200, 1376x768). New images are 1024x1024.

## Good exemplars in `assets/blogs/`

`should-i-buy-a-plot-in-cash-or-with-a-loan.png` (scale), `plot-loan-vs-home-loan-whats-actually-different.png` (scales and landscape), `third-home-loan-cre-rates.png` (figure under a house), `should-i-take-a-home-loan-during-economic-uncertainty.png` (house at anchor in a storm). Match their line weight and restraint.
