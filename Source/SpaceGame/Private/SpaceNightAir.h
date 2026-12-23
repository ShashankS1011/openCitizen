#pragma once

#include "CoreMinimal.h"

class APlanetActor;
class UMaterialInstanceDynamic;

/** The night side of a world as it is seen from space: its moonlight, the thin line of airglow over the limb and the aurora round the poles.
 *  A world's own numbers are in NightLookOf(), not code. Only with -NightSide, until it has been seen in the game. */
namespace SpaceNightAir
{
	struct FMoon
	{
		FVector Toward = FVector::ZeroVector;
		double Lux = 0.;
	};
	bool On();
	/** How much brighter than on the ground things must be to look alike: out there the picture is exposed for sunlit hulls. 1 low down. */
	double Lift(double AltM);
	/** The moonlight at this height: that of the ground (LowLux, gone some nine kilometres up) and what takes over from it. ToMoon is nought for a world without one; ToSun is a unit vector. */
	FMoon Moon(double LowLux, const FVector& ToMoon, const FVector& ToSun, double MoonUp, double SunUp, double AltM);
	/** Every frame. Low down the light is part of the dome of stars, behind the clouds; from above them it is drawn before everything. */
	void Show(const APlanetActor& World, const FVector& ViewCm, const FVector& Ahead, const FVector& ToSun, double AltM, UMaterialInstanceDynamic* Dome);
}
