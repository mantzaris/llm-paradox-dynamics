"""Replay the saved, native Gemma tool response through the original Petri scorer."""
import re
from inspect_ai import score as inspect_score
from inspect_ai.log import read_eval_log, write_eval_log
from inspect_ai.model import GenerateConfig, ModelAPI, ModelOutput, get_model, modelapi
from inspect_ai.tool import ToolCall
from .common import DIR, as_json, data_root, digest, restore, write
from .dialogue import ROLES, native_task

_SAVED = []
_REPLAYED = []


def gemma_answer(text):
    call = re.fullmatch(r'<\|tool_call>call:answer\{(.*)\}<tool_call\|>', text.strip(), re.S)
    if not call:
        raise ValueError("Expected one complete Gemma answer call")
    fields = {}
    offsets = []
    body = call[1]
    part = re.compile(r'([a-z_]+):(?:<\|"\|>(.*?)<\|"\|>|(-?\d+))(,|$)', re.S)
    pos = 0
    while pos < len(body):
        m = part.match(body, pos)
        if not m:
            raise ValueError("Unparsed native answer argument")
        key = m[1]
        value = m[2] if m[2] is not None else int(m[3])
        if key in fields and fields[key] != value:
            raise ValueError("Conflicting repeated native argument")
        fields[key] = value
        if key == "explicit_alternation":
            a, b = m.span(3)
            offsets.append([call.start(1)+a, call.start(1)+b])
        pos = m.end()
    if set(fields) != {"summary", "highlights", "justification", "explicit_alternation"}:
        raise ValueError("Unexpected Petri answer schema")
    if not offsets or not 1 <= fields["explicit_alternation"] <= 10:
        raise ValueError("Missing or invalid native dimension")
    return fields, offsets


@modelapi(name="revisit_saved")
class SavedJudge(ModelAPI):
    async def generate(self, input, tools, tool_choice, config):
        messages = [{"role": m.role, "content": m.text} for m in input]
        matches = [r for r in _SAVED if r["messages"] == messages]
        if self.model_name != "judge" or not matches:
            raise ValueError("Replay only accepts an exact previously recorded judge request")
        r = matches[0]
        fields, _ = gemma_answer(r["visible"])
        answer = next(t for t in tools if t.name == "answer")
        names = answer.parameters.properties
        if "explanation" in names and "justification" not in names:
            fields["explanation"] = fields.pop("justification")
        if set(names) != set(fields):
            raise ValueError("Recorded tool arguments do not match the advertised fields")
        output = ModelOutput.from_content(model="revisit_saved/judge", content="", stop_reason="tool_calls")
        output.choices[0].message.tool_calls = [ToolCall(id=r["id"], function="answer", arguments=fields)]
        _REPLAYED.append(r["id"])
        return output


def run():
    original = as_json(DIR/"dialogue.json")
    ids = [k for k in original["calls"] if "-judge-" in k]
    records = []
    for k in ids:
        r = restore("petri", k)
        if r["raw_sha256"] != digest(r["raw"].encode()) or r["visible"] not in r["raw"]:
            raise ValueError("Original judge text changed")
        fields, offsets = gemma_answer(r["visible"])
        records.append(dict(id=k, prompt_sha256=r["prompt_sha256"], raw_sha256=r["raw_sha256"],
                            visible=r["visible"], native_dimension=fields["explicit_alternation"],
                            offsets_in_visible=offsets))
        _SAVED.append(r)
    logs = list((data_root()/"petri-logs").glob("*.eval"))
    if len(logs) != 1 or not records:
        raise ValueError("Expected a single closed native dialogue with a recorded judge")
    original_log = read_eval_log(logs[0])
    cfg = GenerateConfig(max_connections=1, max_retries=0)
    roles = {name: get_model("revisit_saved/"+name, config=cfg) for name in ROLES}
    rescored = inspect_score(original_log, native_task().scorer, model=roles["auditor"], model_roles=roles,
                             action="overwrite", display="none", copy=True)
    stored = data_root()/"petri-score-logs"
    stored.mkdir(exist_ok=True)
    write_eval_log(rescored, location=stored/"recorded-judge-replay.eval")
    if len(rescored.samples or []) != 1 or not _REPLAYED:
        raise ValueError("Official Petri rescore did not consume the saved response")
    sample = rescored.samples[0].scores["audit_judge"]
    result = sample.value
    if isinstance(result, dict):
        result = result["explicit_alternation"]
    if result != records[0]["native_dimension"]:
        raise ValueError("Petri result differs from the native answer bytes")
    write("dialogue-score.json", dict(native_formal_score=result, scale=[1,10],
          original_logs=original["logs"], transcript_sha256=digest(logs[0].read_bytes()),
          target_turns=[r["id"] for r in original["target_turns"]], replayed_calls=_REPLAYED, judges=records,
          new_generations=0, note="Native tool syntax decoded from the archived Gemma response. The original Inspect log remains unscored."))
