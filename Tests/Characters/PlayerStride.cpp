#include <cstdio>
#include "SpacePlayerStride.h"
#include "SpaceGait.h"

#include <cassert>
#include <limits>

namespace
{
	using namespace SpacePlayerStride;

	void Travel(double Cap, double Dt)
	{
		// A full acceleration, cruise, release, recovery and a second
		// start. Test the same foot choice at low and high tick rates.
		FState State;
		double Phase = 0.;
		double Speed = 0.;
		const double Stride = Cap < 200. ? 156.09 : Cap < 400. ? 245.81 : 318.59;
		const auto Tick = [&](bool Forward)
		{
			const double V = Forward ? std::min(Cap, Speed + 2048.*Dt)
				: std::max(0.,Speed - (1400.+16.*Speed)*Dt);
			const double D = (V+Speed)*.5*Dt;
			Phase = SpaceGait::Advance(Phase,D/Dt,Stride,Dt);
			Speed = V;
			const auto S = State.Advance({Dt,D,0.,Speed,Cap,1.,Forward},Stride,Phase);
			assert(S.Time >= 0. && S.Time <= 2.38);
			assert(S.Weight >= 0. && S.Weight <= 1.);
			assert(Phase >= 0. && Phase < 12.);
			return S;
		};
		for (double T=0.; T<.2; T+=Dt) { assert(Tick(false).Weight == 0.); }
		for (int Pass=0; Pass<2; ++Pass)
		{
			int Began = 0;
			double LastT = 0.;
			double LastPhase = Phase;
			for (double T=0.; T<1.55; T+=Dt)
			{
				const auto S = Tick(true);
				if (S.Starts())
				{
					if (S.Crossfade > 0.) { ++Began; }
					const int Expected = (Cap < 200. ? 1 : Cap < 400. ? 3 : 5) + Pass;
					assert(static_cast<int>(S.Take) == Expected);
					assert(S.Time > LastT);
					if (S.Weight < 1. && LastT > 0.)
					{
						assert(Phase > LastPhase && Phase-LastPhase <= Dt*2.1+.0001);
					}
					LastT = S.Time;
				}
				if (T > .8) { assert(S.Weight == 0.); }
				LastPhase = Phase;
			}
			assert(Began == 1 && LastT > .54);
			const auto Brake = Tick(false);
			assert(Brake.Stops() && Brake.Crossfade > .1 && Brake.Weight == 1.);
			for (double T=Dt; T<1.4; T+=Dt)
			{
				const auto S = Tick(false);
				assert(S.Crossfade == 0.);
				if (T < .40) { assert(S.Take == Brake.Take); }
				if (T > 1.) { assert(S.Weight == 0.); }
			}
		}
	}
}

