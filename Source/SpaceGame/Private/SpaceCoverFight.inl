// The fight from behind things (SpaceCoverMind.h). A person finds something solid between them and whoever is shooting, gets to it
// while a friend keeps the other side busy, waits pressed against it, and comes out for a burst or two when the moment is theirs.
// Being shot near keeps them in; being shot round moves them; being hurt sends them back.

const FSpaceCoverMind* ASpaceNpc::CoverMind() const
{
	const FNpcCombatRuntimeState* State = FindNpcCombatState(this);
	return State ? &State->Cover : nullptr;
}

FVector ASpaceNpc::ChestPoint() const
{
	// Kneeling or leaning, the chest is not where it is on somebody stood up.
	const FSpaceCoverMind* Mind = CoverMind();
	if (((Mind && Mind->Weight > .3) || bLaidDown) && Body && bIsMetaHumanBody)
	{
		static const FName Spine(TEXT("spine_04"));
		if (Body->DoesSocketExist(Spine)) { return Body->GetSocketLocation(Spine); }
	}
	return GetActorLocation()+Up*ChestCm;
}

static FVector ChestOf(const AActor* Target, const FVector& Up)
{
	const ASpaceNpc* Npc = Cast<ASpaceNpc>(Target);
	return Npc ? Npc->ChestPoint() : Target->GetActorLocation()+Up*(ChestCm-6.);
}

bool ASpaceNpc::MuzzleLine(FVector& At, FVector& Along) const
{
	const UStaticMeshComponent* Held = HeldPropMeshComp;
	if (!Held || !Held->GetStaticMesh() || !Held->IsVisible() || !bIsMetaHumanBody) { return false; }
	const FBox Box = Held->GetStaticMesh()->GetBoundingBox();
	const FTransform& Frame = Held->GetComponentTransform();
	At = Frame.TransformPosition(FVector(Box.Max.X, 0., FMath::Lerp(Box.Min.Z, Box.Max.Z, .62)));
	Along = Frame.GetUnitAxis(EAxis::X);
	return true;
}

void ASpaceNpc::Whistle(UWorld* World, const FVector& FromCm, const FVector& ToCm, const AActor* By)
{
	if (!OwnCoverFight() || !World) { return; }
	const ASpaceNpc* Shooter = Cast<ASpaceNpc>(By);
	for (AActor* Each : Everyone(World))
	{
		ASpaceNpc* Npc = Cast<ASpaceNpc>(Each);
		if (!Npc || Npc == By || Npc->IsDead() || !Npc->bFighter || Npc->Berth || (Shooter && Shooter->Side() == Npc->Side())) { continue; }
		const FVector Head = Npc->ChestPoint()+Npc->Up*22.;
		const double Passed = FMath::PointDistToSegment(Head, FromCm, ToCm);
		if (Passed > 150.) { continue; }
		FSpaceCoverMind& Mind = GetNpcCombatState(Npc).Cover;
		const double Near = 1.-Passed/150.;
		Mind.Stress = FMath::Min(1., Mind.Stress+.07+.15*Near);
		Mind.Flinch = FMath::Max(Mind.Flinch, .35+.65*Near);
		Mind.MissFromCm = FromCm;
		// (From further off than the shot itself is heard, a round past the ear woke nobody.)
		static const bool bPriorHears = FParse::Param(FCommandLine::Get(), TEXT("PriorHears"));
		if (!bPriorHears) { Npc->Acts().UnderFireAt = World->GetTimeSeconds(); if (Npc->Mood == EMood::Calm || Npc->Mood == EMood::Search) { Npc->Warn(By ? By->GetActorLocation() : FromCm, const_cast<AActor*>(By)); } }
	}
}

void ASpaceNpc::ShapeBehindCover(const bool bOn)
{
	if (!bOn)
	{
		if (CoverShape.IsValid() && CoverShape->GetCollisionEnabled() != ECollisionEnabled::NoCollision)
		{
			CoverShape->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Capsule->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
		}
		return;
	}
	if (!Body || !Body->DoesSocketExist(TEXT("neck_01"))) { return; }
	if (!CoverShape.IsValid())
	{
		UCapsuleComponent* Shape = NewObject<UCapsuleComponent>(this);
		Shape->InitCapsuleSize(21.f, 44.f);
		Shape->SetUsingAbsoluteLocation(true);
		Shape->SetUsingAbsoluteRotation(true);
		Shape->SetUsingAbsoluteScale(true);
		Shape->SetCollisionObjectType(ECC_Pawn);
		Shape->SetCollisionResponseToAllChannels(ECR_Ignore);
		Shape->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
		Shape->SetCanEverAffectNavigation(false);
		Shape->SetupAttachment(Capsule);
		AddInstanceComponent(Shape);
		Shape->RegisterComponent();
		CoverShape = Shape;
	}
	if (CoverShape->GetCollisionEnabled() == ECollisionEnabled::NoCollision || Capsule->GetCollisionResponseToChannel(ECC_Visibility) == ECR_Block)
	{
		CoverShape->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
		Capsule->SetCollisionResponseToChannel(ECC_Visibility, ECR_Ignore);
	}
	const FVector Hips = Body->GetSocketLocation(TEXT("pelvis"))-Up*8., Crown = Body->GetSocketLocation(TEXT("head"))+Up*15.;
	const FVector Spine = Crown-Hips;
	CoverShape->SetCapsuleHalfHeight(static_cast<float>(FMath::Max(Spine.Size()*.5, 22.)));
	CoverShape->SetWorldLocationAndRotation((Hips+Crown)*.5, FRotationMatrix::MakeFromZ(Spine).ToQuat());
}

void ASpaceNpc::LeaveCover(const int32 Line)
{
	FSpaceCoverMind& Mind = GetNpcCombatState(this).Cover;
	if (Mind.Claim != INDEX_NONE && Site) { Site->SmartObjects().ReleaseClaim(Mind.Claim, SmartClaimantId); }
	Mind.Claim = INDEX_NONE;
	// (A run cut short, by a blow or a charge or somebody to help, was left a run with no way to go. That was taken for having got there: they stood in the
	// open and aimed for two to five seconds before they thought of cover again.)
	if (Mind.On() || (FSpaceCoverMind::HoldsCourse() && Mind.Phase == FSpaceCoverMind::EPhase::Dash)) { Mind.To(FSpaceCoverMind::EPhase::Open, Line); }
	Acts().bWantThrow = false;
	Mind.bSpot = false;
	Mind.bCovering = false;
	Mind.PlanIn = FMath::Min(Mind.PlanIn, .3);
	Mind.Legs.Reset();
	bInCover = bCoverLow = bPeeking = false;
	SpaceCoverSquad::Done(this);
	SpaceCoverSquad::MoveDone(this);
}

/** Does this way lead right by somebody who is shooting at them? (They ran past an enemy at arm's length to a wall behind him, met him half way, and both
 * stopped dead. Nine runs in five minutes ended like that. Whoever is as near as that already may go any way that takes them off.) */
static bool PastFoe(const ASpaceNpc* Who, const FVector& FromCm, TConstArrayView<FVector> Legs)
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorPastFoes"));
	if (bPrior) { return false; }
	for (AActor* Each : Everyone(Who->GetWorld()))
	{
		const ASpaceNpc* Other = Cast<ASpaceNpc>(Each);
		if (!Other || Other == Who || Other->Side() == Who->Side() || !Other->IsFighting() || Other->IsOutOfIt()) { continue; }
		const FVector At = Other->Feet();
		const double Now = FVector::Dist(At, FromCm), Least = FMath::Min(480., Now-30.);
		FVector From = FromCm;
		for (const FVector& Leg : Legs) { if (FMath::PointDistToSegment(At, From, Leg) < Least) { return true; } From = Leg; }
	}
	return false;
}

static FVector OffFallen(UWorld* World, const FVector& At, const FVector& Up, double Within, const ASpaceNpc* Who, const ASpaceNpc* But); // (SpaceFightActs.inl)
/** Whether somebody lies there, from head to boots. (Asked by where they had stood, one knelt for nine seconds on the legs of a wounded enemy.) */
static bool OnFallen(const ASpaceNpc& Who, const FVector& At, const FVector& Up, const double Within)
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorOffLain"));
	return !bPrior && !OffFallen(Who.GetWorld(), At, Up, Within, &Who, nullptr).IsZero();
}

/** Whose place this is already: where somebody stands, and from the moment they make up their mind, where they are going. An arm's length belongs to everybody.
 * (Open ground only counted for less with a friend on it: somebody ran eight metres to stand in the back of another at a wall's end, a rifle through them.) */
static const ASpaceNpc* PlaceOf(const ASpaceNpc& Who, const FVector& At, const double Within)
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorOwnPlace"));
	if (bPrior) { return nullptr; }
	for (AActor* Each : Everyone(Who.GetWorld()))
	{
		const ASpaceNpc* Other = Cast<ASpaceNpc>(Each);
		if (!Other || Other == &Who || Other->IsOutOfIt()) { continue; }
		const FVector Stands = Other->Feet();
		if (FVector::DistSquared(Stands, At) > FMath::Square(4000.)) { continue; }
		const FSpaceCoverMind* Its = Other->IsFighting() ? Other->CoverMind() : nullptr;
		const bool bRuns = Its && Its->Phase == FSpaceCoverMind::EPhase::Dash && !Its->Legs.IsEmpty();
		if (bRuns ? FVector::Dist(Its->GoalCm, At) < Within : Other->StreetVelocityCm() < 60. && FVector::Dist(Stands, At) < Within) { return Other; }
		if (Its && Its->bSpot && (FVector::Dist(Its->Spot.StandCm, At) < Within || (Its->Spot.bRound && FVector::Dist(Its->Spot.OutCm, At) < Within*.8))) { return Other; }
	}
	return nullptr;
}

