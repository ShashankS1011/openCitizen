#pragma once

#include "CoreMinimal.h"
#include "PlanetTypes.h"

class ACameraActor;
class APlanetActor;
class ASkyLight;
class ASpaceCharacter;
class ASpaceShip;
class ASpaceSite;
class UWorld;

#ifndef SPACE_KIT_SHOWCASE_CONTEXT_DEFINED
#define SPACE_KIT_SHOWCASE_CONTEXT_DEFINED
/**
 * Shared Seam C showcase execution context passed from SpaceKitTest.cpp
 * (layout-compatible with SpaceCloudBaseShowcaseDetail::FContext).
 */
struct FSpaceKitShowcaseContext
{
	UWorld* World;
	APlanetActor* Planet;
	ACameraActor* Camera;
	ASpaceShip* Ship;
	ASpaceCharacter* Walker;
	ASkyLight* SkyLight;
	const FString& ShotDir;
	planet::Vec3d& SunPlanetM;
	planet::Vec3d& ViewPlanetM;
	int32& TestFailures;
	bool& bShowcaseCameraActive;
	bool& bArdenPlacesPopulated;
	TArray<TObjectPtr<ASpaceSite>>& ArdenStreamedActors;
	FVector AnchorGroundCm;
	FVector AnchorUp;
	FVector AnchorNorth;
};
#endif

/**
 * Playable MetaHuman 1st-Person & 3rd-Person AAA Visual Verification Showcase (-PlanetPlayerShowcase).
 *
 * Captures 4 live UE 5.8 Vulkan SM6 renders on Port Meridian's sunlit concrete starport apron (EV 11.4):
 *   1. player_live_1.png : 1st-Person True-Body & Rifle Low-Ready (-18 deg pitch, grounded 1P shadow, zero clip)
 *   2. player_live_2.png : 1st-Person Rifle ADS Sightline (reflex optic alignment & forward handguard left-hand IK)
 *   3. player_live_3.png : 3rd-Person Over-the-Shoulder Rifle ADS (damped 3P ADS spring arm, full MetaHuman body)
 *   4. player_live_4.png : 1st-Person Seated Playable MetaHuman Pilot Inside Wyvern V7 Cockpit (HOTAS + twin cyan MFDs)
 *
 * Writes `player_live_report.json` and emits final sentinel `[player_live] done`.
 */
namespace SpacePlayerShowcase
{
	SPACEGAME_API bool IsRequested();
	SPACEGAME_API FString ShotDirectory();
	SPACEGAME_API int32 ExpectedShotCount();
	SPACEGAME_API void Reset();
	SPACEGAME_API void Tick(FSpaceKitShowcaseContext& Ctx, float DeltaSeconds);
}
