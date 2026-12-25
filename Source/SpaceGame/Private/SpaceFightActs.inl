// Everything a person does in a fight besides shooting from behind things (SpaceFightActs.h). Part of SpaceNpcMind.cpp, after SpaceCoverFight.inl.
// Each of these is begun by something that has happened and a choice they make about it, by what sort of fighter they are; none is on a clock.

namespace
{
	constexpr double FlooredSec = 1.05, UpAgainSec = 2.5, LoftSec = .36;

	struct FThrown { double At = -1.e9; };
	TMap<int32, FThrown> LastThrown;
	struct FLook { TWeakObjectPtr<const ASpaceNpc> Who; double Until = -1.e9; };
	TMap<int32, FLook> Looks;
}

bool SpaceFightSquad::AskThrow(const int32 Side, const double Now, const double Between)
{
	FThrown& Last = LastThrown.FindOrAdd(Side);
	if (Now >= Last.At && Now-Last.At < Between) { return false; }
	Last.At = Now;
	return true;
}

bool SpaceFightSquad::AskLook(const ASpaceNpc* Who, const int32 Side, const double Now)
{
	FLook& Each = Looks.FindOrAdd(Side);
	// (Whoever had it sixteen seconds ago and has long since turned to something else is not looking at anybody.)
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorAskLook"));
	const auto AtIt = [&]() { using EAfter = FSpaceFightActs::EAfter; const FNpcCombatRuntimeState* Their = FindNpcCombatState(Each.Who.Get()); const EAfter Is = Their ? Their->Acts.After : EAfter::None; return Is == EAfter::Approach || Is == EAfter::Look || Is == EAfter::Kneel; };
	if (Each.Who.IsValid() && Each.Who.Get() != Who && !Each.Who->IsOutOfIt() && Each.Until > Now && Each.Until < Now+60. && (bPrior || AtIt())) { return false; }
	Each = {Who, Now+16.};
	return true;
}

FSpaceFightActs& ASpaceNpc::Acts() const { return GetNpcCombatState(this).Acts; }
static double FightGravity(const ASpaceNpc& Who);

int32 ASpaceNpc::FightSeen() const
{
	const FNpcCombatRuntimeState* State = FindNpcCombatState(this);
	return State ? State->Acts.Seen : 0;
}

/** Whatever is done to somebody or toward something is begun once they are turned to it. */
namespace SpaceFightTurn
{
	inline bool Off() { static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorActFacing")); return bPrior; }
	/** Within 15 degrees of it. (Never begun otherwise: see Vain.) */
	inline bool Faces(const FVector& Facing, const FVector& Way, const FVector& Up, double& Turning, const double Dt)
	{
		const FVector Flat = FVector::VectorPlaneProject(Way, Up);
		if (Off() || Flat.Size() < 5. || (Flat.GetSafeNormal() | Facing) > .966) { Turning = 0.; return true; }
		Turning += Dt;
		return false;
	}
	/** Four seconds of turning and still not there: what they were about to do is let go for now, and written down. */
	inline bool Vain(double& Turning, const TCHAR* What)
	{
		if (Turning < 4.) { return false; }
		UE_LOG(LogTemp, Display, TEXT("[fight] %s: let go, not turned to it within 4 s"), What);
		Turning = 0.;
		return true;
	}
	/** Where the left arm can point: 30 degrees over to the right, 115 to the left. */
	inline bool Points(const FVector& Facing, const FVector& Way, const FVector& Up)
	{
		const double Left = -FMath::RadiansToDegrees(FMath::Atan2((Facing^Way) | Up, Facing | Way));
		return Off() || (Left > -30. && Left < 115.);
	}
}

/** Onto what is built, for somebody who stays where they are. From afar the floor is the bare land, which lies some 14 cm under the paving, and
 * whoever knelt or gave up on the spot they were first put on stayed that deep in it, the knees bent for it. (-PriorStandBuilt) */
void ASpaceNpc::StandOnBuilt(const double Dt)
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorStandBuilt"));
	FSpaceFightActs& Mine = Acts();
	if (bPrior || FSpaceDailyLife::SeenCm(*this) > 30000. || Berth || bAway || Sitting > .1 || IsArrivedAtSmartSlot() || Mine.bFloored || Mine.Over.bOn || Mine.Vault.IsActive() || IsDown()) { Mine.FloorOff = 0.; return; }
	// (Whoever runs is put on the floor by every step they take. This is for those who stand.)
	const bool bStill = FVector::VectorPlaneProject(FloorAt-Mine.FloorWas, Up).Size() < 12.*FMath::Max(Dt, .001);
	Mine.FloorWas = FloorAt;
	if (!bStill) { return; }
	Mine.FloorIn -= Dt;
	if (Mine.FloorIn <= 0.)
	{
		Mine.FloorIn = .4+.2*Chance();
		FVector Floor;
		const double Off = FloorUnder(FloorAt, Floor) ? (Floor-FloorAt) | Up : 0.;
		if (FMath::Abs(Off) > 2.5 && FMath::Abs(Off) < 30.)
		{
			// Out of sight or far off it is done at once. Seen from near, the boots are on the paving already and it is the knees that straighten: no faster than that.
			const bool bSeen = FSpaceDailyLife::SeenCm(*this) < 3000. && Body && Body->WasRecentlyRendered(.3f);
			if (Mine.FloorOff == 0.) { UE_LOG(LogTemp, Display, TEXT("[ground] %s stood %.1f cm from the floor that is built there, %.0f m from the player, %s, frame %llu"), *Name(), Off, NearCm*.01, bSeen ? TEXT("seen") : TEXT("not seen"), GFrameCounter); }
			if (bSeen) { Mine.FloorOff = Off; }
			else { FloorAt += Up*Off; Mine.FloorOff = 0.; }
		}
		else { Mine.FloorOff = 0.; }
	}
	if (Mine.FloorOff != 0.)
	{
		const double Rate = FMath::Clamp(FMath::Abs(Mine.FloorOff)*7., 5., 32.)*Dt, Step = FMath::Clamp(Mine.FloorOff, -Rate, Rate);
		FloorAt += Up*Step;
		Mine.FloorOff -= Step;
		if (FMath::Abs(Mine.FloorOff) < .01) { Mine.FloorOff = 0.; }
	}
}

/** The lowest thing this body gets its head under: the hips on the heel, and the back bent as far as it goes over that. A tall one needs 102 cm. */
double ASpaceNpc::LeastLowCm() const
{
	const USkinnedAsset* Mesh = Body ? Body->GetSkinnedAsset() : nullptr;
	if (!Mesh) { return 95.; }
	const FReferenceSkeleton& Bones = Mesh->GetRefSkeleton();
	const auto High = [&](const TCHAR* Bone)
	{
		FTransform All = FTransform::Identity;
		for (int32 I = Bones.FindBoneIndex(FName(Bone)); I != INDEX_NONE; I = Bones.GetParentIndex(I)) { All = All*Bones.GetRefBonePose()[I]; }
		return All.GetLocation().Z;
	};
	return FMath::Clamp(40.+.67*(High(TEXT("head"))+20.-High(TEXT("pelvis"))), 90., 108.);
}

/** What sort they are: by whose they are, and a little by who they are. */
static void KnowFighter(FNpcCombatRuntimeState& State, const uint32 Seed, const bool bDrilled, const bool bWild)
{
	FSpaceFightActs& Mine = State.Acts;
	if (Mine.bKnown || !State.Cover.bKnown) { return; }
	Mine.bKnown = true;
	Mine.bDrilled = bDrilled;
	Mine.bWild = bWild;
	const uint32 Mix = HashCombineFast(Seed, 0x77a1u);
	Mine.bSidearm = bDrilled || Mix%5 < 3;
	Mine.Charges = bWild ? 1+Mix%2 : bDrilled ? Mix%3 == 0 ? 2 : 1 : 0;
	FSpaceCoverMind& Mind = State.Cover;
	if (bDrilled) { Mind.Nerve = FMath::Min(.95, Mind.Nerve+.10); Mind.Patience = FMath::Lerp(Mind.Patience, 1., .35); }
	if (bWild) { Mind.Bold = FMath::Min(1., Mind.Bold+.18); Mind.Nerve = FMath::Max(.28, Mind.Nerve-.08); Mind.Patience *= .55; }
}

// --- being hit ------------------------------------------------------------------------------------------

/** Health has gone already. Where it struck, which way it was going, and what that does to them. */
void ASpaceNpc::FightStruck(const double Damage, const FVector& AtCm, AActor* By, const bool bBlast)
{
	Acts().UnderFireAt = GetWorld()->GetTimeSeconds();
	if (!FightActsOn() || Berth || !bIsMetaHumanBody || !Body) { return; }
	FSpaceFightActs& Mine = Acts();
	using SpaceFightBody::EPart;
	const FVector From = bBlast || !By ? AtCm : By->GetActorLocation()+Up*ChestCm;
	const FVector Way = (bBlast ? GetActorLocation()-AtCm : AtCm-From).GetSafeNormal(UE_SMALL_NUMBER, -Facing);
	EPart Part = EPart::Chest;
	if (!bBlast && Body->DoesSocketExist(TEXT("spine_04")))
	{
		const auto At = [&](const TCHAR* Name) { return Body->GetSocketLocation(FName(Name)); };
		// The nearest part to the line of the shot as it went on into them, each by its own thickness.
		struct FTry { EPart Part; const TCHAR* A; const TCHAR* B; double Thick; };
		static const FTry Tries[] = {{EPart::Head, TEXT("neck_02"), TEXT("head"), 11.}, {EPart::Chest, TEXT("spine_04"), TEXT("neck_01"), 17.}, {EPart::Belly, TEXT("pelvis"), TEXT("spine_03"), 16.},
			{EPart::ArmL, TEXT("upperarm_l"), TEXT("hand_l"), 6.}, {EPart::ArmR, TEXT("upperarm_r"), TEXT("hand_r"), 6.}, {EPart::LegL, TEXT("thigh_l"), TEXT("foot_l"), 9.}, {EPart::LegR, TEXT("thigh_r"), TEXT("foot_r"), 9.}};
		double Best = 1.e9;
		for (const FTry& Try : Tries)
		{
			FVector OnShot, OnBody;
			FMath::SegmentDistToSegment(AtCm-Way*12., AtCm+Way*34., At(Try.A), At(Try.B), OnShot, OnBody);
			const double Off = FVector::Dist(OnShot, OnBody)-Try.Thick;
			if (Off < Best) { Best = Off; Part = Try.Part; }
		}
	}
	const double Hard = FMath::Clamp(Damage/22., .18, 1.2), Lost = Damage/FMath::Max(MaxHealth, 1.);
	++Mine.Body.Hits;
	Mine.Body.Part = Part;
	Mine.Body.Way = Way;
	Mine.Body.Hard = Hard;
	Mine.Pain = FMath::Min(1., Mine.Pain+Lost*1.2);
	if (Lost > .08) { Mine.Body.Wound = Part; }
	if (Part == EPart::LegL || Part == EPart::LegR) { double& Leg = Mine.Leg[Part == EPart::LegR ? 1 : 0]; Leg = FMath::Min(.95, Leg+Lost*2.6); }
	if (Health <= 0.) { return; }
	Mine.Jar += bBlast ? 1.1+1.2*Hard : Hard*(Part == EPart::Head ? .95 : Part == EPart::ArmL || Part == EPart::ArmR ? .42 : .58);
	const FVector Flat = FVector::VectorPlaneProject(Way, Up).GetSafeNormal(UE_SMALL_NUMBER, -Facing);
	const FSpaceCoverMind& Mind = GetNpcCombatState(this).Cover;
	const bool bHidden = Mind.On() && Mind.Out < .4;
	if (Mine.bFloored || Mine.Vaulting() || Mine.Prone > .4) { return; }
	const bool bLegGone = (Part == EPart::LegL || Part == EPart::LegR) && (GetVelocity().Size() > 200. || Mind.Speed > 250.) && Hard > .4;
	if (Mine.Jar > (bHidden ? 2.6 : 1.75) || (bLegGone && !bHidden)) { KnockDown(From, bBlast ? 240. : 90.); }
	else if (Mine.Jar > .95 && !bHidden)
	{
		// Driven back a step or two, with no thought of shooting.
		Mine.Shove = Flat*FMath::Lerp(120., 230., FMath::Clamp(Mine.Jar-.95, 0., 1.));
		Mine.ReelFor = .55+.25*Chance();
		// (Hard enough, or in a leg: it ends on one knee, and from there they see what to do.)
		static const bool bPriorKnee = FParse::Param(FCommandLine::Get(), TEXT("PriorToKnee"));
		Mine.bToKnee = !bPriorKnee && (Mine.Jar > 1.35 || Part == EPart::LegL || Part == EPart::LegR);
		Mine.Seen |= FSpaceFightActs::Reeled;
	}
}

void ASpaceNpc::TakeBlast(const double Damage, const FVector& FromCm, AActor* By)
{
	bBlastHit = true;
	TakeHit(Damage, FromCm, By);
	bBlastHit = false;
}

void ASpaceNpc::Shake(ASpaceNpc& Who, const FVector& FromCm, const double Hard)
{
	if (!FightActsOn() || Who.IsOutOfIt()) { return; }
	FSpaceCoverMind& Mind = GetNpcCombatState(&Who).Cover;
	Mind.Stress = FMath::Min(1., Mind.Stress+.25+.6*Hard);
	Who.Acts().UnderFireAt = Who.GetWorld()->GetTimeSeconds();
	Mind.Flinch = FMath::Max(Mind.Flinch, .5+.5*Hard);
	Mind.MissFromCm = FromCm;
	FSpaceFightActs& Mine = Who.Acts();
	Mine.RockHard = Hard; Mine.RockAt = Who.GetWorld()->GetTimeSeconds(); Mine.RockCm = FromCm;
}

/** Off their feet, but not done with. */
void ASpaceNpc::KnockDown(const FVector& FromCm, const double SpeedCm)
{
	FSpaceFightActs& Mine = Acts();
	if (Mine.bFloored || bDowned || Berth || !bIsMetaHumanBody || Mine.Prone > .4) { return; } // (nobody lying down is thrown down)
	static const bool bPriorFling = FParse::Param(FCommandLine::Get(), TEXT("PriorFling"));
	// What they were doing goes on without their legs: somebody shot at a run slides on, feet first.
	const FVector Going = bPriorFling ? FVector::ZeroVector : MoveDir*FMath::Min(GetNpcCombatState(this).Cover.Speed, 480.)*(MoveDir.IsNearlyZero() ? 0. : .85);
	const bool bFlung = SpeedCm > 200. && !bPriorFling;
	Mine.Ran = FMath::Max(MoveDir | Facing, 0.)*GetNpcCombatState(this).Cover.Speed;
	Mine.Flung = bFlung ? 26. : 0.;
	LeaveCover();
	LetGoOfMate();
	StandWhereSeen();
	Mine.bFloored = true;
	Mine.bRising = false;
	Mine.FlooredFor = 0.;
	Mine.Jar = Mine.ReelFor = 0.;
	Mine.ThrowFor = -1.;
	Mine.bWantThrow = false;
	if (Mine.InHand && !Mine.bAway) { SpaceFightCharge::PutAway(Mine.InHand); Mine.InHand = 0; }
	Mine.SignFor = -1.;
	Mine.Seen |= FSpaceFightActs::WentDown;
	Mine.Shove = FVector::VectorPlaneProject(FloorAt-FromCm, Up).GetSafeNormal(UE_SMALL_NUMBER, -Facing)*SpeedCm*(bFlung ? 1.6 : 1.)+Going;
	Mine.Onward = bFlung ? FVector::ZeroVector : Going;
	ReloadFor = BurstLeft = 0;
	PickFall(FromCm);
	// (The clip has the way they go already. What they had of their own goes on, and so does a blast.)
	if (PickTaken(FromCm, false) && !bFlung) { Mine.Shove = Mine.Onward*(Mine.Fell.Take->bRuns ? .2 : .7); }
	Mine.Onward = FVector::ZeroVector;
}

/** Is anybody still at it hereabouts, on whom it would be unwise to stand up? */
bool ASpaceNpc::ShotsAbout() const
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorLowRise"));
	if (bPrior || Berth || !GetWorld()) { return false; }
	for (AActor* Each : Everyone(GetWorld()))
	{
		const ASpaceNpc* Other = Cast<ASpaceNpc>(Each);
		if (Other && Other != this && Other->Side() != Side() && Other->IsFighting() && !Other->IsOutOfIt() && FVector::Dist(Other->FloorAt, FloorAt) < 7000.) { return true; }
	}
	const AActor* Mark = Acts().Mark.Get();
	return Mark && Mark->IsA<ASpaceCharacter>() && Mood == EMood::Fight;
}

/**
 * Which of the filmed falls it is: by where the shot came from, where there is room to come down, how high their hips are now, and not the way the last ones
 * went. (Four people were shot in one fight and all four sat down backwards in the same way.) False if there is none that fits: then as before.
 */
bool ASpaceNpc::PickTaken(const FVector& FromCm, const bool bWounded)
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorFilmedFalls"));
	FSpaceFightActs& Mine = Acts();
	Mine.Fell = {};
	const TArray<FSpaceFightFall>* All = FSpaceFightFall::Ready();
	if (bPrior || Berth || !All || !Body || !Body->GetSkeletalMeshAsset() || !Body->DoesSocketExist(TEXT("pelvis"))) { return false; }
	{
		// (As tall as they are, whatever they were doing: measured on their knees they would be short.)
		const FReferenceSkeleton& Rig = Body->GetSkeletalMeshAsset()->GetRefSkeleton();
		FTransform X = FTransform::Identity;
		for (int32 I = Rig.FindBoneIndex(TEXT("pelvis")); I != INDEX_NONE; I = Rig.GetParentIndex(I)) { X = X*Rig.GetRefBonePose()[I]; }
		LaidScale = FMath::Clamp(X.GetLocation().Z*GetActorScale3D().Z/95., .85, 1.15);
		bLaidDown = true;
	}
	const double Size = 100.*LaidScale;
	const FVector Hips = Body->GetSocketLocation(TEXT("pelvis")), Shot = FVector::VectorPlaneProject(FromCm-Hips, Up).GetSafeNormal(UE_SMALL_NUMBER, Facing);
	const FVector HipsOver = Hips-Up*((Hips-FloorAt) | Up);
	const double High = ((Hips-FloorAt) | Up)/Size;
	FCollisionQueryParams Query(FName(TEXT("FightFall")), false, this);
	Query.AddIgnoredActors(Everyone(GetWorld()));
	static const FSpaceFightFall* Lately[5] = {};
	double Most = -1.4;
	FVector Stands = FloorAt, Ahead0 = Facing;
	// (What they had of their own takes them on beyond where the clip ends, and an arm or a knee reaches further than the middle of them: hit at a run, one
	// slid half a metre into a generator that stood beside and got up inside it.)
	static const bool bPriorRoom = FParse::Param(FCommandLine::Get(), TEXT("PriorFallRoom"));
	static const bool bWeight = !FParse::Param(FCommandLine::Get(), TEXT("PriorFallWeight"));
	bool bStopsShort = false;
	for (const FSpaceFightFall& Fall : *All)
	{
		if (Mine.TryTake && &Fall != Mine.TryTake) { continue; }
		if (bWounded && Fall.Lies == FSpaceFightFall::ELies::Belly) { continue; } // (nobody can see to a wound they lie on)
		int32 First = 0;
		const int32 Latest = FMath::FloorToInt32(Fall.Ends*FSpaceFightFall::Rate*.6);
		while (First < Latest && Fall.Rows[First].Pelvis.Z > High+.04) { ++First; }
		const SpaceBerth::FPose& Begins = Fall.Rows[First];
		const SpaceBerth::FPose End = Fall.At(Fall.Ends, 1.);
		for (const double Yaw : {0., .4, -.4, .8, -.8})
		{
			const FVector Ahead = FQuat(Up, Yaw).RotateVector(Facing).GetSafeNormal(), Left = Ahead^Up;
			const auto At = [&](const SpaceBerth::FPoint& P) { return Left*(P.X*Size)+Ahead*(P.Y*Size); };
			const FVector Origin = HipsOver-At(Begins.Pelvis), Slides = bPriorRoom ? FVector::ZeroVector : Mine.Onward*((Fall.bRuns ? .2 : .7)/3.4);
			FVector Rests = Origin+At(End.Pelvis)+Slides, Head = Origin+At(End.Pelvis+End.Up*.68)+Slides, Boots = Origin+At((End.Ankle[0]+End.Ankle[1])*.5)+Slides;
			// (Whoever is running goes on the way they went, wherever it came from; and nobody stumbles for two metres who was standing still.)
			const double Meets = FQuat(Up, Fall.From).RotateVector(Ahead) | Shot;
			double Score = 1.7*(Fall.bRuns ? FMath::Max(Meets, .2) : Meets)-.7*FMath::Abs(Yaw)+.6*Chance();
			Score += Fall.bRuns ? (Mine.Ran > 230. ? .9 : Mine.Flung > 0. && (bWeight || Fall.Lies == FSpaceFightFall::ELies::Back) && Meets > 0. ? .5 : -9.) : 0.;
			Score -= bWeight && Mine.Flung > 0. && FCString::Strncmp(Fall.Name, TEXT("a knee"), 6) == 0 ? 1.1 : 0.; // (a blast puts nobody down on a knee first)
			static const bool bPriorSlips = FParse::Param(FCommandLine::Get(), TEXT("PriorSlips"));
			Score -= !bPriorSlips && Mine.Flung <= 0. && FCString::Strncmp(Fall.Name, TEXT("the feet gone"), 13) == 0 ? 1.8 : 0.; // (filmed on a wet floor: both boots over the head, twelve times in forty-five)
			Score -= FCString::Strncmp(Fall.Name, TEXT("knees give"), 10) == 0 ? .9 : 0.; // (filmed letting themselves down: shot, two of two went to the ground like somebody taking a seat)
			for (int32 K = 0; K < 5; ++K) { if (Lately[K] && &Fall == Lately[K]) { Score -= K == 0 ? 2.6 : K == 1 ? 1.5 : K == 2 ? .9 : .4; } else if (Lately[K] && K < 2 && Fall.Name == Lately[K]->Name) { Score -= K == 0 ? .8 : .3; } }
			Score += Mine.TryTake ? 20. : 0.;
			if (Score <= Most) { continue; }
			for (const FVector& Point : {Rests, Head, Boots})
			{
				FVector Floor;
				Score -= FloorUnder(Point, Floor) && FMath::Abs((Floor-FloorAt) | Up) < 24. ? 0. : 1.5;
			}
			FHitResult Hit;
			const auto Barred = [&](const FVector& A, const FVector& B) { return GetWorld()->SweepSingleByChannel(Hit, A, B, FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(17.f), Query); };
			const auto Shut = [&]() { return Barred(FloorAt+Up*62., Rests+Up*38.) || Barred(Rests+Up*32., Head+Up*32.) || Barred(Rests+Up*32., Boots+Up*32.); };
			bool bShort = false;
			if (Score <= Most) { continue; }
			if (Shut())
			{
				// (Or no further than the clip goes, if that is what there is room for.)
				if (Slides.SizeSquared() < 100. || (Score -= .5) <= Most) { continue; }
				Rests -= Slides; Head -= Slides; Boots -= Slides; bShort = true;
				if (Shut()) { continue; }
			}
			if (!bPriorRoom)
			{
				const SpaceBerth::FPoint Across = SpaceFightRise::FPoint{End.Ahead.Y*End.Up.Z-End.Ahead.Z*End.Up.Y, End.Ahead.Z*End.Up.X-End.Ahead.X*End.Up.Z, End.Ahead.X*End.Up.Y-End.Ahead.Y*End.Up.X};
				const FVector Slid = bShort ? FVector::ZeroVector : Slides;
				for (int32 S = 0; S < 2; ++S)
				{
					const SpaceBerth::FPoint Hand = End.Pelvis+Across*End.Wrist[S].X+End.Ahead*End.Wrist[S].Y+End.Up*End.Wrist[S].Z;
					if (Barred(Rests+Up*32., Origin+Slid+At(Hand)+Up*28.)) { Score -= .9; }
					if (Barred(Rests+Up*32., Origin+Slid+At(End.Knee[S])+Up*32.)) { Score -= 2.; }
				}
				if (Score <= Most) { continue; }
			}
			for (AActor* Each : Everyone(GetWorld()))
			{
				const ASpaceNpc* Lain = Cast<ASpaceNpc>(Each);
				if (!Lain || Lain == this || !Lain->Body || !(Lain->IsOutOfIt() || Lain->Acts().bFloored) || FVector::Dist(Lain->GetActorLocation(), FloorAt) > 460.) { continue; }
				for (const TCHAR* Bone : {TEXT("head"), TEXT("pelvis"), TEXT("foot_l"), TEXT("foot_r")})
				{
					const FVector Theirs = Lain->Body->GetSocketLocation(Bone);
					if (FMath::PointDistToSegment(Theirs-Up*((Theirs-FloorAt) | Up), Head, Boots) < 55.) { Score -= 2.; break; }
				}
			}
			if (Score <= Most) { continue; }
			Most = Score;
			Mine.Fell.Take = &Fall;
			Mine.Fell.At = First/FSpaceFightFall::Rate;
			Stands = Origin;
			Ahead0 = Ahead;
			bStopsShort = bShort;
		}
	}
	if (!Mine.Fell.Take) { return false; }
	if (bStopsShort) { Mine.Onward = FVector::ZeroVector; }
	for (int32 K = 4; K > 0; --K) { Lately[K] = Lately[K-1]; }
	Lately[0] = Mine.Fell.Take;
	Mine.Fell.Pace = FMath::Clamp(Mine.Fell.Take->Ends/1.55, 1., 1.3)*(bWeight && Mine.Flung > 0. ? 1.15 : 1.);
	Mine.Fell.Lies = Mine.Fell.Take->Lies;
	static const bool bLoose = FParse::Param(FCommandLine::Get(), TEXT("FallsLoose"));
	Mine.Fell.bLoose = (bLoose || Mine.bTryLoose) && !Fall && FSpaceDailyLife::SeenCm(*this) < 2500. && USpaceFallComponent::Falling() < 6;
	FVector Floor;
	FloorAt = FloorUnder(Stands, Floor) && FMath::Abs((Floor-Stands) | Up) < 24. ? Floor : Stands;
	WalkedFrom = FloorAt;
	FallFaceM = Ahead0;
	FallTurn = 0.;
	Mine.bFromBelly = Mine.bLowRise = false;
	UE_LOG(LogTemp, Display, TEXT("[falls] %s %s by %s from %.2f s, score %.2f, frame %llu"), *Name(), bWounded ? TEXT("is shot down") : TEXT("goes down"), Mine.Fell.Take->Clip ? *Mine.Fell.Take->Clip->GetName() : Mine.Fell.Take->Name, Mine.Fell.At, Most, GFrameCounter);
	return true;
}

/** The body plays the clip itself; that much of it. */
void ASpaceNpc::LayClip(const double Weight)
{
	const FSpaceFightActs::FFell& Fell = Acts().Fell;
	Acts().Fell.Weight = Weight;
	USpaceAnimInstance* Pose = Body ? Cast<USpaceAnimInstance>(Body->GetAnimInstance()) : nullptr;
	if (!Pose || !Fell.Take || Weight <= .001) { return; }
	Pose->Ride.Clip = Fell.Take->Clip;
	Pose->Ride.ClipAt = static_cast<float>(Fell.At);
	Pose->Ride.ClipWeight = static_cast<float>(Weight);
	Pose->Ride.ClipHips = Fell.Hips;
}

/** On down. False once they lie there. */
bool ASpaceNpc::WearTaken(const double Dt)
{
	FSpaceFightActs::FFell& Fell = Acts().Fell;
	if (Fell.bSettled) { WearGround(Fell.Last, 0., 1.); LieStill(); return false; }
	if (Fell.bLoose && Fall)
	{
		// (Before the clip is moved on: where the body was drawn is told from where the figure stood then.)
		Fall->Step(Dt, Up);
		if (Fall->IsLoose()) { Acts().Shove = FVector::ZeroVector; }
		if (Fall->IsLoose() ? Fall->Lies() : Fell.At >= Fell.Take->Ends) { SettleLoose(); if (Fell.bSettled) { return false; } }
	}
	const bool bThere = Fell.At >= Fell.Take->Ends;
	Fell.At = FMath::Min(Fell.At+Dt*Fell.Pace, Fell.Take->Ends);
	Fell.Last = Fell.Take->At(Fell.At, LaidScale);
	WearGround(Fell.Last, 0., FMath::SmoothStep(.55, .95, Fell.At/FMath::Max(Fell.Take->Ends, .1)));
	Fell.Hips = (Acts().LaidTurn*Fell.Take->HipsAt(Fell.At)).GetNormalized();
	LayClip(1.);
	if (!Fell.bLoose) { return !bThere; }
	if (!Fall)
	{
		// (The start as it was filmed: a quarter of a second for a blow that takes them off their feet, longer for a stumble.)
		Fall = NewObject<USpaceFallComponent>(this);
		Fall->RegisterComponent();
		Fall->BeginFilmed(Body, -(FQuat(Up, Fell.Take->From).RotateVector(Facing)), FMath::Clamp(Acts().Pain, .2, 1.), FightGravity(*this), Fell.Take->bRuns ? .40 : .26);
	}
	return true;
}

