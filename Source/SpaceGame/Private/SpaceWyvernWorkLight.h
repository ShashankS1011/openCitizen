#pragma once

#include "CoreMinimal.h"

class UPointLightComponent;
class USceneComponent;

// Short-range light spill on the player vessel. Interior strips are
// baffled to keep the reflection off pressure glass and polished dials.
struct FSpaceWyvernWorkLight
{
	void Build(USceneComponent& Base, const FVector& AtCm, float SourceCm, float ReachCm,
		float StripCm = 0.f, float StripYawDeg = 0.f);
	void Focus(USceneComponent& Base, const FVector& AtCm, const FVector& TargetCm, float SourceCm,
		float ReachCm, float InnerDeg, float OuterDeg, float Reflection, float FadeCm=1330.f);
	void Set(const FLinearColor& Color, float Lumens);
	void Remove();
	float Output() const { return Flux; }
	static float Gain();
private:
	TWeakObjectPtr<UPointLightComponent> Lamp;
	FLinearColor Tint = FLinearColor::White;
	float Flux = 0.f;
	int32 Night = 0;	// how far it is turned down, in tenths of a stop
};
