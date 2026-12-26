#pragma once

#include "CoreMinimal.h"

class APlanetActor;
class UWorld;
class UMaterialInstanceDynamic;
class UMaterialInterface;
class USkyAtmosphereComponent;
class UVolumetricCloudComponent;
class UVolumeTexture;

namespace planet { class CloudField; struct WeatherClimate; }

/**
 * The sky of each planet from a handful of numbers: its air, its clouds and its weather systems.
 *
 * PlanetCloudMap works out a weather map of the whole planet (fronts, storms, decks, cirrus) at start-up; M_Cloudscape builds
 * clouds from it that look the same from the ground, in the layer and from orbit. A new world needs a row in LookOf(), not code.
 * -PriorSky brings back M_Circulation and the air that went with it.
 */
namespace SpaceCloudscape
{
	/** The new material is in the game and wanted. */
	bool On();
	/** Which of the sky's materials this game lacks, or has from before this code was written; empty if all is well. Warns once in the log. */
	const FString& Lacking();
	UMaterialInterface* Material();
	/** Starts working out this planet's map in the background, or reads it from Saved/. */
	void Prepare(const APlanetActor& World);
	/** Works out the maps of the other worlds in the background, once the one in use is there. Cheap to call every frame. */
	void LookAhead(const APlanetActor& Here);
	/** The finished map, for asking about the weather at a place; null until it is ready. Kept for the length of the game. */
	/** Its weather is still being worked out: no storms, fronts or dust yet. */
	bool IsWaiting(const APlanetActor& World);
	const planet::CloudField* Field(const APlanetActor& World);
	/** How much of the sky over this place is cloud, by the map: 0 none, 1 all. 0 while there is no map. */
	float Overhead(const APlanetActor& World, const FVector& ViewCm);
	/** How much of the ground round this place lies under trees: 0 in the open or high over it, 1 in a wood. Looks at one place in each call. */
	float UnderTrees(const APlanetActor& World, const FVector& ViewCm, bool bAll);

	/** The clouds' broad noise, for others to draw with; null until it is ready. */
	UVolumeTexture* Shape();

	/** Gives the game's own weather the map and the height of the clouds drawn from it. */
	void Tell(planet::WeatherClimate& Region, const APlanetActor& World);

	/** The clock of the weather, s: the time of the game, and in a take as far ahead of it as asked, for a storm to come in while one looks on. */
	double Clock(const UWorld* World);
	/** How far ahead the weather is, and how many times faster than life it goes just now. */
	void RunAhead(double Seconds, double Pace);
	double Pace();

	/** How much of the clouds' shadow is seen in the air itself: beams of sun between them. */
	float Beams();

	/** Does this engine's cloud shadow map look closely where the low clouds are (patch_cloud_steps.py, number 4)? */
	bool CloseShadeSteps();
	/** Does the captured sky, which lights the land, see a closed deck as the picture does (number 5)? */
	bool WholeCapture();
	// Tells the engine how high sun and moon stand over the viewer, for the sky's light on the clouds. (Needs the patched shader.)
	void SetHour(double SunUp, double MoonUp, double AltitudeM);
	// For the comparison takes: another way of tracing until the next call (mode below 0: back to the usual one).
	void Trial(int32 Mode, float StepsTimes);
	// Half the width of the cloud shadow map, km: wide enough for what is in sight from this height, in steps so that it holds still.
	float ShadowReachKm(double AltitudeM);

	/** False leaves the air as it was set. */
	bool FitAir(USkyAtmosphereComponent& Air, const APlanetActor& World);
	void Dress(UVolumetricCloudComponent& Clouds, UMaterialInstanceDynamic& Look, const APlanetActor& World);
	/** Every frame: hands over a map that has just been finished, and keeps the renderer's settings for clouds. */
	void Tick(UVolumetricCloudComponent& Clouds, UMaterialInstanceDynamic& Look, const APlanetActor& World, int32 Quality);
	/** What moves by itself: mist in the low ground near the viewer (thickest round sunrise) and lightning in the storms of the map. */
	void Live(UMaterialInstanceDynamic& Look, const APlanetActor& World, const FVector& ViewCm, double SunDotUp, double Seconds);
	// How much of a downpour it is at the eye (0..1): no sun reaches the air under its cloud.
	void Swallow(UVolumetricCloudComponent& Clouds, const APlanetActor& World, double Pour);
	/** What the veil of rain or snow really hides in this frame, 0 to 1: only that much of the usual haze is left out (SpaceRainSpeed.h). */
	void Veiled(double Opacity);
	// How much of the sky's light comes through the dust at the eye, the same for land, ships and people: 1 without dust. Told by the precipitation.
	void Dusty(double Dust, double Seconds, bool bAtOnce);
	/** Rain and wind at the eye (0..1, m/s): morning mist needs still air. Told by the precipitation. */
	void Stir(double Shower, double Mps, double Seconds, bool bAtOnce);
	float DustLight();
	/** How many stops further the eye may open in the thick of a dust storm by day; 0 without dust. */
	double DustEV();
	/** Every frame, after Live: puts on the dearer material of the great storms where one is near, and takes it off again. ToSun as the sky has it. */
	void Wear(UVolumetricCloudComponent& Clouds, UMaterialInstanceDynamic& Look, const APlanetActor& World, const FVector& ViewCm, const FVector& ToSun);
	/** The air round a great storm lies in its shadow and glows less, so that the storm stands dark behind it. Every frame, after Live. */
	void ShadeAir(USkyAtmosphereComponent& Air, const APlanetActor& World, double AltM);
}
