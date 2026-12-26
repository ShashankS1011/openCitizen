#include "SpaceIntakeLight.h"

#include "Components/DirectionalLightComponent.h"
#include "Components/SpotLightComponent.h"
#include "Engine/DirectionalLight.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "PlanetActor.h"
#include "SpaceEyeReading.h"
#include "SpaceShip.h"

namespace
{
	/** Under the upper lip, in the ship's metres (ahead, starboard, up); how far it reaches, and its strength at noon. */
	struct FMouth { const TCHAR* Kind; FVector AtM; float ReachM, Lumens; };
	const FMouth Mouths[] = {
		{TEXT("wyvern_v7"), {4.10, -4.05, 1.98}, 3.6f, 60000.f}, {TEXT("wyvern_v7"), {4.10, 4.05, 1.98}, 3.6f, 60000.f},
		{TEXT("shrike_v7"), {1.80, -1.49, .08}, 2.f, 14000.f}, {TEXT("shrike_v7"), {1.80, 1.49, .08}, 2.f, 14000.f},
		{TEXT("kestrel_v7"), {4.90, -5.70, 1.34}, 2.6f, 26000.f}, {TEXT("kestrel_v7"), {6.70, 6.87, 1.34}, 2.6f, 26000.f}};

	struct FLit { FString Kind; TArray<TWeakObjectPtr<USpotLightComponent>> Lamps; float Told = 0.f; };
	TMap<TWeakObjectPtr<ASpaceShip>, FLit> Ships;
	TWeakObjectPtr<UDirectionalLightComponent> Sun;

	double Daylight(const ASpaceShip& Ship)
	{
		if (!Sun.IsValid())
		{
			for (TActorIterator<ADirectionalLight> It(Ship.GetWorld()); It; ++It)
			{
				auto* Beam = Cast<UDirectionalLightComponent>(It->GetLightComponent());
				if (Beam && Beam->IsUsedAsAtmosphereSunLight()) { Sun = Beam; break; }
			}
		}
		if (!Sun.IsValid() || !Sun->IsVisible() || Sun->Intensity < 1.f) { return 0.; }
		const APlanetActor* World = Ship.Body();
		const FVector Up = IsValid(World) ? World->UpAt(Ship.GetActorLocation()) : Ship.GetActorUpVector();
		return FMath::SmoothStep(-.02, .3, (-Sun->GetForwardVector()).Dot(Up));
	}
}

void FSpaceIntakeLight::Tick(ASpaceShip& Ship)
{
	static const bool bOn = FParse::Param(FCommandLine::Get(), TEXT("IntakeLight"));
	if (!bOn) { return; }
	static const float Gain = [] { float G = 1.f; FParse::Value(FCommandLine::Get(), TEXT("IntakeGain="), G); return FMath::Clamp(G, 0.f, 8.f); }();
	FLit* Lit = Ships.Find(&Ship);
	const APlayerController* Player = Ship.GetWorld()->GetFirstPlayerController();
	FVector Eye = Ship.GetActorLocation();
	FRotator Way;
	if (Player) { Player->GetPlayerViewPoint(Eye, Way); }
	const bool bNear = !Ship.IsHidden() && FVector::DistSquared(Eye, Ship.GetActorLocation()) < FMath::Square(9000.);
	if (!Lit && !bNear) { return; }
	const FString& Kind = Ship.Class().Id;
	if (!Lit || Lit->Kind != Kind)
	{
		if (Lit) { for (const auto& Lamp : Lit->Lamps) { if (Lamp.IsValid()) { Lamp->DestroyComponent(); } } }
		for (auto It = Ships.CreateIterator(); It; ++It) { if (!It.Key().IsValid()) { It.RemoveCurrent(); } }
		Lit = &Ships.Add(&Ship, FLit{Kind});
		for (const FMouth& Mouth : Mouths)
		{
			if (Kind != Mouth.Kind) { continue; }
			auto* Lamp = NewObject<USpotLightComponent>(&Ship);
			Lamp->SetupAttachment(Ship.GetRootComponent());
			Lamp->SetWorldLocation(Ship.FromShipM(Mouth.AtM));
			Lamp->SetRelativeRotation(FVector(-.9, 0., -.35).Rotation());
			Lamp->SetIntensityUnits(ELightUnits::Lumens);
			Lamp->SetIntensity(0.f);
			Lamp->SetAttenuationRadius(Mouth.ReachM*100.f);
			Lamp->SetSourceRadius(18.f);
			Lamp->SetSoftSourceRadius(40.f);
			Lamp->SetInnerConeAngle(30.f);
			Lamp->SetOuterConeAngle(76.f);
			Lamp->SetLightColor(FLinearColor(.93f, .96f, 1.f));
			Lamp->SetSpecularScale(.5f);
			Lamp->SetVolumetricScatteringIntensity(0.f);
			Lamp->SetIndirectLightingIntensity(.5f);
			// (With shadows, or it would come out through the cowl onto the wing.)
			Lamp->SetCastShadows(true);
			Lamp->SetVisibility(false);
			Lamp->MaxDrawDistance = 8000.f;
			Lamp->MaxDistanceFadeRange = 2500.f;
			Lamp->RegisterComponent();
			Lit->Lamps.Add(Lamp);
		}
	}
	// In a hangar or a shaded street the eye stands wider open than under the sky: there it takes as much less.
	FSpaceEyeReading::Begin();
	const double Stops = FSpaceEyeReading::Stops()-FSpaceEyeReading::Opened;
	const float Share = !bNear ? 0.f : static_cast<float>(Gain*Daylight(Ship)*(Stops < -25. ? 1. : FMath::Exp2(-FMath::Max(Stops+13.1, 0.))));
	if (FMath::Abs(Share-Lit->Told) < .02f*FMath::Max(Lit->Told, .01f)) { return; }
	// (Slowly: a turn of the head out of the shade must not make it flicker.)
	Lit->Told = FMath::Abs(Share-Lit->Told) < .01f ? Share : FMath::Lerp(Lit->Told, Share, FMath::Min(FApp::GetDeltaTime()*2., 1.));
	int32 Now = 0;
	for (const FMouth& Mouth : Mouths)
	{
		if (Kind != Mouth.Kind || !Lit->Lamps.IsValidIndex(Now)) { continue; }
		if (auto* Lamp = Lit->Lamps[Now++].Get())
		{
			const float Lumens = Lit->Told*Mouth.Lumens;
			if (Lamp->IsVisible() != (Lumens > 5.f)) { Lamp->SetVisibility(Lumens > 5.f); }
			if (Lumens > 5.f) { Lamp->SetIntensity(Lumens); }
		}
	}
}