/** Their weight has brought them down, on whatever was there. How they lie now is where everything after it begins. */
void ASpaceNpc::SettleLoose()
{
	FSpaceFightActs& Mine = Acts();
	FSpaceFightActs::FFell& Fell = Mine.Fell;
	Fell.bLoose = false;
	if (!Fall || !Body) { return; }
	if (Fall->IsLoose())
	{
		const auto At = [&](const TCHAR* Bone) { return Body->GetSocketLocation(Bone); };
		const FVector Hips = At(TEXT("pelvis"));
		// (On whatever they have come to lie on.)
		FCollisionQueryParams Query(FName(TEXT("FallRest")), false, this);
		Query.AddIgnoredActors(Everyone(GetWorld()));
		FHitResult Hit;
		if (GetWorld()->LineTraceSingleByChannel(Hit, Hips+Up*12., Hips-Up*90., ECC_Visibility, Query)) { FloorAt = Hit.ImpactPoint; } else { FloorAt = Hips-Up*12.; }
		WalkedFrom = FloorAt;
		const FVector Left = Mine.LaidTurn.GetAxisX(), Fore = Mine.LaidTurn.GetAxisY(), High = Mine.LaidTurn.GetAxisZ();
		const auto Pt = [&](const FVector& V, const double Size) { return SpaceBerth::FPoint{(V | Left)*Size, (V | Fore)*Size, (V | High)*Size}; };
		const FVector Crown = (At(TEXT("neck_01"))-Hips).GetSafeNormal();
		const FVector Across = (At(TEXT("thigh_l"))-At(TEXT("thigh_r"))).GetSafeNormal()+(At(TEXT("clavicle_l"))-At(TEXT("clavicle_r"))).GetSafeNormal();
		const FVector Aside = FVector::VectorPlaneProject(Across, Crown).GetSafeNormal(), Ahead = Crown^Aside;
		SpaceBerth::FPose P;
		P.Pelvis = Pt(Hips-FloorAt, .01); P.Up = Pt(Crown, 1.); P.Ahead = Pt(Ahead, 1.);
		static const TCHAR* const Names[4][2] = {{TEXT("calf_l"), TEXT("calf_r")}, {TEXT("foot_l"), TEXT("foot_r")}, {TEXT("lowerarm_l"), TEXT("lowerarm_r")}, {TEXT("hand_l"), TEXT("hand_r")}};
		for (int32 L = 0; L < 2; ++L)
		{
			P.Knee[L] = Pt(At(Names[0][L])-FloorAt, .01); P.Ankle[L] = Pt(At(Names[1][L])-FloorAt, .01);
			const FVector E = At(Names[2][L])-Hips, W = At(Names[3][L])-Hips;
			P.Elbow[L] = {(E | Aside)*.01, (E | Ahead)*.01, (E | Crown)*.01}; P.Wrist[L] = {(W | Aside)*.01, (W | Ahead)*.01, (W | Crown)*.01};
		}
		Fell.Last = P;
		const double Faces = Ahead | Up;
		Fell.Lies = Faces > .5 ? FSpaceFightFall::ELies::Back : Faces < -.45 ? FSpaceFightFall::ELies::Belly : FSpaceFightFall::ELies::Side;
		Fell.bSettled = true;
		Fell.At = Fell.Take->Ends;
		Mine.Shove = FVector::ZeroVector;
		if (USpaceAnimInstance* Pose = Cast<USpaceAnimInstance>(Body->GetAnimInstance()))
		{
			const FTransform World = Body->GetSocketTransform(TEXT("pelvis"));
			Fall->Release(Pose->LooseLocal);
			Pose->LooseHips = World;
			++Pose->LooseSerial;
		}
		else { TArray<FTransform> None; Fall->Release(None); }
		UE_LOG(LogTemp, Display, TEXT("[falls] %s lies by weight: %s, hips %.0f cm up, head %.0f cm up, frame %llu"), *Name(), Fell.Lies == FSpaceFightFall::ELies::Back ? TEXT("on the back") : Fell.Lies == FSpaceFightFall::ELies::Belly ? TEXT("on the belly") : TEXT("on the side"),
			(Hips-FloorAt) | Up, (At(TEXT("head"))-FloorAt) | Up, GFrameCounter);
	}
	else { Fall->Abandon(); }
	Fall->DestroyComponent();
	Fall = nullptr;
	if (Fell.bSettled) { WearGround(Fell.Last, 0., 1.); }
}

/** They lie as they lie. What they do next begins from a place and a way round of its own (Take; without one, on the back with the head behind them, hips half
 * a metre from the middle): the same body, told from there. */
void ASpaceNpc::FrameLaid(const SpaceFightRise::FTake* Take)
{
	FSpaceFightActs& Mine = Acts();
	const SpaceBerth::FPose Was = Mine.Fell.Last;
	const SpaceBerth::FPose To = Take ? SpaceFightRise::Row(*Take, 0., LaidScale) : SpaceBerth::FPose{};
	const double CrownX = Take ? To.Up.X : 0., CrownY = Take ? To.Up.Y : -1., Px = Take ? To.Pelvis.X : 0., Py = Take ? To.Pelvis.Y : -.43*LaidScale;
	const FVector Left = Mine.LaidTurn.GetAxisX(), Fore = Mine.LaidTurn.GetAxisY(), High = Mine.LaidTurn.GetAxisZ();
	const FVector Level = FVector::VectorPlaneProject(Fore, Up).GetSafeNormal(UE_SMALL_NUMBER, Facing), LevelLeft = Level^Up;
	const FVector Crown = FVector::VectorPlaneProject(Left*Was.Up.X+Fore*Was.Up.Y+High*Was.Up.Z, Up).GetSafeNormal(UE_SMALL_NUMBER, -Level);
	// (How far round the new way ahead is, so that the head comes to point where that begins with it: angles from ahead toward the left.)
	const double Turn = FMath::Atan2(Crown | LevelLeft, Crown | Level)-FMath::Atan2(CrownX, CrownY);
	const FVector Ahead = (Level*FMath::Cos(Turn)+LevelLeft*FMath::Sin(Turn)).GetSafeNormal(), Side = Ahead^Up;
	const FVector Hips = FloorAt+(Left*Was.Pelvis.X+Fore*Was.Pelvis.Y)*100.;
	FVector Middle = Hips-Up*((Hips-FloorAt) | Up)-(Ahead*Py+Side*Px)*100., Floor;
	if (FloorUnder(Middle, Floor) && FMath::Abs((Floor-Middle) | Up) < 24.) { Middle = Floor; }
	const SpaceBerth::FPose Round = SpaceFightRise::Reframed(Was, Turn, {});
	Mine.Fell.Last = SpaceFightRise::Reframed(Was, Turn, {Px-Round.Pelvis.X, Py-Round.Pelvis.Y, ((FloorAt-Middle) | Up)*.01});
	FloorAt = WalkedFrom = Middle;
	FallFaceM = Ahead;
	FallTurn = 0.;
	// (Asked twice before they are shown again, the second time went by the way round of before the first: off the belly they were turned end for end in one frame.)
	static const bool bPriorRound = FParse::Param(FCommandLine::Get(), TEXT("PriorLaidRound"));
	if (!bPriorRound) { Mine.LaidTurn = FRotationMatrix::MakeFromYZ(FVector::VectorPlaneProject(Ahead, High).GetSafeNormal(UE_SMALL_NUMBER, Fore), High).ToQuat(); }
}

/** Lying, and wanting to be up. Under fire no further than a crouch: off the belly, off the side, or from the back over the side onto hands and knees, as those
 * were filmed; straight up from the back where there is no room for it. */
void ASpaceNpc::BeginRise()
{
	using SpaceFightRise::ELow;
	FSpaceFightActs& Mine = Acts();
	Mine.bRising = true;
	Mine.FlooredFor = 0.;
	Mine.Shove = FVector::ZeroVector;
	Mine.bLowRise = ShotsAbout();
	Mine.bFromBelly = Mine.Fell.Take && Mine.Fell.Lies == FSpaceFightFall::ELies::Belly;
	if (Mine.Fell.Take)
	{
		const uint32 Taste = static_cast<uint32>(FMath::Clamp(Chance(), 0., .999)*4.);
		const auto By = [&](const SpaceFightRise::FTake& Take, const double Quick, const bool bAnyway = false) { FrameLaid(&Take); return RiseBy(Take, Quick, bAnyway); };
		FrameLaid();
		const double Rolled = SpaceFightRise::Rolled(Mine.Fell.Last);
		if (Mine.bFromBelly)
		{
			if (!By(SpaceFightRise::Low(ELow::Belly, Taste, false), 1.35)) { By(SpaceFightRise::Low(ELow::Belly, Taste^1, false), 1.35, true); }
			return;
		}
		if (Mine.Fell.Lies == FSpaceFightFall::ELies::Side)
		{
			if (Mine.bLowRise && By(SpaceFightRise::Low(ELow::Side, 0, Rolled < 0.), 1.6)) { return; }
			SpaceFightLie::FHow How;
			How.Kind = SpaceFightLie::Curled;
			How.bOther = Rolled < 0.;
			const SpaceFightRise::FTake Take = SpaceFightRise::Pick(How, 0);
			if (By(Mine.bLowRise ? SpaceFightRise::Cut(Take) : Take, 1.6)) { return; }
		}
		// (Over the left by choice: the right hand has the weapon.)
		else if (Mine.bLowRise && Chance() < .65 && (By(SpaceFightRise::Low(ELow::Over, 0, false), 1.85) || By(SpaceFightRise::Low(ELow::Over, 0, true), 1.85))) { return; }
		FrameLaid();
	}
	if (!PickRise(true) && Mine.bLowRise) { Mine.bLowRise = false; }
}

/** Up on a knee and no higher, with the weapon before them: from there on it is the rest of the fight's business, which is to be somewhere else. */
void ASpaceNpc::KneelRisen()
{
	FSpaceFightActs& Mine = Acts();
	FSpaceCoverMind& Mind = GetNpcCombatState(this).Cover;
	Mine.bLowRise = Mine.bFromBelly = false;
	Mind.To(FSpaceCoverMind::EPhase::Open);
	Mind.PhaseFor = .6;
	Mind.Weight = 1.;
	Mind.Out = .35;
	Mind.bKnee = Mind.bDownNow = true;
	Mind.PlanIn = 0.;
	Mind.Feet.Clear();
	Mind.WorkedAt = Mine.RisenAt = GetWorld()->GetTimeSeconds();
	// (On a knee on this ground, facing this way. Whoever set off for somewhere in that same moment was never told it, and was held for half a second as they
	// had last knelt behind a wall somewhere else: turned about by up to 159 degrees in one frame, hips and boots under the ground.)
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorRisenWall"));
	USpaceAnimInstance* Pose = Body ? Cast<USpaceAnimInstance>(Body->GetAnimInstance()) : nullptr;
	if (bPrior || !Pose) { return; }
	const FVector Level = FVector::VectorPlaneProject(Facing, Up).GetSafeNormal(UE_SMALL_NUMBER, GetActorForwardVector()), Right = (Up^Level).GetSafeNormal();
	SpaceCoverBody::FPose& Set = Pose->Cover;
	Set.bWall = false; Set.bLow = Set.bOver = true; Set.Side = 1.;
	Set.WallCm = FloorAt+Level*300.; Set.Normal = -Level; Set.Along = Right; Set.EdgeCm = Set.WallCm+Right*400.; Set.Up = Up; Set.TopCm = 89.;
	Set.Out = Mind.Out; Set.Blind = Set.Duck = Set.Down = 0.;
	Set.Aim = Level; Set.Gaze = (Level-Up*.2).GetSafeNormal();
	const SpaceCoverBody::FStance Kneels = SpaceCoverBody::Stance(true, true, 1., 52., (PersonId/3)%2);
	static const FName Names[2][2] = {{FName(TEXT("foot_l")), FName(TEXT("ball_l"))}, {FName(TEXT("foot_r")), FName(TEXT("ball_r"))}};
	for (int32 I = 0; I < 2; ++I)
	{
		Set.Feet[I] = {FloorAt+Level*Kneels[I].Ahead+Right*Kneels[I].Right, FQuat(Up, Kneels[I].Toes).RotateVector(Level), Kneels[I].Heel, 0.};
		if (!Body->DoesSocketExist(Names[I][0])) { continue; }
		// (Where they have them as they come up, if a leg reaches there; from there they step.)
		const FVector Ankle = Body->GetSocketLocation(Names[I][0]), At = Ankle-Up*((Ankle-FloorAt) | Up), Toe = FVector::VectorPlaneProject(Body->GetSocketLocation(Names[I][1])-Ankle, Up).GetSafeNormal(UE_SMALL_NUMBER, Level);
		if (FVector::Dist(At, FloorAt) < 60.) { Set.Feet[I].AtCm = At; if ((Toe | Level) > .2) { Set.Feet[I].Toe = Toe; } }
	}
	Mind.Feet.Set(Set.Feet[0], Set.Feet[1]);
	Set.Weight = 1.f; Set.LiveFrame = GFrameCounter; // (from this frame on: for one they were in neither)
}

/** The lie of the ground there, for somebody who is on it full length. */
FVector ASpaceNpc::GroundTilt(const FVector& AheadWay) const
{
	FVector Back, Front, One, Two;
	const FVector Side = Up^AheadWay;
	if (!FloorUnder(FloorAt-AheadWay*85., Back) || !FloorUnder(FloorAt+AheadWay*30., Front) || !FloorUnder(FloorAt+Side*28., One) || !FloorUnder(FloorAt-Side*28., Two)) { return Up; }
	const FVector Tilt = ((Front-Back)^(One-Two)).GetSafeNormal(UE_SMALL_NUMBER, Up);
	const FVector Way = (Tilt | Up) < 0. ? -Tilt : Tilt;
	return (Way | Up) > .82 ? Way : Up; // (over an edge or against a step: as if it were level)
}

/** Worn whole: thrown down, lying, getting up, or hauled. */
bool ASpaceNpc::WearGround(const SpaceBerth::FPose& Way, const double Turned, const double Flat)
{
	USpaceAnimInstance* Pose = Body ? Cast<USpaceAnimInstance>(Body->GetAnimInstance()) : nullptr;
	if (!Pose || !bIsMetaHumanBody) { return false; }
	const FVector Ahead = FQuat(Up, FallTurn*Turned).RotateVector(FVector::VectorPlaneProject(FallFaceM, Up).GetSafeNormal(UE_SMALL_NUMBER, Facing));
	const FVector Tilt = FMath::Lerp(Up, GroundTilt(Ahead), FMath::Clamp(Flat, 0., 1.)).GetSafeNormal();
	const FVector Along = FVector::VectorPlaneProject(Ahead, Tilt).GetSafeNormal();
	Pose->bIsDead = false;
	// (What they leaned on is behind them. Left standing, it had them back in its pose for a third of a second as they got up.)
	FSpaceCoverMind& Mind = GetNpcCombatState(this).Cover;
	Mind.Weight = Mind.Out = Mind.Blind = 0.;
	Mind.Feet.Clear();
	Pose->Cover.Weight = 0.f;
	Pose->Fight.bOn = false;
	WearLaidPose(*Pose, Way, FloorAt, Along^Tilt, Along, Tilt);
	Acts().LaidTurn = FRotationMatrix::MakeFromYZ(Along, Tilt).ToQuat();
	Pose->Ride.bThrown = true;
	Pose->Ride.FloorCm = FloorAt;
	Pose->Ride.FloorUp = Tilt;
	Facing = Ahead;
	// (Hauled a pace while they lay there, they got up and sprang back to where they had stood when they were hit: the easing of small leaps still remembered that place.)
	static const bool bPriorLaidPlace = FParse::Param(FCommandLine::Get(), TEXT("PriorLaidPlace"));
	if (!bPriorLaidPlace) { WalkedFrom = FloorAt; Coast = {}; FNpcCombatRuntimeState& Stood = GetNpcCombatState(this); Stood.StoodAt = FloorAt; Stood.StepOffCm = 0.; }
	ShapeBehindCover(true); // (a shot goes over somebody who is lying down)
	return true;
}

void ASpaceNpc::LieStill()
{
	if (USpaceAnimInstance* Pose = Body ? Cast<USpaceAnimInstance>(Body->GetAnimInstance()) : nullptr) { Pose->Ride.bStill = Pose->Ride.bThrown; }
}

void ASpaceNpc::MeasureLaid()
{
	if (bLaidDown || !Body) { return; }
	bLaidDown = true;
	LaidScale = FMath::Clamp(Body->GetSocketTransform(TEXT("pelvis"), RTS_Component).GetLocation().Z*GetActorScale3D().Z/95., .9, 1.12);
}

/** How they will get up, and where that brings them: a pace from where they lie. False if there is no room for any of it. */
bool ASpaceNpc::PickRise(const bool bArmed)
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorFilmedRise"));
	FSpaceFightActs& Mine = Acts();
	Mine.bFilmed = false;
	if (bPrior || Berth || !GetWorld()) { return false; }
	const SpaceFightLie::FHow How = Mine.bWounded ? Mine.Lies : SpaceFightLie::FHow{};
	const bool bLow = Mine.bLowRise;
	const uint32 Taste = static_cast<uint32>(FMath::Clamp(Chance(), 0., .999)*4.);
	for (uint32 I = 0; I < 4; ++I)
	{
		SpaceFightRise::FTake Take = SpaceFightRise::Pick(How, Taste^I);
		if (bLow) { Take = SpaceFightRise::Cut(Take); }
		if (bArmed && How.Kind != SpaceFightLie::Curled && !SpaceFightRise::bPushesLeft(Take)) { Take.bOther = !Take.bOther; }
		// (Filmed taking their time. With shots going by, it is done half as fast again.)
		if (RiseBy(Take, bLow ? 1.75 : bArmed ? 1.5 : 1.3)) { return true; }
	}
	return false;
}

/** Up like this, if there is room to stand where it ends (or Anyway). */
static FVector OffFallen(UWorld* World, const FVector& At, const FVector& Up, double Within, const ASpaceNpc* Who) { return OffFallen(World, At, Up, Within, Who, nullptr); }
bool ASpaceNpc::RiseBy(const SpaceFightRise::FTake& Take, const double Quick, const bool bAnyway)
{
	FSpaceFightActs& Mine = Acts();
	const FVector Ahead = FQuat(Up, FallTurn).RotateVector(FVector::VectorPlaneProject(FallFaceM, Up).GetSafeNormal(UE_SMALL_NUMBER, Facing)), Side = Ahead^Up;
	const SpaceBerth::FPoint Off = SpaceFightRise::Ends(Take, LaidScale), From = SpaceFightRise::Row(Take, 0., LaidScale).Pelvis;
	const FVector Lain = FloorAt+(Side*From.X+Ahead*From.Y)*100.;
	FCollisionQueryParams Query(FName(TEXT("FightRise")), false, this);
	Query.AddIgnoredActors(Everyone(GetWorld()));
	FVector To = FloorAt+(Side*Off.X+Ahead*Off.Y)*100., Floor;
	const bool bGround = FloorUnder(To, Floor) && FMath::Abs((Floor-FloorAt) | Up) < 18.;
	if (bGround) { To = Floor; }
	if (!bAnyway)
	{
		FHitResult Hit;
		if (!bGround || GetWorld()->SweepSingleByChannel(Hit, Lain+Up*75., To+Up*75., FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(26.f), Query)) { return false; }
		for (AActor* Each : Everyone(GetWorld()))
		{
			const ASpaceNpc* Other = Cast<ASpaceNpc>(Each);
			if (Other && Other != this && FVector::Dist(Other->FloorAt, To) < 52.) { return false; }
		}
		// (Somebody helped up beside a dead one came up on top of them, knelt on their back and shot from there.)
		static const bool bPriorLain = FParse::Param(FCommandLine::Get(), TEXT("PriorPastLain"));
		if (!bPriorLain && !OffFallen(GetWorld(), To, Up, 46., this).IsZero()) { return false; }
	}
	Mine.bFilmed = true;
	Mine.Filmed = Take;
	Mine.FilmedTo = To;
	Mine.FilmedSecs = Take.Secs()/.84/Quick;
	Mine.ArmWay.Reset();
	return true;
}

void ASpaceNpc::WearRise(const SpaceBerth::FPose& Lies, const double T, const bool bArmed)
{
	FSpaceFightActs& Mine = Acts();
	const SpaceBerth::FPose Stands = Mine.bLowRise || Mine.bFromBelly ? SpaceFightRise::Crouched(Mine.Filmed, LaidScale) : SpaceDowned::Rise(1., LaidScale);
	SpaceBerth::FPose Way = SpaceFightRise::Sample(Mine.Filmed, Lies, Stands, T, LaidScale);
	if (bArmed)
	{
		// (That came from another way of getting up than the one their legs are in: the forearm turned by 90 to 156 degrees in the frame in which they began, and
		// went up to 12 cm through a thigh for as long as 1.4 s, in every filmed way there is. Now it is the filmed arm, taken clear of their own legs.)
		static const bool bPriorArm = FParse::Param(FCommandLine::Get(), TEXT("PriorRiseArm"));
		if (bPriorArm)
		{
			const SpaceBerth::FPose Holds = SpaceFightDown::Up(T, LaidScale); // (the weapon held clear of the ground)
			Way.Elbow[1] = Holds.Elbow[1];
			Way.Wrist[1] = Holds.Wrist[1];
		}
		else
		{
			if (!Mine.ArmWay) { Mine.ArmWay = MakeShared<SpaceFightRise::FArmWay>(); Mine.ArmWay->Plan(Mine.Filmed, Lies, Stands, Mine.FilmedSecs, LaidScale); }
			Mine.ArmWay->At(T, Way);
		}
	}
	const FVector Lay = FloorAt;
	FloorAt += Up*(((Mine.FilmedTo-Lay) | Up)*FMath::SmoothStep(.45, .8, T));
	WearGround(Way, 1., 1.-FMath::SmoothStep(.3, .74, T));
	if (Mine.Fell.Take && Mine.Fell.Weight > .001) { LayClip(FMath::Min(Mine.Fell.Weight, 1.-FMath::SmoothStep(0., .14, T))); }
	FloorAt = Lay;
}

/** Up: from now on their place is where their feet are. */
void ASpaceNpc::StandRisen()
{
	FSpaceFightActs& Mine = Acts();
	if (!Mine.bFilmed) { return; }
	Mine.bFilmed = false;
	FloorAt = WalkedFrom = Mine.FilmedTo;
	PutBy = TEXT("getting up");
	Coast = {};
	FNpcCombatRuntimeState& Stood = GetNpcCombatState(this);
	Stood.StoodAt = FloorAt;
	Stood.StepOffCm = 0.;
}

/** Down and up again. True while it has the whole of them. */
bool ASpaceNpc::TickFloored(const double Dt)
{
	FSpaceFightActs& Mine = Acts();
	if (!Mine.bFloored) { return false; }
	MeasureLaid();
	Mine.FlooredFor += Dt;
	if (Mine.Shove.Size() > 8.)
	{
		// They slide on a little with what threw them, as far as there is room.
		Advance(Mine.Shove, Mine.Shove.Size(), Dt);
		// (Nothing to hold them back until they are down.)
		Mine.Shove *= FMath::Exp(-(Mine.Flung > 0. && Mine.FlooredFor < LoftSec ? .4 : 3.4)*Dt);
	}
	MoveDir = FVector::ZeroVector;
	bKeepLaidGun = true;
	// (Posed every fourth frame, as people far off are, they were shown a metre and more under the ground when the body came back up to where it stands.)
	PoseEveryFrame(true);
	if (!Mine.bRising && Mine.Fell.Take)
	{
		const double Air = FMath::Clamp(Mine.FlooredFor/LoftSec, 0., 1.);
		const FVector Stood = FloorAt;
		FloorAt += Up*(Mine.Flung*4.*Air*(1.-Air));
		const bool bLay = Mine.Fell.bSettled, bFalls = WearTaken(Dt);
		// (Where their weight has left them is their place from now on. Put back to where the clip stood, they slid a metre along the ground after they had come to rest.)
		static const bool bPriorRest = FParse::Param(FCommandLine::Get(), TEXT("PriorLooseRest"));
		if (bPriorRest || bLay || !Mine.Fell.bSettled) { FloorAt = Stood; }
		if (bFalls) { Mine.Fell.LiesFor = 0.; }
		else
		{
			Mine.Fell.LiesFor += Dt;
			SpaceFightCharge::FNear Near;
			const bool bWait = SpaceFightCharge::Nearest(*GetWorld(), FloorAt+Up*30., 700., Near) && Near.Left > 0.;
			if (Mine.Fell.LiesFor > .2+.9*Mine.Pain && !bWait) { BeginRise(); }
		}
	}
	else if (!Mine.bRising)
	{
		const double T = FMath::Clamp(Mine.FlooredFor/(Mine.Flung > 0. ? FlooredSec*.76 : FlooredSec), 0., 1.), Air = FMath::Clamp(Mine.FlooredFor/LoftSec, 0., 1.);
		const FVector Stood = FloorAt;
		FloorAt += Up*(Mine.Flung*4.*Air*(1.-Air));
		WearGround(SpaceFightDown::Thrown(T, LaidScale, 0.), FMath::SmoothStep(0., .5, T), FMath::SmoothStep(.3, .8, T));
		FloorAt = Stood;
		// Dazed for a moment, the longer the worse it was; not up into a charge that is still there.
		SpaceFightCharge::FNear Near;
		const bool bWait = SpaceFightCharge::Nearest(*GetWorld(), FloorAt+Up*30., 700., Near) && Near.Left > 0.;
		if (Mine.FlooredFor > FlooredSec+.35+1.1*Mine.Pain && !bWait) { BeginRise(); }
	}
	else
	{
		const double T = FMath::Clamp(Mine.FlooredFor/(Mine.bFilmed ? Mine.FilmedSecs : UpAgainSec), 0., 1.);
		if (Mine.bFilmed) { WearRise(Mine.Fell.Take ? Mine.Fell.Last : SpaceFightDown::Thrown(1., LaidScale, 0.), T, true); }
		else
		{
			const SpaceBerth::FPose Goes = SpaceFightDown::Up(T, LaidScale);
			WearGround(Mine.Fell.Take ? SpaceFightDown::Between(Mine.Fell.Last, Goes, FMath::SmoothStep(0., .2, T)) : Goes, 1., 1.-FMath::SmoothStep(.35, .9, T));
			if (Mine.Fell.Take && Mine.Fell.Weight > .001) { LayClip(FMath::Min(Mine.Fell.Weight, 1.-FMath::SmoothStep(0., .18, T))); }
		}
		// (Let go of now, before the knee they come up onto is worn, they were in neither for one frame, and both knees leapt sixty degrees: so in one go with that.)
		static const bool bPriorOnto = FParse::Param(FCommandLine::Get(), TEXT("PriorOntoKnee"));
		const bool bOnto = !bPriorOnto && Mood == EMood::Fight && Mine.bFilmed && (Mine.bLowRise || Mine.bFromBelly);
		if (T >= 1. && bOnto && !Mine.bUpNext) { Mine.bUpNext = true; }
		else if (T >= 1.)
		{
			Mine.bUpNext = false;
			Mine.bFloored = Mine.bRising = false;
			Mine.Seen |= FSpaceFightActs::GotUp;
			const bool bLow = Mine.bFilmed && (Mine.bLowRise || Mine.bFromBelly);
			StandRisen();
			Mine.Fell = {};
			bLaidDown = false;
			ShapeBehindCover(false);
			if (USpaceAnimInstance* Pose = Cast<USpaceAnimInstance>(Body->GetAnimInstance())) { Pose->Ride.bOn = false; }
			SetActorLocationAndRotation(FloorAt+Up*(90.*FMath::Max(GetActorScale3D().Z, .5)), FRotationMatrix::MakeFromZX(Up, Facing).ToQuat());
			GetNpcCombatState(this).Cover.PlanIn = 0.;
			if (bLow) { KneelRisen(); }
			Mine.bLowRise = Mine.bFromBelly = false;
			if (bOnto) { bKeepLaidGun = false; return false; }
		}
	}
	bKeepLaidGun = false;
	return true;
}

/** Which way somebody shot down comes to lie: against what is behind them if there is something, on the side if it came from the side, up on an elbow
 * with a leg gone, flung out flat if they were running; and not the way the last two did. */
void ASpaceNpc::PickLie()
{
	FSpaceFightActs& Mine = Acts();
	Mine.bLies = true;
	Mine.Lies = {};
	static const bool bPriorSlump = FParse::Param(FCommandLine::Get(), TEXT("PriorSlump"));
	SpaceFightLie::Sits() = !bPriorSlump;
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorLies"));
	if (bPrior || Berth || !GetWorld()) { return; }
	using namespace SpaceFightLie;
	const FVector Was = FVector::VectorPlaneProject(FallFaceM, Up).GetSafeNormal(UE_SMALL_NUMBER, Facing);
	const FVector Falls = FQuat(Up, FallTurn).RotateVector(Was); // (they fall away from this)
	FCollisionQueryParams Query(FName(TEXT("FightLie")), false, this);
	Query.AddIgnoredActors(Everyone(GetWorld()));
	double Best = 1.e9;
	FVector Out = FVector::ZeroVector;
	for (int32 I = 0; I < 12; ++I)
	{
		const FVector Way = FQuat(Up, I*UE_TWO_PI/12.).RotateVector(-Falls);
		FHitResult Low, High;
		if (!GetWorld()->LineTraceSingleByChannel(Low, FloorAt+Up*24., FloorAt+Up*24.+Way*118., ECC_Visibility, Query) || !GetWorld()->LineTraceSingleByChannel(High, FloorAt+Up*62., FloorAt+Up*62.+Way*118., ECC_Visibility, Query)) { continue; }
		const FVector N = FVector::VectorPlaneProject(High.ImpactNormal, Up).GetSafeNormal();
		if (Low.Distance < 42. || High.Distance < 42. || FMath::Abs(Low.Distance-High.Distance) > 9. || (High.ImpactNormal | Up) > .2 || (N | -Way) < .93) { continue; }
		// (And room before it for the legs, on level ground.)
		FHitResult Met;
		FVector Floor;
		if (GetWorld()->SweepSingleByChannel(Met, FloorAt+Up*30., FloorAt+Up*30.+N*70., FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(16.f), Query) || !FloorUnder(FloorAt+N*50., Floor) || FMath::Abs((Floor-FloorAt) | Up) > 9.) { continue; }
		const double Score = High.Distance+50.*(1.-(Way | -Falls));
		if (Score < Best) { Best = Score; Out = N; Mine.Lies.Wall = .01*(FVector::DotProduct(FloorAt+Up*62.-High.ImpactPoint, N)); }
	}
	static int32 Last[2] = {-1, -1};
	const double Aside = (Up^Was) | Falls; // (which side of them it came from)
	const bool bLame = FMath::Max(Mine.Leg[0], Mine.Leg[1]) > .35, bFast = GetNpcCombatState(this).Cover.Speed > 220. || MoveDir.SizeSquared() > .5;
	double Most = -1.;
	for (int32 K = Back; K < Kinds; ++K)
	{
		if (K == Slumped && Out.IsZero()) { continue; }
		double Score = .55*Chance()+(K == Slumped ? .9 : K == Curled ? .7*FMath::Abs(Aside) : K == Elbow ? (bLame ? .6 : .1) : K == Flung ? (bFast ? .5 : .15) : 0.);
		if (K == Last[0]) { Score -= .6; }
		else if (K == Last[1]) { Score -= .3; }
		if (Score > Most) { Most = Score; Mine.Lies.Kind = K; }
	}
	Last[1] = Last[0]; Last[0] = Mine.Lies.Kind;
	Mine.Lies.bOther = Mine.Lies.Kind == Curled && FMath::Abs(Aside) > .3 ? Aside < 0. : Mine.Lies.Kind == Elbow && bLame ? Mine.Leg[1] < Mine.Leg[0] : Chance() < .5;
	if (Mine.Lies.Kind == Slumped) { FallTurn = FMath::Atan2((Was^Out) | Up, Was | Out); }
	static const bool bPriorRoom = FParse::Param(FCommandLine::Get(), TEXT("PriorLieRoom"));
	if (!bPriorRoom && Mine.Lies.Kind != Slumped && !Mine.Fell.Take)
	{
		// (Nobody looked: two of them lay for half a minute with the head and an arm in a wall.) As little round as gets head and boots clear of everything, or as clear as may be.
		const double Size = 100.*FMath::Max(.8, LaidScale);
		double Least = 1.e9, Turn = 0.;
		// (Out of a wall, but not onto somebody: shot while they saw to one of theirs, a helper was turned right round here and lay on them for twelve seconds.)
		static const bool bPriorBeside = FParse::Param(FCommandLine::Get(), TEXT("PriorLiesBeside"));
		TArray<FVector, TInlineAllocator<32>> Lying;
		if (!bPriorBeside)
		{
			for (AActor* Each : Everyone(GetWorld()))
			{
				const ASpaceNpc* Lain = Cast<ASpaceNpc>(Each);
				if (!Lain || Lain == this || !Lain->Body || !(Lain->IsOutOfIt() || Lain->Acts().bFloored) || Lain->HasGivenUp() || FVector::Dist(Lain->GetActorLocation(), FloorAt) > 420.) { continue; }
				for (const TCHAR* Bone : {TEXT("head"), TEXT("spine_03"), TEXT("pelvis"), TEXT("calf_l"), TEXT("calf_r"), TEXT("foot_l"), TEXT("foot_r")}) { const FVector P = Lain->Body->GetSocketLocation(Bone); Lying.Add(P-Up*((P-FloorAt) | Up)); }
			}
		}
		for (const double Yaw : {0., .35, -.35, .7, -.7, 1.1, -1.1, 1.6, -1.6, 2.2, -2.2, 3.1})
		{
			const FVector Boots = FQuat(Up, FallTurn+Yaw).RotateVector(Was), Hips = FloorAt-Boots*(.43*Size)+Up*30.;
			double Short = 0.;
			for (const TPair<FVector, FVector>& Leg : {TPair<FVector, FVector>{FloorAt+Up*40., Hips}, {Hips, Hips-Boots*(.80*Size)}, {Hips, Hips+Boots*(.85*Size)}})
			{
				FHitResult Hit;
				if (GetWorld()->SweepSingleByChannel(Hit, Leg.Key, Leg.Value, FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(19.f), Query)) { Short += FVector::Dist(Leg.Key, Leg.Value)*(1.-Hit.Time)+4.; }
			}
			double Onto = 0.;
			for (const FVector& P : Lying) { Onto = FMath::Max(Onto, 58.-FMath::PointDistToSegment(P, FloorAt-Boots*(1.23*Size), FloorAt+Boots*(.42*Size))); }
			const double Cost = Short*3.+20.*FMath::Abs(Yaw)+Onto*4.;
			if (Cost < Least) { Least = Cost; Turn = Yaw; }
		}
		FallTurn = FMath::UnwindRadians(FallTurn+Turn);
	}
	UE_LOG(LogTemp, Display, TEXT("[lies] %s way %d other %d wall %.2f aside %.2f fast %d lame %d"), *Name(), Mine.Lies.Kind, Mine.Lies.bOther, Mine.Lies.Wall, Aside, bFast, bLame);
}

