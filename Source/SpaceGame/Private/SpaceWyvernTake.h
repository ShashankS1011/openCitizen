#pragma once

#include "CoreMinimal.h"

class ACameraActor;
class ASpaceCharacter;
class ASpaceShip;

/** Opt-in AutoQA takes of the Wyvern at work: somebody walks up her open ramp to the pilot's seat, then her plant goes off (912);
 *  under way with the burners lit, braking with the airbrakes out, rolling, and what the pilot sees of it (913);
 *  aboard by night as far as the hold, with freight in the rack, then hold, cabin, the wall behind the seats, machine bays and berth from fixed places by night and, with the rack empty, by day (901). */
struct FSpaceWyvernTake
{
	static bool Is(int32 Id) { return Id == 912 || Id == 913 || Id == 901; }

	/** How high the sun has to stand for the hold (901), in degrees. */
	static double SunDeg(double Time) { return ByDay(Time) ? 55. : -30.; }
	static bool ByDay(double Time) { return Time >= RoomsAt+Rooms*RoomEach; }

	void Start(int32 Id, ASpaceShip& Ship, ASpaceCharacter& Walker);
	void Step(int32 Id, ASpaceShip& Ship, ASpaceCharacter& Walker, ACameraActor& Camera, const FString& ShotDir, double Time, double Dt, double Duration);
	bool Finish(int32 Id, ASpaceShip& Ship, ASpaceCharacter& Walker, const FString& ShotDir, FString& Note);

private:
	static constexpr double RoomsAt = 18., RoomEach = 3.; // seconds
	static constexpr int32 Rooms = 9;
	FString Csv;
	int32 Stills = 0;
	double Furthest = -99., Since = 0., Stuck = 0., StuckAt = 0.; // metres along the ship, seconds
	double Fastest = 0.;
	bool bThere = false, bDark = false;
};
