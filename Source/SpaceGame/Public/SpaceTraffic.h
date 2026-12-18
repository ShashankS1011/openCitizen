#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "SpaceFactions.h"
#include "SpaceShip.h"
#include "SpaceShipExterior.h"
#include "SpaceTraffic.generated.h"

class UPointLightComponent;
class USceneComponent;
class USkeletalMeshComponent;
class UStaticMeshComponent;

/**
 * A ship calling at a port on business of its own, or cruising a live atmospheric/orbital traffic corridor:
 * it comes in from the port's approach, sets down on a pad that is free, stands there a while, and goes;
 * or flies a multi-waypoint overhead patrol/shuttle corridor with banking turns.
 *
 * Every AI traffic ship carries a visible MetaHuman cockpit pilot driven by FSpaceShipErgonomicSolver
 * (HOTAS stick + throttle + head look, zero SitAstride) and crisp port/starboard nav & thruster lights.
 */
UCLASS()
class SPACEGAME_API ASpaceVisitor : public AActor
{
	GENERATED_BODY()

public:
	ASpaceVisitor();
	virtual void Tick(float DeltaSeconds) override;

	/** Sets it on its way to a pad: what class of ship it is, whose, from where, and how long it will stand. */
	void Call(const FString& ClassId, ESpaceFaction Side, const ASpaceShip::FPad& InPad, const FVector& FromCm, double StaySeconds);

	/** Launches an ambient AI traffic ship cruising smoothly through WaypointsCm over a city/port/corridor. */
	void FlyCorridor(
		const FString& ClassId,
		ESpaceFaction Side,
		const TArray<FVector>& WaypointsCm,
		const FVector& UpDir,
		double CruiseSpeedCmPerSec = 4200.0,
		bool bLoop = false);

	const ASpaceShip::FPad& Pad() const { return Berth; }
	bool IsDown() const { return !bCorridorMode && Leg == ELeg::Down; }
	bool IsGone() const { return Leg == ELeg::Gone; }
	bool IsCorridorTraffic() const { return bCorridorMode; }
	bool HasPilot() const { return PilotMesh != nullptr && PilotMesh->GetSkeletalMeshAsset() != nullptr; }
	const FString& Name() const { return Called; }
	const FString& PilotRole() const { return AssignedPilotRole; }
	const FVector& VelocityCmPerSec() const { return VelocityCm; }
	/** Sends it on its way now. */
	void Leave() { StayFor = 0.0; }

private:
	enum class ELeg : uint8 { In, Over, Lower, Down, Lift, Out, Gone };

	void SetupShipVisualsAndPilot(const FSpaceShipClass& Kind, ESpaceFaction Side);
	void TickCorridor(double Dt);
	void UpdateCockpitPilotAnim(double Dt, double SpeedCmPerSec, double BankRollRad, double PitchRad);

	UPROPERTY()
	TObjectPtr<UStaticMeshComponent> Body;
	FSpaceShipExterior Exterior;
	spaceflight::Suspension LandingStruts;
	double Gear = 0.0;

	UPROPERTY()
	TObjectPtr<USkeletalMeshComponent> PilotMesh;

	UPROPERTY()
	TArray<TObjectPtr<USceneComponent>> PilotParts;

	UPROPERTY()
	TObjectPtr<UPointLightComponent> NavPortLight;

	UPROPERTY()
	TObjectPtr<UPointLightComponent> NavStbdLight;

	UPROPERTY()
	TObjectPtr<UPointLightComponent> EngineGlowLight;

	ASpaceShip::FPad Berth;
	ELeg Leg = ELeg::In;
	FVector OverCm = FVector::ZeroVector;   // the point above the pad it comes down from
	FVector RestCm = FVector::ZeroVector;   // where its own origin rests when it stands on the pad
	FVector AwayCm = FVector::ZeroVector;   // where it came from, and goes back toward
	FVector VelocityCm = FVector::ZeroVector;
	FVector CockpitSeatM = FVector(4.0, 0.0, 1.0);
	double StayFor = 90.0;
	double GearM = 2.0;
	FString Called;
	FString AssignedPilotRole;

	// Live ambient corridor flight state (approach / departure / orbital-to-surface patrol lanes)
	bool bCorridorMode = false;
	bool bCorridorLoop = false;
	TArray<FVector> CorridorWaypointsCm;
	int32 CorridorWaypointIdx = 0;
	FVector CorridorUp = FVector::UpVector;
	double CorridorCruiseSpeedCm = 4200.0;
	double CurrentBankRollRad = 0.0;
};
