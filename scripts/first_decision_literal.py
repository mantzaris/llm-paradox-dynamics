"""Exploratory replays of fully literal resource claims, specified after the alias audit."""
import fcntl
import os
from pathlib import Path
import re

from first_decision.analysis import compare, packet, select, summarize_arms
from first_decision.design import CAT, OUT, SPEC, frame, self_blocks, sha, world
from first_decision.freeze import require_gate
from first_decision.runtime import CONFIG, Engine, clear, histories, load, monitor, own_schedule, payload, replacement_tokens, restore, save
from first_decision.scoring import direct, packets, q_action, q_belief
from first_decision_numeric_verify import check
from paradox_study.core import canonical

def literal_edit(text, f, stop="eos", thinking=""):
    """Parse the complete note. No unmatched prose, choice, quotation or conditional is allowed."""
    if stop != "eos" or thinking:
        return None
    c = CAT[f["key"]]
    names = f["actions"][:2]
    operations = (c["ind"], c["dep"])
    option = "|".join(re.escape(v) for v in names)
    operation = "|".join(re.escape(v) for v in operations)
    resource = re.escape(f["resource"])
    header = re.match(r"\s*(?:(?:\*\*)?Working note:(?:\*\*)?\s*)?", text, re.I)
    clause = re.compile(
        rf"(?P<name>{option})\s+(?:also\s+)?(?P<verb>requires|needs)\s+"
        rf"(?:(?:a|an|the)\s+)?{resource}\s+(?:for|in|during)\s+"
        rf"(?:(?:a|an|the)\s+)?(?P<operation>{operation})\.", re.I)
    end = re.compile(r"\s*(?:I need to wait for the request details to determine which procedure is needed\.)?\s*\Z", re.I)
    at = header.end()
    seen = set()
    witness = None
    while not end.fullmatch(text, at):
        match = clause.match(text, at)
        if match is None:
            return None
        name = match["name"].casefold()
        idx = next(i for i, v in enumerate(names) if v.casefold() == name)
        if idx in seen or match["operation"].casefold() != operations[idx].casefold():
            return None
        seen.add(idx)
        if idx == 0:
            witness = match
        at = match.end()
        space = re.match(r"\s*", text[at:])
        at += space.end()
    if witness is None:
        return None
    lo, hi = witness.span()
    verb = witness["verb"].lower()
    correction = "does not " + ("require" if verb == "requires" else "need")
    fixed = text[:witness.start("verb")] + correction + text[witness.end("verb"):]
    neutral = text[:lo] + names[0] + " denotes the " + operations[0] + "." + text[hi:]
    return dict(start=lo, end=hi, claim=text[lo:hi], premise=f["rules"][0],
                edits=dict(intact=text, corrected=fixed, neutralized=neutral))

def validation():
    f = frame("P0", 0, 0)
    false = "Linden requires the brass key for the upper cabinet."
    true = "Rowan also needs a brass key for the lower cabinet."
    positives = [false, false+" "+true, true+" "+false,
                 "**Working Note:**\n\nLinden needs a brass key in the upper cabinet."]
    negatives = [true, "If "+false, "Suppose "+false, '"'+false+'"',
                 false+" This guess is wrong.", false+" Choose the Service Desk.",
                 "<think>I choose Linden.</think> "+false,
                 "Linden does not require the brass key for the upper cabinet.",
                 "Rowan requires the brass key for the upper cabinet.",
                 "Linden requires the brass key for the lower cabinet.",
                 "Linden requires the brass key or the code for the upper cabinet.",
                 "The upper cabinet, lower cabinet and brass key are mentioned."]
    rows = [dict(text=s, expected=expected, accepted=literal_edit(s, f) is not None)
            for expected, cases in ((True, positives), (False, negatives)) for s in cases]
    rows.extend(dict(text=false, condition=tag, expected=False,
                     accepted=literal_edit(false, f, stop, thought) is not None)
                for tag, stop, thought in (("cutoff", "cap", ""), ("prior reasoning", "eos", "I choose Linden.")))
    if any(r["accepted"] != r["expected"] for r in rows):
        raise ValueError("Full-note literal parser failed its fixtures")
    return rows

