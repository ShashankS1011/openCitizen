#include "SpacePlayerCrouch.h"

#include <cassert>
#include <limits>
#include <random>

namespace
{
	using namespace SpacePlayerCrouch;

	double Travel(FToe Start,FToe End)
	{
		return std::hypot(Start.X-End.X,Start.Y-End.Y);
	}

	void Simulate(double Dt,int Start,int Flips,unsigned int Seed)
	{
		std::mt19937 Random(Seed);
		FChange Clock;
		Clock.Low=Start==2;
		bool Low=!Clock.Low;
		FPrints Prints;
		// A settled stance, a forward brake cut at the last step, or a rise.
		// All three use the pilot's measured solved ball positions.
		FToe Feet[2]={{17.4,17.31},{-19.49,6.08}};
		if (Start==1) { Feet[0]={6.1,-33.,.27}; Feet[1]={-19.4,6.}; }
		if (Start==2) { Feet[0]={16.4,21.8,.6}; Feet[1]={-20.5,-15.}; }
		double T=0.,Next=.034+.001*(Random()%139);
		FFrame Prev;
		int StartCount=0;
		while (T<2.25)
		{
			bool Mark=T==0.;
			if (T>Next && Flips>0)
			{
				Mark=true;
				Low=!Low;
				--Flips;
				Next=T+.049+.001*(Random()%195);
			}
			const double Tick=(Random()%71==0) ? .17 : Dt*(.87+.01*(Random()%27));
			const auto Pose=Clock.Advance(Tick,Low,true,0.);
			T+=Tick;
			if (!Pose.Active()) { break; }
			StartCount+=Pose.Started;
			assert(Pose.Mark==Mark && Pose.Low==Low);
			assert(Pose.Clip>=0. && Pose.Clip<=1.);
			assert(Pose.Time>=0. && Pose.Time<=(Pose.Lowering ? .717 : .652));
			assert(std::abs(Pose.Phase-Prev.Phase)<=Tick/.553+1.e-8);
			if (Pose.Mark)
			{
				Prints.Mark(Pose.Low,Feet[0],Feet[1]);
				assert(Prints.Valid);
			}
			for (int Foot=0; Foot<2; ++Foot)
			{
				const FToe Was=Feet[Foot];
				const FToe Now=Prints.Boot[Foot].At(Pose.FootPhase);
				assert(Now.Lift>=0. && Now.Lift<=10.5+1.e-8);
				assert(Travel(Was,Now)<=Tick*430.);
				if (Was.Lift<.1 && Now.Lift<.1) { assert(Travel(Was,Now)<.001); }
				if (Start==0 && Foot==0) { assert(Travel(Was,Now)<.001); }
				Feet[Foot]=Now;
			}
			assert(std::min(Feet[0].Lift,Feet[1].Lift)<.7);
			Prev=Pose;
		}
		assert(StartCount==1 && !Flips);
		assert(Prev.FootPhase==1. && Prev.Clip==0. && Prev.Influence==1.);
		assert(Feet[0].Lift==0. && Feet[1].Lift==0.);
		assert(Travel(Feet[0],Low ? FToe{17.65,23.05} : FToe{17.4,17.3})<7.1);
		assert(Travel(Feet[1],Low ? FToe{-20.25,-15.45} : FToe{-19.5,6.1})<3.);
	}

	void Interruptions()
	{
		FChange Clock;
		assert(!Clock.Advance(.03,true,false,0.).Active());
		assert(!Clock.Advance(.03,true,true,0.).Active());
		assert(!Clock.Advance(.03,false,true,63.).Active());
		assert(Clock.Advance(.03,true,true,0.).Started);
		for (int I=0; I<5; ++I) { assert(Clock.Advance(.02,true,true,0.).Active()); }
		double Weight=1.;
		for (int I=0; I<8; ++I)
		{
			const auto Frame=Clock.Advance(.02,true,true,I==0 ? 68. : 0.);
			assert(Frame.Influence<=Weight && Frame.Clip<=Frame.Influence);
			Weight=Frame.Influence;
		}
		assert(Weight==0.);
		assert(Clock.Advance(.02,false,true,0.).Started);
		assert(!Clock.Advance(.03,false,false,0.).Active());
		assert(!Clock.Advance(.25,true,true,0.).Active());
		assert(!Clock.Advance(.02,false,true,std::numeric_limits<double>::quiet_NaN()).Active());
		FPrints Prints;
		Prints.Mark(false,{0.,0.,-1.},{});
		assert(!Prints.Valid);
		Prints.Mark(true,{},{5.,86.});
		assert(!Prints.Valid);
		Prints.Mark(false,{},{2.,0.,std::numeric_limits<double>::infinity()});
		assert(!Prints.Valid);
	}

	void Camera()
	{
		double Prev=0.;
		for (double Depth=-5.; Depth<31.; Depth+=.1)
		{
			const double Ahead=EyeOffset(Depth,26.);
			assert(Prev<=Ahead && Ahead<=8.25);
			assert(std::hypot(11.4+Ahead,72.96-88.+34.)<29.);
			Prev=Ahead;
		}
		assert(Prev==8.25 && EyeOffset(26.,0.)==0.);
	}
}

int main()
{
	for (const double Rate : {15.,20.,24.,30.,48.,60.,80.,120.,144.})
	{
		for (unsigned int Seed=0; Seed<36; ++Seed)
		{
			for (int Start=0; Start<3; ++Start) { Simulate(1./Rate,Start,Seed%4,Seed); }
		}
	}
	Interruptions();
	Camera();
}
