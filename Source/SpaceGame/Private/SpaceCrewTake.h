#pragma once

#include "CoreMinimal.h"
#include "SpaceChaseShot.h"

class ACameraActor;
class USpotLightComponent;
class ASpaceNpc;
class ASpaceShip;
class ASpaceGameMode;

/** Opt-in AutoQA takes of people at work: single clips on one resident, and a crew about their ship in flight. */
struct FSpaceCrewTake
{
	/** One whole-body clip each, on a resident of the port. */
	static bool IsClip(int32 Id) { return (Id >= 736 && Id <= 739) || Id == 763 || IsFall(Id) || IsFace(Id); }
	/** A face close up at night under a lamp. */
	static bool IsFace(int32 Id) { return Id == 768 || Id == 769; }
	/** Somebody shot dead where they stand: a guard from in front, a mechanic from behind, a trader at a counter. */
	static bool IsFall(int32 Id) { return Id >= 760 && Id <= 762; }
	/** Of those: a resident's own work and fright, not a clip put on them. */
	static bool IsHabit(int32 Id) { return Id >= 736 && Id <= 739; }
	/** Three hands aboard the Wyvern under way, seen from fixed cameras inside. */
	static bool IsAboard(int32 Id) { return Id >= 740 && Id <= 748; }
	/** While the berth is being filmed one of them is told to turn in, landed or not. */
	static bool WantsRest();
	/** And while a word between two of them is. */
	static bool WantsTalk();

	static void SignOn(ASpaceGameMode& Game);
	void StepClip(int32 Id, ASpaceNpc& Who, ACameraActor& Camera, const FString& ShotDir, double Time, double Duration);
	void StepFall(int32 Id, ASpaceNpc& Who, ACameraActor& Camera, const FString& ShotDir, double Time, double Duration);
	void StepFace(int32 Id, ASpaceNpc& Who, ACameraActor& Camera, const FString& ShotDir, double Time, double Duration);
	void StepAboard(int32 Id, ASpaceGameMode& Game, ASpaceShip& Ship, ACameraActor& Camera, const FString& ShotDir, double Time, double Duration);
	bool Finish(int32 Id, const FString& ShotDir, FString& Note);

private:
	FSpaceChaseShot Shot;
	TWeakObjectPtr<ASpaceNpc> AtWork; // who is at the bench or the counter just now
	void Still(int32 Id, const FString& ShotDir, double Time, double Every);

	FVector TalkShot[2] = {FVector::ZeroVector, FVector::ZeroVector};
	FVector FallEye = FVector::ZeroVector, FallHips = FVector::ZeroVector, FallUp = FVector::UpVector;
	double FallFloor = 0.;
	bool bShot = false, bPatched = false;
	int32 Struck = 0;
	TWeakObjectPtr<ASpaceNpc> Hurt;
	TWeakObjectPtr<USpotLightComponent> Lamp;
	int32 Trial = -1;
	int32 Stills = 0;
	FString Csv;
	TMap<FString, FVector> Last;
	TSet<FString> Seen;
	double Jump = 0.;
	double LastTime = 0., LastStep = 0.;
	double LowFoot = 1.e9, HighFoot = -1.e9, LowHand = 1.e9, HighHand = -1.e9;
	int32 Hitches = 0;
	bool bWasSlow = false;
};
