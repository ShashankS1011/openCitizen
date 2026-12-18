"""Repair specific mismatches between base prop scatter and surveyed streets.

The NEXT source remains unchanged. Exact expected poses travel with
every adjustment, since older overlays can erase indices before us.
"""

# The uncut towers are broader than their 120 m plots. Both are
# non-interactive background buildings. Bases are on raised islands.
LIBRARY=225
FIT={37:("mc6_aspire_loop_arch_420m",.68),39:("mc6_corporate_ziggurat_440m",.439)}

# Opposing arrays of planters were previously scattered through the
# actual road at these junctions. Lift complete pairs including foliage.
CLEAR=(
    20446,20466,20469,20649,20652,21536,21540,
    21579,21580,21582,21584,21585,21597,
    21616,21618,21620,21822,21824,21825,21830,21997,22003,
    25889,25928,26783,26789,26804,26980,27502,27565,
    27576,27578,27579,27580,27582,27585,27586,27597,27600,27793,28491,
    50795,50859,50920,51003,51004,51006,51048,51216,51259,51348,
)


def changes(city):
    alterations=[]
    for i in (*FIT,LIBRARY,*CLEAR):
        original=city["instances"][i]
        part=city["block_part_ids"][original[0]]
        assert (part==FIT[i][0] if i in FIT else part=="cdi_civic_library_pavilion_32m" if i==LIBRARY else part.startswith(("mk","meridian_next_olive")))
        pose=original[2:]
        replacement=pose[:4]+[.0,.0,FIT[i][1]] if i in FIT else []
        alterations.append(dict(host=i,part=part,before=pose,after=replacement))
    return alterations
