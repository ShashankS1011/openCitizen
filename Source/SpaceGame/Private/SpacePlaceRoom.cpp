#include "SpacePlaceRoom.h"
#include "SpaceSite.h"

#include "Components/PrimitiveComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/OverlapResult.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

namespace SpacePlaceRoom
{
	/** The answer is kept, so nothing that moves may have a say in it. */
	static FCollisionResponseParams Built()
	{
		FCollisionResponseParams Out;
		for (const ECollisionChannel Moves : {ECC_Pawn, ECC_WorldDynamic, ECC_PhysicsBody, ECC_Vehicle, ECC_Destructible}) { Out.CollisionResponse.SetResponse(Moves, ECR_Ignore); }
		return Out;
	}

	static bool IsOf(const UPrimitiveComponent* What, const FString& Part)
	{
		if (!What || Part.IsEmpty()) { return false; }
		const UStaticMeshComponent* Shape = Cast<UStaticMeshComponent>(What);
		return (Shape && Shape->GetStaticMesh() && Shape->GetStaticMesh()->GetName().Contains(Part)) || What->GetName().Contains(Part);
	}

	/** The first thing between two points that is not the piece itself. Glass stops people and not looks, so both are asked. */
	static bool Between(const UWorld& World, const FVector& From, const FVector& To, const FString& Part)
	{
		for (const ECollisionChannel As : {ECC_Visibility, ECC_Pawn})
		{
			FCollisionQueryParams Query(SCENE_QUERY_STAT(PlaceBetween), true);
			FHitResult Hit;
			for (int32 I = 0; I < 4 && World.LineTraceSingleByChannel(Hit, From, To, As, Query, Built()); ++I)
			{
				if (!IsOf(Hit.GetComponent(), Part)) { return true; }
				Query.AddIgnoredComponent(Hit.GetComponent());
			}
		}
		return false;
	}

	static bool Filled(const UWorld& World, const FVector& Middle, const FQuat& Turn, const FVector& Half, const FString& Except)
	{
		TArray<FOverlapResult> Met;
		World.OverlapMultiByChannel(Met, Middle, Turn, ECC_Visibility, FCollisionShape::MakeBox(Half), FCollisionQueryParams(SCENE_QUERY_STAT(PlaceFilled), true), Built());
		return Met.ContainsByPredicate([&](const FOverlapResult& Each) { return Each.bBlockingHit && !IsOf(Each.GetComponent(), Except); });
	}

	static FVector Level(const FVector& Way, const FVector& Up)
	{
		return FVector::VectorPlaneProject(Way, Up).GetSafeNormal(UE_SMALL_NUMBER, FVector::VectorPlaneProject(FVector::ForwardVector, Up).GetSafeNormal());
	}

	/** The part of them that may not be inside anything: from above the knee to the eyes. Feet go under shelves and elbows over counters. */
	EIs Test(const UWorld& World, const FVector& Up, const FSpaceSmartObjectClaim& Place)
	{
		if (Place.SlotKindMask&ESpaceSmartSlotKind::CoverAny) { return EIs::Free; }
		const FVector Ahead = Level(Place.FacingWorld, Up);
		const FQuat Turn = FRotationMatrix::MakeFromXZ(Ahead, Up).ToQuat();
		FHitResult Hit;
		// Without a floor the solids are not there yet (or the site is far off and has them switched off): ask again another time.
		if (!World.LineTraceSingleByChannel(Hit, Place.EntryStandWorldCm+Up*60., Place.EntryStandWorldCm-Up*70., ECC_Visibility, FCollisionQueryParams(SCENE_QUERY_STAT(PlaceFloor), true), Built())) { return EIs::NotToBeTold; }
		const FVector Floor = Hit.ImpactPoint;
		if (Place.bHasSeatHip)
		{
			// The seat itself is under and behind them: only from over its arms upward, and a little forward of its back.
			if (Place.SlotKindMask&ESpaceSmartSlotKind::LieBunkSleep) { return EIs::Free; }
			const FVector Hip = Place.SeatHipWorldCm;
			if (Filled(World, Hip+Up*48.+Ahead*6., Turn, FVector(9., 16., 24.), Place.PartId)) { return EIs::Blocked; }
			// Somebody else's side of a wall.
			const FVector Side = Place.EntryStandWorldCm+Up*((Hip-Place.EntryStandWorldCm) | Up);
			return Between(World, Side+Up*48., Hip+Up*48., Place.PartId) ? EIs::Blocked : EIs::Free;
		}
		// Begun inside a crate, or met by the shelf inside a counter, the probe takes that for the floor and finds the air above it free. (The
		// city's own places have their floor within a centimetre.)
		if (Hit.bStartPenetrating || ((Floor-Place.EntryStandWorldCm) | Up) > 30.) { return EIs::Blocked; }
		if (Filled(World, Floor+Up*110., Turn, FVector(14., 21., 52.), FString())) { return EIs::Blocked; }
		// From what they have before them back to where they are to stand: a machine with its glass to a wall has its customer in the wall or behind it.
		const double Reach = Place.bHasHandIK ? FMath::Clamp((Place.HandIKTargetWorldCm-Place.EntryStandWorldCm) | Ahead, 0., 120.) : 0.;
		const double High = 124.;
		return Between(World, Floor+Up*High+Ahead*FMath::Max(0., Reach-4.), Floor+Up*High-Ahead*16., Place.PartId) ? EIs::Blocked : EIs::Free;
	}

