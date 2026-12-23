#pragma once

#include "CoreMinimal.h"

class ACameraActor;
class ASpaceCharacter;
class ASpaceShip;

/** Opt-in AutoQA takes of the Wyvern at work: somebody walks up her open ramp to the pilot's seat, then her plant goes off (912);
 *  under way with the burners lit, braking with the airbrakes out, rolling, and what the pilot sees of it (913). */
struct FSpaceWyvernTake
{
	static bool Is(int32 Id) { return Id == 912 || Id == 913; }

	void Start(int32 Id, ASpaceShip& Ship, ASpaceCharacter& Walker);
	void Step(int32 Id, ASpaceShip& Ship, ASpaceCharacter& Walker, ACameraActor& Camera, const FString& ShotDir, double Time, double Dt, double Duration);
	bool Finish(int32 Id, ASpaceShip& Ship, ASpaceCharacter& Walker, const FString& ShotDir, FString& Note);

private:
	FString Csv;
	int32 Stills = 0;
	double Furthest = -99., Since = 0., Stuck = 0., StuckAt = 0.; // metres along the ship, seconds
	double Fastest = 0.;
	bool bThere = false, bDark = false;
};
