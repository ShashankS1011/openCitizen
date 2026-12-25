// How somebody in a fight goes from one place to another, and what frightened people do. Part of SpaceNpcMind.cpp, before SpaceCoverFight.inl.

/** Once the way is known: at a run, at a walk with the weapon on them, giving ground the same way, or bent low along whatever hides them. */
void ASpaceNpc::ChooseGoing(const AActor* Target, const TArray<FVector>& Legs, const bool bBack, const int32 Friends)
{
	FNpcCombatRuntimeState& State = GetNpcCombatState(this);
	FSpaceFightActs& Mine = State.Acts;
	const FSpaceCoverMind& Mind = State.Cover;
	Mine.Going = FSpaceFightActs::EGoing::Run;
	Mine.GoingFor = 0.;
	Mine.bSliding = Mine.bSlideAsked = false;
	if (!FightActsOn() || !Target || Legs.IsEmpty() || !bIsMetaHumanBody) { return; }
	double Whole = 0., Hidden = 0., Looked = 0.;
	FVector From = FloorAt;
	for (const FVector& Leg : Legs)
	{
		Whole += FVector::Dist(Leg, From);
		for (const double Share : {.3, .65}) { Hidden += Sheltered(FMath::Lerp(From, Leg, Share), Target); Looked += 1.; }
		From = Leg;
	}
	const bool bAble = bSeesFoe && Mag > GunMag/3 && ReloadFor <= 0. && HealFor <= 0.;
	if (Hidden/Looked > .70 && Whole < 650. && (Mind.Stress > .15 || Mine.bDrilled || Chance() < .4)) { Mine.Going = FSpaceFightActs::EGoing::Low; }
	// Whoever gives ground keeps their front to them as long as they can. Nobody walks far like that, nor when it is too hot for it.
	else if (bBack && bAble && Mind.Stress < .9) { Mine.Going = FSpaceFightActs::EGoing::Fire; Mine.GoingMost = 1.6+1.4*Mind.Nerve; }
	else if (!bBack && bAble && Whole > 160. && Whole < 900. && Mind.Stress < .7 && Chance() < (Mine.bWild ? .55 : Friends > 1 ? .22 : .38)) { Mine.Going = FSpaceFightActs::EGoing::Fire; Mine.GoingMost = 6.; }
	if (Mine.Going == FSpaceFightActs::EGoing::Run) { SpaceFightWhy::First(TEXT("fire on the move"), {{!bSeesFoe, TEXT("did not see them"), 0.}, {!bAble, TEXT("weapon not ready"), static_cast<double>(Mag)}, {Mind.Stress >= .7, TEXT("under too much fire (stress, .7 is the most)"), Mind.Stress}, {Whole <= 160. || Whole >= 900., TEXT("the way too short or too long (cm, 160 to 900)"), Whole}}); }
	if (Mine.Going != FSpaceFightActs::EGoing::Low) { SpaceFightWhy::First(TEXT("go bent low"), {{Hidden/Looked <= .70, TEXT("the way not hidden enough (share, .7 is the least)"), Hidden/Looked}, {Whole >= 650., TEXT("the way too long (cm, 650 is the most)"), Whole}}); }
	if (Mine.Going == FSpaceFightActs::EGoing::Fire) { Mine.Seen |= FSpaceFightActs::WalkedFire; }
	if (Mine.Going == FSpaceFightActs::EGoing::Low) { Mine.Seen |= FSpaceFightActs::WentLow; }
}

/** What the takes for turning and setting off have to know about somebody (SpaceFightSteps.h). */
FSpaceFightWho ASpaceNpc::StepsAs() const
{
	const FNpcCombatRuntimeState& State = GetNpcCombatState(this);
	return {Body ? Cast<USpaceAnimInstance>(Body->GetAnimInstance()) : nullptr, Up, FloorAt, GetActorScale3D().Z, State.Cover.Stress, (GunBite > 0. && GunReach < 9000.) || State.bCloseQuartersSidearm};
}

