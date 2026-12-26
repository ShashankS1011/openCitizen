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
	/** The light on ships over the night side: their lamp and the stars behind them follow the eye, and the world's shadow falls on them. (-PriorNightHulls: as before.) */
	bool Hulls();
	/** How much brighter than on the ground things must be to look alike: out there the picture is exposed for sunlit hulls. 1 low down. */
	double Lift(double AltM);
	/** The moonlight at this height: that of the ground (LowLux, gone some nine kilometres up) and what takes over from it. ToMoon is nought for a world without one; ToSun is a unit vector. */
	FMoon Moon(double LowLux, const FVector& ToMoon, const FVector& ToSun, double MoonUp, double SunUp, double AltM);

	/** How much of its light a world throws up at a ship: 1 over the day side or far off, nothing over the middle of the night. */
	double FromBelow(double SunUp, double AltM, double RadiusM);
	/** Are the stars dimmed as the eye opens, at every height and on every world? (Before, and with -PriorStarGain, by a ramp of its own up to 40 km,
	 *  where the eye had hardly begun to close: at 30 km every last star was white.) */
	bool Stars();
	/** By how much. NightEV: how far the eye opens on the ground at this hour. */
	double StarGain(double NightEV, double AltM);
	/** Every frame. High up a world throws no shadow on the ships beside it (it is no caster there), so a thing that is not seen stands between them
	 *  and the sun, its edge along the limb: a ship goes dark from one end to the other as the sun sets for her. (-PriorWorldShade: without.) */
	void Shade(const APlanetActor& World, const FVector& ViewCm, const FVector& Up, const FVector& ToSun, double AltM);
	/** Every frame. Low down the light is part of the dome of stars, behind the clouds; from above them it is drawn before everything. */
	void Show(const APlanetActor& World, const FVector& ViewCm, const FVector& Ahead, const FVector& ToSun, double AltM, UMaterialInstanceDynamic* Dome);
}
