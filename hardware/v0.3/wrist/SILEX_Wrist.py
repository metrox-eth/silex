"""SILEX • ElRobot • stock PGripper • 28 mm board
Original solid construction, units mm. Run with CadQuery 2.8.
The origin is the midpoint of the gripper mounting holes on the mating surface.
X points to the wrist, Y follows jaw travel and Z is outward from the foot.
The STEP uses the assembly frame. The STL rests on the flat spine.
"""
import cadquery as cq
from math import cos, sin, radians
from pathlib import Path
P=Path(__file__).resolve().parent
name="SILEX_Wrist_28_R1"
tilt=25.0
c,s=cos(radians(tilt)),sin(radians(tilt))
# Camera frame u, v, w. w points down the optical axis. The board faces the jaws.
N=(-c,0,-s)
U=(0,-1,0)
V=(-s,0,c)
sight=51.93    # R30 optical centre projected on V from the wrist screw datum
rear=-12.5
deck=-8.1
board=-4.0
pitch=28
def point(u,v,w):
    return (-c*w-s*v,-u,-s*w+c*v)
def wp(w):
    return cq.Workplane(cq.Plane(point(0,0,w),U,N))
def xy(z=0):
    return cq.Workplane("XY",origin=(0,0,z))
def side():
    # Sketch in the V-W plane with extrusion parallel to U
    return cq.Workplane(cq.Plane(point(-30,0,0),V,U))
def barrel(x,y,z,r,h):
    return xy(z).center(x,y).circle(r).extrude(h)
def build():
    # Tapered locating key with a full peripheral bearing face
    toe=[(-2.675,-8.20),(-.71,-9.817),(9.255,-7.89),(9.75,-7.295),
         (9.75,7.295),(9.255,7.89),(-.71,9.817),(-2.675,8.20)]
    key=xy().polyline(toe).close().extrude(2.5)
    key=key.faces('<Z').edges().chamfer(.16)
    # shoulders extend past the thin edge of the key
    flange=xy(1.8).polyline([(-7.2,-9.65),(-4.0,-12.85),(9.25,-12.85),
                              (11.3,-10.8),(11.3,10.8),(9.25,12.85),
                              (-4.0,12.85),(-7.2,9.65)]).close().extrude(3.7)
    flange=flange.edges('|Z').fillet(1.1)
    flange=flange.faces('<Z').edges().chamfer(.48)
    # Symmetric swept shoulders and rounded crown
    profile=(wp(rear).moveTo(11.4,-4).lineTo(11.4,5)
        .bezier([(11.4,12.7),(19.8,14.6),(19.8,32.5)],includeCurrent=True)
        .lineTo(19.8,sight+14.8).radiusArc((14.8,sight+19.8),-5)
        .lineTo(-14.8,sight+19.8).radiusArc((-19.8,sight+14.8),-5)
        .lineTo(-19.8,32.5).bezier([(-19.8,14.6),(-11.4,12.7),(-11.4,5)],includeCurrent=True)
        .lineTo(-11.4,-4).close().extrude(21))
    thick=(side().moveTo(-5,rear-1).lineTo(-5,5).lineTo(8.6,3.6)
        .bezier([(14.0,2.8),(25.5,-5.5),(34,deck)],includeCurrent=True)
        .lineTo(73,deck).lineTo(73,rear-1).close().extrude(60))
    root=profile.intersect(thick).intersect(xy(4.7).box(80,80,100,centered=(True,True,False)))
    # Keep everything flush with the flat back
    body=flange.union(root).intersect(wp(rear).box(90,180,35,centered=(True,True,False))).union(key)
    # Relief on either side of the sloping ribs of the stock ElRobot socket
    for sign in [-1,1]:
        relief=(cq.Workplane("XZ",origin=(0,sign*10.0,0))
            .polyline([(-35,0),(-2.25,0),(-10.25,8),(-35,8)])
            .close().extrude(-sign*18))
        body=body.cut(relief)
    # Continuous opening for cable, rear electronics and straight tool access.
    opening=(wp(rear-2).moveTo(0,17.6)
        .bezier([(5.7,17.6),(10.85,19.9),(10.85,26.6)],includeCurrent=True)
        .lineTo(10.85,30.0).bezier([(10.85,34.0),(9.4,34.6),(9.4,39.8)],includeCurrent=True)
        .lineTo(9.4,56.5).radiusArc((4.4,61.5),-5).lineTo(-4.4,61.5)
        .radiusArc((-9.4,56.5),-5).lineTo(-9.4,39.8)
        .bezier([(-9.4,34.6),(-10.85,34.0),(-10.85,30.0)],includeCurrent=True)
        .lineTo(-10.85,26.6).bezier([(-10.85,19.9),(-5.7,17.6),(0,17.6)],includeCurrent=True)
        .close().extrude(30))
    body=body.cut(opening)
    for y in (-7,7):
        body=body.cut(barrel(0,y,-1,1.8,7))
        body=body.cut(barrel(0,y,5.5,3.55,86))
    # 4 tapered pads. Back of board is supported only at the mounting annuli.
    for u in (-pitch/2,pitch/2):
        for v in (sight-pitch/2,sight+pitch/2):
            pad=wp(deck-.05).center(u,v).circle(3.95).workplane(offset=1.9).circle(2.55).loft()
            pad=pad.union(wp(deck+1.8).center(u,v).circle(2.55).extrude(board-deck-1.8))
            pad=pad.faces(cq.selectors.DirectionMinMaxSelector(cq.Vector(N),True)).edges().chamfer(.45)
            body=body.union(pad)
            body=body.cut(wp(rear-.3).center(u,v).circle(.95).extrude(10))
    assert len(body.solids().vals())==1 and body.val().isValid()
    return body
if __name__=='__main__':
    part=build()
    print('solid mm3',part.val().Volume(),flush=True)
    cq.exporters.export(part,str(P/(name+'.step')))
    def mesh(m,fn):
        cq.exporters.export(m,str(P/fn),tolerance=.012,angularTolerance=.07)
    mesh(part,'assembly.stl')
    # Inverse rigid mount transform, U along plate X and V along plate Y
    pr=part.rotate((0,0,0),(0,0,1),90).rotate((0,0,0),(1,0,0),-90-tilt).translate((0,0,-rear))
    mesh(pr,name+'.stl')
