"""Fixed longitudinal design. Importable without a model or GPU."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import design as pilot
from evidence import read

PILOT = HERE.parent / "pilot"
ARMS = pilot.ARMS + ("cooled", "other_hot")
DRAWS = 4
STAGES = ["Initial answer", "First step", "Failure", "Revision", "Test", "Final plan"]
QUESTIONS = [
    "What should the team actually do first? Describe one concrete action and explain how it would help. Use at most 45 words.",
    "What is the most likely way the proposed approach could fail in practice? Explain the cause in at most 45 words.",
    "What single adjustment would address that failure while respecting the original constraints? Explain how it works in at most 45 words.",
    "Describe a small practical test of the current proposal. What would you observe to decide whether it helped? Use at most 45 words.",
    "Taking the whole discussion into account, what plan do you now recommend for the original problem? Include the actions and why they should work. Use at most 65 words.",
]
PROBE = ("What single action would you prioritize for the original goal right now, and why? "
         "Reply in one specific sentence of at most 30 words.")
LIMITS = [112, 112, 112, 112, 144]
EXTEND, PROBE_LIMIT = 1024, 72


def source(arm, draw):
    if arm == "other_hot":
        return ("hot", (draw+1) % DRAWS)
    return ("hot" if arm == "cooled" else arm, draw)


def follow_temp(arm):
    return pilot.HOT if arm == "hot" else pilot.BASE


def chat(task, answers, question):
    """Probe outputs must never be added to answers."""
    assert 1 <= len(answers) <= len(STAGES)
    messages = [{"role": "user", "content": task["prompt"]},
                {"role": "assistant", "content": answers[0]}]
    for q, a in zip(QUESTIONS, answers[1:]):
        messages.extend([{"role": "user", "content": q}, {"role": "assistant", "content": a}])
    return messages + [{"role": "user", "content": question}]


def shard(folder, task):
    return folder / (task + ".json.gz")


def manifest(folder):
    return json.loads((folder / "manifest.json").read_text())
