#pragma once

#include "CoreMinimal.h"
#include "SpacePlayerShowcase.h"

class APlanetActor;

/**
 * Exact 1:1 8-Shot UE 5.8 Vulkan SM6 vs Blender Cycles Weathering Parity Showcase
 * (-PlanetWeatheringParityShowcase).
 *
 * Captures the EXACT 8 camera shots from `weathering_progress_showcase.md` (4 Street Vibe
 * shots + 4 Procedural Interior shots, same coordinates, same rooms, same dusk/golden-hour
 * lighting mood, ZERO NPCs) live in UE 5.8 Vulkan SM6:
 *   1. parity_1.png : Port Meridian — Neo-Noir Underworld Alley (East Foundry, Dusk 4.5 deg)
 *   2. parity_2.png : Port Meridian — Dockside Industrial Street (East Refinery, Dusk 4.5 deg)
 *   3. parity_3.png : Mos Karran — Grand Bazaar Souk (Kharis Golden Hour 14.5 deg)
 *   4. parity_4.png : Kharis Loc 03 — Dune-Well Jakku Tarp-Stead (Kharis Golden Hour 14.5 deg)
 *   5. parity_5.png : Mos Karran Interior #21 — Poor Adobe Homestead Living Dome (mk_adobe_0964_u0)
 *   6. parity_6.png : Mos Karran Interior #17 — Domed Bazaar Cantina Hall (bldg_00047_u0)
 *   7. parity_7.png : Port Meridian Interior #14 — Neo-Noir Dive Noodle Counter (bldg_07993)
 *   8. parity_8.png : Port Meridian Interior #15 — Underworld Chop-Shop Workshop (bldg_06538)
 *
 * Writes `weathering_parity_report.json` (to ShotDir + Saved/Reports/) and emits sentinel
 * `[weathering_parity] done`.
 */
namespace SpaceWeatheringParityShowcase
{
	SPACEGAME_API bool IsRequested();
	SPACEGAME_API FString ShotDirectory();
	SPACEGAME_API int32 ExpectedShotCount();
	SPACEGAME_API const TCHAR* ShotFileName(int32 Index);
	SPACEGAME_API const TCHAR* ShotLabel(int32 Index);
	SPACEGAME_API void Reset();
	SPACEGAME_API void Tick(FSpaceKitShowcaseContext& Ctx, APlanetActor* KharisPlanet, float DeltaSeconds);
}
