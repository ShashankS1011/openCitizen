#include "SpaceNightAir.h"

#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/VolumeTexture.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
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
		float GlowPower = .5f, GlowKm = 62.f, GlowWideKm = 2.f;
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

	// As on real worlds the aurora is a faint green oval nearly all the time, seen on the second look. About one hour in eight it wakes up.
	// 0 asleep, 1 at its strongest. (-AuroraStir=0..1 holds it, for a picture.)
	double Stir(const double Seconds, const int32 Place)
	{
		static const double Held = [] { double V = -1.; FParse::Value(FCommandLine::Get(), TEXT("AuroraStir="), V); return V; }();
		if (Held >= 0.) { return FMath::Min(Held, 1.); }
		const double X = FMath::Frac(Seconds / 28800. + .37 + .618 * (Place + 2));
		return SpaceLunar::Ramp(X, 0., .06) * (1. - SpaceLunar::Ramp(X, .07, .14));
	}

	TWeakObjectPtr<AStaticMeshActor> Card, Screen;
	TWeakObjectPtr<UMaterialInstanceDynamic> Paint;
}

bool SpaceNightAir::On()
{
	static const bool bOn = FParse::Param(FCommandLine::Get(), TEXT("NightSide")) && !FParse::Param(FCommandLine::Get(), TEXT("PriorNight"));
	return bOn;
}

bool SpaceNightAir::Hulls()
{
	static const bool bOn = !FParse::Param(FCommandLine::Get(), TEXT("PriorNightHulls"));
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
	// (From high up the whole dark face is seen: a moon behind the world lights none of it.)
	const double Above = FMath::Lerp(SpaceLunar::Ramp(MoonUp, 0., .18), SpaceLunar::Ramp(MoonUp, -.10, .45), Out);
	const double Whole = SpaceLunar::FullMoonLux * Lift(AltM) * Dark * Up;
	const double Share = Above * FMath::Lerp(Phase, SpaceLunar::Ramp(Phase, .16, .60), Out);
	// A thin moon, or none in sight: the light of the other worlds, from away from the sun, so that the dark side keeps its shape.
	// The one takes over from the other by turning the lamp, never by a jump.
	const double Other = Out * .40 * (1. - SpaceLunar::Ramp(Share, .10, .45));
	const FVector Away = (-ToSun + .4 * ToSun.Cross(FVector::ZAxisVector).GetSafeNormal(UE_SMALL_NUMBER, FVector::XAxisVector)).GetSafeNormal();
	M.Toward = (ToMoon * Share + Away * Other).GetSafeNormal(UE_SMALL_NUMBER, Out > 0. ? Away : ToMoon);
	M.Lux += Whole * FMath::Max(Share, Other);
	return M;
}

double SpaceNightAir::FromBelow(const double SunUp, const double AltM, const double RadiusM)
{
	if (!On() || RadiusM <= 0.) { return 1.; }
	const double Reach = .10 + .30 * (1. - RadiusM / (RadiusM + FMath::Max(AltM, 0.))); // part of the day side is seen from beyond its edge
	return FMath::Lerp(SpaceLunar::Ramp(SunUp, -Reach, .15), 1., SpaceLunar::Ramp(AltM, 2. * RadiusM, 6. * RadiusM));
}

bool SpaceNightAir::Stars()
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorStarGain"));
	return Hulls() && !bPrior;
}

double SpaceNightAir::StarGain(const double NightEV, const double AltM)
{
	// (Nine tenths of the way: a night under open sky may have more stars than the window of a ship.)
	return FMath::Pow(2., .9 * FMath::Min(FMath::Lerp(NightEV, 11.8, Space(AltM)) - 11.8, 0.));
}

// The camera moves after these were put down about its last place: at a few hundred metres a second the card stood behind the lens, and the edge of a
// world's shadow lay beside the ship. So both go along once the camera has its place. (-PriorEyeOrder: they stay. SpacePrecipitation.cpp has the same.)
namespace
{
	FVector LaidAt = FVector::ZeroVector;

