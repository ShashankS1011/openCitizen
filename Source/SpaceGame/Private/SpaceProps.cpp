#include "SpaceProps.h"

#include "SpaceCharacter.h"
#include "SpaceCourierMotion.h"
#include "SpaceGameMode.h"
#include "SpaceShip.h"
#include "SpaceWyvernSecond.h"
#include "PlanetActor.h"

#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Engine.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Misc/PackageName.h"

namespace
{
	const TCHAR* PropMaterialPath = TEXT("/Game/Planet/M_Prop.M_Prop");
	constexpr double GravityCmPerS2 = 981.0;

	void Paint(UStaticMeshComponent* Shape, const FLinearColor& Color, const float Metallic, const float Roughness, const FLinearColor& Glow)
	{
		UMaterialInterface* Base = LoadObject<UMaterialInterface>(nullptr, PropMaterialPath);
		if (!Base)
		{
			return; // content not built yet: the engine's default grey
		}
		UMaterialInstanceDynamic* Surface = UMaterialInstanceDynamic::Create(Base, Shape);
		Surface->SetVectorParameterValue(TEXT("Color"), Color);
		Surface->SetVectorParameterValue(TEXT("Glow"), Glow);
		Surface->SetScalarParameterValue(TEXT("Metallic"), Metallic);
		Surface->SetScalarParameterValue(TEXT("Roughness"), Roughness);
		Shape->SetMaterial(0, Surface);
	}
}

UStaticMeshComponent* SpaceBuild::AddShape(AActor* Owner, USceneComponent* Parent, const TCHAR* Shape, const FVector& SizeCm,
	const FVector& LocationCm, const FRotator& Rotation, const FLinearColor& Color, const float Metallic, const float Roughness,
	const FLinearColor& Glow)
{
	UStaticMeshComponent* Part = NewObject<UStaticMeshComponent>(Owner);
	Part->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Engine/BasicShapes/%s.%s"), Shape, Shape)));
	Part->SetMobility(EComponentMobility::Movable);
	Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Part->SetupAttachment(Parent);
	// The engine's shapes are 100 cm across.
	Part->SetRelativeScale3D(SizeCm / 100.0);
	Part->SetRelativeLocationAndRotation(LocationCm, Rotation);
	Part->RegisterComponent();
	Paint(Part, Color, Metallic, Roughness, Glow);
	return Part;
}

ASpaceCrate::ASpaceCrate()
{
	PrimaryActorTick.bCanEverTick = true;
	Box = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Box"));
	Box->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube")));
	Box->SetMobility(EComponentMobility::Movable);
	Box->SetRelativeScale3D(FVector(0.6));
	Box->SetCollisionProfileName(TEXT("PhysicsActor"));
	Box->SetEnableGravity(false); // see Tick
	if (!HasAnyFlags(RF_ClassDefaultObject | RF_ArchetypeObject) && GEngine != nullptr)
	{
		Box->SetSimulatePhysics(true);
		Box->SetMassOverrideInKg(NAME_None, 25.f);
	}
	Box->SetLinearDamping(0.05f);
	Box->SetAngularDamping(0.4f);
	SetRootComponent(Box);
}

void ASpaceCrate::BeginPlay()
{
	Super::BeginPlay();
	static const bool bKit = !FParse::Param(FCommandLine::Get(),TEXT("NoWyvernCourier"));
	const FString Source(TEXT("/Game/Art/Ships/V7/Wyvern/Refit/SM_wyvern_v7_refit_courier"));
	if (!bKit || !FPackageName::DoesPackageExist(Source)) { return; }
	UStaticMesh* Design = LoadObject<UStaticMesh>(nullptr,*(Source+TEXT(".SM_wyvern_v7_refit_courier")));
	if (!Design) { return; }

	// Keep the original physics actor and its interaction semantics. The
	// detailed shell uses exact centimetre dimensions, independent of
	// the non-uniform scale of the 100 cm collision cube.
	Kit = NewObject<UStaticMeshComponent>(this);
	Kit->SetupAttachment(Box);
	Kit->SetMobility(EComponentMobility::Movable);
	Kit->SetUsingAbsoluteScale(true);
	Kit->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Kit->SetGenerateOverlapEvents(false);
	Kit->SetCanEverAffectNavigation(false);
	Kit->SetStaticMesh(Design);
	wyvern2::Inside(Kit);	// (greys, no orange: it stands in her hold)
	Kit->RegisterComponent();
	Box->SetHiddenInGame(true,false);
	Box->SetWorldScale3D(FVector(wyvern::courier::Depth,wyvern::courier::Width,wyvern::courier::Height)*.01);
	Box->SetMassOverrideInKg(NAME_None,25.f);
}

