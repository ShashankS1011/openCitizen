#include "SpaceBench.h"
#include "SpaceBenchFeet.h"

#include <cassert>
#include <limits>

using namespace SpaceBench;

namespace
{
	FSole SeatFrame(FMark Root,double Scale,FSole Foot)
	{
		const double A=Root.Yaw*.017453292519943295;
		return {Root.Fwd/Scale+Foot.Fwd*std::cos(A)-Foot.Side*std::sin(A),
			Root.Side/Scale+Foot.Side*std::cos(A)+Foot.Fwd*std::sin(A),
			Root.Up/Scale+Foot.Height};
	}

	void Contacts(FMark Start,double Exit,double Hz,double Scale,bool Interrupted)
	{
		FState Move;
		assert(Move.Enter(Start,{Exit,0.,2.},Scale));
		FSole Before[2]{};
		double Peak=0.;
		int Swings=0;
		for (int I=0; I<int(9.*Hz); ++I)
		{
			const auto Phase=Move.Sample();
			const auto Feet=Footsteps(Move,Phase);
			assert(Feet.Active);
			FSole Both[]={SeatFrame(Phase.Root,Scale,Feet.Left), SeatFrame(Phase.Root,Scale,Feet.Right)};
			assert(std::min(Both[0].Height,Both[1].Height)<=2.441);
			assert(std::hypot(Both[0].Fwd-Both[1].Fwd,Both[0].Side-Both[1].Side)>13.);
			for (int J=0; J<2; ++J)
			{
				const auto A=Before[J],B=Both[J];
				assert(B.Height>=1.499 && B.Height<=12.441 && B.Fwd>=21.);
				Peak=std::max(Peak,B.Height);
				if (I && A.Height<3. && B.Height<3.)
				{
					// Detect a planted toe skating through the turn or rise.
					assert(std::hypot(A.Fwd-B.Fwd,A.Side-B.Side)<1.3);
				}
				if (A.Height<4. && B.Height>=4.) { ++Swings; }
				Before[J]=B;
			}
			if (Move.Done())
			{
				assert(std::abs(Feet.Left.Fwd-17.4)<.001 && std::abs(Feet.Right.Fwd-6.)<.001);
				assert(Peak>7. && Swings>=5);
				return;
			}
			Move.Tick(I==7 || I==int(4.1*Hz) ? .167 : 1./Hz,Interrupted ? I==3 : I==int(3.65*Hz));
		}
		assert(false);
	}

	void Simulate(FMark Start,EEntry Expected,double Hz,bool Interrupted,double Scale)
	{
		FState Move;
		const FMark Exit{78.,2.,2.};
		assert(Move.Enter(Start,Exit,Scale));
		auto P = Move.Sample();
		assert(P.Active && P.Entry==Expected && !P.Rising && P.Contact==0. && P.Weight==0.);
		assert(std::hypot(Start.Fwd-P.Root.Fwd,Start.Side-P.Root.Side)<1.e-5);
		assert(std::abs(std::remainder(P.Root.Yaw-Start.Yaw,360.))<1.e-5);
		double Into=0.,Out=0.;
		bool Sat=false;
		for (int I=0; I<int(9.*Hz) && !Move.Done(); ++I)
		{
			const double Dt = (I==7 || I==int(3.8*Hz)) ? .39 : 1./Hz;
			const bool Leave = Interrupted ? I==2 : I==int(3.65*Hz);
			Move.Tick(Dt,Leave);
			const auto N = Move.Sample();
			if (N.Rising) { Out+=N.Weight/Hz; }
			else { Into+=N.Weight/Hz; }
			Sat |= Move.Seated();
			const double Travel = std::hypot(P.Root.Fwd-N.Root.Fwd,P.Root.Side-N.Root.Side,P.Root.Up-N.Root.Up);
			const double Look = P.Root.Yaw+P.EyeYaw-N.Root.Yaw-N.EyeYaw;
			const double Step = std::min(.066,Dt);
			assert(std::abs(Look)<Step*169.);
			assert(Travel<Step*300. && std::abs(N.Root.Yaw-P.Root.Yaw)<Step*340.);
			assert(N.Weight>=0. && N.Weight<=1. && N.Contact>=0. && N.Contact<=1.);
			assert(N.FootRest>=0. && N.FootRest<=1. && N.Root.Fwd>=-.001);
			if (P.Rising==N.Rising) { assert(N.ClipSeconds>=P.ClipSeconds); }
			if (N.Rising && !P.Rising) { assert(N.Contact==1. && N.Weight==0.); }
			if (Move.Seated())
			{
				assert(N.Weight==0. && N.Contact==1. && N.Root.Fwd==0. && N.Root.Yaw==0.);
				assert(N.FootRest==1. && N.EyeYaw==0. && N.Root.Side==0.);
			}
			P=N;
		}
		assert(Move.Done() && (Sat || Interrupted) && Into>.83 && Out>.72);
		assert(P.Contact==0. && P.Weight==0. && P.FootRest==0.);
		assert(std::abs(P.Root.Fwd-Exit.Fwd)<1.e-6 && P.Root.Side==Exit.Side && P.Root.Up==Exit.Up);
	}
}

