#include "SpaceTripCamera.h"

#include <cassert>
#include <limits>

int main()
{
	using namespace SpaceTripCamera;
	const FFrame Hover {true,false,53.,.04,0.};
	for (double Rate : {12.,24.,30.,60.,90.,120.,165.})
	{
		FFocus Lens;
		assert(!Lens.Ready());
		int Frames = 0;
		while (!Lens.Ready())
		{
			Lens.Update(Hover,1./Rate,false,false);
			assert(++Frames<Rate);
		}
		assert(Frames/Rate>=Exposure-1.e-9 && Frames/Rate<=Exposure+1./Rate+1.e-9);
		for (int i=0;i<10;++i)
		{
			Lens.Update(Hover,1./Rate,false,false);
			assert(Lens.Ready() && Lens.Settled==Exposure);
		}
		Lens.Update(Hover,1./Rate,true,false);
		assert(Lens.Hint==EHint::Developing && !Lens.Settled);
		Lens.Update(Hover,1./Rate,false,true);
		assert(Lens.Hint==EHint::Filed && !Lens.Settled);
	}
	FFocus Lens;
	const auto Check = [&](FFrame View, EHint Hint, double Dt=1./24.)
	{
		for (int i=0;i<30;++i) { Lens.Update(Hover,1./24.,false,false); }
		assert(Lens.Ready());
		Lens.Update(View,Dt,false,false);
		assert(Lens.Hint==Hint && !Lens.Settled);
		Lens.Update(Hover,1./24.,false,false);
		assert(!Lens.Ready());
	};
	Check({},EHint::Hidden);
	Check({true,false,29.99,0.,0.},EHint::Climb);
	Check({true,false,100.,75.001,0.},EHint::Slow);
	Check({true,false,2000.,280.01,0.},EHint::Slow);
	Check({true,true,90.,6.,-8.1},EHint::Steady);
	Check({true,false,90.,6.,8.1},EHint::Steady);
	Check({true,false,NAN,6.,0.},EHint::Steady);
	Check({true,false,35.,NAN,0.},EHint::Steady);
	Check({true,false,35.,1.,NAN},EHint::Steady);
	Check(Hover,EHint::Steady,.5);
	Check(Hover,EHint::Steady,0.);
	Check(Hover,EHint::Steady,-.1);
	Check(Hover,EHint::Steady,std::numeric_limits<double>::infinity());
	const FFrame Ascent {true,false,1800.,280.,8.};
	Lens={};
	for (int i=0;i<30;++i) { Lens.Update(Ascent,1./24.,false,false); }
	assert(Lens.Ready());
	assert(FrameKind(Hover)==EView::Town && FrameKind(Ascent)==EView::Above);
	assert(FrameKind({true,false,45000.,1.,0.})==EView::Stars);
	assert(FrameKind({true,true,45000.,0.,0.})==EView::Cabin);
}
