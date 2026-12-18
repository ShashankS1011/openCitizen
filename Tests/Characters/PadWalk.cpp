#include "SpaceRampApproach.h"

#include <cassert>
#include <random>

int main()
{
	using namespace SpaceRampApproach;
	const FPoint Meeting{-1.05,-1.72};
	const FPoint Outside{Behind,ClearSide};
	assert(Crosses({1.15,1.43},Meeting));
	assert(Crosses({.70,1.11},Meeting));
	assert(Crosses({10.,0.},{-9.,0.}));
	assert(Crosses({.7,5.},{.7,-5.}));
	assert(Crosses({.7,.3},{.7,.3}));
	assert(!Crosses({9.,18.},Outside));
	assert(!Crosses(Meeting,Outside));
	assert(!Crosses({6.,0.},{6.,0.}));
	assert(!Crosses({3.,1.61},{3.,2.5}));
	std::mt19937 Gen(1442131);
	std::uniform_real_distribution<double> Positions(-45.,45.);
	for (int i=0; i<24000; ++i)
	{
		FPoint A{Positions(Gen), Positions(Gen)}, B{Positions(Gen), Positions(Gen)};
		bool Hit=Crosses(A,B);
		assert(Hit==Crosses(B,A));
		assert(Hit==Crosses({A.X,-A.Y},{B.X,-B.Y}));
		for (int K=0;K<=24;++K)
		{
			double T=K/24.;
			double X=A.X+T*(B.X-A.X), Y=A.Y+T*(B.Y-A.Y);
			if (X>=-.47 && X<=4.78 && std::abs(Y)<=HalfLane) { assert(Hit); }
		}
	}
}
