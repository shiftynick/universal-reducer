# Can one algorithm exploit every pocket of reducibility?

Findings as of 10 December 2026. This version replaces the one of 13 November. It was revised after a check against published work, written up in [LITERATURE.md](LITERATURE.md), and two independent reviews, one that tried to break the code and one that tried to break the conclusions. One result was wrong and several claims were overstated; "What the review changed" near the end lists them. Every number here comes from the code in this folder and can be reproduced, except where it is credited to a reviewer; see "Running it".

## The question

Stephen Wolfram's idea of computational irreducibility says that for many systems the outcome can in effect be found only by running every step. Where a shortcut does exist, he calls it a pocket of reducibility.

The question explored here: **can every pocket, from any system, be translated into one common form, so that a single fixed algorithm performs the shortcut?**

Terms as used throughout:

- A **reducer** predicts the state at step n with much less work than running the system that far. Predicting the whole state, one exact feature of it, or an approximate summary all count. "Much less" matters. A modest saving is available for every rule of the kind tested here, with no pocket involved ([Natal and Al-saadi 2024](https://arxiv.org/abs/2409.07065)), so a small saving does not count. The best pockets below need work that grows only with the number of digits of n.
- A **translator** rewrites one system's pocket into the common form. Finding the translation is treated as a separate job from carrying out the shortcut.
- **Universal** was meant in the strongest sense: any system, every pocket, and as good as any reducer built specially for the job.

Theory settles the strongest sense before any experiment.

- **No reducer can be as good as every specialised one.** [Blum's speedup theorem](https://en.wikipedia.org/wiki/Blum%27s_speedup_theorem) (1967) shows that some functions have no best program: every program that computes one has a much faster rival. Those functions are built artificially, and nothing says natural systems behave that way, but the general promise cannot be kept.
- **The nearest thing to a universal reducer is known, and it is hollow.** [Hutter (2002)](https://arxiv.org/pdf/cs/0206022) describes one algorithm that, given only a way to run a system, comes within a factor of five of every shortcut that can be proved correct, plus a fixed overhead. It works by listing all programs and all proofs, and the overhead is far too large to use.

The useful question is the smaller one tested here: how much of the reducing can one small algorithm do, and how much is left to the translator?

## The short answer

- **Doubling does the reducing by itself for one kind of pocket.** For three more kinds the translator supplies a map and doubling does the rest. For the remaining kinds the algorithm supplies a count or a schedule and none of the work.
- **"Fits the form" turned out to measure nothing.** The form lets a translator supply any code, so everything fits, fast multiplication included. The first version's tally of seven kinds that fit and one that did not is withdrawn.
- **Doubling's own reach has a limit that can be stated.** On multiplication it arrives at the school method. The fast method is 3 times cheaper at 1,000 bits, 7 times at 10,000 and 18 times at 100,000, and the gap keeps growing.
- **Finding pockets automatically works by noticing repeats, and it is close to all or nothing.** Measured by how fast its memory grows, reuse reduces 92% of the simplest family of rules and 56% of a larger family completely, 1 to 2% partly, and the rest not at all. A later search for finite-machine formulas found nearly the same pockets as reuse, with different blind spots, and on the larger family it found none that reuse had missed.

## Method

The single algorithm is doubling, in [engine.py](engine.py). It is given a "step object" that stands for "advance one step" and a way to combine two such objects into "do one, then the other". It builds objects for 2, 4, 8 steps and so on, and reaches step n in at most about twice as many combines as n has binary digits. Step 10^18 takes 82.

A translator supplies four things: the step object, how to combine two of them, how to carry one out on a state, and how large one is.

Kinds of pocket were added one at a time, starting from a catalogue of eight written from memory: repetition, nesting, self-combining rules, disguise, invariants, compressible states, averaging out, and emergent objects. Every result was checked against running the system step by step.

Most test systems are elementary cellular automata: a row of black and white cells in which each cell's next colour depends on itself and its two neighbours. There are 256 such rules, known by number. A "ring" is a row with its ends joined.

## Scoreboard

| Kind of pocket | Example tested | What the translator supplies | Where the work is done |
|---|---|---|---|
| Self-combining rules | Fibonacci numbers; rules 60, 90, 128 and 150 on a ring of 101 cells; adding a number over and over | The rule itself | In the algorithm's combines. 16 of the 256 rules can be run this way from every start. |
| Nesting that depends on the start | Rules 18 and 22 | A map onto rule 90, and a condition on the starting state | In the combines, once mapped. Eight rules besides rule 90 itself hide a copy of it when the black cells are thinly spread. A crowded start is correctly refused. |
| Blurring | Rule 146, which is chaotic, blurs exactly to rule 128 in blocks of three cells | A map from blocks of cells to single cells | In the combines, but there is little left to predict. 35 rules have a blurred version that moves; for 31 of them the blurred picture went all one colour within 8 blurred steps from every random start tried. Only rules 105, 153, 165 and 195 keep information. |
| Averaging out | 20,000 random walkers on a ring of 51 cells | A map from walkers to the share in each cell, and a tolerance | In the combines. The largest gap was 3.8 times the expected sampling noise, and a drifting crowd correctly fails. |
| Repetition | Rule 30 on a ring of 18 cells | The loop, which it found by running 3,569 real steps | In the translator. The algorithm only counts its way round the loop. |
| Invariants | The number of cars in rule 184, a traffic model | The fact that the number never changes | Nowhere: there is nothing to compute. Five rules keep their count of black cells. |
| Reuse | Rules 90, 126 and 110 from one black cell on an endless line | Recipes and a cache | In the cache, when the recipe is carried out. The algorithm supplies the schedule of doublings. |
| Fast multiplication | Two large numbers | Recipes | In the translator, when the recipe is carried out. The algorithm supplies a schedule of 5 to 16 combines. |

The first version of this table had a column "added to the form" and scored each kind as fitting or not. That scoring is withdrawn. "Combine" and "carry out" can be any code, so the form was never a restriction: it could run any program from the first step, and the test agreed at the start (if the form has to grow into "run any program", the result is hollow) could not fail in the way intended. What stayed fixed is the 15-line doubling loop. Around it, the wrapper that holds a translation gained seven options along the way: a state map, a condition on the start, several real steps per pocket step, a feature, a tolerance, a cost report and a head start.

The honest reading is the last column. One kind of pocket is doubling. Three reduce to it through a map. In the other four the algorithm contributes a count or a schedule.

The rule 146 result was already published by [Israeli and Goldenfeld (2004)](https://arxiv.org/abs/nlin/0309047), who searched for blurred versions of all 256 rules. An independent re-run of that kind of search matched this project's for every rule.

## Two routes under one form

The kinds above the reuse row are the **formula route**. The translator proves that the pocket exists and hands over a finished small object. The cost is known in advance, and each kind needs its own translator.

Reuse is the **memory route**, in [reuse.py](reuse.py). It follows the idea behind the Hashlife algorithm: store the row as a tree of pieces with identical pieces stored once, and remember the result of advancing each piece. Where the pattern repeats in space or time, no work is done twice. One translator serves every rule and is given no proof and no knowledge of the rule.

The price is that the step object is no longer a finished thing. It is a recipe ("this, then that"), and all the work happens when the recipe is carried out. The cost is known only afterwards, as the number of cache entries filled.

| | Formula route | Memory route |
|---|---|---|
| Translator | One per kind, and it must prove the pocket | One for all rules, and it knows nothing |
| Cost | Known in advance | Known only afterwards |
| When there is no pocket | It refuses | It fills memory until stopped |

Reuse reached step 10^18 from one black cell with 436 cache entries for rule 90, 910 for rule 126 and 53,065 for rule 110. Rule 30 gets no such help: 23,269 entries for 1,000 steps and 119,612 for 3,000 steps, against 63 and 79 for rule 90.

Neither route covers the other. The memory route cannot do Fibonacci or averaging. The formula route cannot find a pocket nobody has proved.

## A measured scale

[spectrum.py](spectrum.py) replaces pass or fail with a measurement. For each rule and start it jumps by reuse to step 2, 4, 8 and so on up to 2^60, each time from an empty cache, and records how the number of cache entries grows with the number of steps n. A jump is stopped once it fills two million entries.

Nearly every rule lands at one of two ends. Each rule is placed by its worst result over three random 40-cell patches.

| Family | Cache grows only with the number of digits of n | In between | Baseline |
|---|---|---|---|
| Elementary (all 256) | 236 (92%) | 2 (1%) | 18 (7%) |
| Wider, depending only on the number of black cells (all 64) | 40 (62%) | 0 | 24 (38%) |
| Wider, random (300 sampled) | 169 (56%) | 5 (2%) | 126 (42%) |

"Wider" rules are those where each cell looks at two neighbours on each side; there are about four billion.

- **First column: reuse reduces the rule completely.** The jump to 2^60 succeeds, or the cache adds a fixed amount per doubling.
- **Baseline: no pocket found.** The cache grows like n to the power of about 1.5 at the sizes reached, between 4,000 and 65,000 steps. Running every cell would be the power 2. Rules 30 and 45 give counts within about 5% of each other. Across the column the fitted power runs from 1.1 to 1.75, with nine in ten between about 1.4 and 1.7, so this is what reuse does on rows with no pattern. It is the kind of modest saving every rule gets, not a pocket.
- **In between: a handful of cases grow like the square root of n.** Rules 169 and 225 from one black cell, rules 54 and 147 from some patches, and one wider rule. Two more wider cases grew like n to the powers 0.3 and 0.7. Rule 169 from one cell draws a nested pattern that drifts sideways one cell per step. Reuse recognises a repeated piece only at certain offsets, a known weakness of Hashlife, so a formula would probably do better here. That reading has not been tested. Four more wider rules had powers between 0.8 and 1 but were stopped too early to tell apart from the baseline.

A scale was expected and two values were found: reuse captures a rule's pattern either entirely or not at all. The literature check found no earlier use of cache growth as a measure, within a small search.

## Formulas by finite machine

[automatic.py](automatic.py) searches for a formula without starting from a hand-picked family of rules. It looks for a small machine that gives the colour of any cell by reading the digits of the step number and the position, lowest first. The work grows only with the number of digits, so a cell at step 10^18 costs about sixty moves. Pictures drawn this way are called automatic; rule 90's is the textbook case ([Rowland and Yassawi](https://arxiv.org/abs/1209.6008)).

The search draws a rule's picture for a few thousand steps, samples it on coarser and coarser grids, and stops if the number of different samples stops growing. Those samples are the machine's states. It then checks the machine against the cells drawn, and against reuse at steps 100,003 and 1,000,003. It tries frames that drift sideways at up to one cell per step, and two scalings: time and space both halved, or time quartered and space halved, which fits patterns whose width grows like the square root of the number of steps.

**Rule 169 has a formula, and reuse was leaving most of it unused.** Seen from a frame that drifts with it, rule 169 from one black cell is a counter: a cell flips when the two cells to one side of it are both black. A 30-state machine, read off the first 16,384 steps, matches all 196,737 cells that differ from the background at step 8,589,934,597. Reuse needs a cache that grows like the square root of the number of steps for the same picture. Rule 225, its mirror image, has the same kind of machine.

Over all 256 rules, with the same starts as the measured scale:

| | Machine found | Reuse reduces fully |
|---|---|---|
| From one black cell | 243 | 245 |
| From every one of three random patches | 212 | 236 |

- **From one black cell the two routes are close but differ.** The machine gets rules 169 and 225, which reuse only partly reduces. Reuse gets rule 110's family (110, 124, 137, 193), where the machine finds nothing within the 4,096 steps it draws. Why was not investigated.
- **From patches the machine never beats reuse.** It found a machine from every patch for 212 rules, all of them also reduced by reuse. Reuse fully reduces 24 more, among them the rules that are chaotic from crowded starts but predictable from small ones (18, 122, 126, 146, 182). For 17 rules the machine was found from some patches only. These failures are not proof that no machine exists: the search sees a limited window and a limited number of steps, and a long start-up before the pattern turns regular defeats it.
- **No false formulas were seen.** All 905 machines found passed the checks against reuse at steps 100,003 and 1,000,003, covering up to 50,000 cells per step each.
- **Machines from patches are larger**: a median of 78 states and at most 477, against a handful from one cell.

So the two automatic routes find nearly the same pockets in this family, with different blind spots: reuse misses patterns that repeat only at offsets that are not powers of two, and the machine search misses patterns with a long start-up. Neither found anything from one black cell for rule 30's family, rule 45's family or rule 73.

**On the wider rules the machine search found nothing that reuse had missed.** It was run on the same 364 wider rules and the same four starts as the measured scale, with frames drifting at up to two cells per step:

| | Machine found | Reuse reduces fully |
|---|---|---|
| Counting rules (64), from one black cell | 50 | 51 |
| Counting rules, from every patch | 32 | 40 |
| Random rules (300), from one black cell | 164 | 205 |
| Random rules, from every patch | 98 | 169 |

Every one of the 661 rule-and-start pairs where a machine was found is also reduced fully by reuse, and the search found no machine where reuse reduces only partly. All 661 passed the checks against reuse at steps 100,003 and 1,000,003. The census also had a fallback check, running step by step to step 16,384 for machines that reuse could not check, but it was never needed. The machines are larger here: a median of 92 states and at most 1,499.

So the 42% of random wider rules where reuse finds nothing from patches gained no pocket from this search. That is evidence, not proof, that they have none: the search draws only 4,096 steps, tries only two scalings, and missed many pictures that reuse handles.

## Where doubling stops: fast multiplication

Multiplying is adding a number to itself many times. Given only that, the algorithm turned about 10^3,010 additions into about 15,000 combines for two 10,000-bit numbers. That is the school method of multiplication in its binary form. The two are the same textbook idea, so this is a restatement and not a discovery.

Karatsuba's fast method gets the same product with less work, and the gap grows: 3 times less at 1,000 bits, 7 times at 10,000 and 18 times at 100,000, counted in single-bit additions.

The fast method does go through the unchanged algorithm, in the same way reuse does. The step object is a recipe for multiplying one-digit numbers, and combining two recipes records "this one for the low digits, that one for the high digits". The algorithm builds the full recipe in 5 to 16 combines, and carrying it out is the fast method, at 1.0 to 1.5 times its cost. All the work is in the translator. This construction came from the review; the first version of this write-up said the fast method "does not fit", which was wrong as worded, since reuse fits in exactly this sense.

What remains true is narrower. If step objects must be finished numbers and combining them is the only work allowed, each combine handles a number at least as long as the one being multiplied, and at least one combine is needed per binary digit of the multiplier. That is the school method's cost, and the fast method cannot be reached. This argument is our own inference from a standard result and was not checked at source. The review found one exception of the expected kind: a multiplier whose bits repeat can be handled far below that cost, because a repeat is itself a pocket.

The fast method was also already hiding inside the first row of the scoreboard. Exact Fibonacci multiplies huge numbers with Python's built-in multiplication, which is itself a fast method.

## Can finding the translator be automated?

[finder.py](finder.py) takes a rule number and tries every route that needs no human insight. Four routes carry a proof (direct, hidden rule 90, count, blur). Two are measurements within a budget: watching for the row to settle into a loop, and reuse.

| Strongest thing found for a rule | Rules |
|---|---|
| The whole row, from crowded random starts | 221 |
| The whole row, but only from a small patch on a blank line | 15 |
| The whole row, but only from special starts such as one black cell | 9 |
| Nothing | 11 |

- **Most rules are simply tame.** 217 of the 221 settle into a loop quickly. Published counts of ordered elementary rules are similar ([Li and Packard 1990](https://content.wolfram.com/sites/13/2018/02/04-3-3.pdf) give 82%).
- **One black cell is a weak test.** Reuse reached step 10^18 from one black cell for 245 rules, but by then the cell has died out in 42 of them and the pattern holds fewer than 200 black cells in another 128. Only 75 still have a pattern of any size to predict.
- **Chaotic rules turned predictable from small starts.** Rules 18, 122, 126, 146 and 182 are chaotic from a crowded start, yet reuse reached step 10^18 from every one of 12 random 40-cell patches. The cost rises with the width of the patch. With 12 patches at each width, 14 of the 15 rules in the second row passed every patch at 40, 80 and 160 cells, and only 7 did at 320 cells.
- **Nothing found** for rule 30's family (30, 86, 135, 149), rule 45's family (45, 75, 89, 101), and rules 73, 169 and 225. This is not proof that no pocket exists. For rule 30 the question is open: one of Wolfram's three [Rule 30 prize problems](https://writings.stephenwolfram.com/2019/10/announcing-the-rule-30-prizes/) asks whether working out the nth cell of its centre column needs at least about n steps of effort.
- **It missed formulas a person knows.** Rules 105, 153, 165 and 195 are additive rules with the output colour flipped, so an exact formula exists from every start. The finder got only a blurred version and the small-patch pocket.
- **The proof-carrying routes found formulas only where someone had looked.** They found something for 97 rules, each inside a family of formulas designed by hand in the earlier steps. The machine search, added later, does not need a hand-picked family; see "Formulas by finite machine".
- **The middle rows depend on the random starts drawn.** Over twelve seeds the four rows held 219 to 222, 13 to 17, 7 to 11 and 10 to 11 rules. The rules that move are 41, 73, 97, 107, 110, 121, 124, 137, 147, 181 and 193.

The two routes that need no design were then run on the wider rules, in [wider.py](wider.py).

| Family | Settles into a loop | Restless, but reducible from every small patch | Restless, reducible only from one cell | Nothing found |
|---|---|---|---|---|
| Elementary (all 256) | 85% | 7% | 4% | 4% |
| Wider, depending only on the number of black cells (all 64) | 53% | 6% | 20% | 20% |
| Wider, random (300 sampled) | 38% | 12% | 16% | 34% |

The high success rate on elementary rules was largely a fact about how tame they are.

The split between the first two columns depends on how long the test waits for a loop. For elementary rules the share that settles only creeps up, from 85% at the 20 ring-widths used above to 87.5% at 320. For a fresh sample of 300 random wider rules it rises from 38% to 49% at 80 ring-widths and 54% at 320, with no sign of levelling off, and the second column shrinks from 14% to 3%. Most "restless but reducible" wider rules are slow settlers. The first version said this column held up in the larger family; that is withdrawn. The steadier figure is the first column of the measured scale, which needs no waiting time: 56%.

## Limits, and what was not verified

- **Experiments cannot prove universality or its absence.** They show how far one algorithm reaches. The general answer comes from the theory cited at the top.
- **The world tested is small.** Apart from Fibonacci, random walkers and multiplication, every test was on one-dimensional, two-colour cellular automata.
- **Emergent objects were never tested on their own.** Gliders and the like would mean moving to two dimensions. This is the one kind in the catalogue left untried.
- **The catalogue is incomplete.** The literature check found no published list of kinds of shortcut, and three kinds this one lacks: algebraic structure beyond additive rules ([Moore 1997](https://arxiv.org/abs/adap-org/9701001)), pruning of patterns that can never appear, and a scale for how much faster a shortcut is.
- **The measured routes depend on chosen budgets.** A few rules sit close to them. Rule 110's family settles on rings up to 244 cells, but slowly, and one start on a 976-cell ring had not settled after 200 ring-widths of steps, so it is counted as not settling. Rule 41's family lands on both sides of the settling limit.
- **The patch test is all or nothing.** A rule must pass all 12 patches. Rules 110, 124, 137 and 193 each pass a single patch 93 to 97% of the time, so which row they land in is close to a coin toss. Rules 54 and 147 pass about 80% of patches and rule 73 about a third, yet they sit in the bottom two rows of the census.
- **Jumps to step 10^18 cannot be checked by running the system.** They are checked by step-by-step running for the first few thousand steps, by known formulas for the number of black cells (rules 18, 90, 105 and 150), and by testing that a jump of a+b steps equals a jump of a steps followed by one of b. The code reviewer added an independent check; see "Confirmed" below. The averaging row shows the risk: it passed every check to step 300 and was wrong at 10^18.
- **The wider family is only partly checked.** The sample of 300 gives an error of about 5 percentage points either way. Of the 36 restless-but-reducible random rules, 8 were confirmed against step-by-step running to step 1,500. Only the machine search was run on the wider rules, among the formula routes, so "nothing found" there still includes any rule with a formula of another kind.
- **The measured scale stops at two million cache entries.** Baseline rules reach only 4,000 to 65,000 steps before that, and the power of about 1.5 is a fit over that range, not a limit for large n.
- **The random walkers used a random number generator**, not a system whose own details average out.
- **The literature check was small**, about twelve searches on each of five topics. "None found" means only that. Its own list of unverified points is at the end of [LITERATURE.md](LITERATURE.md).

## What the review changed

Wrong, and fixed:

- **The averaging row's jump to step 10^18.** The predicted shares added up to 0.28 where they should add up to 1. Rounding error in the total doubled at every doubling, and the row had only been checked to step 300. The shares are now rescaled at each combine, and the jump is checked against the known answer, an even spread.
- **"Fast multiplication does not fit the form."** It fits in the same weak sense as reuse; see above.
- **The multiplication gap of 7, 18 and 47 times.** The three methods were not priced alike: the algorithm was charged for doubling a number, which is a shift and was free elsewhere, and the school method was charged for blank rows. Priced alike, the algorithm's count and the school method's agree to within 1%, and the gap to the fast method is 3, 7 and 18 times.
- **A silent failure in the memory route.** Its combine only handles the recipe shapes the algorithm's doubling builds. Any other shape tripped a check, and with Python's checks switched off (`python3 -O`) it returned a wrong row. No result here was affected, because every jump goes through the algorithm. It now raises an error either way, and `run.py` and `wider.py` refuse to run with checks switched off.

Overstated, and reworded:

- **"Seven kinds fit a single form."** The form excluded nothing, so the tally measured nothing.
- **"It found a pocket for 245 of the 256 rules."** That was the one-black-cell test alone, which is weak.
- **The blurring row.** Correct, but for 31 of the 35 rules the blurred picture is blank almost at once.
- **The restless-but-reducible column for wider rules.** It mostly empties when the test waits longer.
- **Three sentences in the framing.** Irreducibility was stated as "the only way is to run all n steps", where Wolfram writes "effectively" and "appears"; a reducer was defined as anything faster than running n steps, which every rule satisfies; and the Rule 30 prize was described as being about whether rule 30 has a pocket, where only one of its three problems concerns a shortcut, for one cell.

Confirmed:

- **The earlier doubt about rule 110.** Israeli and Goldenfeld's only predictable blurred version of rule 110 is the same trivial five-cell one found here.
- **The settling shares.** 85% and 38% are in line with published counts of 82% and 41%.
- **The formulas used as checks** for rules 18, 90 and 150 match the published sequences.
- **The code.** The code reviewer found no error in the engine, the memory route, the finder or the proved routes. Their own step-by-step simulator agreed with reuse on about 2.2 million rows and counts, covering all 256 elementary rules and about 170 wider ones. Their own separately written Hashlife agreed on 1,867 jumps to step 10^18 or near it, across 246 elementary and 154 wider rules. These figures are the reviewer's and were not re-run here.
- **What the reviews tried and failed to break:** that 217 rules settle; the list of 11 rules with nothing found, which is the same at twenty times the budget; that rule 30 gets no help from reuse; and that something is found for about two thirds of random wider rules. Two other samples of 300 wider rules gave "nothing found" for 30% and 27%, against 34% here.

## Open directions

- Emergent objects, by trying reuse on a two-dimensional system such as the Game of Life.
- Moore's algebraic decomposition, the other published method that produces formulas, has not been automated.
- The machine search with longer drawings and more scalings, for rule 110's family and the many pictures it missed that reuse handles.

## Running it

Needs Python 3.10 or later and nothing else.

- `python3 run.py` checks every pocket against step-by-step running, then prints the scoreboard and the census of all 256 rules. Under a minute. It refuses to run under `python3 -O`, which would switch its checks off.
- `python3 wider.py` runs the census on the larger family. About six minutes.
- `python3 extras.py` prints the remaining numbers on this page: the one-cell split, the blurred pictures, the census over twelve seeds, wider patches and waiting times. About two minutes on eight processor cores.
- `python3 automatic.py elementary` and `python3 automatic.py wider` run the machine search on the same rules and starts as the measured scale and write `automatic_elementary.json` or `automatic_wider.json`. About 40 minutes and two hours on eight processor cores.
- `python3 spectrum.py show spectrum_elementary.json` and `python3 spectrum.py show spectrum_wider.json` print the measured scale from the stored measurements. `python3 spectrum.py elementary` and `python3 spectrum.py wider` repeat the measurements, in about 3 and 45 minutes on eight processor cores.

| File | What it holds |
|---|---|
| [engine.py](engine.py) | The single algorithm. Unchanged since the first step. |
| [translators.py](translators.py) | The common form and the translators of the formula route. |
| [reuse.py](reuse.py) | The memory route. |
| [clever.py](clever.py) | Multiplication four ways. |
| [finder.py](finder.py) | The pocket finder. |
| [run.py](run.py) | All checks, the scoreboard and the census. |
| [wider.py](wider.py) | The larger family of rules. |
| [spectrum.py](spectrum.py) | The measured scale, with its stored measurements in the two JSON files. |
| [automatic.py](automatic.py) | The search for finite-machine formulas, with its results in the two `automatic_*.json` files. |
| [extras.py](extras.py) | The checks behind the remaining numbers on this page. |
| [LITERATURE.md](LITERATURE.md) | The check against published work. |
