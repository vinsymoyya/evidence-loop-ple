"""Test rectangular footprint containment in a simple parcel polygon."""
def accommodates(polygon, box):
    l,b,r,t=box
    x,y=(l+r)/2,(b+t)/2
    inside=False
    u,v=polygon[-1]
    for a,c in polygon:
        dx,dy=a-u,c-v
        if (v>y)!=(c>y) and x<u+(y-v)*dx/dy:
            inside=not inside
        # The connected open footprint is wholly in or out if its interior
        # never meets the boundary. Touching the boundary is permitted.
        if max(u,a)>l and min(u,a)<r and max(v,c)>b and min(v,c)<t:
            lo,hi=0.,1.
            if dx:
                h,k=(l-u)/dx,(r-u)/dx
                lo,hi=max(lo,min(h,k)),min(hi,max(h,k))
            if dy:
                h,k=(b-v)/dy,(t-v)/dy
                lo,hi=max(lo,min(h,k)),min(hi,max(h,k))
            if hi-lo>1e-10:
                return False
        u,v=a,c
    return inside
