#pragma once

#include "SceneView.h"
#include "SceneViewExtension.h"

// What the automatic exposure really settled on, for -TraceExposure and the lamps round a seat (SpaceSeatLevel.h): the limits alone do not say where between them the eye stands.
class FSpaceEyeReading final : public FSceneViewExtensionBase
{
public:
	FSpaceEyeReading(const FAutoRegister& Register) : FSceneViewExtensionBase(Register) {}
	virtual void SetupViewFamily(FSceneViewFamily&) override {}
	virtual void BeginRenderViewFamily(FSceneViewFamily&) override {}
	virtual void SetupView(FSceneViewFamily&, FSceneView& View) override
	{
		if (View.bIsSceneCapture || View.bIsReflectionCapture) { return; }   // (a portrait's camera has an eye of its own)
		Exposure = View.GetLastEyeAdaptationExposure();
		Mean = View.GetLastAverageSceneLuminance();
	}
	static void Begin()
	{
		static TSharedPtr<FSpaceEyeReading, ESPMode::ThreadSafe> Eye;
		if (!Eye) { Eye = FSceneViewExtensions::NewExtension<FSpaceEyeReading>(); }
	}
	// In stops: up is a brighter picture, and up is a brighter scene.
	static double Stops() { return FMath::Log2(FMath::Max(Exposure, 1.e-9f)); }
	static double Scene() { return FMath::Log2(FMath::Max(Mean, 1.e-9f)); }
	// Stops the eye has opened by itself in a shaded street (SpaceGameMode.cpp). Whoever sets lamps by Stops() takes these off first: else the
	// lamps go down, the picture darkens and the eye opens further.
	inline static double Opened = 0.;

private:
	inline static float Exposure = 0.f, Mean = 0.f;
};
