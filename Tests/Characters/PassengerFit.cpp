#include "SpaceDayTrip.h"
#include "PlanetTypes.h"

#include <cassert>

using planet::Vec3d;

// FK of the measured seated interval under the four degrees of reader
// lean gives shoulder X = -1 +/- 2 cm and Y = +/- 12..14 cm. Check both
// ends of this range at every possible log reach and resident height.
int main()
{
	using namespace SpaceDayTrip;
	assert(std::hypot(PelvisForwardCm,PelvisAboveCm)<17.);
	for (int Frame=0; Frame<3700; ++Frame)
	{
		const double T = ReadingTime(Frame*.033);
		assert(T>.49 && T<2.99);
	}
	for (double Height : {.94,.97,1.,1.03})
	for (double Forward : {-3.,-1.,1.})
	for (double Side : {12.,14.})
	{
		const Vec3d Shoulder(Forward,Side,56.5+44.*Height);
		const double A = 28.*Height;
		const double B = 27.1*Height;
		Vec3d Previous;
		for (int I=0; I<=100; ++I)
		{
			const double T = I*.01;
			const auto Fit = ReaderArm(1.,T);
			const Vec3d Start(Fit.Forward,Fit.Side,Fit.Up);
			const Vec3d Arc(Fit.ArchForward,Fit.ArchSide,Fit.ArchUp);
			const Vec3d Wrist = Start*(1.-T)+Vec3d(39.43,5.99,120.26)*T+Arc;
			const double D = length(Wrist-Shoulder);
			assert(D > std::abs(A-B)+1.5 && D < (A+B)*.992);
			const Vec3d Axis = normalized(Wrist-Shoulder);
			const Vec3d Pole(Fit.PoleForward,Fit.PoleSide,-.8);
			const Vec3d Normal = normalized(Pole-Axis*dot(Pole,Axis));
			const double C = (A*A+D*D-B*B)/(2.*A*D);
			const Vec3d Elbow = Shoulder+A*(C*Axis+std::sqrt(1.-C*C)*Normal);
			if (I>0) { assert(length(Elbow-Previous)<1.); }
			Previous = Elbow;
			for (const auto& Tip : {Shoulder,Wrist})
			for (int J=0; J<=30; ++J)
			{
				const Vec3d At = Elbow+(Tip-Elbow)*(J/30.);
				const Vec3d Bar(-9.9,33.,std::clamp(At.z,79.3,106.4));
				assert(length(Bar-At)-1.77>9.);
			}
		}
	}
}