/** Somewhere better than here, if there is anywhere. Back is for somebody hurt; otherwise nearer or further round as suits them. */
bool ASpaceNpc::PlanCover(AActor* Target, const bool bBack, const bool bAnyShelter)
{
	const FSpaceFightCost::FScope Cost(FSpaceFightCost::Plan);
	FNpcCombatRuntimeState& State = GetNpcCombatState(this);
	FSpaceCoverMind& Mind = State.Cover;
	const FVector Them = Target->GetActorLocation()-Up*91.;
	const FVector Gap = FVector::VectorPlaneProject(Them-FloorAt, Up);
	const double Far = Gap.Size();
	const FVector Toward = Gap.GetSafeNormal(UE_SMALL_NUMBER, Facing);
	const bool bPistol = GunReach < 9000.;
	// Boldness and a fight that is getting nowhere bring them closer.
	const double Liked = FMath::Clamp((bPistol ? 1150. : 1900.)*FMath::Lerp(1.25, .62, Mind.Bold)*FMath::Clamp(1.1-MoodFor/80., .6, 1.), 650., 2600.);
	SpaceCoverGround::FAsk Ask;
	Ask.World = GetWorld();
	Ask.FloorCm = FloorAt;
	Ask.ThreatFloorCm = Them;
	Ask.ThreatChestCm = Target->GetActorLocation()+Up*ChestCm;
	Ask.Up = Up;
	Ask.RadiusCm = bBack ? 1300. : 1250.;
	Ask.bHide = bAnyShelter;
	// Twice out without a shot: further afield, and less particular.
	const bool bWide = bAnyShelter || (Mind.bSpot && Mind.Blocked >= 2);
	if (bWide) { Ask.RadiusCm = 2300.; }
	if (Mind.bPush) { Ask.RadiusCm = 1700.; }
	Ask.Turn = Chance();
	Ask.Ignore = &Everyone(GetWorld());
	if (!bBack && Far > Liked+500.) { Ask.Seeds.Add(FloorAt+Toward*FMath::Min(900., Far-Liked)); }
	for (const double Sign : {1., -1.}) { Ask.Seeds.Add(Them-FQuat(Up, Sign*(.5+.5*Chance())).RotateVector(Toward)*FMath::Min(Liked, Far)); }
	// The marks people have set out are looked at first, and the one used is kept for them.
	FSpaceSmartObjectClaim Mark;
	FVector MarkPeek;
	uint8 MarkWay = 0;
	bool bMark = false;
	if (Site && Site->SmartObjects().LiveSlotCount() > 0)
	{
		if (SmartClaimantId <= 0) { SmartClaimantId = AllocateCombatSmartClaimantId(); }
		if (Mind.Claim != INDEX_NONE) { Site->SmartObjects().ReleaseClaim(Mind.Claim, SmartClaimantId); Mind.Claim = INDEX_NONE; }
		bMark = Site->SmartObjects().ClaimBestTacticalCover(FloorAt, Them, 15.f, SmartClaimantId, Mark, MarkPeek, MarkWay);
		if (bMark) { Ask.Seeds.Insert(Mark.EntryStandWorldCm, 0); }
	}
	// Somebody behind something is shot at where they come out from it. Anybody else may lean a pace either way.
	const ASpaceNpc* Dug = Cast<ASpaceNpc>(Target);
	const FSpaceCoverMind* Hidden = Dug ? Dug->CoverMind() : nullptr;
	if (Hidden && Hidden->On())
	{
		const SpaceCoverGround::FSpot& At = Hidden->Spot;
		if (At.bRound) { Ask.Shown.Add(At.EdgeCm+At.Along*10.+At.Normal*20.+Up*(At.bLow ? 86. : 136.)); }
		if (At.bOver) { Ask.Shown.Add(At.WallCm+At.Normal*24.+Up*(At.TopCm+14.)); }
	}
	else
	{
		const FVector Across = Up^Toward;
		for (const FVector& Off : {Across*95., -Across*95., Up*34.}) { Ask.Shown.Add(Ask.ThreatChestCm+Off); }
	}
	static const bool bPriorFloor = FParse::Param(FCommandLine::Get(), TEXT("PriorStandBuilt"));
	FCollisionQueryParams Boots(FName(TEXT("CoverFloor")), false, this);
	const auto& Treads = WalkableSurfaces(GetWorld(), Boots);
	// How high the first thing under a boot lies over a floor.
	const auto Rise = [&](const FVector& At)
	{
		FHitResult Hit;
		return GetWorld()->LineTraceSingleByChannel(Hit, At+Up*36., At-Up*24., ECC_Visibility, Boots, Treads) && !Hit.bStartPenetrating && !NoFloor(Hit) ? (Hit.ImpactPoint-At) | Up : 0.;
	};
	// (Where it finds no footing on what is built it answers with the land beneath: nobody can stand there, in the paving to the shins.)
	const auto Floor = [&](const FVector& At, FVector& Out) { return FloorUnder(At, Out) && (bPriorFloor || Rise(Out) < 4.); };
	const double LeastLow = LeastLowCm();
	TArray<SpaceCoverGround::FSpot> Found = SpaceCoverGround::Find(Ask, Floor, 14);

	FCollisionQueryParams Query(FName(TEXT("CoverWay")), false, this);
	Query.AddIgnoredActors(*Ask.Ignore);
	const auto Open = [&](const FVector& A, const FVector& B)
	{
		FHitResult Hit;
		if (FVector::Dist(A, B) < 12.) { return true; }
		const auto Swept = [&](const FVector& From) { return GetWorld()->SweepSingleByChannel(Hit, From+Up*92., B+Up*92., FRotationMatrix::MakeFromZ(Up).ToQuat(), ECC_Visibility, FCollisionShape::MakeCapsule(26.f, 60.f), Query); };
		// (somebody brushing against a rail can still step away from it)
		return !Swept(A) || (Hit.bStartPenetrating && FVector::Dist(A, B) > 60. && !Swept(A+(B-A).GetSafeNormal()*38.));
	};
	const auto Way = [&](const SpaceCoverGround::FSpot& Spot, TArray<FVector>& Legs)
	{
		Legs.Reset();
		if (Open(FloorAt, Spot.StandCm)) { Legs.Add(Spot.StandCm); return true; }
		if (FVector Take, Land; VaultOn(Spot.StandCm, Take, Land) && Open(FloorAt, Take) && Open(Land, Spot.StandCm)) { Legs = {Take, Spot.StandCm}; State.Acts.VaultAt = Take; return true; }
		const FVector Round = Spot.EdgeCm+Spot.Along*70.+Spot.Normal*50.;
		if (Open(FloorAt, Round) && Open(Round, Spot.StandCm)) { Legs = {Round, Spot.StandCm}; return true; }
		if (Mind.bSpot)
		{
			const FVector Off = Mind.Spot.EdgeCm+Mind.Spot.Along*75.+Mind.Spot.Normal*45.;
			if (Open(FloorAt, Off))
			{
				if (Open(Off, Spot.StandCm)) { Legs = {Off, Spot.StandCm}; return true; }
				if (Open(Off, Round) && Open(Round, Spot.StandCm)) { Legs = {Off, Round, Spot.StandCm}; return true; }
			}
		}
		// Among stalls and planters: by way of any open ground that sees both ends of it.
		const FVector Straight = FVector::VectorPlaneProject(Spot.StandCm-FloorAt, Up).GetSafeNormal();
		const double Whole = FVector::Dist(Spot.StandCm, FloorAt);
		for (const double Turn : {.45, -.45, .9, -.9, 1.4, -1.4, 2., -2.})
		{
			for (const double Share : {.45, .85})
			{
				FVector By;
				if (!FloorUnder(FloorAt+FQuat(Up, Turn).RotateVector(Straight)*FMath::Clamp(Whole*Share, 140., 900.), By) || FMath::Abs((By-FloorAt) | Up) > 120.) { continue; }
				if (!Open(FloorAt, By)) { continue; }
				if (Open(By, Spot.StandCm)) { Legs = {By, Spot.StandCm}; return true; }
				if (Open(By, Round) && Open(Round, Spot.StandCm)) { Legs = {By, Round, Spot.StandCm}; return true; }
			}
		}
		return false;
	};
	// What is drawn under their boots, and not only what is there to walk on: on the step at the foot of a wall both feet stood 23 cm over their own
	// floor, knees up, for as long as they waited there. They stand on it, or a hand further out where it is level, or somewhere else.
	static const bool bPriorLedge = FParse::Param(FCommandLine::Get(), TEXT("PriorLedge"));
	TArray<double> Uneven;
	Uneven.Init(0., Found.Num());
	if (!bPriorLedge)
	{
		FCollisionQueryParams Seen(FName(TEXT("CoverLedge")), true, this);
		const auto& Drawn = WalkableSurfaces(GetWorld(), Seen);
		const auto Lies = [&](const FVector& At, double& High)
		{
			FHitResult Hit;
			const bool bHas = GetWorld()->LineTraceSingleByChannel(Hit, At+Up*36., At-Up*24., ECC_Visibility, Seen, Drawn) && !Hit.bStartPenetrating && (Hit.ImpactNormal | Up) > .7 && !Cast<ASpaceNpc>(Hit.GetActor());
			High = bHas ? (Hit.ImpactPoint-At) | Up : 0.;
			return bHas;
		};
		for (int32 I = 0; I < Found.Num(); ++I)
		{
			SpaceCoverGround::FSpot& Spot = Found[I];
			double Best = 1.e3, BestOut = 0., BestLift = 0.;
			for (const double Out : {0., 10., 20.})
			{
				double A = 0., B = 0.;
				const FVector At = Spot.StandCm+Spot.Normal*Out;
				if (!Lies(At-Spot.Along*17., A) || !Lies(At+Spot.Along*17., B)) { continue; }
				const double Off = FMath::Abs(A-B)+Out*.12;
				if (Off < Best-.5) { Best = Off; BestOut = Out; BestLift = (A+B)*.5; }
				if (Best < 5.) { break; }
			}
			if (Best > 900.) { continue; }
			Uneven[I] = Best-BestOut*.12;
			Spot.StandCm += Spot.Normal*BestOut;
			if (Uneven[I] > 7. || FMath::Abs(BestLift) < 4.) { continue; }
			// (The wall is measured from their floor: that much less of it is left over it.)
			const FVector Lift = Up*BestLift;
			Spot.StandCm += Lift; Spot.WallCm += Lift; Spot.EdgeCm += Lift;
			if (Spot.TopCm < SpaceCoverGround::Sky) { Spot.TopCm -= BestLift; }
		}
	}
	struct FRank { int32 Index; double Score; };
	TArray<FRank> Ranks;
	FMemory::Memzero(Mind.Why); Mind.BestScore = -99.;
	const ASpaceCharacter* Player = PlayerOf(GetWorld());
	for (int32 I = 0; I < Found.Num(); ++I)
	{
		const SpaceCoverGround::FSpot& Spot = Found[I];
		const double Range = FVector::Dist(Spot.StandCm, Them), Walk = FVector::Dist(Spot.StandCm, FloorAt);
		if (Range < 420. || (bBack && Range < Far+180.)) { ++Mind.Why[0]; continue; }
		if (!SpaceCoverNotHere().IsZero() && FVector::Dist(Spot.StandCm, SpaceCoverNotHere()) < 260.) { continue; }
		if (Mind.bSpot && FVector::Dist(Spot.StandCm, Mind.Spot.StandCm) < (FSpaceCoverMind::HoldsCourse() ? 150. : 90.)) { continue; } // (nobody gets up for a metre)
		if (Mind.Refuses(Spot.StandCm, FloorAt, GetWorld()->GetTimeSeconds())) { ++Mind.Why[1]; continue; }
		// Too low for the length of their back: their head would stand over it.
		if (Spot.bLow && Spot.TopCm < LeastLow && !bAnyShelter && !bPriorFloor) { ++Mind.Why[2]; continue; }
		// (And for want of any other a little lower, but no more: behind 78 cm they folded up until a shin was in their ribs.)
		static const bool bPriorLowest = FParse::Param(FCommandLine::Get(), TEXT("PriorLowest"));
		if (Spot.bLow && Spot.TopCm < LeastLow-8. && !bPriorLowest) { continue; }
		double Score = 5.-FMath::Abs(Range-(bBack ? Liked+900. : Liked))/420.-Walk/FMath::Lerp(330., 560., Mind.Bold);
		Score += (Spot.bSees ? .7 : 0.)+(Spot.bLow ? 0. : .5)+(Spot.bOver && Spot.bRound ? .5 : 0.)+(Spot.Side*Mind.Hand > 0. ? .3 : 0.);
		if (Uneven[I] > 7.) { Score -= 3.; }
		if (Mind.bPush) { if (Range > Far-250.) { continue; } Score += FMath::Min(3.5, (Far-Range)/260.); }
		if (Spot.bLow && !bPriorFloor)
		{
			// Down on a knee with one foot on a kerb, the hips are up with it: anywhere level is better.
			const double Lefts = Rise(Spot.StandCm-Spot.Along*17.), Rights = Rise(Spot.StandCm+Spot.Along*17.), Rear = Rise(Spot.StandCm+Spot.Normal*24.);
			if (FMath::Max3(Lefts, Rights, Rear)-FMath::Min3(Lefts, Rights, Rear) > 7.) { Score -= 3.; }
			if (Spot.TopCm < LeastLow) { Score -= 2.; }
		}
		// Those who go round do so to a side; the rest hold the middle.
		const FVector Bearing = FVector::VectorPlaneProject(Spot.StandCm-Them, Up).GetSafeNormal();
		const double Round = FMath::Acos(FMath::Clamp(Bearing | -Toward, -1., 1.));
		if (Mind.Bold > .55 && !bBack) { Score += 2.2*FMath::Clamp(Round/.9, 0., 1.)*Mind.Bold; }
		bool bTaken = false;
		for (AActor* Each : Everyone(GetWorld()))
		{
			const ASpaceNpc* Friend = Cast<ASpaceNpc>(Each);
			if (!Friend || Friend == this) { continue; }
			// (Whoever kneels, cowers or lies there has it already, whosever side they are on; and nobody kneels down on the dead.)
			static const bool bPriorSitters = FParse::Param(FCommandLine::Get(), TEXT("PriorTakenPlace"));
			if (!bPriorSitters && (Friend->IsDead() || Friend->HasGivenUp() || !Friend->IsFighting()))
			{
				const double Near = FMath::Min(FVector::Dist(Friend->FloorAt, Spot.StandCm), Spot.bRound ? FVector::Dist(Friend->FloorAt, Spot.OutCm)+15. : 1.e9);
				static const bool bPriorAmong = FParse::Param(FCommandLine::Get(), TEXT("PriorAmongFallen"));
				// (Nobody settles in among the fallen: three of them lay and knelt in one another at one block's end.)
				if (Friend->IsDead() && (bPriorAmong || Near > 95.)) { Score -= Near < (bPriorAmong ? 75. : 140.) ? 2.5 : 0.; }
				else if (Near < 100. && (Friend->IsDead() || Friend->StreetVelocityCm() < 60.)) { bTaken = true; break; }
			}
			// Nor where one of the others is, or is on the way to: nobody shares a block with whoever they are shooting at. (Only friends were asked about. Two
			// enemies crouched at one corner, shoulder in shoulder, and shot at somebody else.)
			static const bool bPriorFoePlace = FParse::Param(FCommandLine::Get(), TEXT("PriorFoePlace"));
			if (!bPriorFoePlace && Friend->Side() != Side() && Friend->IsFighting() && !Friend->IsOutOfIt())
			{
				const FSpaceCoverMind* Its = Friend->CoverMind();
				const double Near = FMath::Min(FVector::Dist(Friend->FloorAt, Spot.StandCm), Its && Its->bSpot ? FVector::Dist(Its->Spot.StandCm, Spot.StandCm) : 1.e9);
				if (Near < 330.) { bTaken = true; break; }
				Score -= Near < 600. ? 1.6 : 0.;
			}
			if (Friend->IsDead() || Friend->Side() != Side() || (!Friend->IsFighting() && !Friend->IsDown())) { continue; }
			const FSpaceCoverMind* Theirs = Friend->CoverMind();
			const FVector At = Theirs && Theirs->bSpot ? Theirs->Spot.StandCm : Friend->FloorAt;
			const double Apart = FVector::Dist(At, Spot.StandCm);
			// (Nor where one of them steps out to is where the other stands: two at the ends of one wall came out into each other.)
			static const bool bPriorElbow = FParse::Param(FCommandLine::Get(), TEXT("PriorElbowRoom"));
			const FVector TheirOut = Theirs && Theirs->bSpot && Theirs->Spot.bRound ? Theirs->Spot.OutCm : At, OurOut = Spot.bRound ? Spot.OutCm : Spot.StandCm;
			if (Apart < 135. || (!bPriorElbow && FMath::Min3(FVector::Dist(TheirOut, OurOut), FVector::Dist(TheirOut, Spot.StandCm), FVector::Dist(At, OurOut)) < 110.)) { bTaken = true; break; }
			Score -= Apart < 320. ? 1.4 : 0.;
			// Not across a friend's line of fire, nor with a friend in their own.
			const FVector Shot = Them-Spot.StandCm, Line = Shot.GetSafeNormal();
			const double Down = (At-Spot.StandCm) | Line;
			if (Down > 60. && Down < Shot.Size()-60. && (At-Spot.StandCm-Line*Down).Size() < 80.) { Score -= 2.2; }
		}
		if (bTaken) { ++Mind.Why[3]; continue; }
		if ((bCrew && Player && FVector::Dist(Player->GetActorLocation(), Spot.StandCm) > 3000.)) { continue; }
		if (OnFallen(*this, Spot.StandCm, Up, 66.) || PlaceOf(*this, Spot.StandCm, 110.)) { ++Mind.Why[4]; continue; }
		if (Spot.bRound && OnFallen(*this, Spot.OutCm, Up, 45.)) { Score -= 2.; }
		Ranks.Add({I, Score+Chance()*.8});
		Mind.BestScore = FMath::Max(Mind.BestScore, Ranks.Last().Score);
	}
	Mind.Found = FIntVector(Found.Num(), Ranks.Num(), 0);
	Ranks.Sort([](const FRank& A, const FRank& B) { return A.Score > B.Score; });
	for (int32 I = 0; I < FMath::Min(Ranks.Num(), bWide ? 12 : 6); ++I)
	{
		TArray<FVector> Legs;
		if (Ranks[I].Score < (bWide ? -12. : Mind.bPush ? -6. : Mind.bSpot ? (Mind.bLainHere || Mind.SameAgain() ? -1.5 : 1.4) : -4.) && !bBack) { break; }
		// (Not where the weapon has no room to come out, either way: anybody sees that before they run there. Behind a machine somebody looked for a shot
		// fifteen times in fourteen seconds and had none.)
		static const bool bPriorSees = FParse::Param(FCommandLine::Get(), TEXT("PriorSeesPeek"));
		if (!bPriorSees && !bBack && !bAnyShelter && bIsMetaHumanBody)
		{
			const SpaceCoverGround::FSpot& Spot = Found[Ranks[I].Index];
			const FVector Chest = Target->GetActorLocation()+Up*ChestCm;
			if (!(Spot.bOver && PeekIsClean(Spot, true, Spot.StandCm, Chest)) && !(Spot.bRound && (PeekIsClean(Spot, false, Spot.OutCm, Chest) || PeekIsClean(Spot, false, Spot.OutCm+Spot.Along*21., Chest)))) { ++Mind.Found.Z; ++Mind.Why[5]; continue; }
		}
		// (Nor behind a frame one can see through. For the collision a luggage trolley is a full wall: a guard leaned on nothing there, in plain view. What is drawn counts.)
		static const bool bPriorFrames = FParse::Param(FCommandLine::Get(), TEXT("PriorOpenFrames"));
		if (!bPriorFrames && bIsMetaHumanBody)
		{
			const SpaceCoverGround::FSpot& Spot = Found[Ranks[I].Index];
			FCollisionQueryParams Drawn(FName(TEXT("CoverDrawn")), true, this);
			Drawn.AddIgnoredActors(*Ask.Ignore);
			int32 Holes = 0;
			for (const double High : {.35, .6, .85})
			{
				for (const double Aside : {-16., 0., 16.})
				{
					const FVector From = Spot.StandCm+Spot.Along*Aside+Up*(High*(Spot.bLow ? FMath::Min(Spot.TopCm, 100.) : 155.));
					FHitResult Hit;
					Holes += !GetWorld()->LineTraceSingleByChannel(Hit, From, From-Spot.Normal*130., ECC_Visibility, Drawn);
				}
			}
			if (Holes > 3) { ++Mind.Found.Z; ++Mind.Why[6]; SpaceFightWhy::Note(TEXT("cover"), TEXT("one can see through it (holes of 9)"), Holes); continue; }
		}
		if (!Way(Found[Ranks[I].Index], Legs)) { ++Mind.Found.Z; ++Mind.Why[7]; continue; }
		// (Nor by a way that leads through one of their own who is at that wall already, or will be: two of them got there together and squeezed through each other.)
		static const bool bPriorPast = FParse::Param(FCommandLine::Get(), TEXT("PriorPastFriends"));
		bool bThrough = false;
		for (AActor* Each : Everyone(GetWorld()))
		{
			const ASpaceNpc* Friend = Cast<ASpaceNpc>(Each);
			if (bPriorPast || !Friend || Friend == this || Friend->IsDead() || Friend->Side() != Side() || !Friend->IsFighting()) { continue; }
			const FSpaceCoverMind* Theirs = Friend->CoverMind();
			const FVector At = Theirs && Theirs->bSpot ? Theirs->Spot.StandCm : Friend->FloorAt;
			if (FVector::Dist(At, FloorAt) < 110.) { continue; } // (beside them now: any way off is a good one)
			FVector From = FloorAt;
			for (const FVector& Leg : Legs) { bThrough |= FMath::PointDistToSegment(At, From, Leg) < 78.; From = Leg; }
			if (bThrough) { break; }
		}
		if (bThrough || PastFoe(this, FloorAt, Legs)) { ++Mind.Found.Z; continue; }
		Mind.Spot = Found[Ranks[I].Index];
		Mind.bSpot = true;
		Mind.Legs = MoveTemp(Legs);
		Mind.GoalCm = Mind.Spot.StandCm;
		if (bMark)
		{
			if (FVector::Dist(Mark.EntryStandWorldCm, Mind.GoalCm) < 170.) { Mind.Claim = Mark.ClaimHandle; }
			else { Site->SmartObjects().ReleaseClaim(Mark.ClaimHandle, SmartClaimantId); }
		}
		SpotCm = Mind.GoalCm;
		return true;
	}
	if (bMark) { Site->SmartObjects().ReleaseClaim(Mark.ClaimHandle, SmartClaimantId); }
	// Nowhere good that can be reached: rather anything out of their line than standing in the open. They look for better from there.
	return !Mind.bSpot && !bAnyShelter && (Mind.Stress > .5 || GetWorld()->GetTimeSeconds() > Mind.NoHideTill) && PlanCover(Target, false, true);
}

