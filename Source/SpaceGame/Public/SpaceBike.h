#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Pawn.h"
#include "PlanetTypes.h"
#include "SpaceInteract.h"
#include "SpaceBike.generated.h"

class APlanetActor;
class ASpaceCharacter;
class ASpaceShip;
class UCameraComponent;
class USpotLightComponent;
class UStaticMeshComponent;

/**
 * The speeder bike: a one-seat machine that rides on a cushion half a metre off whatever is
 * under it, ground, water or the ship's ramp and floor, and is fast.
 *
 *   W / S        faster, slower (and backward)      A / D     turn
 *   Shift        boost                              mouse     look round
 *   V            view from the saddle or from behind
 *   F            get off
 *
 * F beside it gets on. Ridden up the ramp and left in the ship's cabin, it stays there: the
 * ship carries it wherever it goes.
 *
 * The actor's forward (X), right (Y) and up (Z) are the bike's; its origin is the ground under
 * the saddle when it stands on its skids. The numbers come from Tools/blender/make_bike.py
 * (its report.json).
 */
UCLASS()
class SPACEGAME_API ASpaceBike : public APawn, public ISpaceInteractable
{
	GENERATED_BODY()

public:
	struct FCommands
	{
		double Throttle = 0.0;   // -1 .. 1
		double Steer = 0.0;      // -1 .. 1, to the right
		bool bBoost = false;
		bool bLeave = false;     // pressed this frame
		bool bSwapView = false;  // pressed this frame
		double LookYawRad = 0.0; // turn of the view this frame
		double LookPitchRad = 0.0;
	};

	ASpaceBike();

	virtual void Tick(float DeltaSeconds) override;

	/** Stands the bike on its skids at a point on the ground, nose along Heading. */
	void Park(APlanetActor* InPlanet, const planet::Vec3d& GroundDir, const planet::Vec3d& Heading);

	/** The ship it can be ridden into and left aboard. */
	void SetShip(ASpaceShip* InShip) { Ship = InShip; }

	void Mount(ASpaceCharacter* Character);
	void Dismount();

	bool HasRider() const { return Rider != nullptr; }
	/** Left in the ship's cabin, and so carried by the ship. */
	bool IsStowed() const { return bStowed; }
	double SpeedMps() const { return FMath::Abs(SpeedCm) * 0.01; }
	planet::Vec3d EyePositionM() const;

	virtual FString InteractPrompt(const ASpaceCharacter& By) const override;
	virtual void Interact(ASpaceCharacter& By) override;

	/** When set, these commands are used instead of the keyboard and mouse. */
	TOptional<FCommands> Script;

	bool bThirdPerson = true;

private:
	FCommands ReadInput() const;
	/** The solid surface under a point: the ship's ramp or floor, nearby ground, or failing those the planet's own shape (and its water). */
	FVector SurfaceUnder(const FVector& AtCm, const FVector& UpCm) const;
	bool IsAboardShip(const FVector& AtCm) const;

	UPROPERTY()
	TObjectPtr<USceneComponent> Frame;

	UPROPERTY()
	TObjectPtr<UStaticMeshComponent> Body;

	UPROPERTY()
	TObjectPtr<UCameraComponent> Eye;

	UPROPERTY()
	TObjectPtr<USpotLightComponent> Headlight;

	UPROPERTY()
	TObjectPtr<APlanetActor> Planet;

	UPROPERTY()
	TObjectPtr<ASpaceShip> Ship;

	UPROPERTY()
	TObjectPtr<ASpaceCharacter> Rider;

	double SpeedCm = 0.0;      // along its heading, centimetres a second
	double RiseCm = 0.0;       // how high the cushion holds it now
	double RiseSpeedCm = 0.0;
	double BankRad = 0.0;
	FVector SmoothUp = FVector::UpVector; // the lie of the surface, eased
	double ViewYawRad = 0.0;   // the view, turned from dead ahead
	double ViewPitchRad = 0.0;
	bool bStowed = false;
};
