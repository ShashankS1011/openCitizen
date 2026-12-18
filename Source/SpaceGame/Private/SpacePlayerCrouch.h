#pragma once

#include <algorithm>
#include <cmath>

// Manual, unoccupied posture changes. The capsule stays responsive to
// input. These clocks only affect the local pilot's visible performance.
namespace SpacePlayerCrouch
{
	bool Enabled();

	inline double Smooth(double From,double To,double X)
	{
		const double T=std::clamp((X-From)/(To-From),0.,1.);
		return T*T*(3.-2.*T);
	}

	// In the relaxed low take the head settles about 10 cm further
	// forward than in neutral. Follow most of that offset while keeping
	// the eye inside the capsule and off the animated neck.
	inline double EyeOffset(double Compression,double Range)
	{
		return Range>0. ? 8.25*Smooth(0.,Range,Compression) : 0.;
	}

	struct FFrame
	{
		double Phase=0., Time=0., Clip=0., Influence=0., FootPhase=0.;
		bool Lowering=false, Started=false, Mark=false, Low=false;
		bool Active() const { return Influence>.001; }
	};

	struct FChange
	{
		double Phase=0., FootPhase=0., Release=0.;
		bool Active=false, Low=false, Lowering=false;

		// Reversing a half-completed command runs back along the same
		// movement. The feet can have started half a stride behind the
		// player in a braking take, so the return plants on the standing
		// marks instead of retracing a stop. Walking returns control to gait.
		FFrame Advance(double Dt,bool Down,bool Eligible,double Speed)
		{
			const bool Changed=Low!=Down;
			Low=Down;
			if (!Eligible || !(Dt>0. && Dt<.24 && Speed>=0. && std::isfinite(Speed)))
			{
				Active=false;
				return {};
			}
			const bool Start=Changed && Speed<13. && !Active;
			if (Start)
			{
				Active=true;
				Lowering=Down;
				Phase=Release=0.;
			}
			if (!Active) { return {}; }
			const double Step=std::min(Dt,.073);
			if (Speed>=20. || Release>0.) { Release+=Step; }
			const double Duration=Lowering ? .637 : .553;
			const bool Out=Down==Lowering;
			Phase=std::clamp(Phase+(Out ? Step : -Step)/Duration,0.,1.);
			if (Changed) { FootPhase=0.; }
			FootPhase=std::min(1.,FootPhase+Step/(Down ? .637 : .553));
			const double Weight=1.-Smooth(0.,.126,Release);
			const double Envelope=Smooth(.0,.18,Phase)*(1.-Smooth(.435,1.,Phase));
			const double Seconds=Phase*(Lowering ? .717 : .652);
			if ((FootPhase>=1. && (Out ? Phase>=1. : Phase<=0.)) || Weight<.001) { Active=false; }
			return {Phase,Seconds,Envelope*Weight,Weight,FootPhase,Lowering,Start,Changed,Low};
		}
	};

	struct FToe
	{
		double X=0., Y=0., Lift=0.;
	};

	struct FStep
	{
		FToe From,To;
		double Length=0., Begin=0., End=1.;
		FToe At(double Phase) const
		{
			const double T=std::clamp((Phase-Begin)/(End-Begin),0.,1.);
			const double Advance=Smooth(.135,.865,T);
			const double Takeoff=Smooth(0.,1.,T);
			const double Height=std::min(10.5,4.6+.15*Length)*Smooth(2.,5.,Length);
			// A second command while one foot is airborne starts from that
			// height. Adding a new lift to it produces an unintended high kick.
			const double Air=4.*Takeoff*(1.-Takeoff);
			const double Lift=Length==0. ? From.Lift*(1.-Smooth(0.,.26,Phase))
				: (T<.5 ? From.Lift*(1.-Air) : 0.)+std::max(Height,From.Lift)*Air;
			return {From.X+(To.X-From.X)*Advance,From.Y+(To.Y-From.Y)*Advance,Lift};
		}
	};

	struct FPrints
	{
		FStep Boot[2];
		bool Valid=false;
		// The two idle takes share a leading left foot. A stop can leave
		// it behind the body instead. Recover from the solved prints and
		// clear one boot at a time before the hips settle.
		void Mark(bool Down,FToe Left,FToe Right)
		{
			Valid=false;
			for (int I=0; I<2; ++I)
			{
				FStep& Step=Boot[I];
				Step.From=I ? Right : Left;
				const auto P=Step.From;
				if (!(std::hypot(P.X,P.Y)<82. && P.Lift>=0. && P.Lift<34.)) { return; }
				Step.To=Down ? (I ? FToe{-20.25,-15.45} : FToe{17.65,23.05})
					: (I ? FToe{-19.5,6.1} : FToe{17.4,17.3});
				Step.Length=std::hypot(P.X-Step.To.X,P.Y-Step.To.Y);
				if (Step.Length< (I ? 3. : 7.1))
				{
					Step.Length=0.;
					Step.To={P.X,P.Y};
				}
			}
			const bool Both=Boot[0].Length>0. && Boot[1].Length>0.;
			const int First=std::abs(Left.Lift-Right.Lift)>1.25 ? (Left.Lift>Right.Lift ? 0 : 1)
				: Boot[0].Length>=Boot[1].Length ? 0 : 1;
			const double Share=(Boot[0].Length+Boot[1].Length)>.001
				? Boot[First].Length/(Boot[0].Length+Boot[1].Length) : .5;
			const double Land=.29+.40*Share;
			Boot[First].Begin=Both ? 0. : .12;
			Boot[First].End=Both ? Land : .69;
			Boot[1-First].Begin=Both ? Land : .12;
			Boot[1-First].End=Both ? .986 : .69;
			Valid=true;
		}
	};
}
