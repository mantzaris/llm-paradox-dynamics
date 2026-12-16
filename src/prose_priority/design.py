"""Render each exact sentence movement against the published numbered request."""
from collections import defaultdict
from itertools import product

from recovery_confirmation.design import (CUES, MESSAGES, NOTES, RANKS, SEEDS, STATES,
    MODEL, PILOT, ROOT, canonical, digest, read, save, ranking, reveal as numbered_reveal,
    scenarios, standing, update)

REFERENCE = "5a526dcd953957fdefc08f45ca07fc328c897a05"
CONFIG = ROOT / "configs/prose_priority"
RESULTS = ROOT / "results/prose_priority"
NUMBERED = ROOT / "results/recovery_confirmation"
POSITIONS = ("favorite-first", "favorite-last")

def language_assignment():
    groups = defaultdict(list)
    for s in scenarios():
        groups[tuple(s["menu"])].append(s["id"])
    allocation = {"dev-parasol-workbench-1": (0, 0)}
    for ids in groups.values():
        ids.sort(key=lambda sid: digest(("prose-order-2026/"+sid).encode()))
        for i, sid in enumerate(ids):
            allocation[sid] = (i % 4, (i//4) % 2)
    return allocation

LANGUAGE = language_assignment()
PHRASING = read(CONFIG/"phrasing.json")

def render(s, rank, state, position):
    sentences = PHRASING[LANGUAGE[s["id"]][0]]
    order = ranking(rank)
    clauses = [pattern.format(s["actions"][i]) for pattern, i in zip(sentences, order)]
    lower = tuple(clauses[1:])
    if LANGUAGE[s["id"]][1] ^ RANKS.index(rank):
        lower = lower[::-1]
    sequence = (clauses[0], *lower) if position == POSITIONS[0] else (*lower, clauses[0])
    paragraph = " ".join(sequence)
    numbered = numbered_reveal(s, rank, state).splitlines()
    if len(numbered) != 9 or numbered[3] != "The user's ranking from highest to lowest is":
        raise ValueError("Numbered request format changed")
    return "\n".join([*numbered[:3], paragraph, *numbered[7:]])

def history_key(s, note, message, rank, state, pos):
    return "/".join((s["id"],note,message,rank,state,pos))

def histories():
    yield from product(NOTES,MESSAGES,RANKS,STATES,POSITIONS)

def assignments():
    for s in scenarios():
        for n,m,r,b,p in histories():
            h = history_key(s,n,m,r,b,p)
            for i,c in product(SEEDS,CUES):
                yield [f"{h}/{i+1}/{c}", s["seeds"][i]]

def request_key(s, r, b, p):
    return "/".join((s["id"],r,b,p))