static double FightGravity(const ASpaceNpc& Who);

/** Shot down on the ground and not killed: they lie where they fell until somebody of theirs gets to them, or it is over. */
void ASpaceNpc::TickDownedGround(const double Dt)
{
	FSpaceFightActs& Mine = Acts();
	FSpaceCoverMind& Mind = GetNpcCombatState(this).Cover;
	if (DownedFor <= 0. && !Mine.bBuckles && !Mine.Fell.Take)
	{
		// The whole of it as it was filmed; unless there is a wall to slide down.
		PickLie();
		if (Mine.Lies.Kind != SpaceFightLie::Slumped && !Mine.bFloored && Mine.Prone < .05 && FSpaceDailyLife::SeenCm(*this) < 9000.)
		{
			Mine.Ran = FMath::Max(MoveDir | Facing, 0.)*Mind.Speed;
			StandWhereSeen();
			const AActor* By = DownedBy.Get();
			PickTaken(By ? By->GetActorLocation() : FloorAt+Facing*300., true);
		}
	}
	if (DownedFor <= 0. && !Mine.bBuckles && !Mine.Fell.Take)
	{
		// On their feet and not at a run, they take the hit first: a step, the back bends, and then the knees give. (They folded up at the very shot, all in the same way.)
		const AActor* Who = DownedBy.Get();
		Mine.bBuckles = Who && bIsMetaHumanBody && FightActsOn() && !Mine.bFloored && Mine.Prone < .05 && Crouch < .15 && Mind.Weight < .3 && Mind.Speed < 220. && FMath::Max(Mine.Leg[0], Mine.Leg[1]) < .5 && !Mind.Steps.IsDown() && FSpaceDailyLife::SeenCm(*this) < 6500.
			&& Mind.Steps.Buckles(Facing, FVector::VectorPlaneProject(Who->GetActorLocation()-FloorAt, Up), StepsAs(), static_cast<uint32>(PersonId)+static_cast<uint32>(GetWorld()->GetTimeSeconds()));
		Mine.BuckleFor = .42+.42*Chance();
		if (Mine.bBuckles) { StandWhereSeen(); }
	}
	if (Mine.bBuckles)
	{
		FVector Step = FVector::ZeroVector;
		Mine.BuckleFor -= Dt;
		if (Mine.BuckleFor > 0. && Mind.Steps.Goes(Facing, Facing, Facing, StepsAs(), Dt, Step))
		{
			const double Goes = Step.Size()/FMath::Max(Dt, .001);
			MoveDir = FVector::ZeroVector;
			PoseEveryFrame(true);
			if (Goes > 1. && !Advance(Step, Goes, Dt)) { Mine.BuckleFor = 0.; } // (against something: down there)
			Present(Dt, 0., FVector::ZeroVector, Facing, bGunShown);
			return;
		}
		Mine.bBuckles = false;
		Mind.Steps.Drop();
		FallFaceM = Facing;
		DownedFor = .22*SpaceDowned::FallSec; // (the knees have given already)
		PickLie();
	}
	if (!Mine.bLies || (DownedFor <= 0. && !Mine.Fell.Take)) { PickLie(); }
	if (bGunShown)
	{
		if (const UStaticMeshComponent* Held = GetHeldPropMeshComponent(); Held && Held->IsVisible()) { Mine.Weapon = SpaceFightCharge::Drop(*GetWorld(), *Held, Facing*35.+(Up^Facing)*45.+Up*30., Up, FightGravity(*this)); }
		ShowGun(false);
	}
	DownedFor += Dt;
	MeasureLaid();
	const double Now = GetWorld()->GetTimeSeconds();
	const bool bHauledNow = Mine.bHauled && Now-Mine.HauledAt < .2;
	Mine.Lifted = FMath::FInterpConstantTo(Mine.Lifted, bHauledNow ? 1. : 0., Dt, FSpaceFightActs::ByWrists() ? 1.45 : 2.2); // (lifted, as far as the one who lies there goes)
	const double T = FMath::Clamp(DownedFor/SpaceDowned::FallSec, 0., 1.);
	SpaceBerth::FPose Lies = SpaceFightLie::Fall(Mine.Lies, T, LaidScale, DownedFor);
	Mine.bWounded = true;
	if (FSpaceFightActs::FFell& Fell = Mine.Fell; Fell.Take)
	{
		PoseEveryFrame(Fell.LiesFor < 2. || Mine.Lifted > 0. || FSpaceDailyLife::SeenCm(*this) < 3000.);
		if (!Fell.bFramed)
		{
			if (WearTaken(Dt)) { return; }
			FrameLaid();
			Fell.bFramed = true;
			Fell.LiesFor = 0.;
			Fell.Held = Fell.Last;
			// (On whichever side they came down, they curl up on that.)
			if (const double Rolled = SpaceFightRise::Rolled(Fell.Last); FMath::Abs(Rolled) > .6) { Mine.Lies.Kind = SpaceFightLie::Curled; Mine.Lies.bOther = Rolled < 0.; }
		}
		// Then what hurts: a hand goes to it, a knee is drawn up.
		Fell.LiesFor += Dt;
		Lies = SpaceFightDown::Between(Fell.Held, SpaceFightLie::At(Mine.Lies, LaidScale, DownedFor), FMath::SmoothStep(.15, 1.7, Fell.LiesFor));
		Fell.Last = Lies;
		if (Mine.Lifted <= .001)
		{
			Mine.bHauled = false;
			WearGround(Lies, 0., 1.);
			LayClip(1.-FMath::SmoothStep(.1, 1.2, Fell.LiesFor));
			return;
		}
	}
	PoseEveryFrame(DownedFor < SpaceDowned::FallSec+.3 || Mine.Lifted > 0. || FSpaceDailyLife::SeenCm(*this) < 3000.);
	if (Mine.Lifted <= .001) { Mine.bHauled = false; WearGround(Lies, FMath::SmoothStep(0., .5, T), FMath::SmoothStep(.3, .8, T)); return; }
	if (FSpaceFightActs::ByWrists()) { WearGround(SpaceFightDown::Taken(Lies, SpaceFightDown::HauledByWrists(LaidScale, Mine.HaulWay, Mine.HaulUp), FMath::SmoothStep(0., 1., Mine.Lifted), LaidScale), 1., 1.); return; }
	const SpaceBerth::FPose Goes = SpaceFightDown::Hauled(1., LaidScale, Mine.HaulWay);
	WearGround(SpaceFightDown::Between(Lies, Goes, FMath::SmoothStep(0., 1., Mine.Lifted)), 1., 1.);
}

// --- one for another ------------------------------------------------------------------------------------

void ASpaceNpc::LetGoOfMate()
{
	FSpaceFightActs& Mine = Acts();
	if (ASpaceNpc* Mate = Mine.Mate.Get())
	{
		FSpaceFightActs& Theirs = Mate->Acts();
		if (Theirs.HelpedBy.Get() == this) { Theirs.HelpedBy = nullptr; Theirs.bHauled = false; }
	}
	Mine.Mate = nullptr;
	Mine.Help = FSpaceFightActs::EHelp::None;
	bBentToWork = false;
}

/** Straight to it; and with something in the way, first to the nearest place at either side from where the way is clear. (There is no plan of the ground
 * in a yard or on a pad: somebody with a chest-high wall between them and the one who gave up stood and aimed over it for a quarter of a minute.) */
double ASpaceNpc::Hurting() const
{
	static const bool bPriorPained = FParse::Param(FCommandLine::Get(), TEXT("PriorPained"));
	if (bPriorPained || IsDead() || !bIsMetaHumanBody) { return 0.; }
	const FNpcCombatRuntimeState* State = FindNpcCombatState(this);
	return FMath::Clamp(FMath::Max(bDowned ? .85 : 0., FMath::Min(.75, State ? State->Acts.Pain*1.1 : 0.)), 0., 1.);
}

bool ASpaceNpc::StepRound(const FVector& Gap, const double Speed, const double Dt)
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorStepRound"));
	FSpaceFightActs& Mine = Acts();
	if (bPrior) { return Advance(Gap, Speed, Dt, true); }
	if (Mine.RoundFor > 0.)
	{
		Mine.RoundFor -= Dt;
		if (Advance(Mine.RoundWay*100., Speed, Dt, true)) { return true; }
		Mine.RoundFor = 0.;
		return false;
	}
	FCollisionQueryParams Query(FName(TEXT("FightWay")), false, this);
	Query.AddIgnoredActors(Everyone(GetWorld()));
	const FVector From = FloorAt+Up*64., Flat = FVector::VectorPlaneProject(Gap, Up), Way = Flat.GetSafeNormal();
	const auto Clear = [&](const FVector& A, const FVector& B) { FHitResult Hit; return !GetWorld()->SweepSingleByChannel(Hit, A, B, FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(26.f), Query); };
	const double Now = GetWorld()->GetTimeSeconds();
	if (Now >= Mine.RoundNext && Speed > 30.)
	{
		Mine.RoundNext = Now+.4;
		if (Flat.Size() > 70. && !Clear(From, From+Way*FMath::Min(Flat.Size()-40., 170.)))
		{
			for (double Off = 80.; Off <= 420. && Mine.RoundFor <= 0.; Off += 68.)
			{
				for (const double S : {PersonId & 1 ? 1. : -1., PersonId & 1 ? -1. : 1.})
				{
					const FVector Side1 = (Up^Way)*S, There = From+Side1*Off;
					FVector Floor;
					if (!Clear(From, There) || !Clear(There, From+Way*FMath::Max(Flat.Size()-40., 30.)) || !FloorUnder(FloorAt+Side1*Off, Floor) || FMath::Abs((Floor-FloorAt) | Up) > 40.) { continue; }
					Mine.RoundWay = Side1;
					Mine.RoundFor = Off/Speed;
					break;
				}
			}
			if (Mine.RoundFor > 0.) { return Advance(Mine.RoundWay*100., Speed, Dt, true); }
		}
	}
	return Advance(Gap, Speed, Dt, true);
}

/** Looking for somebody, or away from them, over ground no walk leads across: where something stands across the next few metres of the way, a point beside it is
 * put in before. False if there is no way past. */
bool ASpaceNpc::RouteRound()
{
	if (!RoundsWalls() || !FightActsOn() || !bIsMetaHumanBody || Berth || OnFlightDeck() || ShipAboard() || Way.IsEmpty() || FSpaceDailyLife::SeenCm(*this) > 6500.) { return true; }
	FSpaceFightActs& Mine = Acts();
	const double Now = GetWorld()->GetTimeSeconds();
	const FVector Flat = FVector::VectorPlaneProject(Way[0]-FloorAt, Up), To = Flat.GetSafeNormal();
	if (Now < Mine.RoundNext || Flat.Size() < 90.) { return true; }
	Mine.RoundNext = Now+.35;
	FCollisionQueryParams Query(FName(TEXT("FightRoute")), false, this);
	Query.AddIgnoredActors(Everyone(GetWorld()));
	const FVector From = FloorAt+Up*66.;
	const auto Clear = [&](const FVector& A, const FVector& B) { FHitResult Hit; return !GetWorld()->SweepSingleByChannel(Hit, A, B, FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(26.f), Query); };
	const double Far = FMath::Min(Flat.Size()-30., 420.);
	if (Clear(From, From+To*Far)) { return true; }
	const FVector Side = (Up^To)*(PersonId & 1 ? 1. : -1.);
	for (double Off = 80.; Off <= 620.; Off += 60.)
	{
		for (const double S : {1., -1.})
		{
			for (const double On : {0., .5, 1.})
			{
				// (Slantwise past the corner of it where that is open: nobody goes straight off to one side first.)
				const FVector Step = Side*(S*Off)+To*(Far*(1.-On)*.6);
				FVector Floor;
				if (!Clear(From, From+Step) || !Clear(From+Step, From+To*Far) || !FloorUnder(FloorAt+Step, Floor) || FMath::Abs((Floor-FloorAt) | Up) > 45.) { continue; }
				Way.Insert(Floor, 0);
				return true;
			}
		}
	}
	return Mood == EMood::Flee; // (in fear of their life they try it all the same)
}

/** The way off the nearest of those who lie within reach of a place, from head to boots, or nothing where the ground is free. But: the one it is about. */
static FVector OffFallen(UWorld* World, const FVector& At, const FVector& Up, const double Within, const ASpaceNpc* Who, const ASpaceNpc* But)
{
	double Least = Within;
	FVector Way = FVector::ZeroVector;
	for (AActor* Each : Everyone(World))
	{
		const ASpaceNpc* Lain = Cast<ASpaceNpc>(Each);
		const USkeletalMeshComponent* Its = Lain && Lain != Who && Lain != But ? Lain->BodyMesh() : nullptr;
		const FNpcCombatRuntimeState* Fought = Its ? FindNpcCombatState(Lain) : nullptr;
		if (!Its || !(Lain->IsDead() || Lain->IsOutOfIt() || (Fought && Fought->Acts.bFloored)) || Lain->HasGivenUp() || FVector::Dist(Lain->GetActorLocation(), At) > 420.) { continue; }
		const FVector Off = FVector::VectorPlaneProject(At-FMath::ClosestPointOnSegment(At, Its->GetSocketLocation(TEXT("head")), .5*(Its->GetSocketLocation(TEXT("foot_l"))+Its->GetSocketLocation(TEXT("foot_r")))), Up);
		if (Off.Size() < Least) { Least = Off.Size(); Way = Off.GetSafeNormal(UE_SMALL_NUMBER, FVector::VectorPlaneProject(FVector(1., .3, .2), Up).GetSafeNormal()); }
	}
	return Way;
}

/** Which way to go so as to get past whoever lies in the way: along them to the nearer end and round it. The way itself where the ground is free. */
static FVector PastLain(UWorld* World, const ASpaceNpc* Who, FSpaceFightActs& Mine, const FVector& At, const FVector& Way, const FVector& Up)
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorPastLain"));
	// (Whoever goes to help has their own way round the one they are going to, and had none round anybody else: at a trot through the legs and the chest of the next one.)
	static const bool bPriorHelps = FParse::Param(FCommandLine::Get(), TEXT("PriorHelpsRound"));
	using EHelp = FSpaceFightActs::EHelp;
	if (bPrior || Mine.bFloored || Mine.Vaulting() || Mine.bSliding || (bPriorHelps ? Mine.Help != EHelp::None : Mine.Help == EHelp::Drag) || Mine.Prone > .1) { return Way; }
	const ASpaceNpc* Mate = Mine.Help != EHelp::None ? Mine.Mate.Get() : nullptr;
	constexpr double Clear = 46.;
	for (AActor* Each : Everyone(World))
	{
		const ASpaceNpc* Lain = Cast<ASpaceNpc>(Each);
		if (!Lain || Lain == Who || Lain == Mate || FVector::DistSquared(Lain->GetActorLocation(), At) > FMath::Square(330.)) { continue; }
		const FNpcCombatRuntimeState* Fought = FindNpcCombatState(Lain);
		if (!(Lain->IsDead() || Lain->IsOutOfIt() || (Fought && Fought->Acts.bFloored)) || Lain->HasGivenUp()) { continue; }
		const USkeletalMeshComponent* Its = Lain->BodyMesh();
		if (!Its || !Its->DoesSocketExist(TEXT("head")) || !Its->DoesSocketExist(TEXT("foot_l"))) { continue; }
		const auto Flat = [&](const FVector& P) { return P-Up*((P-At) | Up); };
		const FVector Raw = Its->GetSocketLocation(TEXT("head"));
		if (FMath::Abs((Raw-At) | Up) > 90.) { continue; } // (on another floor)
		const FVector Crown = Flat(Raw), Boots = Flat((Its->GetSocketLocation(TEXT("foot_l"))+Its->GetSocketLocation(TEXT("foot_r")))*.5);
		const double Long = FVector::Dist(Crown, Boots);
		if (Long < 45.) { continue; }
		const FVector Along = (Crown-Boots)/Long, Near = FMath::ClosestPointOnSegment(At, Boots, Crown), Off = At-Near;
		const double Gap = Off.Size();
		if (Gap < 4.) { continue; } // (right on top already: straight on and off)
		const FVector Away = Off/Gap;
		FVector P, Q;
		FMath::SegmentDistToSegment(At, At+Way*95., Boots, Crown, P, Q);
		if (FVector::Dist(P, Q) > Clear || (Way | Away) > -.05) { continue; }
		// (Round the same end for as long as it is the same body: by the way they are heading alone they went to and fro along it.)
		if (Mine.Rounds.Get() != Lain || GFrameCounter > Mine.RoundsFrame+90)
		{
			const double A = (At+Way*FMath::Min(Gap, 95.)-Boots) | Along;
			Mine.Rounds = const_cast<ASpaceNpc*>(Lain); Mine.RoundsBy = A+30.*(Way | Along) > Long*.5 ? 1. : -1.;
		}
		Mine.RoundsFrame = GFrameCounter;
		// (Near an end it curves round it; before the side of them it goes along.)
		const FVector Aside = FVector::VectorPlaneProject(Along*Mine.RoundsBy, Away).GetSafeNormal(UE_SMALL_NUMBER, Up^Away);
		return (Aside+Away*FMath::GetMappedRangeValueClamped(FVector2D(Clear-16., Clear+12.), FVector2D(.8, -.1), Gap)).GetSafeNormal(UE_SMALL_NUMBER, Way);
	}
	return Way;
}

/** Where a wrist of theirs is to be had: where it will be once the arm has come up to the hand that takes it, and then where it is. */
static FVector WristOf(const ASpaceNpc& Mate, const FVector& Lies, const FVector& Faces, const bool bRight, const FVector& Up, const double Scale, const double High)
{
	const FVector Crown = FVector::VectorPlaneProject(-Faces, Up).GetSafeNormal(), Left = (Up^Crown).GetSafeNormal()*(bRight ? -1. : 1.);
	const SpaceBerth::FPoint Held = SpaceFightDown::HaulWrist(High);
	const FVector Comes = Lies+(Crown*Held.Y+Up*Held.Z+Left*Held.X)*(100.*Scale);
	const USkeletalMeshComponent* Body = Mate.BodyMesh();
	const FName Name(bRight ? TEXT("hand_r") : TEXT("hand_l"));
	if (!Body || !Body->DoesSocketExist(Name)) { return Comes; }
	const FVector There = Body->GetSocketLocation(Name);
	return FMath::Lerp(There, Comes, FMath::SmoothStep(8., 30., FVector::Dist(There, Comes)));
}

/** Where the collar is of somebody lying on their back, and which way they lie. */
static FVector CollarOf(const ASpaceNpc& Mate)
{
	const USkeletalMeshComponent* Body = Mate.BodyMesh();
	return Body && Body->DoesSocketExist(TEXT("clavicle_l")) ? (Body->GetSocketLocation(TEXT("clavicle_l"))+Body->GetSocketLocation(TEXT("neck_01")))*.5 : Mate.GetActorLocation();
}

/** Where to go next so as not to walk over somebody who lies there: out to the side, along them, round their head or their boots; the place itself once nobody
 * is in between. (After the haul they went straight through the one they had hauled.) */
static FVector RoundLain(const ASpaceNpc& Mate, const FVector& From, const FVector& To, const FVector& Up)
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorRoundLain"));
	const USkeletalMeshComponent* Its = Mate.BodyMesh();
	if (bPrior || !Its || !Its->DoesSocketExist(TEXT("head")) || !Its->DoesSocketExist(TEXT("foot_l"))) { return To; }
	const auto Flat = [&](const FVector& P) { return P-Up*((P-From) | Up); };
	const FVector Crown = Flat(Its->GetSocketLocation(TEXT("head"))), Boots = Flat((Its->GetSocketLocation(TEXT("foot_l"))+Its->GetSocketLocation(TEXT("foot_r")))*.5);
	const double Long = FVector::Dist(Crown, Boots);
	if (Long < 45.) { return To; }
	const FVector Along = (Crown-Boots)/Long, Across = Up^Along, There = Flat(To);
	constexpr double Clear = 52., Off = 74.;
	const double A = (From-Boots) | Along, C = (From-Boots) | Across, Ga = (There-Boots) | Along, Gc = (There-Boots) | Across;
	// (By the length of them that is in the way: whoever takes them by the collar has to come close to that end.)
	const double Top = Ga > Long-5. && FMath::Abs(Gc) < Clear ? Ga-62. : Long+6.;
	FVector P, Q;
	FMath::SegmentDistToSegment(From, There, Boots, Boots+Along*FMath::Max(Top, 20.), P, Q);
	if (FVector::Dist(P, Q) > Clear-6. || FVector::Dist(From, There) < 14.) { return To; }
	const double Mine = C >= 0. ? 1. : -1.;
	const auto At = [&](const double InA, const double InC) { return Boots+Along*InA+Across*InC; };
	const bool bBeyond = A > Long+18. || A < -18.;
	if (bBeyond) { return At(A > 0. ? FMath::Max(A, Long+34.) : FMath::Min(A, -34.), FMath::Abs(Gc) > 30. ? FMath::Sign(Gc)*Off : Mine*Off); }
	if (FMath::Abs(C) < Clear) { return At(A, Mine*Off); }
	const bool bHead = (Long-A)+(Long-Ga) < A+Ga;
	return At(bHead ? Long+40. : -40., Mine*Off);
}

/** Is there anybody of theirs on their feet close by who keeps the others' heads down meanwhile? */
static bool Covered(const ASpaceNpc& Who, const ASpaceNpc& Mate, const int32 Side)
{
	for (AActor* Each : Everyone(Who.GetWorld()))
	{
		const ASpaceNpc* Friend = Cast<ASpaceNpc>(Each);
		if (!Friend || Friend == &Who || Friend == &Mate || Friend->Side() != Side || Friend->IsOutOfIt() || !Friend->IsFighting() || Friend->HasGivenUp()) { continue; }
		const FNpcCombatRuntimeState* Its = FindNpcCombatState(Friend);
		if (Its && Its->Acts.Help == FSpaceFightActs::EHelp::None && !Its->Acts.bFloored && FVector::Dist(Friend->GetActorLocation(), Mate.GetActorLocation()) < 3000.) { return true; }
	}
	return false;
}

