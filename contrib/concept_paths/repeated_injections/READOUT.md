# Final decoding check

We designed this exploratory extension after the two earlier analyses. Guided answers had higher mean token entropy during the final answer phase even though all used the same final temperature. Does the difference in new proposals persist if the answer is written greedily?

Reuse all 96 shared histories and each branch’s archived 40 intermediate tokens. Rebuild the final context with the temporary insert absent. Emit up to 28 tokens by argmax for repeated paradox, risk/while, high intermediate temperature and the two entropy-matched controls. Also extend temperature 1.5 into the final answer on the high-temperature branch with the same random races as the original heated branch. The same random generator is advanced by 40 full-vocabulary draws before sampling. Confirm an internal replay at 1.1 to check for batch-dependent numerical drift.

These 576 readouts reuse intermediate sequences. They are clustered by original question and cannot be treated as new independent histories. Use the same new-topic test and restore earlier labels for identical strings. Read any remaining texts without treatment names. Greedy decoding eliminates randomness during the answer, leaving sampling of the intermediate sequence intact. It does not make the underlying predictive distributions equally sharp.