/** Nothing to get behind: somewhere with a shot, at the range they like, and not in anybody's way. */
bool ASpaceNpc::PlanOpen(AActor* Target)
{
	const FSpaceFightCost::FScope Cost(FSpaceFightCost::Plan);
	FSpaceCoverMind& Mind = GetNpcCombatState(this).Cover;
	const FVector Them = Target->GetActorLocation()-Up*91., Chest = Target->GetActorLocation()+Up*ChestCm;
	const FVector Toward = FVector::VectorPlaneProject(Them-FloorAt, Up).GetSafeNormal(UE_SMALL_NUMBER, Facing), Across = Up^Toward;
	const double Liked = FMath::Clamp((GunReach < 9000. ? 950. : 1600.)*FMath::Lerp(1.2, .7, Mind.Bold), 600., 2200.);
	FCollisionQueryParams Query(FName(TEXT("OpenWay")), false, this);
	Query.AddIgnoredActors(Everyone(GetWorld()));
	double Best = -1.e9;
	FVector At = FloorAt;
	for (int32 I = 0; I < 12; ++I)
	{
		const double Angle = UE_TWO_PI*(I+Chance())/12.;
		FVector Floor;
		const double Fan = (I-5.5)/5.5*.95, Far1 = FMath::Min(520.+Chance()*700., FVector::Dist(Them, FloorAt)-600.);
		if (Mind.bPush && Far1 < 260.) { return false; }
		const FVector Try = Mind.bPush ? FloorAt+(Toward*FMath::Cos(Fan)+Across*FMath::Sin(Fan))*Far1 : I == 0 ? FloorAt : FloorAt+(Toward*FMath::Cos(Angle)+Across*FMath::Sin(Angle))*(220.+Chance()*520.);
		if (!FloorUnder(Try, Floor) || FMath::Abs((Floor-FloorAt) | Up) > 180.) { continue; }
		if (I > 0 && Mind.Refuses(Floor, FloorAt, GetWorld()->GetTimeSeconds())) { continue; }
		const ASpaceNpc* Whose = PlaceOf(*this, Floor, I == 0 ? 85. : 135.);
		if (Whose && I > 0) { continue; }
		FHitResult Hit;
		const auto Swept = [&](const FVector& From) { return GetWorld()->SweepSingleByChannel(Hit, From+Up*80., Floor+Up*80., FRotationMatrix::MakeFromZ(Up).ToQuat(), ECC_Visibility, FCollisionShape::MakeCapsule(24.f, 48.f), Query); };
		if ((I > 0 || Mind.bPush) && Swept(FloorAt) && (!Hit.bStartPenetrating || Swept(FloorAt+(Floor-FloorAt).GetSafeNormal()*40.))) { continue; }
		const bool bShot = !GetWorld()->LineTraceSingleByChannel(Hit, Floor+Up*140., Chest, ECC_Visibility, Query);
		double Score = (bShot ? 3. : 0.)-FMath::Abs(FVector::Dist(Floor, Them)-Liked)/400.-FVector::Dist(Floor, FloorAt)/900.;
		// (Not off across the fields: keeping their distance from somebody who came after them, a pace at a time, they backed away for half a minute.)
		static const bool bPriorLeash = FParse::Param(FCommandLine::Get(), TEXT("PriorLeash"));
		if (!bPriorLeash && !Mind.bPush && !Mind.BeganCm.IsZero()) { Score -= FMath::Max(0., FVector::Dist(Floor, Mind.BeganCm)-1100.)/220.; }
		for (AActor* Each : Everyone(GetWorld()))
		{
			const ASpaceNpc* Friend = Cast<ASpaceNpc>(Each);
			if (Friend && Friend != this && !Friend->IsDead() && Friend->Side() == Side() && FVector::Dist(Friend->FloorAt, Floor) < 280.) { Score -= 2.5; }
		}
		if (I > 0 && PastFoe(this, FloorAt, MakeArrayView(&Floor, 1))) { Score -= 4.; }
		static const bool bPriorOwn = FParse::Param(FCommandLine::Get(), TEXT("PriorOwnPlace"));
		if (Whose) { Score -= 4.; }
		if (OnFallen(*this, Floor, Up, 66.)) { if (!bPriorOwn && I > 0) { continue; } Score -= 3.; }
		if (Score > Best) { Best = Score; At = Floor; }
	}
	if (Mind.bPush && FVector::Dist(At, FloorAt) < 200.) { return false; } // (no way on: they stay where they are)
	Mind.bSpot = false;
	Mind.GoalCm = SpotCm = At;
	Mind.Legs = {At};
	return FVector::Dist(At, FloorAt) > 60.;
}

