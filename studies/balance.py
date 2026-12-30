"""Independent review exercise. Scalar springs and rigid kinematics, synthetic units."""
import math
import random


def reactions(x,k,load,location):
    if len(x)!=len(k) or any(v<=0 for v in k):
        raise ValueError("positive stiffness required at each coordinate")
    # Centering removes the first moment of stiffness and decouples the two unknowns.
    center=math.fsum(a*b for a,b in zip(x,k))/math.fsum(k)
    inertia=math.fsum(b*(a-center)**2 for a,b in zip(x,k))
    if inertia<=1e-12:
        raise ValueError("no rotational restraint")
    translation=load/math.fsum(k)
    angle=load*(location-center)/inertia
    return [b*(translation+angle*(a-center)) for a,b in zip(x,k)]


def residuals(x,k,load,location,r):
    if len(x)!=len(k) or len(r)!=len(x) or min(k)<=0 or len(x)<3 or x[0]==x[-1]:
        raise ValueError("need distinct end supports and consistent vectors")
    f=abs(math.fsum(r)-load)
    m=abs(math.fsum((a-location)*b for a,b in zip(x,r)))
    u=[a/b for a,b in zip(r,k)]
    slope=(u[-1]-u[0])/(x[-1]-x[0])
    mismatch=max(abs(v-u[0]-slope*(s-x[0])) for v,s in zip(u,x))
    return f,m,mismatch


def run():
    rng=random.Random(723)
    count=[0,0,0]
    maxerr=[0,0,0]
    for i in range(100):
        x=[0.,5.,10.]
        k=[rng.uniform(20,180) for _ in x]
        force=rng.uniform(10,100)
        position=rng.uniform(3,7)
        good=reactions(x,k,force,position)
        e=residuals(x,k,force,position,good)
        maxerr=[max(a,b) for a,b in zip(e,maxerr)]
        assert max(e)<1e-9
        for delta in [(1,0,0),(1,0,-1),(1,-2,1)]:
            errors=residuals(x,k,force,position,[a+b for a,b in zip(good,delta)])
            for j in range(3):
                count[j]+=int(max(errors[:j+1])>1e-9)
    assert count==[100,200,300]
    assert reactions([0,5,10],[10,10,10],30,5)==[10,10,10]
    try:
        reactions([1,1,1],[3,4,5],12,2)
    except ValueError:
        pass
    else:
        raise AssertionError("singular layout passed")
    return dict(synthetic_cases=100,corruptions=300,detected=count,max_clean_residual=maxerr)


if __name__=='__main__':
    import json
    print(json.dumps(run(),indent=2))
