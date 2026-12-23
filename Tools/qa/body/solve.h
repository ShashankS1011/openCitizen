#pragma once

#include <algorithm>
#include <cstdlib>

#include "tape.h"
#include "SpaceBodyHold.h"
#include "SpaceBodyEase.h"
#include "SpaceBodyFeet.h"
#include "SpaceBodyRest.h"
#include "SpaceBodyLegs.h"
#include "SpaceBodyHinge.h"
#include "SpaceBodyBlend.h"
#include "SpaceBodyLevel.h"
#include "SpaceBodyPace.h"
#include "SpaceBodyKnee.h"
#include "SpaceBodyNeck.h"
#include "SpaceBodyRound.h"
#include "SpaceBodyBearing.h"
#include "SpaceBodySwivel.h"
#include "SpaceBodyHeft.h"
#include "SpaceBodyReach.h"
#include "SpaceBodyManner.h"
#include "SpaceBodyStance.h"
#include "SpaceBodySeat.h"

using namespace SpaceBody;

static std::map<std::string, FShape> Known;
static const FShape& ShapeNamed(const std::string& Name)
{
	auto It = Known.find(Name);
	if (It == Known.end()) { It = Known.emplace(Name, ShapeOf(Name)).first; }
	return It->second;
}

/** With SOLVE set, the last solve of the game is run here on the poses as they came to it, in place of what the game made of them. */
static void Resolve(FTape& T)
{
	if (!std::getenv("SOLVE")) { return; }
	std::map<std::uint32_t, FHold> Holds; std::map<std::uint32_t, FWeight> Weights; std::map<std::uint32_t, FFeet> Feet; std::map<std::uint32_t, FRest> Rests; std::map<std::uint32_t, FLegs> Legs; std::map<std::uint32_t, FKept> Kept; std::map<std::uint32_t, FHinge> Hinges; std::map<std::uint32_t, FCarryOn> Carries; std::map<std::uint32_t, FLevel> Levels; std::map<std::uint32_t, FPace> Paces; std::map<std::uint32_t, FKneeHand> Knees; std::map<std::uint32_t, FNeck> Necks; std::map<std::uint32_t, FRound> Rounds; std::map<std::uint32_t, std::string> Clip; std::map<std::uint32_t, std::uint32_t> Last;
	for (FFrame& F : T.Frames)
	{
		FHold& H = Holds[F.Who];
		if (Last.count(F.Who) && F.Frame > Last[F.Who]+8) { H.bFresh = true; Weights[F.Who].bFresh = true; Feet[F.Who].bFresh = true; Rests[F.Who].bFresh = true; Legs[F.Who].bFresh = true; Hinges[F.Who].bFresh = Carries[F.Who].bFresh = Levels[F.Who].bFresh = Paces[F.Who].bFresh = Knees[F.Who].bFresh = Necks[F.Who].bFresh = Rounds[F.Who].bFresh = true; Clip.erase(F.Who); }
		Last[F.Who] = F.Frame;
		if (std::getenv("FREEHAND") && F.In.Armed > .5f && F.In.Reload < 0.f && F.In.Cover < .5f) { F.In.Hold[0] = 0.f; } // (tapes from before 18:00 on 22 December hold the left hand to the fore-end for good)
		F.After = F.Before;
		// (Motions are joined first, as in the game; a cut is known here by the name of the clip.)
		const std::string& Label = T.Words[F.Label]; const size_t C0 = Label.find('|', Label.find('|')+1)+1; const std::string Now = Label.substr(C0, Label.find('|', C0)-C0);
		if (!std::getenv("NOBLEND")) { FCarryOn& C = Carries[F.Who]; C.Plant.bSetsOff = !std::getenv("NOSETOFF"); C.bTold = Clip.count(F.Who) && Clip[F.Who] != Now; C.Solve(F.After, F.In); Levels[F.Who].Solve(F.After, F.In); } Clip[F.Who] = Now;
		if (!std::getenv("NOBEAR")) { static std::map<std::uint32_t, FBearing> Bears; FBearing& B = Bears[F.Who]; B.For(F.Who); if (F.In.Dt > .3f) { B.bFresh = true; } B.Solve(F.After, F.In); }
		if (!std::getenv("NOHEFT")) { static std::map<std::uint32_t, FHeft> Hefts; FHeft& B = Hefts[F.Who]; if (F.In.Dt > .3f) { B.bFresh = true; } B.Solve(F.After, F.In); }
		if (!std::getenv("NOREACH")) { static std::map<std::uint32_t, FReach> Reaches; FReach& B = Reaches[F.Who]; if (F.In.Dt > .3f) { B.bFresh = true; } B.Solve(F.After, F.In); }
		const FPose Joined = F.After; const FInput Told = F.In; if (!std::getenv("NOWAY")) { OnTheWay(F.In, Joined, F.Before); }
		if (!std::getenv("NOROUND")) { Rounds[F.Who].Solve(F.After, F.In); }
		Feet[F.Who].Solve(F.After, F.In);
		if (!std::getenv("NOMANNER")) { static std::map<std::uint32_t, FManner> Manners; FManner& B = Manners[F.Who]; B.For(std::getenv("AS") ? F.Who+std::atoi(std::getenv("AS")) : F.Who); if (F.In.Dt > .3f) { B.bFresh = true; } B.Solve(F.After, F.In); }
		if (!std::getenv("NOSTANCE")) { static std::map<std::uint32_t, FFootprints> Stands; FFootprints& B = Stands[F.Who]; B.Own = ((F.Who*2654435761u)>>16)/32767.5-1.; B.Load = Rests[F.Who].Load; if (F.In.Dt > .3f) { B.bFresh = true; } B.Solve(F.After, F.In); }
		if (!std::getenv("NOSEAT")) { static std::map<std::uint32_t, FSeat> Seats; FSeat& B = Seats[F.Who]; B.Own = ((F.Who*2654435761u)>>16)/32767.5-1.; if (F.In.Dt > .3f) { B.bFresh = true; } B.Solve(F.After, F.In); }
		if (!std::getenv("NOREST")) { FRest& R = Rests[F.Who]; R.Own = ((F.Who*2654435761u)>>16)/32767.5-1.; R.bPriorTall = std::getenv("NOSTRAIGHT"); R.Solve(F.After, F.In); } if (!std::getenv("NOWEIGHT")) { Weights[F.Who].Solve(F.After, F.In); } if (!std::getenv("NOSWIVEL")) { static std::map<std::uint32_t, FSwivel> Swivels; if (F.In.Dt > .3f) { Swivels[F.Who].bFresh = true; } Swivels[F.Who].Solve(F.After, F.In); } if (!std::getenv("NOLEGS")) { Legs[F.Who].Solve(F.After, F.In); } KeepHands(F.After, Joined, F.In, Kept[F.Who]); if (!std::getenv("NOKNEE")) { Knees[F.Who].Solve(F.After, F.Before, F.In); } H.Solve(F.After, ShapeNamed(T.Words[F.Garment]), F.In); if (!std::getenv("NOHINGE")) { Hinges[F.Who].bSameWay = !std::getenv("NOWRUNG"); Hinges[F.Who].Solve(F.After, F.In); } if (!std::getenv("NONECK")) { Necks[F.Who].Solve(F.After, F.In); } if (!std::getenv("NOPACE")) { Paces[F.Who].Solve(F.After, F.In); }
		F.In = Told;
	}
}

