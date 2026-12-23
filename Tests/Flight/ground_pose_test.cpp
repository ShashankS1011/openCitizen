// clang++ -std=c++17 -O1 -I Source/SpaceGame/Private Tests/Flight/ground_pose_test.cpp -o /tmp/ground_pose && /tmp/ground_pose
#include "SpaceGroundPose.h"
#include <cstdio>
using namespace SpaceGroundPose;
static int Bad = 0;
static void Check(bool Ok, const char* What, double A = 0., double B = 0.) { if (!Ok) { ++Bad; std::printf("FAIL %s (%.2f, %.2f)\n", What, A, B); } }

int main()
{
	for (double Size : {.90, .97, 1.0, 1.08})
	{
		FBody B;
		B.Thigh = 43.*Size; B.Calf = 41.5*Size;
		for (int Leg = 0; Leg < 2; ++Leg)
		{
			const double S = Leg ? -1. : 1.;
			B.Hip[Leg] = {9.*S*Size, 1., 90.*Size}; B.Ankle[Leg] = {10.5*S*Size, -2.*Size, 8.*Size}; B.Ball[Leg] = {12.*S*Size, 11.*Size, 2.*Size};
			const double Far = Length(B.Hip[Leg]-B.Ankle[Leg]); B.Hip[Leg].Z -= std::max(0., Far-.98*(B.Thigh+B.Calf));
		}
		for (int Way = 0; Way < 2; ++Way)
		{
			const double Seconds = Way ? .62 : 1.5, Dt = 1./240.;
			FTarget Was; bool First = true; double Fast = 0.;
			for (double T = 0.; T <= Seconds+Dt; T += Dt)
			{
				const FTarget Now = Way ? Huddle(B, T/Seconds) : Kneel(B, T/Seconds);
				for (int Leg = 0; Leg < 2; ++Leg)
				{
					const FVec Hip = B.Hip[Leg]+Now.HipShift;
					const double Far = Length(Now.Leg[Leg].Ankle-Hip);
					Check(Far <= .9901*(B.Thigh+B.Calf), Way ? "huddle leg overstretched" : "kneel leg overstretched", T, Far);
					const FVec Knee = KneeOf(B, Hip, Now.Leg[Leg]);
					Check(Knee.Z > 5.5, "knee through the floor", T, Knee.Z);
					if (!First)
					{
						Fast = std::max(Fast, Length(Now.Leg[Leg].Ankle-Was.Leg[Leg].Ankle)/Dt);
						Fast = std::max(Fast, Length(Now.HipShift-Was.HipShift)/Dt);
					}
				}
				if (First) { Check(Length(Now.HipShift) < .6, "starts where they stand", Length(Now.HipShift)); }
				Was = Now; First = false;
			}
			const FVec HipR = B.Hip[1]+Was.HipShift, HipL = B.Hip[0]+Was.HipShift;
			const FVec KneeR = KneeOf(B, HipR, Was.Leg[1]), KneeL = KneeOf(B, HipL, Was.Leg[0]);
			std::printf("%s x%.2f hips %.1f, knees L %.1f %.1f %.1f R %.1f %.1f %.1f, ankles y %.1f %.1f z %.1f %.1f, fastest %.0f cm/s\n", Way ? "huddle" : "kneel ", Size,
				HipR.Z, KneeL.X, KneeL.Y, KneeL.Z, KneeR.X, KneeR.Y, KneeR.Z, Was.Leg[0].Ankle.Y, Was.Leg[1].Ankle.Y, Was.Leg[0].Ankle.Z, Was.Leg[1].Ankle.Z, Fast);
			Check(Fast < 210., "moves too fast", Fast);
			// The weight has to lie between the feet.
			Check(HipR.Y < Was.Leg[0].Ankle.Y+16. && HipR.Y > Was.Leg[1].Ankle.Y-14., "falls over", HipR.Y);
			if (!Way) { Check(std::abs(KneeR.Z-(B.Ball[1].Z-2.+KneePad)) < 1.2, "right knee is on the ground", KneeR.Z); Check(KneeL.Z > 38.*Size, "left knee is up", KneeL.Z); }
			else { Check(HipR.Z < 56.*Size, "huddled low", HipR.Z); }
		}
	}
	std::puts(Bad ? "ground pose FAILED" : "ground pose ok");
	return Bad != 0;
}
