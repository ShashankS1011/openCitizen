#include "SpaceNightAir.h"

#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/VolumeTexture.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/CommandLine.h"
#include "Misc/PackageName.h"
#include "Misc/Parse.h"
#include "PlanetActor.h"
#include "PlanetUnreal.h"
#include "SpaceCloudscape.h"
#include "SpaceLunar.h"

namespace
{
	struct FNightLook
	{
		// Of the line of airglow: its colour and strength, its height and half its width.
		FLinearColor Glow = FLinearColor(.42f, .90f, .36f);
		float GlowPower = .8f, GlowKm = 62.f, GlowWideKm = 2.6f;
		// Of the aurora: strength (0 where no field leads it to the poles), the foot of the curtains and how high they stand.
		float Aurora = 0.f, FootKm = 70.f, TallKm = 26.f;
		FLinearColor Fire = FLinearColor(.17f, 1.f, .43f), Crown = FLinearColor(.62f, .12f, .38f);
	};

	FNightLook NightLookOf(const APlanetActor& World)
	{
		FNightLook L;
		switch (World.Visual().Archetype)
		{
		case EPlanetArchetype::Earthlike: L.Aurora = 70.f; break;
		case EPlanetArchetype::Alpine: L.Aurora = 95.f; break;
		case EPlanetArchetype::Ocean: L.Aurora = 40.f; L.Glow = FLinearColor(.30f, .86f, .62f); break;
		case EPlanetArchetype::Desert: L.Glow = FLinearColor(1.f, .58f, .20f); break; // sodium
		case EPlanetArchetype::Toxic: L.Glow = FLinearColor(.80f, .85f, .22f); break;
		case EPlanetArchetype::Volcanic: L.Glow = FLinearColor(1.f, .40f, .24f); L.Aurora = 25.f; L.Fire = FLinearColor(.95f, .22f, .30f); L.Crown = FLinearColor(.40f, .16f, .80f); break;
		default: break;
		}
		return L;
	}

	double Space(const double AltM) { return SpaceLunar::Ramp(AltM, 20000., 60000.); } // (the exposure's own climb)

	TWeakObjectPtr<AStaticMeshActor> Card;
	TWeakObjectPtr<UMaterialInstanceDynamic> Paint;
}

bool SpaceNightAir::On()
{
	static const bool bOn = FParse::Param(FCommandLine::Get(), TEXT("NightSide")) && !FParse::Param(FCommandLine::Get(), TEXT("PriorNight"));
	return bOn;
}

double SpaceNightAir::Lift(const double AltM)
{
	return !On() ? 1. : FMath::Pow(2., 7. * Space(AltM));
}

SpaceNightAir::FMoon SpaceNightAir::Moon(const double LowLux, const FVector& ToMoon, const FVector& ToSun, const double MoonUp, const double SunUp, const double AltM)
{
	FMoon M;
	M.Toward = ToMoon;
	M.Lux = LowLux;
	const double Up = SpaceLunar::Ramp(AltM, 750., 9000.), Out = Space(AltM);
	if (!On() || Up <= 0.) { return M; }
	// Low down it is night when the sun is under the viewer's horizon; from high up the dark side shows long before that.
	const double Dark = 1. - SpaceLunar::Ramp(SunUp, FMath::Lerp(-.085, .55, Out), FMath::Lerp(.03, .80, Out));
	const double Phase = ToMoon.IsNearlyZero() ? 0. : SpaceLunar::Phase(-ToMoon.Dot(ToSun));
	const double Above = FMath::Lerp(SpaceLunar::Ramp(MoonUp, 0., .18), 1., Out);
	const double Whole = SpaceLunar::FullMoonLux * Lift(AltM) * Dark * Up;
	M.Lux += Whole * Above * FMath::Lerp(Phase, SpaceLunar::Ramp(Phase, .16, .60), Out);
	// A new moon, or none: the light of the other worlds, from away from the sun, so that the dark side keeps its shape.
	const double Other = Whole * Out * .40 * (1. - SpaceLunar::Ramp(Phase, .10, .24));
	if (Other > M.Lux)
	{
		M.Toward = (-ToSun + .8 * ToSun.Cross(FVector::ZAxisVector).GetSafeNormal(UE_SMALL_NUMBER, FVector::XAxisVector)).GetSafeNormal();
		M.Lux = Other;
	}
	return M;
}

