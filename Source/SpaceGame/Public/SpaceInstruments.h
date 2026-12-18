#pragma once

#include "CoreMinimal.h"
#include "PlanetTypes.h"
#include "SpaceDiegeticScreen.h"
#include "SpaceShip.h"

struct FSpacePaint;
class FSpaceSystem;

/**
 * The pilot's instruments, drawn from the ship's state: the head-up display over the view, the
 * three displays of the dash, and the map. The same drawings serve the screen and the displays
 * in the cockpit (see FSpacePaint).
 */
namespace SpaceInstruments
{
	/**
	 * Where a point of space falls on the map in one of its three views, in the map's own
	 * units: X from -2 to 2, Y from -1 (bottom) to 1. The ship uses the same sum to tell what
	 * the cursor is on.
	 *
	 *   System   the star in the middle, orbits drawn closer together than they are (a power law)
	 *   Local    the home planet in the middle, distance from it on a logarithmic scale
	 *   Surface  the planet's surface: longitude across, latitude up
	 */
	FVector2D MapPoint(const FSpaceSystem& System, ASpaceShip::EMapView View, const planet::Vec3d& AtM);

	/** Whether a place is drawn in a view, and the view that shows it best. */
	bool MapShows(const FSpaceSystem& System, ASpaceShip::EMapView View, int32 Place);
	ASpaceShip::EMapView MapViewFor(int32 Place);
	ASpaceShip::EMapView MapViewFor(const FSpaceSystem& System, int32 Place);
	/** Where a star of the galaxy is on the galaxy map, in the map's own units (X -2 to 2, Y -1 to 1). */
	FVector2D GalaxyPoint(const ASpaceShip::FChart& Chart, int32 Star);

	/** The head-up display. W and H are the view's size in the drawing's units (H is 1080); Project turns a place in the world into a point of the view, or says it is behind. */
	void Hud(const FSpacePaint& Paint, const ASpaceShip& Ship, float W, float H, float ViewDegrees, TFunctionRef<bool(const FVector&, FVector2D&)> Project);

	/** The map, over the whole view. */
	void Map(const FSpacePaint& Paint, const ASpaceShip& Ship, float W, float H);

	/** One of the dash displays, 1024 by 640 units: 0 navigation, 1 the situation (landing, moving map or system), 2 systems. */
	void Display(const FSpacePaint& Paint, const ASpaceShip& Ship, int32 Which);
	constexpr float DisplayW = 1024.f;
	constexpr float DisplayH = 640.f;

	/** Short tab label (PWR, SHD, WEP, HEAT, STS, TGT, COM, NAV) and full page title for the 8 Star-Citizen MFDs. */
	SPACEGAME_API const TCHAR* MfdPageShortLabel(ESpaceMfdPage Page);
	SPACEGAME_API const TCHAR* MfdPageTitle(ESpaceMfdPage Page);

	/**
	 * Unified Star-Citizen 8-page interactive cockpit MFD renderer (1024x640 logical space).
	 * Emits clickable FSpaceScreenButton hit-rects for every top tab and page control.
	 * Safe to call with Paint == nullptr (or Paint->Canvas == nullptr) for headless layout/hit-test generation.
	 */
	SPACEGAME_API void RenderInteractiveMfd(
		const FSpacePaint* Paint,
		ESpaceMfdPage Page,
		const FSpaceMfdTelemetry& Telemetry,
		const FSpaceMfdCommands& Commands,
		const FString& HoveredButtonId,
		const TFunction<void(ESpaceMfdPage)>& OnSelectPage,
		TArray<FSpaceScreenButton>& OutButtons);

	FString Metres(double M);
	FString Speed(double Mps);
}
