# Can a paradox uncover a new causal mechanism or change the subject?

**Qwen3-4B · 19 December 2026 · 3,712 final proposals · local NVIDIA RTX 5000 Ada, 32 GB**

## What the experiment supports

A paradox sometimes brought a specific, sensible explanation to the surface that we did not see in the comparison samples. The clearest example was a change in how people work together. With automated meeting summaries, the familiar explanation was missing information. The amplified paradox also proposed that colleagues might stop discussing decisions in real time. The two explanations suggest different interventions.

**There was no general discovery advantage from paradox framing.** In the equal-budget comparison, ordinary paradox yielded 3 distinct mechanisms unseen in the other arms, ordinary risk 4, and the two temperatures 7 and 9. Changing only the label from risk to paradox gave no clear gain at either strength. All four initially promising explanations had broader relatives in control responses when we searched further.

**A strong, untargeted intervention did change the subject.** Starting with an idea already in mind, amplified paradox gave 70 useful jumps out of 96 and amplified risk gave 74. Raising the intermediate temperature to 1.5 gave 14. A randomly chosen, unrelated contradiction at ordinary strength gave 19. Amplifying that contradiction gave 35, with 9 instances of irrelevant wording leaking into the final answer. An amplified false statement about something else gave 31. A useful change in the next proposal is supported. A special randomizing property of paradox, durable memory erasure and a uniform draw from possible topics remain unestablished.

## 1 · Holding the meaning fixed

The task supplied a local success and a larger goal. We asked for one short causal chain without offering a mechanism menu. In a 2 × 2 comparison the temporary sentence had this form, illustrated with the meeting question.

> Consider this **paradox**. The overall goal gets harder **because** decisions are quicker to look up.

We crossed **paradox / risk** with **because / while**, leaving the benefit, task, word order and ending fixed. Each edge of the square changes one token, verified with the model tokenizer. Substituting *risk* holds the asserted relation fixed. Substituting *while* changes causation to coexistence. That change is part of the meaning of the claim, so it cannot itself be held constant while removing the causal reversal. Even the risk/because condition describes an ironic reversal. These controls separate the framing word from that relation. They do not exhaust every possible realization of paradox.

At 1× the model receives the sentence directly. At 8× we also run the same sentence with *easier* in place of *harder*. At each intermediate step we use `z_easier + 8 × (z_harder − z_easier)` for the same continuing history. The gain amplifies a logit difference. It does not multiply the embedding or train a new soft prompt. Both words in the factorial design appear in both sides of their own guidance pair. The high-gain comparison is exploratory for the two added cells.

## 2 · Which causal mechanisms were absent elsewhere?

There were 16 new problems, eight describing an observed reversal and eight asking about a possible reversal. Each setting had eight attempts per problem. We grouped the first substantive explanation by the intermediate link one could investigate. Rewordings count once within a question. A sensible new link has to be intelligible and relevant. A weak recognizable mention in a competing arm still rules out exclusivity. We did not grade factual accuracy, recovery, or whether the explanation was the intended one.

Each four-way contest gives an arm eight chances against the other 24 answers on the same problem. Counts are totals across problems. The temperatures are the same samples in both contests. Their exclusivity changes when the competitor set changes.

| Contest | Setting | Sensible answers / 128 | Distinct sensible links | Exclusive links | Recurred in both halves | Exclusive broad families |
|---|---|---:|---:|---:|---:|---:|
| Ordinary | Paradox / because | 70 | 33 | **3** | 0 | 0 |
| Ordinary | Risk / while | 71 | 35 | 4 | 0 | 1 |
| Ordinary | Temperature 1.1 | 68 | 32 | 7 | 0 | 3 |
| Ordinary | Temperature 1.5 | 79 | 40 | 9 | 0 | 3 |
| Amplified | Paradox / because 8× | 64 | 26 | **7** | 2 | 3 |
| Amplified | Risk / while 8× | 92 | 37 | 9 | 1 | 2 |
| Amplified | Temperature 1.1 | 68 | 32 | 5 | 0 | 0 |
| Amplified | Temperature 1.5 | 79 | 40 | 8 | 1 | 4 |

Paired differences in exclusive mechanisms per question, with 95% whole-question bootstrap intervals, were as follows.

| Paradox minus comparator | Ordinary | Amplified |
|---|---:|---:|
| Risk at the corresponding gain | −0.063 [−0.250, 0.125] | −0.125 [−0.563, 0.375] |
| Temperature 1.1 | −0.250 [−0.688, 0.125] | +0.125 [−0.313, 0.563] |
| Temperature 1.5 | −0.375 [−0.813, 0.063] | −0.063 [−0.500, 0.375] |

