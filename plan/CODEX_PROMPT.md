# Codex execution prompt

Copy the text below into the session that will conduct the study.

~~~text
Work in /home/meow/Documents/repos/llm-paradox-dynamics. Read plan/RESEARCH_PLAN.md and plan/COMPUTATIONAL_PLAN.md. Begin implementation once I provide access to the GPU host. Start Phase 0 with a real generation and automated review on the assigned GPU. Use one GPU, targeting 30 GB of VRAM with a 32 GB ceiling, and complete all phases through the final report. Keep access details out of Git.

Run all model inference, automated judging, prefix replays, recovery training, controls, transfer tests, and substantive numerical analysis on that GPU. Verify device placement and stop any job that would offload computation. If access drops, resume from verified progress when it returns. Measure which logical, affective, and mixed conflicts produce gridlock, what context survives, and whether a stall yields a feasible new idea. Use frozen reviewers and checkable evidence. Report disagreements, empty cells, and null results. Draw anecdotes from this project’s own registered runs, with exact excerpts and comparison branches in the figures and manuscript.

Commit and push directly to main after each verified milestone and during long phases. Push only to origin/main and create no other branches. Keep caches, full run archives, and large intermediate checkpoints outside the checkout. Track all necessary code, key results, complete selected cases, figure inputs, and every figure. Deliver root-level report.tex with all appendices, references.bib, and the compiled report.pdf, with local figures in figures/. Rebuild the figures and PDF from the committed evidence and verify the final remote commit.
~~~