void ASpaceCrate::Tick(const float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!Kit && (!Box->GetMaterial(0) || !Box->GetMaterial(0)->IsA<UMaterialInstanceDynamic>()))
	{
		Paint(Box, FLinearColor(0.55f, 0.33f, 0.08f), 0.f, 0.6f, FLinearColor::Black);
	}
	if (!bIsCarried)
	{
		if (!Box->IsSimulatingPhysics())
		{
			Box->SetSimulatePhysics(true);
			Box->SetMassOverrideInKg(NAME_None, 25.f);
		}
		const ASpaceGameMode* Realm = GetWorld()->GetAuthGameMode<ASpaceGameMode>();
		const FVector At = Box->GetComponentLocation();
		const ASpaceShip* Ship = Realm ? Realm->PlayerShip() : nullptr;
		const FVector DeckUp = IsValid(Ship) && !Ship->IsHidden() && Ship->IsInCabin(At)
			? Ship->GetActorUpVector() : (Realm ? Realm->StationUpAt(At) : FVector::ZeroVector);
		const APlanetActor* Body = DeckUp.IsZero() && Realm ? Realm->BodyAt(At) : nullptr;
		const FVector Up = Body ? Body->UpAt(At) : (DeckUp.IsZero() ? At.GetSafeNormal() : DeckUp);
		Box->AddForce(-Up * (Body ? Body->SurfaceGravityCm : GravityCmPerS2), NAME_None, true);
	}
}

void ASpaceCrate::SetCarried(const bool bCarried)
{
	bIsCarried = bCarried;
	if (bCarried)
	{
		Box->SetSimulatePhysics(false);
		Box->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	}
	else
	{
		DetachFromActor(FDetachmentTransformRules::KeepWorldTransform);
		Box->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
		Box->SetSimulatePhysics(true);
		Box->SetMassOverrideInKg(NAME_None, 25.f);
	}
}

ASpaceBeacon::ASpaceBeacon()
{
	USceneComponent* Base = CreateDefaultSubobject<USceneComponent>(TEXT("Base"));
	Base->SetMobility(EComponentMobility::Movable);
	SetRootComponent(Base);

	UStaticMeshComponent* Post = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Post"));
	Post->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cylinder.Cylinder")));
	Post->SetupAttachment(Base);
	Post->SetRelativeScale3D(FVector(0.08, 0.08, 1.6));
	Post->SetRelativeLocation(FVector(0.0, 0.0, 80.0));
	Post->SetCollisionProfileName(TEXT("BlockAll"));

	Lamp = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Lamp"));
	Lamp->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere")));
	Lamp->SetupAttachment(Base);
	Lamp->SetRelativeScale3D(FVector(0.28));
	Lamp->SetRelativeLocation(FVector(0.0, 0.0, 172.0));
	Lamp->SetCollisionProfileName(TEXT("BlockAll"));

	Light = CreateDefaultSubobject<UPointLightComponent>(TEXT("Light"));
	Light->SetupAttachment(Lamp);
	Light->SetIntensityUnits(ELightUnits::Lumens);
	Light->SetIntensity(0.f);
	Light->SetLightColor(FLinearColor(1.f, 0.72f, 0.4f));
	Light->SetAttenuationRadius(2500.f);
	Light->SetCastShadows(false);
}

void ASpaceBeacon::Toggle()
{
	bOn = !bOn;
	// Bright enough to read in daylight a few metres away.
	Light->SetIntensity(bOn ? 400000.f : 0.f);
	Paint(Lamp, FLinearColor(0.9f, 0.6f, 0.3f), 0.f, 0.4f, bOn ? FLinearColor(900.f, 500.f, 180.f) : FLinearColor::Black);
}

FString ASpaceCrate::InteractPrompt(const ASpaceCharacter& By) const
{
	return By.IsCarrying() || bIsCarried ? FString() : Kit ? FString(TEXT("Pick up crate   /   25 kg")) : FString(TEXT("Pick up crate"));
}

void ASpaceCrate::Interact(ASpaceCharacter& By)
{
	By.Carry(this);
}

FString ASpaceBeacon::InteractPrompt(const ASpaceCharacter& By) const
{
	return bOn ? TEXT("Switch lamp off") : TEXT("Switch lamp on");
}

void ASpaceBeacon::Interact(ASpaceCharacter& By)
{
	Toggle();
}

