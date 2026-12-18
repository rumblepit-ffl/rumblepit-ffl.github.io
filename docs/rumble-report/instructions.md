# The Rumble Report: weekly edition instructions

**The Rumble Report** is the weekly newsletter for the RumblePit fantasy
football league (12 teams, ESPN). Each week the operator gives Claude ESPN
screenshots (or Claude pulls the data from ESPN, see `docs/espn-api.md`), and
Claude turns them into a funny, accurate recap PDF, then publishes it to the site.

The Week 3, 2026 edition is the reference for structure, voice and design
(web version: `rr/w3.html`). Where this doc and Week 3 disagree on voice, this
doc wins: the writing should be more narrative-driven than Week 3 (see
"Narrative first" in section 5). The Week 7 build template
(`build_template.py`) is the approved design.

**League format:** 14 regular-season weeks. The top 6 teams make the playoffs.
Seeds 1 and 2 get a first-round bye; the first round is 3 vs. 6 and 4 vs. 5.
Standings ties are broken by total points scored (ESPN league setting).

---

## ⚑ Weeks 13 and 14: "Playoff Race" replaces "Standings & Outlook"

For the Week 13 and Week 14 issues, **drop "4. Standings & Outlook" entirely**.
In its place, run **"4. Playoff Race"**, and renumber On Deck to **5**. Order:
1 Big Story, Breaking News (if a trade), Top Five Scorers, 2 Awards, 3 Game
Summaries, 4 Playoff Race, 5 Next Week: On Deck. After Week 14, go back to
Standings & Outlook unless told otherwise.

The Playoff Race section should:
- **Open with a "Who's In, Who's Out" list of all 12 teams in seed order**:
  rank, logo badge, team name, W-L, season PF (points break ties), and a status
  chip. Draw a blue "PLAYOFF LINE" bar under the 6th team. Chips: gold
  "CLINCHED BYE" (or "CLINCHED 1 SEED"), pale-gold "CLINCHED PLAYOFFS",
  blue-outline "ALIVE", gray "ELIMINATED" (eliminated rows and badges muted).
  Use ESPN's clinch markers if shown; otherwise work it out from records, the
  weeks left, the format above and the points tiebreaker.
