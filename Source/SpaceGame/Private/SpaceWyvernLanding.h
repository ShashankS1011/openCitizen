#pragma once

#include "CoreMinimal.h"
#include "SpaceLandingLeg.h"
#include "SpaceWyvernWorkLight.h"

class APlanetActor;
class UMaterialInstanceDynamic;
class UStaticMeshComponent;
struct FSpaceShipClass;

// The hull owns the six original door leaves and three original leg
// components. Swap their meshes in place and attach five rigid/detail
// meshes to each yoke only when all nine stations and assets exist.
struct FSpaceWyvernLanding
{
	static TSharedPtr<FSpaceWyvernLanding> Build(const FSpaceShipClass& Kind,
		TFunctionRef<UStaticMeshComponent*(int32)> Part, bool bLocalLights=false);
	void RemoveExtras();
	bool Owns(int32 Index) const { return Indices.Contains(Index); }
	void Deploy(double Gear);
	void Fit(const AActor& Craft, const APlanetActor* Body, double Dt, bool bLanded, double GapM, bool bPowered, bool bLights);

	const spaceflight::leg::Position& Position(int32 Leg) const { return Feet[Leg].State; }
	FVector SoleCm(int32 Leg) const;
	int32 Weighted() const;
	double RampDeg() const { return RampAngle; }
	double ToeHeightM() const { return Toe.HeightM; }
	double Opening() const { return spaceflight::leg::Door(Deployment); }

private:
	using Mesh = TWeakObjectPtr<UStaticMeshComponent>;
	using Lamp = TWeakObjectPtr<UMaterialInstanceDynamic>;
	struct FFoot
	{
		Mesh Yoke, Piston, Sole, Seal, Upper, Lower;
		Lamp Contact, Marker;
		FSpaceWyvernWorkLight Spill;
		spaceflight::leg::Surface Ground;
		spaceflight::leg::Position State;
		int32 Lamps = INDEX_NONE;
	};
	struct FLeaf
	{
		Mesh Cover;
		FVector HingeM = FVector::ZeroVector;
		double Degrees = 0.;
	};
	FFoot Feet[spaceflight::leg::Count];
	FLeaf Doors[6];
	TArray<int32, TInlineAllocator<9>> Indices;
	FTransform LastPose = FTransform::Identity;
	double Deployment = -1.;
	double NextProbe = 0.;
	double RampAngle = 0.;
	spaceflight::leg::Surface Toe;
	bool bSampled = false;
	bool bDown = false;
	bool bPower = false;
	bool bLamps = false;
	float LastLightGain = -1.f;

	void Articulate();
	void Illuminate();
};
