"""Guest-scale fittings. All heights and lamp drop lengths are explicit."""
from __future__ import annotations

import math
import random

from ..waterfront_mesh import oval
from .structure import bird,CLEAR


def coaster(p,x,y,z,r=.114):
    p.drum(x,y,z+.008,r,r,.016,p.wall,14)
    p.ring(x,y,z+.019,r,r,.016,.012,p.brass,14)


def cup(p,x,y,z,yaw=0.,tall=False,full=True):
    q=p.moved(x,y,z,yaw)
    coaster(q,0.,0.,0.,.093)
    h=.132 if tall else .094
    q.loft([oval(.0,.0,.014+a*h,r,r,13) for a,r in
            ((.0,.036),(.1,.039),(.9,.054),(1.,.053),(1.,.045),(.14,.035))],p.wall)
    if full:
        q.drum(.0,.0,h*.81+.014,.046,.046,.008,p.wood if tall else p.bronze,13)
    q.elevation(.057,0.,.014+h*.61).ring(.0,.0,.0,.035,.036,.014,.019,p.wall,9)
    q.drum(.0,.0,.022,.041,.041,.011,p.brass,13)


def tea(p,x,y,z,yaw=.0):
    q=p.moved(x,y,z,yaw)
    q.box(.0,.0,.014,.578,.327,.028,p.wood,cut=.061,segments=3)
    q.rim(.0,.0,.027,.578,.327,.018,.061,.026,p.brass,3)
    cup(q,-.14,-.027,.028,-41.)
    q.loft([oval(.126,.0,z,r,r,14) for z,r in
            ((.027,.069),(.077,.107),(.153,.119),(.204,.084),(.216,.073))],p.indigo)
    q.ring(.126,.0,.205,.085,.085,.014,.024,p.brass,14)
    q.drum(.126,.0,.229,.067,.067,.036,p.wall,14)
    q.drum(.126,.0,.254,.023,.023,.028,p.brass,8)
    q.beam((.073,.0,.122),(-.045,.0,.196),.044,p.indigo,n=8)
    q.drum(-.045,.0,.197,.027,.027,.026,p.brass,9)
    q.elevation(.235,.0,.141).ring(.0,.0,.0,.063,.066,.015,.022,p.brass,12)


def place_setting(p,x,y,z,yaw=.0,food=0):
    q=p.moved(x,y,z,yaw)
    q.box(.0,.0,.004,.513,.34,.008,p.linen,cut=.019)
    q.drum(.0,.0,.022,.151,.151,.034,p.wall,22)
    q.ring(.0,.0,.044,.149,.149,.012,.013,p.brass,22)
    for a in (-.207,.199):
        q.box(a,-.011,.021,.016,.233,.019,p.silver,cut=.006)
        if a<0:
            for j in (-1.,.0,1.):
                q.box(a+j*.013,.093,.026,.006,.073,.011,p.silver)
        else:
            q.box(a+.007,.074,.026,.022,.095,.011,p.silver,cut=.006)
    if food==1:
        for j in range(3):
            q.box(-.012,.0,.057+j*.028,.166,.149,.028,p.sand,cut=.027,segments=3)
        q.drum(-.058,.021,.145,.031,.031,.034,p.orange,8)
    if food==2:
        q.drum(.0,.0,.056,.124,.124,.031,p.wood,16)
        for j in range(7):
            a=math.tau*j/7.
            q.drum(.086*math.cos(a),.086*math.sin(a),.091,.032,.032,.039,
                   (p.wine,p.orange,p.sage)[j%3],7)
    cup(q,.241,.168,.006,24.,tall=True,full=food!=0)


def reading(p,x,y,z,yaw=.0,mat=None):
    q=p.moved(x,y,z,yaw)
    q.box(.0,.0,.012,.429,.296,.024,mat or p.wine,cut=.014)
    for s in (-1.,1.):
        q.box(.103*s,.0,.035,.195,.278,.033,p.linen,cut=.011)
        for i in range(8):
            q.box(.103*s,(i-3.)*.025,.052,.149 if (i+int(s))%5 else .098,.004,.003,p.wood)


def stack(p,x,y,z,seed,num=4):
    rng=random.Random(seed)
    for i in range(num):
        q=p.moved(x,y,z,rng.uniform(-9.,9.))
        h=rng.uniform(.027,.071)
        w=rng.uniform(.156,.246)
        d=w*rng.uniform(1.114,1.473)
        a=rng.choice((p.wine,p.wood,p.indigo,p.hide,p.fabric))
        q.box(.0,.0,h*.5,w,d,h,a,cut=.007)
        q.box(.006,.0,h*.5,w-.008,d+.003,h-.019,p.linen)
        q.box(-.006,.0,h-.001,w*.423,d*.537,.009,p.brass)
        z+=h


