#include "SpaceCanopyLight.h"

#include <cstdio>
#include <cstdlib>

using wyvern::canopy::Through;

namespace
{
	int Checks=0;
	void Expect(bool Ok,const char* What)
	{
		if (!Ok) { std::fprintf(stderr,"Canopy light: %s\n",What); std::abort(); }
		++Checks;
	}
}

int main()
{
	const planet::Vec3d Fore{.6,0.,.8},Aft{-.8,0.,.6},Below{0.,0.,-1.};
	const double Noon=Through(.8,Fore,1.).Lumens;
	Expect(Noon>80000. && Noon<125000.,"noon fills the deck");
	Expect(Through(-.3,Below,1.).Lumens==0.,"night is dark");
	Expect(Through(.6,Aft,1.).Lumens<Noon,"sun astern gives less");
	Expect(Through(-.9,Below,0.).Lumens==0. && Through(-.9,Fore,0.).Lumens>20000.,"no sky in space, only sunlight");
	Expect(Through(.8,Fore,0.,true).Lumens==0.,"dark in shadow");
	const auto Dusk=Through(.03,{.99,0.,.05},1.);
	Expect(Dusk.Tint.x>Dusk.Tint.z || Dusk.Lumens<20000.,"warm low sun");
	double Last=Through(-1.,Fore,1.).Lumens;
	for (int I=-1000; I<=1000; ++I)
	{
		const auto L=Through(I*.001,Fore,1.);
		Expect(L.Lumens>=Last-1.e-6 && L.Lumens-Last<1500.,"sunrise without a step");
		Expect(L.Tint.x>0. && L.Tint.x<=1. && L.Tint.z>0. && L.Tint.z<=1.,"tint in range");
		Last=L.Lumens;
	}
	std::printf("Canopy light: %d checks, noon %.0f lm\n",Checks,Noon);
	return 0;
}
