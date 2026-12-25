// The second weapon. Run dry with somebody close, nobody stands there changing packs: the rifle drops on its sling and the sidearm comes
// out. It goes away again when there is time for it. Part of SpaceNpcMind.cpp, before SpaceCoverFight.inl.

static constexpr double SwapSec = .86, SwapAt = .40;
static void KnowFighter(FNpcCombatRuntimeState& State, uint32 Seed, bool bDrilled, bool bWild);

/** Asked when the weapon in hand is empty, or nearly so. True when they are going for the other one instead of a fresh pack. */
bool ASpaceNpc::SwapArms(const AActor* Target, const bool bPacks)
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorSidearm"));
	FNpcCombatRuntimeState& State = GetNpcCombatState(this);
	FSpaceFightActs& Mine = State.Acts;
	if (bPrior || !FightActsOn() || Berth || !bIsMetaHumanBody || !Mine.bSidearm || Mine.SwapFor >= 0.) { if (!Mine.bSidearm) { SpaceFightWhy::Note(TEXT("draw the sidearm"), TEXT("run dry, but had none")); } return false; }
	const double Far = Target ? FVector::Dist(Target->GetActorLocation(), GetActorLocation()) : 1.e5;
	if (!Mine.bSideOut)
	{
		if (GunReach < 9000. || Far > 2600. || (bPacks && Far > 750. && !(Far < 1700. && (State.Cover.Stress > .3 || !State.Cover.On()))))
		{
			SpaceFightWhy::First(TEXT("draw the sidearm"), {{GunReach < 9000., TEXT("what they have in hand is a short weapon already"), GunReach}, {Far > 2600., TEXT("too far for it (cm, 2600 is the most)"), Far}, {Far >= 1700., TEXT("time enough for a fresh pack (cm, 1700 is the most)"), Far}, {true, TEXT("safe behind something, so a fresh pack instead (stress, .3 is the least)"), State.Cover.Stress}});
			return false;
		}
	}
	else if (!bPacks) { return false; } // (the rifle is empty as well)
	Mine.SwapFor = 0.;
	Mine.bSwapToSide = !Mine.bSideOut;
	Mine.Seen |= FSpaceFightActs::DrewSide;
	BurstLeft = 0;
	return true;
}

/** The change itself, half way through the movement, while the weapon is down by the leg. */
void ASpaceNpc::TickSwap(const double Dt)
{
	FSpaceFightActs& Mine = Acts();
	if (Mine.SwapFor < 0.) { return; }
	const bool bShows = SpaceFightSling::Shows();
	const SpaceFightSling::FBeats Beat = SpaceFightSling::Beats(Mine.bSwapToSide);
	const double HalfWay = bShows ? SpaceFightSling::Turns/SpaceFightSling::Rate : SwapAt, Whole = bShows ? Beat.Whole/SpaceFightSling::Rate : SwapSec;
	Mine.SwapFrame = GFrameCounter;
	if (bShows && Mine.bFloored)
	{
		// Struck down in the middle of it: whichever they had by then.
		if (Mine.SwapFor < HalfWay) { SlingLong(Mine.bSideOut); }
		Mine.bHandEmpty = false;
		Mine.SwapFor = -1.;
		return;
	}
	const double Was = Mine.SwapFor;
	Mine.SwapFor += Dt;
	if (Was < HalfWay && Mine.SwapFor >= HalfWay)
	{
		FSpaceFightActs::FArm Now{GunBite, GunEvery, GunReach, GunBurst, GunMag, Mag};
		if (Mine.bSwapToSide)
		{
			Mine.Long = Now;
			GunBite = FMath::Max(8., Now.Bite*.95); GunEvery = .34; GunReach = 5500.; GunBurst = 1; GunMag = 12; Mag = 12;
		}
		else { GunBite = Mine.Long.Bite; GunEvery = Mine.Long.Every; GunReach = Mine.Long.Reach; GunBurst = Mine.Long.Burst; GunMag = Mine.Long.Whole; Mag = Mine.Long.Left; }
		Mine.bSideOut = Mine.bSwapToSide;
		if (!bShows) { SlingLong(Mine.bSideOut); }
		ShowGun(true);
	}
	if (bShows && Body)
	{
		// Out of the hand where Epic's movement lets go of it, and across to its place; then the hand is empty until it has the other.
		// (The one vanished and the other was there, in one frame, both hands before the belly.)
		using namespace SpaceFightSling;
		const FRig& Rig = Of(Body);
		const double T = Mine.SwapFor*Rate;
		if (Was*Rate < Beat.Lets && T >= Beat.Lets) { Mine.SwapFrom = InHand(*Body, HeldPropMeshComp, Mine.bSwapToSide ? Rig.Long : Rig.Side); }
		const double Gone = 1.-Ease(T, Beat.Lets, Beat.Away), Has = Mine.SwapFor < HalfWay ? 0. : Ease(T, Beat.Takes, Beat.Comes);
		const FVector Off(0., 4., 0.);
		Mine.bHandEmpty = T >= Beat.Lets && Has < 1.;
		UStaticMeshComponent* Side = Mine.Holstered.Get();
		if (T >= Beat.Lets && (Mine.bSwapToSide || Has < 1.)) { SlingLong(true); }
		if (!Mine.bSwapToSide && Has >= 1.) { SlingLong(false); }
		UStaticMeshComponent* Long = Mine.Slung.Get();
		if (Mine.bSwapToSide)
		{
			if (Long && Rig.bHas) { PutRound(*Long, Rig.Long, Rig.Flank, Mine.SwapFrom, Gone); }
			if (Side) { Put(*Side, Rig.Side, InHand(*Body, HeldPropMeshComp, Rig.Side), Has, Off); Side->SetVisibility(Has < 1.); }
		}
		else
		{
			if (Side) { Put(*Side, Rig.Side, Mine.SwapFrom, T < Beat.Lets ? 0. : Gone, Off); Side->SetVisibility(T >= Beat.Lets); }
			if (Long && Rig.bHas) { PutRound(*Long, Rig.Long, Rig.Flank, InHand(*Body, HeldPropMeshComp, Rig.Long), Has); }
		}
		if (bGunShown && HeldPropMeshComp) { HeldPropMeshComp->SetVisibility(!Mine.bHandEmpty); }
	}
	if (Mine.SwapFor >= Whole) { Mine.SwapFor = -1.; Mine.bHandEmpty = false; }
}