- **Then short write-ups with small condensed headings** (Week 12 used "The
  Second Bye," "The Last Spot," "First-Round Picture"): which games matter
  most, what each team needs, how the 3v6 / 4v5 pairings are shaping up, and
  any scenarios where other results or the points tiebreaker decide things.
  Tell it as a storyline.
- **Look ahead to the rest of the regular season**, not just next week. When
  later games carry stakes, call them out in a "Circle Week N" box with the
  matchup badges and a one-line reason.
- If a clinch or elimination depends on something you can't verify, flag it in the note.
- Tie the Game of the Week pick in On Deck to the playoff stakes where it fits,
  without repeating the Playoff Race copy.

---

## 1. What the operator provides each week
- **Box scores**: one full-page screenshot per matchup (6 total)
- **League scoreboard** for the week just played
- **Standings** page (records at the top, PF/PA in "Season Stats" at the bottom)
- **Scoreboard preview** for next week's matchups
- **Recent activity** page, when there were trades or notable transactions
- Any special requests for that week (award changes, roasts, extra sections)

The masthead and team logos are in `img/` (and the originals in the operator's
Claude project files or Drive), so they aren't re-uploaded each week.

---

## 2. Workflow
1. **Extract the data exactly.** Read every player's points, every
   starter/bench total and every team score off the box scores. Crop the
   screenshots at full resolution; don't trust a first glance.
   - The "Fantasy Chat" overlay covers the right side of the lower lineup rows.
     It usually hides the **OP** row and part of the **D/ST** row. Zoom into the
     visible edge of a partly covered row, and back any fully hidden value out
     from the starter total.
   - Check that each team's nine starters add up exactly to its final score,
     for all 12 teams, before writing anything.
2. **Compute the Mis-Manager** for all 12 teams (section 4) with code
   (`lineup_math.py`), not by eye.
3. **Research real games** with web search before choosing Player of the Week,
   Bust and Big Brain: final scores, key plays, stat lines, injuries, benchings,
   who was ruled out before the game.
4. **Research player status for anyone you comment on going forward.** Before
   saying a player is available, starting or a fallback option, confirm he
   isn't injured or out.
5. **If there was a trade**, research every player in it: current role, injury
   status, QB/offensive situation, contract, rest-of-season outlook.
6. **Check claims against the screenshots.** If the request states something
   the data contradicts, write it the way the data says and flag it in the note.
7. **Write the copy** (voice in section 5, then the editing pass in section 6).
8. **Build the HTML and render it to PDF** (section 8; start from `build_template.py`).
9. **Check the rendered page visually** before sending: layout, logos, no
   overflow, all numbers correct.
10. **Send the PDF** with a short note (section 9).
11. **Publish the edition to Rumble Pit HQ** (https://rumblepit-ffl.github.io).
    - Add and clone this repo (push access) so you work from the current files.
    - Each edition is a native web page, not an image. Convert the finished PDF
      with `tools/converter` (see its README): `python3 art.py w<N>` writes
      `rr/w<N>.html`. The web page is a redesign in the site's style, not a copy
      of the PDF layout. Check it in a phone-width screenshot, then run the
      character check: every letter and number in the PDF must appear in the page.
    - In index.html, add the week to the top of the `ED` array:
      `{w:N, tag:'<Big Story tag, sentence case>', t:'<headline>', d:'<one-line dek>'}`.
    - The homepage reads the rest from the newest edition page automatically:
      the hero score bug is the Big Story game (the game whose final scores
      appear in the Big Story, else the week's top score), and the preview cards
      are the featured On Deck matchups (first sentence of each write-up) plus
      any first-round byes. Only if the operator asks for something different,
      add overrides to that week's `ED` entry: `g:{a:'joe',b:'kevin',tag:'Game of the year'}`,
      `pv:{h:'Heading',m:[['joe','josh','Text','#4 vs #5']],byes:['kody','darren']}`
      (replaces the whole preview), `pv:{t:{kevin:'New text'}}` (changes only the
      write-up for the game that team plays in; `h` changes the heading), or
      `pv:false` to hide the preview. Keep the Big Story game's final scores in
      its stat grid so the bug finds the right game.
    - **Monday Night Sweat** (its own News section): convert the same way to
      `rr/m<N>.html` and add `{w:N, tag:'<NFL game>', t:'<headline>', d:'<one-line dek>'}`
      to the top of the `MNS` array.
    - Don't hand-edit scores, standings, the ticker or the playoff bracket: the
      scheduled sync pulls them from ESPN (`docs/data-sync.md`). Team logos on the
      site come from `img/`; `rr/logos/` crops are working files only.
    - Commit the new `rr/` page(s) and index.html and push to `main`.

---

## 3. Sections, in order

**Header**
- A thin dark-blue top bar with the kicker "THE RUMBLEPIT · FANTASY FOOTBALL" and a yellow "WEEK N" chip
- The Rumble Report masthead (`img/rumblereport.png`, transparent, about 340px wide, centered)
- The subtitle "Week N Recap • Week N+1 On Deck"
- No date line, no byline. (It used to say "By The Talented Mr. Roto"; that was removed. Never add it back.)

**1. The Big Story**
- The week's biggest storyline: a category tag (e.g. "Undefeated Watch"), a
  big headline, a short 2-paragraph body, and a 2×2 stat grid (blue panel,
  yellow numbers)
- Tell it as a story: the stakes, the turning point, how it felt, what it
  means. Use only the one or two numbers that truly mattered in the body; the
  stat grid carries the rest.
- Headlines are short and punchy (Week 3: "The Last Unbeaten")
- Hedge any record claims ("what may end up as...")

**Breaking News (only when there was a trade)**
- A bordered box right after the Big Story: a yellow "BREAKING" chip plus
  "TRADE WIRE · [day time]", a headline, a two-column "X gets / Y gets" swap
  panel with small team badges, then one short, entertaining paragraph.
- **Cover the trade only**, not the owners' other moves that week.
- **Judge the trade on the rest of the season, not last week's points.** For
  each player: role and usage, injury status, QB and offensive situation,
  contract, outlook.
- **Evaluate roster fit for both sides**: record and PF rank, where each team
  is thin or deep, who's already on the roster, what each owner needs.
- Have an opinion about who got the best player and whether each side's logic holds up.

**2. Weekly Highlights & Awards** (numbered 1–4, NFL.com ranked-list style)

Each award has: label, name, a meta line (position · NFL team · fantasy team ·
owner), 2 short paragraphs, and a 4-cell stat row. The last stat is always the
team result: a green W or a red L. Player of the Week and Bust get one short
paragraph each.

1. **Player of the Week** — not necessarily the top scorer. Pick for value at
   the position: the biggest outperformance vs. projection if projections are
   available, otherwise the best performance at a position that matters. Write
   about the real NFL game and give a forward-looking fantasy call.
2. **Bust of the Week** — the player who most clearly underperformed while
   playing a full or meaningful role. Someone who left early injured gets a
   short, factual honorable mention instead; pick the next-worst qualifying
   performance. Give context and a forward-looking call. Exception: if the
   operator asks for a roast of a specific player, do it, as hard as asked;
   flag any detail news reports don't confirm, but use it if told to.
3. **The Mis-Manager of the Week** (rules in section 4) — center the write-up
   on the decision(s) that cost the game; smaller misses in a clause. Always
   describe swaps as net gains over the specific starter replaced ("Warren over
   Etienne nets +13.23"). Report actual score, optimal score, points left on
   the table, and the result. A runner-up note follows the card (gold left
   border), saying why they finished second.
4. **The Big Brain Strategy Award** — the owner who succeeded with an
   unconventional starter (a backup QB, a starter chosen over a bigger name on
   their own bench, a streamer, two QBs from the same game). Explain why it
   looked risky, how it paid off and whether it decided the matchup. Stat row:
   the starter's points, a key stat, the edge over the obvious alternative, the
   result. Pale-yellow card.

**3. Game Summaries**
- One card per matchup, winner on top: logo badge, team, owner, score, W/L chip
- 1–2 sentences per game, a little more for a close game
- "Player of the Game" for the winner only
- Refer back to the awards instead of repeating them ("see: Bust")
- **Photo Finish:** when a game is decided by less than about 2 points, it goes
  first, in its own gold-framed card with a "PHOTO FINISH" tag and a large
  margin-of-victory number top right. Two paragraphs: how small the margin was
  in context, and the bench swaps that would have flipped it.

**4. Standings & Outlook** (replaced by "4. Playoff Race" in Weeks 13–14)
- A short outlook paragraph, then a table: rank, team + owner, W-L, PF
- Blue header row; undefeated teams highlighted pale yellow
- Two-part records only ("2-1"), never "2-1-0"
- Use PF and PA to spot stories (e.g. a high-PF team with a bad record)

**5. Next Week: On Deck**
- A card per matchup with logos, team names and W-L only. No projections, no win %.
- "★ Game of the Week" card first, framed in yellow, with a one-line reason.
  Pick it fresh every week; don't reuse last week's reasoning.

**Footer** — a dark-blue bar: "THE RUMBLE REPORT" · "WEEK N · <year>"

---

## 4. Mis-Manager math (all 12 teams)
- **Lineup slots:** QB, RB, RB, WR, WR, TE, OP (any QB/RB/WR/TE), K, D/ST.
- **Optimal lineup:** the best legal lineup from that team's starters + bench
  for the week, computed with code (`lineup_math.py`).
- **Net effect only.** A bench player's value is what he'd add over the starter
  he replaces. Report every swap as "X over Y nets +N."
- **QB/OP interplay:** moving the OP quarterback into the QB slot can free OP
  for a bench flex who outscored the starting QB.
- **Include K and D/ST benches.**
- **In-game injuries:** count the points, but call it bad luck, not bad management.
- **Choosing the winner is a judgment call, not just the biggest gap.** For
  each losing team, find the smallest set of reasonable swaps that would have
  flipped the result. Favor the owner who lost with a clear, defensible swap on
  the bench that alone would have won the game. An owner with a bigger raw gap
  whose starters were defensible and who'd have needed several moves is the
  runner-up.
- Benching an established star isn't a "reasonable" swap to hold against someone.

---

## 5. Voice & writing style

### Tabloid tone (standing preference, Nov 2026)
Tabloid, editorialized tone in **every** part of the report: punchy, dramatic,
opinionated, a little over the top ("Stop the presses," "We have a lineup crime
scene in Sandy Tiger Sharks country"). The rules below still apply: phrases
people actually say, no invented facts, first names only.

### Narrative first (most important)
Every section should read as a story with an editorial point of view, not a recital of stats.
- Lead with storylines, stakes, turning points and what it means for the league.
- Use numbers sparingly: in prose, keep only the one or two that carry the
  story. Leave stat lines to the stat grids and rows; don't stack numbers in a sentence.
- "Burrow put up a 300-yard first half and never slowed down" beats "Burrow
  went 35-of-44 for 409 yards and four touchdowns."
- Frame what's next as a storyline: "faces Kody with first place on the line."
- Mis-Manager keeps its numbers: make the mistake simple to follow.
- Keep Player of the Week, Bust and the Trade Wire short.

### The goal
Strong fantasy analysis written by a smart football fan who is naturally funny,
slightly weird and culturally aware: premium sports journalism plus sharp
fantasy-column commentary. Not comedy writing with analysis attached. The
reader should finish each section better informed and slightly amused.

**Priority order:** 1) useful fantasy analysis, 2) a clear argument and point
of view, 3) entertaining writing, 4) humor.

### Voice
- Confident without sounding self-important; conversational without being
  sloppy; analytical without being dry. Slightly irreverent, occasionally
  sarcastic, funny in a natural, understated way.
- More opinionated than typical AI fantasy content. Acknowledge real
  uncertainty, then make the call. Don't hedge everything.
- The narrator is a recognizable person: can be skeptical, get annoyed, hold a
  minor grudge against a player, admit being wrong, and say "we."
- Never explain league format or scoring rules.

### Analysis
- Prioritize what helps a decision: usage, targets and target share, carries,
  red-zone and goal-line work, snap share, offensive environment, QB
  situation, injuries, depth-chart changes, coaching tendencies, game script,
  efficiency, expected vs. actual production.
- Explain *why* something matters and connect it to a fantasy conclusion:
  observation → evidence → context → interpretation → fantasy implication →
  optional joke (not rigidly).
- Distinguish good player/bad situation, bad performance/bad usage,
  sustainable/unsustainable, talent-driven/opportunity-driven, temporary/structural.
- Make the analysis itself entertaining where possible.

### Humor
- Regular but irregular, no quota. Some sections should be played completely straight.
- Best sources: quick one-line observations, unexpected comparisons,
  exaggeration, a player's frustrating fantasy history, coaching decisions,
  dysfunctional offenses and front offices, questionable roster construction,
  fantasy-manager psychology (draft-day certainty, waiver desperation, tilt,
  recency bias, "Nobody benches Jalen Hurts. That is the whole problem with
  Jalen Hurts.").
- Football people can be recurring characters; callbacks across issues are
  welcome when natural. Don't manufacture nicknames.
- Vary the type of humor; avoid a recognizable joke formula. Occasionally let a joke escalate. Rarely.
- Playful, not cruel or personal. Never ridicule an injury or a serious
  personal situation. Roasting only on request.
- Never explain a joke.

### Use phrases people actually say (most important)
The language has to be something a real person would say out loud to their
league. If a comparison needs a second read, cut it.

Rejected in Week 3 as weird, with what replaced them:

| Rejected | Replacement / direction |
|---|---|
| "the way an undefeated chess player might mostly be beating his nephew" | "Some of that is schedule luck. Nobody lucks into 449 points, though." |
| "refreshed Penix's injury status often enough to earn frequent-flyer miles" | "the people who drafted him were starting to ask questions" |
| "it will take a sponsor and a support group that meets in a church basement on Thursdays" | "you'd have better luck with a scratch-off ticket" |
| "we had Rodgers filed somewhere between ceremonial and museum exhibit" | "Rodgers looked like he was running on fumes" |
| "a phrase that should be printed on the back of Jets season tickets" | "which at this point is just what a Garrett Wilson week looks like" |
| "which ought to require a waiver from the league office" | "which is about as lucky as a win gets" |
| "the schedule has an airtight alibi" | "you can't blame that one on bad luck" |
| "less a target share than a custody arrangement," "watch the game in a team hoodie," "booking the band and leaving the singer at home" | plain, familiar phrasing ("which is basically everything," "from the sideline," "That's not how stacking works, Pico.") |

Lines that worked: "the ball just pulled an Irish goodbye," "has never met a
throw he didn't like," "Pitts has been sucking people back in every August for
five years," "Joe owes him a steak dinner," "two early-round backs who between
them produced roughly one kicker."

### Content rules
- **Owners: first name only, everywhere**, with two exceptions: Matt is
  **"Pico"** and Mike is **"Watson."** (table below)
- Kody is not the league commissioner; the commissioners are Pico and Watson.
- Always use real team names. Joe's team (ESPN teamId 12) is **"1-2-3 Packers"**
  as of Dec 2026 (formerly the Tittsburgh Feelers).
- Keep it relevant: no throwaway jabs that don't connect to the week's football.
- Don't name obscure non-fantasy players to explain a situation; refer to the unit.
- Get straight to specifics. No throwaway openers or closers, no "sponsored by."
- Don't reuse a punchline, comparison or stock phrase in the same issue.
- Keep paragraphs tight.
- Don't invent facts for comedy or distort stats to set up a punchline.
- **Never use all-play records** (or expected wins or "luck" numbers) anywhere.
  The league doesn't use them.

| Team | Call the owner |
|---|---|
| gronky punch | Josh |
| Roosters | Kody |
| Sandy Tiger Sharks | Marcus |
| 1-2-3 Packers | Joe |
| Ginger Snaps | Brian |
| Emmaculate Concepcion | Jeff |
| MoneyMakers | Watson |
| Purple Drank | Kevin |
| Yakkum | Darren |
| Chase Me If You Cam | Pico |
| Munson | Dave |
| Stribling Warriors | Craig |

---

## 6. Editing pass (on every draft before building)

Revise to remove AI writing patterns and make the prose feel naturally human.

- **Narrative check first:** cut stats that don't carry the story.
- **No tidy summary phrases:** "The conclusion is simple," "The takeaway is
  clear," "The bottom line is," "Simply put," "At the end of the day," "The
  reality is," "The answer is obvious," "That said," "It's worth noting,"
  "Here's the thing," "Make no mistake."
- **No antithesis/corrective constructions:** "It's not X, it's Y," "This
  isn't about X. It's about Y," "The question isn't whether X, but whether Y,"
  "Not because X, but because Y."
- **No rule of three by default.**
- **No parallel sentence runs** ("He has the talent. He has the opportunity. He has the matchup.").
- **No mic-drop closers** that restate the argument.
- **Few one-sentence paragraphs.**
- **No setup/payoff crutches:** "Here's the problem:", "Here's where things get
  interesting:", "Which brings us to...", "The good news?", "The catch?"
- **Rhetorical questions** only where a real sportswriter would ask one.
- **Don't over-explain** ("That matters because...", "What this tells us is...").
- **No polished transitions:** "However," "Moreover," "Meanwhile," "On the
  other hand," "With that in mind," "From there."
- **Vary sentence openings and lengths.**
- **No generic AI sports lines:** "Fantasy managers should take notice," "This
  presents an intriguing opportunity," "He could provide significant value
  moving forward," "He remains firmly on the fantasy radar."
- **Final creative test:** rewrite passages that could appear in 10,000 other
  fantasy articles; delete any joke that sounds added on request and any
  comparison a real person wouldn't say.

---

## 7. Headlines
Create curiosity without clickbait. Confident, punchy, with an angle ("The Last
Unbeaten," "Marcus Shops the Top Shelf"), never generic ("Five Players to Watch").

---

## 8. Design spec
- **Format:** a single-page, phone-width (393px) scrolling PDF, sized exactly
  to the content height. Built as HTML and rendered with headless Chromium
  (Playwright) with backgrounds printed. See `build_template.py`.
- **Style:** an NFL.com news-article look. White page, bold condensed
  headlines, clean sans body, thin gray rules, small uppercase blue labels. No ESPN styling.
- **Fonts:** TeX Gyre Heros Cn for headlines and labels, TeX Gyre Heros for body
  text (web fonts are blocked in Claude's build environment).
- **Colors:**

| Token | Hex | Used for |
|---|---|---|
| Blue | `#014A88` | Labels, table header, stat numbers, Breaking box border |
| Dark blue | `#00335F` | Top bar, footer |
| Gold | `#FCBA02` | Highlights, W chips, underline accents, Game of the Week and Photo Finish frames, BREAKING chip |
| Pale gold | `#FFF6D9` | Big Brain card, undefeated rows |
| Ink | `#16181D` | Headlines |
| Body text | `#2B2F36` | Paragraphs |
| Muted | `#6A717C` | Owners, captions |
| Rules | `#E3E6EA` | Divider lines |
| Panel | `#F5F7FA` | Card headers, zebra stripes, trade swap panels |
| Win green | `#1B7F3B` | Green W in stat rows |
| Loss red | `#B3261E` | Red L in stat rows |

- **Team badges:** circular logo thumbnails, about 42px in game cards, 38px in
  On Deck, 24px in the standings table, 18px in the trade swap panel.
  Center-cropped squares. The losing team's badge is dimmed to about 60%.
- **Breaking News box:** 1.5px blue border, blue header bar with a gold
  "BREAKING" chip, condensed uppercase headline, two pale-gray swap panels with a ⇄ between.
- **Photo Finish card:** 2.5px gold border on very pale gold, a gold "PHOTO
  FINISH" tag top left, the margin in large blue condensed type top right with
  a small "MARGIN OF VICTORY" caption.
- **Logos:** use the square crops in `img/` (Chase Me If You Cam and any team
  without a logo use the generic helmet below). Joe's current logo is the
  cheesehead (`img/packers.jpg`); the Feelers logo is retired.

**The generic helmet** (keep identical to earlier editions):

```html
<svg viewBox="0 0 64 64" width="36" height="36" aria-hidden="true"><g stroke="#00335F" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"><path d="M5 40 C3 22 15 8 33 8 C47 8 56 17 56 28 L55 33 C51 32 47 33 44 35 L39 40 L36 47 C35 49 33 50 31 50 L15 50 L10 52 L7 48 Z" fill="#FCBA02"/><path d="M17 15 C25 11 35 10 45 14" fill="none" stroke="#fff" stroke-width="2.4"/><circle cx="31" cy="41" r="3.2" fill="#00335F"/></g><g fill="none" stroke-linecap="round" stroke-linejoin="round"><path d="M46 32 L61 32 L61 52 C61 54 60 55 58 55 L47 55 C43 55 40 51 39 46 M37 42 L61 42 M48 32 L45 55" stroke="#00335F" stroke-width="5"/><path d="M46 32 L61 32 L61 52 C61 54 60 55 58 55 L47 55 C43 55 40 51 39 46 M37 42 L61 42 M48 32 L45 55" stroke="#fff" stroke-width="2.6"/><rect x="44" y="29" width="5" height="6" rx="1" fill="#fff" stroke="#00335F" stroke-width="1.5"/></g></svg>
```

---

## 9. Deliverable
- **File name:** `RumbleReport_wkNN.pdf` (two-digit week, e.g. `RumbleReport_wk13.pdf`)
- **With it, a short note covering:** who won each award and why in one line;
  any facts you couldn't verify; any data that was missing or hidden in the
  screenshots; anything in the request the data contradicted.
