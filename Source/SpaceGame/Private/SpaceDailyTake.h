#pragma once

#include "CoreMinimal.h"
#include "SpaceDailyStreet.h"

class ACameraActor;
class ASpaceCharacter;
class ASpaceNpc;
class UPrimitiveComponent;
class ASpaceSite;

/** Opt-in AutoQA takes of the everyday acts (SpaceDailyLife.h). 772 to 782: small companies on the outpost's pad, each person given a few acts to go through.
 * 831 to 838: trades, washing down and stretching, the kitchen, resting places, two together, what they make of the player, down beside
 * a friend and at odds, and strolls. 834, 835 and 839 (somebody at the lens
 * with a weapon, first carried, then pointed) are not posed: they go through SpaceDailyRest.cpp, SpaceDailyPair.cpp and SpaceDailyNotice.cpp. */
struct FSpaceDailyTake
{
	static bool Is(const int32 Id) { return (Id >= 772 && Id <= 782) || (Id >= 831 && Id <= 839); }
	void Begin(int32 Id, ASpaceSite& Site, const FVector& Floor, const FVector& Front);
	void Step(ASpaceSite& Site, ASpaceCharacter& Walker, ACameraActor& Camera, double Time, double Dt, double Duration);
	bool Finish(const FString& ShotDir, FString& Note);
	void End();

private:
	/** -OnStairs with 775: the wide steps of the settlements, with people walking and running up and down them (SpaceStairsTake.cpp). */
	bool OnStairs() const;
	void BeginStairs(ASpaceSite& Site);
	void StepStairs(ASpaceSite& Site, ASpaceCharacter& Walker, ACameraActor& Camera, double Time, double Dt, double Duration);
	bool FinishStairs(FString& Note) const;
	double Deepest = 0., SunkFor = 0., OffFor = 0.; // a foot under the tread, cm and seconds; the person's own floor elsewhere than on a tread, seconds
	struct FPlayer
	{
		TWeakObjectPtr<UPrimitiveComponent> Solid; // what they are to find by feeling for it
		TWeakObjectPtr<ASpaceNpc> Who;
		int32 Cast = 0;
		bool bPlaced = false, bSent = false, bMet = false;
		double Went = 0.;
		FVector Hand[2] = {FVector::ZeroVector, FVector::ZeroVector}, Moved[2] = {FVector::ZeroVector, FVector::ZeroVector};
		double NearestMouth = 1.e6;
	};
	TArray<FPlayer> Company;
	FSpaceDailyStreet::FPair Pairs[2];
	int32 PairStep[2] = {0, 0}, Rested = 0, Deeds = 0, Eyed = 0, Gave = 0;
	double PairWait[2] = {.8, .8};
	TWeakObjectPtr<AActor> Set;
	FTransform Base = FTransform::Identity; // X towards the camera
	int32 LastShot = 0;
	int32 Stage = 0, Rows = 0, Held = 0, Jumps = 0;
	double Walked = 0., Short = 0., WorstShort = 0., WorstBend = 0.;
	FString Csv, Worst, Feet;
	TSet<uint8> Seen;
};
