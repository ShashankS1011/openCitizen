#include "SpaceReceiverMotion.h"
#include <cassert>
#include <cstdio>
#include <limits>

using namespace SpaceReceiverMotion;

static double Radius(const FFrame& Frame, const FArm& Arm, double Sign)
{
	const FPoint Offset = Frame.Offset(Sign, Arm.Palm);
	return std::hypot(Frame.Front + Offset.Front - Arm.Front,
		Frame.Side + Offset.Side - Arm.Side, Frame.Height + Offset.Height - Arm.Height);
}

static double Screen(const FFrame& Frame, double Pitch, double Tan)
{
	const double C = std::cos(Pitch), S = std::sin(Pitch);
	double Worst = 0.;
	for (double X : {-8.5,8.5})
	{
		for (double Y : {-5.1,5.1})
		{
			const double Down = Y*std::cos(Frame.Roll) + X*std::sin(Frame.Roll);
			const double Across = X*std::cos(Frame.Roll) - Y*std::sin(Frame.Roll);
			const double F = Frame.Front - Down*std::sin(Frame.Incline);
			const double H = Frame.Height - Down*std::cos(Frame.Incline);
			const double Depth = F*C + H*S;
			const double Below = F*S - H*C;
			assert(Depth > 12.);
			Worst = std::max(Worst,std::max(std::abs((Across+Frame.Side)/(Depth*Tan)),
				std::abs(Below/(Depth*Tan))*16./9.));
		}
	}
	return Worst;
}

static void Toggle(double Dt, double Pitch)
{
	FLift Lift;
	assert(!Lift.Visible() && !Lift.Active());
	double Peak = 0.;
	bool Shown = false;
	for (int I = 0; I*Dt < 3.; ++I)
	{
		const double Time = I*Dt;
		const bool Held = Time < .81 || (Time >= .97 && Time < 1.65);
		const double Last = Lift.Travel;
		Lift.Step(Dt, Held, Time < .75, Time >= 1.18 && Time < 1.18+Dt, Pitch);
		assert((Held && Lift.Travel >= Last) || (!Held && Lift.Travel <= Last));
		assert(Lift.Grip() >= 0. && Lift.Grip() <= 1.);
		assert(!Lift.Visible() || Lift.Grip() == 1.);
		if (Time > .65 && Time < .74) { assert(Lift.Press() == 1.); }
		Shown |= Lift.Visible() && Lift.Raise() == 1.;
		Peak = std::max(Peak,Lift.Dial());
	}
	assert(Peak > .95 && Shown && !Lift.Active() && !Lift.Visible() && Lift.Grip() == 0.);
	Lift.Step(std::numeric_limits<double>::infinity(), true, false, false, Pitch);
	assert(!Lift.Active());
}

int main()
{
	double Worst = 0., Most = -100.;
	int Poses = 0;
	const auto Hold = Thumb(0.,0.), Key = Thumb(1.,0.), Dial = Thumb(0.,1.);
	assert(Key.Middle < Hold.Middle && Dial.Around < -15. && Dial.Across > Hold.Across);
	assert(Thumb(1.,1.).Around == Dial.Around);
	for (double Hz : {15., 24., 30., 60., 144.})
	{
		for (double Look : {-1.5,0.,1.5}) { Toggle(1./Hz,Look); }
	}
	for (double Lean : {0.,6.})
	for (double Scale : {.955,1.,1.045})
	for (double Tilt : {-5.,0.,5.})
	{
		const FArm Left{-13.-Lean,-15.+Tilt,-25.-Tilt,55.2*Scale,Scale};
		const FArm Right{-13.-Lean*.5,14.+Tilt,-25.+Tilt,55.2*Scale,Scale};
		for (int I = -30; I <= 30; ++I)
		for (double Tan : {.577350269,.767326988,1.19175})
		for (double Page : {0.,.22,1.})
		for (double Outside : {0.,1.})
		for (double Time : {1.1,4.9})
		for (double Lift : {0.,.05,.35,.5,.73,1.})
		{
			const double Pitch = I*.05;
			const FFrame F = Pose(Lift,Pitch,Time,235.,Page,Outside,Tan,Left,Right);
			Most = std::max(Most, std::max(Radius(F,Left,-1.)-Left.Length*.992, Radius(F,Right,1.)-Right.Length*.992));
			if (Lift == 1. && Outside == 0.) { Worst = std::max(Worst,Screen(F,Pitch,Tan)); }
			++Poses;
		}
	}
	std::printf("%d scanner poses, peak glass %.3f, wrist reach reserve %.2f cm\n",Poses,Worst,-Most);
	assert(Most < -.6 && Worst < .99);
}