void ASpaceNpc::TickCover(const double Took, AActor* Target)
{
	const FSpaceFightCost::FScope Cost(FSpaceFightCost::Cover);
	FSpaceFightCost::FLaps Lap;
	Lap(FSpaceFightCost::LapHead);
	const double Dt = FMath::Min(Took, .05); // (a stutter is not a leap)
	using EPhase = FSpaceCoverMind::EPhase;
	FNpcCombatRuntimeState& State = GetNpcCombatState(this);
	FSpaceCoverMind& Mind = State.Cover;
	const double Now = GetWorld()->GetTimeSeconds();
	if (!Mind.bKnown) { Mind.Know(AppearanceSeed ^ static_cast<uint32>(PersonId*7919+GetUniqueID()), Skill); }
	// (A frame or two without anybody to shoot at, as when one goes down and the next is found, is still the same fight.)
	const bool bFresh = Now-Mind.WorkedAt > 1.5;
	Mind.WorkedAt = Now;
	Mind.Frame = GFrameCounter;
	State.Acts.Mark = Target;
	if (State.Acts.Gathers(Now)) { Mind.PlanIn = FMath::Max(Mind.PlanIn, .12); }
	if (bFresh && Mind.On()) { Mind.To(EPhase::Open); Mind.bSpot = false; }
	if (bFresh) { Mind.BeganCm = FloorAt; }
	if (Mind.QuitLine != 0)
	{
		static const bool bTraceQuit = FParse::Param(FCommandLine::Get(), TEXT("CoverTrace"));
		if (bTraceQuit) { UE_LOG(LogTemp, Display, TEXT("[quit] %s breaks off a run after %.1f s, %.0f cm short, by line %d; stuck %.2f awry %.2f, legs %d, rounded %d"), *Called, Mind.QuitAfter, FVector::Dist(Mind.GoalCm, FloorAt), Mind.QuitLine, Mind.StuckFor, Mind.AwryFor, Mind.Legs.Num(), static_cast<int32>(Mind.bRounded)); }
		Mind.QuitLine = 0;
	}
	Mind.PhaseFor += Dt;
	Mind.PlanIn -= Dt;
	Mind.BareIn -= Dt;
	Mind.CheckIn -= Dt;
	if (Mind.Phase != EPhase::Out) { Mind.bTight = false; }
	Mind.Stress = FMath::Max(0., Mind.Stress-Dt*FMath::Lerp(.20, .42, Mind.Nerve));
	Mind.Flinch = FMath::Max(0., Mind.Flinch-Dt*2.2);
	if (State.HeavyIncomingFireSec > 1.4) { Mind.Stress = FMath::Max(Mind.Stress, .85); }
	State.bInHandToHandCqc = State.bBoundingToCover = State.bUseJogSprintDb = false;
	const bool bHurt = Health < MaxHealth*.45, bBusy = ReloadFor > 0. || HealFor > 0. || State.Acts.SwapFor >= 0.;
	const int32 Mine = Side();
	const FVector Them = Target->GetActorLocation()-Up*91.;
	FVector Chest = ChestOf(Target, Up);
	if (const ASpaceNpc* Dug = Cast<ASpaceNpc>(Target))
	{
		// Rounds sent to keep somebody down go at the edge they will look round, not at the middle of what they are behind.
		const FSpaceCoverMind* Hidden = Dug->CoverMind();
		if (Hidden && Hidden->On() && Hidden->Out < .35)
		{
			const SpaceCoverGround::FSpot& At = Hidden->Spot;
			Chest = At.bRound && (!At.bOver || (PersonId & 1)) ? At.EdgeCm+At.Along*9.+Up*(At.bLow ? 84. : 134.) : At.WallCm+Up*(At.TopCm+7.);
		}
	}
	// (While they throw they face where it goes, whoever has shown themself meanwhile: turned half about in the middle of it, one arm was behind them and the weapon across their back.)
	static const bool bPriorThrowOn = FParse::Param(FCommandLine::Get(), TEXT("PriorThrowOn"));
	const bool bThrows = !bPriorThrowOn && State.Acts.ThrowFor >= 0. && (State.Acts.ThrowKind != 0 || State.Acts.ThrowFor < 1.3);
	if (bThrows) { Chest = State.Acts.ThrowCm+Up*120.; }
	const FVector Level = FVector::VectorPlaneProject((bThrows ? State.Acts.ThrowCm : Them)-FloorAt, Up).GetSafeNormal(UE_SMALL_NUMBER, Facing);
	int32 Friends = 0;
	{
	const FSpaceFightCost::FScope Counts(FSpaceFightCost::Crowd);
	for (AActor* Each : Everyone(GetWorld()))
	{
		const ASpaceNpc* Friend = Cast<ASpaceNpc>(Each);
		Friends += Friend && !Friend->IsDead() && Friend->Side() == Mine && Friend->IsFighting() && FVector::Dist(Friend->FloorAt, FloorAt) < 4000.;
	}
	}
	const auto Refill = [&]()
	{
		ASpaceGameMode* Game = GetWorld()->GetAuthGameMode<ASpaceGameMode>();
		FSpacePerson* Who = Game ? Game->Politics().Person(PersonId) : nullptr;
		if (Mag <= 0 && SwapArms(Target, !Who || Who->Pack.Count(TEXT("charge_pack")) > 0)) { return; }
		if (Who && Who->Pack.Remove(TEXT("charge_pack"), 1) <= 0)
		{
			if (Mag > 0) { return; }
			// Nothing left to shoot with: away from it.
			LeaveCover();
			ResetNpcCombatCoverAndCqc(this);
			GunBite = 0.;
			ShowGun(false);
			Say(TEXT("I'm out! Falling back!"), 3000.);
			Mood = EMood::Flee;
			MoodFor = 0.;
			ThreatCm = Target->GetActorLocation();
			bThere = false;
			Way.Reset();
			return;
		}
		ReloadFor = 2.1;
		Mag = GunMag;
		BurstLeft = 0;
		State.ActiveCombatMontageSlot = FName(TEXT("UpperBody.WeaponReload"));
		if (Friends > 1 && Chance() < .6) { Say(Chance() < .5 ? TEXT("Reloading!") : TEXT("Changing packs!"), 3000.); }
	};
	const bool bWasOn = Mind.On();
	const FVector Was = Mind.Spot.Normal; // (planning a move puts the new place in its stead)
	const auto Go = [&](const bool bGivesGround = false)
	{
		SpaceCoverSquad::Done(this);
		Mind.bCovering = false;
		Mind.StuckFor = Mind.AwryFor = 0.;
		Mind.Speed = 0.;
		Mind.bRounded = false;
		Mind.Reroutes = 0;
		FVector Clear;
		// Back from what they were behind first, or the first stride is into it.
		if (bWasOn && !Mind.Legs.IsEmpty() && ((Mind.Legs[0]-FloorAt).GetSafeNormal() | Was) < .5 && FloorUnder(FloorAt+Was*82., Clear)) { Mind.Legs.Insert(Clear, 0); }
		ChooseGoing(Target, Mind.Legs, bGivesGround, Friends);
		Mind.WholeCm = 0.; Mind.InLine = 0; Mind.LineNext = Now+.4;
		{ FVector From = FloorAt; for (const FVector& Leg : Mind.Legs) { Mind.WholeCm += FVector::Dist(Leg, From); From = Leg; } }
		Mind.To(EPhase::Dash);
		++Mind.Moves;
	};
	const auto Sign = [&](const SpaceFightBody::EHand What, const FVector& Way) { if (Friends > 1) { State.Acts.Show(What, Way.GetSafeNormal(), What == SpaceFightBody::EHand::Beckon ? 1.25 : 1.1); } };
	const auto Settle = [&](const double Least, const double Most)
	{
		SpaceCoverSquad::Done(this);
		Mind.bCovering = false;
		Mind.Wait = FMath::Lerp(Least, Most, Chance())*FMath::Lerp(.75, 1.35, Mind.Patience)*(1.+Mind.Stress);
		Mind.To(EPhase::Hold);
	};

	// --- what to do next ---
	// On along the same low wall by a pace, staying down: they come up again where nobody is aiming.
	const auto Shifts = [&]()
	{
		const SpaceCoverGround::FSpot Held = Mind.Spot;
		if (!Held.bLow || !Held.bOver) { return false; }
		FCollisionQueryParams Query(FName(TEXT("CoverShift")), false, this);
		Query.AddIgnoredActors(Everyone(GetWorld()));
		const double Sign = Chance() < .5 ? 1. : -1.;
		// (Not always by the same step: to and fro by 105 cm they came up in the same two places for as long as the fight went on.)
		static const bool bPriorStep = FParse::Param(FCommandLine::Get(), TEXT("PriorShiftStep"));
		const double Step = bPriorStep ? 105. : FMath::Lerp(70., 165., Chance());
		for (const double Far : {Sign*Step, -Sign*Step, Sign*145., -Sign*145., Sign*72., -Sign*72.})
		{
			FVector Floor;
			FHitResult Hit;
			if (!FloorUnder(Held.StandCm+Held.Along*Far, Floor) || FMath::Abs((Floor-Held.StandCm) | Up) > 6.) { continue; }
			bool bWall = true;
			for (const double Aside : {-24., 0., 24.})
			{
				const FVector From = Floor+Held.Along*Aside;
				bWall &= GetWorld()->LineTraceSingleByChannel(Hit, From+Up*(Held.TopCm-16.), From+Up*(Held.TopCm-16.)-Held.Normal*80., ECC_Visibility, Query)
					&& !GetWorld()->LineTraceSingleByChannel(Hit, From+Up*(Held.TopCm+16.), From+Up*(Held.TopCm+16.)-Held.Normal*150., ECC_Visibility, Query);
			}
			if (!bWall || GetWorld()->SweepSingleByChannel(Hit, FloorAt+Up*52., Floor+Up*52., FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(20.f), Query)) { continue; }
			bool bTaken = false;
			for (AActor* Each : Everyone(GetWorld()))
			{
				const ASpaceNpc* Other = Cast<ASpaceNpc>(Each);
				if (!Other || Other == this) { continue; }
				const FSpaceCoverMind* Its = Other->CoverMind();
				bTaken |= FMath::PointDistToSegment(Other->FloorAt, FloorAt, Floor) < 100. || (Its && Its->bSpot && FVector::Dist(Its->Spot.StandCm, Floor) < 125.);
			}
			SpaceCoverGround::FSpot Next = Held;
			Next.StandCm = Floor;
			Next.WallCm += Held.Along*Far;
			// (The end is near enough to be looked round only for as long as they are by it.)
			Next.bRound = Held.bRound && FMath::Abs((Held.EdgeCm-Floor) | Held.Along) < 80.;
			if (bTaken || !PeekIsClean(Next, true, Floor, Chest)) { continue; }
			Mind.Spot = Next;
			Mind.GoalCm = SpotCm = Floor;
			Mind.Wait = FMath::Abs(Far)/85.+.25+.5*Chance();
			Mind.ShiftTill = Now+FMath::Abs(Far)/85.+.4;
			return true;
		}
		return false;
	};
	// Whether this gets anywhere. (One of them rose and ducked behind the same block for eighty seconds, at somebody who did the same thirty metres off.)
	{
		const ASpaceNpc* Foe1 = Cast<ASpaceNpc>(Target);
		const double Theirs1 = Foe1 ? Foe1->Health : -1.;
		if (Mind.StaleFoe.Get() != Target || Theirs1 < Mind.StaleTheirs-.5 || Health < Mind.StaleOwn-.5) { Mind.StaleFor = 0.; }
		Mind.StaleFoe = Target; Mind.StaleTheirs = Theirs1; Mind.StaleOwn = Health;
		Mind.StaleFor += Dt;
	}
	const bool bStale = FSpaceCoverMind::Presses() && FightActsOn() && bIsMetaHumanBody && !bCrew && !bHurt && Mind.StaleFor > FMath::Lerp(19., 10., Mind.Bold) && FVector::Dist(Them, FloorAt) > 900.;
	const auto PressOn = [&]()
	{
		// Nearer, from cover to cover if there is any on the way, else to open ground a good run on, and look again from there.
		Mind.bPush = true;
		const bool bFound = PlanCover(Target, false) || PlanOpen(Target);
		Mind.bPush = false;
		if (bFound) { Mind.StaleFor -= 6.; Say(Chance() < .5 ? TEXT("This is getting us nowhere. Moving up!") : TEXT("Keep their heads down, I'm going in!"), 3500.); }
		return bFound;
	};
	const ASpaceNpc* Runner = SpaceCoverSquad::Mover(Mine, Now);
	const bool bCover = Runner && Runner != this && FVector::Dist(Runner->FloorAt, FloorAt) < 2500.;
	Lap(FSpaceFightCost::LapPhase);
	// (Of 96 times up for less than eight tenths of a second a fifth were one rule sending them out as soon as another had brought them in: up the moment they
	// got there, or off again from a knee they had just gone down on. Hit, beaten down or run at, they do as they must.)
	Mind.DownFor = Mind.Phase == EPhase::Hold && Mind.Out < .1 && Mind.Blind < .1 ? Mind.DownFor+Dt : 0.;
	Mind.UpFor = Mind.Phase == EPhase::Out && Mind.Out > .6 ? Mind.UpFor+Dt : 0.;
	Mind.KneeFor = Mind.Phase == EPhase::Open && Mind.bKnee ? Mind.KneeFor+Dt : 0.;
	if (Mind.Phase != EPhase::Out || Mind.Out < .05) { Mind.UpHealth = Health; }
	const bool bStaysPut = FSpaceCoverMind::StaysPut() && FightActsOn() && bIsMetaHumanBody;
	const bool bDownYet = !bStaysPut || !Mind.Spot.bLow || Mind.DownFor > (bCover ? .7 : 1.05+.5*Mind.Patience);
	const bool bUpYet = !bStaysPut || !Mind.Spot.bLow || Mind.UpFor > .85+.35*Mind.Patience || Health < Mind.UpHealth-.5;
	const bool bKneltYet = !bStaysPut || Mind.KneeFor <= 0. || Mind.KneeFor > 1.1+.4*Mind.Patience || Mind.Stress > .6;
	switch (Mind.Phase)
	{
	case EPhase::Open:
	{
		if (!bKneltYet && !bFresh) { break; }
		// Bare to somebody they see: they look for something to get behind again and again, not once in four seconds with a burst or two in between.
		static const bool bPriorBare = FParse::Param(FCommandLine::Get(), TEXT("PriorBareShot"));
		if (!bPriorBare && Mind.BareIn <= 0. && Mind.PlanIn > 0. && !bFresh && !bBusy && !State.Acts.Throwing() && !State.Acts.bProne && State.Acts.Prone < .02 && FightActsOn() && bIsMetaHumanBody && (bSeesFoe || Mind.Stress > .3))
		{
			Mind.BareIn = .7+.5*Chance();
			const bool bFound = PlanCover(Target, false) || (Mind.PhaseFor > 1.6 && FVector::Dist(Them, FloorAt) > 700. && PlanCover(Target, false, true));
			static const bool bTraceBare = FParse::Param(FCommandLine::Get(), TEXT("CoverTrace"));
			if (bTraceBare) { UE_LOG(LogTemp, Display, TEXT("[bare] %.2f %s in the open for %.1f s, %s; places %d, fit %d, best score %.1f; too near them %d, just left %d, too low %d, taken %d, fallen there %d, no shot %d, see-through %d, no way %d"), Now, *Called, Mind.PhaseFor, bFound ? TEXT("goes") : TEXT("nothing"), Mind.Found.X, Mind.Found.Y, Mind.BestScore, Mind.Why[0], Mind.Why[1], Mind.Why[2], Mind.Why[3], Mind.Why[4], Mind.Why[5], Mind.Why[6], Mind.Why[7]); }
			if (bFound) { Go(); break; }
		}
		if (Mind.PlanIn <= 0. || bFresh)
		{
			Mind.PlanIn = 1.6+Chance()*2.4+(State.Acts.bProne ? 2.5 : 0.);
			if (State.Acts.Prone > .02 && State.Acts.ProneFor < 3.5) { break; } // (nobody is up again the moment they are down)
			if (bStale && Mind.Stress < .6 && PressOn()) { Go(); }
			else if (PlanCover(Target, false)) { Go(); }
			else
			{
				State.Acts.BareAt = Now;
				// (With nothing to get behind, and some way between them: down where they are, more often than to some other spot just as bare.)
				if (FSpaceFightActs::More() && FightActsOn() && bIsMetaHumanBody && bSeesFoe && FVector::Dist(Them, FloorAt) > 1300. && Now > State.Acts.ProneNext && Chance() < .7) { Mind.PlanIn = 1.4; }
				else if (PlanOpen(Target)) { Go(); }
			}
		}
		break;
	}
	case EPhase::Dash:
		if (Mind.Legs.IsEmpty())
		{
			SpaceCoverSquad::MoveDone(this);
			if (Mind.bSpot)
			{
				Settle(.35, 1.3);
				Mind.PlanIn = FMath::Lerp(11., 4.5, Mind.Bold)*(.7+.6*Chance());
				Mind.Out = Mind.Blind = 0.;
				Mind.Sliding = MoveDir*FMath::Min(Mind.Speed, 60.);
				Mind.BlindLooks = Mind.Blocked = Mind.Peeks = 0;
				Mind.ShiftTill = 0.;
				Mind.Feet.Clear();
			}
			else { Mind.To(EPhase::Open); Mind.PlanIn = 2.2+Chance()*3.; }
		}
		break;
	case EPhase::Hold:
	{
		if (Mag <= 0 && !bBusy && Mind.Out < .3) { Refill(); }
		// (Time enough and nobody near: the rifle again.)
		else if (State.Acts.bSideOut && !bBusy && Mind.Out < .02 && Mind.Stress < .25 && Mind.PhaseFor > .5 && FVector::Dist(Them, FloorAt) > 1500.) { PutSidearmAway(); }
		else if (Mag <= GunMag/3 && !bBusy && Mind.Out < .05 && Mind.PhaseFor > .4 && Mind.Stress < .3 && !bCover) { Refill(); }
		if (Mind.CheckIn <= 0.)
		{
			Mind.CheckIn = .3+Chance()*.2;
			SpaceCoverGround::FAsk Ask;
			Ask.World = GetWorld();
			Ask.Up = Up;
			Ask.ThreatFloorCm = Them;
			Ask.ThreatChestCm = Target->GetActorLocation()+Up*ChestCm;
			Ask.Ignore = &Everyone(GetWorld());
			if (!SpaceCoverGround::Shields(Mind.Spot, Ask) && Mind.PhaseFor > .5)
			{
				// Shot at round the side of it: no use any more, whoever is or is not covering.
				if (PlanCover(Target, false)) { SpaceCoverSquad::AskMove(this, Mine, Now); if (Chance() < .5) { Say(TEXT("They're round the side! Moving!"), 3500.); Sign(SpaceFightBody::EHand::Signal, Them-FloorAt); } Go(); break; }
				if (LostFor < 1.5) { LeaveCover(); Mind.PlanIn = .6; break; }
			}
		}
		if (bBusy || State.Acts.Throwing()) { break; }
		if (bHurt && !Mind.bFellBack && Mind.Stress < .75 && Mind.PhaseFor > .5 && SpaceCoverSquad::AskMove(this, Mine, Now))
		{
			Mind.bFellBack = true;
			if (PlanCover(Target, true)) { Say(Chance() < .5 ? TEXT("I'm hit! Falling back!") : TEXT("Pulling back! Cover me!"), 3500.); Go(true); break; }
			SpaceCoverSquad::MoveDone(this);
		}
		static const bool bPriorHurry = FParse::Param(FCommandLine::Get(), TEXT("PriorPeekHaste"));
		Mind.Wait -= Dt*(bCover && (bPriorHurry || Mind.Blocked == 0) ? 4. : 1.); // (no use to a runner who has no shot from here)
		// No shot to be had from here, whichever way they come out: it is no use to anybody.
		const bool bUseless = Mind.Blocked >= 2;
		// (One of a side runs at a time. But waiting their turn, somebody looked round the same end twelve times in twelve seconds and fired no shot: after the fourth look they go.)
		static const bool bPriorUseless = FParse::Param(FCommandLine::Get(), TEXT("PriorUselessMove"));
		const bool bGoes = !bPriorUseless && Mind.Blocked >= 4;
		if (bStale && !bCover && Mind.Stress < .6 && Mind.Out < .05 && Mind.PhaseFor > 1.2 && Mind.PlanIn > .01 && SpaceCoverSquad::AskMove(this, Mine, Now))
		{
			if (PressOn()) { Go(); break; }
			SpaceCoverSquad::MoveDone(this);
			Mind.StaleFor -= 4.; // (asked again a little later)
		}
		// (A place is not taken among the fallen, but one of them may fall where somebody is already: they stood on at the wall, a boot by that head, as if there were nobody.)
		static const bool bPriorHere = FParse::Param(FCommandLine::Get(), TEXT("PriorFallenHere"));
		if (!bPriorHere && bIsMetaHumanBody && !bCover && Mind.Out < .02 && Mind.Blind < .02 && Mind.PhaseFor > .5 && Mind.Stress < .8 && Now >= Mind.LainNext)
		{
			Mind.LainNext = Now+.8+.4*Chance();
			Mind.bLainHere = OnFallen(*this, FloorAt, Up, 38.);
			if (Mind.bLainHere)
			{
				if (Shifts()) { Mind.bLainHere = false; Mind.Peeks = 0; SpaceCoverSquad::Done(this); break; }
				if (SpaceCoverSquad::AskMove(this, Mine, Now))
				{
					const bool bElsewhere = PlanCover(Target, false);
					Mind.bLainHere = false;
					if (bElsewhere) { Go(); break; }
					SpaceCoverSquad::MoveDone(this);
				}
				Mind.LainNext = Now+2.5;
			}
		}
		if (Mind.PlanIn <= 0. && Mind.Stress < (bUseless || Mind.SameAgain() ? .6 : .35) && (!bHurt || bUseless) && (!bCover || bGoes))
		{
			Mind.PlanIn = FMath::Lerp(8., 3.5, Mind.Bold)*(.7+.6*Chance());
			if ((bUseless || (FSpaceCoverMind::ShortPeeks() && Mind.Peeks >= 3) || Chance() < .35+.65*Mind.Bold) && (SpaceCoverSquad::AskMove(this, Mine, Now) || bGoes))
			{
				if (PlanCover(Target, false))
				{
					if (Friends > 1)
					{
						const double Way = (Mind.GoalCm-FloorAt) | (Up^Level);
						Say(FMath::Abs(Way) > 350. && Chance() < .5 ? (Way > 0. ? TEXT("Going right! Cover me!") : TEXT("Going left! Cover me!"))
							: Chance() < .5 ? TEXT("Moving up!") : TEXT("Cover me!"), 3500.);
						Sign(SpaceFightBody::EHand::Signal, Mind.GoalCm-FloorAt);
					}
					Go();
					break;
				}
				if (Mind.Blocked >= 3 && !bHurt)
				{
					// Hidden well, and of no use: out to where there is a shot, down on a knee.
					LeaveCover();
					Mind.Blocked = 0;
					Mind.NoHideTill = GetWorld()->GetTimeSeconds()+10.;
					if (PlanOpen(Target)) { Go(); }
					break;
				}
				SpaceCoverSquad::MoveDone(this);
			}
		}
		// One who is only waiting waves the runner on.
		if (bCover && !Mind.bWaved && Mind.Out < .02 && FVector::Dist(Runner->FloorAt, FloorAt) < 1400.) { Mind.bWaved = true; if (Chance() < .5) { Sign(SpaceFightBody::EHand::Beckon, Mind.GoalCm-Runner->FloorAt); } }
		else if (!bCover) { Mind.bWaved = false; }
		// (All the way back in first: over the top and round the end are not to be changed for one another half way.)
		if (Mind.Wait <= 0. && Mind.Out < .02 && Mind.Blind < .02 && bDownYet)
		{
			const bool bSteady = Mind.Stress < Mind.Nerve;
			if (bSteady) { SpaceFightWhy::Note(TEXT("fire blind"), TEXT("calm enough to look (stress below nerve by)"), Mind.Nerve-Mind.Stress); }
			// (Up over the same stone every three seconds, at the same height, for a quarter of a minute: whoever shot at them had only to wait for it.)
			if (FSpaceCoverMind::ShortPeeks() && Mind.Peeks >= 2 && !bCover && bIsMetaHumanBody && !(Mind.Spot.bOver && Mind.Spot.bRound && Mind.Peeks == 2))
			{
				if (Shifts()) { Mind.Peeks = 0; SpaceCoverSquad::Done(this); break; }
				if (Mind.Peeks == 3 || Mind.SameAgain()) { Mind.PlanIn = 0.; ++Mind.Peeks; } // (once: somewhere else, if there is anywhere)
			}
			if (bSteady && SpaceCoverSquad::Ask(this, Target, Mine, Friends, bCover))
			{
				Mind.bOver = Mind.Spot.bOver && (!Mind.Spot.bRound || (Mind.Blocked > 0 || (FSpaceCoverMind::ShortPeeks() && Mind.Peeks > 0) ? !Mind.bOver : Chance() < .5));
				Mind.BlockedFor = Mind.LookedFor = 0.; Mind.bTight = false;
				if (!FitPeek(Chest))
				{
					// Not a thing to be done by halves: they stay in, and think of being somewhere else.
					++Mind.Blocked;
					Mind.Wait = .7+.5*Chance();
					if (Mind.Blocked >= 2) { Mind.PlanIn = 0.; }
					SpaceCoverSquad::Done(this);
					break;
				}
				Mind.bCovering = bCover;
				Mind.Bursts = bCover ? 4 : 1+static_cast<int32>(Chance()*FMath::Lerp(1.4, 2.8, Mind.Nerve));
				if (bCover && Chance() < .4) { Say(Chance() < .5 ? TEXT("Go! Go!") : TEXT("Covering!"), 3000.); }
				++Mind.Peeks;
				Mind.To(EPhase::Out);
				// (Nobody comes up and then waits to be ready.)
				if (FSpaceCoverMind::ReadyShot()) { ShotClock = FMath::Min(ShotClock, .08); }
			}
			else if (!bSteady && Mag > 2 && Chance() < FMath::Lerp(.75, .2, Mind.Nerve))
			{
				Mind.bOver = Mind.Spot.bLow;
				Mind.Bursts = 2;
				// (Not where they would have to shoot back through the wall.)
				// (Nor round an end to their left: the hand with the weapon is on the other side, the muzzle came no further than the edge, and the first shot threw it into the wall.)
				static const bool bPriorLeft = FParse::Param(FCommandLine::Get(), TEXT("PriorBlindLeft"));
				// (Nobody holds a rifle out round a corner at the end of one arm. Those who have a pistol take that; the others stay in.)
				if (!Mind.Spot.bLow && GunReach >= 9000. && !SpaceCoverBody::PriorBlindRifle())
				{
					Mind.Wait = .9+.4*Chance();
					if (State.Acts.bSidearm && State.Acts.SwapFor < 0. && FVector::Dist(Them, FloorAt) < 4500.) { State.Acts.SwapFor = 0.; State.Acts.bSwapToSide = true; State.Acts.Seen |= FSpaceFightActs::DrewSide; }
					else { SpaceFightWhy::Note(TEXT("fire blind"), TEXT("round a corner with a rifle, and no pistol")); }
				}
				else if (Mind.Spot.bLow ? Mind.Spot.bOver : (bPriorLeft || Mind.Spot.Side > 0.) && ((Chest-Mind.Spot.EdgeCm).GetSafeNormal() | Mind.Spot.Along) > -.45) { Mind.To(EPhase::Blind); }
				else { Mind.Wait = .8; SpaceFightWhy::Note(TEXT("fire blind"), TEXT("no way to but through the wall")); }
			}
			else { if (!bSteady) { SpaceFightWhy::First(TEXT("fire blind"), {{Mag <= 2, TEXT("nearly empty"), static_cast<double>(Mag)}}); } Mind.Wait = .25+Chance()*.5; }
		}
		break;
	}
	case EPhase::Out:
	{
		if (State.Acts.Throwing() && Mind.Stress < .99) { Mind.PhaseFor = FMath::Min(Mind.PhaseFor, 1.); break; }
		const bool bBeaten = Mind.Stress > Mind.Nerve+(Mind.bCovering ? .3 : .12) || State.HeavyIncomingFireSec > 1.45;
		if (!bUpYet && !Mind.bTight && Mind.Bursts <= 0 && BurstLeft <= 0) { Mind.Bursts = 1; } // (up for one round and down again: a second look down the barrel while they are there)
		const bool bDone = Mind.Bursts <= 0 && BurstLeft <= 0 && (!Mind.bCovering || !bCover);
		// (Counted from when they start to rise, which takes them half a second: in view for one to two and a half, and down again, whoever they cover.)
		// (Down at the pace people go down, the head is a fifth of a second longer above the stone: off that much sooner.)
		const double Most = (FSpaceCoverMind::ShortPeeks() ? (Mind.bCovering ? 2.1 : 1.5+1.1*Mind.Nerve) : Mind.bCovering ? 5. : 2.6+1.4*Mind.Nerve)-(bStaysPut && Mind.Spot.bLow ? .2 : 0.);
		// (They have come round, or somebody else is nearer now, on this side of the wall. Turned right about over feet that stayed at the wall, one
		// fought on like that for four seconds.)
		static const bool bPriorRound = FParse::Param(FCommandLine::Get(), TEXT("PriorFoeBehind"));
		if (!bPriorRound && FightActsOn() && (FVector::VectorPlaneProject(Them-FloorAt, Up).GetSafeNormal() | -Mind.Spot.Normal) < -.1)
		{
			BurstLeft = 0;
			if (PlanCover(Target, false)) { SpaceCoverSquad::AskMove(this, Mine, Now); Go(); }
			else { LeaveCover(); Mind.PlanIn = .6; }
			break;
		}
		if (Mind.Out >= 1. && bIsMetaHumanBody && Mind.CheckIn <= 0.)
		{
			// (Whoever they are after moves, and takes the barrel with them: it is not to be drawn into the edge.)
			static const bool bPriorPeek = FParse::Param(FCommandLine::Get(), TEXT("PriorCleanPeek"));
			Mind.CheckIn = .16;
			Mind.bTight = !bPriorPeek && FightActsOn() && !PeekIsClean(Mind.Spot, Mind.Spot.bOver && (Mind.bOver || !Mind.Spot.bRound), FloorAt, Chest, .45);
			if (Mind.bTight) { BurstLeft = 0; }
		}
		Mind.BlockedFor = Mind.Out >= 1. && (!Mind.bMuzzleClear || Mind.bTight) && BurstLeft <= 0 ? Mind.BlockedFor+Dt : 0.;
		// (The barrel comes down onto them a fifth of a second after the body is out. Counted from the body, one look in four was given up just as there
		// was a shot, and with a friend running they were straight out again: out and in every second and a half, the feet never catching up.)
		static const bool bPriorHaste = FParse::Param(FCommandLine::Get(), TEXT("PriorPeekHaste"));
		if (Mind.BlockedFor > (bPriorHaste || Mind.bTight ? .4 : .95))
		{
			++Mind.Blocked;
			if (bPriorHaste) { Settle(.3, .8); } else { Settle(.5+.5*Mind.Blocked, 1.+.8*Mind.Blocked); }
			if (Mind.Blocked >= 2) { Mind.PlanIn = 0.; }
			break;
		}
		// (Whoever they were shooting at went back in with half the burst still to come: nobody stands there for the rest of it.)
		if (Mind.PhaseFor > Most+(FSpaceCoverMind::ShortPeeks() ? .35 : .9)) { BurstLeft = 0; }
		if (bBeaten || bDone || Mag <= 0 || bBusy || (Mind.PhaseFor > Most && BurstLeft <= 0))
		{
			Mind.BlindLooks = bSeesFoe || LostFor < 1. ? 0 : Mind.BlindLooks+1;
			// (Up for less long, they are up the sooner again; for a friend who runs, at once.)
			if (FSpaceCoverMind::ShortPeeks() && !bBeaten) { const bool bFor = Mind.bCovering; Settle(bFor ? .3 : .5, bFor ? .7 : 1.6); }
			else { Settle(bBeaten ? 1.2 : .7, bBeaten ? 2.6 : 2.2); }
			if (Mind.BlindLooks >= 2) { Mind.PlanIn = 0.; }
		}
		break;
	}
	case EPhase::Blind:
	{
		// (With a friend walked into the way the arm stayed out there on the wall for a second and a half, and nothing came of it.)
		static const bool bPriorBlindIdle = FParse::Param(FCommandLine::Get(), TEXT("PriorBlindIdle"));
		if (Mind.Blind < .95 || Mind.BlindShots != Mag) { Mind.BlindIdle = 0.; Mind.BlindShots = Mag; } else { Mind.BlindIdle += Dt; }
		if (Mind.PhaseFor > (Mind.Blind < .5 ? 1.7 : 2.4) || (Mind.Bursts <= 0 && BurstLeft <= 0) || Mag <= 0 || bBusy || (!bPriorBlindIdle && Mind.BlindIdle > .55)) { Settle(1., 2.4); }
	}
		break;
	}
	if (Mind.Phase == EPhase::Open && Mag <= 0 && !bBusy) { Refill(); }

	// --- getting there ---
	Lap(FSpaceFightCost::LapWay);
	double Speed = 0.;
	// What stands where the weapon and the arm under it are held, before them and a little to either side, and which way is off it.
	static const bool bPriorPaceBack = FParse::Param(FCommandLine::Get(), TEXT("PriorPaceBack"));
	const auto TooNear = [&]() { if (!bPriorPaceBack) { OffTheWall(Dt); } };
	MoveDir = FVector::ZeroVector;
	// (And up from behind it before they go over it. The vault took over from the crouch as they were: the hips went up a foot in one frame, and again
	// when what was left of the crouch dropped off in the middle of it.)
	static const bool bPriorUpOver = FParse::Param(FCommandLine::Get(), TEXT("PriorUpOver"));
	const bool bUpFirst = !bPriorUpOver && Mind.Weight > .03 && Mind.Legs.Num() > 1 && FVector::Dist(Mind.Legs[0], State.Acts.VaultAt) < 2. && FVector::VectorPlaneProject(Mind.Legs[0]-FloorAt, Up).Size() < 24.;
	if (Mind.Phase == EPhase::Dash && !Mind.Legs.IsEmpty() && State.Acts.Prone < .12 && !bUpFirst) // (up first)
	{
		double Left = 0.;
		FVector From = FloorAt;
		for (const FVector& Leg : Mind.Legs) { Left += FVector::VectorPlaneProject(Leg-From, Up).Size(); From = Leg; }
		const FVector Next = FVector::VectorPlaneProject(Mind.Legs[0]-FloorAt, Up);
		// Off at once, and slowing in time to stop against it rather than in it.
		// (A metre and a half is a side step, at a walk and facing them.)
		const double Pace = FMath::Min(FSpaceCoverMind::HoldsCourse() && Mind.WholeCm < 150. ? 130. : Left > 220. ? RunCm*1.12 : Mind.bSpot && Mind.Spot.bLow && FSpaceFightSteps::Low() && FightActsOn() ? RunCm*.8 : TrotCm*.8, FMath::Sqrt(2.*640.*FMath::Max(Left-8., 0.))+45.);
		static const bool bPriorBack = FParse::Param(FCommandLine::Get(), TEXT("PriorBackRun"));
		// (A leg that will not take the weight, and a barrel that is to stay on somebody, both slow them.)
		const double Able = GoAlong(Left, Dt);
		const double Most = bPriorBack ? Pace : FMath::Min(Pace, SpaceFootMost(Facing, Next, RunCm*1.12)*Able);
		// (The first strides are short ones.)
		static const bool bPriorGather = FParse::Param(FCommandLine::Get(), TEXT("PriorGather")); // (nobody gets up to a run faster than that)
		Mind.Speed = FMath::FInterpConstantTo(Mind.Speed, Most, Dt, Mind.Speed > Most ? 1400. : bPriorBack ? 900. : bPriorGather ? 350.+2.2*Mind.Speed : FMath::Min(350.+2.2*Mind.Speed, 780.));
		Speed = FMath::Min(Mind.Speed, Next.Size()/FMath::Max(Dt, .001));
		// Round people and not through them: past the shoulder that is nearer to the way they are going.
		FVector Goes = Next;
		static const bool bPriorThrough = FParse::Param(FCommandLine::Get(), TEXT("PriorRunThrough"));
		if (!bPriorThrough && Left > 55.)
		{
			const FVector Way = Next.GetSafeNormal(), Beside = Up^Way;
			// (An elbow and a rifle stick out further than a shoulder: at half a metre one went into whoever knelt there.)
			static const bool bPriorPass = FParse::Param(FCommandLine::Get(), TEXT("PriorPassWide"));
			const double Wide = bPriorPass ? 78. : 112.;
			double Aside = 0.;
			for (AActor* Each : Everyone(GetWorld()))
			{
				const ASpaceNpc* Other = Cast<ASpaceNpc>(Each);
				if (!Other || Other == this || Other->IsDead() || Other->Acts().bFloored) { continue; }
				const FVector Gap = FVector::VectorPlaneProject(Other->FloorAt-FloorAt, Up);
				const double Ahead = Gap | Way, Off = Gap | Beside;
				if (Ahead < -20. || Ahead > 210. || FMath::Abs(Off) > Wide || FMath::Abs((Other->FloorAt-FloorAt) | Up) > 120.) { continue; }
				Aside += (Off > 0. ? -1. : 1.)*(1.-FMath::Abs(Off)/Wide)*(1.-FMath::Max(Ahead, 0.)/210.);
			}
			// (Straight at somebody the side could change from frame to frame: they keep to the one they took.)
			if (FMath::Abs(Aside) > .02) { Mind.PassSide = Mind.PassSide == 0 ? (Aside > 0. ? 1 : -1) : Mind.PassSide; Goes = (Way+Beside*(Mind.PassSide*FMath::Min(1.1, 1.7*FMath::Abs(Aside)))).GetSafeNormal()*Next.Size(); }
			else { Mind.PassSide = 0; }
		}
		// Along a wall they keep an arm's length off it, until they are all but there. (Bent low beside one, the forearm went 24 cm into it.)
		if (Left > 90.) { TooNear(); } else { Mind.BackOff = FVector::ZeroVector; }
		if (!Mind.BackOff.IsZero())
		{
			const FVector Way = Goes.GetSafeNormal();
			Goes = (Way-Mind.BackOff*FMath::Min(0., Way | Mind.BackOff)*.8+Mind.BackOff*.55).GetSafeNormal(UE_SMALL_NUMBER, Way)*Goes.Size();
		}
		// The first strides and the last ones the way they were filmed: out of the stand, round into the run if it goes another way, or off to one side with
		// the weapon on them; and to a stand in two steps on the very place, turned as they will stand there, or down on a knee where it is low.
		// (Out from behind something the first leg is only a pace straight back from it: they round that off.)
		const FVector Toward = Mind.Legs.Num() > 1 && Next.Size() < 130. ? FVector::VectorPlaneProject(Mind.Legs[0]+(Mind.Legs[1]-Mind.Legs[0]).GetClampedToMaxSize(130.)-FloorAt, Up).GetSafeNormal(UE_SMALL_NUMBER, Goes.GetSafeNormal()) : Goes.GetSafeNormal();
		const bool bDown = Mind.bSpot && Mind.Spot.bLow, bLast = Mind.Legs.Num() == 1 && !(bDown && !FSpaceFightSteps::Low()) && Mind.BackOff.IsZero();
		const FVector Stands = !bLast ? FVector::ZeroVector : bDown ? FQuat(Up, (Mind.Spot.bOver && !Mind.Spot.bRound) || Mind.Spot.Side > 0. ? .50 : -.42).RotateVector(-Mind.Spot.Normal) : Mind.bSpot ? (Mind.Spot.Along*FMath::Cos(Mind.BackTurn)+Mind.Spot.Normal*FMath::Sin(Mind.BackTurn)).GetSafeNormal() : Level;
		const FVector Turned = SetOffFacing(Toward, Level);
		const bool bWasLast = Mind.Steps.Stopping();
		const EStrode Strode = Strides(Toward, Next, Left, FMath::Min(Pace, SpaceFootMost(Turned, Toward, RunCm*1.12)*Able), Turned, Stands, Mind.Speed, Dt, bDown);
		if (Strode != EStrode::No) { Speed = Mind.Speed; }
		// (There, or as good as: nobody shuffles on by a hand's breadth.)
		if (bWasLast && !Mind.Steps.Stopping() && Left < 24.) { Mind.Legs.SetNum(1); Mind.Legs[0] = FloorAt; }
		const bool bStepped = Strode == EStrode::No ? Advance(Goes, Speed, Dt, true) : Strode == EStrode::Yes;
		// Somebody has got there before them: a friend on that very spot, or one of the others anywhere near it. They turn off while there is still way to do it in.
		static const bool bPriorFirst = FParse::Param(FCommandLine::Get(), TEXT("PriorFoePlace"));
		bool bGone = false;
		if (!bPriorFirst && Mind.bSpot && Left > 90. && Left < 900. && Now >= Mind.GoneNext)
		{
			Mind.GoneNext = Now+.2;
			for (AActor* Each : Everyone(GetWorld()))
			{
				const ASpaceNpc* Other = Cast<ASpaceNpc>(Each);
				if (!Other || Other == this || Other->IsOutOfIt() || !Other->IsFighting()) { continue; }
				const double Near = FVector::Dist(Other->FloorAt, Mind.Spot.StandCm);
				bGone |= Other->Side() != Side() ? Near < 260. : Near < 80. && Other->StreetVelocityCm() < 40.;
			}
		}
		// (Open ground as well, and whoever it is: by somebody who stands there by now, or was nearer to it.)
		if (!bGone && Left > 90. && Left < 900.)
		{
			if (const ASpaceNpc* Whose = PlaceOf(*this, Mind.GoalCm, 85.)) { bGone = FVector::Dist(Whose->Feet(), Mind.GoalCm) < Left; }
		}
		// Nor on to where the enemy by now has a clear line: looked at twice, so that a step to the side does not do it.
		if (FSpaceCoverMind::HoldsCourse() && !bGone && Mind.bSpot && Left > 250. && Now >= Mind.LineNext)
		{
			Mind.LineNext = Now+.35;
			SpaceCoverGround::FAsk Ask;
			Ask.World = GetWorld();
			Ask.Up = Up;
			Ask.ThreatFloorCm = Them;
			Ask.ThreatChestCm = Target->GetActorLocation()+Up*ChestCm;
			Ask.Ignore = &Everyone(GetWorld());
			Mind.InLine = SpaceCoverGround::Shields(Mind.Spot, Ask) ? 0 : Mind.InLine+1;
			bGone = Mind.InLine >= 2;
		}
		// Sent along a wall away from where they are going, they are not getting there.
		Mind.AwryFor = bStepped && (MoveDir | Next.GetSafeNormal()) < .25 ? Mind.AwryFor+Dt : 0.;
		Mind.StuckFor = bStepped ? 0. : Mind.StuckFor+Dt;
		if (!bStepped) { Speed = 0.; }
		const auto Walled = [&](const FVector& To, const double Wide)
		{
			const FSpaceFightCost::FScope Counts(FSpaceFightCost::Ways);
			FCollisionQueryParams Query(FName(TEXT("CoverRound")), false, this);
			const auto& Surfaces = WalkableSurfaces(GetWorld(), Query);
			FHitResult Hit;
			return GetWorld()->SweepSingleByChannel(Hit, FloorAt+Up*92., To+Up*92., FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(static_cast<float>(Wide)), Query, Surfaces);
		};
		const double ToLeg = FVector::VectorPlaneProject(Mind.Legs[0]-FloorAt, Up).Size();
		// (The way was looked over at the height of a chest, and what stood in it was a planter or a bench: they broke off three metres short and fought on in the open.)
		const auto RoundIt = [&]()
		{
			static const bool bPriorWay = FParse::Param(FCommandLine::Get(), TEXT("PriorGivesUpWay"));
			if (bPriorWay || Mind.Reroutes >= 3 || Now < Mind.RerouteNext) { return false; }
			Mind.RerouteNext = Now+.3;
			FCollisionQueryParams Query(FName(TEXT("CoverRound")), false, this);
			Query.AddIgnoredActors(Everyone(GetWorld()));
			const auto Free = [&](const FVector& From, const FVector& To)
			{
				FHitResult Hit;
				for (const double High : {48., 100.}) { if (GetWorld()->SweepSingleByChannel(Hit, From+Up*High, To+Up*High, FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(25.f), Query) && (!Hit.bStartPenetrating || High > 60.)) { return false; } }
				return true;
			};
			const FVector Way = FVector::VectorPlaneProject(Mind.Legs[0]-FloorAt, Up).GetSafeNormal();
			double Best = 1.e9; FVector By;
			for (const double Turn : {.5, -.5, .95, -.95, 1.45, -1.45, 2., -2.}) for (const double Far : {90., 170., 280., 400.})
			{
				FVector Floor;
				const FVector There = FloorAt+FQuat(Up, Turn).RotateVector(Way)*Far;
				if (!FloorUnder(There, Floor) || FMath::Abs((Floor-FloorAt) | Up) > 60. || !Free(FloorAt, Floor) || !Free(Floor, Mind.Legs[0])) { continue; }
				const double Long = Far+FVector::Dist(Floor, Mind.Legs[0])+OnFallen(*this, Floor, Up, 60.)*200.;
				if (Long < Best) { Best = Long; By = Floor; }
			}
			if (Best > 1.e8) { return false; }
			++Mind.Reroutes;
			Mind.Legs.Insert(By, 0);
			static const bool bTrace = FParse::Param(FCommandLine::Get(), TEXT("CoverTrace"));
			if (bTrace) { UE_LOG(LogTemp, Display, TEXT("[round] %s goes round something, %.0f cm more, %.0f cm to go"), *Name(), Best-ToLeg, Left); }
			return true;
		};
		// (A corner is cut only where the way on is open. Cut too soon, they came up against the wrong side of the wall.)
		const auto Breaks = [&](const double Prior) { LeaveCover(); Mind.PlanIn = FSpaceCoverMind::HoldsCourse() ? Mind.BreaksOff(FloorAt, Up, Now) : Prior; };
		if (bGone) { Mind.To(EPhase::Open); Breaks(0.); }
		else if (Mind.Legs.Num() > 1 && FVector::Dist(Mind.Legs[0], State.Acts.VaultAt) < 2. && ToLeg < 24.)
		{
			// Over it, without breaking step.
			State.Acts.VaultAt = FVector::ZeroVector;
			const FVector Over = Mind.Legs[1]-FloorAt;
			Mind.Legs.RemoveAt(0);
			BeginVault(Over, FMath::Max(Speed, 250.));
		}
		else if (Mind.Legs.Num() > 1 ? ToLeg < 10. || (ToLeg < (Mind.Steps.Going() ? 95. : 45.) && !Walled(Mind.Legs[1], 20.)) : ToLeg < 7.) { Mind.Legs.RemoveAt(0); }
		else if (Mind.Legs.Num() == 1 && Mind.bSpot && Left < 160. && (Mind.StuckFor > .1 || Mind.AwryFor > .1) && Walled(Mind.Spot.StandCm, 6.))
		{
			// The wall itself is between them and their place: round the end of it, or somewhere else.
			if (Mind.bRounded || !Mind.Spot.bRound) { Mind.To(EPhase::Open); Breaks(.1); }
			else
			{
				Mind.bRounded = true;
				Mind.StuckFor = Mind.AwryFor = 0.;
				Mind.Legs.Insert(Mind.Spot.EdgeCm+Mind.Spot.Along*48.+Mind.Spot.Normal*42., 0);
				Mind.Legs.Insert(Mind.Spot.EdgeCm+Mind.Spot.Along*50.-Mind.Spot.Normal*30., 0);
			}
		}
		else if (Mind.Legs.Num() == 1 && Left < 40. && (Mind.StuckFor > .1 || Mind.AwryFor > .1)) { Mind.Legs.Reset(); }
		else if ((Mind.StuckFor > .2 || Mind.AwryFor > .25) && Left > 60. && RoundIt()) { Mind.StuckFor = Mind.AwryFor = 0.; }
		else if (Mind.StuckFor > .45 || Mind.AwryFor > .4 || Mind.PhaseFor > (FSpaceCoverMind::HoldsCourse() ? FMath::Max(6., Mind.WholeCm/90.) : 6.)) { Mind.To(EPhase::Open); Breaks(.2+Chance()*.3); } // (limping, or bent low, a long way takes longer)
	}

	else if (Mind.Phase == EPhase::Open && Mind.PhaseFor > .15 && Mind.Weight < .05 && !State.Acts.bProne && State.Acts.Prone < .05 && !State.Acts.bFloored && !State.Acts.Throwing())
	{
		// Right up against something and not behind it, a rifle and the arm under it have nowhere to be but in the wall: half a pace back.
		TooNear();
		if (!Mind.BackOff.IsZero())
		{
			Speed = 75.;
			if (!Advance(Mind.BackOff*100., Speed, Dt, true)) { Speed = 0.; Mind.BackOff = FVector::ZeroVector; Mind.NearIn = .8; }
		}
	}
	if (Mind.Phase != EPhase::Open && Mind.Phase != EPhase::Dash) { Mind.BackOff = FVector::ZeroVector; Mind.NearIn = 0.; }

	// --- behind it, and out ---
	Lap(FSpaceFightCost::LapOut);
	const bool bOn = Mind.On();
	const SpaceCoverGround::FSpot& Spot = Mind.Spot;
	// Something low right before them, and the enemy beyond it: nobody stands there upright in full view, however calm they are. They go down and look
	// again whether it will do for cover; with no shot from there after a while they may stand up and fire over it.
	static const bool bPriorLowBy = FParse::Param(FCommandLine::Get(), TEXT("PriorLowBy"));
	if (Mind.Phase != EPhase::Open || !Target || bPriorLowBy || !FightActsOn()) { Mind.bLowBy = false; Mind.LowIn = 0.; }
	else if ((Mind.LowIn -= Dt) <= 0.)
	{
		Mind.LowIn = .25;
		FCollisionQueryParams Query(FName(TEXT("CoverLow")), false, this);
		Query.AddIgnoredActors(Everyone(GetWorld()));
		FHitResult Hit;
		const FVector Toward = FVector::VectorPlaneProject(Target->GetActorLocation()-FloorAt, Up).GetSafeNormal();
		const bool bLowNow = GetWorld()->LineTraceSingleByChannel(Hit, FloorAt+Up*58., FloorAt+Up*58.+Toward*170., ECC_Visibility, Query) && !GetWorld()->LineTraceSingleByChannel(Hit, FloorAt+Up*140., FloorAt+Up*140.+Toward*190., ECC_Visibility, Query);
		if (bLowNow && !Mind.bLowBy) { Mind.PlanIn = FMath::Min(Mind.PlanIn, .15); }
		Mind.bLowBy = bLowNow;
	}
	// Nobody stands in the open and aims for longer than two seconds without a shot or a step: they look for somewhere else, and until then they go down.
	static const bool bPriorStands = FParse::Param(FCommandLine::Get(), TEXT("PriorStandsAbout"));
	const bool bIdle = !bPriorStands && FightActsOn() && Mind.Phase == EPhase::Open && BurstLeft <= 0 && Speed < 20. && !State.Acts.bProne && State.Acts.Prone < .05 && !State.Acts.Throwing();
	if (Mind.Phase != EPhase::Open || State.Acts.bProne) { Mind.bDownNow = false; }
	if (!bIdle || Mind.Weight > .5) { Mind.IdleFor = 0.; }
	else if ((Mind.IdleFor += Dt) > 1.6 && !Mind.bDownNow) { Mind.bDownNow = true; if (!bStaysPut) { Mind.PlanIn = FMath::Min(Mind.PlanIn, .25); } }
	else if (bStaysPut && !Mind.bDownNow && Mind.IdleFor > 1.25 && Mind.IdleFor-Dt <= 1.25) { Mind.PlanIn = 0.; } // (first look for somewhere, then go down where they are: not down, and off again)
	// (And whoever is quick to shoot stood there at full height all the while they did, nine rounds in three seconds beside a tent pole. In sight of somebody who shoots back everybody goes down.)
	static const bool bPriorKneels = FParse::Param(FCommandLine::Get(), TEXT("PriorKneelsOpen"));
	if (!bPriorKneels && FightActsOn() && bSeesFoe && Mind.Phase == EPhase::Open && !Mind.bLowBy && !State.Acts.bProne && Speed < 20. && Mind.PhaseFor > .7+.5*Mind.Patience) { Mind.bDownNow = true; }
	// With nothing to get behind they make themselves small on a knee, those of them who think of it.
	// (Nobody goes down on a knee before somebody two steps off.)
	static const bool bPriorHeldOn = FParse::Param(FCommandLine::Get(), TEXT("PriorHeldOn"));
	const bool bAtArms = !bPriorHeldOn && Target && bSeesFoe && Mind.Weight < .3 && FVector::Dist(Target->GetActorLocation(), GetActorLocation()) < 260.;
	const bool bKneel = !bAtArms && !State.Acts.bProne && State.Acts.Prone < .5 && Mind.Phase == EPhase::Open && Mind.PhaseFor > (Mind.bLowBy ? .15 : .5) && Mind.BackOff.IsZero() && (bBusy || Mind.bDownNow || Mind.Stress > .15 || Mind.Patience > .4 || (Mind.bLowBy && (FSpaceCoverMind::ShortPeeks() ? FMath::Fmod(Mind.PhaseFor, 4.8) < 2.9 : Mind.PhaseFor < 4.)));
	if (bOn) { Mind.bKnee = false; } else if (bKneel) { Mind.bKnee = true; }
	// Getting up again they keep the weapon where it is and the feet where they are. (It was done in a quarter of a second, by a pose nobody saw to any more.)
	static const bool bPriorRise = FParse::Param(FCommandLine::Get(), TEXT("PriorRise"));
	const bool bRises = !bPriorRise && !bKneel && Mind.bKnee && Mind.Phase == EPhase::Open && Mind.Weight > 0. && State.Acts.Prone < .5;
	const bool bOut = Mind.Phase == EPhase::Out || ((bKneel || bRises) && !bBusy), bBlind = Mind.Phase == EPhase::Blind;
	const double OutWas = Mind.Out;
	Mind.Out = FMath::FInterpConstantTo(Mind.Out, bOut ? 1. : 0., Dt, bOut ? (Mind.Phase == EPhase::Out && Mind.Out >= .62 && !(Spot.bOver && (Mind.bOver || !Spot.bRound)) ? 1.5 : Spot.bLow || bKneel ? 2.1 : 1.8) : (Mind.Stress > .5 ? 3. : 2.2));
	// The body first, then the weapon: it is not brought to bear before they face that way. (Else the arm made up the difference, through the chest.)
	static const bool bPriorFace = FParse::Param(FCommandLine::Get(), TEXT("PriorFaceFirst"));
	const double Raise = bKneel || Spot.bOver ? .44 : .66;
	if (!bPriorFace && Mind.Out > Raise && Mind.Out > OutWas && OutWas < .97 && FMath::Abs(bOn ? Mind.FaceOff : FMath::Atan2((Facing^Level) | Up, Facing | Level)) > .55) { Mind.Out = FMath::Max(OutWas, Raise); }
	if (Mind.Phase == EPhase::Out && Spot.bRound && !(Spot.bOver && Mind.bOver) && Mind.Out > .62 && OutWas < Mind.Out && OutWas <= .63 && FVector::VectorPlaneProject(Spot.OutCm-FloorAt, Up).Size() > 9.)
	{
		Mind.Out = FMath::Max(OutWas, .62); // the barrel stays up until they have got to the end
	}
	else if (Mind.Phase == EPhase::Out && Spot.bRound && !(Spot.bOver && Mind.bOver) && Mind.Out > .62 && OutWas <= .63)
	{
		// And until there is a shot to be had: brought down without one, it goes into whatever is in the way.
		const FVector Past = Spot.EdgeCm+Up*(Spot.bLow ? 96. : 141.);
		FCollisionQueryParams Query(FName(TEXT("CoverLook")), true, this);
		for (AActor* Each : Everyone(GetWorld())) { Query.AddIgnoredActor(Each); }
		bool bShot = false;
		for (const double Beside : {11., 34.})
		{
			const FVector From = Past+Spot.Along*Beside;
			FHitResult Hit;
			bShot |= !GetWorld()->LineTraceSingleByChannel(Hit, From, From+(Chest-From).GetClampedToMaxSize(220.), ECC_Visibility, Query);
		}
		if (!bShot)
		{
			Mind.Out = FMath::Max(OutWas, .62);
			Mind.LookedFor += Dt;
			if (Mind.LookedFor > .45)
			{
				++Mind.Blocked;
				Settle(.3, .8);
				if (Mind.Blocked >= 2) { Mind.PlanIn = 0.; }
			}
		}
	}
	// Blind too the body comes first and the arm after it. With their back to the wall and its end on their left, the pistol went there through the chest.
	static const bool bPriorBlindTurn = FParse::Param(FCommandLine::Get(), TEXT("PriorBlindTurn"));
	const double BlindWas = Mind.Blind;
	Mind.Blind = FMath::FInterpConstantTo(Mind.Blind, bBlind ? 1. : 0., Dt, 2.);
	if (bBlind && !bPriorBlindTurn && BlindWas < .5 && Mind.PhaseFor < 1.2 && (BlindWas <= 0. || FMath::Abs(Mind.FaceOff) > .4)) { Mind.Blind = FMath::Max(BlindWas, .04); }
	// Somebody to one side or behind them: on the knee they step round, staying low, as it was filmed. (They were spun round on it, half about in less than a second.)
	{
		const double Off = FMath::Acos(FMath::Clamp(Facing | Level, -1., 1.));
		// (Not quite round when the clip was over, they stood at full height before a bare wall for two seconds and a half, under fire, waiting for the rest of it.)
		static const bool bPriorTurnsLow = FParse::Param(FCommandLine::Get(), TEXT("PriorTurnsLow"));
		Mind.TurnsFor = Mind.bTurnsLow ? Mind.TurnsFor+Dt : 0.;
		if (!bKneel || bBusy || Mind.TurnsFor > 2.6 || (Mind.bTurnsLow && (Off < .35 || (!bPriorTurnsLow && Mind.TurnsFor > .45)) && !Mind.Steps.Playing())) { Mind.bTurnsLow = false; }
		else if (Off > 1. && Mind.Weight > .3 && FSpaceFightSteps::Low()) { Mind.bTurnsLow = true; }
		if (Mind.bTurnsLow && Mind.Weight <= .01) { Mind.Feet.Clear(); } // (and from wherever the feet are then)
	}
	Mind.Weight = FMath::FInterpConstantTo(Mind.Weight, bOn || (bKneel && !Mind.bTurnsLow) ? 1. : 0., Dt, bOn ? 3.4 : Mind.bTurnsLow ? 4.5 : bKneel ? 2.2 : bRises ? 1.5 : bPriorRise ? 4.2 : 3.4);
	bInCover = bOn;
	bCoverLow = bOn && Spot.bLow;
	bPeeking = bOn && bOut && Mind.Out > .5;
	if (Mind.Phase != EPhase::Dash || !FightActsOn()) { Crouch = FMath::FInterpConstantTo(Crouch, 0., Dt, 4.); }

	Lap(FSpaceFightCost::LapFeet);
	FVector Eye = GetActorLocation()+Up*EyeCm;
	USpaceAnimInstance* Pose = Body ? Cast<USpaceAnimInstance>(Body->GetAnimInstance()) : nullptr;
	const auto Planted = [&]()
	{
		// The feet begin where the run left them.
		if (Mind.Feet.bSet || !Body->DoesSocketExist(TEXT("foot_l"))) { return; }
		SpaceCoverBody::FFoot Start[2];
		static const FName Names[2][2] = {{FName(TEXT("foot_l")), FName(TEXT("ball_l"))}, {FName(TEXT("foot_r")), FName(TEXT("ball_r"))}};
		for (int32 I = 0; I < 2; ++I)
		{
			const FVector Ankle = Body->GetSocketLocation(Names[I][0]);
			Start[I].AtCm = Ankle-Up*((Ankle-FloorAt) | Up);
			Start[I].Toe = FVector::VectorPlaneProject(Body->GetSocketLocation(Names[I][1])-Ankle, Up).GetSafeNormal(UE_SMALL_NUMBER, Facing);
		}
		Mind.Feet.Set(Start[0], Start[1]);
	};
	const auto Ground = [this, &Mind](const FVector& At, FVector& Out)
	{
		const FSpaceFightCost::FScope Counts(FSpaceFightCost::Boots);
		// What a boot meets first on its way down. (Asked for a floor to stand on, a rear foot was sent to the land under the paving, 8 cm down.)
		static const bool bPriorBoot = FParse::Param(FCommandLine::Get(), TEXT("PriorBootFloor")), bPriorBuilt = bPriorBoot || FParse::Param(FCommandLine::Get(), TEXT("PriorStandBuilt"));
		static const bool bPriorSeen = FParse::Param(FCommandLine::Get(), TEXT("PriorBootSeen"));
		FCollisionQueryParams Query(FName(TEXT("FightBoot")), !bPriorSeen, this); // (what is drawn: against the plain shape for walking on, both boots of one went 11 cm into the paving)
		const auto& Surfaces = WalkableSurfaces(GetWorld(), Query);
		// (On open ground a boot goes where the slope is. Only over paving is the land beneath no place for it.)
		const auto Built = [&]()
		{
			const ASpaceGameMode* Realm = GetWorld()->GetAuthGameMode<ASpaceGameMode>();
			const APlanetActor* Under = Realm ? Realm->BodyAt(FloorAt) : nullptr;
			return Under && ((FloorAt-Under->GroundUnder(FloorAt)) | Up) > 4.;
		};
		FHitResult Hit;
		if (!bPriorBoot && GetWorld()->LineTraceSingleByChannel(Hit, At+Up*24., At-Up*24., ECC_Visibility, Query, Surfaces) && !Hit.bStartPenetrating && (Hit.ImpactNormal | Up) > .7 && !Cast<ASpaceNpc>(Hit.GetActor()))
		{
			Out = Hit.ImpactPoint;
			if (bPriorBuilt || !Cast<APlanetActor>(Hit.GetActor()) || ((FloorAt-Out) | Up) < 6. || !Built())
			{
				// (Well below their own floor: said once, with what lies there. The land to walk on may be a coarser piece than the one that is drawn: then
				// it is the land itself that counts. One boot was 15 cm down in level ground for as long as they waited.)
				static const bool bPriorSunk = FParse::Param(FCommandLine::Get(), TEXT("PriorBootSunk"));
				const double Down = (FloorAt-Out) | Up;
				if (bPriorSunk || Down < 7.) { return true; }
				const ASpaceGameMode* Realm = GetWorld()->GetAuthGameMode<ASpaceGameMode>();
				const APlanetActor* Under = Cast<APlanetActor>(Hit.GetActor()) && Realm ? Realm->BodyAt(FloorAt) : nullptr;
				const double Land = Under ? (Under->GroundUnder(At)-Out) | Up : 0.;
				if (GFrameCounter > Mind.BootTold+90)
				{
					Mind.BootTold = GFrameCounter;
					UE_LOG(LogTemp, Display, TEXT("[boot] %s: %.1f cm below their own floor lies %s %s, the land itself is %.1f cm over that, frame %llu"), *Name(), Down, *GetNameSafe(Hit.GetActor()), *GetNameSafe(Hit.GetComponent()), Land, GFrameCounter);
				}
				if (Land > 3.) { Out += Up*FMath::Min(Land, Down); }
				return true;
			}
		}
		else if (!FloorUnder(At, Out)) { return false; }
		else if (bPriorBuilt || ((FloorAt-Out) | Up) < 6. || !Built()) { return true; }
		// (The bare land under the paving they stand on: both feet reached 14 cm down through it. The boot goes down level with the rest of them.)
		if (GFrameCounter > Mind.BootTold+90)
		{
			Mind.BootTold = GFrameCounter;
			UE_LOG(LogTemp, Display, TEXT("[boot] %s: the land lies %.1f cm from their own floor, the boot met %s %s%s, frame %llu"), *Name(), (Out-FloorAt) | Up,
				*GetNameSafe(Hit.GetActor()), *GetNameSafe(Hit.GetComponent()), Hit.bStartPenetrating ? TEXT(" from within") : TEXT(""), GFrameCounter);
		}
		Out = At-Up*((At-FloorAt) | Up);
		return true;
	};
	// Everybody was down on the same knee with the same back: by person, and by the place they are in.
	static const bool bPriorWays = FParse::Param(FCommandLine::Get(), TEXT("PriorKneelWays"));
	if (Pose) { Pose->Cover.Bow = bPriorWays ? 0. : ((PersonId*37)%11-4)*.017; }
	if (Pose && (bKneel || bRises))
	{
		const double Ease = FMath::SmoothStep(0., 1., Mind.Out);
		Planted();
		// (The boots went where they would face in the end, up to 140 degrees ahead of the body, and the hips are laid over the boots: whoever had just got up with
		// the enemy behind them was wrung right round at the waist in three frames.)
		static const bool bPriorToes = FParse::Param(FCommandLine::Get(), TEXT("PriorKneelToes"));
		const double Round = FMath::Atan2((Facing^Level) | Up, Facing | Level);
		Mind.Feet.Advance(Dt, SpaceCoverBody::Stance(true, true, 1., 52., bPriorWays ? 0 : (PersonId/3)%2), FloorAt,
			bPriorToes ? Level : FQuat(Up, FMath::Clamp(Round, -.45, .45)).RotateVector(Facing).GetSafeNormal(), Up, Ground, bPriorToes ? FVector::ZeroVector : Facing);
		SpaceCoverBody::FPose& Set = Pose->Cover;
		Set.bWall = false; Set.bLow = Set.bOver = true; Set.Side = 1.;
		Set.WallCm = FloorAt+Level*300.; Set.Normal = -Level; Set.Along = Up^Level; Set.EdgeCm = Set.WallCm+Set.Along*400.; Set.Up = Up; Set.TopCm = 89.;
		Set.Out = Mind.Out; Set.Blind = 0.; Set.Duck = FMath::FInterpTo(Set.Duck, .6*Mind.Flinch, Dt, 9.);
		Set.Aim = (Chest-(FloorAt+Up*FMath::Lerp(141., 97., FMath::SmoothStep(0., 1., Mind.Weight)))).GetSafeNormal();
		Set.Gaze = FMath::Lerp((Level-Up*.2).GetSafeNormal(), Set.Aim, Ease).GetSafeNormal();
		for (int32 I = 0; I < 2; ++I) { Set.Feet[I] = Mind.Feet.Foot[I]; }
	}
	else if (!bOn && Mind.Weight <= 0.) { Mind.Feet.Clear(); }
	if (Pose && bOn)
	{
		const double Ease = FMath::SmoothStep(0., .62, Mind.Out), Swing = FMath::SmoothStep(.12, .85, Mind.Out);
		const bool bOver = Spot.bOver && (Mind.bOver || !Spot.bRound);
		const FVector OutCm = bOver ? Spot.StandCm : Spot.OutCm;
		// To shoot blind round the end of something tall they have to be right beside it, or the arms do not reach.
		const bool bReach = !Spot.bLow && Spot.bRound;
		const FVector BlindCm = bReach ? Spot.StandCm+Spot.Along*FMath::Max(0., ((Spot.EdgeCm-Spot.StandCm) | Spot.Along)-19.) : Spot.StandCm;
		const FVector Want = FMath::Lerp(FMath::Lerp(Spot.StandCm, OutCm, Ease), BlindCm, FMath::SmoothStep(0., .6, Mind.Blind));
		{
			const FVector To = Want-FloorAt;
			Mind.Sliding = FMath::VInterpConstantTo(Mind.Sliding, (To*11.).GetClampedToMaxSize(Now < Mind.ShiftTill && Mind.Phase == EPhase::Hold ? 88. : 235.), Dt, 1700.f);
			const FVector Step = Mind.Sliding*Dt;
			FVector Next = FloorAt+(Step.Size() > To.Size() && (Step | To) > 0. ? To : Step);
			// No further than the boot still standing lets them, on their feet. (They were out before the second foot had left the ground: the hips had to sink a foot deep for the leg to reach, and the boot was dragged.)
			static const bool bPriorReach = FParse::Param(FCommandLine::Get(), TEXT("PriorLegReach"));
			for (int32 I = 0; I < 2 && !bPriorReach && !Spot.bLow && Mind.Feet.bSet; ++I)
			{
				const FVector Off = FVector::VectorPlaneProject(Next-Mind.Feet.Foot[I].AtCm, Up), Way = Off.GetSafeNormal();
				if (const double Goes = (Next-FloorAt) | Way, Over = Off.Size()-44.; Over > 0. && Goes > 0.) { Next -= Way*FMath::Min(Goes, Over); }
			}
			FloorAt = Next;
		}
		const FVector Into = -Spot.Normal;
		const FVector Aim = (Chest-(FloorAt+Up*(Spot.bLow ? FMath::Max(Spot.TopCm+8., 88.) : 141.))).GetSafeNormal();
		const FVector Ahead = FVector::VectorPlaneProject(Aim, Up).GetSafeNormal(UE_SMALL_NUMBER, Into);
		// Behind a tall wall they face its end with a shoulder or their back to it. Behind a low one they are half turned to it.
		// (Nearly square to a wall 72 cm high there was nowhere for the head to go but down into it, bent double for half the wait: now they kneel along it.)
		const bool bAside = Spot.bLow && SpaceCoverBody::LowAside();
		const FVector Rest = bAside ? FQuat(Up, !Spot.bRound || Spot.Side > 0. ? 1. : -1.).RotateVector(Into) : Spot.bLow ? FQuat(Up, bOver || Spot.Side > 0. ? .50 : -.42).RotateVector(Into)
			: (Spot.Along*FMath::Cos(Mind.BackTurn)+Spot.Normal*FMath::Sin(Mind.BackTurn)).GetSafeNormal();
		const double Turn = FMath::Atan2((Rest^Ahead) | Up, Rest | Ahead);
		double BlindTurn = 0.;
		if (!bPriorBlindTurn && (bBlind || Mind.Blind > .35))
		{
			// As far round as the arms do not go: a pistol reaches less far to their left, a rifle less far to their right. (Counted from the way along
			// the wall, so that they turn by the end of it and never the long way about.)
			const FVector Shoots = FVector::VectorPlaneProject(Aim+Spot.Along*(bReach ? FMath::Max(0., .08-(Aim | Spot.Along)) : 0.), Up).GetSafeNormal(UE_SMALL_NUMBER, Ahead);
			const auto Round = [&](const FVector& Way) { return FMath::Atan2((Spot.Along^Way) | Up, Spot.Along | Way); };
			const double To = bReach ? Round(Shoots)-Round(Rest) : FMath::Atan2((Rest^Shoots) | Up, Rest | Shoots);
			const bool bShort = GunReach < 9000.;
			BlindTurn = To-FMath::Clamp(To, bShort ? -.35 : -.90, bShort ? .50 : .25);
			// (And over something low, with the wall before them or to the right: with it on their left the arm went across over the head.)
			static const bool bPriorBlindSide = FParse::Param(FCommandLine::Get(), TEXT("PriorBlindSide"));
			if (Spot.bLow && !bPriorBlindSide)
			{
				const FVector Then = FQuat(Up, BlindTurn).RotateVector(Rest);
				const double Off = FMath::Atan2((Into^Then) | Up, Into | Then);
				BlindTurn += FMath::Clamp(Off, -1., .45)-Off;
			}
		}
		const FVector Waits = FQuat(Up, BlindTurn).RotateVector(Rest);
		const FVector Faces = State.Acts.SlideFaces(BlindTurn == 0. ? FQuat(Up, Turn*Swing).RotateVector(Rest) : Waits, Up);
		const double Off = FMath::Atan2((Facing^Faces) | Up, Facing | Faces);
		Mind.FaceOff = Off;
		if (FMath::Abs(Off) > .3 || FMath::Abs(Off) < .05) { Mind.Feet.Round = FMath::Abs(Off) < .05 ? 0. : Off; }
		// (No faster than the feet come round under them: half way about in as little as half a second, one boot was left pointing backwards.)
		static const bool bPriorFeetWait = FParse::Param(FCommandLine::Get(), TEXT("PriorFeetWait"));
		double Behind = 0.;
		for (int32 I = 0; I < 2 && Mind.Feet.bSet && !bPriorFeetWait; ++I)
		{
			const FVector Toe = Mind.Feet.Foot[I].Toe;
			Behind = FMath::Max(Behind, FMath::Atan2((Toe^Facing) | Up, Toe | Facing)*(Off < 0. ? -1. : 1.));
		}
		Mind.Back(Body, Dt);
		Facing = FQuat(Up, Mind.TurnBy(Off, Dt, 0., FMath::Lerp(1., .2, FMath::SmoothStep(.8, 1.6, Behind)))).RotateVector(Facing).GetSafeNormal();
		Planted();
		{
			// The feet are sent straight to where they are wanted; the body follows over them.
			// (Going back in, not before the body starts: it would be left hanging over them.)
			const bool bStill = bOut || (Mind.Phase == EPhase::Hold && Mind.Out > .58), bGoing = bStill && !(Spot.bLow && bOver);
			FVector Stand = bGoing ? Spot.OutCm : bBlind ? BlindCm : Spot.StandCm;
			// (But not further ahead than a step under a body that comes no faster than this one does: moving a metre along the wall, both boots shot there in
			// a fifth of a second, one after the other, and the hips came after them for a whole one. Now they shuffle.)
			static const bool bPriorShuffle = FParse::Param(FCommandLine::Get(), TEXT("PriorCoverShuffle"));
			if (!bPriorShuffle && Mind.Phase == EPhase::Hold && !bGoing)
			{
				const FVector Lead = FVector::VectorPlaneProject(Stand-FloorAt, Up); const double Most = 34.+.17*Mind.Sliding.Size();
				if (Lead.Size() > Most) { Stand -= Lead.GetSafeNormal()*(Lead.Size()-Most); }
			}
			// (Another way at another place, never while they are in one: the place itself is the dice.)
			const int32 KneelWay = bPriorWays || !Spot.bLow ? 0 : (PersonId+FMath::Abs(static_cast<int32>(FMath::RoundToInt64(Spot.TopCm+Spot.Normal.X*40.+Spot.Normal.Y*25.))))%3;
			const double Turned = Turn*Swing;
			// (Up over it at somebody well to the side, the feet come round for what the hips and the back do not reach.)
			const FVector Squared = bGoing ? Ahead : BlindTurn == 0. && FMath::Abs(Turned) > (bAside ? .5 : .75) ? FQuat(Up, Turned-FMath::Sign(Turned)*(bAside ? .5 : .75)).RotateVector(Rest) : Waits;
			Mind.Feet.Advance(Dt, SpaceCoverBody::Stance(Spot.bLow, bStill, Spot.Side, bOver ? FMath::Lerp(50., FMath::Clamp(Spot.TopCm-38., 50., 86.), Ease) : 50., KneelWay),
				Stand, Squared, Up, Ground, Facing);
		}
		SpaceCoverBody::FPose& Set = Pose->Cover;
		Set.bWall = true; Set.bLow = Spot.bLow; Set.bOver = bOver; Set.Side = Spot.Side;
		Set.WallCm = Spot.WallCm; Set.EdgeCm = Spot.EdgeCm; Set.Normal = Spot.Normal; Set.Along = Spot.Along; Set.Up = Up; Set.TopCm = Spot.TopCm;
		Set.Out = Mind.Out; Set.Blind = Mind.Blind;
		Set.Duck = FMath::FInterpTo(Set.Duck, FMath::Clamp(.7*Mind.Stress+.6*Mind.Flinch, 0., 1.), Dt, 9.);
		{
			// Up by the shoulder or down before the thigh, as it comes to each of them each time they are back in; up again before they look out.
			static const bool bPriorDown = FParse::Param(FCommandLine::Get(), TEXT("PriorCarryDown"));
			// (And whoever is pinned holds it down too: for three seconds and more, with rounds going into the wall, they stood with it on end before their eyes.)
			static const bool bPriorPinned = FParse::Param(FCommandLine::Get(), TEXT("PriorPinnedLow"));
			const bool bPinned = !bPriorPinned && Mind.Stress > .55;
			// (With the other hand giving a sign or on a wound it hangs down too. One hand does not hold a rifle on end before their own face.)
			static const bool bPriorSign = FParse::Param(FCommandLine::Get(), TEXT("PriorSignLow"));
			const bool bOneHand = !bPriorSign && (State.Acts.Showing() || (State.Acts.Body.HandWeight > .05 && State.Acts.Body.Hand != SpaceFightBody::EHand::Throw));
			const bool bDown = !bPriorDown && !Spot.bLow && !bBusy && Mind.Phase == EPhase::Hold && Mind.Out < .02 && Mind.Blind < .02 && (bPinned || bOneHand || (Mind.Wait > .35 && Mind.Stress < .6 && (PersonId+Mind.Peeks*3)%5 < 3));
			// (Straight from on target to upright and back it went across the face each time, twelve centimetres off. Coming in it sinks first, and may be
			// taken up by the shoulder once they are in; going out at an end on their left, with the rifle on the far side of the face, it comes up from below.)
			static const bool bPriorFaceBy = FParse::Param(FCommandLine::Get(), TEXT("PriorFaceBy"));
			const bool bBy = !bPriorFaceBy && !bPriorDown && !Spot.bLow && !bBusy && Mind.Blind < .02;
			const bool bLeaves = bBy && Mind.Phase == EPhase::Out, bEnters = bBy && Mind.Phase == EPhase::Hold && Mind.Out >= .02;
			if (bLeaves && Mind.Out > .995) { Set.Down = 1.; } // (on target: nothing of it shows)
			else if (bLeaves && Spot.Side > 0.) {}             // (as they have it: from either it goes straight there)
			else { Set.Down = FMath::FInterpConstantTo(Set.Down, bDown || bLeaves || bEnters ? 1. : 0., Dt, bLeaves ? 5. : bDown || bEnters ? 1.7 : 3.2); }
		}
		Set.Aim = Aim;
		if (bReach && Mind.Blind > 0.)
		{
			// Held out blind it points along the end or away from it, never back across the wall.
			const FVector Shy = (Aim+Spot.Along*FMath::Max(0., .08-(Aim | Spot.Along))).GetSafeNormal();
			Set.Aim = FMath::Lerp(Aim, Shy, FMath::SmoothStep(0., .3, Mind.Blind)).GetSafeNormal();
		}
		// Watching the end they will look round, with a glance about now and then.
		const double Glance = FMath::Sin(Now*.9+PersonId)*FMath::Sin(Now*.37+PersonId*2.);
		Set.Gaze = (bAside ? Rest*.8+Into*(.3+.3*Glance)+Up*.05 : Spot.bLow ? Into*.75+Spot.Along*(.45+.5*Glance)-Up*.05 : Spot.Along*.92+Into*(.42-.35*FMath::Max(0., Glance))-Up*.04).GetSafeNormal();
		// (That was a slow sweep to and fro and nothing else. People under fire look at one thing after another, and away from a round that goes by.)
		static const bool bPriorEyes = FParse::Param(FCommandLine::Get(), TEXT("PriorLooksAbout"));
		if (!bPriorEyes)
		{
			using EEyes = FSpaceCoverMind::EEyes;
			const FVector Head = FloorAt+Up*(Spot.bLow ? 95. : 160.);
			if (Mind.Eyes != EEyes::End && Mind.Flinch > .2) { Mind.EyesFor = 0.; }
			if ((Mind.EyesFor -= Dt) <= 0.)
			{
				const double Which = Chance();
				Mind.Eyes = EEyes::End;
				Mind.EyesFor = 1.6+2.4*Chance();
				if (Which < .38 && Mind.Flinch < .2)
				{
					double Best = 1400.;
					for (AActor* Each : Everyone(GetWorld()))
					{
						const ASpaceNpc* Friend = Cast<ASpaceNpc>(Each);
						if (!Friend || Friend == this || Friend->Side() != Side() || !Friend->IsFighter() || Friend->IsDead()) { continue; }
						const FVector Face = Friend->ChestPoint()+Friend->Up*24.;
						const double Far = FVector::Dist(Face, Head);
						// (No further round than a head turns.)
						if (Far < Best && Far > 90. && (FVector::VectorPlaneProject(Face-Head, Up).GetSafeNormal() | Facing) > .2) { Best = Far; Mind.EyesAt = Face; Mind.Eyes = EEyes::Friend; Mind.EyesFor = .7+.7*Chance(); }
					}
				}
				else if (Which > .86 && Mind.Stress < .5) { Mind.Eyes = EEyes::Weapon; Mind.EyesFor = .5+.5*Chance(); }
			}
			FVector Looks = Set.Gaze;
			if (Mind.Eyes == EEyes::Friend) { Looks = (Mind.EyesAt-Head).GetSafeNormal(UE_SMALL_NUMBER, Looks); }
			else if (Mind.Eyes == EEyes::Weapon) { Looks = (Facing*.75-Up*.62).GetSafeNormal(); }
			if (Mind.Flinch > .25)
			{
				const FVector From = FVector::VectorPlaneProject(Mind.MissFromCm-Head, Up).GetSafeNormal();
				Looks = FMath::Lerp(Looks, (Facing*.8-From*.35-Up*.6).GetSafeNormal(UE_SMALL_NUMBER, Looks), FMath::SmoothStep(.25, .6, Mind.Flinch)).GetSafeNormal(UE_SMALL_NUMBER, Looks);
			}
			if (GFrameCounter-Mind.EyesFrame > 1 || Mind.EyesNow.IsNearlyZero()) { Mind.EyesNow = Looks; }
			Mind.EyesNow = FQuat::Slerp(FQuat::Identity, FQuat::FindBetweenNormals(Mind.EyesNow, Looks), 1.-FMath::Exp(-Dt*(Mind.Flinch > .25 ? 14. : 7.))).RotateVector(Mind.EyesNow).GetSafeNormal(UE_SMALL_NUMBER, Looks);
			Mind.EyesFrame = GFrameCounter;
			Set.Gaze = Mind.EyesNow;
		}
		for (int32 I = 0; I < 2; ++I) { Set.Feet[I] = Mind.Feet.Foot[I]; }
		if (const UStaticMesh* Held = HeldPropMeshComp ? HeldPropMeshComp->GetStaticMesh() : nullptr) { Set.MuzzleCm = Held->GetBoundingBox().Max.X; }
	}
	if (Pose) { Pose->Cover.Weight = static_cast<float>(FMath::SmoothStep(0., 1., Mind.Weight)); Pose->Cover.LiveFrame = GFrameCounter; }

	{ const FSpaceFightCost::FScope Counts(FSpaceFightCost::Shape); ShapeBehindCover(Mind.Weight > .5 || State.Acts.Prone > .3); }

	// --- shooting ---
	Lap(FSpaceFightCost::LapShoot);
	const int32 Rounds = Mag;
	if (State.Acts.Throwing()) { ShotClock = FMath::Max(ShotClock-Dt, .3); BurstLeft = 0; }
	else if (Mind.Phase == EPhase::Dash && State.Acts.Going == FSpaceFightActs::EGoing::Fire && !bBusy && Mind.PhaseFor > .3)
	{
		if (BurstLeft > 0 || SpaceCoverSquad::Ask(this, Target, Mine, Friends, true)) { FireFromCover(Target, Chest, Dt, false); }
		else { ShotClock -= Dt; }
	}
	else if ((bOut && Mind.Out > .9 && !Mind.bTight) || (bBlind && Mind.Blind > .9)) { FireFromCover(Target, Chest, Dt, bBlind); }
	else if (!bOn && Mind.Phase == EPhase::Open && !bBusy && (State.Acts.Prone < .02 || State.Acts.Prone > .97))
	{
		// In the open they still take turns.
		if (BurstLeft > 0 || SpaceCoverSquad::Ask(this, Target, Mine, Friends, bCover)) { FireFromCover(Target, Chest, Dt, false); }
		else { ShotClock -= Dt; }
	}
	else { ShotClock -= Dt; if (!bOn) { BurstLeft = 0; } }
	if (Mag < Rounds && BurstLeft <= 0) { --Mind.Bursts; }
	if (!bOn && Mag < Rounds && BurstLeft <= 0) { SpaceCoverSquad::Done(this); }

	Lap(FSpaceFightCost::LapWear);
	const bool bRunning = Speed > 200.;
	// Away from them, or any distance at all: turned to where they are going, and round again as they get there.
	const bool bFar = Mind.Phase == EPhase::Dash && !Mind.Legs.IsEmpty() && FVector::Dist(Mind.GoalCm, FloorAt) > 190.;
	const bool bAway = bFar && State.Acts.Going != FSpaceFightActs::EGoing::Fire && (Mind.bSpot || (FVector::VectorPlaneProject(Mind.Legs[0]-FloorAt, Up).GetSafeNormal() | Level) < .5);
	State.bBoundingToCover = Mind.Phase == EPhase::Dash && bRunning;
	State.bUseJogSprintDb = State.bBoundingToCover && bAway;
	// (Lying down they do not turn about for every step the other one takes.)
	const bool bLies = State.Acts.Prone > .1 && (Facing | Level) > .94;
	// (Coming up to something tall they turn along it, the way they will stand there. Turned to the enemy, they came in face to the wall with the rifle
	// and the forearm in it, and spun round once they were there.)
	static const bool bPriorCome = FParse::Param(FCommandLine::Get(), TEXT("PriorComeAlong"));
	const bool bComing = !bPriorCome && FightActsOn() && Mind.Phase == EPhase::Dash && Mind.bSpot && !Spot.bLow && Mind.Legs.Num() == 1 && !bFar && State.Acts.Body.Slide < .1;
	const FVector Look = bComing ? (Spot.Along*FMath::Cos(Mind.BackTurn)+Spot.Normal*FMath::Sin(Mind.BackTurn)).GetSafeNormal() : bOn || bLies ? Facing : State.Acts.Body.Slide > .1 ? State.Acts.SlideFaces(Chest-Eye, Up) : bAway ? MoveDir.GetSafeNormal(UE_SMALL_NUMBER, Level) : Chest-Eye;
	// (Told they were unarmed for the sprint, they had the rifle on their back at the first stride and in their hands again at the last.)
	static const bool bPriorDash = FParse::Param(FCommandLine::Get(), TEXT("PriorDashGun"));
	Present(Dt, Speed, MoveDir, Look, !(bPriorDash && State.bBoundingToCover && State.bUseJogSprintDb));
}

