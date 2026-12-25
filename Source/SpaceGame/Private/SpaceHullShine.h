#pragma once

#include "CoreMinimal.h"

class UWorld;

/**
 * What the world below throws back at a ship in space. Three tenths of the sunlight that falls on a day side comes off it
 * again, and near a planet it lights the belly of a ship as a white floor would. Only the outsides of ships are lit by it:
 * it has no shadow, and would otherwise come up through the floor of a cabin. (-PriorHullShine: without, to compare.)
 */
namespace SpaceHullShine
{
	/** How much light, in lux, falls on a surface turned straight to the ground. SunUp: sine of the sun's height under the ship. */
	double GroundLux(double SunLux, double AltitudeM, double RadiusM, double SunUp, bool bClouds);
	/** -PlanetShine[=share]: the world's light on everything near it, stations too, with shadows, so that it stays out of rooms and cockpits.
	 *  0 without it. Off until its pictures are won. */
	double Whole();
	/** Called each frame. Up points from the world to the eye, Look is where the camera looks. All in the engine's axes.
	 *  EyeEV: how far the eye may open. The lamp behind the camera is made for an eye set for space; lower down by night it turned ships white. */
	void Tick(UWorld& World, const FVector& Up, const FVector& Look, double SunLux, double AltitudeM, double RadiusM, double SunUp, bool bClouds, double EyeEV = 99.);
}
