#include "SpaceHullShine.h"

#include "Components/DirectionalLightComponent.h"
#include "Components/PrimitiveComponent.h"
#include "Engine/DirectionalLight.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Camera/PlayerCameraManager.h"
#include "GameFramework/PlayerController.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "SpaceBattle.h"
#include "SpaceShip.h"

namespace SpaceHullShine
{
	namespace
	{
		TWeakObjectPtr<ADirectionalLight> Lamp;
		double SinceSweep = 1.;

		/** The third lighting channel is ours; the first two keep what others set. */
		void Take(const AActor& Ship, const bool bOn)
		{
			Ship.ForEachComponent<UPrimitiveComponent>(false, [bOn](UPrimitiveComponent* Part)
			{
				if (Part && static_cast<bool>(Part->LightingChannels.bChannel2) != bOn)
				{
					Part->SetLightingChannels(Part->LightingChannels.bChannel0, Part->LightingChannels.bChannel1, bOn);
				}
			});
		}
	}

	double Whole()
	{
		static const double Share = []
		{
			float Told = 1.f;
			if (FParse::Value(FCommandLine::Get(), TEXT("PlanetShine="), Told)) { return FMath::Clamp(static_cast<double>(Told), 0., 2.); }
			return FParse::Param(FCommandLine::Get(), TEXT("PlanetShine")) ? 1. : 0.;
		}();
		return Share;
	}

	double GroundLux(const double SunLux, const double AltitudeM, const double RadiusM, const double SunUp, const bool bClouds)
	{
		if (RadiusM <= 0. || SunLux <= 0.) { return 0.; }
		const double Size = RadiusM/(RadiusM+FMath::Max(AltitudeM, 0.));
		// The ground lights in from beyond the terminator: from high up, part of the day side is seen from over the night side.
		const double Reach = .10+.30*(1.-Size);
		const double Lit = FMath::Pow(FMath::Clamp((SunUp+Reach)/(1.+Reach), 0., 1.), 1.25);
		return SunLux*(bClouds ? .30 : .12)*Size*Size*Lit;
	}

	void Tick(UWorld& World, const FVector& Up, const FVector& Look, const double SunLux, const double AltitudeM, const double RadiusM,
		const double SunUp, const bool bClouds, const double EyeEV)
	{
		static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorHullShine")) || FParse::Param(FCommandLine::Get(), TEXT("NoFill"));
		if (bPrior) { return; }
		// Low down the sky's own light does most of this; but its lower half is dark, so a hull over sunlit cloud or fields still misses their light.
		const double Clear = FMath::Max(.85*FMath::SmoothStep(60., 700., AltitudeM), FMath::SmoothStep(15000., 60000., AltitudeM));
		if (Clear <= 0. && !Lamp.IsValid()) { return; }
		if (!Lamp.IsValid() || Lamp->GetWorld() != &World)
		{
			Lamp = World.SpawnActor<ADirectionalLight>();
			if (!Lamp.IsValid()) { return; }
			UDirectionalLightComponent* Made = CastChecked<UDirectionalLightComponent>(Lamp->GetLightComponent());
			Made->SetMobility(EComponentMobility::Movable);
			Made->SetIntensity(0.f);
			Made->SetCastShadows(false);
			Made->SetAtmosphereSunLight(false);
			Made->SetIndirectLightingIntensity(0.f);
			Made->SetVolumetricScatteringIntensity(0.f);
			Made->SetForwardShadingPriority(-1);
			Made->SetLightingChannels(false, false, true);
			SinceSweep = 1.;
		}
		UDirectionalLightComponent* Light = CastChecked<UDirectionalLightComponent>(Lamp->GetLightComponent());

		// Ground from below; and from behind the camera a little of the whole sky's light, so that a hull turned
		// away from everything is dark and still a hull. (A camera ship's lamp, as it were.)
		// (With the world's light on everything, a third of it is left here: the soft part from the viewer's side.)
		const double Ground = GroundLux(SunLux, AltitudeM, RadiusM, SunUp, bClouds)*(Whole() > 0. ? FMath::Lerp(1., .33, FMath::SmoothStep(15000., 60000., AltitudeM)) : 1.);
		const double Stars = FMath::Min(SunLux*.05*FMath::SmoothStep(8000., 60000., AltitudeM), 1.4*FMath::Pow(2., FMath::Min(EyeEV, 40.)));
		// In air, the sky all round.
		const double Sky = SunLux*.085*FMath::Clamp(SunUp*2.5+.2, 0., 1.)*(1.-FMath::SmoothStep(12000., 50000., AltitudeM));
		// The ground fills half of all that an upright side sees: a lamp straight below would leave that side black, so it comes a little from the viewer's side too.
		const FVector Level = FVector::VectorPlaneProject(Look, Up).GetSafeNormal();
		// Seen from above, the side that the ground lights is out of sight: one lamp can only serve what is seen, so it swings round behind the viewer.
		const double Below = FMath::SmoothStep(-.75, .2, FVector::DotProduct(Look, Up));
		const FVector Sum = (Up*Ground+Level*(Ground*.46))*FMath::Lerp(.12, 1., Below)+(Look*.94+FVector::CrossProduct(Look, Up)*.3-Up*.2).GetSafeNormal()*Sky+(Look*.86-Up*.28+FVector::CrossProduct(Look, Up)*.34).GetSafeNormal()*Stars;
		const double Lux = Sum.Size()*Clear;
		if (Lux > 1.)
		{
			Lamp->SetActorRotation(Sum.Rotation());
			const float Whole = static_cast<float>(Ground/FMath::Max(Ground+Stars+Sky, 1.));
			Light->SetLightColor(FMath::Lerp(FLinearColor(.66f, .78f, 1.f), bClouds ? FLinearColor(.82f, .91f, 1.f) : FLinearColor(1.f, .97f, .92f), Whole));
		}
		if (FMath::Abs(Light->Intensity-Lux) > FMath::Max(1., Lux*.01)) { Light->SetIntensity(static_cast<float>(Lux)); }

		SinceSweep += World.GetDeltaSeconds();
		if (SinceSweep < .25) { return; }
		SinceSweep = 0.;
		const bool bOn = Clear > 0.;
		for (TActorIterator<ASpaceRaider> It(&World); It; ++It) { Take(**It, bOn); }
		// In space also for an eye that stands outside without being the ship's own camera: somebody afloat, or a film. (It was black there.)
		const APlayerController* Eyes = World.GetFirstPlayerController();
		const APlayerCameraManager* Lens = Eyes ? Eyes->PlayerCameraManager.Get() : nullptr;
		for (TActorIterator<ASpaceShip> It(&World); It; ++It)
		{
			bool bOutside = It->IsThirdPersonCamera();
			if (!bOutside && Lens && AltitudeM > 15000.)
			{
				FVector Middle, Half;
				It->GetActorBounds(true, Middle, Half);
				bOutside = !Half.IsNearlyZero() && !FBox(Middle-Half, Middle+Half).IsInsideOrOn(Lens->GetCameraLocation());
			}
			Take(**It, bOn && bOutside);
		}
	}
}
