#pragma once

#include "CoreMinimal.h"

class ACameraActor;
class ASpaceGameMode;
class ASpaceShip;

/** Opt-in AutoQA takes of the game's fighters defending themselves, and of a wing sharing out the player. */
struct FSpaceDogfightTake
{
	static bool Is(const int32 Id) { return Id >= 750 && Id <= 752; }
	/** 750 in air and 751 in vacuum: one good pilot with the player on their tail. 752: four of them on the player, from her own view. */
	static bool IsWing(const int32 Id) { return Id == 752; }

	void Begin(int32 Id, ASpaceGameMode& Game, ASpaceShip& Ship);
	void Step(int32 Id, ASpaceShip& Ship, ACameraActor& Camera, const FString& ShotDir, double Time, double Dt, double Duration);
	bool Finish(int32 Id, ASpaceShip& Ship, const FString& ShotDir, FString& Note);

private:
	FString Csv;
	TMap<FString, double> Spent; // seconds at each thing
	FVector CameraUp = FVector::UpVector;
	FVector CameraBack = FVector::ForwardVector;
	int32 Stills = 0, MostPressing = 0;
	double OnTarget = 0., Watched = 0., PeakRoll = 0., Lowest = 1.e9;
	TMap<uint32, FQuat> Was; // how each of them was turned a frame ago
	double LastStep = 0.;
};
