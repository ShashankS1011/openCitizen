#pragma once

#include "CoreMinimal.h"

class ACameraActor;
class ASpaceCharacter;
class ASpaceNpc;
class ASpaceSite;
class USceneComponent;

/** Opt-in AutoQA takes of lifting and carrying (SpaceCarryLife.h). 820 to 822: two loads each, one after the other, from
 * the first look to the last step away. 823: several people at it at once. 824: the loading that goes on
 * beside the pads of itself (SpaceCarryYard.h). 825: a floating pallet, there and round and back.
 * 826: a trunk between two. 828: stores up the ramp into the Wyvern's hold and out again.
 * 829: a toolbox to a table, a box to a shelf. 830: a pallet drawn along behind. */
struct FSpaceCarryTake
{
	static bool Is(const int32 Id) { return (Id >= 820 && Id <= 826) || (Id >= 828 && Id <= 830); }
	/** -CarryDay: nothing staged, a walk through the town to whoever is there, with a count of them every second. */
	static bool Day();
	void Begin(int32 Id, ASpaceSite& Site, const FVector& Floor, const FVector& Front);
	void Step(ASpaceSite& Site, ASpaceCharacter& Walker, ACameraActor& Camera, double Time, double Dt, double Duration);
	bool Finish(const FString& ShotDir, FString& Note);
	void End();

private:
	struct FHand
	{
		TWeakObjectPtr<ASpaceNpc> Who;
		TWeakObjectPtr<AActor> Set;          // their load and what it stands on
		TWeakObjectPtr<USceneComponent> Load;
		int32 Cast = 0, Trips = 0;
		bool bPlaced = false, bBack = false, bDown = false, bHad = false;
		int32 Feel = 0;
		FTransform Ends[2];
		FVector Foot[2] = {FVector::ZeroVector, FVector::ZeroVector};
		double Rest = 0.;
	};
	void Send(FHand& One);
	/** -RideAlong, in 828: she is shut with somebody in her, goes to another pad, and opens. True once it has begun. */
	bool StepRide(ASpaceSite& Site, ASpaceCharacter& Walker, ACameraActor& Camera, const TArray<ASpaceNpc*>& People, double Time, double Dt);
	/** -BerthSwap, in 828: one ship after another in the same berth, as when the player buys them. Nobody may stand in her, nothing hang in the air. */
	void StepSwap(ASpaceSite& Site, ASpaceCharacter& Walker, ACameraActor& Camera, double Time, double Dt);
	int32 Berthed = INDEX_NONE, UnderHer = 0, UnderAtOnce = 0, Hanging = 0;
	double BerthedFor = 0., BerthCount = 0.;
	FVector BerthEye = FVector::ZeroVector, BerthAim = FVector::ZeroVector;
	double BerthLook = 0., BerthHid = 0.; // until another place is looked for; how long somebody has filled the picture
	TWeakObjectPtr<ASpaceNpc> Rider;
	int32 RidePhase = 0; // 0 nobody in her yet, 1 the ramp closes, 2 gone, 3 open again
	double RideFor = 0.;
	bool bRode = false, bOffAgain = false;
	FVector RideEye = FVector::ZeroVector; // in her, metres
	void StepYard(ASpaceSite& Site, ASpaceCharacter& Walker, ACameraActor& Camera, double Time, double Dt);
	void StepDay(ASpaceSite& Site, ASpaceCharacter& Walker, ACameraActor& Camera, double Time, double Dt);
	TArray<FVector> Path;
	double Gone = 0., Whole = 0., Watched = 0.;
	int32 Traced = 0;
	int32 Seen8 = 0, Bare8 = 0, Longest8 = 0; // those who take up 8 % of the height of the picture
	TWeakObjectPtr<ASpaceNpc> Watch;
	// The day walk (SpaceCarryDay.cpp).
	double Open(const ASpaceSite& Site, const FVector& From, const FVector& Way, double Far) const;
	bool Seek(ASpaceSite& Site, const FVector& At, double Time);
	/** The way as somebody walks it who has the street before them: in the middle of what is open, not along the walls and behind the pillars. */
	void InTheMiddle(ASpaceSite& Site);
	bool FinishDay(const FString& ShotDir, FString& Note);
	TArray<FVector> Seen;
	FVector Focus = FVector::ZeroVector, Heading = FVector::ZeroVector, Aside = FVector::ZeroVector;
	double Behind = 0.; FVector Followed = FVector::ZeroVector; // how long somebody's back has been before the lens, and which way that went
	double HidFor = 0.; // whoever they stopped for is behind something
	double LooksFor = 0.; FVector LooksTo = FVector::ZeroVector; // when the walker next looks round for people, and where there were most
	double Stands = 0., Fast = 0., High = 0., CountAt = 0., Counted = 0.;
	int32 Tight = 0, Empty = 0, Alone = 0; // Alone: seconds on end with fewer than two people of any size in the picture
	TWeakObjectPtr<ASpaceCharacter> Goer; // the player, taken along: people are awake round them
	TSet<uint32> Laden;
	int32 Doing[8] = {}, Bagged = 0, EmptyHands = 0; // of those seen, by FSpaceTownsfolk::EDoes; how many of them have a bag, and how many of the strollers nothing in their hands
	double Unlike = 0.; int32 UnlikeRows = 0;
	int32 Before = 0, Moved = 0;
	bool bInside = false;
	int32 StillIn = -1; // of those at work in her, after her helm was taken (-1: it was not)
	FVector Corner = FVector::ZeroVector; // where the lens stands in the hold
	double Blind = 0.;
	FVector Aim = FVector::ZeroVector;
	/** -FarLook: a lens that stands and looks down the longest street there is. False until the walks are known. */
	bool LookFar(ASpaceSite& Site, ASpaceCharacter& Walker, ACameraActor& Camera, double Time);
	FVector FarEye = FVector::ZeroVector, FarWay = FVector::ZeroVector;
	double FarSaid = -1.;
	int32 View = INDEX_NONE; // which place the lens has at a yard

	TArray<FHand> Hands;
	FTransform Base = FTransform::Identity; // X towards the camera
	int32 Stage = 0, Rows = 0, Done = 0;
	double Eye = 0., WorstOff = 0., Short = 0., WorstShort = 0., Slid = 0.;
	int32 Held = 0;
	FString Csv;
};
