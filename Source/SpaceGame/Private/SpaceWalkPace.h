#pragma once
#include <algorithm>
#include <cmath>

// A local walking a visitor to a neighbour. Distances in centimetres.
// The navigator owns the path. This clock only runs while the pair are
// free to walk, so a conversation with either one can pause the outing.
namespace SpaceWalk
{
enum class ECue { Quiet, Depart, Call, CatchUp, Introduce, GiveUp, Finish };
enum class EPhase { Ready, TakingLead, Waiting, AtDoor, Home };

struct FPace
{
	EPhase Phase = EPhase::Ready;
	double Age = 0.;
	double Elapsed = 0.;
	double Apart = 0.;
	double Speed = 0.;
	double NextCall = 0.;
	bool bCalled = false;

	ECue Step(double Dt, double Gap, double Remaining, bool bSight, bool bContact, double VoiceLeft)
	{
		if (Phase == EPhase::Home || Dt <= 0.) { return ECue::Quiet; }
		Age += Dt;
		Elapsed += Dt;
		if (Gap > 2600. || Age > 155. || !bContact)
		{
			Speed = 0.;
			Phase = EPhase::Home;
			return ECue::GiveUp;
		}
		if (Phase == EPhase::Ready)
		{
			Phase = EPhase::TakingLead;
			Elapsed = 0.;
			return ECue::Depart;
		}
		if (Phase == EPhase::AtDoor)
		{
			if (Elapsed > 2.75 && VoiceLeft <= 0.)
			{
				Phase = EPhase::Home;
				return ECue::Finish;
			}
			return ECue::Quiet;
		}
		const bool bHere = Remaining <= 30.;
		Apart = (!bSight && Gap > 185.) ? Apart + Dt : 0.;
		if (Phase == EPhase::TakingLead && (Gap > 485. || Apart > .62 || (bHere && Gap > 330.)))
		{
			Phase = EPhase::Waiting;
			bCalled = false;
			Elapsed = 0.;
		}
		if (Phase == EPhase::Waiting)
		{
			Speed = std::max(0., Speed - 445.*Dt);
			if (Elapsed > 23.)
			{
				Phase = EPhase::Home;
				return ECue::GiveUp;
			}
			if (Gap < 288. && (bSight || Gap < 172.))
			{
				Phase = EPhase::TakingLead;
				Elapsed = 0.;
				if (bCalled && !bHere && VoiceLeft <= 0.) { return ECue::CatchUp; }
			}
			else if (!bCalled && Elapsed >= .76 && VoiceLeft <= 0. && Age >= NextCall)
			{
				bCalled = true;
				NextCall = Age + 14.;
				return ECue::Call;
			}
			return ECue::Quiet;
		}
		if (bHere)
		{
			Speed = std::max(0., Speed - 300.*Dt);
			if (VoiceLeft > 0. || Speed > 0.) { return ECue::Quiet; }
			Phase = EPhase::AtDoor;
			Elapsed = 0.;
			return ECue::Introduce;
		}
		// A few beats to say yes and turn. Match a slow walker before
		// breaking contact, then brake smoothly approaching the door.
		const double Cruise = std::clamp(148. - std::max(0., Gap - 218.)*.36, 64., 148.);
		const double Desired = Elapsed < .48 ? 0. : std::min(Cruise, std::sqrt(490.*(Remaining-30.)));
		Speed += std::clamp(Desired - Speed, -300.*Dt, 224.*Dt);
		return ECue::Quiet;
	}
};
}