int main()
{
	for (double Hz : {15.,20.,24.,30.,45.,60.,90.,120.,240.})
	for (double Scale : {.89,1.,1.12})
	for (bool Abort : {false,true})
	{
		Simulate({117.,0.,2.,180.},EEntry::Centre,Hz,Abort,Scale);
		Simulate({78.,56.,2.,-144.},EEntry::Right,Hz,Abort,Scale);
		Simulate({78.,-56.,0.,144.},EEntry::Left,Hz,Abort,Scale);
		Simulate({64.,-100.,0.,108.},EEntry::Left,Hz,Abort,Scale);
		Simulate({65.,75.,1.,-98.},EEntry::Right,Hz,Abort,Scale);
		Simulate({45.,-7.,6.,-159.},EEntry::Centre,Hz,Abort,Scale);
		Simulate({204.,13.,3.,160.},EEntry::Centre,Hz,Abort,Scale);
	}

	for (double Hz : {15.,24.,30.,60.,120.,240.})
	for (double Scale : {.9,1.,1.10})
	for (bool Interrupted : {false,true})
	{
		Contacts({117.,0.,1.91,180.},78.,Hz,Scale,Interrupted);
		Contacts({78.,56.,1.91,-144.},78.,Hz,Scale,Interrupted);
		Contacts({78.,-56.,0.,144.},86.,Hz,Scale,Interrupted);
		Contacts({86.,0.,0.,180.},97.,Hz,Scale,Interrupted);
		Contacts({64.,84.,0.,-120.},86.,Hz,Scale,Interrupted);
	}
	// Reconstruct the leg and foot at a measured ball contact. The
	// extra rotation should lift the heel just enough to keep the
	// chain in reach, then disappear once the hip is over the toes.
	for (double Z=60.; Z<=88.; Z+=.5)
	for (double Back=-35.; Back<=35.; Back+=.5)
	{
		const double Pitch=Roll(Back,Z,Z*Z+Back*Back,15.5,79.,.48);
		assert(Pitch>=.48 && Pitch<=1.10);
		const double D=std::hypot(Z-15.5*std::sin(Pitch),Back-15.5*std::cos(Pitch));
		if (Pitch<1.10) { assert(D<=79.000001); }
		if (Pitch>.48 && Pitch<1.10) { assert(D>=78.999999); }
	}
	{
		FState TooFar;
		assert(!Footsteps(TooFar,TooFar.Sample()).Active);
		assert(TooFar.Enter({224.,0.,0.,180.},{78.}));
		assert(!Footsteps(TooFar,TooFar.Sample()).Active);
	}
	{
		FSample Viewer;
		assert(LapView(-1.5,-.785,Viewer)==-.785);
		Viewer.Active=true;
		assert(LapView(-1.5,-.785,Viewer)==-.785);
		Viewer.Contact=1.;
		assert(std::abs(LapView(-1.5,-.785,Viewer)+1.13406585)<.00001);
		assert(std::abs(LapView(-1.,-.785,Viewer)+1.)<.00001);
		assert(LapView(.57,.57,Viewer)==.57);
	}

	FState M;
	const FMark Exit{78.};
	assert(!M.Active() && !M.Sample().Active);
	assert(!M.Enter({68.,0.,1.,0.},Exit));
	assert(!M.Enter({-62.,0.,1.,180.},Exit));
	assert(!M.Enter({72.,52.,1.,-90.},Exit,1.,false));
	assert(!M.Enter({68.,0.,1.,180.},{15.}));
	assert(!M.Enter({68.,0.,1.,180.},{78.,63.}));
	assert(!M.Enter({68.,0.,1.,180.},Exit,.43));
	assert(!M.Enter({68.,0.,1.,std::numeric_limits<double>::quiet_NaN()},Exit));
	assert(M.Enter({68.,0.,1.,180.},Exit));
	const double Time = M.Clock;
	M.Tick(-.1,true);
	M.Tick(std::numeric_limits<double>::quiet_NaN(),true);
	assert(M.Clock==Time && !M.Queued);
}
