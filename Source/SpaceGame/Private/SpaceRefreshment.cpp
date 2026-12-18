#include "SpaceRefreshment.h"

#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "SpaceAnimInstance.h"
#include "SpaceCharacter.h"
#include "SpaceGameMode.h"
#include "SpaceMetaHuman.h"
#include "Engine/World.h"
#include "SpaceSite.h"

namespace
{
	FName VesselFor(const SpaceRefreshment::EDrink Type)
	{
		using SpaceRefreshment::EDrink;
		switch (Type)
		{
		case EDrink::Roast: return FName(TEXT("prop_coffee_cup"));
		case EDrink::Spice: return FName(TEXT("prop_spice_tea_cup"));
		case EDrink::Tea: return FName(TEXT("prop_tea_cup"));
		default: return NAME_None;
		}
	}
}

FString ASpaceCharacter::DrinkName() const
{
	using SpaceRefreshment::EDrink;
	switch (Refreshment.Drink)
	{
	case EDrink::Roast: return TEXT("Dockside roast");
	case EDrink::Spice: return TEXT("Kharis spice tea");
	case EDrink::Tea: return TEXT("Orchard tea");
	default: return FString();
	}
}

bool ASpaceCharacter::CanHoldDrink() const
{
	return bBodyBuilt && IsValid(GetMesh()) && !Carried && !bRiding && !bSeatedInShip && !IsDown()
		&& !bPlayerCoverClaimActive && !TraversalController.IsActive()
		&& (!bPlayerSmartClaimActive || ActivePlayerSmartClaim.bHasSeatHip
			|| (ActivePlayerSmartClaim.SlotKindMask & ESpaceSmartSlotKind::SitAny) != 0u);
}

bool ASpaceCharacter::ShowDrink(const SpaceRefreshment::EDrink Type)
{
	if (!CanHoldDrink()) { return false; }
	FSpaceHeldPropMountSpec Spec;
	if (!SpaceMetaHuman::FindHeldPropMountSpec(VesselFor(Type), Spec) || !Spec.MeshPath) { return false; }
	UStaticMesh* PropMesh = LoadObject<UStaticMesh>(nullptr, Spec.MeshPath);
	if (!PropMesh) { return false; }
	FName Socket;
	const FTransform Relative = SpaceMetaHuman::ResolveHeldPropAttachment(GetMesh(), Spec, Socket);
	if (!GetMesh()->DoesSocketExist(Socket)) { return false; }
	if (!PersonalItem)
	{
		PersonalItem = NewObject<UStaticMeshComponent>(this, TEXT("ServiceItem"));
		PersonalItem->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		PersonalItem->SetGenerateOverlapEvents(false);
		PersonalItem->SetCanEverAffectNavigation(false);
		PersonalItem->SetupAttachment(GetMesh(), Socket);
		PersonalItem->RegisterComponent();
	}
	if (!PersonalItem->AttachToComponent(GetMesh(), FAttachmentTransformRules::SnapToTargetNotIncludingScale, Socket))
	{
		return false;
	}
	Hold(ESpaceItem::Hands);
	FinishPendingWeaponSwapImmediately();
	PersonalItem->SetStaticMesh(PropMesh);
	PersonalItem->SetRelativeTransform(Relative);
	PersonalItem->SetVisibility(true);
	return true;
}

bool ASpaceCharacter::AcceptDrink(const SpaceRefreshment::EDrink Type, ASpaceNpc* Server)
{
	if (!Refreshment.CanReceive() || !ShowDrink(Type)) { return false; }
	StowReceiver();
	if (!Refreshment.Receive(Type)) { return false; }
	OrderStart = -100.;
	// The paid portion belongs to the guest immediately. Only its visible
	// presentation waits for the server, even if the player walks away.
	if (Server && Server->BeginTableService(Type, OrderEdge, OrderStart))
	{
		OrderServer = Server;
		const auto& Counter = Server->GetActiveSmartClaim();
		OrderFront = FVector::VectorPlaneProject(Counter.FacingWorld,GetActorUpVector()).GetSafeNormal();
		PersonalItem->SetVisibility(false);
	}
	return true;
}

bool ASpaceCharacter::ReceivingDrinkFrom(const ASpaceNpc* Server) const
{
	return OrderStart >= 0. && Refreshment.bOut && Server && OrderServer.Get() == Server &&
		GetWorld()->GetTimeSeconds() - OrderStart < SpaceCounterService::ClearAt;
}

void ASpaceCharacter::StowDrink()
{
	if (!Refreshment.bOut) { return; }
	Refreshment.Stow();
	OrderStart = -100.;
	if (PersonalItem) { PersonalItem->SetVisibility(false); }
}

