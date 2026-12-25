#pragma once

#include <algorithm>
#include <cstdlib>

#include "tape.h"
#include "SpaceBodyHold.h"
#include "SpaceBodyEase.h"
#include "SpaceBodyFeet.h"
#include "SpaceBodyAhead.h"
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
#include "SpaceBodyRise.h"
#include "SpaceBodyGun.h"
#include "SpaceBodyLies.h"
#include "SpaceBodySlack.h"
#include "SpaceBodyUpright.h"
#include "SpaceBodyPalm.h"
#include "SpaceBodyGuard.h"
#include "SpaceBodySink.h"
#include "SpaceBodyShort.h"

using namespace SpaceBody;

/** For trials: what somebody who is moving over to a place beside them has still to go, in the world. */
static FV (*AheadOf)(const FFrame&) = nullptr;

static std::map<std::string, FShape> Known;
static const FShape& ShapeNamed(const std::string& Name)
{
	auto It = Known.find(Name);
	if (It == Known.end()) { It = Known.emplace(Name, ShapeOf(Name)).first; }
	return It->second;
}

/** With SOLVE set, the last solve of the game is run here on the poses as they came to it, in place of what the game made of them. */
static void Guarded(FTape& T);
static void Sunk(FTape& T);
static void Resolve(FTape& T)
{
	if (!std::getenv("SOLVE")) { Sunk(T); Guarded(T); return; }
	// (OVER=person:frame:cm moves somebody who stands over to their left by so much from that frame on, told to the solves as the game tells it.)
	static std::map<std::uint32_t, FV> Over; static std::uint32_t OverWho = 0;
	if (const char* Told = std::getenv("OVER"))
	{
		std::uint32_t At = 0; double Cm = 0., Gone = 0., Pace = 0.; FV Way; bool bOn = false; std::sscanf(Told, "%u:%u:%lf", &OverWho, &At, &Cm);
		for (FFrame& F : T.Frames)
		{
			if (F.Who != OverWho || F.Frame < At) { continue; }
			if (!bOn) { bOn = true; Way = FQ{F.In.WorldTurn[0], F.In.WorldTurn[1], F.In.WorldTurn[2], F.In.WorldTurn[3]}.Turn({Cm > 0. ? 1. : -1., 0., 0.}); }
			const double Left = std::abs(Cm)-Gone; Pace = Left > .05 ? StepOver(Left, Pace, F.In.Dt) : 0.; Gone += std::min(Left, Pace*F.In.Dt);
			F.In.World[0] += Way.X*Gone; F.In.World[1] += Way.Y*Gone; F.In.World[2] += Way.Z*Gone; Over[F.Frame] = Way*std::max(0., std::abs(Cm)-Gone);
		}
		AheadOf = [](const FFrame& F) { const auto It = Over.find(F.Frame); return F.Who != OverWho || It == Over.end() ? FV{} : It->second; };
	}
	std::map<std::uint32_t, FHold> Holds; std::map<std::uint32_t, FWeight> Weights; std::map<std::uint32_t, FFeet> Feet; std::map<std::uint32_t, FRest> Rests; std::map<std::uint32_t, FLegs> Legs; std::map<std::uint32_t, FKept> Kept; std::map<std::uint32_t, FHinge> Hinges; std::map<std::uint32_t, FCarryOn> Carries; std::map<std::uint32_t, FLevel> Levels; std::map<std::uint32_t, FPace> Paces; std::map<std::uint32_t, FKneeHand> Knees; std::map<std::uint32_t, FNeck> Necks; std::map<std::uint32_t, FRound> Rounds; std::map<std::uint32_t, std::string> Clip; std::map<std::uint32_t, std::uint32_t> Last;
	std::map<std::uint32_t, const FFrame*> Swaps; size_t NextSwap = 0;
	for (FFrame& F : T.Frames)
	{
		FHold& H = Holds[F.Who];
		if (Last.count(F.Who) && F.Frame > Last[F.Who]+8) { H.bFresh = true; Weights[F.Who].bFresh = true; Feet[F.Who].bFresh = true; Rests[F.Who].bFresh = true; Legs[F.Who].bFresh = true; Hinges[F.Who].bFresh = Carries[F.Who].bFresh = Levels[F.Who].bFresh = Paces[F.Who].bFresh = Knees[F.Who].bFresh = Necks[F.Who].bFresh = Rounds[F.Who].bFresh = true; Clip.erase(F.Who); }
		Last[F.Who] = F.Frame;
		// (The simple body they had until now: the near one goes on from it.)
		const FFrame* Swap = nullptr; while (NextSwap < T.Changes.size() && T.Changes[NextSwap].Frame < F.Frame) { Swaps[T.Changes[NextSwap].Who] = &T.Changes[NextSwap]; ++NextSwap; }
		if (const auto It = Swaps.find(F.Who); It != Swaps.end()) { if (F.Frame-It->second->Frame <= 8) { Swap = It->second; } Swaps.erase(It); }
		if (std::getenv("NOHOLD")) { F.In.Hold[0] = F.In.Hold[1] = 0.f; } // (what it would be if their hands were at nothing)
		if (std::getenv("FREEHAND") && F.In.Armed > .5f && F.In.Reload < 0.f && F.In.Cover < .5f) { F.In.Hold[0] = 0.f; } // (tapes from before 18:00 on 22 December hold the left hand to the fore-end for good)
		F.After = F.Before;
		if (T.Words[F.Label].rfind("falls loose", 0) == 0) { continue; } // (falling by their weight: nothing is solved after that)
		if (T.Words[F.Label].rfind("laid down", 0) == 0)
		{
			// (Those on the ground go past all of this in the game: SpaceBodyLies.h alone.)
			static std::map<std::uint32_t, FLies> Down; static std::map<std::uint32_t, std::uint32_t> Seen; FLies& L = Down[F.Who]; if (F.Frame > Seen[F.Who]+8) { L = {}; } Seen[F.Who] = F.Frame;
			double Floor = F.After.B[Pelvis].T.Z-9.; for (int S = 0; S < 2; ++S) { Floor = std::min({Floor, F.After.B[Of(Foot, S)].T.Z-8., F.After.B[Of(Ball, S)].T.Z-3., F.After.B[Of(Hand, S)].T.Z-3.}); }
			if (!std::getenv("NOLIES")) { L.Solve(F.After, ShapeNamed(T.Words[F.Garment]), {0., 0., 1.}, Floor, F.In.Dt); }
			continue;
		}
		// (Motions are joined first, as in the game; a cut is known here by the name of the clip.)
		const std::string& Label = T.Words[F.Label]; const size_t C0 = Label.find('|', Label.find('|')+1)+1; const std::string Now = Label.substr(C0, Label.find('|', C0)-C0);
		if (std::getenv("KNEEAHEAD") && FAhead::For(F.In)) { FAhead::Solve(F.After); }
		if (!std::getenv("NORISE")) { static std::map<std::uint32_t, FRise> Rises; Rises[F.Who].Solve(F.After, F.In, Now.find("Sprint_Stop") != std::string::npos); }
		const bool bTake = std::getenv("TAKEFEET") && Now.find("Stand_Turn") != std::string::npos; Carries[F.Who].Plant.bTake = Feet[F.Who].bTake = bTake; Carries[F.Who].Plant.Ahead = AheadOf ? AheadOf(F) : FV{};
		if (!std::getenv("NOBLEND")) { FCarryOn& C = Carries[F.Who]; C.Plant.bSetsOff = !std::getenv("NOSETOFF"); C.Plant.bShifts = !std::getenv("NOSHIFT"); C.bKicks = std::getenv("KICKS") != nullptr; C.Whole.bEndless = std::getenv("ENDLESS"); C.Plant.bLeads = !std::getenv("NOLEAD"); C.bTold = Clip.count(F.Who) && Clip[F.Who] != Now; if (Swap && !std::getenv("NOSWAP")) { C.Takes(Swap->After, F.In); if (!std::getenv("NOSWAPPACE")) { Paces[F.Who].From(Swap->After); } } C.Solve(F.After, F.In); Levels[F.Who].Solve(F.After, F.In); } Clip[F.Who] = Now;
		if (!std::getenv("NOBEAR")) { static std::map<std::uint32_t, FBearing> Bears; FBearing& B = Bears[F.Who]; B.For(F.Who); B.bRoom = !std::getenv("NOROOM"); if (F.In.Dt > .3f) { B.bFresh = true; } B.Solve(F.After, F.In); }
		if (!std::getenv("NOHEFT")) { static std::map<std::uint32_t, FHeft> Hefts; FHeft& B = Hefts[F.Who]; if (F.In.Dt > .3f) { B.bFresh = true; } B.Solve(F.After, F.In); }
		if (!std::getenv("NOUPRIGHT")) { static std::map<std::uint32_t, FUpright> Ups; FUpright& B = Ups[F.Who]; B.bTall = !std::getenv("NOTALL"); if (F.In.Dt > .3f) { B.bFresh = true; } B.Solve(F.After, F.In, Now.find("Sprint_Stop") != std::string::npos || Now.find("Run_Stop") != std::string::npos); }
		if (!std::getenv("NOREACH")) { static std::map<std::uint32_t, FReach> Reaches; FReach& B = Reaches[F.Who]; if (F.In.Dt > .3f) { B.bFresh = true; } B.Solve(F.After, F.In); }
		const FPose Joined = F.After; const FInput Told = F.In; if (!std::getenv("NOWAY")) { OnTheWay(F.In, Joined, F.Before); }
		if (!std::getenv("NOROUND")) { Rounds[F.Who].Solve(F.After, F.In); }
		Feet[F.Who].Solve(F.After, F.In);
		if (!std::getenv("NOMANNER")) { static std::map<std::uint32_t, FManner> Manners; FManner& B = Manners[F.Who]; B.For(std::getenv("AS") ? F.Who+std::atoi(std::getenv("AS")) : F.Who); if (F.In.Dt > .3f) { B.bFresh = true; } B.Solve(F.After, F.In); }
		if (!std::getenv("NOSTANCE")) { static std::map<std::uint32_t, FFootprints> Stands; FFootprints& B = Stands[F.Who]; B.Own = ((F.Who*2654435761u)>>16)/32767.5-1.; B.Load = Rests[F.Who].Load; B.bAtEase = std::getenv("NOEASE") == nullptr; if (F.In.Dt > .3f) { B.bFresh = true; } B.Solve(F.After, F.In); }
		if (!std::getenv("NOSEAT")) { static std::map<std::uint32_t, FSeat> Seats; FSeat& B = Seats[F.Who]; B.Own = ((F.Who*2654435761u)>>16)/32767.5-1.; if (F.In.Dt > .3f) { B.bFresh = true; } B.Solve(F.After, F.In); }
		if (!std::getenv("NOREST")) { FRest& R = Rests[F.Who]; R.Own = ((F.Who*2654435761u)>>16)/32767.5-1.; R.bPriorTall = std::getenv("NOSTRAIGHT"); R.bAtEase = !std::getenv("NOEASE"); R.bLed = Now.rfind("MH_Wait", 0) == 0; R.Solve(F.After, F.In); } if (!std::getenv("NOWEIGHT")) { Weights[F.Who].Solve(F.After, F.In); } if (!std::getenv("NOSWIVEL")) { static std::map<std::uint32_t, FSwivel> Swivels; if (F.In.Dt > .3f) { Swivels[F.Who].bFresh = true; } Swivels[F.Who].Solve(F.After, F.In); } if (!std::getenv("NOLEGS")) { Legs[F.Who].Solve(F.After, F.In); } KeepHands(F.After, Joined, F.In, Kept[F.Who]); if (!std::getenv("NOKNEE")) { Knees[F.Who].Solve(F.After, F.Before, F.In); } if (!std::getenv("NOSLACK")) { static std::map<std::uint32_t, FSlack> Slacks; FSlack& L = Slacks[F.Who]; L.Own = ((F.Who*2654435761u)>>16)/32767.5-1.; for (auto& V : L.Raw) { V[0] = V[1] = Now.rfind("MH_Wait", 0) == 0 ? .06 : .17; } if (const char* C = std::getenv("CLOTH")) { L.Cloth = std::atof(C); } if (std::getenv("HANDSAHEAD")) { L.Most = .03; } L.Solve(F.After, ShapeNamed(T.Words[F.Garment]), F.In); H.Soft[0] = L.Soft[0]; H.Soft[1] = L.Soft[1]; }
		if (std::getenv("PALM")) { static std::map<std::uint32_t, FPalm> Palms; FPalm& B = Palms[F.Who]; if (F.In.Dt > .3f) { B.bFresh = true; } B.Solve(F.After, ShapeNamed(T.Words[F.Garment]), F.In); }
		H.bNoBack = !std::getenv("NOELBOW"); H.Solve(F.After, ShapeNamed(T.Words[F.Garment]), F.In); if (!std::getenv("NOHINGE")) { Hinges[F.Who].bSameWay = !std::getenv("NOWRUNG"); Hinges[F.Who].Solve(F.After, F.In); } if (!std::getenv("NONECK")) { FNeck& K = Necks[F.Who]; const bool bCalm = !std::getenv("NOCALM") && !(Now.rfind("MH_Wait_", 0) == 0 && Label.find('|') > 1) && (Now.rfind("MH_Wait_", 0) == 0 || Now.rfind("MH_Talk_", 0) == 0 || Now.rfind("MH_Tell_", 0) == 0 || Now.rfind("MH_Cup", 0) == 0 || Now.rfind("MH_Box_", 0) == 0); K.Calms = std::clamp(K.Calms+(bCalm ? 2.5f : -2.5f)*F.In.Dt, 0.f, 1.f); K.Solve(F.After, F.In); } if (!std::getenv("NOPACE")) { Paces[F.Who].bFloor = !std::getenv("NOPACEFLOOR"); Paces[F.Who].bHandWay = !std::getenv("NOHANDWAY"); Paces[F.Who].Solve(F.After, F.In); } if (!std::getenv("NOGUN")) { static std::map<std::uint32_t, FOwnGun> Guns; Guns[F.Who].Solve(F.After, F.Before, F.In); }
		F.In = Told;
	}
	Sunk(T); Guarded(T);
}

