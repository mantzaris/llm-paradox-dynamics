"""CUDA-only statistical reductions. JSON/CSV serialization follows reduction."""
import torch
from .core import DEVICE

def vec(xs):
    return torch.tensor(xs,device=DEVICE,dtype=torch.float64)


def nsum(xs):
    return int(vec(list(xs)).sum())


def mean(xs):
    xs=list(xs)
    return float(vec(xs).mean()) if xs else None


def boot(xs,seed=4017):
    xs=list(xs)
    if not xs:
        return {"estimate":None,"lo":None,"hi":None,"structures":0}
    v=vec(xs);n=len(v)
    result=dict(estimate=float(v.mean()),lo=None,hi=None,structures=n)
    if n>1:
        gen=torch.Generator(device=DEVICE).manual_seed(seed)
        ix=torch.randint(n,(4096,n),device=DEVICE,generator=gen)
        lo,hi=torch.quantile(v[ix].mean(1),vec([.025,.975])).tolist()
        result.update(lo=lo,hi=hi)
    return result


def zero_upper(n):
    return float(1-vec([.05]).pow(1/n)[0]) if n else None


def wilson(k,n):
    if not n:return [None,None]
    p=vec([k])/n;z=1.959963984540054
    c=(p+z*z/(2*n))/(1+z*z/n)
    h=z*((p*(1-p)+z*z/(4*n))/n).sqrt()/(1+z*z/n)
    return [max(0,float(c-h)),min(1,float(c+h))]


def counter(values):
    return {key:nsum(x==key for x in values) for key in sorted(set(values))}