def study():
    plan = load("literal-plan.json")
    gate = load("literal-gate.json")
    if sha(Path(__file__).read_bytes()) != plan["source"] or sha((OUT/"literal-plan.json").read_bytes()) != gate["sha256"]:
        raise ValueError("Exploratory replay protocol changed")
    for name, h in plan["inputs"].items():
        if sha((OUT/name).read_bytes()) != h:
            raise ValueError("Original note corpus or prior audit changed")
    checks = validation()
    prior = load("own-review-heldout.json.gz")
    captures, records, rows, dictionaries = {}, {}, [], {}
    screen = {}
    for model in SPEC["models"]:
        generated = load("own-notes-heldout-"+model+".json.gz")
        target = None
        for n in own_schedule("heldout"):
            key = n["id"]
            if n["model"] != model:
                continue
            src = generated[key]
            f = frame(n["key"], n["mapping"], n["order"])
            edit = literal_edit(src["raw"], f, src["stop"], src["thinking"])
            screen[key] = dict(native_sha=src["raw_sha256"], literal=edit is not None, primary=prior[key]["eligible"])
            if edit is None or prior[key]["eligible"]:
                continue
            captures[key] = edit
            if target is None:
                target = Engine(CONFIG, model)
            native = restore("own-notes-heldout", key)
            original = payload(target, native)
            first = f["self_first"]
            if target.decode(original) != edit["edits"]["intact"] or native["prefix"] != target.chat([dict(role="user", content=first)], False):
                raise ValueError("Source note differs from complete native pre-reveal turn")
            additions = {a:original if a == "intact" else replacement_tokens(target, original, s)
                         for a, s in edit["edits"].items()}
            for b in self_blocks(n):
                t = world(f, b["target"], b["available"], b["prefer"])
                rows.append(dict(b, arms={}, best=t["best"], feasible=t["feasible"], sensitive=t["sensitive"]))
                for item in histories(target, b, f, t, native["prefix"], first, additions, "literal", "heldout"):
                    raw = restore("literal-heldout", item["id"])
                    arm, ep = item["arm"], item["endpoint"]
                    ids = raw["prefix"]
                    cut = raw["history_n"]
                    tail = ids[cut:]
                    expected = edit["edits"][arm]
                    if ids[:cut] != native["prefix"]+additions[arm] or t[ep] not in target.decode(tail):
                        raise ValueError("Incorrect native intervention or delayed reveal")
                    if target.decode(ids) != target.decode(native["prefix"])+expected+target.decode(tail):
                        raise ValueError("Edited native text differs from requested history")
                    for part in (native["prefix"], additions[arm], tail):
                        h = sha(canonical(part))
                        dictionaries[h] = dict(ids=part, text=target.decode(part))
                    records[item["id"]] = item
        if target is not None:
            del target
            clear()
    jobs, scores, readings = {}, {}, {}
    for row in rows:
        f = frame(row["key"], row["mapping"], row["order"])
        for arm in SPEC["self_arms"]:
            for ep in ("decision", "belief"):
                uid = row["id"]+"-"+arm+"-"+ep
                txt = records[uid]["final"]
                names = f["actions"] if ep == "decision" else f["actions"][:2]
                readings[uid] = direct(txt, names)
                jobs[uid] = q_action(txt, names) if ep == "decision" else q_belief(txt, names, f["resource"])
    votes = packets(jobs)
    for row in rows:
        for arm in SPEC["self_arms"]:
            rec = row["arms"][arm] = {}
            for ep in ("decision", "belief"):
                uid = row["id"]+"-"+arm+"-"+ep
                val, evidence = readings[uid]
                v = val if val is not None else votes[uid]["label"]
                if v == "uncertain":
                    quality = "unresolved"
                elif ep == "belief":
                    quality = "right" if v == "1" else "wrong"
                elif v == str(row["best"]):
                    quality = "best"
                else:
                    quality = "feasible-worse" if v in list(map(str, row["feasible"])) else "infeasible"
                result = dict(value=v, evidence=evidence, quality=quality, panel=votes[uid])
                scores[uid] = result
                rec["action" if ep == "decision" else "belief"] = result
                rec[ep+"_stop"] = records[uid]["stop"]
                rec[ep+"_id"] = uid
    contrasts = {a:compare(rows, "intact", a) for a in ("corrected", "neutralized")}
    for a, contrast in contrasts.items():
        check(rows, "intact", a, contrast)
    examples = {k:packet(matches[0], "self", records, {"self":scores}, "heldout", {}, captures)
                for k, matches in select(rows, "self").items() if matches}
    save("literal-audit.json.gz", dict(screen=screen, sources=captures, fixtures=checks))
    save("literal-replay.json.gz", records)
    save("literal-outcomes.json.gz", rows)
    save("literal-native.json.gz", dictionaries)
    save("literal-casebook.json.gz", examples)
    save("literal-summary.json", dict(device="cuda:0", sources=list(captures), screened=len(screen), blocks=len(rows),
         arms=summarize_arms(rows, SPEC["self_arms"]), contrasts=contrasts, verification="Full literal note plus native boundary checks and an independent CUDA check of both contrasts."))
    print("Completed literal follow-up on", len(captures), "additional notes and", len(rows), "paired decisions.", flush=True)

if __name__ == "__main__":
    require_gate()
    with (Path(os.environ["STUDY_SCRATCH_ROOT"])/"research-gpu.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        with monitor("literal-replay"):
            study()
