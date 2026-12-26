#pragma once

#include "CoreMinimal.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "GameFramework/Actor.h"
#include "SpaceSeatLevel.h"
#include "Materials/MaterialInstanceDynamic.h"

/**
 * What glows in the three machines of the armoured Wyvern's cabin (wyvern3_machines.py): the power plant's core a cold blue-white that
 * follows the engines, the sight glass of the cooling dim, the ring of the shield steady when it is full and slowly pulsing while it charges.
 * The fire of the engines (the paint "Burn") goes with
 * them. A hull without these paints has none of it.
 */
struct FWyvernCores
{
	void Find(UStaticMeshComponent& Hull)
	{
		static const FName Names[] = {TEXT("MI_Wy3_Power"), TEXT("MI_Wy3_Coolant"), TEXT("MI_Wy3_Shield"), TEXT("MI_Wy3_Burn")};
		for (int32 Slot = 0; Slot < Hull.GetNumMaterials(); ++Slot)
		{
			const UMaterialInterface* Look = Hull.GetMaterial(Slot);
			for (int32 I = 0; Look && I < Count; ++I)
			{
				if (Look->GetFName() == Names[I]) { Lit[I] = Hull.CreateDynamicMaterialInstance(Slot); Sent[I] = -1.f; break; }
			}
		}
		if (!Lit[Burn].IsValid()) { return; }
		// What the fire throws on the hoops of the throat: brightest beside it, gone before the petals. (No shadows: whatever lies outside turns its back.)
		for (int32 Side = 0; Side < 2; ++Side)
		{
			auto* Lamp = NewObject<UPointLightComponent>(Hull.GetOwner());
			Lamp->SetupAttachment(&Hull);
			Lamp->SetMobility(EComponentMobility::Movable);
			Lamp->SetRelativeLocation(FVector(DepthCm, Side ? AcrossCm : -AcrossCm, HighCm));
			Lamp->SetIntensityUnits(ELightUnits::Lumens);
			Lamp->SetIntensity(0.f);
			Lamp->SetLightColor(FLinearColor(.30f, .66f, 1.f));
			Lamp->SetAttenuationRadius(230.f);
			Lamp->SetSourceRadius(26.f);
			Lamp->SetCastShadows(false);
			Lamp->SetSpecularScale(.4f);
			Lamp->SetVolumetricScatteringIntensity(0.f);
			Lamp->bAffectReflection = false;
			Lamp->MaxDrawDistance = 14000.f;
			Lamp->MaxDistanceFadeRange = 4000.f;
			Lamp->SetVisibility(false);
			Lamp->RegisterComponent();
			Throat[Side] = Lamp;
		}
	}

	/** Another ship takes this hull's place: the lamps in the throats go with the old one. */
	void Douse()
	{
		for (auto& Each : Throat)
		{
			if (UPointLightComponent* Lamp = Each.Get()) { Lamp->DestroyComponent(); }
			Each.Reset();
		}
	}

	/** Charge: 0 to 1, or nothing with the shield switched off. Drive: how bright the main engines burn, in cd/m2. */
	void Tick(const double Dt, const bool bPower, const double Work, const double Charge, const double Drive)
	{
		Beat = FMath::Fmod(Beat+Dt/3.6, 1.);
		const double Pulse = .5-.5*FMath::Cos(2.*UE_DOUBLE_PI*Beat);
		const double Ring = Charge <= 0. ? 0. : Charge < .999 ? .22+.95*Pulse : .85;
		// (In candela to the square metre, beside a cabin's lamps of 850.)
		static const double Gain = [] { float G = 200.f; FParse::Value(FCommandLine::Get(), TEXT("CoreGain="), G); return static_cast<double>(G); }();
		const double Now[Count] = {1.35+.45*FMath::Clamp(Work, 0., 1.), .40, 1.3*Ring, Drive/Gain};
		for (int32 I = 0; I < Count; ++I)
		{
			const float Level = bPower ? static_cast<float>(Gain*FMath::RoundToDouble(Now[I]*64.)/64.) : 0.f;
			if (Level == Sent[I]) { continue; }
			if (UMaterialInstanceDynamic* Core = Lit[I].Get()) { Core->SetScalarParameterValue(TEXT("EmissiveStrength"), Level); Sent[I] = Level; }
		}
		const float Lumens = bPower ? static_cast<float>(Drive*2.6)*FSpaceSeatLevel::Afar() : 0.f;
		for (const auto& Each : Throat)
		{
			UPointLightComponent* Lamp = Each.Get();
			if (!Lamp) { continue; }
			if (Lamp->IsVisible() != (Lumens > 20.f)) { Lamp->SetVisibility(Lumens > 20.f); }
			if (Lumens > 20.f && FMath::Abs(Lamp->Intensity-Lumens) > .03f*Lumens) { Lamp->SetIntensity(Lumens); }
		}
	}

private:
	static constexpr int32 Count = 4, Burn = 3;
	static constexpr double DepthCm = -845., AcrossCm = 405., HighCm = 150.;	// wyvern2_hull.NOZZLE, half a metre behind its fire
	TWeakObjectPtr<UPointLightComponent> Throat[2];
	TWeakObjectPtr<UMaterialInstanceDynamic> Lit[Count];
	float Sent[Count] = {-1.f, -1.f, -1.f, -1.f};
	double Beat = 0.;
};