/** Where they face once they are under way: along it, or, on the way to nowhere in particular or with the weapon on them, to whom they fight. */
FVector ASpaceNpc::SetOffFacing(const FVector& Way, const FVector& Level) const
{
	const FNpcCombatRuntimeState& State = GetNpcCombatState(this);
	return State.Acts.Going != FSpaceFightActs::EGoing::Fire && FVector::Dist(State.Cover.GoalCm, FloorAt) > 190. && (State.Cover.bSpot || (Way | Level) < .5) ? Way : Level;
}

/**
 * Whoever has a weapon in hand and goes somewhere sets off, and comes to a stand, by a take (SpaceFightSteps.h): asked each frame before the step is made. Toward:
 * which way, now. Rest: from here to the point they are going to. Left: how far that is by the way there. Most: how fast they want to go. Faces: where they face
 * on the way; bDown: it is to something low, where they go down on a knee; Stands: where they face once there, or nothing where they do not stop by a take. Pace is how fast they are, and is kept up to date.
 */
ASpaceNpc::EStrode ASpaceNpc::Strides(const FVector& Toward, const FVector& Rest, const double Left, const double Most, const FVector& Faces, const FVector& Stands, double& Pace, const double Dt, const bool bDown)
{
	FNpcCombatRuntimeState& State = GetNpcCombatState(this);
	FSpaceFightSteps& Steps = State.Cover.Steps;
	const FSpaceFightActs& Mine = State.Acts;
	const bool bUpright = FSpaceFightSteps::On() && bIsMetaHumanBody && bFighter && GunBite > 0. && bGunShown && !bRemotePosePaused && FightActsOn() && !Berth && !OnFlightDeck() && !ShipAboard() && Sitting <= 0. && (Crouch < .15 || FSpaceFightSteps::Low()) && Mine.Prone < .01 && Mine.Body.ProneUp < .01 && Mine.Body.OverLegs < .01
		&& Mine.ReelFor <= 0. && !Mine.bSliding && !Mine.bFloored && !Mine.Vaulting() && !Mine.Throwing() && FMath::Max(Mine.Leg[0], Mine.Leg[1]) < .3 && FSpaceDailyLife::SeenCm(*this) < 6500.;
	if (!bUpright) { Steps.Drop(); return EStrode::No; }
	const FSpaceFightWho As = StepsAs();
	const double Now = GetWorld()->GetTimeSeconds();
	Steps.Look(As, Dt);
	const bool bFromLow = FSpaceFightSteps::Low() && Steps.IsDown();
	if (!Steps.Stopping() && !Steps.Going() && Pace < 100. && Coast.Goes().Size() < 45. && Most > 165. && Left > (bFromLow || Most < 230. ? 115. : 210.) && (bFromLow || Crouch < .15) && Now >= State.Cover.StepsAgain)
	{
		State.Cover.StepsAgain = Now+.5;
		if (FVector Floor; Coast.Off.SizeSquared() > .01 && FloorUnder(FloorAt+Coast.Off, Floor)) { FloorAt = Floor; } // (from where the body itself is)
		Coast = {}; WalkedFrom = FloorAt;
		if (Steps.SetsOff(Facing, Toward, Faces, Most, As)) { State.Cover.FaceTurn = 0.; }
	}
	// (From further off only a stop that fits really well: there may be a better moment yet.)
	else if (!Steps.Stopping() && (bDown || Crouch < .15) && !Stands.IsNearlyZero() && Left > 40. && Left < 165. && Pace > 120.
		&& Steps.Stops(Facing, Rest, Stands, Pace, As, FMath::GetMappedRangeValueClamped(FVector2D(150., 80.), FVector2D(5., 13.), Left), bDown)) { State.Cover.FaceTurn = 0.; }
	const bool bStops = Steps.Stopping();
	FVector Stride = FVector::ZeroVector;
	if (!Steps.Goes(Facing, Toward, Faces, As, Dt, Stride)) { return EStrode::No; }
	const double Goes = Stride.Size()/FMath::Max(Dt, .001);
	// (Too near to where they are going to run on like that: they brake.)
	if (!bStops && (Goes > FMath::Sqrt(2.*640.*FMath::Max(Left-8., 0.))+(Most < 230. || bDown ? 95. : 65.) || Stride.Size() > Left)) { Steps.Drop(); }
	const FVector Stood = FloorAt;
	Pace = Goes;
	if (Goes < 1.) { return EStrode::Yes; }
	const bool bFree = Advance(Stride, Goes, Dt, true);
	if (!bFree || FVector::Dist(FVector::VectorPlaneProject(FloorAt-Stood, Up), Stride) > .3+.3*Stride.Size()) { Steps.Drop(); } // (something is in the way)
	return bFree ? EStrode::Yes : EStrode::Blocked;
}

