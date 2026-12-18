#include "SpaceSurveyLock.h"

#include <cassert>
#include <cmath>
#include <cstdio>
#include <limits>

int main()
{
	using namespace SpaceSurvey;
	for (int rate : {15,24,30,45,60,90,144})
	{
		const double dt = 1./rate;
		FLock lock;
		int count = 0;
		for (int i=0; i<rate*5; ++i)
		{
			if (lock.Advance(dt,true,41,.2,.5))
			{
				assert(i*dt >= DwellSec-1.e-6 && i*dt <= DwellSec+dt+.0001);
				++count;
			}
		}
		assert(count==1 && lock.Fill()==1.);
		assert(!lock.Advance(dt,true,42,3.,1.));
		assert(!lock.Advance(dt,false,42,0.,1.));
		assert(lock.Fill()==0.);
		for (int i=0; i<rate*3; ++i)
		{
			assert(!lock.Advance(dt,true,42,.8,.5));
		}
		assert(!lock.Advance(30.,true,42,0.,1.));
		assert(lock.Fill()<.1);
		for (int i=0; i<rate/2; ++i)
		{
			assert(!lock.Advance(dt,true,42,.1,.5));
		}
		assert(!lock.Advance(dt,true,0,0.,1.) && lock.bMoved && lock.Fill()==0.);
		for (int i=0; i<rate; ++i)
		{
			assert(!lock.Advance(dt,true,static_cast<unsigned>(42+i%2),0.,1.));
		}
	}
	assert(Payout(0,0)==0 && Payout(1,0)==110 && Payout(2,0)==295);
	assert(Payout(1,1)==0 && Payout(2,1)==185 && Payout(2,2)==0 && Payout(3,0)==0);
	assert(IsNewReading(0,0.) && !IsNewReading(1,79.999) && IsNewReading(1,80.));
	assert(!IsNewReading(1,std::numeric_limits<double>::infinity()) && !IsNewReading(2,399.));
	puts("Field scanner holds, relatching, interrupted targets, duplicate and incremental payments passed");
}
