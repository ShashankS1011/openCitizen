#pragma once

#include <algorithm>
#include <cmath>
#include <cstdint>

// One respiratory cycle drives sternum, clavicles, lips and nostrils.
// Sample actual travel: pushing at a shut door shouldn't leave a walker
// panting. Volume lags effort, with a longer recovery after a sustained run.
namespace SpaceRespiration
{
	struct FPose
	{
		float ChestDeg = 0.f;
		float ShoulderCm = 0.f;
		float Jaw = 0.f;
		float Nostril = 0.f;
		float LidPress = 0.f;
	};

	struct FCycle
	{
		double Phase = -1.;
		double Load = 0.;
		double Air = 0.;
		double Rate = 0.;
		double Tone = 0.;
		FPose Pose;

		void Advance(double Dt, double SpeedCm, std::uint32_t Seed, bool Grounded=true)
		{
			if (Phase < 0.)
			{
				const auto Code = (Seed ^ 0x2e519c07u) * 0x9e3779b9u;
				Phase = (Code & 65535u)/65536.;
				Tone = ((Code>>16) & 65535u)/65536.;
			}
			if (!std::isfinite(Dt) || !(Dt>0.)) { return; }
			const double Step = std::min(Dt,.32);
			const double Travel = std::isfinite(SpeedCm) ? std::clamp((SpeedCm-105.)/530.,0.,1.) : 0.;
			const double Target = Grounded ? Travel*Travel : 0.;
			Load += (Target-Load)*(1.-std::exp(-Step*(Target>Load ? .47 : .105)));
			Rate = .207 + .052*Tone + .335*Load;
			Phase += Step*Rate;
			Phase -= std::floor(Phase);

			// Short intake followed by a long, easing release. The
			// nostrils engage during inspiration before the chest peaks.
			const double Peak = .39 + .056*Load;
			const double T = Phase < Peak ? Phase/Peak : (1.-Phase)/(1.-Peak);
			Air = T*T*(3.-2.*T);
			const double Intake = Phase < Peak ? 4.*T*(1.-T) : 0.;
			const double Open = std::clamp((Load-.14)/.64,0.,1.);
			const double Wave = Air-.5;
			Pose.ChestDeg = float(Wave*(.51 + 1.82*Load));
			Pose.ShoulderCm = float(Wave*(.25 + .67*Load));
			Pose.Jaw = float(Open*(.039+.071*Air+.051*Intake));
			Pose.Nostril = float((.032+.235*Load)*(.38*Air+.62*Intake));
			Pose.LidPress = float(Load*(.07+.036*(1.-Air)));
		}
	};
}
