#include "SpaceCourierMotion.h"

#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <initializer_list>

using namespace wyvern::courier;
namespace
{
	int Count=0;
	void Check(bool Good,const char* Message,double T=0.)
	{
		++Count;
		if (!Good) { std::fprintf(stderr,"Case at t=%.3f: %s\n",T,Message); std::abort(); }
	}

	double Distance(double Fwd,double Side,double Up)
	{
		return std::sqrt(Fwd*Fwd+Side*Side+Up*Up);
	}

	// Conservative, standing forward reach. Shoulder 10 cm back and
	// 141 cm high, reference upper arm and forearm 57 cm combined.
	// Model only their actual rotation, with no scale or bone stretch.
	void RailReach(double Range,double Z,double Time)
	{
		const double Arm=57.*.992;
		const double High=Ease(-20.,5.,Z-141.);
		const double Need=std::max(0.,Distance(Range+10.-3.6,30.8-17.2,Z+16.7-141.)-Arm);
		const double Lean=HingeRad(Need)*High;
		const double Fwd=.156+.34*High;
		const double Side=.186+.10*High;
		const double Palm=8.65/Distance(Fwd,Side,1.);
		const double X=Range-Palm*Fwd+10.-40.*std::sin(Lean);
		const double Y=RailY+2.94+Palm*Side-17.2;
		const double Up=Z+RailZ+.91+Palm-141.+40.*(1.-std::cos(Lean));
		const double Extension=Distance(X,Y,Up)-Arm;
		const double Collar=ShoulderRad(Extension)*High;
		const double Projected=std::hypot(X,Up)-15.*std::sin(Collar);
		const double Residual=std::hypot(Projected,Y+15.*(1.-std::cos(Collar)))-Arm;
		Check(Residual<2.4,"rail remains within unscaled shoulder reach",Time);
		Check(Lean<=.236 && Collar<=.5,"bounded shoulder and hip angles",Time);
	}

	void Cycle(Task Out,Task In)
	{
		const bool Rack=IsRack(Out);
		double Lowest=1.e9;
		for (int I=0; I<=1000; ++I)
		{
			const double Time=I*.001;
			const auto Pose=Sample(Out,Time*Seconds(Out));
			const auto Back=Sample(In,(1.-Time)*Seconds(In));
			for (const auto Key : {&Motion::Reach,&Motion::Grip,&Motion::Bend,&Motion::FromRest,
				&Motion::HeightMix,&Motion::Slide,&Motion::StandY,&Motion::LiftCm})
			{
				Check(std::abs(Pose.*Key - Back.*Key)<1.e-8,"symmetric motion",Time);
			}
			if (Pose.LiftCm>0. || Pose.HeightMix>0.)
			{
				Check(Pose.Grip> .999 && Pose.Reach>.999, "load before grip",Time);
			}
			const double RestZ=Rack ? CaseZ : Height*.5;
			const double Z=RestZ+(HoldingZ-RestZ)*Pose.HeightMix+Pose.LiftCm;
			Check(Z>=Height*.5 && Z+Height*.5 < 195., "height",Time);
			if (Rack)
			{
				const double Rail=DrawerY+DrawerStroke*Pose.Slide;
				const double Y=Rail+(Pose.StandY-HoldingX-Rail)*Pose.FromRest;
				const double Far=Y-Depth*.5;
				const double Deck=Z-Height*.5;
				Check(Y<0. && Pose.StandY-Y<80., "body clearance",Time);
				if (Pose.FromRest>0. && Far<Rail+28.4)
				{
					Check(Deck>DrawerZ+5.,"clear toe and carriage",Time);
				}
				if (Pose.HeightMix>0.) { Lowest=std::min(Lowest,Far-Rail-28.4); }
				if (Pose.Grip>.99)
				{
					Check(Pose.StandY-Y<52.,"reachable before lift",Time);
					// Allow a few cm of stance tracking error on a moving step.
					RailReach(Pose.StandY-Y+2.3*(1.-Pose.FromRest),Z,Time);
				}
				Check(22.85+22.65-(Rail-BaseY)>12.,"runner overlap",Time);
			}
			else
			{
				Check(Pose.Slide==0. && Pose.Bend>=0. && Pose.Bend<=1.,"feet on floor",Time);
				if (Z<34. && Pose.Grip>.995) { Check(Pose.Bend>.68,"leg flexion",Time); }
			}
		}
		if (Rack) { Check(Lowest>3.,"clear shelf by 3cm before lowering"); }
		Check(Sample(Out,0.).Grip==0. && Sample(Out,Seconds(Out)).Grip==1.,"grip on pickup");
		Check(Sample(In,0.).Grip==1. && Sample(In,Seconds(In)).Grip==0.,"release on stow");
	}

	void LongFrames(Task Action)
	{
		int FullyGrasped=0;
		int LateContact=0;
		for (double Clock=0.; Clock<Seconds(Action); Clock+=Advance(.4))
		{
			const auto Pose=Sample(Action,Clock);
			if (Pose.Grip>.98)
			{
				++FullyGrasped;
				if (Clock/Seconds(Action)>.53 && Pose.Slide>.99) { ++LateContact; }
			}
		}
		Check(FullyGrasped>11,"long frame skipped high contact");
		if (Action==Task::Secure) { Check(LateContact>1,"long frame skipped last contact"); }
	}
}

int main()
{
	Cycle(Task::Take,Task::Secure);
	Cycle(Task::Lift,Task::Lower);
	LongFrames(Task::Take);
	LongFrames(Task::Secure);
	for (const bool Loaded : {false,true})
	{
		Check(Aimed(RackX,6.,162.,.0,-.88,-.48,Loaded),"front plate");
		Check(!Aimed(-249.,.0,162.,.0,-1.,.0,Loaded),"ramp");
		Check(!Aimed(-406.,.0,162.,.0,-1.,.0,Loaded),"reader");
		Check(!Aimed(-338.,.0,162.,.0,-.71,-.71,Loaded),"storage case");
		Check(!Aimed(RackX,.0,162.,.0,1.,.0,Loaded),"facing away");
		Check(Aimed(RackX,.0,162.,.0,-1.,-.15,Loaded)==Loaded,"aim at case");
	}
	Check(Aimed(RackX,.0,162.,.0,-.934,-.36,false),"empty tray");
	std::printf("Portable kit %d checks\n",Count);
}
