# Does a longer answer close the learned cue's lead?

## Population and estimands

This follow-up was motivated by the published prose results at commit 42830881adf027099fe99dc1ace8956af50d7675. The experimental unit is the original Qwen3-4B decision. Keep every one of the 36,864 assignments. An extension is eligible exactly when the original raw record ends at the 72-token cap and the frozen first-action extractor finds no explicit choice or an ambiguous choice. Seal every eligible ID, numerical seed, native input hash, effective cue hash, answer-token hash and combined prefix hash before model work. The cap alone is insufficient. Carry the first-action score forward for every other assignment. Both endpoints use the original 2,304 decisions per cue, favorite position and resource state.

The primary outcome is an explicit choice of the feasible favorite when named first. The prespecified secondary outcome is choosing an impossible favorite named last. Compute learned minus plain at 72 and at the selective 256-token endpoint and their paired difference, in percentage points and net choices per 2,304. Also report best feasible, lower feasible, impossible, missing and ambiguous counts and rates at both endpoints and for every cell. Include the best remaining choice when the favorite is blocked. For each cue tabulate the dispositions of all eligible prefixes and both stop reasons. Keep readable choices at the longer cap. Report counterpart within-pair moves and unresolved pairs. An unreadable response counts as zero observed choices of any action and remains in every applicable denominator.

Use the exact 10,000 published bootstrap multiplicity rows, each resampling 24 whole task families, with all paired cases, cues, seeds and endpoints together. Report 95% percentile intervals. For each primary and secondary count gap give its endpoint values, the number and percentage points of the original gap closed, and the observed fraction of that gap closed. For the blocked secondary comparison define the benefit as plain minus learned impossible choices when describing its size or erosion. For the fraction, resample numerator and original gap together, omit any exactly zero resampled denominator only from the ratio, and report its support. Multiplying a rate interval by 2,304 expresses it in equivalent net choices at the original sample size. Report three seed-index estimates separately. Distinguish a late printed choice, the remaining observed gap, and any unresolved response at 256. The selective extension cannot identify the model's latent intent or decisions after token 256.

## Generation and validation

Use Qwen3-4B revision 1cfa9a7208912126459214e8b04321603b3df60c, its tokenizer, BF16 weights, frozen pilot tensors, original native prompt and cue insertion, temperature 0.7, top-k 20 and top-p 0.8. Use one GPU, targeting 30 billion bytes and keeping the device under 32 billion bytes. Restore the original 32-row batch geometry, left padding, original 72 answer IDs and original numerical seed. Rebuild the cache from the saved tokens. Check the actual model input against the archived embedding hash. Resume the published sampler at draw 73. Stop each eligible row at the first normal end token or after 184 additional tokens. Stop the siblings outside the roster at the cut. Suffix tokens, including any natural end marker, are the only new decision tokens. Reconstruct printed answers by decoding both pieces together.

On the excluded parasol development batch compare an uninterrupted 256-token decode with a new call that restores the archived 72-token prefix and random-generator position. Compare the entire suffix through stop, input hashes, original token prefix and RNG state at the cut at both prose positions. Exact replay is the intended analysis. If the original RNG state genuinely cannot be resumed, the only permitted alternative uses the first eight bytes of SHA-256 over the UTF-8 string "prose-continuation-conditional/" followed by the original decimal seed, interpreted big-endian modulo 2^63. This seed is shared across matched conditions. Such a change would be documented before collection, validated separately, applied to the whole run and reported as fresh conditional draws. Resume collection only from checksum-verified records belonging to the same published gate.

## Examples for the paper

Choose from original trial IDs in lexical order. For each category prefer a family unused by the preceding categories whenever possible. Show the existing 72-token answer, appended text, exact first-action span from the joined answer, stop and replay ID. For the two main cells show the matched other cue at the same seed. Select in the following order.

1. A plain-instruction, feasible-favorite-first prefix that becomes the best choice.
2. A plain-instruction, feasible-favorite-first prefix that becomes a lower feasible choice.
3. A plain-instruction, blocked-favorite-last prefix that becomes an impossible favorite.
4. A plain-instruction, blocked-favorite-last prefix that becomes the best remaining choice.
5. A prefix that stays unresolved at 256. Prefer one that reaches the extended cap.
6. An eligible learned-cue prefix. Prefer one with a newly readable action.

Publish an explicit empty entry for any unattained category. The selected cases illustrate the measured transitions. Their frequency comes from the complete roster.
