#include "SpaceResidentStride.h"
#include "SpaceSaffronStairs.h"

#include <cassert>
#include <cmath>
#include <cstdio>

namespace
{
	using namespace SpaceGround;
	using namespace SpaceResidentStride;

	void IndividualStride()
	{
		int Counts[2][2]{};
		int Starts[4]{};
		for (std::uint32_t Seed=0; Seed<4096; ++Seed)
		{
			const auto A=FWalk::Choose(Seed), B=FWalk::Choose(Seed);
			assert(A.Phase>=0. && A.Phase<4. && A.Phase==B.Phase && A.Left==B.Left && A.LongStep==B.LongStep);
			assert(Seed%3u!=0 || !A.LongStep);
			++Counts[A.LongStep][A.Left];
			++Starts[static_cast<int>(A.Phase)];
		}
		for (const auto& Pace : Counts)
		for (const auto Count : Pace) { assert(Count>500 && Count<1600); }
		for (const auto Count : Starts) { assert(Count>910 && Count<1140); }

		for (double Hz : {20.,24.,30.,40.,60.,90.,144.})
		{
			FWalk Walker;
			Walker.LongStep=true;
			Walker.LevelAge=1.;
			const double Dt=1./Hz;
			double Share=0.;
			for (int Frame=0; Frame<.25*Hz; ++Frame)
			{
				const double Old=Share;
				Share=Walker.Advance(Dt,false);
				assert(Share>=Old && Share<=(Old+7.21*Dt));
			}
			assert(Share==1.);
			for (int Frame=0; Frame<.25*Hz; ++Frame)
			{
				const double Old=Share;
				Share=Walker.Advance(Dt,true);
				assert(Share<=Old && Share>=(Old-7.21*Dt));
			}
			assert(Share==0.);
			for (int Frame=0; Frame<.58*Hz; ++Frame) { assert(Walker.Advance(Dt,false)==0.); }
			assert(Walker.Advance(Dt,true)==0.);
			for (int Frame=0; Frame<.91*Hz; ++Frame) { Share=Walker.Advance(Dt,false); }
			assert(Share==1. && Walker.Advance(.25,false)==0.);
		}
		using ETake=SpacePlayerStride::ETake;
		for (bool Left : {false,true})
		{
			SpacePlayerStride::FState Motion;
			Motion.Left=Left;
			Motion.Rest=.22;
			double Phase=0.;
			for (int Frame=1; Frame<=10; ++Frame)
			{
				auto Hit=Motion.Advance({.05,7.,0.,140.,140.,1.,true},185.25,Phase);
				assert(Hit.Take==(Left ? ETake::WalkStartL : ETake::WalkStartR));
				assert(FWalk::LaunchBias(Hit,Motion.Distance,0.)==0.);
				Phase+=FWalk::LaunchBias(Hit,Motion.Distance,1.);
				assert(std::abs(Phase-(Left ? .875 : 3.305)-(Frame*7.+3.)/185.25)<1.e-8);
				Hit.Elapsed=.51;
				assert(FWalk::LaunchBias(Hit,Motion.Distance,1.)==0.);
			}
			const SpacePlayerStride::FSample Run{ETake::RunStartR};
			assert(FWalk::LaunchBias(Run,70.,1.)==0.);
		}
	}

	void Terrain()
	{
		auto Edge = [](double A,double B,double,double) { return FEdge{.5*(A+B),0.}; };
		for (double Bank : {-.32,0.,.41})
		for (double Grade : {-.48,-.02,.0,.03,.45})
		for (double Bend : {-.002,-.0005,.0,.0013,.002})
		{
			const auto Ground = [=](double X,double Y)
			{
				return FPlane{.64+Bank*X+Grade*Y+Bend*(Y*Y-X*X),
					Bank-2.*Bend*X,Grade+2.*Bend*Y,true};
			};
			FProfile P;
			P.Trace([&](double Y){ return Ground(0.,Y); },Edge,{},true);
			const auto Mode=Fit(P,[&](double X){ return Ground(X,0.); });
			assert(Mode==ESupport::Profile && P.Valid && !P.Stairs());
			for (double X=-21.; X<=21.; X+=3.)
			for (double Y=-52.; Y<=52.; Y+=4.)
			{
				auto Expected=Ground(X,Y);
				assert(std::abs(P.Height(X,Y)-Expected.Z)<1.e-6);
				assert(std::abs(P.Bank(X)-Expected.XGrade)<1.e-6);
				assert(std::abs(P.Incline(Y)-Expected.YGrade)<1.e-6);
			}
			// Further than the survey reaches, extrapolate the tangent
			// so an outstretched ankle can't create a second crest.
			assert(std::abs(P.Height(0.,82.)-P.Height(0.,52.)-30.*P.Incline(52.))<1.e-6);
		}
		for (int Case=0; Case<5; ++Case)
		{
			FProfile P;
			P.Trace([&](double Y)
			{
				if (Case==0 && Y>35.) { return FPlane{14.,0.,0.,true}; }
				if (Case==1 && Y<0.) { return FPlane{}; }
				if (Case==2 && Y<0.) { return FPlane{-48.,0.,0.,true}; }
				return FPlane{0.,0.,0.,true};
			},Edge,{},true);
			assert(Fit(P,[&](double X)
			{
				if (Case==3 && X>0.) { return FPlane{}; }
				if (Case==4 && X<0.) { return FPlane{9.,0.,0.,true}; }
				return FPlane{0.,0.,0.,true};
			})==ESupport::Sweep);
			assert(!P.Valid);
		}
	}

