#include "SpaceGreybox.h"

#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "PlanetActor.h"
#include "SpaceSite.h"

ASpaceGreybox::ASpaceGreybox()
{
	PrimaryActorTick.bCanEverTick = false;
	Frame = CreateDefaultSubobject<USceneComponent>(TEXT("Frame"));
	Frame->SetMobility(EComponentMobility::Movable);
	SetRootComponent(Frame);
}

UStaticMeshComponent* ASpaceGreybox::Block(const FVector& LocalCm, const FVector& SizeCm, const FLinearColor& Tint, const FRotator& Turn)
{
	static UStaticMesh* Cube = nullptr;
	if (!Cube)
	{
		Cube = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
	}
	UStaticMeshComponent* Mesh = NewObject<UStaticMeshComponent>(this);
	Mesh->SetupAttachment(Frame);
	Mesh->SetMobility(EComponentMobility::Movable);
	Mesh->SetStaticMesh(Cube);
	// (The engine's cube is a metre a side, its middle at its origin.)
	Mesh->SetRelativeLocationAndRotation(LocalCm, Turn);
	Mesh->SetRelativeScale3D(SizeCm / 100.0);
	Mesh->SetCollisionProfileName(TEXT("BlockAll"));
	Mesh->SetCanEverAffectNavigation(false);
	if (UMaterialInstanceDynamic* Look = Mesh->CreateDynamicMaterialInstance(0))
	{
		Look->SetVectorParameterValue(TEXT("Color"), Tint);
	}
	Mesh->RegisterComponent();
	Blocks.Add(Mesh);
	return Mesh;
}

