#pragma once

#include "CoreMinimal.h"
#include "SpacePlayerShowcase.h"

/**
 * Live UE 5.8.4 Universe World-Life MetaHuman & AI Ship Traffic Showcase (-PlanetWorldLifeShowcase).
 *
 * Captures 8 live Vulkan SM6 shots (`world_life_1.png` .. `world_life_8.png`) proving living 3D-haired
 * MetaHumans across cities, enterable interiors, outposts, ship crews, and moving AI ship traffic:
 *   1. world_life_1.png : Port Meridian Civic Plaza & Street Crowd (Naval Officer in SKM_MH_NavalOfficer_Uniform + strolling/conversing crowd)
 *   2. world_life_2.png : Port Meridian Underworld / Commercial Street (Smuggler in SKM_MH_Smuggler_Outfit + vendor + crate hauler)
 *   3. world_life_3.png : Port Meridian Enterable Diner / Cafe Interior (streamed building occupants seated in booths + server)
 *   4. world_life_4.png : Mos Karran Desert Bazaar Street (desert-palette MetaHumans under bazaar canopies & stalls)
 *   5. world_life_5.png : Mos Karran Cantina Interior (seated floor-cushion tea drinkers + bartender behind bar)
 *   6. world_life_6.png : Arden Outpost Courtyard & Workbench (patrolling guards + workbench mechanic + docked V7 ship)
 *   7. world_life_7.png : Live Ship Cockpit & Crew Interior (Wyvern V7 pilot on HOTAS + co-pilot/engineer, zero SitAstride)
 *   8. world_life_8.png : Live Moving AI Ship Traffic Over Port Meridian / Spaceport (multi-ship ASpaceVisitor traffic w/ cockpit pilots & nav lights)
 *
 * Writes `world_life_report.json` (to ShotDir + Saved/Reports/) and logs sentinel `[world_life] done`.
 */
namespace SpaceWorldLifeShowcase
{
	SPACEGAME_API bool IsRequested();
	SPACEGAME_API FString ShotDirectory();
	SPACEGAME_API int32 ExpectedShotCount();
	SPACEGAME_API const TCHAR* ShotFileName(int32 Index);
	SPACEGAME_API const TCHAR* ShotLabel(int32 Index);
	SPACEGAME_API void Reset();
	SPACEGAME_API void Tick(FSpaceKitShowcaseContext& Ctx, float DeltaSeconds);
}
