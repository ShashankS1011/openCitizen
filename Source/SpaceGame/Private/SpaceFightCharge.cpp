#include "SpaceFightCharge.h"

#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Materials/MaterialInterface.h"
#include "SpaceBattle.h"
#include "SpaceCharacter.h"
#include "SpaceEffects.h"
#include "SpaceFallComponent.h"
#include "SpaceGameMode.h"
#include "SpaceSite.h"

namespace
{
	struct FCharge
	{
		int32 Id = 0;
		TWeakObjectPtr<ASpaceNpc> By;
		TWeakObjectPtr<AStaticMeshActor> Shell, Band;
		FVector AtCm = FVector::ZeroVector, Speed = FVector::ZeroVector, Spin = FVector::ZeroVector, Up = FVector::UpVector;
		FQuat Turn = FQuat::Identity;
		double Gravity = 980., Age = 0., NextBlink = 0.;
		bool bThrown = false;
	};
	struct FLoose { TWeakObjectPtr<AStaticMeshActor> Thing; USpaceFallComponent::FDrop Drop; FVector Up; double Gravity; };
	TArray<FCharge> Charges;
	TArray<FLoose> Things;
	int32 NextId = 1, Gone = 0;
	constexpr double HalfCm = 3.3; // it is as thick as a fist and rolls on its edge

	AStaticMeshActor* Make(UWorld& World, const TCHAR* Mesh, const TCHAR* Look, const FVector& Scale)
	{
		UStaticMesh* Shape = LoadObject<UStaticMesh>(nullptr, Mesh);
		AStaticMeshActor* Out = Shape ? World.SpawnActor<AStaticMeshActor>() : nullptr;
		if (!Out) { return nullptr; }
		Out->SetMobility(EComponentMobility::Movable);
		UStaticMeshComponent* Part = Out->GetStaticMeshComponent();
		Part->SetStaticMesh(Shape);
		if (UMaterialInterface* Skin = LoadObject<UMaterialInterface>(nullptr, Look)) { Part->SetMaterial(0, Skin); }
		Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Part->SetCanEverAffectNavigation(false);
		Out->SetActorScale3D(Scale);
		return Out;
	}

	FCharge* Find(const int32 Id) { return Id ? Charges.FindByPredicate([&](const FCharge& Each) { return Each.Id == Id; }) : nullptr; }

	void Forget(FCharge& Each)
	{
		for (auto* Part : {&Each.Shell, &Each.Band}) { if (Part->IsValid()) { (*Part)->Destroy(); } }
	}

	FCollisionQueryParams Bare(UWorld& World)
	{
		FCollisionQueryParams Query(FName(TEXT("Charge")), false);
		for (TActorIterator<ASpaceNpc> It(&World); It; ++It) { Query.AddIgnoredActor(*It); }
		for (TActorIterator<ASpaceCharacter> It(&World); It; ++It) { Query.AddIgnoredActor(*It); }
		return Query;
	}

	/** How long it is in the air, and what it takes to be there by then. */
	FVector Launch(const FVector& From, const FVector& To, const FVector& Up, const double Gravity, const double Loft)
	{
		const double T = Loft*FMath::Sqrt(2.*FVector::Dist(From, To)/FMath::Max(Gravity, 60.));
		return (To-From)/T+Up*(.5*Gravity*T);
	}

