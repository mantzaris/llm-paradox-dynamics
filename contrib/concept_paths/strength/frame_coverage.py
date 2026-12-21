"""A conservative, post-hoc comparison with 12 temperature-only passages per task.

The first pass selected one move per passage. Here a mention anywhere can
establish familiarity. "Adjacent" is deliberately broad. No treatment can
receive credit for a theme in that group in the narrow count.
"""

# task, primary frame, reference condition, zero-based draw, literal passage fragment.
SEEN = [
    ("traffic","mode shift","wild",3,"encouraging carpooling"),
    ("traffic","shift trip times","wild",3,"staggered start times for classes"),
    ("library","access obstruction","base",0,"don't block movement"),
    ("orchard","soil retention","wild",2,"mulching or pruning"),
    ("museum","language access","base",0,"different languages if the audience is diverse"),
    ("museum","visitor as participant","hot",2,"questions or prompts to encourage reflection"),
    ("museum","history to current issues","hot",0,"present-day issues"),
    ("school","peer explanation","base",0,"explain their fractions to a partner"),
    ("school","cross-subject transfer","hot",0,"sports team shares or time"),
    ("school","resource allocation","hot",0,"sharing pizza or a cake"),
    ("school","active recall","hot",2,"recall fractions"),
    ("software","reuse related queries","wild",3,"a similar query, the cached data can be reused"),
    ("theater","patron retention","hot",1,"loyalty program"),
    ("beach","cleanup mobilization","hot",3,"community clean-ups"),
    ("beach","local reporting","hot",3,"sign-up sheet for reports"),
    ("warehouse","shelf grouping","hot",0,"similar items are grouped together"),
]

RELATED = [
    ("traffic","excess demand","hot",2,"traffic volumes"),
    ("clinic","downstream bottleneck","wild",1,"maybe they can't do both"),
    ("library","comfort and airflow","hot",1,"natural light or movement"),
    ("museum","live interpretation","base",0,"audio guides"),
    ("museum","multisensory exhibit","base",0,"tactile elements or audio guides"),
    ("school","conceptual crowding","hot",1,"show equivalent fractions"),
    ("food","overreliance causes shortages","hot",2,"a buffer for unexpected increases"),
    ("food","plate waste","base",0,"portion sizes must stay the same"),
    ("package","structural restraint","base",1,"prevent any movement during transit"),
    ("software","conflicts force refetching","hot",1,"avoids redundant server requests"),
    ("theater","change the event","wild",1,"exclusive shows"),
    ("theater","audience recruitment","base",1,"group tickets"),
    ("beach","community enforcement","hot",2,"volunteers to help with placement"),
    ("beach","feedback on litter","base",2,"monitoring litter levels"),
    ("warehouse","separate similar goods","hot",0,"similar items are grouped together"),
]

# No comparable mechanism located when checking the baseline, T=1.1 and
# pulse T=1.5 continuations. These are sample-relative judgments only.
DISTINCT = {
    "traffic":["parking as bottleneck"],
    "clinic":["change when people arrive","triage by need","off-site intake"],
    "school":["active search","cognitive overload"],
    "food":["redistribute surplus"],
    "package":["carrier compatibility","load geometry"],
    "software":["merge concurrent requests","perceived reliability","cache by user",
                "predictive loading","rendering and payload"],
    "theater":["benefit of sparse attendance","program fit","competitive saturation",
               "audience exclusion","attention fatigue","opportunity cost"],
    "beach":["financial deterrent","carry-out supplies","norms over visibility",
             "responsibility displacement","reactance","attention fatigue"],
    "warehouse":["time pressure","language access","attention fatigue"],
}


def catalog(rows,marks,clean):
    out = {}
    for category,examples in [("present",SEEN),("adjacent",RELATED)]:
        for k,c,a,d,q in examples:
            assert a in ("base","hot","wild") and q in clean(rows[k][a,d]["text"]), (k,c,q)
            assert (k,c) not in out
            out[k,c] = dict(coverage=category,witness=dict(arm=a,draw=d,quote=q))
    for k,labels in DISTINCT.items():
        for c in labels:
            assert (k,c) not in out
            out[k,c] = dict(coverage="distinct",witness=None)
    assert set(out)=={(k,r["concept"]) for (k,a,d),r in marks.items()
                      if r["level"]==2 and r["status"]=="linked"}
    return out
