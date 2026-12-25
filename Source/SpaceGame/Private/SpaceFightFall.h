#pragma once

#include "CoreMinimal.h"
#include "SpaceBerthPose.h"

class UAnimSequence;

/**
 * Going down as people were filmed doing it: shot from the front, from behind, from either side, each its own way. The clips are read once, bone by bone,
 * into where the hips are and which way the trunk points, so that whoever falls can be put where there is room for all of it, and gets up from however they
 * came to lie. The body itself plays the clip (FSpaceRidePose::Clip). In metres, as in SpaceDowned: x to their left, y ahead, z up, from between their feet.
 */
struct FSpaceFightFall
{
	enum class ELies : uint8 { Back, Belly, Side };

	const UAnimSequence* Clip = nullptr; // none: worn as rows, bone by bone placed from them (SpaceFightFallData.h)
	const TCHAR* Name = TEXT("");
	double From = 0.;          // where the shot came from, radians to their right
	double Ends = 0.;          // when they have come to lie, s
	ELies Lies = ELies::Back;
	bool bRuns = false;        // begins at a run, and goes as far
	TArray<SpaceBerth::FPose> Rows; // thirty a second, for somebody whose hips stand 95 cm high
	TArray<FQuat> Hips;        // and the hip bone as it turns, seen from the same place

	static constexpr double Rate = 30.;
	SpaceBerth::FPose At(double Time, double Scale) const;
	FQuat HipsAt(double Time) const;

	/** All of them, once they are loaded; nothing until then. Asked for by whoever is in a fight, so that they are there in time. */
	static const TArray<FSpaceFightFall>* Ready();
};

class UAnimSequence;

/** Hauling somebody by the wrists the way it was filmed (Tools/qa/body/captured/haul.py): down to them, hands round theirs and up with the weight; then
 * backwards with it, a step at a time. (-PriorFilmedHaul: bent to it by a formula, walking.) */
struct FSpaceFightHaul
{
	static constexpr double LiftSec = 2.8, GripSec = 1.25; // of the clip: all of it, and when the hands close
	static constexpr double Quick = 1.3;                   // (nobody was shooting at whoever was filmed)
	static constexpr double WalkSec = 32./15., WalkCm = 81., Cm = 52.; // the loop and how far it goes; and how fast they go, cm/s
	static constexpr double Reach = 57.;                   // from under their hips to the hands, cm
	/** Both clips are there; the first call asks for them. */
	static bool Ready();
	static const UAnimSequence* Clip(bool bWalks);
};

/** Throwing something with the whole body (-PriorFilmedThrow: one arm by a formula, the same every time). Overarm with a step, as it was filmed
 * (Tools/qa/body/captured/throw.py); or Epic's short toss from low behind. Both with the left hand: the right one keeps the weapon. */
struct FSpaceFightThrow
{
	enum EKind : int32 { None, Over, Toss, TossArm }; // the last one with the trunk and that arm alone, from behind something
	struct FBeats { double From, Rate, Goes, Ends; }; // where in the clip it begins and how fast it runs; seconds until the hand opens, and until it is over
	static FBeats Beats(const int32 Kind) { return Kind == Over ? FBeats{.45, 1.25, 1.09, 1.62} : FBeats{0., .78, .56, 1.18}; }
	/** Nothing until it is loaded; the first call asks for it. */
	static const UAnimSequence* Clip(int32 Kind);
};
