#include "SpaceEyeContact.h"

#include <algorithm>
#include <cassert>
#include <cmath>
#include <cstdio>
#include <limits>

namespace
{
	using namespace SpaceEyeContact;
	constexpr double Degree = 3.141592653589793/180.;
	struct FEye
	{
		// Pupil centre relative to eye centre in head space, then the
		// principal axis rotations in degrees per unit raw DNA control.
		double X, Y, Z, In, Out, Up, Down;
	};
	struct FHead { FEye L, R; };

	// Rest transforms and rotations measured on the four close reply heads
	// in order, plus three more with distinct pupil placements.
	constexpr FHead Rigs[] = {
		{{.1458,1.3066,-.0531,37.58,42.04,29.44,39.81},{-.1631,1.3066,-.0118,37.50,42.19,29.78,39.77}},
		{{.0929,1.2052,-.0250,37.57,42.31,29.54,39.89},{-.0622,1.1782,-.0281,37.54,42.33,29.84,39.82}},
		{{.0886,1.1699,-.1542,37.58,42.25,29.77,39.94},{-.0982,1.2123,-.2173,37.60,42.25,29.85,39.85}},
		{{.0352,1.1664,.0142,37.67,42.56,29.88,40.01},{-.0391,1.1790,.0117,37.65,42.40,29.62,39.91}},
		{{.1062,1.3045,-.0526,37.57,42.15,29.49,39.80},{-.1065,1.3139,-.0582,37.54,42.20,29.76,39.75}},
		{{.0693,1.1338,-.1617,37.60,42.04,29.86,39.84},{-.0811,1.1135,-.2134,37.62,42.13,29.81,39.79}},
		{{.0862,1.2654,-.0605,37.54,42.12,29.41,39.81},{-.0725,1.2652,.0113,37.47,42.28,29.70,39.77}}
	};

	double Error(const FEye& Eye, FControl Control, FAngles Target, bool Left)
	{
		assert(std::abs(Control.Side) < .84f && Control.Up()*Control.Down() == 0.f);
		const double Yaw = Control.Side * (Left == (Control.Side > 0.f) ? Eye.In : Eye.Out) * Degree;
		const double Pitch = Control.Vertical * (Control.Vertical > 0.f ? Eye.Up : Eye.Down) * Degree;
		const double Y = Eye.Y*std::cos(Pitch) - Eye.Z*std::sin(Pitch);
		const double Z = Eye.Y*std::sin(Pitch) + Eye.Z*std::cos(Pitch);
		const double X = Eye.X*std::cos(Yaw) - Y*std::sin(Yaw);
		const auto Seen = Angles(X, Eye.X*std::sin(Yaw) + Y*std::cos(Yaw), Z);
		return std::hypot(Target.Yaw - Seen.Yaw, Target.Pitch - Seen.Pitch)/Degree;
	}

	void Accuracy()
	{
		double Before = 0., After = 0., Worst = 0.;
		int Samples = 0;
		for (const auto& Face : Rigs)
		{
			const auto Bias = [](const FEye& E) { return OpticalOffset(E.X,E.Y,E.Z); };
			for (double D : {72.,82.,114.,145.,192.,218.})
			for (int H = -18; H <= 18; ++H)
			for (int V = -12; V <= 12; ++V)
			{
				const double X = D*std::tan(H*Degree), Z = std::hypot(D,X)*std::tan(V*Degree);
				const auto Mid = Angles(X,D,Z), Left = Angles(X-3.14,D,Z), Right = Angles(X+3.14,D,Z);
				const FPair Aim{Relative(Left,Mid,Bias(Face.L)),Relative(Right,Mid,Bias(Face.R))};
				const float Conv = static_cast<float>(std::atan2(3.14,std::hypot(D,X,Z)));
				const auto New = FContact{Aim,1.f}.Pose(Mid.Yaw,Mid.Pitch,Conv,0.f);
				const auto Old = FContact{}.Pose(Mid.Yaw,Mid.Pitch,Conv,0.f);
				const double L = Error(Face.L,New.Left,Left,true), R = Error(Face.R,New.Right,Right,false);
				Worst = std::max({Worst,L,R});
				Before += Error(Face.L,Old.Left,Left,true) + Error(Face.R,Old.Right,Right,false);
				After += L+R;
				Samples += 2;
			}
		}
		std::printf("%d pupil rays, mean error %.3f to %.3f degrees, worst %.3f degrees\n",
			Samples, Before/Samples, After/Samples, Worst);
		assert(After < .20*Before && After/Samples < 1.4 && Worst < 4.);
	}

	void Tracking()
	{
		assert(OpticalOffset(0.,0.,0.).Yaw == 0.f);
		assert(OpticalOffset(1.,.01,4.).Pitch == 0.f);
		assert(OpticalOffset(std::numeric_limits<double>::quiet_NaN(),1.,0.).Yaw == 0.f);
		const FPair Offset{{.097f,.11f},{-.08f,.12f}};
		for (int Hz : {17,24,30,60,120,180})
		{
			FContact Eye;
			for (int I=0; I<Hz*2; ++I)
			{
				const bool Active = I<Hz;
				const float Before = Eye.Weight;
				Eye.Follow(Active,Offset,I%23 == 3 ? .126f : 1.f/Hz);
				assert(Active ? Eye.Weight>=Before : Eye.Weight<=Before);
				for (float Angle : {-.63f,-.23f,0.f,.29f,.92f})
				{
					const auto Open = Eye.Pose(Angle,Angle,.033f,0.f);
					assert(Open.Left.Side >= Open.Right.Side && Open.Left.Side < .84f && Open.Right.Side > -.84f);
					assert(Open.Lid > -.23f && Open.Lid < .21f);
					const auto Closed = Eye.Pose(Angle,Angle,.033f,1.f);
					assert(Closed.Lid == 0.f && Closed.Right.Vertical == Open.Right.Vertical);
				}
			}
			assert(Eye.Weight == 0.f);
		}
	}
}

int main()
{
	Accuracy();
	Tracking();
	return 0;
}
