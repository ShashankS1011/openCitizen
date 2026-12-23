// The second weapon. Run dry with somebody close, nobody stands there changing packs: the rifle drops on its sling and the sidearm comes
// out. It goes away again when there is time for it. Part of SpaceNpcMind.cpp, before SpaceCoverFight.inl.

static constexpr double SwapSec = .86, SwapAt = .40;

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
	const double Was = Mine.SwapFor;
	Mine.SwapFor += Dt;
	if (Was < SwapAt && Mine.SwapFor >= SwapAt)
	{
		FSpaceFightActs::FArm Now{GunBite, GunEvery, GunReach, GunBurst, GunMag, Mag};
		if (Mine.bSwapToSide)
		{
			Mine.Long = Now;
			GunBite = FMath::Max(8., Now.Bite*.95); GunEvery = .34; GunReach = 5500.; GunBurst = 1; GunMag = 12; Mag = 12;
		}
		else { GunBite = Mine.Long.Bite; GunEvery = Mine.Long.Every; GunReach = Mine.Long.Reach; GunBurst = Mine.Long.Burst; GunMag = Mine.Long.Whole; Mag = Mine.Long.Left; }
		Mine.bSideOut = Mine.bSwapToSide;
		SlingLong(Mine.bSideOut);
		ShowGun(true);
	}
	if (Mine.SwapFor >= SwapSec) { Mine.SwapFor = -1.; }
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
	Part->SetupAttachment(Body, Socket);
	Part->SetRelativeTransform(Lies);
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
