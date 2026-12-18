#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Pawn.h"
#include "PlanetTypes.h"
#include "SpaceFlightPawn.generated.h"

class APlanetActor;
class UCameraComponent;

/**
 * A free-flying camera for looking at a planet from orbit down to head height.
 *
 *   mouse            look (the horizon stays level)
 *   W S A D          forward, back, left, right
 *   E / Space, Q     up, down
 *   Shift            ten times faster
 *   mouse wheel      halve or double the speed
 *
 * Speed follows height above the ground, so the same keys cross a meadow or a continent, and
 * the camera cannot pass below head height.
 */
UCLASS()
class SPACEGAME_API ASpaceFlightPawn : public APawn
{
	GENERATED_BODY()

public:
	ASpaceFlightPawn();

	virtual void Tick(float DeltaSeconds) override;

	/** Puts the camera at a point (metres from the planet's centre), looking along Heading. */
	void Place(APlanetActor* InPlanet, const planet::Vec3d& InPositionM, const planet::Vec3d& InHeading);

	const planet::Vec3d& PositionM() const { return Position; }
	const planet::Vec3d& HeadingDir() const { return Heading; }

private:
	UPROPERTY()
	TObjectPtr<UCameraComponent> Camera;

	UPROPERTY()
	TObjectPtr<APlanetActor> Planet;

	planet::Vec3d Position{0.0, 0.0, 0.0};
	planet::Vec3d Heading{1.0, 0.0, 0.0}; // level direction the camera faces, kept at right angles to "up"
	double PitchRad = 0.0;
	double SpeedScale = 1.0;
	double SpeedMps = 0.0;
};