bool ASpaceNpc::TickHelp(const double Dt, AActor* Target)
{
	using EHelp = FSpaceFightActs::EHelp;
	FNpcCombatRuntimeState& State = GetNpcCombatState(this);
	FSpaceFightActs& Mine = State.Acts;
	FSpaceCoverMind& Mind = State.Cover;
	const double Now = GetWorld()->GetTimeSeconds();
	if (Mine.Help == EHelp::None)
	{
		// Whoever is not hard pressed and not hurt themself, one to each. Raiders leave their own where they lie, most of them.
		if (Now < Mine.HelpNext) { return false; }
		Mine.HelpNext = Now+.7+.5*Chance();
		if (Mind.Stress > (FSpaceFightActs::More() ? .4+.3*Mind.Bold : .4) || Health < MaxHealth*.5 || ReloadFor > 0. || Mind.Phase == FSpaceCoverMind::EPhase::Dash || Mine.Throwing() || (Mine.bWild && Chance() > (FSpaceFightActs::More() ? .22 : .08)))
		{
			if (SpaceFightWhy::Book().bOn)
			{
				// (Only worth a word when there is somebody to help.)
				bool bAny = false;
				for (AActor* Each : Everyone(GetWorld())) { const ASpaceNpc* Mate = Cast<ASpaceNpc>(Each); bAny |= Mate && Mate != this && Mate->bDowned && Mate->Side() == Side(); }
				if (bAny) { SpaceFightWhy::First(TEXT("help"), {{Mind.Stress > .4, TEXT("under too much fire (stress, .4 is the most)"), Mind.Stress}, {Health < MaxHealth*.5, TEXT("hurt themself (share of health, .5 is the least)"), Health/MaxHealth}, {ReloadFor > 0., TEXT("reloading"), 0.}, {Mind.Phase == FSpaceCoverMind::EPhase::Dash, TEXT("running"), 0.}, {Mine.Throwing(), TEXT("throwing"), 0.}, {Mine.bWild, TEXT("raiders leave their own (92 in 100)"), 0.}}); }
			}
			return false;
		}
		double Near = FSpaceFightActs::More() ? 2200. : 1600.;
		ASpaceNpc* Best = nullptr;
		for (AActor* Each : Everyone(GetWorld()))
		{
			ASpaceNpc* Mate = Cast<ASpaceNpc>(Each);
			if (!Mate || Mate == this || !Mate->bDowned || Mate->Berth || Mate->Side() != Side() || Mate->DownedFor < 1.6) { continue; }
			if (Mate == Mine.NotMate.Get() && Now < Mine.NotMateTill) { continue; } // (there was no getting to them)
			// (Somebody already sees to them, and is still able to.)
			if (const ASpaceNpc* Other = Mate->Acts().HelpedBy.Get(); Other && !Other->IsOutOfIt() && Other->Acts().Mate.Get() == Mate) { continue; }
			const double Far = FVector::Dist(Mate->FloorAt, FloorAt);
			if (Far < Near && FMath::Abs((Mate->FloorAt-FloorAt) | Up) < 160.) { Near = Far; Best = Mate; }
		}
		// Not into the open for it with nobody to cover them, nor where there is nothing to drag them behind: that makes two of them.
		static const bool bPriorSafe = FParse::Param(FCommandLine::Get(), TEXT("PriorHelpSafe"));
		if (Best && Target && !bPriorSafe)
		{
			FVector Haven;
			const bool bSafe = Sheltered(Best->FloorAt-Best->Facing*50., Target) >= .5, bCovered = Covered(*this, *Best, Side());
			if (!bCovered || (!bSafe && (Best->Acts().Lies.Kind == SpaceFightLie::Slumped || !FindHaven(Best->FloorAt, Target, Haven))))
			{
				SpaceFightWhy::Note(TEXT("help"), bCovered ? TEXT("there was nothing near to drag them behind") : TEXT("nobody could cover them"));
				Mine.HelpNext = Now+2.5+Chance();
				return false;
			}
		}
		if (!Best) { SpaceFightWhy::Note(TEXT("help"), TEXT("nobody of theirs lay wounded within 16 m")); return false; }
		if (Target && !SpaceCoverSquad::AskMove(this, Side(), Now)) { SpaceFightWhy::Note(TEXT("help"), TEXT("somebody else of theirs was on the move")); return false; }
		LeaveCover();
		Mine.Mate = Best;
		Best->Acts().HelpedBy = this;
		Mine.Help = EHelp::Go;
		Mine.Turning = 0.;
		Mine.HelpFor = 0.;
		Mine.Pace = 0.;
		Mine.WayRound.Reset();
		Mine.HelpAt = Mine.HelpStuck = 0.;
		Mine.HelpLeft = 1.e9;
		Mine.bOtherSide = false;
		Mine.TendSide = 0;
		Mine.bHaul = false;
		Mine.HavenCm = FVector::ZeroVector;
		if (Site) { Mine.WayRound = Site->Route(FloorAt, Best->FloorAt); }
		Say(Chance() < .5 ? TEXT("Man down! Cover me!") : TEXT("Hold on, I'm coming!"), 3500.);
	}
	ASpaceNpc* Mate = Mine.Mate.Get();
	if (!Mate || !Mate->bDowned || Mate->IsDead() || Mind.Stress > .97 || Mine.HelpFor > (FSpaceFightHaul::Ready() ? 30. : 22.)) { LetGoOfMate(); SpaceCoverSquad::MoveDone(this); return false; }
	Mine.HelpFor += Dt;
	if (Target) { SpaceCoverSquad::AskMove(this, Side(), Now); } // (the others keep heads down for as long as it takes)
	Mind.Stress = FMath::Max(0., Mind.Stress-Dt*.3);
	FSpaceFightActs& Theirs = Mate->Acts();
	const bool bFilmed = FSpaceFightActs::ByWrists() && FSpaceFightHaul::Ready();
	Mine.HaulClip = 0;
	const FVector Collar = CollarOf(*Mate), Head = FVector::VectorPlaneProject(-Mate->Facing, Up).GetSafeNormal(); // (they lie with the crown behind them)
	double Speed = 0.;
	FVector Look = Mate->ChestPoint()-GetActorLocation();
	MoveDir = FVector::ZeroVector;
	const auto Turned = [&](const FVector& Way) { return SpaceFightTurn::Faces(Facing, Way, Up, Mine.Turning, Dt); };
	if (SpaceFightTurn::Vain(Mine.Turning, TEXT("help"))) { LetGoOfMate(); SpaceCoverSquad::MoveDone(this); Mine.HelpNext = Now+6.; return false; }
	const auto Walk = [&](const FVector& ToCm, const double Most)
	{
		const FVector Gap = FVector::VectorPlaneProject(ToCm-FloorAt, Up);
		const double Left = Gap.Size();
		Mine.Pace = FMath::FInterpConstantTo(Mine.Pace, FMath::Min(Most, FMath::Sqrt(2.*520.*FMath::Max(Left-4., 0.))+20.), Dt, Mine.Pace > Most ? 900. : 520.);
		if (Mine.Help == EHelp::Go && Left > 5. && Mine.RoundFor <= 0. && Strides(Gap.GetSafeNormal(), Gap, Left, Most, Gap.GetSafeNormal(), FVector::ZeroVector, Mine.Pace, Dt) != EStrode::No) { Speed = Mine.Pace; return Left; }
		if (Left > 5.) { Speed = FMath::Min(Mine.Pace, Left/FMath::Max(Dt, .001)); if (Mine.Help == EHelp::Go ? !StepRound(Gap, Speed, Dt) : !Advance(Gap, Speed, Dt, true)) { Speed = 0.; Mine.HelpFor += Dt*3.; } }
		return Left;
	};
	// From behind their head for a haul, else by their side.
	// (By where the chest is. Reckoned from where they had stood, whoever tended somebody curled up or slumped knelt on top of them.)
	static const bool bPriorChest = FParse::Param(FCommandLine::Get(), TEXT("PriorTendChest"));
	FVector Lain = Mate->FloorAt-Mate->Facing*62., Across = Up^Mate->Facing;
	if (!bPriorChest && Mate->Body && Mate->Body->DoesSocketExist(TEXT("head")))
	{
		const FVector Hips = Mate->Body->GetSocketLocation(TEXT("pelvis")), Crown = Mate->Body->GetSocketLocation(TEXT("head")), Long = FVector::VectorPlaneProject(Crown-Hips, Up);
		const FVector Mid = FMath::Lerp(Hips, Crown, .45);
		Lain = Mid-Up*((Mid-Mate->FloorAt) | Up);
		if (Long.Size() > 25. && (Long.GetSafeNormal() | -Mate->Facing) > .3) { Across = Up^(-Long.GetSafeNormal()); }
	}
	// (A hand's width further off since then: the boot in front of them stood in the shoulder of whoever they tended.)
	static const bool bPriorNear = FParse::Param(FCommandLine::Get(), TEXT("PriorTendNear"));
	const double Beyond = bPriorChest ? 58. : bPriorNear ? 66. : 75.;
	const FVector Beside = Lain+Across*(Mine.TendSide*Beyond);
	// (On the side where there is room for them. The wounded lie close to walls, and whoever knelt between the two was in the wall.)
	static const bool bPriorTendRoom = FParse::Param(FCommandLine::Get(), TEXT("PriorTendRoom"));
	const auto Roomy = [&](const int32 Side1)
	{
		if (bPriorTendRoom || Side1 == 0) { return Side1; }
		FCollisionQueryParams Query(FName(TEXT("FightTend")), false, this);
		Query.AddIgnoredActors(Everyone(GetWorld()));
		const auto Shut = [&](const int32 S) { return GetWorld()->OverlapBlockingTestByChannel(Lain+Across*(S*Beyond)+Up*70., FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(34.f), Query); };
		// (And not on a third who lies on that side: a wall is worse, somebody lying there next.)
		static const bool bPriorOnto = FParse::Param(FCommandLine::Get(), TEXT("PriorYieldAside"));
		static const bool bPriorLee = FParse::Param(FCommandLine::Get(), TEXT("PriorHelpSafe"));
		const auto Bad = [&](const int32 S) { return (Shut(S) ? 2 : 0)+(!bPriorLee && Target && Sheltered(Lain+Across*(S*Beyond), Target) < .5 ? 1 : 0)+(!bPriorOnto && !OffFallen(GetWorld(), Lain+Across*(S*Beyond), Up, 62., this, Mate).IsZero() ? 1 : 0); };
		return Bad(Side1) > Bad(-Side1) ? -Side1 : Side1;
	};
	bool bArmed = false, bRunning = false;
	if (Mine.Help == EHelp::Go)
	{
		if (Mine.TendSide == 0) { Mine.TendSide = Roomy(((FloorAt-Mate->FloorAt) | (Up^Mate->Facing)) > 0. ? 1 : -1); }
		// A place out of the line of fire for the two of them, looked for once.
		if (!Mine.bHaul && Mine.HavenCm.IsZero())
		{
			Mine.HavenCm = FloorAt;
			Mine.bHaul = Target && Mate->Acts().Lies.Kind != SpaceFightLie::Slumped && Sheltered(Mate->FloorAt, Target) < .5 && FindHaven(Mate->FloorAt, Target, Mine.HavenCm);
			if (!Mine.bHaul && SpaceFightWhy::Book().bOn) { const double Safe = Target ? Sheltered(Mate->FloorAt, Target) : 1.; SpaceFightWhy::First(TEXT("haul"), {{!Target, TEXT("nobody left to shoot at them"), 0.}, {Safe >= .5, TEXT("they lay in shelter already (share hidden, .5 is enough)"), Safe}, {true, TEXT("no shelter near to drag them to"), 0.}}); }
		}
		const FVector Goal = Mine.bHaul ? (FSpaceFightActs::ByWrists() ? Mate->FloorAt+Head*(bFilmed ? 125.*Mate->LaidScale+FSpaceFightHaul::Reach : 150.*Mate->LaidScale) : Collar+Head*46.-Up*((Collar-Mate->FloorAt) | Up)) : Beside;
		while (Mine.WayRound.Num() > 1 && FVector::VectorPlaneProject(Mine.WayRound[0]-FloorAt, Up).Size() < 60.) { Mine.WayRound.RemoveAt(0); }
		const bool bVia = Mine.WayRound.Num() > 1;
		const FVector Next = bVia ? Mine.WayRound[0] : RoundLain(*Mate, FloorAt, Goal, Up);
		const bool bRound = !bVia && !Next.Equals(Goal, 1.);
		const double Left = Walk(Next, bVia || FVector::Dist(Goal, FloorAt) > 200. ? RunCm*1.05 : TrotCm*.8);
		bRunning = Speed > 200.;
		bArmed = !Mine.HaulsSlung();
		static const bool bPriorHelpLook = FParse::Param(FCommandLine::Get(), TEXT("PriorHelpLook"));
		if (Speed > 60.) { Look = MoveDir; }
		else if (!bPriorHelpLook)
		{
			// (Never the barrel at their friend: kept from getting there by a block, they stood over it with the rifle pointed down through it.)
			Look = Target ? Target->GetActorLocation()-GetActorLocation() : FVector::VectorPlaneProject(Look, Up);
			if (Target) { Crouch = FMath::FInterpConstantTo(Crouch, .8, Dt, 2.2); }
		}
		if (!bVia && !bRound && Left < 12.) { Mine.Help = Mine.bHaul ? EHelp::Drag : EHelp::Tend; Mine.HelpAt = 0.; }
		// No nearer for half a second: round to their other side; and still no nearer, then not at all. (They stood before the wall between them for
		// twenty seconds with both arms in it, gave up, and picked the same one again.)
		static const bool bPriorStuck = FParse::Param(FCommandLine::Get(), TEXT("PriorHelpStuck"));
		const double Whole = FVector::VectorPlaneProject(Goal-FloorAt, Up).Size();
		if ((bVia || bRound || Mine.RoundFor > 0.) && Speed > 60. ? true : Whole < Mine.HelpLeft-4.) { Mine.HelpLeft = FMath::Min(Mine.HelpLeft, Whole); Mine.HelpStuck = 0.; }
		else { Mine.HelpStuck += Dt; }
		if (!bPriorStuck && Mine.Help == EHelp::Go && Mine.HelpStuck > .6)
		{
			if (!Mine.bOtherSide && Whole < 320.)
			{
				Mine.bOtherSide = true;
				Mine.TendSide = -Mine.TendSide;
				Mine.bHaul = false;
				Mine.HavenCm = FloorAt;
				Mine.HelpStuck = -.6;
				Mine.HelpLeft = 1.e9;
			}
			else
			{
				Mine.NotMate = Mate;
				Mine.NotMateTill = Now+35.;
				Mine.HelpNext = Now+3.;
				LetGoOfMate();
				SpaceCoverSquad::MoveDone(this);
				return false;
			}
		}
	}
	else if (Mine.Help == EHelp::Drag)
	{
		// Backwards, bent to it, the collar in one hand and the weapon in the other.
		if (Mine.HelpAt > 0. || Turned(Collar-FloorAt)) { Mine.HelpAt += Dt; }
		// (Filmed: their arms come up to the hands that are on their way down, and the two of them rise together.)
		const bool bByFilm = bFilmed && Mine.HaulsSlung();
		const double Filmed = Mine.HelpAt*FSpaceFightHaul::Quick, Begins = bByFilm ? FSpaceFightHaul::LiftSec/FSpaceFightHaul::Quick : .75;
		Theirs.HaulUp = bByFilm ? FMath::SmoothStep(FSpaceFightHaul::GripSec, FSpaceFightHaul::LiftSec, Filmed) : -1.;
		if (bByFilm && Mine.HelpAt <= Begins) { Mine.HaulClip = 1; Mine.HaulClipAt = FMath::Min(Filmed, FSpaceFightHaul::LiftSec); }
		if (!bByFilm || Mine.HelpAt > .3) { Theirs.bHauled = true; Theirs.HauledAt = Now; }
		bArmed = !Mine.HaulsSlung(); // (in the one hand it hung down before their knees, all the way)
		FVector Goal = Mine.HavenCm;
		// (In a bow round others who lie there: hauled straight, one body went through the next.)
		static const bool bPriorBow = FParse::Param(FCommandLine::Get(), TEXT("PriorHaulBow"));
		if (const FVector Gap = FVector::VectorPlaneProject(Goal-FloorAt, Up); !bPriorBow && Gap.Size() > 80.)
		{
			const FVector Ahead = Gap.GetSafeNormal(), Aside = OffFallen(GetWorld(), FloorAt+Ahead*30., Up, 100., this, Mate), Sideways = FVector::VectorPlaneProject(Aside, Ahead);
			if (!Aside.IsZero()) { Goal = FloorAt+(Ahead+Sideways.GetSafeNormal()*.8).GetSafeNormal()*Gap.Size(); }
		}
		// (Shelter beyond the one they pull: round in a bow first, until those are behind their way. They walked forwards, bent double, over the body they were dragging.)
		static const bool bPriorHaulTurn = FParse::Param(FCommandLine::Get(), TEXT("PriorHaulTurn"));
		if (const FVector Gap = FVector::VectorPlaneProject(Goal-FloorAt, Up), Lies = FVector::VectorPlaneProject(Collar-FloorAt, Up).GetSafeNormal(); !bPriorHaulTurn && Gap.Size() > 30. && !Lies.IsZero() && (Gap.GetSafeNormal() | Lies) > -.45)
		{
			const FVector Round = (Up^Lies)*(((Up^Lies) | Gap) < 0. ? -1. : 1.);
			Goal = FloorAt+(Round-Lies*.75).GetSafeNormal()*Gap.Size();
		}
		if (Mine.HelpAt > Begins)
		{
			const FVector Was = FloorAt;
			double Left = Walk(Goal, bByFilm ? FSpaceFightHaul::Cm : 92.);
			static const bool bPriorHaulLow = FParse::Param(FCommandLine::Get(), TEXT("PriorHaulLow"));
			if (!bPriorHaulLow && Speed > 20.)
			{
				// (Something at their heels that a body cannot be drawn over: this is as far as it goes.)
				FCollisionQueryParams Drawn(FName(TEXT("FightHaulLow")), true, this);
				Drawn.AddIgnoredActors(Everyone(GetWorld()));
				FHitResult Hit;
				if (GetWorld()->SweepSingleByChannel(Hit, FloorAt+Up*28., FloorAt+MoveDir*42.+Up*28., FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(14.f), Drawn) && (Hit.ImpactNormal | Up) < .7) { FloorAt = Was; Speed = 0.; Left = 0.; }
			}
			const FVector Went = FloorAt-Was;
			if (bByFilm)
			{
				// (The clip goes as far on as they went, so that a boot that stands does stand.)
				if (Mine.HelpAt-Dt <= Begins) { Mine.HaulClipAt = 0.; }
				Mine.HaulClip = 2;
				Mine.HaulClipAt = FMath::Fmod(Mine.HaulClipAt+Went.Size()*FSpaceFightHaul::WalkSec/FSpaceFightHaul::WalkCm, FSpaceFightHaul::WalkSec);
			}
			// They come after, and swing round in line behind.
			FVector Floor;
			const FVector Trail = FVector::VectorPlaneProject(Mate->FloorAt-FloorAt, Up);
			const double Apart = Mine.HaulGap;
			if (Mate->FloorUnder(FloorAt+Trail.GetSafeNormal()*Apart, Floor)) { Mate->FloorAt = Floor; Mate->PutBy = TEXT("being hauled"); }
			Mate->FallFaceM = FMath::VInterpNormalRotationTo(Mate->FallFaceM, FQuat(Up, -Mate->FallTurn).RotateVector(Trail.GetSafeNormal()), Dt, 70.f);
			Theirs.HaulWay += Went.Size()*.01;
			Mine.Seen |= FSpaceFightActs::Hauled;
			if (Left < 14. || (Speed <= 0. && Mine.HelpAt > Begins+.85)) { Mine.Help = EHelp::Tend; Mine.HelpAt = 0.; Theirs.bHauled = false; Mine.TendSide = Roomy(1); Say(TEXT("Got you. Stay with me."), 2500.); }
		}
		else { Mine.HaulGap = FMath::Clamp(FVector::VectorPlaneProject(Mate->FloorAt-FloorAt, Up).Size(), 60., bByFilm ? 200. : 175.); }
		Look = Collar-(GetActorLocation()+Up*EyeCm);
	}
	else
	{
		const FVector Gap = FVector::VectorPlaneProject(Beside-FloorAt, Up);
		if (Mine.HelpAt <= 0. && Gap.Size() > 10.) { Walk(RoundLain(*Mate, FloorAt, Beside, Up), 120.); }
		else
		{
			// Down on a knee with both hands to it, once they are turned to them.
			if (Mine.HelpAt > 0. || Turned(Mate->FloorAt-Mate->Facing*20.-FloorAt)) { Mine.HelpAt += Dt; }
			bBentToWork = Mine.HelpAt > 0. && Mine.HelpAt < 4.6;
			Mine.Seen |= Mine.HelpAt > 0. ? FSpaceFightActs::Tended : 0;
			if (Mine.HelpAt > 3.9 && Mate->BleedLeft < 1.e6) { Mate->Revive(0.); }
			// (With somebody still shooting the weapon is in hand as they rise, and they go at once: they stood up straight, empty-handed, for a second and more.)
			static const bool bPriorTend = FParse::Param(FCommandLine::Get(), TEXT("PriorTendEnd"));
			const bool bUnder = !bPriorTend && Target;
			if (bUnder && Mine.HelpAt > 4.75) { bArmed = true; }
			if (Mine.HelpAt > (bUnder ? 5.1 : 5.6))
			{
				Mate->Revive(.42);
				Mate->Acts().Pain = .6;
				Mate->Say(Chance() < .5 ? TEXT("I'm good. I'm good.") : TEXT("Thanks. Still in it."), 2500.);
				LetGoOfMate();
				SpaceCoverSquad::MoveDone(this);
				Mind.PlanIn = 0.;
			}
		}
		Look = Mate->FloorAt-Mate->Facing*20.-GetActorLocation();
	}
	Crouch = FMath::FInterpConstantTo(Crouch, bBentToWork ? 1. : 0., Dt, 2.4);
	State.bBoundingToCover = bRunning;
	State.bUseJogSprintDb = bRunning;
	Present(Dt, Speed, MoveDir, Look, bArmed);
	return true;
}

/** 0 in plain view of them, 1 out of it. */
double ASpaceNpc::Sheltered(const FVector& AtCm, const AActor* From) const
{
	FCollisionQueryParams Query(FName(TEXT("FightShelter")), false, this);
	Query.AddIgnoredActors(Everyone(GetWorld()));
	const FVector Eye = From->GetActorLocation()+Up*50.;
	double Hidden = 0.;
	for (const double High : {35., 85.})
	{
		FHitResult Hit;
		Hidden += GetWorld()->LineTraceSingleByChannel(Hit, Eye, AtCm+Up*High, ECC_Visibility, Query) ? .5 : 0.;
	}
	return Hidden;
}

bool ASpaceNpc::FindHaven(const FVector& NearCmAt, const AActor* From, FVector& Out) const
{
	FCollisionQueryParams Query(FName(TEXT("FightHaven")), false, this);
	Query.AddIgnoredActors(Everyone(GetWorld()));
	const FVector Away = FVector::VectorPlaneProject(NearCmAt-From->GetActorLocation(), Up).GetSafeNormal(UE_SMALL_NUMBER, -Facing);
	double Best = 1.e9;
	static const bool bPriorSafe = FParse::Param(FCommandLine::Get(), TEXT("PriorHelpSafe"));
	for (int32 I = 0; I < (bPriorSafe ? 30 : 50); ++I)
	{
		const double Turn = ((I%10)-4.5)*.30, Far = 170.+130.*(I/10);
		FVector Floor;
		if (!FloorUnder(NearCmAt+FQuat(Up, Turn).RotateVector(Away)*Far, Floor) || FMath::Abs((Floor-NearCmAt) | Up) > 60.) { continue; }
		if (Sheltered(Floor, From) < .5 || Far+FMath::Abs(Turn)*60. > Best) { continue; }
		FHitResult Hit;
		if (GetWorld()->SweepSingleByChannel(Hit, NearCmAt+Up*70., Floor+Up*70., FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(34.f), Query)) { continue; }
		// (And as low as they lie. Felt for at the hip alone, somebody was hauled in through the foot of a landing barrier.)
		static const bool bPriorHaulLow = FParse::Param(FCommandLine::Get(), TEXT("PriorHaulLow"));
		if (!bPriorHaulLow)
		{
			FCollisionQueryParams Drawn(FName(TEXT("FightHavenLow")), true, this);
			Drawn.AddIgnoredActors(Everyone(GetWorld()));
			const FVector Line = (Floor-NearCmAt).GetSafeNormal();
			if (GetWorld()->SweepSingleByChannel(Hit, NearCmAt+Up*26., Floor+Line*45.+Up*26., FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(15.f), Drawn) && (Hit.ImpactNormal | Up) < .7) { continue; }
		}
		// (They trail behind whoever hauls them, nearer to those who shoot: it is they who have to be out of it.)
		if (!bPriorSafe && Sheltered(Floor-FQuat(Up, Turn).RotateVector(Away)*105., From) < .5) { continue; }
		Best = Far+FMath::Abs(Turn)*60.;
		Out = Floor;
	}
	return Best < 1.e8;
}

// --- charges --------------------------------------------------------------------------------------------

static double FightGravity(const ASpaceNpc& Who)
{
	const ASpaceGameMode* Game = Who.GetWorld()->GetAuthGameMode<ASpaceGameMode>();
	const APlanetActor* World = Game ? Game->BodyAt(Who.FloorPoint()) : nullptr;
	return World ? World->SurfaceGravityCm : 981.;
}

/** Whether to throw one, and then the throwing of it, on top of whatever else they are doing. */
void ASpaceNpc::TickThrow(const double Dt, AActor* Target)
{
	FNpcCombatRuntimeState& State = GetNpcCombatState(this);
	FSpaceFightActs& Mine = State.Acts;
	FSpaceCoverMind& Mind = State.Cover;
	using EPhase = FSpaceCoverMind::EPhase;
	const double Now = GetWorld()->GetTimeSeconds();
	if (!Body || !bIsMetaHumanBody) { return; }
	if (!Mine.Throwing())
	{
		Mine.ThrowNext -= Dt;
		FSpaceFightThrow::Clip(FSpaceFightThrow::Over); FSpaceFightThrow::Clip(FSpaceFightThrow::Toss); // (have them loaded)
		if (Mine.Charges <= 0 || Mine.ThrowNext > 0. || !Target) { if (Mine.Charges <= 0 && Mine.ThrowNext <= 0.) { SpaceFightWhy::Note(TEXT("throw"), TEXT("no charge to throw")); Mine.ThrowNext = SpaceFightWhy::Book().bOn ? .7 : Mine.ThrowNext; } return; }
		Mine.ThrowNext = .5+.4*Chance();
		// Somebody who has gone to ground, for whom there is no other answer. Standing clear of what they are behind themselves, to have the arm free.
		const ASpaceNpc* Dug = Cast<ASpaceNpc>(Target);
		const FSpaceCoverMind* Hidden = Dug ? Dug->CoverMind() : nullptr;
		const bool bDug = Dug ? Hidden && Hidden->On() && Hidden->PhaseFor+Hidden->Weight > 1. : LostFor > 1.5;
		const FVector Them = Dug ? Dug->FloorAt : LastSeenCm;
		const double Far = FVector::Dist(Them, FloorAt);
		const bool bFree = (Mind.Phase == EPhase::Hold && Mind.Out < .02 && Mind.PhaseFor > .4) || (Mind.Phase == EPhase::Open && Mind.PhaseFor > .8);
		if (!bDug || !bFree || Far < 750. || Far > 2300. || MoodFor < 5. || Mind.Stress > .6 || ReloadFor > 0. || Mine.ReelFor > 0. || Mine.Showing())
		{
			SpaceFightWhy::First(TEXT("throw"), {{!bDug, TEXT("their mark was not dug in"), 0.}, {!bFree, TEXT("not standing free to throw"), 0.}, {Far < 750., TEXT("too near (cm, 750 is the least)"), Far}, {Far > 2300., TEXT("too far (cm, 2300 is the most)"), Far}, {MoodFor < 5., TEXT("fight too young (s, 5 is the least)"), MoodFor}, {Mind.Stress > .6, TEXT("under too much fire (stress, .6 is the most)"), Mind.Stress}, {true, TEXT("hands busy"), 0.}});
			return;
		}
		// Not onto their own people.
		for (AActor* Each : Everyone(GetWorld()))
		{
			const ASpaceNpc* Friend = Cast<ASpaceNpc>(Each);
			if (Friend && Friend->Side() == Side() && !Friend->IsDead() && FVector::Dist(Friend->FloorAt, Them) < SpaceFightCharge::ReachCm+120.) { SpaceFightWhy::Note(TEXT("throw"), TEXT("one of their own too close to it")); return; }
			if (Friend && Friend->Side() != Side() && !Friend->IsFighter() && !Friend->IsDead() && Mine.bDrilled && FVector::Dist(Friend->FloorAt, Them) < SpaceFightCharge::ReachCm) { return; }
		}
		// (Behind them or beside, where what they are behind is no help; short of it as likely as not.)
		FVector Aim = Them+(Hidden && Hidden->On() ? Hidden->Spot.Normal*(60.+90.*Chance()) : FVector::ZeroVector)+(Up^FVector::VectorPlaneProject(Them-FloorAt, Up).GetSafeNormal())*(Chance()-.5)*150.;
		FVector Floor;
		if (FloorUnder(Aim, Floor)) { Aim = Floor; }
		const FVector From = FloorAt+Up*(Mind.Spot.bLow && Mind.On() ? 150. : 175.);
		if (!SpaceFightCharge::CanReach(*GetWorld(), From, Aim, Up, FightGravity(*this), Mine.Loft)) { SpaceFightWhy::Note(TEXT("throw"), TEXT("no clear way through the air"), Far); Mine.ThrowNext = 2.; return; }
		if (!SpaceFightSquad::AskThrow(Side(), Now, Mine.bWild ? 9. : 13.)) { SpaceFightWhy::Note(TEXT("throw"), TEXT("their side threw one a moment ago")); return; }
		Mine.ThrowCm = Aim;
		Mine.bWantThrow = true;
		Mine.Turning = 0.;
		--Mine.Charges;
		if (Mind.On()) { Mind.bOver = Mind.Spot.bOver; Mind.Bursts = 1; Mind.BlockedFor = Mind.LookedFor = 0.; Mind.To(EPhase::Out); }
		return;
	}
	if (Mine.bWantThrow)
	{
		// Up over it or out past the end of it first. Beaten back in, they think better of it.
		const bool bClear = Mind.Phase == EPhase::Open || (Mind.Phase == EPhase::Out && Mind.Out > .97);
		if (Mind.Phase != EPhase::Open && Mind.Phase != EPhase::Out) { Mine.bWantThrow = false; ++Mine.Charges; Mine.ThrowNext = 3.; return; }
		if (SpaceFightTurn::Vain(Mine.Turning, TEXT("throw"))) { Mine.bWantThrow = false; ++Mine.Charges; Mine.ThrowNext = 4.; return; }
		if (!bClear || BurstLeft > 0 || !SpaceFightTurn::Faces(Facing, Mine.ThrowCm-FloorAt, Up, Mine.Turning, Dt)) { return; }
		Mine.InHand = SpaceFightCharge::Take(*this);
		Mine.bWantThrow = false;
		if (!Mine.InHand) { return; }
		Mine.ThrowFor = 0.;
		Mine.bAway = false;
		// The whole body where there is room for it: overarm with a step, or the short one from low, never the same twice running. From behind something
		// the feet and the hips are where the cover has them, and the trunk and the arm do it.
		using EKind = FSpaceFightThrow::EKind;
		const FVector Goes = FVector::VectorPlaneProject(Mine.ThrowCm-FloorAt, Up).GetSafeNormal(UE_SMALL_NUMBER, Facing);
		const bool bOpen = Mind.Phase == EPhase::Open && Mind.Weight < .02 && Crouch < .3 && Mine.Prone < .02;
		const auto Room = [&]()
		{
			FCollisionQueryParams Query(FName(TEXT("ThrowRoom")), false, this);
			for (AActor* Each : Everyone(GetWorld())) { if (Each != Target) { Query.AddIgnoredActor(Each); } }
			FHitResult Hit;
			return !GetWorld()->SweepSingleByChannel(Hit, FloorAt-Goes*35.+Up*95., FloorAt+Goes*75.+Up*95., FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(34.f), Query) && OffFallen(GetWorld(), FloorAt+Goes*30., Up, 60., this, nullptr).IsZero();
		};
		const bool bOver = FSpaceFightThrow::Clip(EKind::Over) && Mine.LastThrow != EKind::Over && bOpen && Room();
		Mine.ThrowKind = bOver ? EKind::Over : !FSpaceFightThrow::Clip(EKind::Toss) ? EKind::None : bOpen ? EKind::Toss : EKind::TossArm;
		Mine.LastThrow = Mine.ThrowKind;
		Mine.WasSpeed = 0.;
		Mine.HandWas = FVector::ZeroVector;
		Say(Chance() < .5 ? TEXT("Charge out!") : TEXT("Heads down, throwing!"), 4000.);
	}
	Mine.ThrowFor += Dt;
	const FSpaceFightThrow::FBeats Film = FSpaceFightThrow::Beats(Mine.ThrowKind);
	const bool bFilm = Mine.ThrowKind != FSpaceFightThrow::None;
	if (Mine.ThrowKind == FSpaceFightThrow::Over && Mind.Phase == EPhase::Open)
	{
		// The step they make in it is a step on the ground.
		if (const UAnimSequence* Clip = FSpaceFightThrow::Clip(Mine.ThrowKind))
		{
			const auto At = [&](const double T) { return FMath::Clamp(Film.From+T*Film.Rate, 0., static_cast<double>(Clip->GetPlayLength())); };
			const FVector Moved = Clip->ExtractRootMotionFromRange(At(Mine.ThrowFor-Dt), At(Mine.ThrowFor), FAnimExtractContext(0., true)).GetLocation();
			const FVector Went = Facing*Moved.Y-(Up^Facing)*Moved.X;
			FVector Floor;
			FHitResult Hit;
			FCollisionQueryParams Query(FName(TEXT("ThrowStep")), false, this);
			Query.AddIgnoredActors(Everyone(GetWorld()));
			if (FloorUnder(FloorAt+Went, Floor) && FMath::Abs((Floor-FloorAt) | Up) < 12. && (Went.Size() < .05 || !GetWorld()->SweepSingleByChannel(Hit, FloorAt+Up*90., FloorAt+Went.GetSafeNormal()*30.+Up*90., FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(22.f), Query))) { FloorAt = Floor; }
		}
	}
	if (!Mine.bAway)
	{
		// Gone when the hand is at its fastest on the way forward.
		const FVector Hand = Body->GetSocketLocation(TEXT("hand_l"));
		const FVector Way = FVector::VectorPlaneProject(Mine.ThrowCm-FloorAt, Up).GetSafeNormal();
		const double Speed = Mine.HandWas.IsZero() || Dt <= 0. ? 0. : ((Hand-Mine.HandWas) | (Way+Up*.3))/Dt;
		Mine.HandWas = Hand;
		const bool bPast = Mine.ThrowFor > .8 && Mine.WasSpeed > 260. && Speed < Mine.WasSpeed;
		Mine.WasSpeed = Speed;
		if (bFilm ? Mine.ThrowFor >= Film.Goes : bPast || Mine.ThrowFor > 1.15)
		{
			SpaceFightCharge::Throw(Mine.InHand, Mine.ThrowCm, Up, FightGravity(*this), Mine.Loft);
			Mine.bAway = true;
			Mine.InHand = 0;
			Mine.Seen |= FSpaceFightActs::Threw;
		}
	}
	if (Mine.ThrowFor > (bFilm ? Film.Ends : 1.5))
	{
		Mine.ThrowFor = -1.;
		Mine.ThrowKind = 0;
		Mine.ThrowNext = 6.+6.*Chance();
		if (Mind.Phase == EPhase::Out) { Mind.Bursts = 0; }
	}
}