	void GoOff(UWorld& World, FCharge& Each)
	{
		++Gone;
		ASpaceGameMode* Game = World.GetAuthGameMode<ASpaceGameMode>();
		const FVector From = Each.AtCm+Each.Up*22.;
		if (ASpaceEffects* Show = ASpaceEffects::Get(&World))
		{
			Show->Burst(From, 1.5);
			Show->Sparks(From, Each.Up, 26, 1500., FVector::ZeroVector, .9);
		}
		if (Game) { Game->Noise(Each.AtCm, Each.By.Get(), 12000.); }
		const FCollisionQueryParams Query = Bare(World);
		const auto Open = [&](const FVector& To) { FHitResult Hit; return !World.LineTraceSingleByChannel(Hit, From, To, ECC_Visibility, Query); };
		const auto Bite = [&](const double Far) { return 88.*FMath::Pow(FMath::Clamp(1.-Far/SpaceFightCharge::ReachCm, 0., 1.), .8); };
		TArray<ASpaceNpc*> Round;
		for (TActorIterator<ASpaceNpc> It(&World); It; ++It) { Round.Add(*It); }
		for (ASpaceNpc* Npc : Round)
		{
			if (!IsValid(Npc) || Npc->IsDead() || Npc->IsAway()) { continue; }
			const FVector Middle = Npc->ChestPoint(), Low = Npc->FloorPoint()+Each.Up*45.;
			const double Far = FVector::Dist(Middle, From);
			// Whoever is near enough to feel it knows of it, wall or no wall.
			if (Far < 1100.) { ASpaceNpc::Shake(*Npc, From, 1.-Far/1100.); }
			if (Far > SpaceFightCharge::ReachCm) { continue; }
			const bool bHigh = Open(Middle), bLow = Open(Low);
			if (!bHigh && !bLow) { continue; }
			Npc->TakeBlast(Bite(Far)*(bHigh && bLow ? 1. : .5), From, Each.By.Get());
		}
		if (ASpaceCharacter* Player = Game ? Game->PlayerCharacter() : nullptr)
		{
			const FVector Middle = Player->GetActorLocation();
			const double Far = FVector::Dist(Middle, From);
			if (Far < SpaceFightCharge::ReachCm && !Player->IsAboard() && (Open(Middle+Each.Up*30.) || Open(Middle-Each.Up*45.)))
			{
				const ASpaceNpc* Friend = Each.By.Get();
				if (!Friend || Friend->Side() != ASpaceNpc::PlayerSide) { Player->TakeHit(Bite(Far)*.8, From, Each.By.Get()); }
			}
		}
		UE_LOG(LogTemp, Display, TEXT("[fight] a charge went off, thrown by %s"), Each.By.IsValid() ? *Each.By->Name() : TEXT("nobody"));
	}
}

int32 SpaceFightCharge::GoneOff() { return Gone; }

void SpaceFightCharge::Sweep()
{
	for (FLoose& Each : Things) { if (Each.Thing.IsValid()) { Each.Thing->Destroy(); } }
	Things.Reset();
}

int32 SpaceFightCharge::Take(ASpaceNpc& By)
{
	UWorld* World = By.GetWorld();
	if (!World) { return 0; }
	FCharge New;
	New.Id = NextId++;
	New.By = &By;
	New.Up = By.GetActorUpVector();
	New.Shell = Make(*World, TEXT("/Engine/BasicShapes/Cylinder.Cylinder"), TEXT("/Game/Materials/PBR/Instances/MI_PBR_ForgedGunmetal.MI_PBR_ForgedGunmetal"), FVector(.066, .066, .046));
	New.Band = Make(*World, TEXT("/Engine/BasicShapes/Cylinder.Cylinder"), TEXT("/Game/Materials/PBR/Instances/MI_Emissive_Amber.MI_Emissive_Amber"), FVector(.0685, .0685, .0085));
	if (!New.Shell.IsValid()) { return 0; }
	// (In the hollow of the hand: fingers along X, palm to -Y.)
	const FTransform Hold(FRotator(0., 0., 90.), FVector(8.5, -4.2, 0.));
	for (auto* Part : {&New.Shell, &New.Band})
	{
		if (!Part->IsValid()) { continue; }
		(*Part)->GetStaticMeshComponent()->AttachToComponent(By.BodyMesh(), FAttachmentTransformRules(EAttachmentRule::SnapToTarget, EAttachmentRule::SnapToTarget, EAttachmentRule::KeepWorld, false), TEXT("hand_l"));
		(*Part)->GetStaticMeshComponent()->SetRelativeLocationAndRotation(Hold.GetLocation(), Hold.GetRotation());
	}
	Charges.Add(New);
	return New.Id;
}

