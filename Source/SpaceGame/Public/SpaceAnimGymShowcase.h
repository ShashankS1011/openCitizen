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
 * Dedicated Live UE 5.8 MetaHuman Animation Gym Showcase (-PlanetAnimGymShowcase / -AnimGymShowcase).
 *
 * Stages a brightly sunlit Port Meridian concrete apron pad with a calibrated metric height ruler
 * backdrop (0.0 m, 0.5 m, 1.0 m, 1.5 m, 1.75 m) and captures 7 core animation motion strips x 12 frames
 * stepped smoothly at 0.0833 s (12 FPS, 1.0 s full cycle per clip -> anim_gym_<clip>_f00.png .. f11.png):
 *   1. walk_unarmed_profile  : Unarmed MetaHuman flat-pad walk (side-3/4 profile head-to-toe)
 *   2. walk_catwalk_profile  : Unarmed MetaHuman open-grate steel catwalk walk (proves 0 bent-knee drop)
 *   3. rifle_ads_closeup     : Redesigned SM_rifle v3 Lyra ADS tight 3/4 upper-body & grip close-up
 *   4. rifle_walk_lowered    : Rifle walk/patrol locomotion (full-body 3/4 tracking shot)
 *   5. rifle_reload_seq      : Lyra Rifle Reload upper-body sequence (mag-out -> mag-in -> bolt rack)
 *   6. pistol_ads_closeup    : Redesigned SM_pistol v3 Lyra ADS tight 3/4 two-handed grip close-up
 *   7. crate_carry_walk      : Two-handed cargo crate carry walk (full-body 3/4 tracking shot)
 *
 * Writes `Saved/Reports/anim_gym_telemetry.json` (plus shot-dir mirror) and emits `[anim_gym] done`.
 * Post-process locally with `Tools/stitch_anim_gym.py` to generate smooth GIF/MP4 clips + 4x3 JPG filmstrips.
 */
namespace SpaceAnimGymShowcase
{
	SPACEGAME_API bool IsRequested();
	SPACEGAME_API bool IsKimodoModeRequested();
	SPACEGAME_API bool IsAnimGymShowcaseActive();
	SPACEGAME_API FString ShotDirectory();
	SPACEGAME_API int32 ExpectedShotCount();
	SPACEGAME_API void Reset();
	SPACEGAME_API void RunAnimGymShowcase(UWorld* World);
	SPACEGAME_API void RunKimodoAnimGymShowcase(UWorld* World);
	SPACEGAME_API void TickAnimGymShowcase(UWorld* World, float DeltaSeconds);
	SPACEGAME_API void Tick(FSpaceKitShowcaseContext& Ctx, float DeltaSeconds);
}