	void Survey()
	{
		for (double Hz : {20.,24.,30.,40.,60.,90.,144.})
		{
			for (double Speed : {0.,115.,139.,165.})
			{
				FSurvey Cache;
				const double Dt=1./Hz;
				int Rays=0;
				for (int Frame=0; Frame<10*Hz; ++Frame)
				{
					if (!Cache.Probe(Dt,Dt*Speed,0.,0.,Frame>0)) { continue; }
					auto Ground=[&](double){ ++Rays; return FPlane{0.,0.,0.,true}; };
					FProfile P;
					P.Trace(Ground,[](double,double,double,double){ return FEdge{}; },{},true);
					Cache.Support=Fit(P,Ground);
					assert(Cache.Support==ESupport::Level);
				}
				assert(Rays<= (Speed>0. ? 620 : 204));
				assert(Cache.Probe(Dt,1.,.42,0.,true));
				assert(Cache.Probe(Dt,1.,0.,.22,true));
				assert(Cache.Probe(Dt,0.,0.,0.,false));
				Cache.Support=ESupport::Profile;
				assert(Cache.Probe(Dt,.15,0.,0.,true));
			}
		}

		// A walker reaching the second flight has both leading treads
		// beyond the old 52 cm ray for one last cached step.
		FProfile Entry;
		Entry.Trace([](double Y){ return FPlane{Y>=87.1 ? 16.*2. : Y>=54. ? 16. : 0.,0.,0.,true}; },
			[](double,double,double A,double){ return FEdge{A==0. ? 54. : 87.1,0.}; },{},true);
		assert(Entry.Stairs() && Entry.Count==2);
		assert(Fit(Entry,[](double){ assert(false); return FPlane{}; })==ESupport::Profile);
		double Shift=-18.5;
		assert(Entry.HoldShift(0.,76.,0.,90.,8.1,true,Shift));
		assert(std::abs(Shift+18.5)<1.e-6);
	}

	void HandOver()
	{
		FProfile Level;
		FTread Touch{-14.,true};
		for (int Step=0; Step<8; ++Step)
		{
			const double Advance=.12*Step;
			const FPoint Ankle{9.,18.-Advance,7.85};
			const FPoint Toe{9.,32.-Advance,2.44};
			Touch.ToeOffset=-14.+Advance;
			const auto P=FPlacement::Resolve(Level,Ankle,Toe,0.,0.,nullptr,&Touch,true,1./40.);
			assert(std::abs(P.Shift+Toe.Y-18.)<1.e-6 && P.Heel==0. && P.Toe==0. && Touch.Held);
		}
		const auto Raised=FPlacement::Resolve(Level,{9.,10.,7.85},{9.,24.,2.44},.8,6.,nullptr,&Touch,true,1./40.);
		assert(!Touch.Held && Raised.Clearance>5.);
		Touch={-18.,true};
		const auto Lost=FPlacement::Resolve(Level,{9.,10.,7.85},{9.,24.,2.44},0.,0.,nullptr,&Touch,true,1./40.);
		assert(!Touch.Held && Lost.Shift==0.);

		auto Flat=[](double){ return FPlane{0.,0.,0.,true}; };
		Level.Trace(Flat,[](double,double,double,double){ return FEdge{}; },{},true);
		assert(Fit(Level,Flat)==ESupport::Level);
		for (double Offset : {-25.,-24.99,-18.,18.,24.99,25.})
		{
			FTread Loaded{Offset,true};
			const auto Print=FPlacement::Resolve(Level,{9.,10.,7.85},{9.,24.,2.44},0.,0.,nullptr,&Loaded,true,1./40.);
			assert(Loaded.Held==(std::abs(Offset)<25.));
			assert(std::abs(Print.Shift-(Loaded.Held ? Offset : 0.))<1.e-6);
		}
		FProfile Flight;
		Flight.Valid=true;
		Flight.Count=1;
		FSurvey Cache;
		assert(!Cache.OnLanding(Flight,.05,true));
		for (int Frame=0; Frame<21; ++Frame) { assert(Cache.OnLanding(Level,.05,true)); }
		assert(!Cache.OnLanding(Level,.08,true));
		for (int Case=0; Case<6; ++Case)
		{
			FProfile Other=Level;
			auto& Centre=Other.Samples[FProfile::Radius];
			if (Case==0) { Centre.Hit=false; }
			if (Case==1) { Centre.Z=2.; }
			if (Case==2) { Centre.XGrade=.36; }
			if (Case==3) { Other.Valid=true; }
			assert(!Cache.OnLanding(Flight,.05,true));
			assert(!Cache.OnLanding(Other,Case==4 ? .25 : .05,Case!=5));
			assert(!Cache.OnLanding(Level,.05,true));
		}
	}