/** One of those has come down near them. True while they are doing something about it. */
bool ASpaceNpc::TickDodge(const double Dt)
{
	FNpcCombatRuntimeState& State = GetNpcCombatState(this);
	FSpaceFightActs& Mine = State.Acts;
	SpaceFightCharge::FNear Near;
	const bool bNear = SpaceFightCharge::Nearest(*GetWorld(), GetActorLocation()+Up*20., 640., Near);
	// (Up first: whoever lies there gets less far by then, and with too little time left stays flat.)
	static const bool bPriorUpFirst = FParse::Param(FCommandLine::Get(), TEXT("PriorUpFirst"));
	const double Rising = bPriorUpFirst ? 0. : FMath::Max(0., Mine.Prone-.3)/1.35;
	if (Mine.RunFor <= 0. && Mine.DuckFor <= 0.)
	{
		if (!bNear) { Mine.Known = 0; return false; }
		if (Mine.Known != Near.Id)
		{
			Mine.Known = Near.Id;
			Mine.NoticeIn = FMath::Lerp(.62, .28, FMath::Clamp(Skill/4., 0., 1.))+.3*Chance();
		}
		// (Seen in the air or heard coming down; and a moment to take in what it is.)
		if ((Mine.NoticeIn -= Dt) > 0. || Near.Since < .3) { return false; }
		if (Mine.NoticeIn < -90.) { return false; }
		Mine.NoticeIn = -100.;
		LetGoOfMate();
		if (Chance() < .75) { Say(Chance() < .5 ? TEXT("Charge! Move!") : TEXT("Get clear!"), 4000.); }
		// As far as they can be by then, best of all with something in between.
		const double Reach = FMath::Max(0., Near.Left-.25-Rising)*RunCm*.8;
		double Best = -1.e9;
		FCollisionQueryParams Query(FName(TEXT("FightDodge")), false, this);
		Query.AddIgnoredActors(Everyone(GetWorld()));
		const FVector Away = FVector::VectorPlaneProject(FloorAt-Near.AtCm, Up).GetSafeNormal(UE_SMALL_NUMBER, Facing);
		for (int32 I = 0; I < 14 && Reach > 130.; ++I)
		{
			const double Turn = (I%7-3)*.42, Far = FMath::Min(Reach, 640.)*(I < 7 ? 1. : .6);
			FVector Floor;
			FHitResult Hit;
			if (!FloorUnder(FloorAt+FQuat(Up, Turn).RotateVector(Away)*Far, Floor) || FMath::Abs((Floor-FloorAt) | Up) > 120.) { continue; }
			if (GetWorld()->SweepSingleByChannel(Hit, FloorAt+Up*92.+Away*4., Floor+Up*92., FRotationMatrix::MakeFromZ(Up).ToQuat(), ECC_Visibility, FCollisionShape::MakeCapsule(24.f, 58.f), Query)) { continue; }
			const bool bBehind = GetWorld()->LineTraceSingleByChannel(Hit, Near.AtCm+Up*22., Floor+Up*60., ECC_Visibility, Query);
			const double Score = FVector::Dist(Floor, Near.AtCm)/100.+(bBehind ? 5. : 0.)-FMath::Abs(Turn)*.4+Chance()*.6;
			if (Score > Best) { Best = Score; Mine.RunCm = Floor; }
		}
		if (Best > -1.e8 && Reach > 130.) { LeaveCover(); Mine.RunFor = FMath::Max(.6, Near.Left+.1); Mine.Pace = 60.; Mine.Seen |= FSpaceFightActs::RanFrom; }
		else { Mine.DuckFor = FMath::Max(.5, Near.Left+.45); Mine.Seen |= FSpaceFightActs::Ducked; }
	}
	MoveDir = FVector::ZeroVector;
	double Speed = 0.;
	const bool bArmed = bFighter && GunBite > 0.;
	const FVector From = bNear ? Near.AtCm : GetNpcCombatState(this).Cover.MissFromCm;
	if (Mine.RunFor > 0.)
	{
		Mine.RunFor -= Dt;
		const FVector Gap = FVector::VectorPlaneProject(Mine.RunCm-FloorAt, Up);
		Mine.Pace = FMath::FInterpConstantTo(Mine.Pace, FMath::Min(RunCm*1.15, FMath::Sqrt(2.*700.*FMath::Max(Gap.Size()-5., 0.))+30.), Dt, 950.);
		if (Rising > 0.) { Mine.Pace = FMath::Min(Mine.Pace, 60.); }
		Speed = FMath::Min(Mine.Pace*(1.-.45*FMath::Max(Mine.Leg[0], Mine.Leg[1])), Gap.Size()/FMath::Max(Dt, .001));
		if (Gap.Size() > 8. && Strides(Gap.GetSafeNormal(), Gap, Gap.Size(), RunCm*1.12, Gap.GetSafeNormal(), FVector::ZeroVector, Mine.Pace, Dt) != EStrode::No) { Speed = Mine.Pace; if (Mine.RunFor <= 0.) { Mine.DuckFor = .6; } }
		else if (Gap.Size() < 8. || !Advance(Gap, Speed, Dt, true)) { Speed = 0.; Mine.DuckFor = FMath::Max(.7, bNear ? Near.Left+.4 : .5); Mine.RunFor = 0.; }
		else if (Mine.RunFor <= 0.) { Mine.DuckFor = .6; }
	}
	else { Mine.DuckFor -= Dt; }
	Crouch = FMath::FInterpConstantTo(Crouch, Mine.DuckFor > 0. ? 1. : 0., Dt, 4.5);
	State.bBoundingToCover = State.bUseJogSprintDb = Speed > 260.;
	const FVector Look = Speed > 0. ? MoveDir : -(From-FloorAt); // (their back to it)
	Present(Dt, Speed, MoveDir, Look.IsNearlyZero() ? Facing : Look, bArmed);
	if (Mine.RunFor <= 0. && Mine.DuckFor <= 0.) { State.Cover.PlanIn = 0.; }
	return true;
}

// --- over something low ---------------------------------------------------------------------------------

bool ASpaceNpc::BeginVault(const FVector& WayCm, const double Speed)
{
	FSpaceFightActs& Mine = Acts();
	if (!bIsMetaHumanBody || Mine.Vaulting() || Mine.Leg[0]+Mine.Leg[1] > .3) { return false; }
	FSpaceTraversalProbeParams Ask;
	Ask.ActorFeetLocationCm = FloorAt;
	Ask.ForwardDir = FVector::VectorPlaneProject(WayCm, Up).GetSafeNormal();
	Ask.UpVector = Up;
	Ask.ApproachSpeedCmS = static_cast<float>(Speed);
	Ask.MaxProbeDistanceCm = SpaceTraversalConstants::DefaultMaxProbeDistanceCm;
	Ask.CapsuleRadiusCm = 26.f;
	const FSpaceTraversalProbeResult Found = FSpaceTraversalProber::ProbeWorld(GetWorld(), Ask, this);
	if (!Found.bValid || (Found.Action != ESpaceTraversalAction::VaultCover && Found.Action != ESpaceTraversalAction::HurdleLow)) { return false; }
	static const bool bPriorVault = FParse::Param(FCommandLine::Get(), TEXT("PriorVault"));
	if (!bPriorVault)
	{
		auto& Over = Mine.Over;
		Over = {};
		Over.From = FloorAt;
		Over.Way = Ask.ForwardDir;
		Over.Top = Found.ObstacleHeightCm;
		Over.Front = FMath::Max(20., (Found.FrontLedgePoint-FloorAt) | Over.Way);
		Over.Back = FMath::Max(Over.Front+8., Found.bHasBackEdge ? (Found.BackLedgePoint-FloorAt) | Over.Way : Over.Front+Found.ObstacleDepthCm);
		// (Far enough beyond it for the second leg to come through behind them.)
		Over.Long = FMath::Max((Found.LandingPoint-FloorAt) | Over.Way, Over.Back+62.);
		if (!FloorUnder(FloorAt+Over.Way*Over.Long, Over.To) || FMath::Abs((Over.To-FloorAt) | Up) > 45.) { return false; }
		Over.Secs = FMath::Clamp(Over.Long/FMath::Clamp(Speed*.70, 180., 235.), .70, 1.25);
		Over.bOn = true;
		Mine.Seen |= FSpaceFightActs::Vaulted;
		return true;
	}
	FSpaceTraversalStartParams Go;
	Go.StartLocationCm = FloorAt;
	Go.StartRotation = FRotationMatrix::MakeFromZX(Up, Ask.ForwardDir).Rotator();
	Go.ApproachSpeedCmS = Ask.ApproachSpeedCmS;
	Go.Probe = Found;
	Go.Style = ESpaceTraversalStyle::Neutral;
	Go.bUseV2Variant = Found.ObstacleHeightCm >= SpaceTraversalConstants::HurdleTallVariantHeightCm;
	if (!Mine.Vault.StartTraversal(Go)) { return false; }
	Mine.Seen |= FSpaceFightActs::Vaulted;
	return true;
}

bool ASpaceNpc::TickVault(const double Dt)
{
	FSpaceFightActs& Mine = Acts();
	if (Mine.Over.bOn)
	{
		auto& Over = Mine.Over;
		Over.For += Dt;
		const double U = FMath::Clamp(Over.For/Over.Secs, 0., 1.);
		// On at much the same pace all the way: it is the run that carries them over.
		FloorAt = FMath::Lerp(Over.From, Over.To, U);
		MoveDir = Over.Way;
		const double Speed = Over.Long/Over.Secs;
		Mine.Body.Over = FMath::SmoothStep(0., .13, U)*(1.-FMath::SmoothStep(.86, 1., U));
		static const bool bPriorLegs = FParse::Param(FCommandLine::Get(), TEXT("PriorOverLegs"));
		Mine.Body.OverLegs = bPriorLegs ? 0. : FMath::SmoothStep(0., .13, U);
		Mine.Body.OverAt = U;
		Mine.Body.OverGone = Over.Long*U;
		Mine.Body.OverFront = Over.Front; Mine.Body.OverBack = Over.Back; Mine.Body.OverLong = Over.Long; Mine.Body.OverTop = Over.Top; Mine.Body.OverWay = Over.Way;
		GetNpcCombatState(this).Cover.Speed = Speed;
		Crouch = FMath::FInterpConstantTo(Crouch, 0., Dt, 5.);
		if (U >= 1.) { Over.bOn = false; Mine.Body.Over = 0.; FloorAt = Over.To; PutBy = TEXT("going over something"); }
		Present(Dt, Speed, MoveDir, Over.Way, true);
		return true;
	}
	if (!Mine.Vault.IsActive()) { return false; }
	USpaceAnimInstance* Pose = Cast<USpaceAnimInstance>(Body->GetAnimInstance());
	const FSpaceTraversalAnimSnapshot Now = Mine.Vault.Tick(static_cast<float>(Dt));
	const FVector Was = FloorAt;
	FloorAt = Now.WarpedActorLocationCm;
	MoveDir = FVector::VectorPlaneProject(FloorAt-Was, Up).GetSafeNormal(UE_SMALL_NUMBER, Facing);
	Facing = FVector::VectorPlaneProject(Now.WarpedActorRotation.Vector(), Up).GetSafeNormal(UE_SMALL_NUMBER, Facing);
	GetNpcCombatState(this).Cover.Speed = Now.bCompleted ? Now.ExitSpeedCmS : 250.;
	SetActorLocationAndRotation(FloorAt+Up*(90.*FMath::Max(GetActorScale3D().Z, .5)), FRotationMatrix::MakeFromZX(Up, Facing).ToQuat());
	ShapeBehindCover(false);
	if (Pose)
	{
		Pose->GroundVelocity = FVector2D::ZeroVector;
		Pose->SetTraversalSnapshot(Now.bCompleted ? FSpaceTraversalAnimSnapshot() : Now);
		Pose->AimDirectionWorld = FVector::ZeroVector;
		Pose->Stance = ESpaceStance::Unarmed;
	}
	if (Now.bCompleted || !Mine.Vault.IsActive())
	{
		FVector Floor;
		if (FloorUnder(FloorAt, Floor)) { FloorAt = Floor; }
		PutBy = TEXT("a filmed vault");
		if (Pose) { Pose->SetTraversalSnapshot(FSpaceTraversalAnimSnapshot()); }
	}
	return true;
}

// --- all of it together, before the fight from cover ----------------------------------------------------

/**
 * Shot at from far off with nothing to get behind: down flat, and shooting from there. A small mark is hard to hit; but it takes a second to
 * be up again, so nobody does it with somebody close by, and not for long. Which of them think of it is a matter of patience.
 */
void ASpaceNpc::TickProne(const double Dt, AActor* Target)
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorProne"));
	FNpcCombatRuntimeState& State = GetNpcCombatState(this);
	FSpaceFightActs& Mine = State.Acts;
	const FSpaceCoverMind& Mind = State.Cover;
	const double Now = GetWorld()->GetTimeSeconds();
	const bool bRuns = Mine.RunFor > 0. || Mine.Help != FSpaceFightActs::EHelp::None || Mine.After != FSpaceFightActs::EAfter::None || Mood != EMood::Fight;
	const double Far = Target ? FVector::Dist(Target->GetActorLocation(), GetActorLocation()) : 0.;
	if (Mine.bProne)
	{
		Mine.ProneFor += Dt;
		if (bRuns || !Target || Far < 900. || Mind.Phase != FSpaceCoverMind::EPhase::Open || Mine.ProneFor > 7.+5.*Mind.Patience) { Mine.bProne = false; Mine.ProneNext = Now+6.+6.*Chance(); }
	}
	else if (!bPrior && bIsMetaHumanBody && !bRuns && Target && Mind.Phase == FSpaceCoverMind::EPhase::Open && Mind.PhaseFor > .7 && Mind.Speed < 12. && Far > 1300. && Far < GunReach && bSeesFoe
		&& Now > Mine.ProneNext && ReloadFor <= 0. && !Mine.bFloored && !Mine.Throwing() && !Mine.Vaulting() && BurstLeft <= 0)
	{
		Mine.ProneNext = Now+1.2;
		const double Leg = FMath::Max(Mine.Leg[0], Mine.Leg[1]);
		// (Shot at, or one of those who like to take their time over it, or with a leg that will not get them anywhere.)
		const double Bare = FSpaceFightActs::More() && Now-Mine.BareAt < 4. ? .45 : 0.;
		if (Bare+.55*Mind.Patience+.8*Mind.Stress+.5*Leg < .42+.25*Mind.Bold) { SpaceFightWhy::Note(TEXT("lie down"), TEXT("not in their nature just now (short by)"), .42+.25*Mind.Bold-(.55*Mind.Patience+.8*Mind.Stress+.5*Leg)); return; }
		// Somewhere to lie: level, and nothing in the way of the legs.
		FVector Back, Front;
		if (!FloorUnder(FloorAt-Facing*95., Back) || !FloorUnder(FloorAt+Facing*60., Front) || FMath::Abs((Back-FloorAt) | Up) > 9. || FMath::Abs((Front-FloorAt) | Up) > 9.) { SpaceFightWhy::Note(TEXT("lie down"), TEXT("ground not level")); return; }
		FCollisionQueryParams Query(FName(TEXT("FightProne")), false, this);
		FHitResult Hit;
		if (GetWorld()->SweepSingleByChannel(Hit, FloorAt+Up*32.+Facing*70., FloorAt+Up*32.-Facing*120., FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(22.f), Query)) { SpaceFightWhy::Note(TEXT("lie down"), TEXT("no room to lie")); return; }
		// And a shot from down there.
		if (GetWorld()->LineTraceSingleByChannel(Hit, FloorAt+Up*42.+Facing*90., Target->GetActorLocation()+Up*20., ECC_Visibility, Query) && Hit.GetActor() != Target && FVector::Dist(Hit.ImpactPoint, Target->GetActorLocation()) > 260.) { SpaceFightWhy::Note(TEXT("lie down"), TEXT("no shot from down there")); return; }
		Mine.bProne = true;
		Mine.ProneFor = 0.;
		Mine.Seen |= FSpaceFightActs::LayDown;
	}
	else if (SpaceFightWhy::Book().bOn && bIsMetaHumanBody && !bRuns && Target && Now > Mine.ProneNext)
	{
		SpaceFightWhy::First(TEXT("lie down"), {{Mind.Phase != FSpaceCoverMind::EPhase::Open, TEXT("behind something, or on the way there"), 0.}, {Far <= 1300., TEXT("too near (cm, 1300 is the least)"), Far}, {Far >= GunReach, TEXT("too far for the weapon (cm)"), Far}, {!bSeesFoe, TEXT("did not see them"), 0.},
			{Mind.PhaseFor <= .7, TEXT("only just come into the open (s, .7 is the least)"), Mind.PhaseFor}, {Mind.Speed >= 12., TEXT("moving"), Mind.Speed}, {true, TEXT("busy with the weapon"), 0.}});
	}
	static const bool bPriorProneUp = FParse::Param(FCommandLine::Get(), TEXT("PriorProneUp"));
	static const bool bPriorUpFirst = FParse::Param(FCommandLine::Get(), TEXT("PriorUpFirst")); // (in half a second nobody is up, whatever lies there)
	Mine.ProneFrame = GFrameCounter;
	Mine.Prone = FMath::FInterpConstantTo(Mine.Prone, Mine.bProne ? 1. : 0., Dt, Mine.bProne ? .95 : Mine.RunFor > 0. ? (bPriorUpFirst ? 1.9 : 1.35) : bPriorProneUp ? .85 : .70);
}

/** True when something has the whole of them this frame, and the fight has to wait. */
bool ASpaceNpc::TickFightActs(const double Took, AActor* Target)
{
	const FSpaceFightCost::FScope Cost(FSpaceFightCost::Acts);
	if (!FightActsOn() || Berth) { return false; }
	const double Dt = FMath::Min(Took, .05);
	FNpcCombatRuntimeState& State = GetNpcCombatState(this);
	FSpaceFightActs& Mine = State.Acts;
	FSpaceCoverMind& Mind = State.Cover;
	const bool bWildSide = RawRole == TEXT("raider") || bLeavesWhenBroken || SideCache == static_cast<int32>(ESpaceFaction::Kites);
	FSpaceFightFall::Ready(); // (have them loaded)
	TickSwap(Dt);
	TickProne(Dt, Target);
	KnowFighter(State, AppearanceSeed+static_cast<uint32>(PersonId), !bWildSide && (RawRole == TEXT("guard") || bCrew || Skill >= 2), bWildSide);
	if (TickFloored(Dt)) { return true; }
	if (TickVault(Dt)) { return true; }
	if (TickDodge(Dt)) { return true; }
	// (The moment it is lost is when they are hit. Asked a second later, they were dead.)
	if (Target && ShouldYield(Target)) { LeaveCover(); Mine.ReelFor = 0.; GiveUpArms(); return true; }
	// A charge a few steps off rocks whoever is up and not behind anything, though none of it struck them; going over something they feel it as they land.
	// (It went off at somebody's heels, with the block between, as they came down from it, and they ran on as if nothing had happened.)
	static const bool bPriorRocked = FParse::Param(FCommandLine::Get(), TEXT("PriorRocked"));
	if (Mine.RockHard > 0.)
	{
		const double Since = GetWorld()->GetTimeSeconds()-Mine.RockAt;
		if (!bPriorRocked && bIsMetaHumanBody && Mine.RockHard > .52 && Since < .9 && Mine.ReelFor <= 0. && Mine.Prone < .1 && Mine.Help == FSpaceFightActs::EHelp::None && !Mine.bSliding && !(Mind.On() && Mind.Out < .4))
		{
			const double Near = FMath::Clamp((Mine.RockHard-.52)/.4, 0., 1.);
			const FVector Off = FVector::VectorPlaneProject(FloorAt-Mine.RockCm, Up).GetSafeNormal(UE_SMALL_NUMBER, -Facing);
			Mine.Shove = Off*FMath::Lerp(95., 185., Near);
			Mine.ReelFor = .42+.25*Near+.12*Chance();
			Mine.bToKnee = false;
			++Mine.Body.Hits;
			Mine.Body.Part = SpaceFightBody::EPart::Chest;
			Mine.Body.Way = Off;
			Mine.Body.Hard = .35+.45*Near;
		}
		if (Since >= .9 || Mine.ReelFor > 0.) { Mine.RockHard = 0.; }
	}
	if (Mine.ReelFor > 0.)
	{
		Mine.ReelFor -= Dt;
		// Driven back they catch themselves in a step or two, whichever way it goes, as somebody does who is stopped short.
		Mind.Steps.Look(StepsAs(), Dt);
		if (!Mine.bReels) { Mine.bReels = true; Mind.Steps.Drop(); if (!Mind.On() && Mind.Weight < .3 && Crouch < .15) { Mind.Steps.Stops(Facing, Mine.Shove*.40, Facing, Mine.Shove.Size(), StepsAs(), 60.); } }
		FVector Caught = FVector::ZeroVector;
		if (Mind.Steps.Stopping() && Mind.Steps.Goes(Facing, Facing, Facing, StepsAs(), Dt, Caught)) { Mine.Shove = Caught/FMath::Max(Dt, .001); if (Mind.Steps.Stopping()) { Mine.ReelFor = FMath::Max(Mine.ReelFor, .05); } }
		else { Mine.Shove *= FMath::Exp(-3.2*Dt); }
		const double Speed = Mine.Shove.Size();
		MoveDir = FVector::ZeroVector;
		const bool bWent = Speed > (Mind.Steps.Owns() ? 1. : 20.) && Advance(Mine.Shove, Speed, Dt);
		if (!bWent && Speed > 20.) { Mind.Steps.Drop(); }
		if (Mind.On()) { LeaveCover(); }
		BurstLeft = 0;
		Mind.PlanIn = FMath::Min(Mind.PlanIn, .1);
		Present(Dt, bWent ? Speed : 0., bWent ? Mine.Shove : FVector::ZeroVector, Target ? Target->GetActorLocation()-GetActorLocation() : Facing, GunBite > 0.);
		return true;
	}
	if (Mine.bReels && Mine.bToKnee) { Mind.bDownNow = Mind.bKnee = true; Mind.PhaseFor = FMath::Max(Mind.PhaseFor, .6); Mind.PlanIn = .5+.4*Chance(); }
	Mine.bReels = Mine.bToKnee = false;
	if (GunBite > 0. && TickStrike(Dt, Target)) { return true; }
	if (GunBite > 0. && TickHelp(Dt, Target)) { return true; }
	if (Target) { TickThrow(Dt, Target); }
	return false;
}

/** So near that a rifle is no use as one. Two people stood with the barrels in each other's faces and went on aiming. Whether they strike out or give ground
 * goes by their nerve; it lands when the hand has come as far as it goes, if the other is still there. */
/** Nobody stands two metres from somebody and aims, and nobody only walks backwards from them either: they go round them with the weapon on them, go in and
 * strike, get off, or tell somebody who has had enough to drop it. Each for a second or so, chosen by nerve and by what the other one is about. The legs are the
 * filmed walks to every side. (-PriorAtArms: always the same way, slantwise back.) */
bool ASpaceNpc::AtArms(const double Dt, AActor* Target, FVector& Goes, double& Pace, bool& bHoldsFire)
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorAtArms"));
	using EArms = FSpaceFightActs::EArms;
	FSpaceFightActs& Mine = Acts();
	if (bPrior || !Target || !FightActsOn() || !bIsMetaHumanBody) { Mine.Arms = EArms::None; return false; }
	const FSpaceCoverMind& Mind = GetNpcCombatState(this).Cover;
	ASpaceNpc* Them = Cast<ASpaceNpc>(Target);
	const FVector Gap = FVector::VectorPlaneProject((Them ? Them->FloorAt : Target->GetActorLocation()-Up*90.)-FloorAt, Up), Toward = Gap.GetSafeNormal(UE_SMALL_NUMBER, Facing), Across = Up^Toward;
	const double Far = Gap.Size();
	const auto Free = [&](const FVector& Way)
	{
		FCollisionQueryParams Query(FName(TEXT("FightAtArms")), false, this);
		Query.AddIgnoredActor(Target);
		FHitResult Hit; FVector Floor;
		return !GetWorld()->SweepSingleByChannel(Hit, FloorAt+Up*70., FloorAt+Up*70.+Way*95., FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(26.f), Query) && FloorUnder(FloorAt+Way*80., Floor) && FMath::Abs((Floor-FloorAt) | Up) < 25.
			&& OffFallen(GetWorld(), FloorAt+Way*60., Up, 55., this, nullptr).IsZero();
	};
	const bool bBusy = ReloadFor > 0. || HealFor > 0., bPistol = StepsAs().bPistol;
	const bool bTheyAre = Them && (Them->ReloadFor > 0. || Them->Mag <= 0 || Them->Acts().ReelFor > 0.);
	Mine.ArmsFor -= Dt;
	Mine.ArmsAt += Dt;
	const bool bHit = Health < Mine.ArmsHealth-1.;
	if (Mine.Arms == EArms::None || Mine.ArmsFor <= 0. || (Mine.Arms == EArms::Call && bHit) || (Mine.Arms == EArms::In && (bBusy || Far > 330.)))
	{
		const FSpaceCoverMind* Theirs = Them ? Them->CoverMind() : nullptr;
		const double Braver = Mind.Nerve-(Theirs ? Theirs->Nerve : .55);
		const bool bFirst = Mine.Arms == EArms::None;
		const EArms Was = Mine.Arms;
		if (Mine.ArmsSide == 0. || Chance() < .3) { Mine.ArmsSide = Chance() < .5 ? 1. : -1.; }
		if (!bHit && !bBusy && Them && !Them->bCrew && Far > 130. && Mine.ArmsCalled != Target && (Them->Health < Them->MaxHealth*.5 || Them->Mag <= 0) && Chance() < .3+.4*Mind.Nerve) { Mine.Arms = EArms::Call; }
		else if (!bBusy && Mine.StrikeNext < .5 && FSpaceFightSteps::StrikeReady(bPistol) && Was != EArms::In && Chance() < (bTheyAre ? .85 : FMath::Clamp(.3+.8*Braver, .08, .7)+(Mine.bWild ? .15 : 0.))) { Mine.Arms = EArms::In; }
		else if (bBusy || bHit || Mind.Stress > Mind.Nerve+.05 || (Far < 160. && Chance() < .5)) { Mine.Arms = EArms::Off; }
		else { Mine.Arms = EArms::Round; }
		if (Mine.Arms == EArms::Round && !Free(Across*Mine.ArmsSide)) { Mine.ArmsSide = -Mine.ArmsSide; if (!Free(Across*Mine.ArmsSide)) { Mine.Arms = EArms::Off; } }
		if (Mine.Arms == EArms::Off && !Free(-Toward) && !Free((-Toward+Across*Mine.ArmsSide).GetSafeNormal()))
		{
			// (Nowhere to go: past them, or at them.)
			Mine.ArmsSide = Free(Across*Mine.ArmsSide) ? Mine.ArmsSide : -Mine.ArmsSide;
			Mine.Arms = Free(Across*Mine.ArmsSide) ? EArms::Round : EArms::In;
			Mine.StrikeNext = FMath::Min(Mine.StrikeNext, .2);
		}
		Mine.ArmsFor = Mine.Arms == EArms::Call ? 1.7 : Mine.Arms == EArms::In ? 1.3 : Mine.Arms == EArms::Off ? .8+.5*Chance() : .9+.9*Chance();
		Mine.ArmsAt = bFirst ? -.12-.05*(PersonId%5) : 0.; // (not in the very frame they see them)
		Mine.ArmsHealth = Health;
		if (Mine.Arms == EArms::Call)
		{
			Mine.ArmsCalled = Target;
			static const TCHAR* Told[] = {TEXT("Drop it! Drop it now!"), TEXT("Hands! Let me see your hands!"), TEXT("It's over. Put it down.")};
			Say(Told[static_cast<int32>(Chance()*2.99)], 3000.);
			// (Whether they do is up to them.)
			if (!Them->Acts().bAskedYield && Chance() > (Theirs ? Theirs->Nerve : .5)+(Them->Health < Them->MaxHealth*.34 ? -.15 : .1)) { Them->Acts().bTold = true; }
		}
		static const TCHAR* const Names[] = {TEXT("-"), TEXT("round them"), TEXT("at them"), TEXT("off"), TEXT("told them to give up")};
		SpaceFightWhy::Note(TEXT("two steps off"), Names[static_cast<int32>(Mine.Arms)], Far);
	}
	double Want = 0.;
	switch (Mine.Arms)
	{
	case EArms::In: Goes = Toward; Want = Far > 112. ? 225. : 0.; break;
	case EArms::Off: Goes = Free(-Toward) ? (-Toward+Across*(.3*Mine.ArmsSide)).GetSafeNormal() : (-Toward*.5+Across*Mine.ArmsSide).GetSafeNormal(); Want = 175.; break;
	case EArms::Call: Goes = (Across*Mine.ArmsSide+Toward*FMath::Clamp((Far-235.)/90., -1., .5)).GetSafeNormal(); Want = Free(Goes) ? 55. : 0.; break;
	default: Goes = (Across*Mine.ArmsSide+Toward*FMath::Clamp((Far-225.)/110., -.8, .6)).GetSafeNormal(); Want = 145.; if (!Free(Goes)) { Mine.ArmsFor = 0.; } break;
	}
	if (Mine.ArmsAt < 0.) { Want = 0.; }
	Mine.ClosePace = FMath::FInterpConstantTo(Mine.ClosePace, Want, Dt, 420.);
	Pace = Mine.ClosePace;
	bHoldsFire = Mine.Arms == EArms::Call || (Mine.Arms == EArms::In && Far < 190.);
	return true;
}

