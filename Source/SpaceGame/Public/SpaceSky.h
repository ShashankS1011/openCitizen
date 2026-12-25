#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "SpaceSky.generated.h"

class UMaterialInstanceDynamic;
class UStaticMeshComponent;
class FSpaceSystem;

/**
 * What is in the sky beyond the planet: the stars and the sun.
 *
 * The solar system is to the same scale as the planet, a tenth of the real one: the sun is a
 * ball 69,600 km in radius standing 14,960,000 km away, which makes it the size in the sky that
 * the real sun is. It is a real object at that distance, lit from within, so a ship that goes
 * there finds it; the planet's daylight comes from wherever it is.
 *
 * The stars are NASA's map of the whole sky on a dome centred on the camera, far outside the sun.
 *
 * The other bodies of the system (see FSpaceSystem) are balls at their true places too, lit by
 * the same sunlight as everything else: a moon, a scorched inner world, and a giant with rings.
 */
UCLASS()
class SPACEGAME_API ASpaceSky : public AActor
{
	GENERATED_BODY()

public:
	static constexpr double SunDistanceM = 1.496e10;
	static constexpr double SunRadiusM = 6.96e7;

	ASpaceSky();

	/** Loads the meshes and materials. (Not done when the class is set up: see ASpaceShip::Park.) */
	void Build();

	/** Makes the other bodies of the system: the moon, the inner world, the giant and its rings. They stand still. */
	void SetBodies(const FSpaceSystem& System);
	/** While streaming, an inset globe can cover gaps behind the visible patches. */
	void ShowBody(int32 Place, bool bShown, double RadiusM);

	/**
	 * Called every frame. Camera and sun are places in the world, centimetres. StarShow is how
	 * clearly the stars are seen, 0 under a daylit sky to 1 in space. Warp is 0 normally and
	 * rises to 1 in hyperspace, when the stars streak away from the direction Ahead.
	 */
	void Update(const FVector& CameraCm, const FVector& SunCm, double StarShow, double Warp, const FVector& Ahead, double SunShown = 1.);

	/** How bright the giant is drawn, 1 by day: the eye opens by some ten stops at night. (-GiantNight, and only with its material.) */
	void DimGiant(double Dim);

	/** The dome's own look, for the aurora that is drawn into it (SpaceNightAir). */
	UMaterialInstanceDynamic* Stars() const { return StarLook; }

private:
	UPROPERTY()
	TObjectPtr<USceneComponent> Root;

	UPROPERTY()
	TObjectPtr<UStaticMeshComponent> Dome;

	UPROPERTY()
	TObjectPtr<UStaticMeshComponent> SunBody;

	UPROPERTY()
	TObjectPtr<UStaticMeshComponent> Corona;

	UPROPERTY()
	TArray<TObjectPtr<UStaticMeshComponent>> Bodies;

	/** Distant sky-ball component per FSpaceSystem place index: hidden while that world's own ground is drawn. */
	UPROPERTY()
	TMap<int32, TObjectPtr<UStaticMeshComponent>> BodyBalls;

	UPROPERTY()
	TArray<TObjectPtr<UMaterialInstanceDynamic>> BodyLooks;
	int32 GiantLookAt = INDEX_NONE; // in BodyLooks, if it can be dimmed

	UPROPERTY()
	TObjectPtr<UMaterialInstanceDynamic> StarLook;

	UPROPERTY()
	TObjectPtr<UMaterialInstanceDynamic> SunLook;

	UPROPERTY()
	TObjectPtr<UMaterialInstanceDynamic> CoronaLook;
};