/** Each frame on the way: the share of a full run they go at, and how low. */
double ASpaceNpc::GoAlong(const double Left, const double Dt)
{
	FNpcCombatRuntimeState& State = GetNpcCombatState(this);
	FSpaceFightActs& Mine = State.Acts;
	const FSpaceCoverMind& Mind = State.Cover;
	if (!FightActsOn()) { return 1.; }
	Mine.GoingFor += Dt;
	if (Mine.Going == FSpaceFightActs::EGoing::Fire && (Mine.GoingFor > Mine.GoingMost || Mind.Stress > .95 || Mag <= 0) && BurstLeft <= 0) { Mine.Going = FSpaceFightActs::EGoing::Run; }
	const bool bLow = Mine.Going == FSpaceFightActs::EGoing::Low;
	// Going to something low they are down already when they get to it.
	static const bool bPriorSlide = FParse::Param(FCommandLine::Get(), TEXT("PriorSlide"));
	if (!Mine.bSlideAsked && bIsMetaHumanBody && Mind.bSpot && Mind.Spot.bLow && Mind.Legs.Num() == 1 && Left < 235.)
	{
		// At a full run, straight, over ground that is flat: down onto one thigh and in under it. The bold ones do it for less.
		Mine.bSlideAsked = true;
		const FVector To = FVector::VectorPlaneProject(Mind.Spot.StandCm-FloorAt, Up);
		FVector Half;
		Mine.bSliding = !bPriorSlide && Mine.Going == FSpaceFightActs::EGoing::Run && Left > 150. && Mind.Speed > 380. && (Facing | To.GetSafeNormal()) > .92 && FMath::Max(Mine.Leg[0], Mine.Leg[1]) < .15
			&& ReloadFor <= 0. && !Mine.Throwing() && FMath::Abs((Mind.Spot.StandCm-FloorAt) | Up) < 14. && FloorUnder(FloorAt+To*.5, Half) && FMath::Abs((Half-(FloorAt+Mind.Spot.StandCm)*.5) | Up) < 8.
			&& Chance() < .25+.35*Mind.Bold+.55*Mind.Stress;
		if (Mine.bSliding) { Mine.Seen |= FSpaceFightActs::Slid; }
		else { SpaceFightWhy::First(TEXT("slide in"), {{Mine.Going != FSpaceFightActs::EGoing::Run, TEXT("not at a run"), 0.}, {Left <= 150., TEXT("too near already (cm, 150 is the least)"), Left}, {Mind.Speed <= 380., TEXT("not fast enough (cm/s, 380 is the least)"), Mind.Speed}, {(Facing | To.GetSafeNormal()) <= .92, TEXT("not straight at it (.92 is the least)"), Facing | To.GetSafeNormal()}, {FMath::Max(Mine.Leg[0], Mine.Leg[1]) >= .15, TEXT("lame"), 0.}, {FMath::Abs((Mind.Spot.StandCm-FloorAt) | Up) >= 14., TEXT("ground not level"), 0.}}); }
	}
	const bool bDrop = !Mine.bSliding && bIsMetaHumanBody && Mind.bSpot && Mind.Spot.bLow && Left < 120. && Mind.Speed < 260.;
	Crouch = FMath::FInterpConstantTo(Crouch, bLow ? 1. : bDrop ? .8 : 0., Dt, bLow || bDrop ? 3.4 : 4.);
	const double Lame = 1.-.5*FMath::Max(Mine.Leg[0], Mine.Leg[1]);
	return Lame*(bLow ? .36 : Mine.Going == FSpaceFightActs::EGoing::Fire ? .46 : 1.);
}