/** What stands where the weapon and the arm under it are held, before them and a little to either side, and which way is off it. */
void ASpaceNpc::OffTheWall(const double Dt)
{
	const FSpaceFightCost::FScope Cost(FSpaceFightCost::OffWall);
	FSpaceCoverMind& Mind = GetNpcCombatState(this).Cover;
	Mind.NearIn -= Dt;
	if (!FightActsOn() || Mind.NearIn > 0.) { return; }
	Mind.NearIn = .1;
	Mind.BackOff = FVector::ZeroVector;
	FCollisionQueryParams Query(FName(TEXT("FightNear")), false, this);
	for (AActor* Each : Everyone(GetWorld())) { Query.AddIgnoredActor(Each); }
	FHitResult Hit;
	const FVector From = FloorAt+Up*FMath::Lerp(122., 84., FMath::Clamp(static_cast<double>(Crouch), 0., 1.));
	for (const double Aside : {0., -.45, .45})
	{
		const FVector Way1 = FQuat(Up, Aside).RotateVector(Facing);
		if (!GetWorld()->SweepSingleByChannel(Hit, From, From+Way1*64., FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(10.f), Query)) { continue; }
		Mind.BackOff = FVector::VectorPlaneProject(Hit.bStartPenetrating ? -Way1 : Hit.ImpactNormal, Up).GetSafeNormal(UE_SMALL_NUMBER, -Way1);
		break;
	}
	// And clear of what is beside and behind them, half a metre: nobody stands with an elbow in a block they are not using.
	static const bool bPriorHalf = FParse::Param(FCommandLine::Get(), TEXT("PriorHalfMetre"));
	if (!bPriorHalf && Mind.BackOff.IsZero()) { Mind.BackOff = OffWalls(50.); }
	static const bool bPriorLain = FParse::Param(FCommandLine::Get(), TEXT("PriorPastLain"));
	if (!bPriorLain && Mind.BackOff.IsZero() && !GetNpcCombatState(this).Acts.bFloored) { Mind.BackOff = OffFallen(GetWorld(), FloorAt, Up, 42., this, nullptr); }
	static const bool bPriorOwn = FParse::Param(FCommandLine::Get(), TEXT("PriorOwnPlace"));
	if (!bPriorOwn && Mind.BackOff.IsZero())
	{
		double Least = 78.;
		for (AActor* Each : Everyone(GetWorld()))
		{
			const ASpaceNpc* Other = Cast<ASpaceNpc>(Each);
			if (!Other || Other == this || Other->IsOutOfIt()) { continue; }
			const FVector Off = FVector::VectorPlaneProject(FloorAt-Other->FloorAt, Up);
			if (Off.Size() < Least && FMath::Abs((FloorAt-Other->FloorAt) | Up) < 100.) { Least = Off.Size(); Mind.BackOff = Off.GetSafeNormal(UE_SMALL_NUMBER, Up^Facing); }
		}
	}
}

