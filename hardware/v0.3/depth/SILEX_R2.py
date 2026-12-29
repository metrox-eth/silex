"""SILEX | D455f, version 2. Units mm. Native axes are also print axes.
Origin: centre of the black shoe's leading plane at robot height 73.35 mm.
X is forward, Y is lateral, Z is up. All angles in degrees.
Run with Python, CadQuery 2.8. This file creates only the removable adapter.
"""
from pathlib import Path
import cadquery as cq
from math import sin,cos,radians,tan
import sys
NAME='SILEX_D455f_R2'
A=radians(20);C,S=cos(A),sin(A);slope=tan(A)
advance=25.
height=6.15
screw_z=4.95
width=76.
half_pitch=26.
def profile(z):return advance+(z-height)*slope
def plane(z=0):return cq.Workplane('XY',origin=(0,0,z))
def xz(t,Y=75):return cq.Workplane('XZ',origin=(0,Y,0)).polyline(t).close().extrude(2*Y)
def clip(x0,x1,y0,y1,z0,z1):
 return plane(z0).center((x1+x0)/2,(y0+y1)/2).rect(x1-x0,y1-y0).extrude(z1-z0)
def rail():
    # One load-bearing plate. The central through-window leaves a continuous
    # bond face, a front beam and two heavy side webs around the fasteners.
    p=[(0,-38),(6.5,-38),(14.5,-35.5),(16.5,-35.5),(19,-40.5),(19,-54.5),
       (31,-54.5),(31,54.5),(19,54.5),(19,40.5),(16.5,35.5),(14.5,35.5),(6.5,38),(0,38)]
    m=plane().polyline(p).close().extrude(10.0)
    m=m.edges('|Z').fillet(1.6)
    for sign in (-1,1):
        # The outer ears carry only the two M4 screws and stay open behind.
        m=m.union(plane().center(24.5,sign*44.0).rect(14,21).extrude(12.1).edges('|Z').fillet(2.6))
    m=m.intersect(xz([(-5,-2),(profile(-2),-2),(profile(16),16),(-5,16)]))
    rear=xz([(-1,-1),(profile(-1)-5/C,-1),(profile(15)-5/C,15),(-1,15)])
    for a in (-1,1):
        window=clip(-2,33,37.7,80,-3,19) if a>0 else clip(-2,33,-80,-37.7,-3,19)
        # Keep the original bearing strip near x = 0.
        m=m.cut(rear.intersect(window).intersect(clip(8,33,-85,85,-4,20)))
    aperture=plane(-2).center(11.55,0).rect(8.7,33.5).extrude(18).edges('|Z').fillet(3.9)
    m=m.cut(aperture)
    # Round the camera ends without reducing the five millimetre screw land.
    form=cq.Workplane('YZ',origin=(-8,0,0)).center(0,6.05).rect(109,12.1).extrude(48).edges('|X').fillet(4.55)
    m=m.intersect(form)
    for a in [-1,1]:
        # Two shoulders on the black part only. 0.18 mm nominal bond gap above
        # the slope. The top of the printed shoe is 10.268 mm above the datum.
        z0=10.45
        top=[(-4.3,z0+4.3*slope),(0,z0),(.25,z0-.4),(.25,9.0),(6.2,9.0),
             (6.2,10.0),(3.05,12.45),(-3.6,12.45+3.6*slope),(-4.3,13.32)]
        tab=cq.Workplane('XZ',origin=(0,a*26.5+5.8,0)).polyline(top).close().extrude(11.6)
        m=m.union(tab)
        # M3 x 12 into the front of the black shoe. 6 mm nominal engagement.
        def through(r,x):return cq.Solid.makeCylinder(r,40,cq.Vector(x,a*half_pitch,screw_z),cq.Vector(1,0,0))
        m=m.cut(through(1.73,-1)).cut(through(3.35,6.0))
        # M4 x 8 from behind the ear. 5 mm seat, 3 mm nominal thread exposure.
        pt=cq.Vector(advance,a*47.5,height);d=cq.Vector(C,0,-S)
        m=m.cut(cq.Solid.makeCylinder(2.25,39,pt-d*25,d))
        m=m.cut(cq.Solid.makeCone(2.55,2.25,.30,pt,-d))
    return m.clean()
def save(s,base):
    assert s.val().isValid() and len(s.solids().vals())==1
    print('Volume mm3',round(s.val().Volume(),1),'area face',sum(f.Area() for f in s.faces().vals() if f.geomType()=='PLANE' and abs(f.Center().x)<1e-6 and f.normalAt().x<-.99),flush=True)
    cq.exporters.export(s,str(base)+'.step')
    s.val().exportStl(str(base)+'.stl',tolerance=.01,angularTolerance=.08,relative=False)
if __name__=='__main__':save(rail(),(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent)/NAME)