/** Somebody with no part in it. Each has their own way of being frightened, and it comes before the running. True while it has them. */
bool ASpaceNpc::TickPanic(const double Dt)
{
	if (!FightActsOn() || bFighter || bCrew || Berth || !bIsMetaHumanBody || Sitting > .1) { return false; }
	FSpaceFightActs& Mine = Acts();
	using EFear = FSpaceFightActs::EFear;
	USpaceAnimInstance* Pose = Body ? Cast<USpaceAnimInstance>(Body->GetAnimInstance()) : nullptr;
	const double Now = GetWorld()->GetTimeSeconds();
	if (Now-Mine.FrightAt > 25.)
	{
		Mine.FrightAt = Now;
		const uint32 Own = HashCombineFast(AppearanceSeed, 0x3c1du)%100u;
		const double Far = FVector::Dist(ThreatCm, FloorAt);
		// Close to it more of them cannot move; far from it most simply go.
		Mine.Fear = Own < (Far < 900. ? 38u : 18u) ? EFear::Freeze : Own < (Far < 900. ? 66u : 34u) ? EFear::Cower : EFear::Run;
		Mine.FearFor = Mine.Fear == EFear::Freeze ? .7+1.1*Chance() : Mine.Fear == EFear::Cower ? 2.4+3.*Chance() : .12+.4*Chance();
		Mine.FearAsk = 0.;
		// (Already running for their life, or down in some corner: the fright is behind them. It began anew when a runner got the detailed body, and they stopped dead.)
		static const bool bPriorSecond = FParse::Param(FCommandLine::Get(), TEXT("PriorSecondFright"));
		if (!bPriorSecond && (Coast.Told.Size() > 200. || (bThere && Crouch > .5))) { Mine.Fear = EFear::Run; Mine.FearFor = 0.; }
	}
	// Looked at along a barrel from close by, with nowhere to go: down with their hands up.
	Mine.FearAsk -= Dt;
	if (Mine.FearAsk <= 0.)
	{
		Mine.FearAsk = .3;
		bool bHeld = false;
		for (AActor* Each : Everyone(GetWorld()))
		{
			const FVector Gap = GetActorLocation()-Each->GetActorLocation();
			if (Each == this || Gap.Size() > 480.) { continue; }
			const ASpaceNpc* Npc = Cast<ASpaceNpc>(Each);
			const ASpaceCharacter* Player = Cast<ASpaceCharacter>(Each);
			FVector At, Along;
			bHeld |= Npc ? Npc->IsFighting() && Npc->IsArmed() && Npc->MuzzleLine(At, Along) && (Along | Gap.GetSafeNormal()) > .93 : Player && Player->IsAiming() && Player->IsFocusingOn(this);
		}
		if (bHeld) { Mine.HeldUp = 3.; }
	}
	Mine.HeldUp = FMath::Max(0., Mine.HeldUp-Dt);
	const bool bHands = Mine.HeldUp > 0.;
	if (Pose) { Pose->bYielding = bHands; }
	if (!bHands && Mine.FearFor <= 0.) { return false; }
	Mine.FearFor -= Dt;
	Mine.Seen |= bHands ? FSpaceFightActs::HandsUp : Mine.Fear == EFear::Cower ? FSpaceFightActs::Cowered : 0;
	MoveDir = FVector::ZeroVector;
	Crouch = FMath::FInterpConstantTo(Crouch, !bHands && Mine.Fear == EFear::Cower ? 1. : 0., Dt, 3.4);
	Mine.FrightAt = Now;
	bThere = false;
	Way.Reset(); // (the way out is looked for when they go)
	Present(Dt, 0., FVector::ZeroVector, ThreatCm-FloorAt, false);
	return true;
}