	void Stairs()
	{
		using namespace SpaceSaffron;
		assert(std::abs(Elevation(BottomY)-17.64)<1.e-6);
		assert(std::abs(Elevation(LandingY)-20.52)<1.e-6);
		assert(std::abs(Elevation(UpperY)-23.56)<1.e-6);
		assert(std::abs(Elevation(UpperEnd)-26.44)<1.e-6);
		assert(std::abs(Elevation(Base)-23.64)<1.e-6);
		for (double Start : {Approach,Second,Third,Descent})
		{
			const int Count=Start==Descent ? 17 : Start==Second ? 19 : 18;
			const double Length=Start==Descent ? .342 : Going;
			const double Rise=Start==Descent ? -2.80/17. : .16;
			for (int N=0; N<Count; ++N)
			for (double Along : {.001,.5,.999})
			for (double X : {Landing-1.3,StripX,Landing+1.3})
			{
				const double Y=Start+(N+Along)*Length;
				const double Z=Elevation(Start)+Rise*(N+(Rise>0. ? 1 : 0));
				assert(OnFlight({X,Y,Z}));
				assert(!OnFlight({X,Y,Z-.5}));
				assert(!OnFlight({X,Y,Z+.5}));
				assert(!OnFlight({Landing+2.6,Y,Z}));
			}
		}
		assert(!OnFlight({Landing,756.,26.44}));
		assert(!OnFlight({Landing,745.,17.64}));
		assert(!OnFlight({Landing,LandingY,17.64}));
	}

	void Route()
	{
		for (double Hz : {20.,24.,30.,40.,60.,90.,144.})
		for (double Scale : {.94,.97,1.,1.03})
		for (double Pace : {115.,127.,139.,165.,280.})
		for (int Scenario=0; Scenario<3; ++Scenario)
		{
			FMotion Walk;
			SpacePlayerStride::FState Player;
			const double Dt=1./Hz;
			double Phase=0., Travel=0., Clock=0., Expected=0.;
			bool Started=false, Stopped=false;
			for (int Frame=0; Frame<6*Hz; ++Frame)
			{
				const double Step = Scenario==2 && Frame==int(2.*Hz) ? .145 : Dt;
				const bool Moving=Clock>.40 && Clock<3.;
				const double Forward=Moving ? Pace/Scale : 0.;
				const bool Queue=Scenario==1 && Clock>=3.;
				const bool Same=Walk.Advance(Step,0.,Step*Forward,Moving && Frame%8==0 ? -16./Scale : 0.,
					0.,Queue ? Pace/Scale : Forward,0.,Frame>0);
				assert(Same==(Frame!=0));
				const auto Clip=Player.Advance(Walk.Frame,156.,Phase);
				Started|=Clip.Starts();
				Stopped|=Clip.Stops();
				Travel+=Walk.Frame.Travel;
				Expected+=Moving ? Pace*Step : 0.;
				if (Moving) { assert(Walk.WalkingForward()==(Forward<=215.)); }
				else { assert(!Walk.WalkingForward()); }
				if (Clock>3.20) { assert(Walk.Frame.Speed<1.e-6 && !Walk.Frame.Pushing); }
				assert(std::abs(Travel*Scale-Expected)<1.e-7);
				Clock+=Step;
			}
			assert(Started && Stopped);
			// A lateral sidestep around an obstacle is not a forward step.
			assert(Walk.Advance(Dt,-115.*Dt,0.,0.,.027,115.,0.,true));
			assert(std::abs(Walk.Frame.Forward)<1.e-8 && std::abs(Walk.RightCm-115.)<1.e-6);
			assert(!Walk.WalkingForward());
			assert(Walk.Advance(Dt,0.,115.*Dt,0.,.04,115.,0.,true) && !Walk.WalkingForward());
			assert(Walk.Advance(Dt,0.,-115.*Dt,0.,.0,-115.,0.,true) && !Walk.WalkingForward());
			assert(!Walk.Advance(Dt,0.,116.,0.,0.,128.,0.,true));
			assert(!Walk.Advance(Dt,0.,1.,71.,0.,128.,0.,true));
			assert(!Walk.Advance(.27,0.,0.,0.,0.,128.,0.,true));
			assert(!Walk.Advance(Dt,0.,0.,0.,1.6,128.,0.,true));
		}
	}
}

int main()
{
	IndividualStride();
	Terrain();
	Survey();
	HandOver();
	Stairs();
	Route();
	std::puts("Resident motion: 4096 gait seeds, 420 scaled routes, 75 banked surfaces, cost and stair handover OK");
}
