#include "SpaceLandingLeg.h"

#include <cstdio>
#include <cstdlib>

namespace
{
	using namespace spaceflight::leg;
	int Checks = 0;
	void Check(const bool Ok)
	{
		if (!Ok)
		{
			std::fprintf(stderr, "Landing articulation check %d failed\n", Checks);
			std::abort();
		}
		++Checks;
	}

	void Exact(const double Error)
	{
		Check(std::abs(Error) < 1.e-10);
	}

	void Reach()
	{
		for (int Id=0; Id<Count; ++Id)
		{
			for (int I=-80; I<=80; ++I)
			{
				const double Grade = .0027*I;
				for (int H=-14; H<=18; ++H)
				{
					const Surface S{.01*H, Grade, -.75*Grade};
					const auto P = Solve(Id,1.,true,S);
					Check(P.Loaded);
					Exact(P.Residual);
					Exact(length(P.Knee-P.Top)-Link);
					Exact(length(P.Base-P.Knee)-Link);
					Exact(P.SealScale*(UpperSeal-LowerSeal)+LowerSeal+P.Stroke-UpperSeal);
					// The ankle centre stays on the piston rail while the
					// entire lower face rests on the tilted surface.
					const Vec3d Sole = Vec3d(0.,0.,P.Stroke+AnkleZ)-P.Normal*AnkleZ;
					const auto Face = normalized(Vec3d(1.,0.,Grade));
					const auto Across = cross(P.Normal,Face);
					for (const double X : {-.42,.42})
					{
						for (const double Y : {-.26,.26})
						{
							const auto Corner = (Sole+X*Face+Y*Across)*P.Scale;
							Exact(Corner.z-S.HeightM-Grade*Corner.x-S.RightGrade*Corner.y);
						}
					}
				}
			}
			// Flight and uneven terrain outside suspension travel.
			for (int I=0; I<=1000; ++I)
			{
				const double T = I*.001;
				const Surface S{-4.+T*9., -2.*T, T};
				const auto P = Solve(Id,T,T>.5,S);
				Check(P.Stroke>=MinStroke && P.Stroke<=MaxStroke && P.SealScale>0.);
				Exact(length(P.Top-P.Knee)-Link);
				Exact(length(P.Base-P.Knee)-Link);
				Check(P.Normal.z>.960 && !P.Loaded);
				Check(Door(T)>=0. && Door(T)<=1.);
				if (T<.17) { Check(P.OriginM.z>-.31); }
				if (T>.267) { Exact(Door(T)-1.); }
				if (T<.85) { Exact(P.Stroke); }
			}
		}
		Check(Solve(1,1.,true,{-.155}).Loaded);
		Check(!Solve(0,1.,true,{}).Loaded);
		Check(!Solve(2,1.,false,{}).Loaded);
		Exact(Solve(0,1.,true,{.091}).Stroke-.1);
		Exact(Solve(1,1.,true,{.108}).Stroke-.108);
		Exact(Solve(1,1.,false,{}).Stroke+.031);
	}

	void Ramp()
	{
		for (int I=-34; I<=33; ++I)
		{
			for (int J=-8; J<=8; ++J)
			{
				const Surface S{.01*I, .041*J, 0.};
				const double A = FitRamp(S);
				const double X = RampToeM.x-RampHingeX, Z = RampToeM.z;
				const double Tx = X*std::cos(A)-Z*std::sin(A);
				const double Tz = X*std::sin(A)+Z*std::cos(A);
				Check(std::abs(Tz-Z-S.HeightM-RampLipM-S.ForwardGrade*(Tx-X))<1.e-8);
			}
		}
		Exact(FitRamp({}));
		Exact(FitRamp({.84})+planet::kPi*(8./180.));
		Exact(FitRamp({-.84})-planet::kPi*(8./180.));
		Exact(FitRamp({-.016}));
	}
}

int main()
{
	Reach();
	Ramp();
	std::printf("%d articulated foot and ramp checks passed\n", Checks);
	return 0;
}