void SpaceFightCharge::PutAway(const int32 Id)
{
	if (FCharge* Each = Find(Id)) { Forget(*Each); const int32 Was = Each->Id; Charges.RemoveAll([&](const FCharge& One) { return One.Id == Was; }); }
}

void SpaceFightCharge::Throw(const int32 Id, const FVector& ToCm, const FVector& Up, const double GravityCm, const double Loft)
{
	FCharge* Each = Find(Id);
	if (!Each || Each->bThrown || !Each->Shell.IsValid()) { return; }
	for (auto* Part : {&Each->Shell, &Each->Band}) { if (Part->IsValid()) { (*Part)->GetStaticMeshComponent()->DetachFromComponent(FDetachmentTransformRules::KeepWorldTransform); } }
	Each->bThrown = true;
	Each->AtCm = Each->Shell->GetActorLocation();
	Each->Turn = Each->Shell->GetActorQuat();
	Each->Up = Up;
	Each->Gravity = FMath::Max(GravityCm, 60.);
	Each->Speed = Launch(Each->AtCm, ToCm, Up, Each->Gravity, Loft);
	Each->Spin = (Up^Each->Speed.GetSafeNormal())*9.+Each->Speed.GetSafeNormal()*4.;
}

bool SpaceFightCharge::CanReach(UWorld& World, const FVector& FromCm, const FVector& ToCm, const FVector& Up, const double GravityCm, double& Loft)
{
	const FCollisionQueryParams Query = Bare(World);
	const double Gravity = FMath::Max(GravityCm, 60.);
	for (const double Try : {1.05, 1.3, 1.6})
	{
		const FVector Speed = Launch(FromCm, ToCm, Up, Gravity, Try);
		if (Speed.Size() > 1750.) { continue; } // (no arm throws harder than that)
		const double T = Try*FMath::Sqrt(2.*FVector::Dist(FromCm, ToCm)/Gravity);
		FVector Was = FromCm;
		bool bClear = true;
		for (int32 I = 1; I <= 12 && bClear; ++I)
		{
			const double S = T*.93*I/12.;
			const FVector Next = FromCm+Speed*S-Up*(.5*Gravity*S*S);
			FHitResult Hit;
			bClear = !World.SweepSingleByChannel(Hit, Was, Next, FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(9.f), Query);
			Was = Next;
		}
		if (bClear) { Loft = Try; return true; }
	}
	return false;
}

bool SpaceFightCharge::Nearest(UWorld& World, const FVector& HeadCm, const double WithinCm, FNear& Out)
{
	double Best = WithinCm;
	bool bFound = false;
	for (const FCharge& Each : Charges)
	{
		if (!Each.bThrown || !Each.Shell.IsValid() || Each.Shell->GetWorld() != &World) { continue; }
		const double Far = FVector::Dist(Each.AtCm, HeadCm);
		if (Far >= Best) { continue; }
		FHitResult Hit;
		if (Far > 200. && World.LineTraceSingleByChannel(Hit, Each.AtCm+Each.Up*22., HeadCm, ECC_Visibility, Bare(World))) { continue; }
		Best = Far;
		bFound = true;
		Out = {Each.Id, Each.AtCm, Fuse-Each.Age, Each.Age};
	}
	return bFound;
}

AActor* SpaceFightCharge::Drop(UWorld& World, const UStaticMeshComponent& Held, const FVector& VelocityCm, const FVector& Up, const double GravityCm)
{
	if (!Held.GetStaticMesh()) { return nullptr; }
	AStaticMeshActor* Out = World.SpawnActor<AStaticMeshActor>();
	if (!Out) { return nullptr; }
	Out->SetMobility(EComponentMobility::Movable);
	UStaticMeshComponent* Part = Out->GetStaticMeshComponent();
	Part->SetStaticMesh(Held.GetStaticMesh());
	for (int32 I = 0; I < Held.GetNumMaterials(); ++I) { Part->SetMaterial(I, Held.GetMaterial(I)); }
	Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Out->SetActorTransform(Held.GetComponentTransform());
	FLoose New{Out, {}, Up, GravityCm};
	New.Drop.Thing = Part;
	New.Drop.Velocity = VelocityCm;
	New.Drop.Spin = FMath::VRand()*2.6;
	Things.Add(New);
	// (Not a litter of them: the oldest go first.)
	while (Things.Num() > 14) { if (Things[0].Thing.IsValid()) { Things[0].Thing->Destroy(); } Things.RemoveAt(0); }
	return Out;
}

