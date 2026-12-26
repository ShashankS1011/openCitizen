#pragma once

#include "CoreMinimal.h"
#include "PlanetTypes.h"
#include "SpacePlanetViews.h"

class APlanetActor;

/** Opt-in AutoQA takes of the natural planets: stills from the common camera list, and walks, flights and ascents to film. */
struct FSpacePlanetTake
{
	static bool Is(const int32 Id) { return (Id >= 880 && Id <= 899) || (Id >= 860 && Id <= 879); } // ground, sky

	/** What the camera and the sun should do this frame. */
	struct FShot
	{
		FVector Eye = FVector::ZeroVector, Look = FVector::ForwardVector, Up = FVector::UpVector;
		planet::Vec3d ToSun{0., 0., 1.}; // Unreal world axes as planet axes, unit
		float Fov = 78.f;
	};

	/** The planet this stage starts on (FSpaceSystem index), or INDEX_NONE for an id with nothing in it. */
	static int32 World(int32 Id);
	void Begin(int32 Id);
	int32 WorldNow() const { return Where; }
	/** Time counts from the start of the measured part; before that it is 0 and the first view is held. */
	void Step(const APlanetActor& Land, const FString& ShotDir, double Time, double Dt, FShot& Out);
	bool Done() const { return bDone; }
	bool Finish(const FString& ShotDir, FString& Note);
	bool bLens = false; // the grass has been told which camera to grow for
	bool bRough = false; // filmed before the fine weather map had come in

private:
	bool Conclude(const FString& ShotDir, FString& Note);
	/** -PlanetTour (stage 890 Arden, 893 Kharis): from orbit down to five places, one after the other, and twenty seconds at each. */
	void Tour(const APlanetActor& Land, const FString& ShotDir, double Time, double Dt, FShot& Out);
	int32 Stage = 0, View = 0, Where = INDEX_NONE;
	int32 Jumped = -1;
	double Coarse = 0., CoarseAhead = 0., MissingAhead = 0., Flown = 0., Held = 0., Ready = 0., Smoothed = -1., GpuMs = 0., NearAt = 0., LandAt = 0., SeenAt = 0., SightAt = 0., HerbsAt = 0., WoodAt = 0., WorstLoading = 0.; // seconds until the ground close by, and all of it, was there
	TArray<double> Frames;
	FString Csv;
	FString Missing; // views that were to show dust and had none
	bool bDone = false, bShot = false;
	double Slack = 0.; // the tour: how long it has waited in orbit for the picture
	int32 Taken = 0;   // and the pictures of this landing
};
