"""Street-level links and public walking routes in site metres."""
from __future__ import annotations
from ..guesthouse.layout import at
from . import plan as p

SOUTHWEST=(387.75,867.75,11.427)
SOUTHEAST=(412.25,867.75,11.418)
NORTHWEST=(387.75,892.25,11.637)
NORTHEAST=(412.25,892.25,11.557)
CENTRAL=(430.84,893.016,12.665)

# Approach via the two dropped curbs of Archive Crossing. A navigation
# corner is on the ramp, never on the inside of its signal pole.
PAINT=(SOUTHWEST,SOUTHEAST,NORTHEAST,NORTHWEST,SOUTHWEST)
LIBRARY=(NORTHEAST,(416.291,893.051,11.613),(416.886,893.031,11.711),
         (419.397,893.016,12.586),CENTRAL,(430.84,894.264,12.665),(430.84,895.008,12.7),
         (430.84,898.608,13.7),(430.84,899.762,13.73),(430.84,905.66,13.73),
         (430.84,912.86,13.73))
DELIVERY=(*LIBRARY[-1:3:-1],(442.27,893.016,12.503),(444.802,893.011,11.694),
          (446.123,893.025,11.51),(446.113,890.947,11.51),(443.975,890.323,11.51))
GALLERY=(LIBRARY[-1],(435.688,911.218,13.73),(439.731,907.53,13.73),
         (442.04,907.53,13.73),(442.04,908.645,13.73),(442.04,914.529,17.7),
         (442.04,916.811,17.71),(432.677,916.811,17.71),(432.677,917.69,17.71))

LIBRARIAN=(430.84,914.91,13.73)
BELL=(432.716,913.759,14.994)
ISSUE=(443.975,889.181,12.721)
PRESS=(432.677,918.608,18.946)


def absolute(frame,nodes):
    return tuple(tuple(at(frame,row))for row in nodes)


TEA=((-333.8,808.4,23.64),(-341.48,808.365,23.657),(-351.61,808.4,23.66),
     (-351.61,813.848,23.706),(-349.88,816.769,23.706))
TASTING=(TEA[-1],(-351.16,815.442,23.706),(-356.34,815.235,23.706))
TEA_DOOR=absolute(p.TEA,((1.72,4.369,.066),(4.96,4.093,.066),(10.045,4.093,.0),
                        (10.184,-3.69,.02)))
TEA_BUYER=(-349.88,819.146,23.706)
TINS=absolute(p.TEA,((-3.562,1.324,1.481),(-4.74,1.324,1.481),(-5.918,1.324,1.481)))
LETTER=absolute(p.CIVIC,((.0,-8.459,.302),(.0,-5.348,.305),(.0,-4.511,.138),
                          (.0,.998,.066),(-2.487,4.726,.066)))
DIAL=absolute(p.CIVIC,((-2.487,4.726,.066),(-.947,3.069,.066),(4.387,3.069,.066),(5.322,3.415,.066)))
DROP=absolute(p.CIVIC,((5.322,3.415,.066),(.0,2.751,.066),(.0,-3.024,.066),
                         (.0,-4.61,.138),(.0,-5.899,.302),(5.162,-5.886,.302)))
POSTAL=tuple(at(p.CIVIC,(-2.487,7.163,.066)))
WHEEL=tuple(at(p.CIVIC,(4.341,4.649,1.652)))
LEVER=tuple(at(p.CIVIC,(6.341,4.623,1.706)))
OUTBOX=tuple(at(p.CIVIC,(5.322,-4.221,1.656)))

def links():
    for name,route in (("paint",PAINT),("desk",LIBRARY),("press",GALLERY),("van",DELIVERY),
                       ("tea",TEA),("tasting",TASTING),("passage",TEA_DOOR),("mail",LETTER),("dial",DIAL),("bin",DROP),
                       ("court",SECOND),("books",BARROW),("green",PARASOL),("neon",TEA_NEIGHBOUR),
                       ("civic",POST_NEIGHBOUR),("yard",DEPOT),("west",WEST_WING),("seat",CHAIR_PATH)):
        for i,(a,b)in enumerate(zip(route,route[1:])):
            yield dict(name=f"street_{name}_{i}",points=(a,b),closed=False)


SECOND=((511.75,867.75,11.498),(528.25,867.75,11.554),(528.25,892.25,11.713),
        (511.75,892.25,11.661),(511.75,867.75,11.498))
BARROW=(NORTHWEST,(383.651,891.457,11.643),(378.837,891.597,11.649))
PARASOL=(TEA[1],(-341.565,806.035,23.74),(-342.729,804.147,23.64),(-342.826,802.362,23.64))
TEA_NEIGHBOUR=(TEA[2],(-351.739,806.62,23.74),(-355.942,806.622,23.74),(-356.911,805.999,23.738),
               (-356.986,803.782,23.64),(-359.895,801.782,23.64),(-360.88,797.085,23.64),(-359.019,793.644,23.64),(-358.148,790.186,23.64),(-358.267,781.53,23.64),
               (-361.08,781.53,23.64))
POST_NEIGHBOUR=(LETTER[0],(-74.692,348.5,3.779),(-79.973,348.5,3.794),(-85.968,344.848,3.96))
MORNING=(NORTHWEST,(382.804,891.463,11.64),(377.49,891.408,11.63),(375.438,892.678,11.63),(372.178,892.62,11.637),(370.96,891.56,11.64),
         (366.408,891.459,11.672))
GIVE_WAY=((366.408,891.459,11.672),(366.408,889.472,11.486),(366.408,884.731,11.459))
YARD=(LETTER[1],(-66.911,340.594,3.938),(-67.583,339.407,3.936))
WEST_WING=(LIBRARY[9],(428.819,908.947,13.73),(425.084,909.133,13.73),
           (424.952,913.637,13.73),(420.813,913.648,13.73),(419.784,915.68,13.73),(419.981,918.806,13.73))


# Step down from the receipt box onto the public side of the loading bay.
DEPOT=(DROP[-1],(-67.091,346.909,3.939),(-69.668,347.561,3.939),(-69.668,348.025,3.939))
PACKET=(-70.829,348.025,5.207)


# Two side-by-side open seats at the reading table. The approach
# follows the swept centre of the aisle, with the active claim chosen
# from open places when the visitor reaches the reading room.
CHAIR_PATH=(WEST_WING[2],(424.612,908.197,13.73),(421.982,908.104,13.73),
            (421.979,909.535,13.73),(421.981,912.047,13.73))
CHAIR_AIMS=((420.924,909.645,14.37),(420.923,911.973,14.37))