void ASpaceCharacter::TickRefreshment(FCommands& Input, const float Dt)
{
	if (Refreshment.bOut && (!CanHoldDrink() || Input.bToggleCover || Input.bJump))
	{
		StowDrink();
	}
	if (OrderStart >= 0. && Refreshment.bOut)
	{
		const double Age = GetWorld()->GetTimeSeconds() - OrderStart;
		const FVector Up = GetActorUpVector();
		const FVector Forward = FVector::VectorPlaneProject(LookDirection(),Up).GetSafeNormal();
		const FVector Right = Up.Cross(Forward);
		const FVector ToCup = FVector::VectorPlaneProject(OrderEdge-GetActorLocation(),Up);
		const auto Stand = SpaceCounterService::Guest;
		const FVector Remaining = ToCup + OrderFront*Stand.Y + Up.Cross(OrderFront)*Stand.X;
		// Approach only while the guest is engaged and standing. Preserve
		// player input, gravity and capsule collision the entire way.
		const bool bLeaving = FMath::Abs(Input.Forward) + FMath::Abs(Input.Right) > .04 || Input.bToggleDrink;
		if (Age < SpaceCounterService::PickupAt && bLeaving)
		{
			StowDrink();
			Input.bToggleDrink = false;
			return;
		}
		if (Age < SpaceCounterService::EndStep && !bPlayerSmartClaimActive && !OrderFront.IsZero()
			&& bGroundFound && Forward.Dot(OrderFront) < -.22 && ToCup.Dot(OrderFront) < -15.)
		{
			const double Steering = FMath::Atan2(-Right.Dot(OrderFront),-Forward.Dot(OrderFront));
			Input.YawRad = FMath::Clamp(Steering,-1.47*Dt,1.47*Dt);
			const FVector Wish = Remaining.GetSafeNormal() * SpaceCounterService::StepAmount(Age,Remaining.Size());
			Input.Forward = Wish.Dot(Forward);
			Input.Right = Wish.Dot(Right);
			Input.bWalk = true;
		}
		if (Age >= SpaceCounterService::PickupAt && PersonalItem && !PersonalItem->IsVisible())
		{
			// A blocked approach or a seat across the room is not a valid
			// handoff. Keep the purchased portion available without a pop.
			if (ToCup.SizeSquared() > FMath::Square(73.) || ToCup.Dot(Forward) < 9.)
			{
				StowDrink();
				if (auto* Realm = GetWorld()->GetAuthGameMode<ASpaceGameMode>())
				{
					Realm->Announce(TEXT("Drink packed. Press 4 to take it out."));
				}
				return;
			}
			PersonalItem->SetVisibility(true);
		}
		if (Age < SpaceCounterService::ClearAt)
		{
			bDrinkButtonDown = Input.bFire;
			Input.bFire = Input.bMelee = Input.bRun = false;
			return;
		}
		OrderStart = -100.;
	}
	if (Input.bToggleDrink && !Refreshment.CanReceive())
	{
		if (Refreshment.bOut) { StowDrink(); }
		else if (ShowDrink(Refreshment.Drink)) { Refreshment.Resume(); }
	}
	// A held mouse button spanning the last sip cannot start a new action.
	const bool bPressed = Input.bFire;
	if (Refreshment.bOut || bDrinkButtonDown)
	{
		Input.bFire = false;
		Input.bMelee = false;
		if (Refreshment.bOut)
		{
			Input.bRun = false;
			if (bPressed && !bDrinkButtonDown) { Refreshment.Sip(); }
			if (Refreshment.Tick(Dt)) { Heal(2.); }
			if (!Refreshment.bOut && PersonalItem) { PersonalItem->SetVisibility(false); }
		}
		bDrinkButtonDown = bPressed;
	}
}

void ASpaceCharacter::SyncDrinkPose(FSpaceNpcAnimBridgeState& State) const
{
	State.CupMotion = {};
	State.ReceiveAlpha = 0.f;
	if (!Refreshment.bOut || !CanHoldDrink())
	{
		// A free seat's prop pool is a suggestion for residents. It must not
		// cause the player to mime holding a cup before an order is placed.
		if (State.bInSmartObjectSlot && State.bHasSeatHipTarget) { State.HeldPropId = NAME_None; }
		return;
	}
	if (OrderStart >= 0.)
	{
		State.ReceiveTargetWorldCm = OrderEdge;
		State.ReceiveAlpha = static_cast<float>(SpaceCounterService::Take(GetWorld()->GetTimeSeconds()-OrderStart));
	}
	State.HeldPropId = VesselFor(Refreshment.Drink);
	State.CupMotion = SpaceRefreshment::PoseAt(Refreshment.Time);
}
