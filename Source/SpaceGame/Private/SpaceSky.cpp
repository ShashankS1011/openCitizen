#include "SpaceSky.h"

#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Engine/Texture2D.h"
#include "Misc/CommandLine.h"
#include "Misc/PackageName.h"
#include "Misc/Parse.h"
#include "PlanetUnreal.h"
#include "SpaceNightAir.h"
#include "SpaceSystem.h"

namespace
{
	// The dome of stars is this far from the camera: outside the sun, wherever the camera goes.
	constexpr double DomeRadiusCm = 3.0e13;
	// The glow round the sun, and its glare, are drawn on a card this many sun-widths across (the material expects sixty).
	constexpr double CoronaWidths = 60.0;

	void Distant(UStaticMeshComponent* Mesh);

	UStaticMeshComponent* Body(AActor* Owner, USceneComponent* Root, const TCHAR* Name)
	{
		UStaticMeshComponent* Mesh = Owner->CreateDefaultSubobject<UStaticMeshComponent>(Name);
		Mesh->SetupAttachment(Root);
		Distant(Mesh);
		return Mesh;
	}

	void Distant(UStaticMeshComponent* Mesh)
	{
		Mesh->SetMobility(EComponentMobility::Movable);
		Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Mesh->SetCastShadow(false);
		Mesh->bAffectDynamicIndirectLighting = false;
		Mesh->bAffectDistanceFieldLighting = false;
		Mesh->SetCanEverAffectNavigation(false);
		// These are so large and far that the usual "is it on screen?" sums are not to be trusted.
		Mesh->bNeverDistanceCull = true;
		Mesh->SetBoundsScale(4.f);
	}

	// The giant's rings reach from this many of its radii to this many (the material expects the same).
	constexpr double RingInner = 1.25;
	constexpr double RingOuter = 2.3;
}

ASpaceSky::ASpaceSky()
{
	PrimaryActorTick.bCanEverTick = false;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	Root->SetMobility(EComponentMobility::Movable);
	SetRootComponent(Root);
	Dome = Body(this, Root, TEXT("Dome"));
	SunBody = Body(this, Root, TEXT("Sun"));
	Corona = Body(this, Root, TEXT("Corona"));
	Corona->SetTranslucentSortPriority(-10);
}

void ASpaceSky::Build()
{
	UStaticMesh* Sphere = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Space/SM_sphere.SM_sphere"));
	UStaticMesh* Card = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Plane.Plane"));
	// (The same dome with the aurora in it, where it has been built.)
	UMaterialInterface* Stars = SpaceNightAir::On() && FPackageName::DoesPackageExist(TEXT("/Game/Planet/M_StarsNight"))
		? LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Planet/M_StarsNight.M_StarsNight")) : nullptr;
	if (!Stars) { Stars = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Space/M_Stars.M_Stars")); }
	UMaterialInterface* Sun = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Space/M_Sun.M_Sun"));
	UMaterialInterface* Glow = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Space/M_Corona.M_Corona"));
	if (!Sphere || !Card || !Stars || !Sun || !Glow)
	{
		UE_LOG(LogTemp, Error, TEXT("Sky: /Game/Space is missing; run Tools/ue.py content"));
		return;
	}
	Dome->SetStaticMesh(Sphere);
	SunBody->SetStaticMesh(Sphere);
	Corona->SetStaticMesh(Card);
	StarLook = UMaterialInstanceDynamic::Create(Stars, this);
	SunLook = UMaterialInstanceDynamic::Create(Sun, this);
	CoronaLook = UMaterialInstanceDynamic::Create(Glow, this);
	Dome->SetMaterial(0, StarLook);
	SunBody->SetMaterial(0, SunLook);
	Corona->SetMaterial(0, CoronaLook);
}

void ASpaceSky::Update(const FVector& CameraCm, const FVector& SunCm, const double StarShow, const double Warp, const FVector& Ahead,
	const double SunShown)
{
	if (!StarLook)
	{
		return;
	}
	// The sphere mesh is a metre in radius; the card a metre square.
	Dome->SetWorldLocation(CameraCm);
	Dome->SetWorldScale3D(FVector(DomeRadiusCm / 100.0));
	// The camera is exposed for a sunlit planet, to which real starlight is nothing; these are
	// far brighter than real stars so that they show.
	StarLook->SetScalarParameterValue(TEXT("Brightness"), static_cast<float>(2500.0 * FMath::Clamp(StarShow, 0.0, 1.0) * (1.0 + 2.0 * Warp)));
	StarLook->SetScalarParameterValue(TEXT("Warp"), static_cast<float>(Warp));
	StarLook->SetVectorParameterValue(TEXT("Ahead"), FLinearColor(Ahead.GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector)));

	const double SunRadiusCm = SunRadiusM * 100.0;
	SunBody->SetWorldLocation(SunCm);
	SunBody->SetWorldScale3D(FVector(SunRadiusCm / 100.0));
	const FVector ToCamera = CameraCm - SunCm;
	const double Distance = FMath::Max(ToCamera.Size(), SunRadiusCm * 1.01);
	Corona->SetWorldLocationAndRotation(SunCm, FRotationMatrix::MakeFromZ(ToCamera.GetSafeNormal()).Rotator());
	Corona->SetWorldScale3D(FVector(CoronaWidths * 2.0 * SunRadiusCm / 100.0));

	// From the planet the sun is a few picture elements of pure glare. Close to, a camera would
	// be stopped right down to see its surface: the nearer, the dimmer it is drawn.
	const double Near = FMath::Clamp((SunRadiusCm / Distance - 0.01) / 0.12, 0.0, 1.0);
	SunLook->SetScalarParameterValue(TEXT("Brightness"), static_cast<float>(FMath::Lerp(2.5e6, 4.0e4, FMath::Sqrt(Near))));
	CoronaLook->SetScalarParameterValue(TEXT("Brightness"), static_cast<float>(FMath::Lerp(1.2e5, 1.6e4, FMath::Sqrt(Near)) * SunShown));
}