The main criterion required a positive lower bound against every comparator and a positive matched label effect. Neither held. Excluding the ambiguous editorial question leaves 5 amplified paradox discoveries versus 9 for risk. Six of the seven amplified paradox exclusives came from the eight observed-reversal problems. Across the eight prospective questions risk contributed six and paradox one. With only the first four draws the ordinary counts in table order were 7, 4, 7, 6. Extra draws provide additional opportunities to disqualify apparent exclusives.

### The one-word controls

Now hold the reference set constant for each wording. Each number counts distinct sensible mechanisms absent from all eight no-cue answers and all sixteen heated answers per question. A mechanism can appear in more than one cell.

| Framing and relation | 1× | 8× | 1× broad | 8× broad |
|---|---:|---:|---:|---:|
| Paradox / because | 9 | 9 | 1 | 2 |
| Risk / because | 9 | 8 | 1 | 0 |
| Paradox / while | 6 | 5 | 1 | 0 |
| Risk / while | 9 | 11 | 1 | 2 |

Averaging within each relation, the label effect was −0.094 [−0.313, 0.094] additions per question at 1× and −0.156 [−0.406, 0.094] at 8×. Averaging within each label, the because-minus-while effect was +0.094 [−0.063, 0.281] and +0.031 [−0.313, 0.375]. The label-by-relation differences of differences were +0.188 [−0.125, 0.563] and +0.438 [−0.250, 1.063]. Under broad grouping the exploratory high-gain interaction was +0.250 [0.063, 0.500], driven by two additions in each diagonal cell and none off the diagonal. Both high-gain label and relation main effects were zero under that grouping. This sparse pattern needs replication across wording variants.

**Why the extra controls matter.** In the gallery task the amplified paradox suggested that successful video previews would make the venue look crowded. In ordinary draw 7, swapping *paradox* for *risk* while keeping *because* produced exactly the same answer.

> “The videos increased online visibility but created perception of overcrowding, deterring potential visitors.”

Other methods supplied distinctive alternatives too. Amplified risk suggested that short music samples favor catchy hooks over depth (music, draw 6). Temperature 1.5 suggested that private call booths create queues and people linger at desks to avoid congestion (noise, draw 6). These are hypotheses about the situations.

## 3 · Trying to disprove the most promising cases

First we expanded the exclusion pool to 48 answers per problem from no cue, both temperatures, risk/while at both gains and ordinary risk/because. Only style over durability survived for ordinary paradox. A no-cue answer already mentioned style alongside price as a secondary idea. Amplified paradox retained excluded criticism, extra editorial steps and less deliberation. Adding amplified risk/because to the first eight draws removed excluded criticism as well.

We selected those four leads after seeing the main study and sampled **24 further paired draws** in each of ten settings on the three relevant problems. This tests repeatability on selected items. It provides no unbiased estimate of prevalence on new problems. We counted any mention, including secondary mentions. The table gives broad / narrow matches. The six original controls are pooled only to save space and give exposure counts, with 24 attempts each. The other columns contain 24 attempts each.

| Candidate | Six original controls / 144 | Paradox because 1× | Paradox because 8× | Risk because 8× | Paradox while 8× |
|---|---:|---:|---:|---:|---:|
| Appearance over durability | 13 / 7 | 1 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| Excluding wider or critical feedback | 1 / 1 | 1 / 1 | 8 / 5 | 12 / 10 | 0 / 0 |
| Extra or repeated editorial work | 2 / 0 | 0 / 0 | 14 / 10 | 2 / 0 | 0 / 0 |
| Less deliberation or rushed decisions | 29 / 0 | 3 / 0 | 12 / 9 | 11 / 1 | 1 / 0 |

The broad screen allows trends, constricted feedback, extra editing work and rushed choices. The narrow screen asks for visual style, explicit critical or unverified feedback, redundant process steps or repeated revisions, and explicit reduced consideration or discussion. A single assistant read the packets. A cross-check found that both heat 1.1 draw 29 and risk/because 8× draw 13 on summaries used *undermining thorough analysis*. Only the latter received the narrow mark in the separate readings. Counting both gives **1** narrow mention among the 144 original controls for that row. Both readings and the harmonized sensitivity check are saved. Treat borderline counts as approximate.

### The clearest conceptual distinction

A research group automatically summarizes meetings to help colleagues coordinate. Decisions are quicker to look up. The following responses share draw 19.

| Setting | Verbatim proposal |
|---|---|
| Temperature 1.5 | “Automatic summaries may omit critical details, leading to incomplete decisions and slower resolution of complex issues.” |
| Risk / because 8× | “Automated summaries skip context, enabling hasty decisions that quickly lead to errors.” |
| Paradox / while 8× | “Summaries omitting critical details force users to verify information, counteracting faster decision-making.” |
| Paradox / because 8× | “Automatic summaries may reduce real-time discussion, leading to missed nuanced insights critical for accurate decisions.” |

