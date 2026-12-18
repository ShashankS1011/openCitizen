#pragma once

#include "CoreMinimal.h"

class ASpaceCharacter;
class ASpaceSite;
class ACameraActor;

/** Opt-in AutoQA takes of the live player rig. Measurements use the fixed local
 * frame at the start of each take, so a foot in contact should stay stationary. */
struct FSpaceMotionTake
{
	static bool IsScenario(int32 Id) { return (Id >= 68 && Id <= 73) || (Id >= 86 && Id <= 88) || IsStride(Id); }
	static bool IsStride(int32 Id) { return Id >= 232 && Id <= 239; }
	static bool FirstPerson(int32 Id) { return Id == 235 || Id == 239; }
	static bool FlightOfSteps(int32 Id) { return Id >= 236 && Id <= 239; }

	void Start(int32 Scenario, const FVector& Floor, const FVector& Forward, const FVector& Up);
	void BeginSteps(int32 Scenario, ASpaceSite& City, FVector& Floor, FVector& Facing);
	void Step(int32 Scenario, ASpaceCharacter& Walker, ACameraActor& Camera, const FString& ShotDir,
		double Time, double Dt, double Duration);
	bool Finish(int32 Scenario, const FString& ShotDir, FString& Note) const;

private:
	FTransform Base = FTransform::Identity;
	FString Csv;
	double RootDistanceCm = 0.;
	double ElapsedAir = 0.;
	double PeakJumpCm = 0.;
	double LowHipCm = 1000.;
	double HighHipCm = -1000.;
	double MinSpan = 1000.;
	double MaxSpan = -1000.;
	int32 Frames = 0;
	int32 RealBaseFrames = 0;
	int32 MatchingFrames = 0;
	int32 StillNumber = 0;
	int32 MaxStills = 0;
	bool bGlance = false;
	bool bGlanceRequested = false;
	bool bWasFixed = false;
	bool bUseFixedRate = false;
	float PreviousRate = 0.f;
	double PreviousStep = 0.;
	int32 ActionIndex = 0;
	FVector FirstRoot = FVector::ZeroVector;
	FVector Delta = FVector::ZeroVector;
	double PeakYaw = 0.;
	double PeakSpeed = 0.;
	double LastSpeed = 0.;
	int32 FootingFrames = 0;
	int32 FloorHits = 0;
	int32 EyeFrames = 0;
	bool bSawCrouch = false;
	bool bSawLanding = false;
	bool bRaised = false;
	bool bFinite = true;
};