ASpaceStore::ASpaceStore()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickInterval = 0.25f;
	USceneComponent* Base = CreateDefaultSubobject<USceneComponent>(TEXT("Base"));
	Base->SetMobility(EComponentMobility::Movable);
	SetRootComponent(Base);
}

void ASpaceStore::Fit(const bool bBundle, const FString& Title, const FLinearColor& Band)
{
	bIsBundle = bBundle;
	bFitted = true;
	Held.Title = Title;
	Held.CapacityKg = bBundle ? 400.0 : 250.0;
	USceneComponent* Base = GetRootComponent();
	if (bBundle)
	{
		// A roll of canvas, strapped.
		UStaticMeshComponent* Roll = SpaceBuild::AddShape(this, Base, TEXT("Cube"), FVector(46.0, 30.0, 20.0), FVector(0.0, 0.0, 10.0), FRotator::ZeroRotator, FLinearColor(0.2f, 0.17f, 0.11f), 0.f, 0.9f);
		Roll->SetCollisionProfileName(TEXT("BlockAll"));
		for (const double Along : {-13.0, 13.0})
		{
			SpaceBuild::AddShape(this, Base, TEXT("Cube"), FVector(4.0, 31.0, 21.0), FVector(Along, 0.0, 10.0), FRotator::ZeroRotator, FLinearColor(0.04f, 0.035f, 0.03f), 0.1f, 0.6f);
		}
		return;
	}
	// A strongbox: a dark case on skids, a lid with a band of its owners' colour, two lit catches.
	const FLinearColor Dark(0.045f, 0.05f, 0.058f);
	UStaticMeshComponent* Case = SpaceBuild::AddShape(this, Base, TEXT("Cube"), FVector(96.0, 56.0, 40.0), FVector(0.0, 0.0, 26.0), FRotator::ZeroRotator, Dark, 0.85f, 0.42f);
	Case->SetCollisionProfileName(TEXT("BlockAll"));
	SpaceBuild::AddShape(this, Base, TEXT("Cube"), FVector(100.0, 60.0, 9.0), FVector(0.0, 0.0, 50.0), FRotator::ZeroRotator, FLinearColor(0.07f, 0.075f, 0.085f), 0.9f, 0.35f);
	SpaceBuild::AddShape(this, Base, TEXT("Cube"), FVector(101.0, 14.0, 9.6), FVector(0.0, 0.0, 50.0), FRotator::ZeroRotator, Band, 0.3f, 0.5f);
	for (const double Side : {-1.0, 1.0})
	{
		SpaceBuild::AddShape(this, Base, TEXT("Cube"), FVector(90.0, 7.0, 6.0), FVector(0.0, Side * 20.0, 3.0), FRotator::ZeroRotator, FLinearColor(0.02f, 0.02f, 0.022f), 0.6f, 0.6f);
		SpaceBuild::AddShape(this, Base, TEXT("Cube"), FVector(6.0, 58.0, 44.0), FVector(Side * 40.0, 0.0, 27.0), FRotator::ZeroRotator, FLinearColor(0.09f, 0.095f, 0.1f), 0.9f, 0.3f);
		SpaceBuild::AddShape(this, Base, TEXT("Cube"), FVector(7.0, 2.0, 5.0), FVector(Side * 24.0, -29.0, 43.0), FRotator::ZeroRotator, FLinearColor(0.02f, 0.02f, 0.02f), 0.f, 0.4f, FLinearColor(0.2f, 2.6f, 1.4f));
	}
}

void ASpaceStore::Tick(const float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	// A bundle with nothing left in it is nothing: gone once nobody is looking into it.
	if (bFitted && bIsBundle && Held.IsEmpty() && !ASpaceGameMode::IsMenuOpen(this))
	{
		EmptyFor += 0.25;
		if (EmptyFor > 0.5)
		{
			Destroy();
		}
	}
	else
	{
		EmptyFor = 0.0;
	}
}

FString ASpaceStore::InteractPrompt(const ASpaceCharacter& By) const
{
	return By.IsCarrying() ? FString() : FString::Printf(TEXT("Open %s"), *Held.Title.ToLower());
}

void ASpaceStore::Interact(ASpaceCharacter& By)
{
	if (ASpaceGameMode* Game = GetWorld()->GetAuthGameMode<ASpaceGameMode>())
	{
		Game->OpenStore(this);
	}
}

// --- lumenite ---------------------------------------------------------------------------------

