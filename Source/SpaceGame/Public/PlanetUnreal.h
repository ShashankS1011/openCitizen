// Conversions between the planet core and Unreal.
//
// The core is right-handed and works in metres. Unreal is left-handed and works in centimetres.
// Mirroring the Y axis converts one to the other. Triangle index order is kept as the core
// emits it: after the mirror, the same order is what Unreal treats as front-facing outward.
#pragma once

#include "CoreMinimal.h"
#include "PlanetTypes.h"

namespace PlanetUnreal
{
	inline FVector Position(const planet::Vec3d& Metres)
	{
		return FVector(Metres.x * 100.0, -Metres.y * 100.0, Metres.z * 100.0);
	}

	inline FVector Direction(const planet::Vec3d& Unit)
	{
		return FVector(Unit.x, -Unit.y, Unit.z);
	}

	inline planet::Vec3d ToPlanetPosition(const FVector& Centimetres)
	{
		return planet::Vec3d(Centimetres.X * 0.01, -Centimetres.Y * 0.01, Centimetres.Z * 0.01);
	}
}
