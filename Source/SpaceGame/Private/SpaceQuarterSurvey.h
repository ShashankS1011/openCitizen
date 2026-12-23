#pragma once

#include "CoreMinimal.h"

class ASpaceSite;

namespace SpaceQuarterSurvey
{
	struct FView
	{
		FVector Eye = FVector::ZeroVector;
		FVector Target = FVector::ZeroVector;
		int32 Block = -1;
		float Fov = 75.f;
		double Ground = -1.;
		double TravelMetres = 0.;
		double PathMetres = 0.;
	};

	inline bool IsDistrictShot(int32 Id) { return Id >= 564 && Id <= 579; }
	inline bool IsShot(int32 Id) { return (Id >= 496 && Id <= 499) || (Id >= 504 && Id <= 563) || IsDistrictShot(Id); }
	bool Moving();
	FView View(int32 Id, double Seconds);
	bool Verify(const ASpaceSite& Site, int32 Id, double Seconds, const FVector& Eye,
		const FVector& Forward, float Fov, bool bRequested, FString& Note);
}
