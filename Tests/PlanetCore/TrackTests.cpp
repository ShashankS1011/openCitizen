#include "PlanetTracks.h"
#include "TestHarness.h"
#include <cmath>
#include <limits>

using namespace planet;

TEST(track_centre_and_ends) {
    TrackBed bed;
    CHECK(!bed.swept(0,0,4));
    CHECK(bed.add(29.,-.37,35.,-.37,2.1));
    CHECK(bed.swept(32.,.93,0.));
    CHECK(!bed.swept(32.,1.75,0.));
    CHECK(bed.swept(32.,1.75,.4));
    CHECK(bed.swept(37.08,-.37,0.));
    CHECK(!bed.swept(37.2,-.37,0.));
    CHECK(!bed.swept(26.8,-.37,0.));
    CHECK(!bed.swept(24.,-.37,0.));
    // The return lane straddles a bin in both axes.
    CHECK(bed.add(-34.,-34.,-29.,-29.,1.));
    CHECK(bed.swept(-32.51,-31.5,0.));
    CHECK(!bed.swept(-32.99,-31.,0.));
    CHECK(bed.swept(-32.99,-31.,.8));
}

TEST(track_postern_and_survey_edge) {
    TrackBed bed;
    // Actual interval on the approach to the Mos Karris east gate.
    CHECK(bed.add(548.26,57.25,554.09,59.13,1.72));
    CHECK(bed.swept(551.8,55.8,1.65));
    CHECK(!bed.swept(551.8,55.8,.35));
    CHECK(!bed.swept(551.8,64.3,2.));
    CHECK(bed.add(1424.,50.,1436.,50.,3.));
    CHECK(bed.swept(1426.,51.49,0.));
    CHECK(!bed.swept(1426.,51.51,0.));
    CHECK(bed.add(1658.,50.,1664.,50.,3.));
    CHECK(!bed.swept(1658.,50.02,4.));
    CHECK(!bed.swept(1660.,50.,4.));
    CHECK(!bed.swept(999999.,50.,4.));
}

TEST(track_reject_bad_data) {
    TrackBed bed;
    const double nan=std::numeric_limits<double>::quiet_NaN();
    CHECK(!bed.add(nan,1.,0.,0.,1.));
    CHECK(!bed.add(8.,1.,0.,0.,-1.));
    CHECK(!bed.add(8.,1.,0.,0.,nan));
    CHECK(!bed.add(8.,1.,8.,1.,2.));
    CHECK(!bed.add(18.,1.,0.,0.,2.));
    CHECK(!bed.add(1755.,1.,1747.,0.,2.));
    CHECK(bed.add(-1750.,-1750.,-1747.,-1749.,12.));
    CHECK(!bed.swept(nan,50.,4.));
    CHECK(!bed.swept(-1750.,-1750.,5.));
}
