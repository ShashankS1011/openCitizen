#include "SpaceGait.h"

#include <cassert>
#include <cmath>
#include <cstdio>
#include <limits>

using namespace SpaceGait;

int main()
{
    // At the low point on #86 a toe passed within 2.1 cm of the deck
    // at over 500 cm/s. The old height trigger grabbed it for one frame.
    for (double fps : {12., 18.,24.,30.,45.,60.,120.,144.})
    {
        const double dt=1./fps;
        for (double speed : {156.,320.,650.})
        {
            FContact toe;
            for (double t=0.; t<.105; t+=dt)
            {
                const double weight=toe.Update(dt,1.6,0.,speed,-9.,speed*2.65);
                assert(weight==0. && !toe.bPlanted);
            }
            // A low-angle landing at a slow deck-relative speed must
            // lock immediately and stay stable as the body moves over it.
            toe.Update(dt,1.4,0.,speed,-52.,52.);
            assert(toe.bPlanted && toe.bJustLanded);
            for (double t=dt; t<.13; t+=dt)
            {
                assert(toe.Update(dt,1.2,2.,speed,0.,11.)==1.);
                assert(toe.bPlanted && !toe.bJustLanded);
            }
            assert(toe.Update(dt,13.,16.,speed,160.,speed)==0.);
            assert(!toe.bPlanted);
            for (double t=dt; t<.054; t+=dt)
            {
                toe.Update(dt,1.8,0.,speed,-18.,0.);
                assert(!toe.bPlanted);
            }
            toe.Update(dt,.3,0.,speed,0.,std::numeric_limits<double>::infinity());
            assert(!toe.bPlanted);
            toe.Update(dt,.3,0.,speed,0.,8.);
            assert(toe.bPlanted);
        }
        FStrideBlend blend;
        blend.Advance(dt,156.,0.,0.,true);
        double prev=0.;
        for(int frame=0;frame<fps;++frame)
        {
            blend.Advance(dt,320.,1.,0.,true);
            const double w=blend.Jog.Value;
            const double time=dt*(frame+1);
            assert(w>=prev && w<=1.);
            if (time < .16)
            {
                assert(std::abs(w-(1.-(1.+33.*time)*std::exp(-33.*time)))<1.e-8);
                if (fps>=30.) assert(w-prev<.41);
            }
            prev=w;
        }
        assert(blend.Jog.Value==1.);
        // Reverse the target before the previous transition has settled.
        for (int frame=0;frame<150;++frame)
        {
            blend.Advance(dt,frame%3?650.:156.,frame%3?1.:0.,frame%3?1.:0.,true);
            assert(blend.Jog.Value>=0. && blend.Jog.Value<=1.);
            assert(blend.Sprint.Value>=0. && blend.Sprint.Value<=1.);
        }
        // Resets, airborne moments and rest never preserve a stale mix.
        blend.Advance(dt,0.,0.,0.,true);
        assert(!blend.Travelling && blend.Sprint.Value==0. && blend.Jog.Value==0.);
        blend.Advance(dt,650.,1.,1.,true);
        assert(blend.Sprint.Value==1. && blend.Jog.Value==1.);
        blend.Advance(dt,156.,0.,0.,false);
        assert(blend.Jog.Value==0. && !blend.Travelling);
    }
    std::puts("Walk/run/sprint swing and release, moving-deck catch, blended phase at 12–144 Hz");
}