/** Whether the weapon and the arm under it have room to come down on somebody from there, by the shapes of what is really in the way. */
bool ASpaceNpc::PeekIsClean(const SpaceCoverGround::FSpot& Spot, const bool bOver, const FVector& OutCm, const FVector& Chest, const double Room) const
{
	const double High = bOver ? Spot.TopCm+12. : Spot.bLow ? 90. : 141.;
	const FVector Stand = (bOver ? Spot.StandCm : OutCm)+Up*High;
	const FVector Aim = (Chest-Stand).GetSafeNormal(UE_SMALL_NUMBER, Facing), Side = (Up^Aim).GetSafeNormal();
	// (Everybody shoots from the right shoulder: round an end to their left more of them has to come out.)
	const FVector Butt = Stand+Side*13., Muzzle = Butt+Aim*(GunReach < 9000. ? 62. : 84.);
	const FVector Elbow = Stand-Side*15.-Up*24.+Aim*12., Grip = Butt+Aim*40.-Up*5.;
	FCollisionQueryParams Query(FName(TEXT("PeekClean")), false, this);
	Query.AddIgnoredActors(Everyone(GetWorld()));
	FHitResult Hit;
	// (Round the end of a generator there was room for the rifle, and two paces on the hose reels stood in the line: four looks out in fourteen seconds and not a shot.)
	static const bool bPriorLine = FParse::Param(FCommandLine::Get(), TEXT("PriorPeekLine"));
	if (!bPriorLine && Room >= 1. && GetWorld()->LineTraceSingleByChannel(Hit, Muzzle, Muzzle+Aim*FMath::Clamp((Chest-Muzzle) | Aim, 1., 260.), ECC_Visibility, Query)) { return false; }
	return !GetWorld()->SweepSingleByChannel(Hit, Butt+Aim*6., Muzzle, FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(static_cast<float>(6.*Room)), Query)
		&& (bOver || !GetWorld()->SweepSingleByChannel(Hit, Elbow, Grip, FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(static_cast<float>(5.5*Room)), Query));
}

/** Before they show themselves: a pace further out if that is what it takes, over instead of round, or not at all. */
bool ASpaceNpc::FitPeek(const FVector& Chest)
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorCleanPeek"));
	FSpaceCoverMind& Mind = GetNpcCombatState(this).Cover;
	if (bPrior || !bIsMetaHumanBody) { return true; }
	SpaceCoverGround::FSpot& Spot = Mind.Spot;
	const auto Round = [&]()
	{
		if (!Spot.bRound) { return false; }
		for (const double Further : {0., 7., 14., 21., 28.})
		{
			const FVector Out = Spot.OutCm+Spot.Along*Further;
			FVector Floor;
			if (!PeekIsClean(Spot, false, Out, Chest)) { continue; }
			if (Further > 0. && (!FloorUnder(Out, Floor) || FMath::Abs((Floor-Spot.OutCm) | Up) > 8.)) { return false; }
			if (Further > 0.) { Spot.OutCm = Floor; }
			return true;
		}
		return false;
	};
	const auto Over = [&]() { return Spot.bOver && PeekIsClean(Spot, true, Spot.StandCm, Chest); };
	bool bClean = false;
	if (Mind.bOver) { bClean = Over(); if (!bClean && Round()) { Mind.bOver = false; bClean = true; } }
	else { bClean = Round(); if (!bClean && Over()) { Mind.bOver = bClean = true; } }
	static const bool bTrace = FParse::Param(FCommandLine::Get(), TEXT("CoverTrace"));
	if (bTrace) { UE_LOG(LogTemp, Display, TEXT("[fight] %s looks out %s: %s, %.0f cm out"), *Called, Mind.bOver ? TEXT("over") : TEXT("round"), bClean ? TEXT("clean") : TEXT("no room"), (Spot.OutCm-Spot.EdgeCm) | Spot.Along); }
	return bClean;
}