/** With SINK=1 what was shown goes down and up no faster than people do (SpaceBodySink.h); before the guard, as in the game. */
static void Sunk(FTape& T)
{
	if (!std::getenv("SINK")) { return; }
	struct FOne { FSink K; FPace Ends; bool bEnds = false; std::uint32_t Frame = 0; double Hit = 0.; FV At{}; }; std::map<std::uint32_t, FOne> All;
	for (FFrame& F : T.Frames)
	{
		FOne& One = All[F.Who]; const std::string& L = T.Words[F.Label]; const auto Is = [&L](const char* W) { return L.find(W) != std::string::npos; };
		const FV At{F.In.World[0], F.In.World[1], F.In.World[2]}; const double Base = (At-One.At).Dot(FQ{F.In.WorldTurn[0], F.In.WorldTurn[1], F.In.WorldTurn[2], F.In.WorldTurn[3]}.Turn({0., 0., 1.}));
		if (F.Frame > One.Frame+8) { One.K.bFresh = true; } One.Frame = F.Frame; One.At = At;
		FSink::FSay Say; Say.Dt = F.In.Dt; Say.Speed = F.In.Speed; for (int S = 0; S < 2; ++S) { Say.Hold[S] = F.In.Armed > .5f ? 0. : F.In.Hold[S]; }
		Say.bOff = F.In.bAir || F.In.bDead || F.In.bOther || F.In.bOwnEyes || F.In.Seated > .02f || L.rfind("falls loose", 0) == 0 || L.rfind("laid down", 0) == 0 || Is("_Death_");
		Say.Base = Base; Say.Armed = F.In.Armed; Say.Rush = Is("HitReact") ? 1. : 0.; Say.Dive = Ease(200., 300., F.In.Speed);
		if (const char* E = std::getenv("SINKPACE")) { std::sscanf(E, "%lf,%lf,%lf,%lf", &One.K.Most, &One.K.Soft, &One.K.Gather, &One.K.Goes); }
		const bool bSank = One.K.Solve(F.After, Say);
		if (const int Held = One.Ends.Held; (bSank || One.bEnds) && !Say.bOff) { One.Ends.Solve(F.After, F.In); One.bEnds = One.Ends.Held != Held; } else { One.Ends.From(F.After); One.bEnds = false; }
	}
}

