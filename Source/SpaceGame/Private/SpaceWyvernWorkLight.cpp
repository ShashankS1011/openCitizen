#include "SpaceWyvernWorkLight.h"

#include "Components/PointLightComponent.h"
#include "Components/SpotLightComponent.h"
#include "HAL/IConsoleManager.h"
#include "SpaceSeatLevel.h"

namespace
{
	TAutoConsoleVariable<float> WyvernWorkLightGain(TEXT("space.WyvernWorkLights"), 1.f,
		TEXT("Short-range spill on Wyvern gear, lift bays, exhaust, map pockets and service panel."));
}

float FSpaceWyvernWorkLight::Gain()
{
	return FMath::Clamp(WyvernWorkLightGain.GetValueOnGameThread(),0.f,2.f);
}

void FSpaceWyvernWorkLight::Build(USceneComponent& Base, const FVector& AtCm, float SourceCm, float ReachCm,
	float StripCm, float StripYawDeg)
{
	auto* Source = NewObject<UPointLightComponent>(Base.GetOwner());
	Source->SetupAttachment(&Base);
	Source->SetMobility(EComponentMobility::Movable);
	Source->SetRelativeLocation(AtCm);
	Source->SetIntensityUnits(ELightUnits::Lumens);
	Source->SetIntensity(0.f);
	Source->SetAttenuationRadius(ReachCm);
	Source->SetSourceRadius(SourceCm);
	Source->SetCastShadows(false);
	Source->SetVisibility(false);
	Source->MaxDrawDistance=5400.f;
	Source->MaxDistanceFadeRange=1750.f;
	if (StripCm>0.f)
	{
		if (StripYawDeg!=0.f)
		{
			Source->SetRelativeRotation(FRotator(0.,StripYawDeg,0.));
			Source->SetIndirectLightingIntensity(.13f);
			Source->SetVolumetricScatteringIntensity(0.f);
		}
		Source->SetSourceLength(StripCm);
		Source->SetSpecularScale(.21f);
		Source->SetAffectTranslucentLighting(false);
		Source->MaxDrawDistance=2450.f;
		Source->MaxDistanceFadeRange=840.f;
	}
	Source->RegisterComponent();
	Lamp=Source;
}

void FSpaceWyvernWorkLight::Focus(USceneComponent& Base, const FVector& AtCm, const FVector& TargetCm, float SourceCm,
	float ReachCm, float InnerDeg, float OuterDeg, float Reflection, float FadeCm)
{
	auto* Source = NewObject<USpotLightComponent>(Base.GetOwner());
	Source->SetupAttachment(&Base);
	Source->SetMobility(EComponentMobility::Movable);
	Source->SetRelativeLocationAndRotation(AtCm,(TargetCm-AtCm).Rotation());
	Source->SetOuterConeAngle(OuterDeg);
	Source->SetInnerConeAngle(InnerDeg);
	Source->SetIntensityUnits(ELightUnits::Lumens);
	Source->SetIntensity(0.f);
	Source->SetAttenuationRadius(ReachCm);
	Source->SetSourceRadius(SourceCm);
	Source->SetSpecularScale(Reflection);
	Source->SetIndirectLightingIntensity(.27f);
	Source->SetVolumetricScatteringIntensity(0.f);
	Source->SetAffectTranslucentLighting(false);
	Source->SetCastShadows(false);
	Source->SetVisibility(false);
	Source->MaxDrawDistance=FadeCm;
	Source->MaxDistanceFadeRange=FadeCm*.387f;
	Source->RegisterComponent();
	Lamp=Source;
}

void FSpaceWyvernWorkLight::Set(const FLinearColor& Color, const float Lumens)
{
	auto* Source=Lamp.Get();
	if (!Source) { return; }
	const float Value=Lumens*Gain();
	if (Value<24.f)
	{
		if (Flux>0.f) { Source->SetVisibility(false); Flux=0.f; }
		return;
	}
	if (!Color.Equals(Tint,.011f)) { Tint=Color; Source->SetLightColor(Tint); }
	const int32 Down = FSpaceSeatLevel::Step();
	if (Flux<=0.f || FMath::Abs(Flux-Value)>38.f || Down!=Night)
	{
		Night = Down;
		Source->SetIntensity(Value*FSpaceSeatLevel::Share());
		if (Flux<=0.f) { Source->SetVisibility(true); }
		Flux=Value;
	}
}

void FSpaceWyvernWorkLight::Remove()
{
	if (Lamp.IsValid()) { Lamp->DestroyComponent(); }
	Lamp.Reset();
	Flux=0.f;
}