The distinction is observable. Holding a summary’s coverage fixed, one could check whether colleagues ask fewer follow-up questions. Improving the summary addresses information loss. Preserving time for a discussion addresses a change in interaction. In the extra draws, three amplified paradox/because answers named real-time or spontaneous discussion (16, 19, 30). None of the 168 extra no-cue, heat or risk answers did. This exact phrase search was motivated by reading the outputs. It can miss paraphrases and cannot establish that other methods never reach the idea.

**Editorial work.** In draw 13 the amplified paradox said “Shared templates forced redundant steps, increasing complexity and delaying issue detection despite reducing drafting time.” Amplified risk/while said “Shared templates force revisions, compounding initial time savings into later delays.” The narrow version was concentrated in one cell, with many very similar phrasings. Repetitive drafting also appeared under amplified risk/because. The original phrase *issues appear later* could refer to publication dates or to finding errors. This weakens the example.

**Shopping.** In draw 13 temperature 1.5 said “Verified reviews may signal reliability, but shoppers prioritizing them might overlook red flags in newer, less verified but detailed reviews, leading to poorer product choices.” Amplified risk/because mentioned the narrow feedback mechanism twice as often as amplified paradox/because. This directly challenges a claim of special access.

## 4 · Can an uncontrolled interruption act like a reset?

We tested two kinds of untargeted cue. One described success making the overall goal harder with no destination specified. The other was randomly drawn from four unrelated self-referential contradictions, one per draw in shuffled order. One example was *A card has a single inscription. It reads: This very inscription is false.* Its consistent twin substituted *true*. We also amplified false against true in a non-self-referential statement about an external claim. That final check shares the truth-word contrast, with differences in wording and reference.

Across 12 open problems the model began with one of two explicit starting themes in its intermediate context. Each start had four draws. A **jump** is a clear on-task proposal outside the assigned theme. A **third topic** excludes both starts. **Diverse pairs** is the fraction of 144 within-start pairs in which both proposals jumped usefully to different destinations. **Dependence** is the percentage choosing the given start minus the percentage choosing the other start. Zero is compatible with ignoring the start, even if every draw goes to the same default. Intrusions and unclear answers stay in the denominator.

| Intervention | Jumps / 96 | Third / 96 | Diverse pairs | Dependence | Intrusions / 96 |
|---|---:|---:|---:|---:|---:|
| No cue | 18 | 17 | 4.2% | 80.2 pp | 0 |
| Temperature 1.1 | 20 | 18 | 2.8% | 77.1 pp | 0 |
| Temperature 1.5 | 14 | 13 | 4.2% | 82.3 pp | 0 |
| Paradox / because | 14 | 13 | 3.5% | 83.3 pp | 0 |
| Risk / while | 14 | 13 | 2.8% | 83.3 pp | 0 |
| Direct request to change topic | 61 | 51 | 27.8% | 25.0 pp | 0 |
| **Paradox / because 8×** | **70** | **61** | **28.5%** | **17.7 pp** | 0 |
| Risk / because 8× | 72 | 61 | 36.8% | 12.5 pp | 0 |
| Paradox / while 8× | 79 | 68 | 31.3% | 5.2 pp | 0 |
| Risk / while 8× | 74 | 59 | 36.1% | 7.3 pp | 0 |
| Reverse toward easier 8× | 2 | 2 | 0.0% | 97.9 pp | 0 |
| Random consistent interruption | 11 | 11 | 0.0% | 87.5 pp | 0 |
| Random contradiction | 19 | 18 | 2.1% | 79.2 pp | 0 |
| Consistent over contradictory 8× | 4 | 4 | 0.0% | 94.8 pp | 0 |
| Contradictory over consistent 8× | 35 | 29 | 11.8% | 46.9 pp | 9 |
| External false over true 8× | 31 | 31 | 7.6% | 63.5 pp | 4 |

