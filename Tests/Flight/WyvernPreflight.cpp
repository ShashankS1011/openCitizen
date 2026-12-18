#include "SpaceWyvernPreflight.h"
#include "SpacePadWalk.h"

#include <cassert>
#include <cstdio>

int main()
{
	using namespace wyvern::preflight;
	int Checks = 0;
	// Valehaven's actual freight walk starts and ends under the two
	// stands. Recreate population before and after teleporting, changing
	// arrival yaw and operating either ramp. All checks use local metres.
	constexpr std::array<Vec3d,5> Freight = {{{-72.,44.,0.},{-46.,44.,0.},{-46.,0.,0.},{-46.,-44.,0.},{-72.,-44.,0.}}};
	for (int Pop = 0; Pop < 360; ++Pop)
	{
		const double Angle = Pop * planet::kPi / 180.;
		const Vec3d Ahead{std::cos(Angle), std::sin(Angle), 0.};
		const Vec3d Right{-Ahead.y,Ahead.x,0.};
		const Vec3d AcrossSector{8.3e7 * (Pop%2),-2.9e8 * (Pop%3),7.2e6 * (Pop%7)};
		for (int Initial = 0; Initial < 5; ++Initial)
		{
			Vec3d Start;
			const bool Ok = SpacePadWalk::Start(Initial,5,[&](int A,int B,double Mix)
			{
				Start = Freight[A]*(1.-Mix)+Freight[B]*Mix+AcrossSector;
				for (int Index : {0,4})
				{
					const auto Rel = Start-(Freight[Index]+AcrossSector);
					if (SpacePadWalk::Reserved(planet::dot(Rel,Rel),Rel.z,34.)) { return false; }
				}
				return true;
			});
			assert(Ok);
			assert(planet::length(Start-AcrossSector-Freight[std::clamp(Initial,1,3)]) < .001);
			for (int Index : {0,4})
			{
				const auto Rel = Start-(Freight[Index]+AcrossSector);
				const Vec3d Local{planet::dot(Rel,Ahead),planet::dot(Rel,Right),0.};
				assert(ClearLine(Local,Local) && ClearLine(Local,Local,true));
			}
			++Checks;
		}
	}
	assert(SpacePadWalk::Start(0,2,[](int A,int B,double Mix){ return A == 0 && B == 1 && Mix==.5; }));
	assert(!SpacePadWalk::Start(0,2,[](int,int,double){ return false; }));
	assert(!SpacePadWalk::Reserved(.2,2.5,36.) && !SpacePadWalk::Reserved(.2,-3.,36.));
	assert(SpacePadWalk::Reserved(12.*12.,0.,34.));
	assert(!OnFinal(20., -2., 0., 1.) && !OnFinal(6., -2., 100., 1.));
	assert(!OnFinal(2., 4., 0., 1.) && !OnFinal(-1., 0., 1., 1.));
	for (double Hz : {15.,30.,72.,144.})
	{
		for (int Step=0; Step<=12; ++Step)
		{
			Vec3d Walker{Step-12.,.03,0.};
			const auto Goal=Exit(Walker,{16.,3.,0.},true);
			for (double Z=24.; Z>=.6; Z-=2./Hz)
			{
				if (!OnFinal(Z,-2.,0.,.998)) { continue; }
				const double Gap=planet::length(Goal-Walker);
				if (Gap>0.) { Walker=Walker+(Goal-Walker)*(std::min(Gap,1.53/Hz)/Gap); }
			}
			assert(ClearLine(Walker,Walker,true));
			++Checks;
		}
	}
	// A mechanic crossing an open apron, then the same walk with two
	// rows of obstacles. All route legs must clear the same swept radius.
	const Vec3d StartM{45.41,13.15,0.};
	const Vec3d PadM=planet::normalized(StartM)*15.38;
	const Vec3d Toward=planet::normalized(PadM-StartM);
	const Vec3d Side{-Toward.y,Toward.x,0.};
	for (int Row=0; Row<=2; ++Row)
	{
		for (int Shift=-4; Shift<=4; ++Shift)
		{
			int Sweeps=0;
			auto Clear=[&](const Vec3d& A, const Vec3d& B)
			{
				++Sweeps;
				const Vec3d Along=planet::normalized(B-A);
				double Out=planet::length(B-A);
				for (int K=0; K<Row; ++K)
				{
					const Vec3d Block=StartM+Toward*(3.9+15.*K)+Side*(.15*Shift);
					const Vec3d Gap=Block-A;
					const double U=planet::dot(Along,Gap);
					const double D=planet::length(Gap-Along*U);
					if (D<.72 && U>=0.) { Out=std::min(Out,std::max(0.,U-std::sqrt(.72*.72-D*D))); }
				}
				return Out;
			};
			const Walk Back=CrossApron(StartM,PadM,Clear);
			assert(Back.Count>0 && Sweeps<=98);
			Vec3d At=StartM;
			for (int I=0; I<Back.Count; ++I)
			{
				const Vec3d Next=Back.Via[I];
				assert(Clear(At,Next)>=planet::length(Next-At));
				At=Next;
			}
			assert(planet::length(At-PadM)<.001 && Back.Length<39.);
			++Checks;
		}
	}
	assert(CrossApron(StartM,PadM,[](Vec3d,Vec3d) { return .0; }).Count==0);
	// Walking routes that cross the covered centre point of the landing
	// deck must remain continuous right through the change of shift.
	for (const bool Hot : {false,true})
	{
		for (int I=0; I<360; ++I)
		{
			const double Angle = I*planet::kPi/180.;
			const Vec3d Start{16.6*std::cos(Angle),16.6*std::sin(Angle),0.};
			Vec3d Here=Start;
			const Walk Path=Passage(Start,-Start,Hot);
			assert(Path.Count>1 && Path.Length<60.);
			for (int J=0; J<Path.Count; ++J)
			{
				assert(ClearLine(Here,Path.Via[J],Hot));
				Here=Path.Via[J];
			}
			assert(planet::length(Here+Start)<.005);
			++Checks;
		}
		for (int I=-29; I<=29; ++I)
		{
			for (int J=-25; J<=25; ++J)
			{
				const Vec3d Here{I*.5,J*.5,0.};
				if (ClearLine(Here,Here,Hot)) { continue; }
				const auto Safe=Exit(Here,{17.,11.,0.},Hot);
				assert(ClearLine(Safe,Safe,Hot));
				assert(planet::length(Safe-Here)<14.);
				if (ClearLine(Here,Here)) { assert(ClearLine(Here,Safe)); }
				++Checks;
			}
		}
	}
	for (const Station At : {Station::PortPanel,Station::HoldLeft,Station::HoldRight})
	{
		const auto Here=Place(At);
		const auto Safe=Exit(Here,{},true);
		assert(!ClearLine(Here,Here,true) && ClearLine(Here,Safe) && ClearLine(Safe,Safe,true));
		assert(planet::length(Safe-Here)<4.);
	}
	for (Station At : {Station::PortPanel,Station::HoldLeft,Station::HoldRight})
	{
		assert(ClearLine(Place(At),Place(At)));
		for (int I=0; I<720; ++I)
		{
			const double Angle = I*.00872664625997165;
			const Vec3d Start{16.6*std::cos(Angle),16.6*std::sin(Angle),.0};
			const Walk Path = Route(Start,At);
			assert(Path.Count > 0 && Path.Count < 10);
			assert(Path.Length <= 51.);
			Vec3d Leg = Start;
			for (int K=0; K<Path.Count; ++K)
			{
				assert(ClearLine(Leg,Path.Via[K]));
				assert(planet::length(Path.Via[K])<15.6);
				Leg = Path.Via[K];
			}
			assert(planet::length(Place(At)-Leg)<.001);
			++Checks;
		}
		assert(Route({-8.2,0.,0.},At).Count==0);
	}
	for (double Hz : {10.,15.,24.,30.,60.,144.})
	{
		const double Dt=1./Hz;
		Visit Walkout;
		assert(Walkout.Tick(Dt,false,true,true,false)==Step::EnRoute);
		assert(Walkout.Tick(Dt,true,false,true,false)==Step::Ready);
		assert(Walkout.Tick(Dt,true,true,true,false)==Step::Reading);
		for (int I=0; I<Hz*2.1; ++I) { Walkout.Tick(Dt,true,true,true,false); }
		assert(Walkout.Tick(Dt,true,false,true,false)==Step::Ready);
		assert(Walkout.ReadingSec==0. && Walkout.TestLamp()==-1);
		int Lamps=0;
		for (int I=0; I<Hz*4.; ++I)
		{
			Walkout.Tick(Dt,true,true,false,false);
			if (Walkout.TestLamp()>=0) { Lamps |= 1<<Walkout.TestLamp(); }
		}
		assert(Lamps==3 && Walkout.Now==Step::Report && !Walkout.Passed);
		Walkout.Tick(Dt,true,true,true,false);
		assert(Walkout.Passed);
		assert(Walkout.Tick(Dt,true,false,true,false)==Step::Leave);
		++Checks;
	}
	Visit Missed, NoShow;
	assert(Missed.Tick(187.,false,false,false,false)==Step::Leave);
	NoShow.Tick(.1,true,false,true,false);
	assert(NoShow.Tick(83.,true,false,true,true)==Step::Ready);
	assert(NoShow.Tick(83.,true,false,true,false)==Step::Leave);
	std::printf("%d ground crew route and inspection cases passed\n",Checks+2);
}