ASpaceOutcrop::ASpaceOutcrop()
{
	PrimaryActorTick.bCanEverTick = false;
	USceneComponent* Base = CreateDefaultSubobject<USceneComponent>(TEXT("Base"));
	Base->SetMobility(EComponentMobility::Movable);
	SetRootComponent(Base);
}

void ASpaceOutcrop::Fit(const uint32 Seed)
{
	FRandomStream Dice(static_cast<int32>(Seed));
	const int32 Count = 4 + Dice.RandRange(0, 4);
	Left = 4 + Dice.RandRange(0, 5);
	USceneComponent* Base = GetRootComponent();
	// A boss of dark stone, and spires of crystal leaning out of it every way.
	UStaticMeshComponent* Boss = SpaceBuild::AddShape(this, Base, TEXT("Sphere"), FVector(150.0, 130.0, 70.0), FVector(0.0, 0.0, 6.0), FRotator(0.0, Dice.FRandRange(0.f, 360.f), 0.0),
		FLinearColor(0.03f, 0.022f, 0.018f), 0.1f, 0.9f);
	Boss->SetCollisionProfileName(TEXT("BlockAll"));
	for (int32 Index = 0; Index < Count; ++Index)
	{
		const double Tall = Dice.FRandRange(60.f, 190.f);
		const double Thick = Tall * Dice.FRandRange(0.16f, 0.26f);
		const double Round = Index * 360.0 / Count + Dice.FRandRange(-20.f, 20.f);
		const double Lean = Index == 0 ? Dice.FRandRange(0.f, 8.f) : Dice.FRandRange(14.f, 42.f);
		const FRotator Turn(Lean, Round, 0.0);
		const FVector Out = FRotator(0.0, Round, 0.0).RotateVector(FVector(Index == 0 ? 0.0 : Dice.FRandRange(18.f, 55.f), 0.0, 0.0));
		// (The engine's cone has its point up and its middle at its own middle.)
		const FVector At = Out + Turn.RotateVector(FVector(0.0, 0.0, Tall * 0.5)) + FVector(0.0, 0.0, 18.0);
		const float Heat = Dice.FRandRange(0.7f, 1.3f);
		UStaticMeshComponent* Spire = SpaceBuild::AddShape(this, Base, TEXT("Cone"), FVector(Thick, Thick, Tall), At, Turn, FLinearColor(0.10f, 0.42f, 0.36f), 0.f, 0.12f,
			FLinearColor(0.35f, 2.6f, 2.0f) * Heat);
		Spire->SetCollisionProfileName(TEXT("BlockAll"));
		Spires.Add(Spire);
	}
}

FString ASpaceOutcrop::InteractPrompt(const ASpaceCharacter& By) const
{
	return Left > 0 ? FString(TEXT("Cut lumenite")) : FString();
}

void ASpaceOutcrop::Interact(ASpaceCharacter& By)
{
	ASpaceGameMode* Game = GetWorld()->GetAuthGameMode<ASpaceGameMode>();
	if (!Game || Left <= 0)
	{
		return;
	}
	// It wants a tool that bites: bare hands only bleed on it.
	FSpaceInventory& Pack = Game->Pack();
	const int32 Tool = Pack.Best(ESpaceItemKind::Tool);
	if (Tool < 0 || SpaceItems::Type(Pack.Stacks()[Tool].Type).Power <= 0.0)
	{
		Game->Announce(TEXT("LUMENITE: IT WANTS A MULTI-TOOL TO CUT IT"));
		return;
	}
	const int32 Cut = FMath::Min(Left, 1 + (FMath::RandRange(0, 2) == 0 ? 1 : 0));
	const int32 Took = Pack.Add(TEXT("shard"), Cut);
	if (Took <= 0)
	{
		Game->Announce(TEXT("YOUR PACK IS FULL"));
		return;
	}
	Left -= Took;
	Game->Announce(FString::Printf(TEXT("LUMENITE CUT: +%d SHARD%s%s"), Took, Took == 1 ? TEXT("") : TEXT("S"), Left > 0 ? TEXT("") : TEXT("  ·  THE CLUMP IS CUT OUT")));
	// What is left of it stands there, a spire the fewer.
	if (Spires.Num() > 1 || Left <= 0)
	{
		if (UStaticMeshComponent* Gone = Spires.Num() > 0 ? Spires.Pop().Get() : nullptr)
		{
			Gone->DestroyComponent();
		}
	}
	if (Left <= 0)
	{
		Game->OutcropCutOut(Cell);
		for (UStaticMeshComponent* Each : Spires)
		{
			if (Each)
			{
				Each->DestroyComponent();
			}
		}
		Spires.Reset();
	}
}