/** The belt with the holster on it, on everybody who has a second weapon, from when they are first met: nobody grows one in the middle of a fight. */
void ASpaceNpc::WearHarness()
{
	if (!SpaceFightSling::Shows() || !FightActsOn() || Berth || !bIsMetaHumanBody || !Body || !bFighter || GunBite <= 0. || bLaidDown) { return; }
	FNpcCombatRuntimeState& State = GetNpcCombatState(this);
	FSpaceFightActs& Mine = State.Acts;
	if (!Mine.bKnown)
	{
		if (!State.Cover.bKnown) { State.Cover.Know(AppearanceSeed ^ static_cast<uint32>(PersonId*7919+GetUniqueID()), Skill); }
		const bool bWildSide = RawRole == TEXT("raider") || bLeavesWhenBroken || SideCache == static_cast<int32>(ESpaceFaction::Kites);
		KnowFighter(State, AppearanceSeed+static_cast<uint32>(PersonId), !bWildSide && (RawRole == TEXT("guard") || bCrew || Skill >= 2), bWildSide);
	}
	if (!Mine.bSidearm || (GunReach < 9000. && !Mine.bSideOut)) { return; }
	const USkeletalMeshComponent* On = Body;
	if (USceneComponent* Had = Mine.Harness.Get(); Had && Had->GetAttachParent() != On)
	{
		// (Somebody else's body by now.)
		Had->DestroyComponent();
		if (Mine.Holstered.IsValid()) { Mine.Holstered->DestroyComponent(); }
		Mine.Harness = nullptr;
		Mine.Holstered = nullptr;
	}
	if (!Mine.Harness.IsValid())
	{
		Mine.Harness = SpaceFightSling::Harness(*this, Body);
		if (!Mine.Harness.IsValid()) { return; }
		Mine.Holstered = SpaceFightSling::Hang(*this, Body, TEXT("weapon_pistol_holstered"));
		if (Mine.Holstered.IsValid()) { Mine.Holstered->SetRelativeTransform(SpaceFightSling::Of(Body).Side); Mine.Holstered->SetCullDistance(9000.f); }
	}
	if (UStaticMeshComponent* Side = Mine.Holstered.Get(); Side && !Mine.InSwap())
	{
		const bool bThere = !Mine.bSideOut && ActiveHeldPropId != TEXT("weapon_pistol");
		if (Side->IsVisible() != bThere) { Side->SetVisibility(bThere); Side->SetRelativeTransform(SpaceFightSling::Of(Body).Side); }
	}
}

/** The rifle across the back while the other is in the hand. */
void ASpaceNpc::SlingLong(const bool bSlung)
{
	FSpaceFightActs& Mine = Acts();
	if (!bSlung) { if (Mine.Slung.IsValid()) { Mine.Slung->DestroyComponent(); } Mine.Slung = nullptr; return; }
	FSpaceHeldPropMountSpec Spec;
	if (Mine.Slung.IsValid() || !Body || !SpaceMetaHuman::FindHeldPropMountSpec(TEXT("weapon_rifle_holstered"), Spec) || !Spec.MeshPath) { return; }
	UStaticMesh* Shape = LoadObject<UStaticMesh>(nullptr, Spec.MeshPath);
	if (!Shape) { return; }
	FName Socket = NAME_None;
	const FTransform Lies = SpaceMetaHuman::ResolveHeldPropAttachment(Body, Spec, Socket);
	UStaticMeshComponent* Part = NewObject<UStaticMeshComponent>(this);
	Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Part->SetCanEverAffectNavigation(false);
	Part->SetGenerateOverlapEvents(false);
	Part->SetStaticMesh(Shape);
	const SpaceFightSling::FRig* Rig = SpaceFightSling::Close() ? &SpaceFightSling::Of(Body) : nullptr;
	const bool bClose = Rig && Rig->bHas;
	Part->SetupAttachment(Body, bClose ? SpaceFightSling::Bone() : Socket);
	Part->SetRelativeTransform(bClose ? Rig->Long : Lies);
	Part->RegisterComponent();
	Mine.Slung = Part;
}

/** Back to what they came with, at once: when the fight is long over, or they are somebody else's business. */
void ASpaceNpc::PutSidearmAway()
{
	FSpaceFightActs& Mine = Acts();
	if (!Mine.bSideOut) { return; }
	Mine.bSwapToSide = false;
	Mine.SwapFor = 0.;
}
