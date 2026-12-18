"""Door and window paths in metres, shared by the public network and walk tests."""
from __future__ import annotations

from . import arcade
from .plan import BASE, CAR_X, COUNTER, PARK, RAMP_X, RAMP_Y, ROAD_Y, ROAD, SKY, SILL, STREET

CROSS=4.372
POST=1.18
GROUND=(CAR_X,SILL-.922,BASE)
CANOPY=(CAR_X,SILL-.922,PARK)
GARDEN=(CAR_X,SILL-.922,SKY)
ARCHIVE=(.0,-4.53,arcade.LOBBY)
FLOWERS=(23.271,-4.246,BASE)
GRAFT=(24.221,1.814,PARK)
PICKUP=(COUNTER[0]-.16,COUNTER[1]-1.361,SKY)
TEA=(COUNTER[0],COUNTER[1]-1.906,SKY)
RAMP=(RAMP_X,-17.834,STREET)
SOUTH=(CROSS,-43.671,STREET)
NORTH=(CROSS,-17.771,STREET)
PLATFORM=(RAMP_X,-20.275,-.365)
STREET_X=-15.38


def street():
    yield "causeway",[(.271,-65.936,.971),(.271,-48.418,STREET),(CROSS,-45.429,STREET),SOUTH]
    yield "zebra",[SOUTH,(CROSS,-41.223,STREET),(CROSS,-40.821,ROAD),(CROSS,-19.95,ROAD),
                   (CROSS,-19.214,STREET),NORTH]
    yield "archive",[NORTH,(POST,-16.977,STREET),(POST,arcade.SOUTH-.056,STREET),
                 (POST,arcade.LIP,arcade.LOBBY),(POST,-12.817,arcade.LOBBY),
                 (.0,-10.37,arcade.LOBBY),ARCHIVE]
    yield "sidewalk",[NORTH,(6.68,-17.612,STREET),(7.68,-18.792,STREET),(10.77,-18.794,STREET),
                      (15.531,-18.418,STREET),RAMP]
    yield "flowers",[RAMP,(RAMP_X,RAMP_Y-1.691,STREET),(RAMP_X,RAMP_Y,BASE),
                     (RAMP_X,-10.659,BASE),(19.411,-7.973,BASE),(19.671,-5.917,BASE),
                     (23.271,-5.917,BASE),FLOWERS]
    yield "porch",[(RAMP_X,-10.659,BASE),(RAMP_X,-8.267,BASE),(20.619,-8.254,BASE),
                   (23.271,-8.252,BASE),(23.271,-5.917,BASE),(30.,-5.917,BASE)]
    yield "lift",[(CAR_X,-18.761,STREET),(CAR_X,RAMP_Y-1.705,STREET),(CAR_X,RAMP_Y-.031,BASE),
                  (CAR_X,-10.661,BASE),(CAR_X,-5.917,BASE),GROUND]


def inside():
    u,d=arcade.UP,arcade.DOWN
    a,b=arcade.START,arcade.END
    m=arcade.MIDDLE
    yield "stair",[(CAR_X,-5.917,BASE),(u,-5.917,BASE),(u,a,BASE),(u,b,m),(u,b+.915,m),
                   (d,b+.915,m),(d,b,m),(d,a,PARK),(d,-5.917,PARK),
                   (CAR_X,-5.917,PARK),CANOPY]
    yield "graft",[CANOPY,(26.528,-2.277,PARK),(24.221,-1.718,PARK),GRAFT]
    yield "terrace",[GARDEN,(26.333,-1.698,SKY),(COUNTER[0],-.316,SKY),
                     (COUNTER[0],4.866,SKY),TEA,PICKUP]
    yield "west",[(COUNTER[0],-.316,SKY),(16.03,.0,SKY),(8.114,.0,SKY),(.0,.0,SKY),
                  (-1.521,-2.161,SKY),(-4.121,-3.974,SKY),(-6.291,-4.835,SKY),
                  (-6.291,-9.394,SKY),(-6.291,-11.438,SKY)]
    yield "pool",[(.0,.0,SKY),(-1.356,3.659,SKY),(-4.062,5.977,SKY),(-7.551,5.947,SKY),
                  (-10.064,3.491,SKY),(-10.572,-.071,SKY),(-8.63,-3.146,SKY),
                  (-6.291,-4.835,SKY)]
    yield "sea",[(CAR_X,-2.384,SKY),(CAR_X,-5.996,SKY),(CAR_X,-11.214,SKY),
                 (-6.291,-11.214,SKY)]


def routes():
    yield from street()
    yield from inside()

