#include "SpaceCounterService.h"
#include "SpaceCounterItems.h"
#include "Engine/AssetManager.h"
#include "Engine/StreamableManager.h"

#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "SpaceAnimInstance.h"
#include "SpaceCharacter.h"
#include "SpaceMetaHuman.h"
#include "SpaceSite.h"

namespace
{
	using SpaceCounterService::FMark;

	struct FBarTop
	{
		FVector Origin, Front, Up, Right;

		FBarTop(const FSpaceSmartObjectClaim& Slot, const FVector& Normal)
			: Origin(Slot.HandIKTargetWorldCm),
			  Front(FVector::VectorPlaneProject(Slot.FacingWorld, Normal).GetSafeNormal()),
			  Up(Normal), Right(Up.Cross(Front))
		{}

		FVector At(FMark Point) const
		{
			return Origin + Right*Point.X + Front*Point.Y + Up*Point.Z;
		}
	};
}

bool ASpaceNpc::CanTendCounter() const
{
	static const bool bRunning = !FParse::Param(FCommandLine::Get(),TEXT("NoCounterService"));
	return bRunning && !bDistantBody && bIsMetaHumanBody && IsArrivedAtSmartSlot()
		&& ActiveSmartClaim.bHasHandIK && ActiveSmartClaim.SlotKindMask == ESpaceSmartSlotKind::StandVendorCounter
		&& ActiveSmartClaim.PartId == TEXT("mkhs_upscale_cocktail_bar_4m")
		&& SpaceCounterItems::Serves(RawRole);
}

void ASpaceNpc::ClearCounter()
{
	for (UStaticMeshComponent* Item : CounterItems)
	{
		if (IsValid(Item)) { Item->DestroyComponent(); }
	}
	CounterRequest.Reset();
	CounterItems.Reset();
	CounterMotion = {};
	ServedCup = INDEX_NONE;
	EmptySpaces = 0;
}

const UStaticMeshComponent* ASpaceNpc::CounterItem(int32 Item) const
{
	return CounterItems.IsValidIndex(Item) ? CounterItems[Item].Get() : nullptr;
}

bool ASpaceNpc::BeginTableService(SpaceRefreshment::EDrink Type, FVector& PickupCm, double& AtSec)
{
	const int32 Cup = SpaceCounterService::Index(Type);
	if (!CanTendCounter() || !CounterMotion.Active || Cup < 0 || !CounterItem(Cup)
		|| !CounterItem(Cup)->IsVisible() || !CounterItem(Cup)->GetStaticMesh()) { return false; }
	ServedAt = GetWorld()->GetTimeSeconds();
	ServedCup = Cup;
	const FBarTop Bar(ActiveSmartClaim, GetActorUpVector());
	AtSec = ServedAt;
	PickupCm = Bar.At(SpaceCounterService::Edge);
	return true;
}