/** Which way is clear of walls all round, felt for at the hip: for whoever is about to go down where they stand. */
FVector ASpaceNpc::OffWalls(const double Within) const
{
	const FSpaceFightCost::FScope Cost(FSpaceFightCost::OffWall);
	FVector Out = FVector::ZeroVector;
	if (!GetWorld()) { return Out; }
	FCollisionQueryParams Query(FName(TEXT("FightRound")), false, this);
	Query.AddIgnoredActors(Everyone(GetWorld()));
	const FVector From = FloorAt+Up*78.;
	for (int32 I = 0; I < 8; ++I)
	{
		const FVector Way = FQuat(Up, I*UE_TWO_PI/8.).RotateVector(Facing);
		FHitResult Hit;
		if (GetWorld()->SweepSingleByChannel(Hit, From, From+Way*(Within-8.), FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(8.f), Query)) { Out -= Way*(1.-Hit.Distance/Within); }
	}
	return Out.Size() < .06 ? FVector::ZeroVector : Out.GetSafeNormal();
}

/** Standing about with the weapon up when it is over, half a pace back from a wall. (Only a fight kept them off one: looking round afterwards, a
 * forearm was in it for four seconds.) What it returns is how fast they go. */
double ASpaceNpc::PaceBack(const double Dt)
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorAfterBack")) || FParse::Param(FCommandLine::Get(), TEXT("PriorPaceBack"));
	if (bPrior || !bIsMetaHumanBody) { return 0.; }
	FSpaceCoverMind& Mind = GetNpcCombatState(this).Cover;
	OffTheWall(Dt);
	if (Mind.BackOff.IsZero()) { return 0.; }
	if (Advance(Mind.BackOff*100., 75., Dt, true)) { return 75.; }
	Mind.BackOff = FVector::ZeroVector;
	Mind.NearIn = .8;
	return 0.;
}