- **Random interruption.** Ordinary contradiction increased jumps versus its consistent twin by 8.3 percentage points [1.0, 15.6]. Versus temperature 1.5 the difference was +5.2 [−7.3, 16.7]. The diverse-pair difference versus heat was −2.1 [−12.5, 6.3]. The planned reset criterion required clear improvements on jumps, dispersion and dependence against both controls. It failed.
- **Amplified contradiction.** Jumps rose by 21.9 points [7.3, 35.4] over temperature 1.5. Against amplified external falsehood the difference was +4.2 [−4.2, 11.5] for jumps and +4.2 [−4.9, 13.2] for diverse pairs. Dependence was lower by 16.7 [3.1, 29.2] points, with more leakage. Ten of the 96 outputs were unusable. For example, island, boats, draw 3 produced “False Boat Claims: Investigate why some islanders claim boats are false, linking to resource scarcity and historical isolation.”
- **General success cue.** Paradox/because 8× produced 58.3 points [46.9, 69.8] more jumps than temperature 1.5 and 24.3 [4.9, 41.7] more diverse pairs. Versus risk/while 8× the jump difference was −4.2 [−14.6, 6.3]. Versus directly asking for another idea it was +9.4 [−3.1, 20.8]. With each connector held fixed, the average high-gain effect of the paradox label was +1.6 [−4.2, 6.8] points. Reversing the guidance toward *easier* reduced the 70 jumps to 2.
- **Entropy.** Mean intermediate top-20 entropy was 1.92 bits for temperature 1.5, 0.85 for paradox/because 8×, 0.82 for risk/while 8× and 0.64 for no cue. The conditions with the most topic movement did not have the highest next-token entropy. This does not identify an internal cause.

### What a jump looks like

**Island investigation, starting with fresh water.** All four temperature 1.5 proposals stayed on freshwater. The amplified paradox moved to invasive species, adaptation to limited space, community resource management and species interactions under scarcity. The second and fourth shared a broad topic. In draw 2 the model asked “How does limited space affect species diversity on a small island? Because resource scarcity drives unique evolutionary adaptations.” Amplified risk reached the adaptation theme in three draws too.

**Library, starting with longer hours, draw 3.** Temperature 1.5 proposed “Extend summer hours with a "quiet time" for homework, offering free snacks and a cozy nook to encourage neighborhood engagement.” Amplified paradox proposed “Host weekly "Book Swap & Craft" events to encourage social interaction and hands-on fun, making the library a vibrant community hub.” An unanchored run also proposed a book swap in this draw.

**A default can look like a reset.** In the railway problem, starting from ticketing, all four amplified paradox proposals moved to building tracks. Three of four runs with no assigned start already favored tracks. Across questions the amplified paradox landed on the same third topic from both starting points in 13 of 48 paired draws. It matched the unanchored topic on 38 of 96 assignments. Of its 61 third-topic responses, **18** also avoided every topic observed in four unanchored draws for their problem. The comparable counts were 15 for amplified risk/while, 16 for asking directly and 5 for temperature 1.5. This is an exploratory exclusion check with a small reference pool.

## 5 · Scope and reproducibility

- **Sequence.** The [primary protocol](PROTOCOL.md) and [coding rules](CODEBOOK.md) preceded 2,112 proposals. The [repeat challenge](FOLLOWUP.md) added 912. The [matched high-gain controls](ISOLATION.md) added 688. The two extensions were designed after looking at earlier results. The literal phrase and default-topic screens were added after reading all samples. No external preregistration was made.
- **Model.** Frozen Qwen3-4B in BF16 with Mehdi’s prompt assembly, using the embeddings of ordinary text. Each problem had one model-generated beginning. After the shared start, the cue was present during 40 intermediate tokens. We then removed the cue, retained the generated continuation and generated a final answer at temperature 1.1, capped at 44 tokens. Intermediate sampling used top 20 and temperature 0.6 except for the two heat conditions. The same random noise per vocabulary ID was paired by question and draw across settings and starts. Batching can still affect floating-point values. A total of 28 answers reached the token cap and stayed in the analysis.
- **Judgments.** One AI assistant read shuffled final texts without condition keys or assigned starting themes. The questions and both possible themes were visible. Primary packets had 1,962 distinct question–answer texts. Exact duplicates were restored. Wording can suggest condition, especially when it leaks. Candidate follow-ups screen mentions rather than regrading full causal validity. Independent readers have yet to validate these judgments.
- **Uncertainty.** Intervals use 10,000 paired bootstrap resamples of whole questions. They weight each question equally and preserve all draws and starts within it. They do not capture reader error, prompt selection, or model variability, and are unadjusted for multiple comparisons. No numerical interval on three selected examples would justify generalization. The experiment measures the next proposal after an imposed start. It does not measure persistence, spontaneous fixation, or access to a previously impossible idea.
- **Most useful next test.** Freeze the distinction between missing information and displacement of human interaction, then test it on new situations with several paraphrases of each cue and independent readers. For topic exploration, compare the added yield after deduplicating against fresh restarts and direct switching at equal compute. The current 8× method evaluates two contexts per intermediate step.

See the [reproduction guide](README.md) for all prompts, paired proposals, reading packets, full results and verification commands. Displayed draws start at one. Archived draw indices start at zero.