	void FollowEye(UWorld* Of, ELevelTick, float)
	{
		const APlayerController* PC = Of ? Of->GetFirstPlayerController() : nullptr;
		if (!PC) { return; }
		FVector Eye;
		FRotator Turn;
		PC->GetPlayerViewPoint(Eye, Turn);
		AStaticMeshActor* const Lies = Card.Get();
		if (Lies && Lies->GetWorld() == Of && Lies->GetStaticMeshComponent()->IsVisible())
		{
			const FVector Look = Turn.Vector();
			Lies->SetActorLocationAndRotation(Eye + Look * 60., FRotationMatrix::MakeFromZ(-Look).Rotator());
		}
		AStaticMeshActor* const Dark = Screen.Get();
		if (Dark && Dark->GetWorld() == Of && Dark->GetStaticMeshComponent()->IsVisible() && !LaidAt.IsZero())
		{
			Dark->SetActorLocation(Dark->GetActorLocation() + Eye - LaidAt);
		}
		LaidAt = FVector::ZeroVector; // (once for each time it is put down)
	}

	void Follows()
	{
		static const bool bOnce = [] { if (!FParse::Param(FCommandLine::Get(), TEXT("PriorEyeOrder"))) { FWorldDelegates::OnWorldPostActorTick.AddStatic(&FollowEye); } return true; }();
		(void)bOnce;
	}
}

void SpaceNightAir::Shade(const APlanetActor& World, const FVector& ViewCm, const FVector& Up, const FVector& ToSun, const double AltM)
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorWorldShade"));
	UWorld* Level = World.GetWorld();
	const double RadiusM = World.Terrain().radiusM();
	const FVector Down = -FVector::VectorPlaneProject(Up, ToSun).GetSafeNormal();
	// How far the sun stands under the limb, as an angle.
	const double Deep = RadiusM > 0. ? -FMath::Asin(FMath::Clamp(ToSun.Dot(Up), -1., 1.)) - FMath::Acos(FMath::Clamp(RadiusM / (RadiusM + FMath::Max(AltM, 0.)), 0., 1.)) : -1.;
	const bool bStands = Hulls() && !bPrior && Level && AltM > 18000. && AltM < 7. * RadiusM && Deep > -.02 && !Down.IsNearlyZero();
	if (!bStands)
	{
		if (AStaticMeshActor* Old = Screen.Get()) { Old->GetStaticMeshComponent()->SetVisibility(false); }
		return;
	}
	if (!Screen.IsValid() || Screen->GetWorld() != Level)
	{
		UStaticMesh* Plane = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Plane.Plane"));
		AStaticMeshActor* Made = Plane ? Level->SpawnActor<AStaticMeshActor>() : nullptr;
		if (!Made) { return; }
		UStaticMeshComponent* Body = Made->GetStaticMeshComponent();
		Body->SetMobility(EComponentMobility::Movable);
		Body->SetStaticMesh(Plane);
		Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Body->SetHiddenInGame(true);
		Body->bCastHiddenShadow = true;
		Body->bCastShadowAsTwoSided = true;
		Body->bAffectDynamicIndirectLighting = Body->bAffectDistanceFieldLighting = false;
		Body->bVisibleInReflectionCaptures = Body->bVisibleInRealTimeSkyCaptures = Body->bVisibleInRayTracing = false;
		Body->MarkRenderStateDirty();
		Screen = Made;
	}
	Screen->GetStaticMeshComponent()->SetVisibility(true);
	constexpr double FarCm = 200000., HalfCm = 400000.;
	Screen->SetActorLocationAndRotation(ViewCm + ToSun * FarCm + Down * (HalfCm - FarCm * FMath::Tan(FMath::Clamp(Deep, -.05, 1.))), FRotationMatrix::MakeFromZX(ToSun, Down).Rotator());
	Screen->SetActorScale3D(FVector(2. * HalfCm / 100.)); // (the plane is a metre wide)
	LaidAt = ViewCm;
	Follows();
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
		const double Awake = Stir(SpaceCloudscape::Clock(Level), World.SystemPlace);
		Give(TEXT("Lights"), FVector(L.GlowPower * Same, L.Aurora * Same * FMath::Lerp(.23, .60, Awake), Seconds), Awake);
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
	Follows();
	Tell(*Paint, Above);
}