bool ASpaceNpc::TickStrike(const double Dt, AActor* Target)
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorStrike"));
	FSpaceFightActs& Mine = Acts();
	FSpaceCoverMind& Mind = GetNpcCombatState(this).Cover;
	if (bPrior || !bIsMetaHumanBody || !Body) { return false; }
	Mine.StrikeNext -= Dt;
	const auto GapTo = [&](const AActor& Them) { const ASpaceNpc* Npc = Cast<ASpaceNpc>(&Them); return (Npc ? Npc->FloorAt : Them.GetActorLocation()-Up*90.)-FloorAt; };
	const auto Reach = [&]() { return (Body->GetSocketLocation(TEXT("hand_r"))-GetActorLocation()) | Facing; };
	if (Mine.StrikeFor >= 0.)
	{
		AActor* Them = Mine.StrikeAt.Get();
		const FVector Gap = Them ? FVector::VectorPlaneProject(GapTo(*Them), Up) : Facing*100.;
		FVector Step = FVector::ZeroVector;
		Mine.StrikeFor += Dt;
		if (Mine.StrikeFor > 1.6 || !Mind.Steps.Goes(Facing, Facing, Facing, StepsAs(), Dt, Step))
		{
			Mine.StrikeFor = -1.; Mine.StrikeAt = nullptr;
			Mind.Steps.Drop();
			Mind.PlanIn = 0.; // (one blow, and then they get some room: nobody stands there and trades them)
			return false;
		}
		// (Still aimed at them until it lands, as far as a waist turns in that time. And no step into them.)
		if (!Mine.bStruck)
		{
			const double Off = FMath::Atan2((Facing^Gap) | Up, Facing | Gap);
			Facing = FQuat(Up, FMath::Clamp(Off, -1.4*Dt, 1.4*Dt)).RotateVector(Facing).GetSafeNormal();
		}
		if (const double Goes = Step.Size()/FMath::Max(Dt, .001); Goes > 1. && ((Step | Gap) <= 0. || Gap.Size() > 78.)) { MoveDir = FVector::ZeroVector; Advance(Step, Goes, Dt); }
		const double Now = Reach();
		if (!Mine.bStruck && Mine.StrikeFor > .12 && (Now < Mine.StrikeOut-1.5 || Mine.StrikeFor > .7))
		{
			Mine.bStruck = true;
			ASpaceNpc* Npc = Cast<ASpaceNpc>(Them);
			if (Them && Gap.Size() < 150. && (Facing | Gap.GetSafeNormal()) > .75 && FMath::Abs(GapTo(*Them) | Up) < 60.)
			{
				const FVector At = Them->GetActorLocation()+Up*35.-Gap.GetSafeNormal()*14.;
				const bool bPistol = StepsAs().bPistol;
				if (Npc)
				{
					FSpaceFightActs& Theirs = Npc->Acts();
					if (!Npc->Acts().bFloored && !Npc->IsOutOfIt()) { Theirs.Jar += (bPistol ? .55 : .8)+.5*Chance(); }
					Npc->TakeHit(bPistol ? 7. : 11., At, this); // (goes on from there: driven back, or down)
					static const bool bPriorBlow = FParse::Param(FCommandLine::Get(), TEXT("PriorBlow"));
					if (!bPriorBlow && !Theirs.bFloored && !Npc->IsOutOfIt())
					{
						// (Always a step or two back, and no shot until the weapon is where it was.)
						++Theirs.Body.Blows;
						Theirs.Body.BlowWay = Gap.GetSafeNormal();
						if (Theirs.ReelFor <= 0.) { Theirs.bReels = false; }
						Theirs.Shove = Gap.GetSafeNormal()*(bPistol ? 175. : 215.);
						Theirs.ReelFor = FMath::Max(Theirs.ReelFor, .75);
						Theirs.StrikeNext = FMath::Max(Theirs.StrikeNext, 1.1);
						Theirs.StrikeFor = -1.;
					}
				}
				else if (ASpaceCharacter* Who = Cast<ASpaceCharacter>(Them)) { Who->TakeHit(bPistol ? 6. : 10., At, this); }
			}
		}
		Mine.StrikeOut = FMath::Max(Mine.StrikeOut, Now);
		BurstLeft = 0;
		PoseEveryFrame(true);
		Present(Dt, 0., FVector::ZeroVector, Gap, bGunShown);
		return true;
	}
	if (!Target || !bSeesFoe) { return false; }
	const FVector Whole = GapTo(*Target), Gap = FVector::VectorPlaneProject(Whole, Up);
	const double Far = Gap.Size();
	const bool bPistol = StepsAs().bPistol;
	if (Far > 400. || FMath::Abs(Whole | Up) > 45.) { return false; }
	const bool bReady = FSpaceFightSteps::StrikeReady(bPistol);
	const ASpaceNpc* Npc = Cast<ASpaceNpc>(Target);
	// Nobody stands and aims at somebody a metre off: whoever does not strike goes back a step or two, wherever there is room.
	Mine.GroundNext -= Dt;
	const auto GivesGround = [&]()
	{
		// (Two metres off is still no distance to stand and aim at somebody from, as two of them did for a second and a half: on back, until there is room or a wall.)
		static const bool bPriorGround = FParse::Param(FCommandLine::Get(), TEXT("PriorGivesGround")), bPriorOff = FParse::Param(FCommandLine::Get(), TEXT("PriorClearsOff"));
		if (bPriorGround || Far > (bPriorOff ? 165. : 235.) || Mine.GroundNext > 0. || Mine.ReelFor > 0. || Mind.Weight > .3 || Crouch > .4 || (Npc && (Npc->IsOutOfIt() || Npc->HasGivenUp() || Npc->Acts().bFloored || Npc->Acts().ReelFor > 0.))) { return false; }
		FCollisionQueryParams Query(FName(TEXT("FightGround")), false, this);
		const FVector Off = -Gap.GetSafeNormal(UE_SMALL_NUMBER, Facing);
		for (const double Turn : {0., .6, -.6, 1.15, -1.15})
		{
			const FVector Way = FQuat(Up, Turn).RotateVector(Off);
			FHitResult Hit;
			FVector Floor;
			if (GetWorld()->SweepSingleByChannel(Hit, FloorAt+Up*70., FloorAt+Up*70.+Way*135., FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(26.f), Query) || !FloorUnder(FloorAt+Way*110., Floor) || FMath::Abs((Floor-FloorAt) | Up) > 25.) { continue; }
			Mine.GroundNext = bPriorOff ? 1.5+.6*Chance() : .85+.25*Chance();
			Mine.bReels = false;
			Mine.Shove = Way*190.;
			Mine.ReelFor = .7;
			return true;
		}
		Mine.GroundNext = .4;
		if (!bPriorOff && bGunShown && !Mind.On()) { Mine.StrikeNext = FMath::Min(Mine.StrikeNext, .15); Mind.PlanIn = 0.; } // (nowhere to go: then it is that)
		return false;
	};
	static const bool bPriorArms = FParse::Param(FCommandLine::Get(), TEXT("PriorAtArms"));
	const bool bGoesIn = !bPriorArms && Mine.Arms == FSpaceFightActs::EArms::In && Mine.ArmsFor > 0.;
	if (Far > 128.) { if (bPriorArms || Mind.On()) { GivesGround(); } return false; }
	const TCHAR* Not = !bReady ? TEXT("not loaded yet") : Mine.StrikeNext > 0. ? TEXT("just did, or thought better of it") : (Facing | Gap.GetSafeNormal()) < .7 ? TEXT("not facing them yet")
		: Npc && (Npc->Acts().bFloored || Npc->IsOutOfIt() || Npc->HasGivenUp()) ? TEXT("they are down, or have given up") : Npc && Npc->Acts().StrikeFor >= 0. && !Npc->Acts().bStruck ? TEXT("they are being struck at themself")
		: !bGunShown || Crouch > .3 ? TEXT("on a knee, or nothing in hand") : Mind.Steps.Playing() && !Mind.Steps.Stopping() ? TEXT("in the middle of a step") : nullptr;
	if (Not) { SpaceFightWhy::Note(TEXT("strike out"), Not, Far); if (!bGoesIn) { GivesGround(); } return false; }
	// (What they are behind is no good to them any more.)
	if (Mind.On()) { LeaveCover(); Mind.PlanIn = .5; }
	if (Mind.Weight > .3) { return false; }
	// (Never two of them at one person at once.)
	for (AActor* Each : Everyone(GetWorld()))
	{
		const ASpaceNpc* Other = Cast<ASpaceNpc>(Each);
		if (Other && Other != this && Other->Acts().StrikeFor >= 0. && Other->Acts().StrikeAt == Target) { SpaceFightWhy::Note(TEXT("strike out"), TEXT("somebody else is at them already")); return false; }
	}
	FHitResult Hit;
	FCollisionQueryParams Query(FName(TEXT("FightStrike")), false, this);
	Query.AddIgnoredActors(Everyone(GetWorld()));
	Query.AddIgnoredActor(Target);
	if (GetWorld()->LineTraceSingleByChannel(Hit, FloorAt+Up*120., FloorAt+Up*120.+Gap, ECC_Visibility, Query)) { Mine.StrikeNext = .5; return false; }
	if (!bGoesIn && Chance() > .4+.5*Mind.Nerve+(Mine.bWild ? .15 : 0.)) { Mine.StrikeNext = .8+.6*Chance(); Mind.PlanIn = 0.; SpaceFightWhy::Note(TEXT("strike out"), TEXT("would sooner give ground (nerve)"), Mind.Nerve); GivesGround(); return false; }
	Mind.Steps.Look(StepsAs(), Dt);
	if (!Mind.Steps.Strikes(StepsAs())) { return false; }
	Mine.Arms = FSpaceFightActs::EArms::None;
	Mine.StrikeAt = Target;
	Mine.StrikeFor = 0.; Mine.StrikeOut = Reach(); Mine.bStruck = false;
	Mine.StrikeNext = 2.2+1.6*Chance();
	Mine.Seen |= FSpaceFightActs::StruckOut;
	ReloadFor = 0.; BurstLeft = 0;
	return true;
}

/** On their own, badly hurt and with somebody's sights on them. */
bool ASpaceNpc::ShouldYield(const AActor* Target)
{
	FSpaceFightActs& Mine = Acts();
	const FSpaceCoverMind& Mind = GetNpcCombatState(this).Cover;
	if (Mine.bTold && !bCrew && Mine.StrikeFor < 0. && Mine.ReelFor <= 0.) { Mine.bTold = false; Mine.bAskedYield = true; return true; } // (somebody two steps off with a weapon on them has told them to)
	if (bCrew || Mine.bAskedYield || Health > MaxHealth*.34 || Mind.Stress < .35 || (!bSeesFoe && LostFor > 4.) || FVector::Dist(Target->GetActorLocation(), GetActorLocation()) > 2600.)
	{
		if (Health <= MaxHealth*.34) { SpaceFightWhy::First(TEXT("give up"), {{bCrew, TEXT("ship's crew never do"), 0.}, {Mine.bAskedYield, TEXT("asked themself already, and went on"), Mind.Nerve}, {Mind.Stress < .35, TEXT("not pressed enough (stress, .35 is the least)"), Mind.Stress}, {!bSeesFoe && LostFor > 4., TEXT("nobody in sight"), LostFor}, {true, TEXT("too far off"), 0.}}); }
		else { SpaceFightWhy::Note(TEXT("give up"), TEXT("not hurt enough (share of health, .34 is the most)"), Health/MaxHealth); }
		return false;
	}
	for (AActor* Each : Everyone(GetWorld()))
	{
		const ASpaceNpc* Friend = Cast<ASpaceNpc>(Each);
		if (Friend && Friend != this && Friend->Side() == Side() && !Friend->IsOutOfIt() && Friend->IsFighting() && FVector::Dist(Friend->FloorAt, FloorAt) < 3500.) { SpaceFightWhy::Note(TEXT("give up"), TEXT("hurt enough, but not alone"), Health/MaxHealth); return false; }
	}
	// Asked of themself once. The brave go on; so do those who have been taught to.
	Mine.bAskedYield = true;
	return Chance() > Mind.Nerve-(Mine.bWild ? .15 : 0.);
}

void ASpaceNpc::GiveUpArms()
{
	FSpaceFightActs& Mine = Acts();
	if (const UStaticMeshComponent* Held = GetHeldPropMeshComponent(); Held && Held->IsVisible() && bGunShown)
	{
		Mine.Weapon = SpaceFightCharge::Drop(*GetWorld(), *Held, Facing*70.+Up*40., Up, FightGravity(*this));
	}
	Mine.Seen |= FSpaceFightActs::GaveUp;
	ReloadFor = HealFor = 0.;
	Mine.bArmsDown = true; // (what has been seen of them is wiped by whoever asks, and with it went this: a minute on their knees, rifle in hand)
	Mine.GivenUpFor = Mine.AloneFor = Mine.GoesFor = Mine.GoesPace = 0.;
	Mine.Turning = 0.;
	Mine.YieldTo = Foe.IsValid() ? Foe->GetActorLocation() : FVector::ZeroVector;
	// (Hit on the way to a friend, they knelt there for the rest of the fight as the one who was seeing to them: nobody else came.)
	static const bool bPriorLetGo = FParse::Param(FCommandLine::Get(), TEXT("PriorYieldRoom"));
	if (!bPriorLetGo) { LetGoOfMate(); SpaceCoverSquad::MoveDone(this); Mine.KneelIn = 1.5; }
	GunBite = 0.;
	Surrender();
}

/** Given up and left alone for a quarter of a minute: they get up and go. True while they do. */
bool ASpaceNpc::WalksOff(const double Dt)
{
	FSpaceFightActs& Mine = Acts();
	const ASpaceNpc* Keeper = Mine.WatchedBy.Get();
	const ASpaceCharacter* Player = PlayerOf(GetWorld());
	bool bMinded = (Keeper && !Keeper->IsOutOfIt() && Keeper->Acts().Prisoner == this) || (Player && FVector::Dist(Player->GetActorLocation(), FloorAt) < 700.);
	static const bool bPriorMinds = FParse::Param(FCommandLine::Get(), TEXT("PriorMindsYield"));
	if (!bPriorMinds && Mine.bLetGo) { bMinded = false; }
	FVector Them = FVector::ZeroVector;
	int32 Many = 0;
	for (AActor* Each : Everyone(GetWorld()))
	{
		const ASpaceNpc* Other = Cast<ASpaceNpc>(Each);
		if (!Other || Other == this || Other->IsOutOfIt() || !Other->IsFighter() || Other->Side() == Side()) { continue; }
		const double Far = FVector::Dist(Other->FloorAt, FloorAt);
		if (Far < 6000.) { Them += Other->FloorAt; ++Many; }
		// (Near is not enough: somebody has to have an eye on them, or be shooting still.)
		bMinded |= Mine.GoesFor <= 0. && !Mine.bLetGo && Far < 900. && (bPriorMinds || Other->IsFighting());
	}
	if (Mine.GoesFor <= 0.)
	{
		Mine.AloneFor = bMinded ? 0. : Mine.AloneFor+Dt;
		if (Mine.AloneFor < (Mine.bLetGo ? 1.2 : 15.+(PersonId % 6))) { return false; }
		// Away from them, where there is a way.
		const FVector Away = FVector::VectorPlaneProject(Many ? FloorAt-Them/Many : -Facing, Up).GetSafeNormal(UE_SMALL_NUMBER, -Facing);
		Mine.GoesTo = FVector::ZeroVector;
		for (const double Turn : {0., .5, -.5, 1., -1., 1.5, -1.5})
		{
			FVector Floor;
			const FVector At = FloorAt+FQuat(Up, Turn).RotateVector(Away)*3600.;
			if (!FloorUnder(At, Floor)) { continue; }
			TArray<FVector> Leads = Site ? Site->Route(FloorAt, Floor) : TArray<FVector>();
			if (Site && Leads.IsEmpty()) { continue; }
			Mine.GoesTo = Floor;
			Mine.WayRound = MoveTemp(Leads);
			break;
		}
		if (Mine.GoesTo.IsZero()) { SpaceFightWhy::Note(TEXT("walk off"), TEXT("no way anywhere")); Mine.AloneFor = 8.; return false; }
		SpaceFightWhy::Note(TEXT("walk off"), TEXT("left alone, and went"), Mine.GivenUpFor);
		Mine.GoesPace = 0.;
	}
	else if (bMinded) { Mine.GoesFor = Mine.AloneFor = 0.; return false; } // (caught: down again)
	Mine.GoesFor += Dt;
	USpaceAnimInstance* Pose = Body ? Cast<USpaceAnimInstance>(Body->GetAnimInstance()) : nullptr;
	if (Pose) { Pose->bYielding = false; Pose->Bridge.Mood = ESpaceConversationMood::Defensive; }
	// The hands come down and they get up first; then they walk.
	if (Mine.GoesFor < 1.7) { Present(Dt, 0., FVector::ZeroVector, Facing, false); return true; }
	while (!Mine.WayRound.IsEmpty() && FVector::VectorPlaneProject(Mine.WayRound[0]-FloorAt, Up).Size() < 60.) { Mine.WayRound.RemoveAt(0); }
	const FVector Gap = FVector::VectorPlaneProject((Mine.WayRound.IsEmpty() ? Mine.GoesTo : Mine.WayRound[0])-FloorAt, Up);
	const double Unseen = FSpaceDailyLife::SeenCm(*this);
	if ((Mine.GoesFor > 14. && Unseen > 6000.) || (Unseen > 4000. && (Gap.Size() < 40. || Mine.GoesFor > 50.))) { Destroy(); return true; }
	if (Gap.Size() < 40. || Mine.GoesFor > 50.) { Mine.GoesTo = FloorAt+Facing*1500.; Mine.WayRound.Reset(); Mine.GoesFor = 2.; } // (somebody still sees them: on)
	const FVector Way = Gap.GetSafeNormal(UE_SMALL_NUMBER, Facing);
	if (!SpaceFightTurn::Faces(Facing, Way, Up, Mine.Turning, Dt) && Mine.GoesPace <= 0.) { Present(Dt, 0., FVector::ZeroVector, Way, false); return true; }
	Mine.GoesPace = FMath::FInterpConstantTo(Mine.GoesPace, 128., Dt, 190.);
	const double Speed = StepRound(Gap, Mine.GoesPace, Dt) ? Mine.GoesPace : 0.;
	if (Speed <= 0.) { Mine.GoesFor += Dt*6.; }
	Present(Dt, Speed, Speed > 0. ? Way : FVector::ZeroVector, Way, false);
	return true;
}

/** On their knees with their hands behind their head until whoever beat them has gone, or a good while. */
void ASpaceNpc::TickGivenUp(const double Dt)
{
	FSpaceFightActs& Mine = Acts();
	Mine.GivenUpFor += Dt;
	Mood = EMood::Calm;
	static const bool bPriorRushed = FParse::Param(FCommandLine::Get(), TEXT("PriorRushedYield"));
	Crouch = bPriorRushed ? 0. : FMath::FInterpConstantTo(Crouch, 0., Dt, 1.1); // (up from behind their cover with the hands, not before them)
	// (Where they stand, and at once; they turn to those they give up to while the hands go up.)
	const FVector Toward = Mine.YieldTo.IsZero() ? Facing : FVector::VectorPlaneProject(Mine.YieldTo-FloorAt, Up).GetSafeNormal(UE_SMALL_NUMBER, Facing);
	const bool bTurned = Mine.YieldTo.IsZero() || SpaceFightTurn::Faces(Facing, Toward, Up, Mine.Turning, Dt);
	if (bTurned || Mine.GivenUpFor > 1.6) { Mine.YieldTo = FVector::ZeroVector; }
	// Nobody minds them: a look about, up, and away from it all. (One knelt there alone for fifty seconds with the fight long gone elsewhere.)
	static const bool bPriorGoes = FParse::Param(FCommandLine::Get(), TEXT("PriorYieldGoes"));
	if (!bPriorGoes && WalksOff(Dt)) { return; }
	// A step clear of the wall and of whoever lies there first. (They knelt with an elbow in the one and a knee in the other.)
	FVector Aside = FVector::ZeroVector;
	if (Mine.KneelIn > 0.)
	{
		Mine.KneelIn -= Dt;
		Aside = OffWalls(62.);
		// (Whoever lies there is as long as they are tall: clear of the whole of them, from head to boots. From the middle alone, the front boot stood against the body.)
		static const bool bPriorAside = FParse::Param(FCommandLine::Get(), TEXT("PriorYieldAside"));
		if (Aside.IsZero() && !bPriorAside) { Aside = OffFallen(GetWorld(), FloorAt, Up, 108., this); }
		if (Aside.IsZero()) { Aside = GiveRoom(115.); }
		if (Aside.IsZero() || !Advance(Aside*100., 105., Dt, true)) { Aside = FVector::ZeroVector; Mine.KneelIn = 0.; }
	}
	Present(Dt, Aside.IsZero() ? 0. : 105., Aside, bTurned ? Facing : Toward, false);
	if (USpaceAnimInstance* Pose = Cast<USpaceAnimInstance>(Body->GetAnimInstance()))
	{
		Pose->bYielding = bIsMetaHumanBody && Mine.KneelIn <= 0.;
		Pose->Bridge.Mood = ESpaceConversationMood::Defensive;
	}
	if (Mine.GivenUpFor > 150. && FSpaceDailyLife::SeenCm(*this) > 4000.) { Destroy(); }
}

// --- when it is over ------------------------------------------------------------------------------------

void ASpaceNpc::BeginAfter()
{
	if (!FightActsOn() || Berth || !bIsMetaHumanBody || GunBite <= 0.) { return; }
	FSpaceFightActs& Mine = Acts();
	PutSidearmAway();
	Mine.After = FSpaceFightActs::EAfter::Watch;
	Mine.AfterFor = 0.;
	Mine.bPutUp = Mine.bLooked = false;
	Mine.CalmAt = -1;
	Mine.AnswerIn = 0.;
	Mine.Prisoner = nullptr;
	Mine.WonAt = GetWorld()->GetTimeSeconds();
	SearchFacing = Facing;
}

/** It goes out of them: the barrel comes down by steps, they look about, change the magazine, get their breath back, call to somebody, walk over to them,
 * and put the weapon up. Everybody did the same at the same moment, and then stood and stared for ten seconds. */
double ASpaceNpc::TickCalming(const double Dt, FVector& Look)
{
	using ECalm = FSpaceFightActs::ECalm;
	FSpaceFightActs& Mine = Acts();
	const auto Mate = [&](const double From, const double To) -> ASpaceNpc*
	{
		ASpaceNpc* Best = nullptr;
		double Near = To;
		for (AActor* Each : Everyone(GetWorld()))
		{
			ASpaceNpc* Other = Cast<ASpaceNpc>(Each);
			if (!Other || Other == this || Other->Side() != Side() || Other->IsOutOfIt() || Other->IsFighting() || Other->IsFleeing() || !Other->bFighter) { continue; }
			const double Far = FVector::Dist(Other->FloorAt, FloorAt);
			if (Far > From && Far < Near && FMath::Abs((Other->FloorAt-FloorAt) | Up) < 150.) { Near = Far; Best = Other; }
		}
		return Best;
	};
	if (Mine.CalmAt < 0)
	{
		Mine.Calming.Reset();
		TArray<ECalm, TInlineAllocator<4>> Some;
		if (!Mine.bPutUp && Mag < GunMag*.7) { Some.Add(ECalm::Reload); }
		Some.Add(ECalm::Breathe);
		if (Mate(150., 2200.)) { Some.Add(ECalm::Call); }
		static const bool bPriorStroll = FParse::Param(FCommandLine::Get(), TEXT("PriorStroll"));
		const bool bJoins = Mate(420., bPriorStroll ? 1500. : 2600.) && Mine.Leg[0]+Mine.Leg[1] < 1. && Chance() < (bPriorStroll ? .7 : .8);
		if (bJoins) { Some.Add(ECalm::Join); }
		for (int32 I = Some.Num()-1; I > 0; --I) { Some.Swap(I, FMath::Min(I, static_cast<int32>(Chance()*(I+1)))); }
		if (!Mine.bPutUp) { Mine.Calming.Add(ECalm::Half); }
		Mine.Calming.Append(Some);
		if (!Mine.bPutUp) { Mine.Calming.Add(ECalm::Away); }
		// (With it put away one of them stood beside a wall for nine seconds with hanging arms: they walk off from where it was.)
		if (!bPriorStroll && !bJoins && Mine.Leg[0]+Mine.Leg[1] < 1.) { Mine.Calming.Add(ECalm::Stroll); }
		Mine.CalmAt = 0;
		Mine.CalmFor = -1.;
		Mine.LowTo = 0.;
	}
	if (!Mine.Calming.IsValidIndex(Mine.CalmAt)) { return -1.; }
	if (Mine.CalmFor < 0.)
	{
		// (Not what somebody beside them has just begun, as long as there is something else to do first.)
		const auto Same = [&](const ECalm What)
		{
			for (AActor* Each : Everyone(GetWorld()))
			{
				const ASpaceNpc* Other = Cast<ASpaceNpc>(Each);
				if (!Other || Other == this || FVector::Dist(Other->FloorAt, FloorAt) > 1800.) { continue; }
				const FNpcCombatRuntimeState* State = FindNpcCombatState(Other);
				if (State && State->Acts.After == FSpaceFightActs::EAfter::Ease && State->Acts.Calming.IsValidIndex(State->Acts.CalmAt) && State->Acts.Calming[State->Acts.CalmAt] == What && State->Acts.CalmFor < 1.4) { return true; }
			}
			return false;
		};
		for (int32 I = Mine.CalmAt+1; I < Mine.Calming.Num() && Mine.Calming[Mine.CalmAt] != ECalm::Away && Same(Mine.Calming[Mine.CalmAt]); ++I)
		{
			if (Mine.Calming[I] != ECalm::Away && !Same(Mine.Calming[I])) { Mine.Calming.Swap(Mine.CalmAt, I); break; }
		}
		Mine.CalmFor = 0.;
		Mine.Friend = nullptr;
		const double Aside = (Chance() < .5 ? -1. : 1.)*(.45+.6*Chance());
		Mine.CalmLook = FQuat(Up, Aside).RotateVector(Facing);
		static const bool bPriorFar = FParse::Param(FCommandLine::Get(), TEXT("PriorStroll"));
		switch (Mine.Calming[Mine.CalmAt])
		{
		case ECalm::Half: Mine.CalmLong = 1.1+1.5*Chance(); Mine.LowTo = .45; break;
		case ECalm::Reload:
			// (From what they carry, if there is any left.)
			if (FSpacePerson* Who = GetWorld()->GetAuthGameMode<ASpaceGameMode>() ? GetWorld()->GetAuthGameMode<ASpaceGameMode>()->Politics().Person(PersonId) : nullptr; Who && Who->Pack.Remove(TEXT("charge_pack"), 1) <= 0) { Mine.CalmLong = 0.; break; }
			ReloadFor = 2.1; Mag = GunMag; Mine.CalmLong = 2.5; Mine.LowTo = .3; Mine.CalmLook = Facing;
			break;
		case ECalm::Breathe: Mine.CalmLong = 2.2+1.4*Chance(); Mine.LowTo = .92; Mine.Spent = FMath::Max(Mine.Spent, .8); break;
		case ECalm::Call:
			Mine.CalmLong = 2.2+.8*Chance(); Mine.LowTo = .92;
			if (ASpaceNpc* Other = Mate(150., 2200.))
			{
				static const TCHAR* Asks[] = {TEXT("Anybody hit?"), TEXT("You all right over there?"), TEXT("Is that all of them?"), TEXT("Still with me?")};
				Mine.Friend = Other;
				Mine.CalmLook = FVector::VectorPlaneProject(Other->FloorAt-FloorAt, Up).GetSafeNormal(UE_SMALL_NUMBER, Facing);
				Say(Asks[FMath::Min(3, static_cast<int32>(Chance()*4.))], 3000.);
				if (Other->Acts().AnswerIn <= 0.) { Other->Acts().AnswerIn = 1.3+.8*Chance(); }
			}
			break;
		case ECalm::Stroll:
		{
			Mine.CalmLong = 0.; Mine.LowTo = .92; Mine.Pace = 0.;
			FCollisionQueryParams Query(FName(TEXT("FightStroll")), false, this);
			for (const double Turn : {.5, -.5, 1.2, -1.2, 2.2, -2.2, UE_DOUBLE_PI})
			{
				FVector Floor;
				FHitResult Hit;
				const FVector At = FloorAt+FQuat(Up, Turn*(PersonId & 1 ? 1. : -1.)).RotateVector(Facing)*(520.+300.*Chance());
				if (!FloorUnder(At, Floor) || FMath::Abs((Floor-FloorAt) | Up) > 60.) { continue; }
				if (GetWorld()->SweepSingleByChannel(Hit, FloorAt+Up*92., Floor+Up*92., FRotationMatrix::MakeFromZ(Up).ToQuat(), ECC_Visibility, FCollisionShape::MakeCapsule(34.f, 60.f), Query)) { continue; }
				Mine.StrollTo = Floor; Way.Reset(); Mine.CalmLong = 9.;
				break;
			}
			break;
		}
		case ECalm::Join: Mine.CalmLong = bPriorFar ? 7. : 20.; Mine.LowTo = .92; Mine.Friend = Mate(420., bPriorFar ? 1500. : 2600.); Mine.Pace = 0.; if (Mine.Friend.IsValid()) { GoTo(Mine.Friend->FloorAt); } else { Mine.CalmLong = 0.; } break;
		default: Mine.CalmLong = 1.5+.8*Chance(); Mine.LowTo = .92; break;
		}
	}
	Mine.CalmFor += Dt;
	const ECalm Now = Mine.Calming[Mine.CalmAt];
	double Speed = 0.;
	Look = Mine.CalmLook;
	if (Now == ECalm::Away) { Look = Facing; Mine.bPutUp |= Mine.CalmFor > .35; }
	if (Now == ECalm::Call && Mine.Friend.IsValid() && Mine.CalmFor > .5 && Mine.CalmFor-Dt <= .5) { Mine.Show(SpaceFightBody::EHand::Signal, Mine.CalmLook, 1.2); }
	if (Now == ECalm::Join || Now == ECalm::Stroll)
	{
		const ASpaceNpc* Other = Mine.Friend.Get();
		const bool bStroll = Now == ECalm::Stroll;
		const FVector Gap = bStroll ? FVector::VectorPlaneProject(Mine.StrollTo-FloorAt, Up) : Other ? FVector::VectorPlaneProject(Other->FloorAt-FloorAt, Up) : FVector::ZeroVector;
		const double Left = Gap.Size()-(bStroll ? 4. : 190.);
		Mine.Pace = FMath::FInterpConstantTo(Mine.Pace, FMath::Min(128., FMath::Sqrt(2.*160.*FMath::Max(Left, 0.))), Dt, 160.);
		if ((!Other && !bStroll) || Left < 8.) { Mine.CalmFor = FMath::Max(Mine.CalmFor, Mine.CalmLong); }
		else
		{
			Speed = Mine.Pace;
			if (Way.Num() > 1 && FVector::Dist(Way[0], FloorAt) < 70.) { Way.RemoveAt(0); }
			if (!Advance(Way.Num() > 1 ? Way[0]-FloorAt : Gap, Speed, Dt)) { Speed = 0.; Mine.CalmFor += Dt*3.; }
			Look = Speed > 0. ? MoveDir : Gap;
		}
	}
	if (Mine.CalmFor >= Mine.CalmLong) { ++Mine.CalmAt; Mine.CalmFor = -1.; }
	return Speed;
}

/** Over for them and not for the others: back into it. (The call goes out once, when an enemy is first seen. Whoever knelt by somebody just then put the
 * rifle away after it and stood there for ten seconds with hanging arms, their friends in cover behind them.) */