void ASpaceSky::DimGiant(const double Dim)
{
	if (BodyLooks.IsValidIndex(GiantLookAt) && BodyLooks[GiantLookAt])
	{
		BodyLooks[GiantLookAt]->SetScalarParameterValue(TEXT("Dim"), static_cast<float>(FMath::Clamp(Dim, 0., 1.)));
	}
}

void ASpaceSky::ShowBody(const int32 Place, const bool bShown, const double RadiusM)
{
	if (TObjectPtr<UStaticMeshComponent>* Found = BodyBalls.Find(Place))
	{
		UStaticMeshComponent* Ball = Found->Get();
		// SM_sphere has a one-metre radius. Restore the true radius on
		// departure even if the last streaming pass used a smaller sphere.
		if (Ball && bShown && !Ball->GetComponentScale().Equals(FVector(RadiusM)))
		{
			Ball->SetWorldScale3D(FVector(RadiusM));
		}
		if (Ball && Ball->IsVisible() != bShown)
		{
			Ball->SetVisibility(bShown);
		}
	}
}

void ASpaceSky::SetBodies(const FSpaceSystem& System)
{
	// Tear down any existing sky-body components so SetBodies can be called again on star jump.
	for (UStaticMeshComponent* OldBody : Bodies)
	{
		if (OldBody)
		{
			OldBody->DestroyComponent();
		}
	}
	Bodies.Reset();
	BodyLooks.Reset();
	GiantLookAt = INDEX_NONE;
	BodyBalls.Reset();

	UStaticMesh* Sphere = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Space/SM_sphere.SM_sphere"));
	UStaticMesh* Card = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Plane.Plane"));
	UMaterialInterface* Rock = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Space/M_Body.M_Body"));
	UMaterialInterface* Gas = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Space/M_Giant.M_Giant"));
	UMaterialInterface* NightGas = FParse::Param(FCommandLine::Get(), TEXT("GiantNight")) ? LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Planet/M_GiantNight.M_GiantNight")) : nullptr;
	UMaterialInterface* Rings = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Space/M_Ring.M_Ring"));
	UTexture2D* DefaultSurface = LoadObject<UTexture2D>(nullptr, TEXT("/Game/Space/T_Moon.T_Moon"));
	if (!Sphere || !Card || !Rock || !Gas || !Rings)
	{
		UE_LOG(LogTemp, Error, TEXT("Sky: the bodies' materials are missing from /Game/Space; run Tools/ue.py content"));
		return;
	}
	const auto Add = [this](UStaticMesh* Mesh, UMaterialInterface* Base, const FVector& AtCm, const FQuat& Turn, const double SizeCm)
	{
		UStaticMeshComponent* Comp = NewObject<UStaticMeshComponent>(this);
		Comp->SetupAttachment(Root);
		Distant(Comp);
		Comp->SetStaticMesh(Mesh);
		UMaterialInstanceDynamic* Look = UMaterialInstanceDynamic::Create(Base, this);
		Comp->SetMaterial(0, Look);
		Comp->RegisterComponent();
		// (The sphere is a metre in radius; the card a metre square.)
		Comp->SetWorldLocationAndRotation(AtCm, Turn);
		Comp->SetWorldScale3D(FVector(SizeCm / 100.0));
		Bodies.Add(Comp);
		BodyLooks.Add(Look);
		return Look;
	};
	const FVector SunCm = PlanetUnreal::Position(System.Place(FSpaceSystem::Sun).CentreM);
	// Every body spins about an axis near square to the plane of the orbits.
	const FVector Pole = PlanetUnreal::Direction(System.PlaneZ());
	const FVector Along = PlanetUnreal::Direction(System.PlaneX());

	for (const FSpaceBody& BodyDesc : System.Bodies())
	{
		if (BodyDesc.PlaceIndex == FSpaceSystem::Sun || BodyDesc.PlaceIndex == FSpaceSystem::Home)
		{
			continue;
		}
		const FSpacePlace& PlaceInfo = System.Place(BodyDesc.PlaceIndex);
		if (!PlaceInfo.bExists)
		{
			continue;
		}
		const FVector BodyCm = PlanetUnreal::Position(PlaceInfo.CentreM);
		if (PlaceInfo.Kind == FSpacePlace::EKind::Giant)
		{
			// The giant leans over, rings and all.
			const FVector Lean = (Pole + Along * 0.42).GetSafeNormal();
			const FQuat GiantTurn = FRotationMatrix::MakeFromZ(Lean).ToQuat();
			UMaterialInstanceDynamic* GiantLook = Add(Sphere, NightGas ? NightGas : Gas, BodyCm, GiantTurn, PlaceInfo.RadiusM * 100.0);
			if (NightGas) { GiantLookAt = BodyLooks.Num() - 1; }
			BodyBalls.Add(BodyDesc.PlaceIndex, Bodies.Last());
			// (For the shadow its rings throw across it.)
			GiantLook->SetScalarParameterValue(TEXT("Radius"), static_cast<float>(PlaceInfo.RadiusM * 100.0));
			GiantLook->SetVectorParameterValue(TEXT("Sun"), FLinearColor((SunCm - BodyCm).GetSafeNormal()));
			GiantLook->SetVectorParameterValue(TEXT("Axis"), FLinearColor(Lean));
			UMaterialInstanceDynamic* RingLook = Add(Card, Rings, BodyCm, GiantTurn, PlaceInfo.RadiusM * 100.0 * RingOuter * 2.0);
			RingLook->SetScalarParameterValue(TEXT("Radius"), static_cast<float>(PlaceInfo.RadiusM * 100.0));
			RingLook->SetVectorParameterValue(TEXT("Sun"), FLinearColor((SunCm - BodyCm).GetSafeNormal()));
			continue;
		}

		// Landable rocky/ocean/desert/alpine/ice/volcanic world or moon.
		const FVector SpinX = (BodyDesc.PlaceIndex % 2 == 0) ? Along : -Along;
		const FQuat BodyTurn = FRotationMatrix::MakeFromZX(Pole, SpinX).ToQuat();
		UMaterialInstanceDynamic* BodyLook = Add(Sphere, Rock, BodyCm, BodyTurn, PlaceInfo.RadiusM * 100.0);
		BodyBalls.Add(BodyDesc.PlaceIndex, Bodies.Last());

		UTexture2D* SurfaceTex = !BodyDesc.Visual.SkySurfaceTexture.IsEmpty()
			? LoadObject<UTexture2D>(nullptr, *BodyDesc.Visual.SkySurfaceTexture)
			: nullptr;
		if (!SurfaceTex)
		{
			SurfaceTex = DefaultSurface;
		}
		if (SurfaceTex)
		{
			BodyLook->SetTextureParameterValue(TEXT("Surface"), SurfaceTex);
		}
		BodyLook->SetVectorParameterValue(TEXT("Tint"), BodyDesc.Visual.SkyTint);
		BodyLook->SetVectorParameterValue(TEXT("AtmoTint"), BodyDesc.Visual.SkyAtmoTint);
		BodyLook->SetScalarParameterValue(TEXT("AtmoStrength"), BodyDesc.Visual.SkyAtmoStrength);
		BodyLook->SetScalarParameterValue(TEXT("OceanSpec"), BodyDesc.Visual.SkyOceanSpec);
		BodyLook->SetScalarParameterValue(TEXT("CloudAmount"), BodyDesc.Visual.SkyCloudAmount);
	}
}
