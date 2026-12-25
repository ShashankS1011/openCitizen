#pragma once

#include "CoreMinimal.h"

class ACameraActor;
class ASpaceNpc;
class ASpaceShip;
class ASpaceSite;
class ASkeletalMeshActor;
class AStaticMeshActor;

/** Opt-in AutoQA takes: a slow camera over the skins of the ships and the Wyvern's rooms (900, 901), the big ships (905), the Shrike outside and from her seat (907), every ship of the newest make from the same three places (908), the first frames of people after a cut of the camera (909), and people close by:
 *  each beside the figure that stands in for them at a distance (903), faces, hands and cloth (904), eyes from 60 cm in sun, shade and lamplight (902), and fair to dark skin in sun, shade and
 *  a room, near figure and distant one by turns on the same spot at 5, 15 and 40 m (906), every head in use from the same distance, then its whole figure (915), long loose hair (917), and the Wyvern parked: from 40, 10 and 2 m, from below and from the seat at noon (918), in the morning and then in space with the sun abeam (919). Run with -ResidentBudget=16. */
struct FSpaceLookTake
{
	static bool Is(int32 Id) { return Id == 900 || (Id >= 902 && Id <= 910 && Id != 905) || (Id >= 915 && Id <= 919); }
	static bool IsPeople(int32 Id) { return Id == 902 || Id == 903 || Id == 904 || Id == 906 || Id == 909 || Id == 915 || Id == 917; }

	void Start(int32 Id, ASpaceShip& Ship);
	void StartPeople(int32 Id, ASpaceSite& Site, const FVector& At, const FVector& Forward, const FVector& Up);
	void StartSkins(int32 Id, ASpaceSite& Site, ASpaceShip& Ship, const FVector& SunTo = FVector::ZeroVector);
	void Step(int32 Id, ASpaceShip& Ship, ACameraActor& Camera, const FString& ShotDir, double Time, double Duration);
	bool Finish(int32 Id, FString& Note);

private:
	TArray<TWeakObjectPtr<AStaticMeshActor>> Guests;
	TWeakObjectPtr<ASpaceShip> Changed;
	void StepPeople(int32 Id, ACameraActor& Camera, const FString& ShotDir, double Time, double Duration);
	void StepSkins(ACameraActor& Camera, const FString& ShotDir, double Time, double Duration);
	TArray<TWeakObjectPtr<ASpaceNpc>> Row;
	TArray<TWeakObjectPtr<ASkeletalMeshActor>> Doubles;
	FVector Ahead = FVector::ForwardVector, Side = FVector::RightVector, Up = FVector::UpVector;
	FVector Middle = FVector::ZeroVector, Room = FVector::ZeroVector, RoomAhead = FVector::ForwardVector, ToSun = FVector::UpVector;
	int32 Stills = 0;
	void StepMakes(ASpaceShip& Ship, ACameraActor& Camera, const FString& ShotDir, double Time, double Duration);
	FTransform Berth;
	int32 Make = -1;
	void StepCuts(ACameraActor& Camera, const FString& ShotDir, double Time, double Duration);
	int32 Cut = -1, FramesSince = 0;
	void StepHeads(ACameraActor& Camera, const FString& ShotDir, double Time, double Duration);
	int32 Shown = 0;
	void StepEyes(ACameraActor& Camera, const FString& ShotDir, double Time, double Duration);
	int32 Trial = -1;
	TWeakObjectPtr<AStaticMeshActor> Mirror;
	bool bPlaced = false;
	int32 Moves = 0;
	double Begun = 0., NextTry = 0.;
};
