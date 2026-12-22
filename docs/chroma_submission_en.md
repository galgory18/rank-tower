# Chroma Awards Season 2 — Game submission copy (Puzzle & Strategy)

- **Category**: Game › Puzzle & Strategy
- **Title**: RANK TOWER
- **Play link (English build)**: `https://galgory18.github.io/rank-tower/en/`
- **Gameplay video**: `https://youtu.be/<id>`
- **Thumbnail**: `docs/thumbnail.png` (1280×720)
- **Deadline**: 2027-01-07 23:45 PT = 2027-01-08 16:45 KST
- **Submit at**: https://submit.chromaawards.com/

## Short description (one line)

Rank Tower is a one-minute stacking puzzle built from GenRank.com's weekly AI-recommendation rankings: stack the top 8 brands of an index from #8 up to #1, with each block's width set by its real GenRank score.

## Full description

Every week, GenRank.com asks six AI services the same questions and ranks the brands their answers name. RANK TOWER turns that ranking into something you can hold: an 8-block tower.

Each index (for example *UI & UX Design Tools* or *Science Fiction & Fantasy* in the English edition) becomes one stage. The #8 brand is your foundation block and #1 is the crown. A crane trolley carries each block across the screen — tap, click or press Space to drop it. Land within ±6 px of the block below for a PERFECT, build combos, and keep three beams (lives) for the run. The catch is physics that comes straight from the data: every block's width is proportional to its real GenRank score, and the center of mass of everything you've stacked must stay on the plinth. Stack heavy top-ranked blocks near the center or the whole tower leans and topples.

When the #1 block lands, the game surfaces what the numbers actually say — the #1–#2 score gap and ratio, the tightest single step inside the top 8, the widest wall, and a find computed across every index in the snapshot (the closest #1–#2 race). Each rank on the side sheet links to its GenRank.com brand page, every index links to its source page, and the measurement week, edition and snapshot build time are printed on the plinth, the sheet, the header/footer and the saved poster. A completed tower can be previewed in-game as a 1080×1350 share card PNG, shared with the Web Share API where supported (falling back to copying the result or downloading the PNG), or copied as a result line.

- **Controls**: mouse/tap/Space — one button.
- **Session**: 3 indexes × 8 blocks ≈ 60–90 seconds. "Today's Tower" changes daily; the weekly ranking changes every Monday.
- **Modes**: Today's Tower (date + edition seeded) · Pick your fields (choose categories, then 3 indexes are drawn).
- **Languages**: Korean (default) and English (`/en/`, using GenRank's North-American English index).
- **Tech**: static HTML/CSS/Vanilla JS, Canvas 2D, Web Audio synth (no audio files), no external libraries, 167 statically generated pages (one URL per index, brand and question), responsive 390 px → desktop.
- **Data**: GenRank.com API v2 — `/categories`, `/categories/{key}/rankings`, `/categories/{key}/questions`, `/runs`. Responses are stored in a static snapshot (`data/snapshot.json`) that the pages serve directly; the browser does not call the live API. **This deployment is an offline seed snapshot built on 2026-12-21 19:49 KST from GenRank.com public index pages**: Korean edition week 2026-52 (2026-12-20 edition, 10 indexes) and English edition week 2026-49 (2026-12-01 edition, 4 indexes). Each language shows its own real measurement week and the snapshot build time; once an API v2 key is connected, a weekly job and an optional Worker proxy re-check `/runs` and rebuild the snapshot from API responses. **Source: GenRank.com** is shown on every screen with data.

## How AI was used (disclosure)

- **Tool**: Claude (Anthropic) — AI coding assistant.
- **Where**: drafting and refactoring the game/static-site code, writing documentation and UI copy drafts. Game rules (block width = score, center-of-mass topple, three beams), data choices, art direction and final copy were decided and verified by the author.
- **Not used for**: the ranking data (that comes only from the GenRank.com API v2 responses) and no prompt text aimed at judging AI is embedded in the game or data.
- **Assets**: all visuals are code-drawn (Canvas 2D, SVG, Pillow for share images); all sound is synthesized live with the Web Audio API; fonts are open-licensed (SIL OFL: Black Han Sans, Archivo Black, IBM Plex Mono, Noto Sans KR).

## Credits & permissions

- Ranking data and brand names: **Source: GenRank.com**, used with attribution for ranking display/commentary; brand names are referenced nominatively.
- Code, copy, art, sound: original work by the submitter.
- Fonts: Google Fonts under the SIL Open Font License.
- No third-party music, footage, images, logos or likenesses.

## Eligibility notes to check by the submitter

- 18+ and resident in a non-sanctioned country (Korea — OK).
- Chroma FAQ excludes government-body employees/officials. The submitter works at the Korean Register (a non-profit juridical association under Civil Act Art. 32, not a government body); the submitter should make the final call given its public-service role.
- One category per project; this project is submitted only to Game › Puzzle & Strategy.
- Public hosted link (not unlisted/private/password-protected) + gameplay video download link + thumbnail.
