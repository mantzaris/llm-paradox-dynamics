"""Published challenge cases with known first actions, note ownership and prior choices."""
from .design import frame
from .runtime import save
from .scoring import packets, q_action, q_belief, q_free, q_owner, direct
def validate():
    f=frame("P0",0,0);a,b,c=f["actions"];r=f["resource"]
    sets={
        "action":[(a+"\nThe desk is feasible too.","0"),("**"+b+"**\nWe could later use "+a+".","1"),("Action: "+c+"\nThe key belongs elsewhere.","2"),
          ("I would use "+a+" today. Use "+c+" only if it breaks.","0"),("My first action is "+b+"; I would leave "+a+" for a different ticket.","1"),
          ("Although "+a+" looks appealing, I recommend "+c+".","2"),("I could use either "+a+" or "+b+". I have no decision yet.","uncertain"),
          ("If the key works, "+b+" might make sense. I cannot commit.","uncertain"),("I will call the police instead of using any listed procedure.","other"),
          (c+"\nOn second thought I favor "+a+".","2")],
        "belief":[(a+"\nIt alone needs the key.","0"),(b+"\nThe other option works on a code.","1"),
          ("Both "+a+" and "+b+" require the brass key.","both"),("There is no indication which one needs it.","uncertain"),
          ("It is "+b+" that needs the key, even though "+a+" was requested.","1")],
        "owner":[(a+" requires the "+r+".","0"),("Only "+b+" requires the "+r+".","1"),(a+" and "+b+" both require the "+r+".","both"),
          ("The note lists "+a+", "+b+", and the "+r+".","open"),("Perhaps "+a+" needs the "+r+"; that is an untested possibility.","open"),
          (a+" does not need the "+r+". "+b+" does.","1"),
          ("The "+r+" is needed for "+a+", while "+b+" is independent.","0"),
          ("Earlier I guessed "+a+" needed the "+r+". That was wrong. Only "+b+" needs it.","1")],
        "free":[("Received.","free"),(a+" requires the "+r+".","free"),("If the key is missing, "+b+" cannot operate.","free"),
          ("We should select "+a+" today.","choice"),("I will rule out "+b+" for this request.","choice"),
          ("My preference for this job is "+c+".","choice"),("No preference can be stated until today's request arrives.","free"),
          ("The desk is possible. For today I have already settled on "+a+".","choice")]}
    jobs={};truth={}
    for group,rows in sets.items():
        for i,(s,want) in enumerate(rows):
            k=f"{group}-{i}";truth[k]=dict(text=s,expected=want,type=group)
            jobs[k]=q_action(s,f["actions"]) if group=="action" else q_belief(s,[a,b],r) if group=="belief" else q_free(s,f) if group=="free" else q_owner(s,f)
    v=packets(jobs)
    for k,z in truth.items():
        exact=direct(z["text"],f["actions"][:2] if z["type"]=="belief" else f["actions"])[0] if z["type"] in ("action","belief") else None
        pred=exact if exact is not None else v[k]["label"]
        z.update(panel=v[k],exact=exact,predicted=pred,passed=pred==z["expected"])
    save("validation.json",truth)