void SpaceNightAir::Show(const APlanetActor& World, const FVector& ViewCm, const FVector& Ahead, const FVector& ToSun, const double AltM, UMaterialInstanceDynamic* Dome)
{
	UWorld* Level = World.GetWorld();
	const double RadiusM = World.Terrain().radiusM(), Above = SpaceLunar::Ramp(AltM, 14000., 30000.);
	UVolumeTexture* Noise = SpaceCloudscape::Shape();
	const bool bAny = On() && Level && FApp::CanEverRender() && Noise && World.Visual().Atmo.bHasAtmosphere;
	const FNightLook L = NightLookOf(World);
	auto Tell = [&](UMaterialInstanceDynamic& To, const double Share)
	{
		const FVector Eye = (ViewCm - World.GetActorLocation()) * 1.e-5;
		const double Seconds = FMath::Fmod(SpaceCloudscape::Clock(Level), 36000.), Same = Share * Lift(AltM) / Lift(1.e6);
		auto Give = [&To](const TCHAR* Name, const FVector& V, const double W = 0.) { To.SetVectorParameterValue(Name, FLinearColor(static_cast<float>(V.X), static_cast<float>(V.Y), static_cast<float>(V.Z), static_cast<float>(W))); };
		To.SetTextureParameterValue(TEXT("ShapeMap"), Noise);
		Give(TEXT("EyeKm"), Eye, RadiusM * .001);
		Give(TEXT("SunDir"), ToSun);
		Give(TEXT("Pole"), PlanetUnreal::Direction(planet::normalized(planet::Vec3d(.157, .05, 1.))));
		Give(TEXT("Lights"), FVector(L.GlowPower * Same, L.Aurora * Same, Seconds), .5 + .35 * FMath::Sin(Seconds * .0021) + .15 * FMath::Sin(Seconds * .0093));
		Give(TEXT("Layer"), FVector(L.GlowKm, L.GlowWideKm, L.FootKm), L.TallKm);
		To.SetVectorParameterValue(TEXT("GlowTint"), L.Glow);
		To.SetVectorParameterValue(TEXT("FireTint"), L.Fire);
		To.SetVectorParameterValue(TEXT("CrownTint"), L.Crown);
	};

	static bool bDomeLit = false;
	// (By day nothing of it is seen: the dome is then left without it, which costs nothing.)
	const bool bDome = bAny && Dome && Above < 1. && ToSun.Dot((ViewCm - World.GetActorLocation()).GetSafeNormal()) < .15;
	if (bDome) { Tell(*Dome, 1. - Above); bDomeLit = true; }
	else if (Dome && bDomeLit) { Dome->SetVectorParameterValue(TEXT("Lights"), FLinearColor(0.f, 0.f, 0.f, .5f)); bDomeLit = false; }

	if (!bAny || Above <= 0. || AltM > 7. * RadiusM)
	{
		if (AStaticMeshActor* Old = Card.Get()) { Old->GetStaticMeshComponent()->SetVisibility(false); }
		return;
	}
	if (!Card.IsValid() || !Paint.IsValid())
	{
		static bool bTold = false;
		UMaterialInterface* Look = FPackageName::DoesPackageExist(TEXT("/Game/Planet/M_NightAir")) ? LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Planet/M_NightAir.M_NightAir")) : nullptr;
		UStaticMesh* Plane = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Plane.Plane"));
		if (!Look || !Plane)
		{
			if (!bTold) { bTold = true; UE_LOG(LogTemp, Display, TEXT("[Weather] no light over the night side: M_NightAir is not in this game")); }
			return;
		}
		if (AStaticMeshActor* Old = Card.Get()) { Old->Destroy(); }
		AStaticMeshActor* Made = Level->SpawnActor<AStaticMeshActor>();
		if (!Made) { return; }
		UStaticMeshComponent* Body = Made->GetStaticMeshComponent();
		Body->SetMobility(EComponentMobility::Movable);
		Body->SetStaticMesh(Plane);
		Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Body->SetCastShadow(false);
		Body->bVisibleInReflectionCaptures = Body->bVisibleInRealTimeSkyCaptures = false;
		Body->SetTranslucentSortPriority(-50); // behind anything else one looks through
		Paint = Body->CreateDynamicMaterialInstance(0, Look);
		Card = Made;
	}
	Card->GetStaticMeshComponent()->SetVisibility(true);
	// A card over the whole view; the material looks past it.
	Card->SetActorLocationAndRotation(ViewCm + Ahead * 60., FRotationMatrix::MakeFromZ(-Ahead).Rotator());
	Card->SetActorScale3D(FVector(9.));
	Tell(*Paint, Above);
}