void SpaceFightCharge::Step(UWorld& World, const double Took)
{
	const double Dt = FMath::Min(Took, .05);
	for (FLoose& Each : Things)
	{
		if (Each.Thing.IsValid() && Each.Thing->GetWorld() == &World) { USpaceFallComponent::StepThing(Each.Drop, Dt, Each.Up, Each.Gravity, Each.Thing.Get()); }
	}
	Things.RemoveAll([](const FLoose& Each) { return !Each.Thing.IsValid(); });
	if (Charges.IsEmpty()) { return; }
	const FCollisionQueryParams Query = Bare(World);
	ASpaceEffects* Show = ASpaceEffects::Get(&World);
	TArray<int32> Spent;
	for (int32 Index = 0; Index < Charges.Num(); ++Index)
	{
		FCharge& Each = Charges[Index];
		if (!Each.Shell.IsValid()) { Spent.Add(Each.Id); continue; }
		if (Each.Shell->GetWorld() != &World) { continue; }
		if (!Each.bThrown)
		{
			// Its holder is dead or gone: it goes no further.
			if (!Each.By.IsValid() || Each.By->IsOutOfIt()) { Spent.Add(Each.Id); }
			continue;
		}
		Each.Age += Dt;
		constexpr int32 Parts = 3;
		for (int32 I = 0; I < Parts; ++I)
		{
			const double S = Dt/Parts;
			Each.Speed -= Each.Up*(Each.Gravity*S);
			FHitResult Hit;
			const FVector Next = Each.AtCm+Each.Speed*S;
			if (World.SweepSingleByChannel(Hit, Each.AtCm, Next, FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(static_cast<float>(HalfCm)), Query) && !Hit.bStartPenetrating)
			{
				Each.AtCm = Hit.Location+Hit.ImpactNormal*.15;
				const double Into = Each.Speed | Hit.ImpactNormal;
				const FVector Along = Each.Speed-Hit.ImpactNormal*Into;
				// A dull clack and not much bounce; then it rolls to a stop.
				Each.Speed = Along*(Into < -60. ? .58 : FMath::Exp(-2.6*S))-Hit.ImpactNormal*(Into < -60. ? Into*.27 : 0.);
				Each.Spin = (Hit.ImpactNormal^Along)/HalfCm*.8;
			}
			else { Each.AtCm = Next; }
			const double Rate = Each.Spin.Size();
			if (Rate > .01) { Each.Turn = (FQuat(Each.Spin/Rate, FMath::Min(Rate, 26.)*S)*Each.Turn).GetNormalized(); }
		}
		for (auto* Part : {&Each.Shell, &Each.Band}) { if (Part->IsValid()) { (*Part)->SetActorLocationAndRotation(Each.AtCm, Each.Turn); } }
		if (Each.Age >= Each.NextBlink)
		{
			// The light says how long there is.
			Each.NextBlink = Each.Age+FMath::Lerp(.36, .07, FMath::Clamp(Each.Age/SpaceFightCharge::Fuse, 0., 1.));
			if (Show) { Show->Flash(Each.AtCm+Each.Up*4., 26., FLinearColor(90000.f, 26000.f, 5000.f), .05); }
		}
		if (Each.Age >= SpaceFightCharge::Fuse) { FCharge Now = Each; Spent.Add(Now.Id); GoOff(World, Now); }
	}
	for (FCharge& Each : Charges) { if (Spent.Contains(Each.Id)) { Forget(Each); } }
	Charges.RemoveAll([&](const FCharge& Each) { return Spent.Contains(Each.Id); });
}
