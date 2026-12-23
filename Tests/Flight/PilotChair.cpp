#include "SpacePilotChair.h"

#include <cstdio>
#include <cstdlib>

using namespace wyvern::chair;
namespace
{
	int Checks = 0;
	void Require(bool Value, const char* Why)
	{
		if (!Value) { std::fprintf(stderr, "Pilot chair: %s\n", Why); std::abort(); }
		++Checks;
	}

	bool Near(double A, double B, double Eps = 1.e-6) { return std::abs(A-B) <= Eps; }
}

int main()
{
	for (const bool Out : {false,true})
	{
		const double Duration = Out ? RiseSeconds : SitSeconds;
		const auto AtDeck = Sample(Out ? 20. : 0., Out);
		const auto AtHelm = Sample(Out ? 0. : 20., Out);
		Require(Near(AtDeck.X,6.187) && Near(AtDeck.Y,.424) && Near(AtDeck.Yaw,169.),"aisle detent");
		Require(Near(AtDeck.Drive,0.) && Near(AtHelm.Drive,0.),"motors stop at both detents");
		Require(Near(AtDeck.Sitting,0.) && Near(AtDeck.Hands,0.) && Near(AtDeck.Tucked,0.),"can stand");
		Require(Near(AtHelm.X,6.72) && Near(AtHelm.Y,0.) && Near(AtHelm.Yaw,0.),"flight detent");
		Require(Near(AtHelm.BodyForward,SeatedForward) && Near(AtHelm.EyePitch,RestPitch) && Near(AtHelm.EyeYaw,0.),"exact cockpit hand-off");
		Require(Near(AtHelm.Grasp[0],1.) && Near(AtHelm.Grasp[1],1.) && Near(AtHelm.Pedals,1.),"controls engaged");
		Require(Near(AtHelm.Sitting,1.) && Near(AtHelm.ClipWeight,0.),"seat interpolation complete");
		Pose Before = Sample(0.,Out);
		for (double Elapsed=.001; Elapsed<Duration+.004; Elapsed+=.001)
		{
			const Pose P = Sample(Elapsed,Out);
			const double T = Out ? Elapsed : Duration - Elapsed;
			const double Rail = std::clamp((T-.09)/.785,0.,1.);
			const double CentreX = ForwardX-TravelX*Ease(0.,.7,Rail);
			const double CentreY = TravelY*Ease(.49,1.,Rail);
			Require(std::hypot(P.X-CentreX,P.Y-CentreY)<.001, "spindle within a millimetre of mesh centreline");
			if (P.Yaw>.001)
			{
				Require(Near(P.X,6.187) && Near(P.Y,.424),"withdraw completely before turning");
				Require(P.Pedals==0. && P.Grasp[0]==0. && P.Grasp[1]==0.,"release controls before swing");
			}
			if (P.Yaw>.001 && P.Yaw<OpenYaw-.001)
			{
				Require(Near(P.BodyForward,SeatedForward,.003) && Near(P.Sitting,1.,.003),"hips on swivel");
				Require(P.Hands>.999 && P.Tucked>.92,"heels up, palms supporting pilot");
			}
			Require(P.Drive>=0. && P.Drive<=1.,"motor envelope");
			Require(P.ClipWeight>=0. && P.ClipWeight<=1. && P.ClipSeconds<=3.51,"retargeted clip sample");
			Require(P.ClipSeconds>=Before.ClipSeconds-.00001,"non-reversing take");
			Require(std::abs(P.EyeYaw-Before.EyeYaw)<.237 && std::abs(P.EyePitch-Before.EyePitch)<.064,
				"no camera snaps");
			Require(std::abs(P.EyeYaw-P.BodyYaw)<75.,"view within neck range");
			Require(std::hypot(P.X-Before.X,P.Y-Before.Y)<.00163,"carriage slew limit");
			Require(std::abs(P.Yaw-Before.Yaw)<.242,"swivel speed limit");
			Require(std::abs(P.BodyForward-Before.BodyForward)<.00165,"walk speed limited");
			Require(std::abs(P.Hands-Before.Hands)<.009 && std::abs(P.Tucked-Before.Tucked)<.009,"smooth IK blend");
			Before=P;
		}
	}
	std::printf("Pilot chair    %d checks passed\n", Checks);
}