	bool Beside(const UWorld& World, const FVector& Up, FSpaceSmartObjectClaim& Place, TFunctionRef<bool(const FVector&)> Taken)
	{
		if (Place.bHasSeatHip || !Place.bHasHandIK || !(Place.SlotKindMask&ESpaceSmartSlotKind::StandKioskBrowse)) { return false; }
		const FVector Ahead = Level(Place.FacingWorld, Up), Right = FVector::CrossProduct(Up, Ahead);
		const double Reach = (Place.HandIKTargetWorldCm-Place.EntryStandWorldCm) | Ahead;
		for (const double Aside : {45., -45., 75., -75., 105., -105.})
		{
			FSpaceSmartObjectClaim Other = Place;
			Other.EntryStandWorldCm += Right*Aside; Other.HandIKTargetWorldCm += Right*Aside;
			if (Taken(Other.EntryStandWorldCm)) { continue; }
			// The front has an end: what they put their hand to must still be there.
			const FVector Hand = Other.HandIKTargetWorldCm-Up*7.;
			FHitResult Hit;
			if (!World.LineTraceSingleByChannel(Hit, Hand-Ahead*Reach*.6, Hand+Ahead*25., ECC_Visibility, FCollisionQueryParams(SCENE_QUERY_STAT(PlaceFront), true), Built()) || !IsOf(Hit.GetComponent(), Place.PartId)) { continue; }
			if (Test(World, Up, Other) != EIs::Free) { continue; }
			Place = Other;
			return true;
		}
		return false;
	}

	FSpaceSmartObjectRegistry::FRoom For(const ASpaceSite& Site)
	{
		if (FParse::Param(FCommandLine::Get(), TEXT("PriorBlocked"))) { return nullptr; }
		struct FSum { int32 Asked = 0, Blocked = 0, Beside = 0; double Since = 0.; bool bSaid = false; };
		const TSharedRef<FSum> Sum = MakeShared<FSum>();
		return [Here = TWeakObjectPtr<const ASpaceSite>(&Site), Sum](FSpaceSmartObjectClaim& Place, TFunctionRef<bool(const FVector&)> Taken) -> TOptional<bool>
		{
			const ASpaceSite* Of = Here.Get();
			const UWorld* World = Of ? Of->GetWorld() : nullptr;
			if (!World || !Of->GetActorEnableCollision()) { return {}; }
			const FVector Up = Of->GetActorUpVector();
			const EIs Is = Test(*World, Up, Place);
			if (Is == EIs::NotToBeTold) { return {}; }
			const bool bBeside = Is == EIs::Blocked && Beside(*World, Up, Place, Taken), bRoom = Is == EIs::Free || bBeside;
			if (!Sum->Asked++) { Sum->Since = World->GetTimeSeconds(); }
			Sum->Blocked += !bRoom; Sum->Beside += bBeside;
			UE_LOG(LogTemp, Verbose, TEXT("[place] %s.%s %s"), *Place.PartId, *Place.SlotName, bBeside ? TEXT("moved along the front") : bRoom ? TEXT("free") : TEXT("blocked"));
			// One line for each site, when most of what is near has been wanted once.
			if (!Sum->bSaid && World->GetTimeSeconds()-Sum->Since > 40.)
			{
				Sum->bSaid = true;
				UE_LOG(LogTemp, Display, TEXT("[place] %s: %d of the %d places wanted so far are blocked by something solid, %d more have moved along their front (%d places in all)"), *Of->SiteName(), Sum->Blocked, Sum->Asked, Sum->Beside, Of->SmartObjects().LiveSlotCount());
			}
			return bRoom;
		};
	}
}