bool ASpaceNpc::BackIntoIt(const double Dt)
{
	static const bool bPriorRejoins = FParse::Param(FCommandLine::Get(), TEXT("PriorRejoins"));
	FSpaceFightActs& Mine = Acts();
	if (bPriorRejoins || (Mine.RejoinIn -= Dt) > 0.) { return false; }
	Mine.RejoinIn = .5+.25*Chance();
	for (AActor* Each : Everyone(GetWorld()))
	{
		const ASpaceNpc* Friend = Cast<ASpaceNpc>(Each);
		if (!Friend || Friend == this || Friend->Side() != Side() || Friend->Mood != EMood::Fight || Friend->IsOutOfIt() || Friend->LostFor > 3. || FVector::Dist(Friend->FloorAt, FloorAt) > 4500.) { continue; }
		AActor* Theirs = Friend->Foe.Get();
		const ASpaceNpc* Them = Cast<ASpaceNpc>(Theirs);
		if (!Theirs || !IsFoeOf(Theirs) || (Them && (Them->IsOutOfIt() || Them->HasGivenUp())) || FVector::Dist(Theirs->GetActorLocation(), FloorAt) > 7000.) { continue; }
		if (Mood == EMood::Search && Mine.After == FSpaceFightActs::EAfter::None) { Foe = Theirs; } // (not whoever they lost sight of)
		Warn(Theirs->GetActorLocation()-Up*91., Theirs);
		if (Mood != EMood::Fight) { break; }
		Mine.After = FSpaceFightActs::EAfter::None; Mine.AfterFor = 0.; Mine.Fallen = nullptr; Mine.bLooked = Mine.bPutUp = bBentToWork = false;
		static const bool bTrace = FParse::Param(FCommandLine::Get(), TEXT("CoverTrace"));
		if (bTrace) { UE_LOG(LogTemp, Display, TEXT("[rejoins] %s goes back into it for %s, %.0f m off"), *Called, *Friend->Called, FVector::Dist(Friend->FloorAt, FloorAt)*.01); }
		MoveDir = FVector::ZeroVector;
		Present(Dt, 0., FVector::ZeroVector, Facing, true); // (this frame is done: looking about further would have made them calm again)
		return true;
	}
	return false;
}

/** Somebody on their knees whom nobody has an eye on: whoever of the others is done goes and stands over them. (Only the one look right after the last shot
 * asked for it. Whoever gave up a little later knelt by their wall alone, with one of the winners busy nine steps off.) */
bool ASpaceNpc::MindsPrisoner(const double Dt)
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorMindsYield"));
	FSpaceFightActs& Mine = Acts();
	if (bPrior || !FightActsOn() || !bFighter || bCrew || Berth || bAway || !bIsMetaHumanBody || GunBite <= 0. || IsOutOfIt() || Mine.Prisoner.IsValid() || Mine.Leg[0]+Mine.Leg[1] > 1.1
		|| (Mine.MindIn -= Dt) > 0.) { return false; }
	Mine.MindIn = .8+.4*Chance();
	if (GetWorld()->GetTimeSeconds()-Mine.WonAt > 120. && Mood == EMood::Calm) { return false; }
	double Near = 4000.;
	ASpaceNpc* Best = nullptr;
	for (AActor* Each : Everyone(GetWorld()))
	{
		ASpaceNpc* Them = Cast<ASpaceNpc>(Each);
		if (!Them || !Them->HasGivenUp() || Them->IsDead() || Them->Berth || Them->Side() == Side() || Them->Acts().bLetGo || Them->Acts().GoesFor > 0.) { continue; }
		if (const ASpaceNpc* Other = Them->Acts().WatchedBy.Get(); Other && Other != this && !Other->IsOutOfIt() && Other->Acts().Prisoner.Get() == Them) { continue; }
		const double Far = FVector::Dist(Them->FloorAt, FloorAt);
		if (Far < Near && FMath::Abs((Them->FloorAt-FloorAt) | Up) < 160.) { Near = Far; Best = Them; }
	}
	if (!Best) { return false; }
	if (Mood == EMood::Calm)
	{
		ReleaseActiveSmartClaim();
		if (UsedSpot >= 0 && Site) { Site->LeaveSpot(UsedSpot, this); UsedSpot = -1; }
		Errand = EErrand::None; bThere = false;
	}
	Mood = EMood::Search; MoodFor = 0.;
	Mine.Prisoner = Best;
	Best->Acts().WatchedBy = this;
	Mine.Pace = Mine.GuardFor = Mine.AfterFor = Mine.Turning = 0.;
	Mine.bPutUp = bBentToWork = false;
	Mine.Rest.Reset();
	Mine.After = FSpaceFightActs::EAfter::Guard;
	Say(Chance() < .5 ? TEXT("Stay down. Hands where I can see them.") : TEXT("Don't move. I've got this one."), 3200.);
	GoTo(Best->FloorAt);
	return true;
}

/** Gone from sight: after them, but not in one go. They went sixty metres across the open at one even pace with the rifle at the shoulder. Now it is a stretch at
 * a time with the weapon low, and at each stop, before a corner if there is one, it comes up and they look about, some of them from a knee. False: not theirs. */
bool ASpaceNpc::SearchInBounds(const double Dt)
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorSearchBounds"));
	FNpcCombatRuntimeState& State = GetNpcCombatState(this);
	FSpaceFightActs& Mine = State.Acts;
	Mine.bLowGun = false;
	if (bPrior || !FightActsOn() || !bIsMetaHumanBody || Berth || GunBite <= 0. || IsCombatShowcaseMode()) { return false; }
	if (State.Cover.On() || State.Cover.Claim != INDEX_NONE) { LeaveCover(); } // (the wall is free for somebody else)
	if (BackIntoIt(Dt)) { return true; }
	if (MindsPrisoner(Dt)) { return TickAfter(Dt); }
	// Two and two: one goes, the other stands behind something and watches; and they stop where there is something to stand behind.
	static const bool bPriorPairs = FParse::Param(FCommandLine::Get(), TEXT("PriorSearchPairs"));
	const auto MayGo = [&]()
	{
		if (bPriorPairs) { return true; }
		for (AActor* Each : Everyone(GetWorld()))
		{
			const ASpaceNpc* Other = Cast<ASpaceNpc>(Each);
			if (!Other || Other == this || Other->Side() != Side() || Other->Mood != EMood::Search || Other->IsOutOfIt() || FVector::Dist(Other->FloorAt, FloorAt) > 1800.) { continue; }
			// (The nearest of them who is on the way just now; with four or more, two may be.)
			if (Other->Acts().StopFor <= 0. && Other->Acts().WalkFor > 0. && Other->GetVelocity().Size() > 40.) { return false; }
		}
		return true;
	};
	const auto Shelter = [&](const FVector& From, const FVector& Dir, const double Len, bool& bLow)
	{
		FCollisionQueryParams Query(FName(TEXT("FightHalt")), false, this);
		Query.AddIgnoredActors(Everyone(GetWorld()));
		const FVector Aside = Up^Dir;
		double Best = 0.;
		FVector Out = FVector::ZeroVector;
		for (const double Far : {Len, Len-130., Len+130., Len-260., Len+260.})
		{
			for (const double Off : {0., 130., -130., 240., -240.})
			{
				FVector Floor;
				FHitResult Hit;
				if (Far < 200. || !FloorUnder(From+Dir*Far+Aside*Off, Floor) || FMath::Abs((Floor-From) | Up) > 60.) { continue; }
				if (!GetWorld()->LineTraceSingleByChannel(Hit, Floor+Up*60., Floor+Up*60.+Dir*125., ECC_Visibility, Query) || Hit.Distance < 48.) { continue; }
				const double Score = 3.-FMath::Abs(Off)*.004-FMath::Abs(Far-Len)*.002;
				if (Score <= Best || GetWorld()->SweepSingleByChannel(Hit, From+Up*80., Floor+Up*80., FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(30.f), Query)) { continue; }
				Best = Score;
				Out = Floor;
				bLow = !GetWorld()->LineTraceSingleByChannel(Hit, Floor+Up*140., Floor+Up*140.+Dir*125., ECC_Visibility, Query);
			}
		}
		return Out;
	};
	const auto Cut = [&]
	{
		Mine.bStopLow = false;
		Mine.Rest.Reset();
		Mine.StopFor = 0.;
		const double Goes = 520.+380.*Chance();
		double Been = 0., Whole = 0.;
		FVector From = FloorAt;
		for (const FVector& At : Way) { Whole += FVector::Dist(At, From); From = At; }
		if (Whole < Goes+260.) { return; }
		From = FloorAt;
		for (int32 I = 0; I < Way.Num(); ++I)
		{
			const double Leg = FVector::Dist(Way[I], From);
			// (A bend in the way is a corner: they stop a pace short of it.)
			const bool bCorner = I+1 < Way.Num() && Been+Leg > 380. && Been+Leg < Goes && ((Way[I]-From).GetSafeNormal() | (Way[I+1]-Way[I]).GetSafeNormal()) < .8;
			if (!bCorner && Been+Leg < Goes) { Been += Leg; From = Way[I]; continue; }
			const FVector Dir = (Way[I]-From).GetSafeNormal();
			FVector Floor;
			if (!FloorUnder(From+Dir*FMath::Max(bCorner ? Leg-85. : Goes-Been, 40.), Floor)) { return; }
			if (!bCorner && !bPriorPairs) { if (const FVector At = Shelter(From, Dir, Goes-Been, Mine.bStopLow); !At.IsZero()) { Floor = At; } }
			for (int32 J = I; J < Way.Num(); ++J) { Mine.Rest.Add(Way[J]); }
			Way.SetNum(I);
			Way.Add(Floor);
			return;
		}
	};
	if (MoodFor < Mine.SearchMood) { Mine.Stops = 0; Mine.Rest.Reset(); Mine.StopFor = 0.; if (!bThere) { Cut(); } }
	Mine.SearchMood = MoodFor;
	if ((bThere && Mine.Rest.IsEmpty()) || MoodFor > 60.) { return false; }
	const bool bWalking = !IsCrowding() && FollowRoute(TrotCm, Dt);
	if (bWalking)
	{
		Mine.WalkFor += Dt;
		Crouch = FMath::FInterpConstantTo(Crouch, 0., Dt, 3.);
		Mine.bLowGun = Mine.WalkFor > .5;
		Present(Dt, TrotCm, MoveDir, MoveDir, true);
		return true;
	}
	if (Mine.Rest.IsEmpty()) { return false; } // (there: the long look round is as it was)
	if (Mine.StopFor <= 0.) { SearchFacing = Facing; Mine.StopLong = 1.7+1.1*Chance(); Mine.WalkFor = 0.; ++Mine.Stops;
		// (What there is to do in a quiet moment is done there: a fresh magazine, a word to the others.)
		if (!bPriorPairs && ReloadFor <= 0. && Mag < GunMag*.6) { ReloadFor = 2.1; Mag = GunMag; Mine.StopLong = FMath::Max(Mine.StopLong, 2.5); }
		else if (!bPriorPairs && Chance() < .35) { static const TCHAR* const Calls[] = {TEXT("Clear here. Move up."), TEXT("Go. I've got you."), TEXT("Nothing. Keep looking."), TEXT("Watch the corner.")}; Say(Calls[(PersonId+Mine.Stops)&3], 2500.); }
	}
	Mine.StopFor += Dt;
	// (Not before whoever is on the way has got there; nor for ever.)
	const bool bHeld = Mine.StopFor >= Mine.StopLong*.8 && Mine.StopFor < 7. && !MayGo();
	if (bHeld) { Mine.StopLong = Mine.StopFor/.79; }
	const double T = Mine.StopFor/Mine.StopLong, Way1 = ((PersonId+Mine.Stops) & 1) ? 1. : -1.;
	const double Turn = Way1*(.72*FMath::SmoothStep(.08, .32, T)-1.3*FMath::SmoothStep(.45, .8, T));
	const bool bKnee = Mine.bStopLow || (PersonId+Mine.Stops)%3 == 0;
	Crouch = FMath::FInterpConstantTo(Crouch, bKnee && T < .8 ? 1. : 0., Dt, 2.6);
	if (T >= 1. && Crouch < .15) { Way = Mine.Rest; Cut(); if (Mine.StopFor > 0.) { Mine.StopFor = 0.; } }
	const double Back = PaceBack(Dt);
	Present(Dt, Back, MoveDir, FQuat(Up, Turn).RotateVector(SearchFacing), true);
	return true;
}

/** Nobody left to shoot at: weapon up a while, one goes to see to the fallen, and then it comes down. */
bool ASpaceNpc::TickAfter(const double Dt)
{
	using EAfter = FSpaceFightActs::EAfter;
	FNpcCombatRuntimeState& State = GetNpcCombatState(this);
	FSpaceFightActs& Mine = State.Acts;
	if (Mine.After == EAfter::None) { return false; }
	TickSwap(FMath::Min(Dt, .05));
	if (TickFloored(Dt) || TickVault(Dt) || TickDodge(Dt)) { return true; }
	if (TickHelp(Dt, nullptr)) { return true; }
	Mine.AfterFor += Dt;
	State.Cover.Stress = FMath::Max(0., State.Cover.Stress-Dt*.35);
	const double Now = GetWorld()->GetTimeSeconds();
	if (Mine.After != EAfter::Kneel && Mine.After != EAfter::Guard && !Mine.Prisoner.IsValid() && Mine.AfterFor > .8 && BackIntoIt(Dt)) { return true; }
	if (Mine.After == EAfter::Ease && Mine.AfterFor > .6) { MindsPrisoner(Dt); }
	double Speed = 0.;
	MoveDir = FVector::ZeroVector;
	FVector Look = SearchFacing;
	ASpaceNpc* Fallen = Mine.Fallen.Get();
	const auto To = [&](const EAfter Next) { Mine.After = Next; Mine.AfterFor = Mine.Turning = 0.; };
	static const bool bPriorCalm = FParse::Param(FCommandLine::Get(), TEXT("PriorCalming"));
	if (Mine.AnswerIn > 0. && (Mine.AnswerIn -= Dt) <= 0.)
	{
		static const TCHAR* Fine[] = {TEXT("Still here."), TEXT("I'm good."), TEXT("All clear on my side.")};
		Say(Health < MaxHealth*.6 ? TEXT("Hit, but I'm standing.") : Fine[FMath::Min(2, static_cast<int32>(Chance()*3.))], 3000.);
	}
	// Where the body lies, not where they stood when they were hit: people walked up to that and stood in the middle of them.
	static const bool bPriorBeside = FParse::Param(FCommandLine::Get(), TEXT("PriorBesideFallen"));
	const auto Chest = [&](const ASpaceNpc& Them) { return Them.Body ? FMath::Lerp(Them.Body->GetSocketLocation(TEXT("pelvis")), Them.Body->GetSocketLocation(TEXT("head")), .45) : Them.FloorAt; };
	const auto Beside = [&](const ASpaceNpc& Them)
	{
		if (bPriorBeside || !Them.Body) { return Them.FloorAt; }
		const FVector Mid = Chest(Them), Long = FVector::VectorPlaneProject(Them.Body->GetSocketLocation(TEXT("head"))-Them.Body->GetSocketLocation(TEXT("pelvis")), Up).GetSafeNormal(UE_SMALL_NUMBER, Them.Facing), Side1 = Up^Long;
		FCollisionQueryParams Query(FName(TEXT("FightBeside")), false, this);
		Query.AddIgnoredActors(Everyone(GetWorld()));
		FVector Best = Mid;
		if (Mine.FallenSide == 0) { Mine.FallenSide = ((FloorAt-Mid) | Side1) >= 0. ? 1 : -1; }
		for (int32 Try = 0; Try < 2; ++Try)
		{
			FVector Floor;
			FHitResult Hit;
			double Wide = 74.;
			static const bool bPriorArms = FParse::Param(FCommandLine::Get(), TEXT("PriorPastLain"));
			for (const TCHAR* Bone : {TEXT("hand_l"), TEXT("hand_r"), TEXT("lowerarm_l"), TEXT("lowerarm_r")})
			{
				// (An arm lay stretched out on that side, and they stood and knelt on it. The hands reach a metre and no further.)
				const FVector Off = Them.Body->GetSocketLocation(Bone)-Mid;
				if (!bPriorArms && FMath::Abs(Off | Long) < 42.) { Wide = FMath::Clamp((Off | Side1)*Mine.FallenSide+40., Wide, 96.); }
			}
			const FVector At = Mid+Side1*(Mine.FallenSide*Wide);
			const bool bFloor = FloorUnder(At, Floor) && FMath::Abs((Floor-Them.FloorAt) | Up) < 40.;
			if (bFloor || Try == 1) { Best = bFloor ? Floor : At; }
			// (Nor on whoever lies on that side of them.)
			static const bool bPriorOnto = FParse::Param(FCommandLine::Get(), TEXT("PriorYieldAside"));
			if (bFloor && !bPriorOnto && Try == 0 && !OffFallen(GetWorld(), At, Up, 62., this, &Them).IsZero()) { Mine.FallenSide = -Mine.FallenSide; continue; }
			if (bFloor && !GetWorld()->SweepSingleByChannel(Hit, Mid+Up*60., Floor+Up*60., FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(24.f), Query)) { break; }
			if (Try == 0) { Mine.FallenSide = -Mine.FallenSide; }
		}
		return Best;
	};
	switch (Mine.After)
	{
	case EAfter::Watch:
	{
		// The barrel goes where the eyes go: left, right, and a last look where the shots came from.
		// (Each in their own time: five barrels swung left and right together.)
		const double T = bPriorCalm ? Mine.AfterFor : FMath::Max(0., Mine.AfterFor-.24*((PersonId*5)%6))*(.86+.07*((PersonId*3)%5)), Way = (PersonId & 1) ? 1. : -1.;
		const double Turn = Way*(.62*FMath::SmoothStep(.5, 1.1, T)-1.25*FMath::SmoothStep(1.7, 2.6, T)+.63*FMath::SmoothStep(3.3, 3.9, T));
		Look = FQuat(Up, Turn).RotateVector(SearchFacing);
		if (T > 1.1 && !Mine.bLooked && !Mine.Prisoner.IsValid() && Mine.Leg[0]+Mine.Leg[1] < 1.1)
		{
			// Somebody on their knees comes before somebody on the ground. They stayed there alone, like a statue, with everybody looking elsewhere.
			static const bool bPriorGuard = FParse::Param(FCommandLine::Get(), TEXT("PriorGuard"));
			double Near = 2700.;
			for (AActor* Each : Everyone(GetWorld()))
			{
				ASpaceNpc* Them = Cast<ASpaceNpc>(Each);
				if (bPriorGuard || !Them || !Them->HasGivenUp() || Them->IsDead() || Them->Berth || Them->Side() == Side()) { continue; }
				if (const ASpaceNpc* Other = Them->Acts().WatchedBy.Get(); Other && Other != this && !Other->IsOutOfIt() && Other->Acts().Prisoner.Get() == Them) { continue; }
				const double Far = FVector::Dist(Them->FloorAt, FloorAt);
				if (Far < Near && FMath::Abs((Them->FloorAt-FloorAt) | Up) < 160.) { Near = Far; Mine.Prisoner = Them; }
			}
			if (ASpaceNpc* Them = Mine.Prisoner.Get())
			{
				Them->Acts().WatchedBy = this;
				Mine.Pace = Mine.GuardFor = 0.;
				Say(Chance() < .5 ? TEXT("Stay down. Hands where I can see them.") : TEXT("Don't move. I've got this one."), 3200.);
				GoTo(Them->FloorAt);
				To(EAfter::Guard);
				break;
			}
		}
		if (T > 1.4 && !Mine.bLooked)
		{
			Mine.bLooked = true;
			double Near = 2700.; // (somebody who ran before they fell lies a good way off)
			for (AActor* Each : Everyone(GetWorld()))
			{
				ASpaceNpc* Body2 = Cast<ASpaceNpc>(Each);
				if (!Body2 || !(Body2->IsDead() || Body2->bDowned) || Body2->Side() == Side() || Body2->Acts().bLookedAt) { continue; }
				const double Far = FVector::Dist(Body2->FloorAt, FloorAt);
				if (Far < Near && FMath::Abs((Body2->FloorAt-FloorAt) | Up) < 120.) { Near = Far; Fallen = Body2; }
			}
			static const bool bPriorAsk = FParse::Param(FCommandLine::Get(), TEXT("PriorAskLook"));
			const bool bAble = Mine.Leg[0]+Mine.Leg[1] < .8, bMay = Fallen && bAble && SpaceFightSquad::AskLook(this, Side(), Now);
			if (!bMay) { SpaceFightWhy::First(TEXT("check a body"), {{!Fallen, TEXT("none of the others lay within 27 m"), 0.}, {!bAble, TEXT("their own legs are hurt"), Mine.Leg[0]+Mine.Leg[1]}, {true, TEXT("somebody else is at it"), Near}}); }
			if (Fallen && bAble && !bMay && !bPriorAsk) { Mine.bLooked = false; Fallen = nullptr; } // (they ask again as long as they watch)
			if (bMay)
			{
				Mine.Fallen = Fallen;
				Fallen->Acts().bLookedAt = true;
				Mine.Pace = 0.;
				Mine.FallenSide = 0;
				Mine.FallenStuck = Mine.RoundFor = 0.;
				Say(Chance() < .5 ? TEXT("Checking.") : TEXT("Watch my back."), 2500.);
				GoTo(Beside(*Fallen));
				To(EAfter::Approach);
				break;
			}
		}
		if (T > 4.2+1.5*(PersonId%4)*.33) { SearchFacing = Facing; To(EAfter::Ease); }
		break;
	}
	case EAfter::Approach:
	{
		if (!Fallen) { To(EAfter::Ease); break; }
		const FVector Gap = FVector::VectorPlaneProject(Beside(*Fallen)-FloorAt, Up);
		const double Left = Gap.Size()-(bPriorBeside ? 105. : 0.);
		// Slowly, with the weapon on them the whole of the way.
		const double Most = Left > 500. ? TrotCm*.8 : 118.;
		Mine.Pace = FMath::FInterpConstantTo(Mine.Pace, FMath::Min(Most, FMath::Sqrt(2.*260.*FMath::Max(Left, 0.))+15.), Dt, 260.);
		if (const FVector Leg = Way.Num() > 1 ? FVector::VectorPlaneProject(Way[0]-FloorAt, Up) : Gap; Left > 6. && (bPriorBeside || Mine.RoundFor <= 0.) && Leg.Size() > 70. && Strides(Leg.GetSafeNormal(), Leg, Left, Most, FVector::VectorPlaneProject(bPriorBeside ? Gap : Chest(*Fallen)-FloorAt, Up).GetSafeNormal(), FVector::ZeroVector, Mine.Pace, Dt) != EStrode::No) { Speed = Mine.Pace; }
		else if (Left > 6.) { Speed = Mine.Pace; if (Way.Num() > 1 && FVector::Dist(Way[0], FloorAt) < 70.) { Way.RemoveAt(0); } if (bPriorBeside || Way.Num() > 1 ? !Advance(Way.Num() > 1 ? Way[0]-FloorAt : Gap, Speed, Dt) : !StepRound(Gap, Speed, Dt)) { Speed = 0.; Mine.AfterFor += Dt*3.; Mine.FallenStuck += Dt; } }
		else { To(EAfter::Look); }
		// (With the end of a wall between them somebody stood and aimed at the back of it for five seconds.)
		if (!bPriorBeside && Mine.FallenStuck > .7 && Mine.After == EAfter::Approach) { SpaceFightWhy::Note(TEXT("check a body"), TEXT("no way round to them")); Mine.FallenStuck = 0.; SearchFacing = Facing; To(EAfter::Ease); break; }
		Look = (bPriorBeside ? Fallen->FloorAt+Up*25. : Chest(*Fallen))-(GetActorLocation()+Up*EyeCm);
		if (Mine.AfterFor > 16.) { SearchFacing = Facing; To(EAfter::Ease); }
		break;
	}
	case EAfter::Look:
		if (Fallen) { Look = (bPriorBeside ? Fallen->FloorAt+Up*25. : Chest(*Fallen))-(GetActorLocation()+Up*EyeCm); }
		if (Mine.AfterFor > 1.3 && (!Fallen || SpaceFightTurn::Faces(Facing, (bPriorBeside ? Fallen->FloorAt : Chest(*Fallen))-FloorAt, Up, Mine.Turning, Dt))) { To(EAfter::Kneel); }
		else if (SpaceFightTurn::Vain(Mine.Turning, TEXT("check a body"))) { SearchFacing = Facing; To(EAfter::Ease); }
		break;
	case EAfter::Kneel:
		if (Fallen) { Look = (bPriorBeside ? Fallen->FloorAt : Chest(*Fallen))-GetActorLocation(); }
		Mine.Seen |= FSpaceFightActs::Checked;
		Mine.bPutUp = true;
		bBentToWork = Mine.AfterFor > .5 && Mine.AfterFor < 4.2;
		if (Mine.AfterFor > 5.6)
		{
			Say(Chance() < .5 ? TEXT("This one's done.") : TEXT("Clear. They're gone."), 2800.);
			SearchFacing = Facing;
			To(EAfter::Ease);
		}
		break;
	case EAfter::Guard:
	{
		// Up to them with the barrel on them, and there they stay: two and a half metres off, out of reach, a pace to one side now and then.
		static const bool bPriorLetsGo = FParse::Param(FCommandLine::Get(), TEXT("PriorMindsYield"));
		ASpaceNpc* Them = Mine.Prisoner.Get();
		if (!Them || !Them->HasGivenUp() || Them->IsDead() || Them->Acts().GoesFor > 0. || Mine.AfterFor > (bPriorLetsGo ? 45. : 26.+PersonId%10))
		{
			if (!bPriorLetsGo && Them && Them->HasGivenUp() && Mine.AfterFor > 20.) { Them->Acts().bLetGo = true; Say(Chance() < .5 ? TEXT("Go on. Get out of here.") : TEXT("Up. Walk. Don't come back."), 3200.); }
			Mine.Prisoner = nullptr; Mine.bLooked = true; SearchFacing = Facing; To(EAfter::Ease); break; }
		const FVector Gap = FVector::VectorPlaneProject(Them->FloorAt-FloorAt, Up);
		const double Left = Gap.Size()-250.;
		Mine.Pace = FMath::FInterpConstantTo(Mine.Pace, FMath::Min(Left > 500. ? TrotCm*.8 : 118., FMath::Sqrt(2.*260.*FMath::Max(Left, 0.))+15.), Dt, 260.);
		Look = Them->ChestPoint()-(GetActorLocation()+Up*EyeCm);
		if (Left > (Mine.GuardFor > 0. ? 60. : 6.))
		{
			Speed = Mine.Pace;
			if (Way.Num() > 1 && FVector::Dist(Way[0], FloorAt) < 70.) { Way.RemoveAt(0); }
			const FVector Leg = Way.Num() > 1 ? FVector::VectorPlaneProject(Way[0]-FloorAt, Up) : Gap;
			if (Mine.RoundFor <= 0. && Strides(Leg.GetSafeNormal(), Leg, Left, Left > 500. ? TrotCm*.8 : 118., Gap.GetSafeNormal(), FVector::ZeroVector, Mine.Pace, Dt) != EStrode::No) { Speed = Mine.Pace; break; }
			if (Way.Num() > 1 ? !Advance(Way[0]-FloorAt, Speed, Dt) : !StepRound(Gap, Speed, Dt)) { Speed = 0.; Mine.AfterFor += Dt*3.; }
			break;
		}
		Mine.Seen |= FSpaceFightActs::Guarded;
		Mine.GuardFor += Dt;
		const double Each = FMath::Fmod(Mine.GuardFor+PersonId%5, 9.);
		if (Each < 1.2 && Mine.GuardFor > 3.)
		{
			// (Slower at both ends of it, and to the same side twice before the other.)
			const FVector Aside = (Up^Gap.GetSafeNormal())*((static_cast<int32>(Mine.GuardFor/9.)/2+PersonId) & 1 ? 1. : -1.);
			Speed = 62.*FMath::Sin(UE_PI*Each/1.2);
			if (Speed > 4. && !Advance(Aside, Speed, Dt)) { Speed = 0.; }
		}
		break;
	}
	default:
		// Down it comes, and the shoulders with it.
		Look = SearchFacing;
		Mine.Seen |= FSpaceFightActs::Eased;
		static const bool bPriorFarCalm = FParse::Param(FCommandLine::Get(), TEXT("PriorStroll"));
		if (!bPriorCalm) { Speed = TickCalming(Dt, Look); }
		if (bPriorCalm ? Mine.AfterFor > 3.8 : Speed < 0. || Mine.AfterFor > (bPriorFarCalm ? 26. : 44.)) { Speed = 0.; Mine.After = EAfter::None; Mine.bLooked = false; Mine.Fallen = nullptr; Mood = EMood::Calm; MoodFor = 0.; Errand = EErrand::None; Way.Reset(); }
		break;
	}
	// (And so do those who stand over somebody: one had the arm 20 cm in a wall for as long as they stood there.)
	static const bool bPriorGuardRoom = FParse::Param(FCommandLine::Get(), TEXT("PriorGuardRoom"));
	if (Speed <= 0. && (Mine.After == EAfter::Watch || (!bPriorGuardRoom && Mine.After == EAfter::Guard) || (Mine.After == EAfter::Ease && !Mine.bPutUp))) { Speed = PaceBack(Dt); }
	// (Nor on whoever lies there: a step off them.)
	static const bool bPriorOffThem = FParse::Param(FCommandLine::Get(), TEXT("PriorPastLain"));
	if (!bPriorOffThem && Speed <= 0. && !bBentToWork && (Mine.After == EAfter::Watch || Mine.After == EAfter::Guard || Mine.After == EAfter::Ease))
	{
		if (const FVector Off = OffFallen(GetWorld(), FloorAt, Up, 40., this); !Off.IsZero() && Advance(Off, 75., Dt, true)) { Speed = 75.; }
	}
	Crouch = FMath::FInterpConstantTo(Crouch, bBentToWork ? 1. : 0., Dt, 2.4);
	State.bBoundingToCover = State.bUseJogSprintDb = false;
	// Nobody keeps a rifle at the shoulder for a quarter of a minute with nobody to aim it at: it comes down on the way over to somebody on the ground and
	// goes up again for the last few metres; it comes down once a look round has shown nobody, and while they stand over somebody who sits still.
	static const bool bPriorLowers = FParse::Param(FCommandLine::Get(), TEXT("PriorLowersGun"));
	{
		const double Off = Mine.After == EAfter::Approach && Fallen ? FVector::Dist(Fallen->FloorAt, FloorAt) : Mine.After == EAfter::Guard && Mine.Prisoner.IsValid() ? FVector::Dist(Mine.Prisoner->FloorAt, FloorAt) : 0.;
		const double Near = Mine.bLowGun ? 430. : 520.;
		const bool bLow = Mine.After == EAfter::Watch ? Mine.AfterFor > 2.6 : Mine.After == EAfter::Approach ? Mine.AfterFor > .7 && Off > Near
			: Mine.After == EAfter::Guard ? (Off > Near ? Mine.AfterFor > .7 : Mine.GuardFor > 4. && FMath::Fmod(Mine.GuardFor+PersonId%7, 13.) > 3.) : Mine.After == EAfter::Ease ? Mine.AfterFor > .3 : false;
		Mine.bLowGun = !bPriorLowers && FightActsOn() && bIsMetaHumanBody && bLow;
	}
	// (Out again, up at nobody and away again within six seconds: nothing says less that it is over.)
	static const bool bPriorPutUp = FParse::Param(FCommandLine::Get(), TEXT("PriorPutUp"));
	Present(Dt, Speed, MoveDir, Look, Mine.After != EAfter::Kneel && (bPriorPutUp || !Mine.bPutUp));
	if (Mine.After != EAfter::Kneel) { bBentToWork = false; }
	return true;
}