void ASpaceGreybox::Build(const int32 InPlace, const FString& InName, const FVector& PadCm, const FVector& Up, const FVector& Ahead, const bool bStation, const uint32 Seed)
{
	PlaceId = InPlace;
	const FVector Forward = (Ahead - Up * FVector::DotProduct(Ahead, Up)).GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector);
	SetActorLocationAndRotation(PadCm, FRotationMatrix::MakeFromXZ(Forward, Up).Rotator());
	uint32 Dice = Seed * 2654435761u + 7u;
	const auto Roll = [&Dice]() { Dice = Dice * 1664525u + 1013904223u; return (Dice >> 8) % 1000 / 1000.0; };
	const FLinearColor Grey(0.32f, 0.33f, 0.35f);
	const FLinearColor Pale(0.55f, 0.56f, 0.58f);
	// The pad: 36 m square, its top the actor's origin; a darker square marks where to set down.
	Block(FVector(0.0, 0.0, -50.0), FVector(3600.0, 3600.0, 100.0), Grey);
	Block(FVector(0.0, 0.0, 2.0), FVector(2200.0, 2200.0, 4.0), FLinearColor(0.12f, 0.12f, 0.13f));
	if (bStation)
	{
		// A station: the pad on the deck of a great block, with a tower and two wings.
		Block(FVector(0.0, 0.0, -2600.0), FVector(9000.0, 7000.0, 5000.0), Pale);
		Block(FVector(-5200.0, 0.0, -1600.0), FVector(1600.0, 2400.0, 7000.0), Grey);
		Block(FVector(5200.0, 0.0, -1600.0), FVector(1600.0, 2400.0, 7000.0), Grey);
		Block(FVector(-2600.0, 3000.0, 900.0), FVector(1200.0, 1000.0, 1800.0), Grey);
	}
	else
	{
		// A few blocks of buildings round the pad, and a footing under it all against uneven ground.
		Block(FVector(0.0, 0.0, -650.0), FVector(3700.0, 3700.0, 1200.0), Grey);
		// A ramp down from each side of it to the ground, gentle enough to walk (twelve degrees), long enough to reach
		// ground three metres below the pad's edge, and sunk into ground that is higher.
		const double Slope = FMath::DegreesToRadians(12.0);
		const double RampLen = 1500.0;
		for (int32 Side = 0; Side < 4; ++Side)
		{
			const FVector Out = FVector(FMath::Cos(Side * UE_HALF_PI), FMath::Sin(Side * UE_HALF_PI), 0.0);
			const FVector Along = Out * FMath::Cos(Slope) - FVector::UpVector * FMath::Sin(Slope);
			const FVector Normal = FVector::UpVector * FMath::Cos(Slope) + Out * FMath::Sin(Slope);
			const FVector Edge = Out * 1780.0;
			Block(Edge + Along * (RampLen * 0.5) - Normal * 20.0, FVector(RampLen, 900.0, 40.0), Pale, FRotationMatrix::MakeFromXZ(Along, Normal).Rotator());
		}
		const int32 Count = 4 + static_cast<int32>(Roll() * 4.0);
		for (int32 Index = 0; Index < Count; ++Index)
		{
			// (Between the ramps, not across them: round the diagonals, a second in a corner a little to one side.)
			const int32 Corner = Index % 4;
			const int32 Second = Index / 4;
			const double Angle = FMath::DegreesToRadians(45.0 + 90.0 * Corner + (Second == 0 ? 0.0 : (Roll() < 0.5 ? -20.0 : 20.0)) + (Roll() - 0.5) * 8.0);
			const double Far = 3400.0 + Roll() * 2400.0 + Second * 1500.0;
			const FVector Size(1000.0 + Roll() * 1600.0, 1000.0 + Roll() * 1600.0, 600.0 + Roll() * 1800.0);
			Block(FVector(FMath::Cos(Angle) * Far, FMath::Sin(Angle) * Far, Size.Z * 0.5 - 300.0), Size, Index % 2 == 0 ? Pale : Grey);
		}
	}
	// A beacon over it, to find it by at night.
	Beacon = NewObject<UPointLightComponent>(this);
	Beacon->SetupAttachment(Frame);
	Beacon->SetRelativeLocation(FVector(-2000.0, -2000.0, 1200.0));
	Beacon->SetIntensityUnits(ELightUnits::Candelas);
	Beacon->SetIntensity(4000.f);
	Beacon->SetAttenuationRadius(6000.f);
	Beacon->SetLightColor(FLinearColor(1.f, 0.55f, 0.2f));
	Beacon->SetCastShadows(false);
	Beacon->RegisterComponent();
	Block(FVector(-2000.0, -2000.0, 550.0), FVector(80.0, 80.0, 1300.0), Grey);

	bIsStation = bStation;
	UpDir = Up;
	const FVector Right = FVector::CrossProduct(Up, Forward);
	GateCm = PadCm + Forward * 4600.0;
	Spots.Reset();
	for (const FVector2D Corner : {FVector2D(1400.0, 1400.0), FVector2D(1400.0, -1400.0), FVector2D(-1400.0, 1400.0), FVector2D(-1400.0, -1400.0)})
	{
		Spots.Add(PadCm + Forward * Corner.X + Right * Corner.Y + Up * 2.0);
	}
	ASpaceShip::FPad Pad;
	Pad.Place = PlaceId;
	Pad.Name = InName.ToUpper() + TEXT("  PAD 1");
	Pad.CentreCm = PadCm;
	Pad.Nose = Forward;
	Pad.Up = Up;
	Pad.SizeM = 30.0;
	Pad.ClearM = 60.0;
	PadList.Reset();
	PadList.Add(Pad);
	Approach = PadCm + Forward * 250000.0 + Up * 20000.0;

	// The dock master, at the pad's edge, facing it: they keep the place's services.
	if (!ASpaceNpc::AreNpcsDisabled())
	{
		if (ASpaceNpc* Master = GetWorld()->SpawnActor<ASpaceNpc>())
		{
			// (On the pad, by its back corner, clear of a ship on it.)
			const FVector Stand = PadCm - Forward * 1500.0 + Right * 1150.0 + Up * 2.0;
			Master->Stand(TEXT("dock_master"), Seed + 17u, Stand, Forward, Up, PlaceId);
			People.Add(Master);
		}
	}
}

void ASpaceGreybox::Destroyed()
{
	for (ASpaceNpc* Person : People)
	{
		if (IsValid(Person))
		{
			Person->Destroy();
		}
	}
	People.Reset();
	Super::Destroyed();
}

APlanetActor* ASpaceGreybox::Body() const
{
	return OnBody.Get();
}

void ASpaceGreybox::SetBody(APlanetActor* InBody)
{
	OnBody = InBody;
}