/** With GUARD=1 the last guard (SpaceBodyGuard.h) is played over what was shown, lying and standing alike. */
static void Guarded(FTape& T)
{
	if (!std::getenv("GUARD")) { return; }
	struct FOne { FGuard G; std::uint32_t Frame = 0; double Laid = 0.; }; std::map<std::uint32_t, FOne> All;
	for (FFrame& F : T.Frames)
	{
		FOne& One = All[F.Who]; const std::string& L = T.Words[F.Label]; const bool bLoose = L.rfind("falls loose", 0) == 0, bLaid = L.rfind("laid down", 0) == 0;
		if (F.Frame > One.Frame+8) { One.G.Drop(); } One.Frame = F.Frame; One.Laid = bLaid ? One.Laid+F.In.Dt : 0.;
		const FX Body = {FQ{F.In.WorldTurn[0], F.In.WorldTurn[1], F.In.WorldTurn[2], F.In.WorldTurn[3]}, {F.In.World[0], F.In.World[1], F.In.World[2]}};
		if (F.In.bOwnEyes) { One.G.Drop(); continue; }
		FGuard::FSay Say; Say.Dt = F.In.Dt; Say.Speed = F.In.Speed; Say.Link = bLaid ? 0. : F.In.Link; Say.bLoose = bLoose; Say.bFloor = !bLaid; Say.Floor = -Body.T.Dot(Body.R.Turn({0., 0., 1.}));
		Say.Rush = F.In.bDead || L.find("_Death_") != std::string::npos ? 1. : bLaid ? 1.-Ease((One.Laid-.5)/.4) : 0.;
		One.G.Solve(F.After, Body, Say);
	}
}