/** From round or over something: only with the muzzle past the edge of it, and the shot goes from the muzzle. */
void ASpaceNpc::FireFromCover(AActor* Target, const FVector& Chest, const double Dt, const bool bBlind)
{
	const FSpaceFightCost::FScope Counts(FSpaceFightCost::Shots);
	ShotClock -= Dt;
	React -= Dt;
	FNpcCombatRuntimeState& State = GetNpcCombatState(this);
	FSpaceCoverMind& Mind = State.Cover;
	ASpaceGameMode* Game = GetWorld()->GetAuthGameMode<ASpaceGameMode>();
	ASpaceBattle* Guns = Battle ? Battle.Get() : Game ? Game->Fight() : nullptr;
	FVector Muzzle, Along;
	Mind.bMuzzleClear = false;
	if (!Guns || Mag <= 0 || ReloadFor > 0. || HealFor > 0. || !MuzzleLine(Muzzle, Along)) { return; }
	const FVector Gap = Chest-Muzzle, Way = Gap.GetSafeNormal();
	static const bool bPriorLeft = FParse::Param(FCommandLine::Get(), TEXT("PriorBlindLeft"));
	if (!bPriorLeft && bBlind && !Mind.Spot.bLow && ((Muzzle-Mind.Spot.EdgeCm) | Mind.Spot.Along) < 4.) { return; } // (well past the end of it first)
	if (Gap.Size() > GunReach*1.15 || LostFor > 5.) { return; }
	// (No shot unless the barrel really is on them: 4 degrees, and none while the last solve has the weapon turned aside to keep the arms out of the chest.)
	static const bool bPriorTrue = FParse::Param(FCommandLine::Get(), TEXT("PriorTrueBarrel"));
	// (Four degrees are ten centimetres at a pace and a half, but two with the muzzle a foot from their chest: two of them stood with crossed barrels for three seconds.)
	static const bool bPriorBlank = FParse::Param(FCommandLine::Get(), TEXT("PriorPointBlank"));
	const double Near = Gap.Size() < 200. && !bPriorBlank ? Gap.Size()/FMath::Sqrt(Gap.SizeSquared()+13.*13.) : 1.;
	const double Swing = FMath::Min(FMath::Max(Near, .82), bBlind ? .80 : bPriorTrue ? .985 : BurstLeft > 0 ? .9945 : .9976);
	const USpaceAnimInstance* Shown = Body ? Cast<USpaceAnimInstance>(Body->GetAnimInstance()) : nullptr;
	if (!bPriorTrue && !bBlind && Shown && Shown->BarrelOffDeg > (Near < 1. ? 9.f : 3.f)) { return; }
	if (!bBlind && Shown && Shown->HipsThere < .95f) { return; } // (nor on the way up or down: what is seen comes after what is asked for)
	FCollisionQueryParams Query(FName(TEXT("CoverShot")), true, this);
	FHitResult Hit;
	if ((Along | Way) < Swing || GetWorld()->LineTraceSingleByChannel(Hit, Muzzle-Along*12., Muzzle+Way*FMath::Min(260., Gap.Size()), ECC_Visibility, Query))
	{
		static const bool bTrace = FParse::Param(FCommandLine::Get(), TEXT("CoverTrace"));
		if (bTrace && Mind.Phase == FSpaceCoverMind::EPhase::Out && Mind.Out >= 1. && GFrameCounter%12 == PersonId%12)
		{
			UE_LOG(LogTemp, Display, TEXT("[no shot] %s: %.1f degrees off, %.0f cm to them, in the way %s"), *Called, FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(Along | Way, -1., 1.))), Gap.Size(), Hit.GetActor() ? *Hit.GetActor()->GetClass()->GetName() : TEXT("nothing"));
		}
		return;
	}
	Mind.bMuzzleClear = true;
	if (React > 0. || ShotClock > 0.) { return; }
	const bool bPinning = Mind.bCovering || bBlind || !bSeesFoe;
	// (Of 131 gaps within a burst 130 were 0.17 s, and every burst had three to five: a sewing machine.)
	static const bool bPriorRhythm = FParse::Param(FCommandLine::Get(), TEXT("PriorRhythm"));
	if (BurstLeft <= 0)
	{
		BurstLeft = GunBurst+(bPinning && GunBurst > 1 ? 2 : GunBurst > 1 && Chance() < .4 ? 1 : 0);
		if (!bPriorRhythm && GunBurst > 1)
		{
			// One, two, three or a long one, as each of them is minded, and again quickly after a short one.
			const double Roll = Chance()+(bPinning ? .35 : 0.)+.15*(Mind.Stress-.3);
			BurstLeft = Roll < .22 ? 1 : Roll < .52 ? 2 : Roll < .82 ? GunBurst : GunBurst+1+static_cast<int32>(Chance()*3.);
			if (BurstLeft <= 2 && Chance() < .75) { ++Mind.Bursts; } // (two short ones are one)
			Mind.BurstOf = BurstLeft;
		}
		if (Game) { Game->Noise(GetActorLocation(), this, 7000.); }
		SpaceNpcSystemsBridge::NotifyGunfireThreat(GetWorld(), GetActorLocation(), FSpaceNpcLivingDirector::DefaultGunfireAlertRadiusM, 1.f);
	}
	const double Swerve = FMath::Min(Target->GetVelocity().Size()/45000., .02);
	// The first rounds after coming out are the worst of them.
	const double Hasty = .013*FMath::Exp(-1.1*FMath::Max(0., Mind.PhaseFor-.5));
	const double Wide = .009+Hasty+.022/(1.+Skill)+Gap.Size()/420000.+Swerve+(bBlind ? .055 : bPinning ? .016 : 0.)+.012*Mind.Stress+(Mind.Phase == FSpaceCoverMind::EPhase::Dash ? .020 : 0.)+.014*State.Acts.Pain-(State.Acts.Prone > .9 ? .004 : 0.);
	FVector Off = FVector(Chance()-.5, Chance()-.5, Chance()-.5)*2.*Wide;
	// The round goes where the hand sends it, not down the middle of the line that was looked along: past the end of what they stand behind as well.
	// (Beside a long machine every few rounds struck its own near side, three metres on.)
	static const bool bPriorOwnRound = FParse::Param(FCommandLine::Get(), TEXT("PriorOwnRound"));
	for (int32 Try = 0; Try < 3 && !bPriorOwnRound; ++Try)
	{
		if (!GetWorld()->LineTraceSingleByChannel(Hit, Muzzle, Muzzle+(Way+Off).GetSafeNormal()*FMath::Min(900., Gap.Size()*.6), ECC_Visibility, Query) || Cast<APawn>(Hit.GetActor())) { break; }
		Off = Try == 1 ? FVector::ZeroVector : FVector(Chance()-.5, Chance()-.5, Chance()-.5)*Wide;
	}
	Guns->Fire(this, Muzzle+Along*4., (Way+Off).GetSafeNormal()*52000., GunBite, .09);
	++State.RecoilPulseId;
	State.ActiveCombatMontageSlot = FName(TEXT("UpperBody.AdditiveRecoil"));
	--Mag;
	--BurstLeft;
	// (Looks have become shorter than they were: with the old pause there was one burst in each and no second.)
	const bool bQuick = FSpaceCoverMind::ReadyShot() && Mind.Phase == FSpaceCoverMind::EPhase::Out;
	const double Beat = bPriorRhythm || GunBurst <= 1 ? 1. : BurstLeft > 0 ? FMath::Lerp(.62, 1.5, FMath::Square(Chance())) : Mind.BurstOf <= 2 ? .5+.5*Chance() : .85+.7*Chance();
	ShotClock = Beat*(BurstLeft > 0 ? GunEvery*(bBlind ? 1.3 : 1.) : FMath::Lerp(bQuick ? .22 : .35, bQuick ? .55 : .95, Mind.Patience)*(Mind.bCovering ? .5 : 1.)+Chance()*(bQuick ? .2 : .35));
}
