#pragma once

#include "CoreMinimal.h"
#include "SpaceMedinaServiceTake.h"

class ASpaceCharacter;
class ASpaceSite;

// Each ground-floor test starts in the alley. The measured character walks
// through the public door without bypassing sweeps or moving the camera.
struct FSpaceMedinaTake
{
	static constexpr int32 First = 74;
	static constexpr int32 Last = 84;
	static constexpr int32 FirstGallery = 98;
	static constexpr int32 LastGallery = 101;
	static bool IsService(int32 Id) { return (Id >= 133 && Id <= 139) || Id == 230 || Id == 231; }
	static bool IsScenario(int32 Id)
	{
		return (Id >= First && Id <= Last) || (Id >= FirstGallery && Id <= LastGallery) || IsService(Id);
	}

	FSpaceMedinaServiceTake Service;
	bool Begin(int32 Scenario, ASpaceSite& Town, FVector& OutEntry, FVector& OutFacing, FString& Note);
	void Walk(ASpaceCharacter& Walker, double Time, const FString& Shots, double DeltaSeconds);
	bool Finish(ASpaceCharacter& Walker, FString& Note) const;

private:
	bool bService = false;
	TWeakObjectPtr<ASpaceSite> Site;
	FString Building;
	FVector Goal = FVector::ZeroVector;
	FVector Entry = FVector::ZeroVector;
	FVector Heading = FVector::ForwardVector;
	bool bUpperFloor = false;
	bool bMoved = false;
	bool bArrived = false;
	double LookPitchRad = 0.;
	TArray<FVector> Waypoints;
	int32 NextPoint = 0;
	double LookYawRad = 0.;
	double PeakHeightCm = 0.;
	double WorstDropCm = 0.;
	double StartTime = 0.;
	double NextProbe = 0.;
	int32 LastLeg = INDEX_NONE;
};
