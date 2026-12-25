#pragma once

#include "CoreMinimal.h"
#include "SpaceDriveVane.h"
#include "SpaceLiftWake.h"
#include "SpaceWyvernWorkLight.h"

class APlanetActor;
class UStaticMeshComponent;
class UInstancedStaticMeshComponent;
class UMaterialInstanceDynamic;
namespace spaceflight::induction { struct Circuit; }

// One lightweight rig for the player ship, visiting couriers and landers.
// Stored in the hull's frame. The owner retains all registered components.
struct FSpaceWyvernLift
{
	struct FCommand
	{
		const APlanetActor* Planet = nullptr;
		const spaceflight::vane::Banks* Vanes = nullptr;
		const spaceflight::induction::Circuit* Induction = nullptr;
		FVector VelocityCm = FVector::ZeroVector;
		double Density = -1.;
		double Gear = 0.;
		double Height = 1.e9;
		double Spool = 1.;
		double MainDrive = .0;
		double Boost = .0;
		bool bLanded = false;
		bool bService = false;
		bool bReady = false;
		bool bDeck = false;
		bool bBrake = false;
		bool bAssisted = true;
		bool bDirect = false;
	};

	static TSharedPtr<FSpaceWyvernLift> Build(UStaticMeshComponent& Hull, const TArray<FVector4>& NozzlesM,
		bool bWarm = false, bool bLocalLights = false);
	static TSharedPtr<FSpaceWyvernLift> BuildAirOnly(UStaticMeshComponent& Hull, const TArray<FVector4>& NozzlesM);
	void Remove();
	void Tick(double Dt, const FCommand& Pilot);
	double Aperture() const { return Move.Aperture; }
	double Wash() const { return Move.Wash; }
	const spaceflight::lift::GroundField* GroundInfluence(const APlanetActor* Body) const;
	spaceflight::lift::Medium WashSurface() const { return Dust; }
	int32 Cards() const;
	bool HasExhaust() const { return bExhaust; }
	int32 JetsDrawn() const;
	double PlumeM(int32 Side) const { return LengthM[Side]; }
	double Vapour() const { return Move.Condensation; }
	double Thrust(int32 Index = 0) const { return Move.Jets[Index].Thrust; }
	bool HasInterlocks() const { return Rails.IsValid() && Seams.IsValid(); }
	float BayLumens() const { return Reflection[0].Output(); }
private:
	TWeakObjectPtr<UStaticMeshComponent> Root;
	TArray<TWeakObjectPtr<UStaticMeshComponent>> Parts;
	TWeakObjectPtr<UStaticMeshComponent> Shield[2];
	TWeakObjectPtr<UStaticMeshComponent> Unit[spaceflight::lift::Wells];
	TWeakObjectPtr<UMaterialInstanceDynamic> Cores;
	TWeakObjectPtr<UMaterialInstanceDynamic> Rails, Seams;
	FSpaceWyvernWorkLight Reflection[spaceflight::lift::Wells];
	TWeakObjectPtr<UInstancedStaticMeshComponent> Fog;
	TWeakObjectPtr<UInstancedStaticMeshComponent> Exhaust;
	TArray<FVector4> RearM;
	bool bExhaust = false;
	bool bAmber = false;
	bool bAirOnly = false;		// the third hull: only the fire of the engines and what they stir up, no bells or shutters
	double LengthM[2] = {};
	FVector SampleCentre = FVector::ZeroVector;
	FVector Wind = FVector::ZeroVector;
	TWeakObjectPtr<const APlanetActor> Region;
	spaceflight::lift::Medium Dust = spaceflight::lift::Medium::None;
	double Humidity = .0;
	double AirTime = .0;
	double LastAperture = -1.;
	float LastGlow = -1.f;
	float LastRail = -1.f;
	float LastWitness = -1.f;
	int32 LastState = INDEX_NONE;
	spaceflight::lift::Motion Move;
	spaceflight::lift::GroundField Field;
	uint64 SampleFrame = 0;
	TArray<FTransform> Quads;
	TArray<float> Data;
	void Surface(const APlanetActor& Body, const FVector& PlaceCm, double Dt, spaceflight::lift::Flight& Out, bool bDeck);
	void DrawMist(const FTransform& Pose, const FVector& EyeCm, float Scale);
	void DrawExhaust(const FTransform& Pose, const FCommand& Pilot, double Air, float Scale);
	void Illuminate(const FCommand& Pilot, bool bVisible);
};