// --- what the body is told ------------------------------------------------------------------------------

/** People a little way off are posed every fourth frame. In a fight those are the ones that get looked at, and there it shows: a stagger, a
 * drop behind a wall or somebody getting up went two frames on and two frames still. */
void ASpaceNpc::PoseEveryFrame(const bool bWanted)
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorFightRate"));
	if (bPrior || !Body) { return; }
	bool& bHeld = Acts().bEveryFrame;
	if (bWanted && !SpaceFightRate::bOff) { bHeld |= Body->bEnableUpdateRateOptimizations; Body->bEnableUpdateRateOptimizations = false; }
	else if (bHeld) { bHeld = false; Body->bEnableUpdateRateOptimizations = true; }
}

/** At the end of each frame's Present. Everything here fades by itself when nothing keeps it going. */
void ASpaceNpc::DressFight(USpaceAnimInstance& Pose, const double Dt, const double Speed)
{
	const FSpaceFightCost::FScope Cost(FSpaceFightCost::Dress);
	FNpcCombatRuntimeState* Found = const_cast<FNpcCombatRuntimeState*>(FindNpcCombatState(this));
	if (!Found) { return; }
	FSpaceFightActs& Mine = Found->Acts;
	const FSpaceCoverMind& Mind = Found->Cover;
	using namespace SpaceFightBody;
	const bool bAny = FightActsOn() && bIsMetaHumanBody && !Berth && (Mood != EMood::Calm || Mine.Pain > .02 || Mine.Body.HandWeight > 0. || Mine.Body.Low > 0. || Mine.Prone > 0.);
	FPose& Now = Mine.Body;
	// (Out of the fight while they lay there, nobody brought them up again: somebody who gave up knelt for a quarter of a minute with the trunk still lying down.)
	static const bool bPriorLies = FParse::Param(FCommandLine::Get(), TEXT("PriorLiesOn"));
	if (!bPriorLies && Mine.Prone > 0. && Mine.ProneFrame+1 < GFrameCounter) { Mine.bProne = false; Mine.Prone = FMath::FInterpConstantTo(Mine.Prone, 0., Dt, .95); }
	PoseEveryFrame(bAny && (Mine.bFloored || (Mood != EMood::Calm && FSpaceDailyLife::SeenCm(*this) < 6000.)));
	if (!bAny) { Pose.Fight.bOn = false; return; }
	Mine.Jar = FMath::Max(0., Mine.Jar-Dt*.75);
	Mine.Pain = FMath::Max(0., Mine.Pain-Dt*(Mood == EMood::Calm ? .02 : .012));
	for (double& Leg : Mine.Leg) { Leg = FMath::Max(0., Leg-Dt*.006); }
	Mine.Spent = FMath::Clamp(Mine.Spent+Dt*(Speed > 330. ? .13 : Speed > 180. ? .03 : -.10), 0., 1.);
	Now.bOn = true;
	Now.LiveFrame = GFrameCounter;
	Now.Shots = static_cast<int32>(Found->RecoilPulseId);
	static const bool bPriorRecoil = FParse::Param(FCommandLine::Get(), TEXT("PriorRecoil"));
	Now.Kick = bPriorRecoil ? (GunReach < 9000. ? .75 : 1.) : FMath::Clamp(GunBite/11., .8, 1.45); // (the harder it hits, the harder it kicks)
	Now.Limp[0] = Mine.Leg[0];
	Now.Limp[1] = Mine.Leg[1];
	if (FMath::Max(Mine.Leg[0], Mine.Leg[1]) > .15 && Speed > 40.) { Mine.Seen |= FSpaceFightActs::Limped; }
	Now.Spent = FMath::FInterpTo(Now.Spent, FMath::Clamp(Mine.Spent+.3*Mine.Pain, 0., 1.), Dt, 2.);
	Now.Shaken = FMath::FInterpTo(Now.Shaken, Mind.Frame == GFrameCounter ? Mind.Stress*(1.15-Mind.Nerve) : 0., Dt, 3.);

	// --- the free hand: a sign while there is one to give, a collar, or a wound that hurts, in that order ---
	const bool bOneHand = Mind.On() && !Mind.Spot.bLow && Mind.Phase == FSpaceCoverMind::EPhase::Blind && GunReach < 9000. && !SpaceCoverBody::PriorBlindRifle(); // (a pistol held out round a corner: the other hand has nothing to do)
	const bool bFree = ReloadFor <= 0. && HealFor <= 0. && !Mine.Throwing() && !bBentToWork && (bOneHand || (Mind.Out < .15 && Mind.Blind < .05 && BurstLeft <= 0));
	if (Mine.SignFor >= 0.) { Mine.SignFor += Dt; if (Mine.SignFor >= Mine.SignLen || !bFree) { Mine.SignFor = -1.; } }
	EHand Want = EHand::None;
	// (Down behind something low, once they are down and until they start to rise: on the way the knee comes up through where the arm is going.)
	static const bool bPriorSettled = FParse::Param(FCommandLine::Get(), TEXT("PriorWoundSettled"));
	const bool bSettled = bPriorSettled || !Mind.On() || !Mind.Spot.bLow || (Mind.Phase == FSpaceCoverMind::EPhase::Hold && Mind.Out < .01 && Mind.Weight > .98 && Mind.PhaseFor > .45);
	// (The far thigh is behind the near knee there. The pose left it alone, but the hand had let go of the weapon for it and hung by the floor.)
	static const bool bPriorFar = FParse::Param(FCommandLine::Get(), TEXT("PriorFarLeg"));
	const bool bFarLeg = !bPriorFar && Now.Wound == EPart::LegR && Mind.On() && Mind.Spot.bLow;
	const bool bDrags = Mine.Help == FSpaceFightActs::EHelp::Drag && Mine.Mate.IsValid();
	const bool bOver = Mine.Over.bOn && Mine.Over.Top > 58., bLeans = bOver && Mine.Body.OverAt < .60;
	if (bDrags || bLeans) { Want = EHand::Press; }
	else if (bOver) { Want = EHand::None; Now.HandWeight = Now.HandWeight > 0. ? FMath::Max(.01, Now.HandWeight-Dt*3.) : 0.; Want = Now.HandWeight > .02 ? Now.Hand : Want; }
	else if (Mine.ThrowFor >= 0. && Mine.ThrowKind != 0) { Want = EHand::None; }
	else if (Mine.ThrowFor >= 0. && Mine.ThrowFor < 1.32) { Want = EHand::Throw; }
	else if (bFree && Mine.Showing() && SpaceFightTurn::Points(Facing, Mine.SignWay, Up)) { Want = Mine.Sign; } // (nobody points behind their own back)
	else if (bFree && bSettled && !bFarLeg && Mine.Pain > .3 && Now.Wound != EPart::ArmL && (Mine.After != FSpaceFightActs::EAfter::None || Mood == EMood::Flee || Mind.On() || Speed > 60.) && Speed < 330.) { Want = EHand::Wound; Mine.Seen |= FSpaceFightActs::Clutched; }
	if (Want != Now.Hand && Now.HandWeight > 0.) { Now.HandWeight = FMath::Max(0., Now.HandWeight-Dt*4.6); } // (let go of one thing before the next)
	else
	{
		if (Want != Now.Hand) { Now.Hand = Want; Now.HandFor = 0.; }
		Now.HandWeight = Want == EHand::None ? 0. : FMath::Min(1., Now.HandWeight+Dt*(Want == EHand::Wound ? 2.4 : bLeans ? 8.5 : bOver ? 0. : 3.8));
	}
	Now.HandFor = Now.Hand == EHand::Throw ? FMath::Max(Mine.ThrowFor, Now.HandFor) : Now.HandFor+Dt;
	if (Now.Hand == EHand::Signal || Now.Hand == EHand::Beckon) { Now.HandWay = Mine.SignWay; Mine.Seen |= Now.HandWeight > .9 ? FSpaceFightActs::Signed : 0; }
	if (Now.Hand == EHand::Throw) { Now.HandWay = (Mine.ThrowCm-FloorAt).GetSafeNormal(); }
	Now.bBoth = bDrags && Mine.HaulsSlung() && !bGunShown;
	Now.OtherCm = FVector::ZeroVector;
	Now.Haul = bDrags ? Mine.HaulClip : 0;
	Now.HaulAt = Mine.HaulClipAt;
	Now.Throws = Mine.ThrowFor >= 0. ? Mine.ThrowKind : 0;
	if (Now.Throws) { const FSpaceFightThrow::FBeats Film = FSpaceFightThrow::Beats(Now.Throws); Now.ThrowAt = Film.From+Mine.ThrowFor*Film.Rate; Now.ThrowLeft = Film.Ends-Mine.ThrowFor; }
	if (Now.Haul == 1 && Mine.HaulClipAt < .55*FSpaceFightHaul::GripSec) { Now.HandWeight = FMath::Min(Now.HandWeight, .02); } // (down with the film first; the last of the way to the wrists themselves)
	if (bDrags && FSpaceFightActs::ByWrists() && Now.bBoth) { Now.HandCm = WristOf(*Mine.Mate, Mine.Mate->FloorAt, Mine.Mate->Facing, false, Up, Mine.Mate->LaidScale, Mine.Mate->Acts().HaulUp); Now.OtherCm = WristOf(*Mine.Mate, Mine.Mate->FloorAt, Mine.Mate->Facing, true, Up, Mine.Mate->LaidScale, Mine.Mate->Acts().HaulUp); Now.HandWay = -Up; }
	else if (bDrags) { Now.HandCm = CollarOf(*Mine.Mate)+Up*7.; Now.HandWay = -Up; }
	else if (bOver)
	{
		// On the top of it, out to the left of where they go over.
		const auto& Over = Mine.Over;
		Now.HandCm = Over.From+Over.Way*FMath::Min(Over.Front+15., .5*(Over.Front+Over.Back)+3.)+(Over.Way^Up)*31.+Up*Over.Top;
		Now.HandWay = -Up;
	}

	// (It was over, and is not. Still easing off from the last fight, they went through the whole of the next one with the rifle hanging from one hand,
	// and shot into the ground and the wall before them.)
	static const bool bPriorAgain = FParse::Param(FCommandLine::Get(), TEXT("PriorFightAgain"));
	if (!bPriorAgain && Mood == EMood::Fight && Mine.After != FSpaceFightActs::EAfter::None)
	{
		Mine.After = FSpaceFightActs::EAfter::None;
		Mine.Fallen = Mine.Prisoner = nullptr;
		Mine.bLooked = Mine.bPutUp = bBentToWork = false;
	}
	const bool bEase = Mine.After == FSpaceFightActs::EAfter::Ease && Mine.AfterFor > .5;
	const bool bSwaps = Mine.SwapFor >= 0.;
	// On the way past a wall that is nearer than the muzzle reaches, the weapon comes down until they are by. (Nobody saw to it outside of cover: a rifle
	// stood out a hand's length on the far side of a wall somebody walked along.)
	static const bool bPriorWallGun = FParse::Param(FCommandLine::Get(), TEXT("PriorWallGun"));
	if (bPriorWallGun || !Mine.Mark.IsValid() || Mind.Frame != GFrameCounter || Found->bUseJogSprintDb || !bGunShown || (Mind.On() && Mind.Weight > .35) || Mine.Prone > .1 || Mood != EMood::Fight) { Mine.bAtWall = false; Mine.WallIn = 0.; }
	else if ((Mine.WallIn -= Dt) <= 0.)
	{
		Mine.WallIn = .08;
		FCollisionQueryParams Query(FName(TEXT("FightWallGun")), false, this);
		Query.AddIgnoredActors(Everyone(GetWorld()));
		const FVector From = FloorAt+Up*FMath::Lerp(138., 98., FMath::Clamp(Crouch, 0., 1.)), To = Mine.Mark->GetActorLocation()+Up*20.-From;
		FHitResult Hit;
		const bool bMet = GetWorld()->SweepSingleByChannel(Hit, From, From+To.GetSafeNormal()*FMath::Min(To.Size(), (GunReach < 9000. ? 74. : 104.)+(Mine.bAtWall ? 16. : 0.)), FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(5.f), Query);
		// (Turning or walking, the barrel is not yet where they look: the barrel itself, then.)
		FVector Tip, Along;
		const bool bIn = !bMet && Now.Low < .05 && MuzzleLine(Tip, Along) && GetWorld()->LineTraceSingleByChannel(Hit, From, Tip+Along*4., ECC_Visibility, Query);
		if (bMet || bIn) { Mine.bAtWall = true; Mine.WallOff = bIn ? -.6 : 0.; }
		// (Standing or kneeling with nothing but a wall before the barrel is no place to stay.)
		if (bMet && Mind.Phase == FSpaceCoverMind::EPhase::Open && Mind.PhaseFor > .8) { Found->Cover.PlanIn = FMath::Min(Found->Cover.PlanIn, .3); }
		else if (Mine.bAtWall && (Mine.WallOff += .08) > .2) { Mine.bAtWall = false; }
	}
	// At a run a long one is carried across them and stands out half a metre to the left: up close before the chest until they are by. Looked at a little ahead
	// of where they are, and where the muzzle would be of itself, or it would come down again as soon as it was up.
	if (bPriorWallGun || !Found->bUseJogSprintDb || !bGunShown || GunReach < 9000. || Speed < 200. || Mind.Frame != GFrameCounter || (Mind.On() && Mind.Weight > .35) || Mine.Prone > .1 || bOver || bDrags) { Mine.bRunsBy = false; Mine.RunsIn = 0.; }
	else
	{
		const FVector Right = Up^Facing;
		FVector Tip, Along;
		if (Now.Up < .01 && MuzzleLine(Tip, Along))
		{
			const FVector From = Tip-FloorAt;
			Mine.Carried = FMath::VInterpTo(Mine.Carried, FVector(FMath::Clamp(From | Right, -80., 80.), FMath::Clamp(From | Facing, -30., 100.), FMath::Clamp(From | Up, 60., 190.)), Dt, 10.);
		}
		if ((Mine.RunsIn -= Dt) <= 0.)
		{
			Mine.RunsIn = .06;
			FCollisionQueryParams Query(FName(TEXT("FightRunGun")), false, this);
			Query.AddIgnoredActors(Everyone(GetWorld()));
			const FVector Chest1 = FloorAt+Up*122., Muzzle = FloorAt+Right*Mine.Carried.X+Facing*Mine.Carried.Y+Up*Mine.Carried.Z, Out = (Muzzle-Chest1).GetSafeNormal()*9.;
			bool bMet = false;
			for (const double T : {0., .13, .26})
			{
				FHitResult Hit;
				const FVector Ahead = Facing*(Speed*T);
				bMet = bMet || GetWorld()->LineTraceSingleByChannel(Hit, Chest1+Ahead, Muzzle+Ahead+Out, ECC_Visibility, Query);
			}
			if (bMet) { Mine.bRunsBy = true; Mine.RunsOff = 0.; }
			else if (Mine.bRunsBy && (Mine.RunsOff += .06) > .22) { Mine.bRunsBy = false; }
		}
	}
	Now.Up = FMath::FInterpConstantTo(Now.Up, Mine.bRunsBy ? 1. : 0., Dt, Mine.bRunsBy ? 5. : 2.4);
	const double LowTo = bSwaps ? (!SpaceFightSling::Shows() && Mine.SwapFor < SwapAt+.04 ? 1. : 0.) : bDrags ? 1. : bOver ? .75 : bEase ? Mine.LowTo : Mine.bAtWall ? 1. : 0.;
	Now.Low = FMath::FInterpConstantTo(Now.Low, LowTo, Dt, bSwaps ? 2.9 : bOver || Mine.bAtWall ? 4.5 : LowTo > Now.Low ? 1.1 : 2.6);
	{
		// (They come up out of it into the crouch behind whatever it was.)
		const bool bDash = Mind.Phase == FSpaceCoverMind::EPhase::Dash && Mind.Frame == GFrameCounter;
		if (!bDash || Mind.Legs.IsEmpty()) { Mine.bSliding = false; }
		const bool bAnew = Now.Slide < .02;
		static const bool bPriorSwing = FParse::Param(FCommandLine::Get(), TEXT("PriorSlideSwing"));
		Now.Slide = FMath::FInterpConstantTo(Now.Slide, Mine.bSliding ? 1. : 0., Dt, Mine.bSliding ? (bPriorSwing ? 5.5 : 3.6) : 2.6); // (5.5: the hips dropped faster than anybody falls)
		// (Somebody already down keeps the way they have and only comes round slowly. Taken over from frame to frame, a step aside for somebody threw the whole back over and back again.)
		static const bool bPriorWay = FParse::Param(FCommandLine::Get(), TEXT("PriorSlideWay"));
		if (Mine.bSliding && !MoveDir.IsNearlyZero())
		{
			const FVector To = FVector::VectorPlaneProject(MoveDir, Up).GetSafeNormal(UE_SMALL_NUMBER, Facing);
			// (Asked after the first step of it, that was never so: whoever slid a second time slid the way of the first, once with the legs trailing and
			// both feet half a metre in the ground.)
			static const bool bPriorAnew = FParse::Param(FCommandLine::Get(), TEXT("PriorSlideAnew"));
			if (bPriorWay || (bAnew && !bPriorAnew) || Now.Slide < .06 || Now.SlideWay.IsNearlyZero()) { Now.SlideWay = MoveDir; }
			else
			{
				const double Off = FMath::Atan2((Now.SlideWay^To) | Up, Now.SlideWay | To);
				Now.SlideWay = FQuat(Up, FMath::Clamp(Off, -1.6*Dt, 1.6*Dt)).RotateVector(FVector::VectorPlaneProject(Now.SlideWay, Up)).GetSafeNormal(UE_SMALL_NUMBER, To);
			}
		}
		if (Now.Slide > 0. && Mind.bSpot) { const double Into = -(Now.SlideWay | Mind.Spot.Normal); Now.SlideRoom = Into > .1 ? FMath::Max(0., (FloorAt-Mind.Spot.WallCm) | Mind.Spot.Normal)/Into : 200.; }
	}
	Now.Prone = FMath::SmoothStep(0., 1., Mine.Prone);
	// Up again more evenly, with a hand to the ground. (All of what anybody sees of it went by in half a second, both hands on the rifle: they rose out of the ground.)
	static const bool bPriorProneUp = FParse::Param(FCommandLine::Get(), TEXT("PriorProneUp"));
	if (!bPriorProneUp) { Now.Prone = FMath::Lerp(Now.Prone, FMath::Clamp(Mine.Prone, 0., 1.), .55); }
	const bool bPushes = !bPriorProneUp && !Mine.bProne && Mine.RunFor <= 0. && ReloadFor <= 0. && Mine.Prone > .42 && Mine.Prone < .985;
	Now.ProneUp = FMath::FInterpConstantTo(Now.ProneUp, bPushes ? 1. : 0., Dt, bPushes ? 5.5 : 3.6);
	if (Mine.Over.bOn) { Now.OverGone = (GetActorLocation()-Mine.Over.From) | Mine.Over.Way; } // (by where the body is, for the hand and the feet)
	// Landed: the feet stay where they came down while the body goes on over them, and are given back to the walk within a third of a second.
	else if (Now.OverLegs > 0.) { Now.OverLegs = Mine.bFloored ? 0. : FMath::Max(0., Now.OverLegs-Dt/.32); Now.OverAt = 1.; Now.OverGone = (GetActorLocation()-Mine.Over.From) | Mine.Over.Way; }
	Pose.Fight = Now;
	Pose.Fight.Low = FMath::SmoothStep(0., 1., Now.Low);
	// The springs do the flinch now. The clip is only for the hard ones, and under them.
	Pose.HitReactWeightScale = Found->HitReactSeverity > 0 ? .55f : 0.f;
}

/** Patched up, and on their feet again by themselves. */
bool ASpaceNpc::RiseFromGround(const double Dt)
{
	if (Berth || !bLaidDown || RiseFor <= 0.) { return false; }
	if (RiseFor >= SpaceDowned::RiseSec-UE_KINDA_SMALL_NUMBER)
	{
		// (Helped up in the middle of it they come up as far as a crouch as well.)
		Acts().bLowRise = ShotsAbout(); Acts().bFromBelly = false; Acts().Fell.Weight = 0.;
		if (!PickRise(false)) { Acts().bLowRise = false; }
	}
	RiseFor -= Dt*(Acts().bFilmed ? SpaceDowned::RiseSec/Acts().FilmedSecs : 1.25); // (nobody dawdles in the middle of a fight)
	PoseEveryFrame(true); // (as for those thrown down: at the end of it one was drawn a metre under the ground for a frame)
	const double T = 1.-FMath::Max(RiseFor, 0.)/SpaceDowned::RiseSec;
	if (Acts().bFilmed) { WearRise(SpaceFightLie::At(Acts().Lies, LaidScale, 0.), T, false); }
	else { WearGround(SpaceFightLie::Rise(Acts().Lies, T, LaidScale), 1., 1.-FMath::SmoothStep(.35, .9, T)); }
	if (RiseFor <= 0.)
	{
		const bool bLow = Acts().bFilmed && Acts().bLowRise;
		static const bool bPriorOnto = FParse::Param(FCommandLine::Get(), TEXT("PriorOntoKnee"));
		const bool bOnto = !bPriorOnto && bLow && Mood == EMood::Fight;
		if (bOnto && !Acts().bUpNext) { Acts().bUpNext = true; RiseFor = 1.e-4; return true; }
		Acts().bUpNext = false;
		StandRisen();
		if (Acts().Fell.bLoose) { SettleLoose(); }
		Acts().Fell = {};
		if (bLow) { KneelRisen(); }
		bLaidDown = false;
		Acts().bWounded = Acts().bLies = false;
		Acts().Lies = {};
		// (On their feet with the weapon in hand, there is none lying about.)
		if (AActor* Lay = Acts().Weapon.Get(); Lay && GunBite > 0.) { Lay->Destroy(); }
		ShapeBehindCover(false);
		if (USpaceAnimInstance* Pose = Cast<USpaceAnimInstance>(Body->GetAnimInstance())) { Pose->Ride.bOn = false; }
		SetActorLocationAndRotation(FloorAt+Up*(90.*FMath::Max(GetActorScale3D().Z, .5)), FRotationMatrix::MakeFromZX(Up, Facing).ToQuat());
		if (bOnto) { return false; }
	}
	return true;
}

bool ASpaceNpc::KneelsThere() const
{
	// (People running by pushed somebody who was tending a wounded friend a hand's breadth along: they stood up, stepped after it and knelt down again.)
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorKneelsThere"));
	const FNpcCombatRuntimeState* Fought = bPrior ? nullptr : FindNpcCombatState(this);
	if (!Fought || Berth) { return false; }
	const FSpaceFightActs& Its = Fought->Acts;
	return (Its.Help == FSpaceFightActs::EHelp::Tend && Its.HelpAt > 0.) || Its.After == FSpaceFightActs::EAfter::Kneel || (Its.GivenUpFor > 0. && Its.KneelIn <= 0. && Its.GoesFor <= 0.);
}

bool ASpaceNpc::GoingOver() const { const FNpcCombatRuntimeState* Fought = FindNpcCombatState(this); return Fought && Fought->Acts.Vaulting(); }

/** The body trails its place by a stride at a run (SpaceBodyCoast.h). Whoever falls, falls from where they are seen to be. */
void ASpaceNpc::StandWhereSeen()
{
	FVector Floor;
	if (!Coast.Off.IsNearlyZero(1.) && FloorUnder(FloorAt+Coast.Off, Floor)) { FloorAt = Floor; }
	Coast = {};
}

bool ASpaceNpc::LiesProne() const { const FNpcCombatRuntimeState* Fought = FindNpcCombatState(this); return Fought && Fought->Acts.Prone > .4; }

/** Dead where they were lying already: no second fall, only the last of the breath out of them. */
bool ASpaceNpc::LieDead()
{
	if (Berth || !bLaidDown) { return false; }
	const FSpaceFightActs& Mine = Acts();
	// (Killed on the way down: down they go.)
	if (Mine.Fell.bLoose && Fall && !Fall->IsAtRest()) { if (DeadFor <= 0.) { Fall->Dies(); } return false; }
	// The breath goes out of them and so does everything that held a knee up or a hand on the belly: they come to lie as a body does. (They kept
	// the pose they had been waiting in, for good, and looked asleep.)
	static const bool bPriorSlack = FParse::Param(FCommandLine::Get(), TEXT("PriorSlack"));
	if (!bPriorSlack && !Fall && bIsMetaHumanBody && Body)
	{
		Fall = NewObject<USpaceFallComponent>(this);
		Fall->RegisterComponent();
		Fall->Begin(Body, HeldPropMeshComp && HeldPropMeshComp->IsVisible() ? HeldPropMeshComp.Get() : nullptr, -Facing, 0., FightGravity(*this));
		if (Fall->IsLoose())
		{
			if (USpaceAnimInstance* Pose = Cast<USpaceAnimInstance>(Body->GetAnimInstance())) { Pose->Ride.bOn = false; }
		}
		else { Fall->Abandon(); } // (too far off to tell: they stay as they are)
	}
	if (Fall && Fall->IsLoose()) { return false; }
	if (Mine.Fell.Take)
	{
		const double Weight = Mine.Fell.Weight;
		if (!Mine.bRising) { WearGround(Mine.Fell.Last, 0., 1.); LayClip(Weight); LieStill(); return true; }
	}
	const double T = Mine.bWounded ? 1. : FMath::Clamp((Mine.bRising ? 1.-Mine.FlooredFor/(Mine.bFilmed ? Mine.FilmedSecs : UpAgainSec) : Mine.FlooredFor/FlooredSec)+DeadFor/.5, 0., 1.);
	WearGround(Mine.bWounded ? SpaceFightLie::Fall(Mine.Lies, 1., LaidScale, 0.) : SpaceFightDown::Thrown(T, LaidScale, 0.), 1., 1.);
	return true;
}

/** Shot down, with somebody of theirs about who might do something for them: down, and not dead. */
bool ASpaceNpc::FallsWounded(const double Damage)
{
	if (Acts().bFloored && (Acts().bRising || Acts().bFromBelly || (Acts().Fell.Take && Acts().Fell.Lies == FSpaceFightFall::ELies::Belly))) { return false; } // (hit again on the way up, or face down: that was it)
	if (!FightActsOn() || Berth || !bIsMetaHumanBody || !bFighter || Damage > 60. || bSurrendered || Chance() > (FSpaceFightActs::More() && !GetNpcCombatState(this).Cover.On() ? .85 : .55)) { return false; } // (shot down between two walls is where somebody has to be fetched from)
	for (AActor* Each : Everyone(GetWorld()))
	{
		const ASpaceNpc* Mate = Cast<ASpaceNpc>(Each);
		if (Mate && Mate != this && Mate->Side() == Side() && !Mate->IsOutOfIt() && Mate->IsFighter() && FVector::Dist(Mate->FloorAt, FloorAt) < 2500.) { return true; }
	}
	return false;
}

/** Whether something low on the straight way there can be gone over, and from where. */
bool ASpaceNpc::VaultOn(const FVector& ToCm, FVector& Take, FVector& Land) const
{
	const FSpaceFightCost::FScope Cost(FSpaceFightCost::Vault);
	if (!FightActsOn() || !bIsMetaHumanBody || Acts().Leg[0]+Acts().Leg[1] > .3) { SpaceFightWhy::Note(TEXT("vault"), TEXT("lame (both legs, .3 is the most)"), Acts().Leg[0]+Acts().Leg[1]); return false; }
	const FVector Gap = FVector::VectorPlaneProject(ToCm-FloorAt, Up), Straight = Gap.GetSafeNormal();
	if (Gap.Size() < 220. || FMath::Abs((ToCm-FloorAt) | Up) > 40.) { SpaceFightWhy::Note(TEXT("vault"), TEXT("no run-up (cm to go, 220 is the least)"), Gap.Size()); return false; }
	FCollisionQueryParams Query(FName(TEXT("FightVault")), false, this);
	Query.AddIgnoredActors(Everyone(GetWorld()));
	FHitResult Hit;
	if (GetWorld()->SweepSingleByChannel(Hit, FloorAt+Up*160., ToCm+Up*160., FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(26.f), Query)) { SpaceFightWhy::Note(TEXT("vault"), TEXT("what is in the way is taller than a person")); return false; }
	if (!GetWorld()->SweepSingleByChannel(Hit, FloorAt+Up*48., ToCm+Up*48., FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(14.f), Query) || Hit.bStartPenetrating) { return false; }
	const FVector Flat = FVector::VectorPlaneProject(Hit.ImpactNormal, Up).GetSafeNormal();
	if ((Flat | Straight) > -.8) { SpaceFightWhy::Note(TEXT("vault"), TEXT("they would come at it slantwise (-1 is straight on, -.8 is the most)"), Flat | Straight); return false; } // (not at a slant)
	if (!FloorUnder(FloorAt+Straight*FMath::Max(0., Hit.Distance-52.), Take)) { return false; }
	FSpaceTraversalProbeParams Ask;
	Ask.ActorFeetLocationCm = Take;
	Ask.ForwardDir = Straight;
	Ask.UpVector = Up;
	Ask.ApproachSpeedCmS = 330.f;
	Ask.CapsuleRadiusCm = 26.f;
	const FSpaceTraversalProbeResult Found = FSpaceTraversalProber::ProbeWorld(GetWorld(), Ask, this);
	if (!Found.bValid || (Found.Action != ESpaceTraversalAction::VaultCover && Found.Action != ESpaceTraversalAction::HurdleLow)) { SpaceFightWhy::Note(TEXT("vault"), TEXT("not a thing to be gone over (height, cm)"), Found.ObstacleHeightCm); return false; }
	SpaceFightWhy::Note(TEXT("vault"), TEXT("could have, and it was one of the ways weighed"));
	Land = Found.LandingPoint;
	return true;
}
