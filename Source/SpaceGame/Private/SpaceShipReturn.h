#pragma once

#include "CoreMinimal.h"
#include "SpaceReturnDirector.h"

class APlanetActor;

// Lightweight, immutable NAV snapshot. Offsets are in a level frame,
// forward to the nose projection and right to starboard.
struct FSpaceReturnChart
{
	spaceflight::arrival::Reading Guidance;
	FString Destination;
	FVector2D AlongM = FVector2D::ZeroVector;
	FVector2D StopM = FVector2D::ZeroVector;
	double FallM = 0.;
	double SpeedMps = 0.;

	const TCHAR* Instruction() const;
	bool Urgent() const;
};

// Remember one lift point or an arrival berth on the present planet.
// No world-space cursor is retained across a change of celestial body.
struct FSpaceReturnRoute
{
	TWeakObjectPtr<APlanetActor> Host;
	int32 WorldIndex = INDEX_NONE;
	int32 PadIndex = INDEX_NONE;
	int32 PadCount = 0;
	FVector FeetM = FVector::ZeroVector;
	spaceflight::arrival::Director Computer;
	FSpaceReturnChart Chart;
	double ElapsedMs = 0.;
	bool bActive = false;
	bool bLiftoff = false;

	bool Available() const { return !Chart.Destination.IsEmpty(); }
	bool Live() const { return bActive && Chart.Guidance.Valid(); }
};