int main()
{
	using namespace SpacePlayerStride;
	// Mean knuckle, middle and tip rotations in the downhill walk.
	const auto Index = FFreeFinger::Correction(0,25.,-11.,-7.);
	const auto Pinky = FFreeFinger::Correction(3,14.,2.,3.);
	assert(Index.Middle-11.>5. && Index.Tip-7.>2.);
	assert(Pinky.Middle+2.>Index.Middle-11. && Pinky.Tip+3.>Index.Tip-7.);
	assert(FFreeFinger::Correction(2,45.,41.,46.).Middle==0.);
	assert(FFreeFinger::Correction(3,42.,42.,47.).Tip==0.);
	assert(FFreeFinger::Correction(4,22.,-10.,-10.).Tip==0.);
	assert(FFreeFinger::Correction(1,24.,-9.,8.).Middle>FFreeFinger::Correction(1,12.,-9.,8.).Middle);
	for (const auto Hz : {15.,23.98,30.,60.,90.,120.,144.,240.})
	{
		for (const auto Cap : {156.,320.,650.}) { Travel(Cap,1./Hz); }
	}
	for (const auto& Curve : {Walk,Run,Sprint})
	{
		for (int I=0; I<10; ++I) { assert(std::abs(Curve.Match(Curve.Travel[I])-.1*I)<1.e-6); }
	}
	for (int I=0; I<550; ++I)
	{
		const auto A = FFootfall::Brake(.001*I,true);
		const auto B = FFootfall::Brake(.001*I,false);
		assert(A.Arc >= 0. && B.Arc >= 0. && (A.Arc == 0. || B.Arc == 0.));
		if (I>=80 && I<=350)
		{
			// No simultaneous clearance pulses after the initial landing.
			assert(std::max(A.Pressure,B.Pressure) == 1.);
			for (double Gap : {-3.,0.,2.,10.})
			{
				const double Lowest = Gap+std::min(A.Place(Gap,8.),B.Place(Gap,8.));
				assert(std::abs(Lowest) < 1.e-6);
			}
		}
	}
	// Distances between the initial prints and the idle stance in the
	// walk, run and sprint stops. The sprint's forward boot travelled
	// 55 cm even though its distance to the first recovery pose was 8.
	for (double Travel : {0.,1.,8.,13.2,22.,24.6,28.1,31.3,35.8,55.2})
	{
		auto Prior = FFootfall::Recover(.176,false,Travel);
		for (int I=177; I<=940; ++I)
		{
			const double Age = .001*I;
			const auto A = FFootfall::Recover(Age,true,Travel);
			const auto B = FFootfall::Recover(Age,false,Travel);
			assert(A.Hold>=0. && A.Hold<=1. && B.Hold>=0. && B.Hold<=Prior.Hold);
			assert(A.Arc>=0. && A.Arc<=11. && B.Arc>=0. && B.Arc<=11.);
			assert(A.Arc==0. || B.Arc==0.);
			assert(A.Pressure==1. && B.Pressure==1.);
			assert(std::abs(B.Hold-Prior.Hold)*Travel*1000.<320.);
			if (Age>.73) { assert(A.Hold==0. && B.Hold==0. && A.Arc==0. && B.Arc==0.); }
			if (Age>.46) { assert(FFootfall::Settle(Age,Travel)==0.); }
			for (double Gap : {-4.,0.,9.,14.})
			{
				const double Lowest = Gap+std::min(A.Place(Gap,6.),B.Place(Gap,6.));
				assert(std::abs(Lowest)<1.e-6);
			}
			Prior=B;
		}
	}
	FState State;
	double P = 0.;
	const FFrame Idle{.033,0.,0.,0.,320.,1.,false};
	for (int I=0; I<12; ++I) { State.Advance(Idle,156.,P); }
	auto Turn = Idle;
	Turn.Yaw = -.08;
	for (int I=0; I<42; ++I)
	{
		const auto S = State.Advance(Turn,156.,P);
		assert(S.Take == ETake::TurnL && S.Time <= .39);
	}
	Turn.Yaw = .066;
	assert(State.Advance(Turn,156.,P).Take == ETake::TurnR);
	for (int I=0; I<20; ++I) { State.Advance(Idle,156.,P); }
	assert(State.Playing == ETake::None);
	const FFrame Start{.033,1.,0.,66.,320.,1.,true};
	const FFrame Cruise{.033,10.,0.,320.,320.,1.,true};
	assert(State.Advance(Start,245.,P).Starts());
	assert(State.Advance(Cruise,245.,P).Starts());
	assert(State.Advance(Idle,156.,P).Stops());
	assert(State.Advance(Start,245.,P).Starts());
	assert(State.Advance({.033,1.,0.,60.,320.,-1.,true},245.,P).Crossfade > 0.);
	assert(State.Playing == ETake::None);
	for (double Bad : {-1.,.5,std::numeric_limits<double>::quiet_NaN()})
	{
		auto Invalid = Start;
		Invalid.Dt = Bad;
		assert(State.Advance(Invalid,245.,P).Take == ETake::None);
	}
	assert(State.Advance({.033,760.,0.,320.,320.,1.,true},245.,P).Weight == 0.);
	assert(State.Advance(Cruise,245.,P).Weight == 0.);
	// The end of a sprint, let go at every moment of the stride: they run out over a long step, and the take goes by the ground they cover.
	for (int K=0; K<40; ++K)
	{
		State={}; P=K/40.;
		const FFrame Fast{1./60.,650./60.,0.,650.,650.,1.,true};
		for (int I=0; I<30; ++I) { P+=Fast.Travel/318.59; State.Advance(Fast,318.59,P); }
		const double Way=FRunOut::Way(P-std::floor(P),650.), Brake=650.*650./(2.*Way);
		assert(Way>=100.-1e-6 && Way<=126.+1e-6 && 2.*Way/650.+2./60.<=.4501); // (the two frames until it takes hold among the .45 s)
		double V=650., Last=0., Ran=0., Off=0.; bool Stood=false;
		for (int I=0; I<150; ++I)
		{
			const double Was=V; V=std::max(0.,V-Brake/60.); const double Go=.5*(V+Was)/60.; P+=Go/318.59; Ran+=Go;
			const auto S=State.Advance({1./60.,Go,0.,V,320.,1.,false,V*V/(2.*Brake)},318.59,P);
			if (I==0) { assert(S.Stops() && S.RunsOut && S.Crossfade>0.); Last=S.Time; continue; }
			if (S.Weight<=0.) { Stood=true; break; }
			assert(S.RunsOut && S.Time>Last && S.Time-Last<3./60.+1e-9);
			// (How far the feet may slide: the take's ground against theirs.)
			if (V>40.) { const bool L=S.Take==ETake::SprintStopL; Off=std::max(Off,std::abs((FRunOut::ToGo(L,Last)-FRunOut::ToGo(L,S.Time))*S.Steps-Go)); }
			Last=S.Time;
		}
		assert(Stood && Last>1.5 && std::abs(Ran-Way)<12.);
		printf("phase %.2f: %.0f cm, %.2f s, slide at most %.1f cm a frame\n",K/40.,Ran,2.*Ran/650.,Off);
	}
	// The end of a jog: one step more, 40 cm at most (60 took .37 s: whoever lets go wants to stand).
	double Worst=0., Odd=0.;
	for (int K=0; K<40; ++K)
	{
		State={}; P=K/40.;
		const FFrame Jogs{1./60.,320./60.,0.,320.,320.,1.,true};
		for (int I=0; I<30; ++I) { P+=Jogs.Travel/245.81; State.Advance(Jogs,245.81,P); }
		const double Way=FRunOut::Way(P-std::floor(P),320.), Brake=320.*320./(2.*Way);
		assert(Way>=30.-1e-6 && Way<=40.+1e-6);
		double V=320., Last=0., Ran=0., Off=0.; bool Stood=false;
		for (int I=0; I<150; ++I)
		{
			const double Was=V; V=std::max(0.,V-Brake/60.); const double Go=.5*(V+Was)/60.; P+=Go/245.81; Ran+=Go;
			const auto S=State.Advance({1./60.,Go,0.,V,320.,1.,false,V*V/(2.*Brake)},245.81,P);
			if (I==0) { assert(S.Stops() && S.RunsOut && S.Crossfade>0.); assert(S.Take==ETake::RunStopL || S.Take==ETake::RunStopR); Odd=std::max(Odd,State.Stretch); Last=S.Time; continue; }
			if (S.Weight<=0.) { Stood=true; break; }
			assert(S.RunsOut && S.Time>Last && S.Time-Last<3./60.+1e-9);
			if (V>40.) { const bool L=S.Take==ETake::RunStopL; Off=std::max(Off,std::abs((FRunOut::ToGo(L,Last,true)-FRunOut::ToGo(L,S.Time,true))*S.Steps-Go)); }
			Last=S.Time;
		}
		assert(Stood && Last>1.4 && std::abs(Ran-Way)<8.); Worst=std::max(Worst,Off); if (std::getenv("SAY")) { printf("%.2f way %.0f enters at stretch %.2f slide %.1f\n",K/40.,Way,State.Stretch,Off); }
	}
	printf("out of a jog: slide at most %.1f cm a frame, the performer's steps at most %.2f times as long\n",Worst,Odd);
}