void ASpaceNpc::TendCounter(FSpaceNpcAnimBridgeState& State, double Dt)
{
	using namespace SpaceCounterService;
	const FBarTop Bar(ActiveSmartClaim, GetActorUpVector());
	if (CounterItems.IsEmpty())
	{
		// The working set is local to an occupied detailed station. These
		// are the same vessels and linen the player sees up close in hand.
		const bool bAsync = SpaceCounterItems::Prefetch();
		if (CounterRequest && !CounterRequest->HasLoadCompleted() && !CounterRequest->WasCanceled()) { return; }
		constexpr int32 Size = UE_ARRAY_COUNT(SpaceCounterItems::Parts);
		static_assert(Size == Count + 1);
		FSpaceHeldPropMountSpec Specs[Size]{};
		UStaticMesh* Models[Size]{};
		TArray<FSoftObjectPath> Missing;
		for (int32 Index = 0; Index < Size; ++Index)
		{
			auto& Spec = Specs[Index];
			if (!SpaceMetaHuman::FindHeldPropMountSpec(FName(SpaceCounterItems::Parts[Index]), Spec) || !Spec.MeshPath) { continue; }
			if (!bAsync) { Models[Index] = LoadObject<UStaticMesh>(nullptr, Spec.MeshPath); continue; }
			auto* Mesh = FindObject<UStaticMesh>(nullptr, Spec.MeshPath);
			if (IsValid(Mesh) && !Mesh->HasAnyFlags(RF_NeedLoad | RF_NeedPostLoad | RF_NeedPostLoadSubobjects))
			{
				Models[Index] = Mesh;
			}
			else { Missing.Add(FSoftObjectPath(FString(Spec.MeshPath))); }
		}
		if (!CounterRequest && !Missing.IsEmpty())
		{
			// A role can move onto this shift after its close-up assets were
			// released. Hold the pose until every cup is ready. Never stall.
			CounterRequest = UAssetManager::GetStreamableManager().RequestAsyncLoad(MoveTemp(Missing));
			if (CounterRequest) { return; }
		}
		if (FParse::Param(FCommandLine::Get(), TEXT("ResidentSpawnStats")))
		{
			UE_LOG(LogTemp, Display, TEXT("[service] %s seed=%d warm=%d deferred=%d missing=%d"),
				*RawRole, PortraitSeed, bAsync && !CounterRequest && Missing.IsEmpty(), int32(CounterRequest.IsValid()), Missing.Num());
		}
		for (int32 Index = 0; Index < Size; ++Index)
		{
			const auto& Spec = Specs[Index];
			UStaticMeshComponent* Item = nullptr;
			{
				if (UStaticMesh* Mesh = Models[Index])
				{
					Item = NewObject<UStaticMeshComponent>(this);
					Item->SetStaticMesh(Mesh);
					Item->SetMobility(EComponentMobility::Movable);
					Item->SetCollisionEnabled(ECollisionEnabled::NoCollision);
					Item->SetGenerateOverlapEvents(false);
					Item->SetCanEverAffectNavigation(false);
					Item->SetLightingChannels(true,true,false);
					Item->SetupAttachment(GetRootComponent());
					Item->RegisterComponent();
					Item->SetWorldScale3D(Spec.RelativeScale);
				}
			}
			CounterItems.Add(Item);
		}
		CounterRequest.Reset();
	}

	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const ASpaceCharacter* VisitorPawn = PC ? Cast<ASpaceCharacter>(PC->GetPawn()) : nullptr;
	const bool bVisitor = bInDialogue || (VisitorPawn && VisitorPawn->IsFocusingOn(this) && NearCm < 312.);
	const double Elapsed = GetWorld()->GetTimeSeconds()-ServedAt;
	Perform(CounterMotion, Dt, AppearanceSeed, bVisitor, ServedCup, Elapsed);
	const FPose& Work = CounterMotion;
	if (ServedCup >= 0 && Elapsed >= PickupAt)
	{
		EmptySpaces |= 1 << ServedCup;
		if (Elapsed > ClearAt) { ServedCup = INDEX_NONE; }
	}
	// Restock between guests. Never replace a freshly served cup under
	// the returning hand or put it on the counter twice on a menu refresh.
	if (NearCm > 565. && !bInDialogue && ServedCup < 0) { EmptySpaces = 0; }
	const FQuat Axes = FRotationMatrix::MakeFromXZ(Bar.Right, Bar.Up).ToQuat();
	for (int32 I = 0; I < CounterItems.Num(); ++I)
	{
		if (UStaticMeshComponent* Item = CounterItems[I])
		{
			const bool bCloth = I == Count;
			const bool bVisible = bCloth || (EmptySpaces & (1 << I)) == 0;
			if (Item->IsVisible() != bVisible) { Item->SetVisibility(bVisible); }
			if (!bVisible) { continue; }
			const FVector Here = Bar.At(bCloth ? Work.Linen : Work.Cups[I]);
			const FQuat Twist(Bar.Up, bCloth ? Work.Turn : .157*(I-1));
			Item->SetWorldLocationAndRotation(Here, Twist*Axes);
		}
	}
	State.Table = Work;
	State.ServiceFront = Bar.Front;
	State.LeftHandIKWorldCm = Bar.At(Work.Linen) + Bar.Up*1.49;
	State.RightHandIKWorldCm = Bar.At(Work.Fingertips);
	const FVector GuestEyes = VisitorPawn && NearCm < 415. ? VisitorPawn->InteractionHeadCm()
		: Bar.At({23.*FMath::Sin(Work.Clock*.91),176.,49.});
	const FVector CounterFocus = Work.Scrub > .31 && Work.Choice < 0
		? State.LeftHandIKWorldCm : State.RightHandIKWorldCm;
	State.LookAtWorldCm = FMath::Lerp(GuestEyes, CounterFocus + Bar.Up*19.,Work.LookDown);
	State.bHasLookAtTarget = true;
}