def archive(p,x,y,z,width,seed,count=4,books=True):
    """Back of the cabinet is +Y. Shelf fronts, spines and records face -Y."""
    q=p.moved(x,y,z)
    h=.451*count+.439
    rng=random.Random(seed)
    q.box(.0,.171,h*.5,width,.112,h,p.wood,True)
    for side in (-1.,1.):
        q.box(side*(width*.5-.052),.0,h*.5,.104,.454,h,p.timber,True)
    q.box(.0,.0,.162,width,.441,.324,p.wood,True)
    q.box(.0,.0,h-.061,width+.074,.517,.137,p.wood,True,.039)
    q.box(.0,.0,h-.027,width+.083,.548,.031,p.brass,cut=.037)
    for j in range(count):
        u=.346+j*.451
        q.box(.0,.0,u,width,.476,.062,p.timber,True)
        q.box(.0,-.232,u,width,.047,.023,p.brass)
        left=-width*.5+.13
        end=width*.5-.13
        while left<end-.134:
            tint=rng.choice((p.wood,p.fabric,p.wine,p.indigo,p.hide,p.linen))
            if books and rng.random()<.835:
                thick=rng.uniform(.064,.112)
                tall=rng.uniform(.231,.369)
                q.box(left+thick*.5,-.011,u+.031+tall*.5,thick-.005,.292,tall,tint)
                if rng.random()<.54:
                    q.box(left+thick*.5,-.161,u+.117,.038,.016,.074,p.brass)
                left+=thick
            elif left<end-.293:
                q.box(left+.136,-.009,u+.179,.267,.331,.286,tint,cut=.014)
                q.box(left+.136,-.177,u+.212,.155,.019,.069,p.brass)
                q.box(left+.136,-.192,u+.212,.128,.019,.046,p.linen)
                left+=.282
            else:
                break
            if books and rng.random()<.047:
                left+=.158


def rug(p,x,y,width,depth,mat,rounding=.267):
    p.box(x,y,.013,width,depth,.026,mat,cut=rounding,segments=5)
    for d,t in ((.05,.012),(.139,.024),(.171,.009)):
        p.rim(x,y,.025,width-d*2.,depth-d*2.,t,max(.024,rounding-d),.004,p.hide,5)


def lamp(p,x,y,z,accent=None):
    q=p.moved(x,y,z)
    q.drum(.0,.0,.029,.135,.135,.058,p.brass,16)
    q.drum(.0,.0,.197,.032,.032,.31,p.bronze,11)
    q.loft([oval(.0,.0,h,r,r,18) for h,r in
            ((.284,.176),(.296,.183),(.532,.129),(.536,.122))],p.linen)
    q.drum(.0,.0,.28,.177,.177,.027,p.lit,18)
    q.drum(.0,.0,.532,.127,.127,.03,accent if accent is not None else p.brass,18)


def pendant(p,x,y,z,r=.183):
    d=CLEAR-z
    q=p.moved(x,y,z)
    q.drum(.0,.0,d-.042,.132,.132,.076,p.bronze,11)
    q.drum(.0,.0,d*.5,.019,.019,d,p.brass,7)
    q.loft([oval(.0,.0,h*r,w*r,w*r,18) for h,w in
            ((.0,.473),(.229,.772),(.72,.874),(1.39,.721),(1.76,.393))],p.lit)
    for h,w in ((.0,.51),(.29,.807),(1.39,.747),(1.81,.427)):
        q.drum(.0,.0,h*r,w*r,w*r,.032,p.brass,18)


def rosette(p,x,y,r,variant=0):
    # Recessed conversion detail between the ceiling and the pendant arrays.
    q=p.moved(x,y,CLEAR-.113)
    q.drum(.0,.0,.0,r,r,.147,p.wood,36)
    q.drum(.0,.0,-.078,r*.938,r*.938,.064,(p.fabric,p.indigo,p.wine)[variant%3],36)
    q.ring(.0,.0,-.115,r*.962,r*.962,.034,.044,p.brass,36)
    q.ring(.0,.0,-.117,r*.831,r*.831,.074,.027,p.warm,36)
    q.ring(.0,.0,-.117,r*.31,r*.31,.038,.036,p.brass,24)
    for j in range(12):
        a=math.tau*j/12.
        q.beam((.33*r*math.cos(a),.33*r*math.sin(a),-.121),
               (.73*r*math.cos(a),.73*r*math.sin(a),-.121),.036,p.brass,.024)


def globe(p,r,mat,solid=False):
    p.loft([oval(.0,.0,r*math.sin(a),r*math.cos(a),r*math.cos(a),18)
            for a in (math.pi*i/12. for i in range(-5,6))],mat,solid)


def painting(p,x,y,z,w,h,seed,lit=False):
    """Framed bass relief of an arrival at Crown Quay."""
    q=p.elevation(x,y,z)
    q.box(.0,.0,.0,w,h,.074,p.wood,cut=.047,segments=3)
    q.rim(.0,.0,.036,w-.021,h-.021,.042,.049,.031,p.brass,3)
    q.box(.0,.0,.044,w-.137,h-.134,.04,p.indigo if seed%2 else p.fabric)
    rng=random.Random(seed)
    sun=p.warm if lit else p.brass
    q.drum(w*.173,h*.145,.079,h*.182,h*.182,.027,sun,22)
    q.ring(w*.173,h*.145,.098,h*.247,h*.247,.012,.026,p.brass,22)
    for j in range(12):
        x0=w*(j-5.5)*.071
        rise=rng.uniform(.054,.565)
        q.box(x0,h*(rise*.5-.264),.113,w*.064,h*rise,.038,
              (p.wood,p.bronze,p.slate,p.brass)[j%4])
        if rise>.246:
            q.box(x0,h*(rise-.26),.113,w*.031,h*.088,.029,p.wall)
    for i in range(3):
        q.box(.0,-h*(.284+.032*i),.143,w*(.873-.122*i),h*.017,.029,sun)
    bird(p.moved(x-.237*w,y-.147,z+.177*h),.121*w,p.linen)

