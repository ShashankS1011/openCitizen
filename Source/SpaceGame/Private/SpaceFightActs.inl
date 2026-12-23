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
	if (Each.Who.IsValid() && Each.Who.Get() != Who && !Each.Who->IsOutOfIt() && Each.Until > Now && Each.Until < Now+60.) { return false; }
	Each = {Who, Now+16.};
	return true;
}

FSpaceFightActs& ASpaceNpc::Acts() const { return GetNpcCombatState(this).Acts; }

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
	Mind.Flinch = FMath::Max(Mind.Flinch, .5+.5*Hard);
	Mind.MissFromCm = FromCm;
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
	ReloadFor = BurstLeft = 0;
	PickFall(FromCm);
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
	const FVector Ahead = FQuat(Up, FallTurn).RotateVector(FVector::VectorPlaneProject(FallFaceM, Up).GetSafeNormal(UE_SMALL_NUMBER, Facing)), Side = Ahead^Up;
	const SpaceFightLie::FHow How = Mine.bWounded ? Mine.Lies : SpaceFightLie::FHow{};
	const uint32 Taste = static_cast<uint32>(FMath::Clamp(Chance(), 0., .999)*4.);
	FCollisionQueryParams Query(FName(TEXT("FightRise")), false, this);
	Query.AddIgnoredActors(Everyone(GetWorld()));
	for (uint32 I = 0; I < 4; ++I)
	{
		SpaceFightRise::FTake Take = SpaceFightRise::Pick(How, Taste^I);
		if (bArmed && How.Kind != SpaceFightLie::Curled && !SpaceFightRise::bPushesLeft(Take)) { Take.bOther = !Take.bOther; }
		const SpaceBerth::FPoint Off = SpaceFightRise::Ends(Take, LaidScale);
		FVector To;
		FHitResult Hit;
		if (!FloorUnder(FloorAt+Side*(Off.X*100.)+Ahead*(Off.Y*100.), To) || FMath::Abs((To-FloorAt) | Up) > 18.) { continue; }
		if (GetWorld()->SweepSingleByChannel(Hit, FloorAt+Up*75., To+Up*75., FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(26.f), Query)) { continue; }
		bool bTaken = false;
		for (AActor* Each : Everyone(GetWorld()))
		{
			const ASpaceNpc* Other = Cast<ASpaceNpc>(Each);
			if (Other && Other != this && FVector::Dist(Other->FloorAt, To) < 52.) { bTaken = true; break; }
		}
		if (bTaken) { continue; }
		Mine.bFilmed = true;
		Mine.Filmed = Take;
		Mine.FilmedTo = To;
		// (Filmed taking their time. With shots going by, it is done half as fast again.)
		Mine.FilmedSecs = Take.Secs()/.84/(bArmed ? 1.5 : 1.3);
		return true;
	}
	return false;
}

void ASpaceNpc::WearRise(const SpaceBerth::FPose& Lies, const double T, const bool bArmed)
{
	const FSpaceFightActs& Mine = Acts();
	SpaceBerth::FPose Way = SpaceFightRise::Sample(Mine.Filmed, Lies, SpaceDowned::Rise(1., LaidScale), T, LaidScale);
	if (bArmed)
	{
		const SpaceBerth::FPose Holds = SpaceFightDown::Up(T, LaidScale); // (the weapon held clear of the ground)
		Way.Elbow[1] = Holds.Elbow[1];
		Way.Wrist[1] = Holds.Wrist[1];
	}
	const FVector Lay = FloorAt;
	FloorAt += Up*(((Mine.FilmedTo-Lay) | Up)*FMath::SmoothStep(.45, .8, T));
	WearGround(Way, 1., 1.-FMath::SmoothStep(.3, .74, T));
	FloorAt = Lay;
}

/** Up: from now on their place is where their feet are. */
void ASpaceNpc::StandRisen()
{
	FSpaceFightActs& Mine = Acts();
	if (!Mine.bFilmed) { return; }
	Mine.bFilmed = false;
	FloorAt = WalkedFrom = Mine.FilmedTo;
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
	if (!Mine.bRising)
	{
		const double T = FMath::Clamp(Mine.FlooredFor/(Mine.Flung > 0. ? FlooredSec*.76 : FlooredSec), 0., 1.), Air = FMath::Clamp(Mine.FlooredFor/LoftSec, 0., 1.);
		const FVector Stood = FloorAt;
		FloorAt += Up*(Mine.Flung*4.*Air*(1.-Air));
		WearGround(SpaceFightDown::Thrown(T, LaidScale, 0.), FMath::SmoothStep(0., .5, T), FMath::SmoothStep(.3, .8, T));
		FloorAt = Stood;
		// Dazed for a moment, the longer the worse it was; not up into a charge that is still there.
		SpaceFightCharge::FNear Near;
		const bool bWait = SpaceFightCharge::Nearest(*GetWorld(), FloorAt+Up*30., 700., Near) && Near.Left > 0.;
		if (Mine.FlooredFor > FlooredSec+.35+1.1*Mine.Pain && !bWait) { Mine.bRising = true; Mine.FlooredFor = 0.; Mine.Shove = FVector::ZeroVector; PickRise(true); }
	}
	else
	{
		const double T = FMath::Clamp(Mine.FlooredFor/(Mine.bFilmed ? Mine.FilmedSecs : UpAgainSec), 0., 1.);
		if (Mine.bFilmed) { WearRise(SpaceFightDown::Thrown(1., LaidScale, 0.), T, true); }
		else { WearGround(SpaceFightDown::Up(T, LaidScale), 1., 1.-FMath::SmoothStep(.35, .9, T)); }
		if (T >= 1.)
		{
			Mine.bFloored = Mine.bRising = false;
			Mine.Seen |= FSpaceFightActs::GotUp;
			StandRisen();
			bLaidDown = false;
			ShapeBehindCover(false);
			if (USpaceAnimInstance* Pose = Cast<USpaceAnimInstance>(Body->GetAnimInstance())) { Pose->Ride.bOn = false; }
			SetActorLocationAndRotation(FloorAt+Up*(90.*FMath::Max(GetActorScale3D().Z, .5)), FRotationMatrix::MakeFromZX(Up, Facing).ToQuat());
			GetNpcCombatState(this).Cover.PlanIn = 0.;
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
	UE_LOG(LogTemp, Display, TEXT("[lies] %s way %d other %d wall %.2f aside %.2f fast %d lame %d"), *Name(), Mine.Lies.Kind, Mine.Lies.bOther, Mine.Lies.Wall, Aside, bFast, bLame);
}

static double FightGravity(const ASpaceNpc& Who);

/** Shot down on the ground and not killed: they lie where they fell until somebody of theirs gets to them, or it is over. */
void ASpaceNpc::TickDownedGround(const double Dt)
{
	FSpaceFightActs& Mine = Acts();
	FSpaceCoverMind& Mind = GetNpcCombatState(this).Cover;
	if (DownedFor <= 0. && !Mine.bBuckles)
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
	if (!Mine.bLies || DownedFor <= 0.) { PickLie(); }
	if (bGunShown)
	{
		if (const UStaticMeshComponent* Held = GetHeldPropMeshComponent(); Held && Held->IsVisible()) { Mine.Weapon = SpaceFightCharge::Drop(*GetWorld(), *Held, Facing*35.+(Up^Facing)*45.+Up*30., Up, FightGravity(*this)); }
		ShowGun(false);
	}
	DownedFor += Dt;
	MeasureLaid();
	const double Now = GetWorld()->GetTimeSeconds();
	const bool bHauledNow = Mine.bHauled && Now-Mine.HauledAt < .2;
	Mine.Lifted = FMath::FInterpConstantTo(Mine.Lifted, bHauledNow ? 1. : 0., Dt, 2.2); // (lifted, as far as the one who lies there goes)
	const double T = FMath::Clamp(DownedFor/SpaceDowned::FallSec, 0., 1.);
	const SpaceBerth::FPose Lies = SpaceFightLie::Fall(Mine.Lies, T, LaidScale, DownedFor);
	Mine.bWounded = true;
	PoseEveryFrame(DownedFor < SpaceDowned::FallSec+.3 || Mine.Lifted > 0. || FSpaceDailyLife::SeenCm(*this) < 3000.);
	if (Mine.Lifted <= .001) { Mine.bHauled = false; WearGround(Lies, FMath::SmoothStep(0., .5, T), FMath::SmoothStep(.3, .8, T)); return; }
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

/** Where the collar is of somebody lying on their back, and which way they lie. */
static FVector CollarOf(const ASpaceNpc& Mate)
{
	const USkeletalMeshComponent* Body = Mate.BodyMesh();
	return Body && Body->DoesSocketExist(TEXT("clavicle_l")) ? (Body->GetSocketLocation(TEXT("clavicle_l"))+Body->GetSocketLocation(TEXT("neck_01")))*.5 : Mate.GetActorLocation();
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
	if (!Mate || !Mate->bDowned || Mate->IsDead() || Mind.Stress > .97 || Mine.HelpFor > 22.) { LetGoOfMate(); SpaceCoverSquad::MoveDone(this); return false; }
	Mine.HelpFor += Dt;
	if (Target) { SpaceCoverSquad::AskMove(this, Side(), Now); } // (the others keep heads down for as long as it takes)
	Mind.Stress = FMath::Max(0., Mind.Stress-Dt*.3);
	FSpaceFightActs& Theirs = Mate->Acts();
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
	const FVector Beside = Mate->FloorAt-Mate->Facing*62.+(Up^Mate->Facing)*(Mine.TendSide*58.);
	// (On the side where there is room for them. The wounded lie close to walls, and whoever knelt between the two was in the wall.)
	static const bool bPriorTendRoom = FParse::Param(FCommandLine::Get(), TEXT("PriorTendRoom"));
	const auto Roomy = [&](const int32 Side1)
	{
		if (bPriorTendRoom || Side1 == 0) { return Side1; }
		FCollisionQueryParams Query(FName(TEXT("FightTend")), false, this);
		Query.AddIgnoredActors(Everyone(GetWorld()));
		const auto Shut = [&](const int32 S) { return GetWorld()->OverlapBlockingTestByChannel(Mate->FloorAt-Mate->Facing*62.+(Up^Mate->Facing)*(S*58.)+Up*70., FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(34.f), Query); };
		return Shut(Side1) && !Shut(-Side1) ? -Side1 : Side1;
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
		const FVector Goal = Mine.bHaul ? Collar+Head*46.-Up*((Collar-Mate->FloorAt) | Up) : Beside;
		while (Mine.WayRound.Num() > 1 && FVector::VectorPlaneProject(Mine.WayRound[0]-FloorAt, Up).Size() < 60.) { Mine.WayRound.RemoveAt(0); }
		const bool bVia = Mine.WayRound.Num() > 1;
		const double Left = Walk(bVia ? Mine.WayRound[0] : Goal, bVia || FVector::Dist(Goal, FloorAt) > 200. ? RunCm*1.05 : TrotCm*.8);
		bRunning = Speed > 200.;
		bArmed = true;
		static const bool bPriorHelpLook = FParse::Param(FCommandLine::Get(), TEXT("PriorHelpLook"));
		if (Speed > 60.) { Look = MoveDir; }
		else if (!bPriorHelpLook)
		{
			// (Never the barrel at their friend: kept from getting there by a block, they stood over it with the rifle pointed down through it.)
			Look = Target ? Target->GetActorLocation()-GetActorLocation() : FVector::VectorPlaneProject(Look, Up);
			if (Target) { Crouch = FMath::FInterpConstantTo(Crouch, .8, Dt, 2.2); }
		}
		if (!bVia && Left < 12.) { Mine.Help = Mine.bHaul ? EHelp::Drag : EHelp::Tend; Mine.HelpAt = 0.; }
		// No nearer for half a second: round to their other side; and still no nearer, then not at all. (They stood before the wall between them for
		// twenty seconds with both arms in it, gave up, and picked the same one again.)
		static const bool bPriorStuck = FParse::Param(FCommandLine::Get(), TEXT("PriorHelpStuck"));
		const double Whole = FVector::VectorPlaneProject(Goal-FloorAt, Up).Size();
		if ((bVia || Mine.RoundFor > 0.) && Speed > 60. ? true : Whole < Mine.HelpLeft-4.) { Mine.HelpLeft = FMath::Min(Mine.HelpLeft, Whole); Mine.HelpStuck = 0.; }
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
		Theirs.bHauled = true;
		Theirs.HauledAt = Now;
		bArmed = true;
		const FVector Goal = Mine.HavenCm;
		if (Mine.HelpAt > .75)
		{
			const FVector Was = FloorAt;
			const double Left = Walk(Goal, 92.);
			const FVector Went = FloorAt-Was;
			// They come after, and swing round in line behind.
			FVector Floor;
			const FVector Trail = FVector::VectorPlaneProject(Mate->FloorAt-FloorAt, Up);
			const double Apart = Mine.HaulGap;
			if (Mate->FloorUnder(FloorAt+Trail.GetSafeNormal()*Apart, Floor)) { Mate->FloorAt = Floor; }
			Mate->FallFaceM = FMath::VInterpNormalRotationTo(Mate->FallFaceM, FQuat(Up, -Mate->FallTurn).RotateVector(Trail.GetSafeNormal()), Dt, 70.f);
			Theirs.HaulWay += Went.Size()*.01;
			Mine.Seen |= FSpaceFightActs::Hauled;
			if (Left < 14. || (Speed <= 0. && Mine.HelpAt > 1.6)) { Mine.Help = EHelp::Tend; Mine.HelpAt = 0.; Theirs.bHauled = false; Mine.TendSide = Roomy(1); Say(TEXT("Got you. Stay with me."), 2500.); }
		}
		else { Mine.HaulGap = FMath::Clamp(FVector::VectorPlaneProject(Mate->FloorAt-FloorAt, Up).Size(), 60., 175.); }
		Look = Collar-(GetActorLocation()+Up*EyeCm);
	}
	else
	{
		const FVector Gap = FVector::VectorPlaneProject(Beside-FloorAt, Up);
		if (Mine.HelpAt <= 0. && Gap.Size() > 10.) { Walk(Beside, 120.); }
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
	for (int32 I = 0; I < 30; ++I)
	{
		const double Turn = ((I%10)-4.5)*.30, Far = 170.+130.*(I/10);
		FVector Floor;
		if (!FloorUnder(NearCmAt+FQuat(Up, Turn).RotateVector(Away)*Far, Floor) || FMath::Abs((Floor-NearCmAt) | Up) > 60.) { continue; }
		if (Sheltered(Floor, From) < .5 || Far+FMath::Abs(Turn)*60. > Best) { continue; }
		FHitResult Hit;
		if (GetWorld()->SweepSingleByChannel(Hit, NearCmAt+Up*70., Floor+Up*70., FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(34.f), Query)) { continue; }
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
		Mine.WasSpeed = 0.;
		Mine.HandWas = FVector::ZeroVector;
		Say(Chance() < .5 ? TEXT("Charge out!") : TEXT("Heads down, throwing!"), 4000.);
	}
	Mine.ThrowFor += Dt;
	if (!Mine.bAway)
	{
		// Gone when the hand is at its fastest on the way forward.
		const FVector Hand = Body->GetSocketLocation(TEXT("hand_l"));
		const FVector Way = FVector::VectorPlaneProject(Mine.ThrowCm-FloorAt, Up).GetSafeNormal();
		const double Speed = Mine.HandWas.IsZero() || Dt <= 0. ? 0. : ((Hand-Mine.HandWas) | (Way+Up*.3))/Dt;
		Mine.HandWas = Hand;
		const bool bPast = Mine.ThrowFor > .8 && Mine.WasSpeed > 260. && Speed < Mine.WasSpeed;
		Mine.WasSpeed = Speed;
		if (bPast || Mine.ThrowFor > 1.15)
		{
			SpaceFightCharge::Throw(Mine.InHand, Mine.ThrowCm, Up, FightGravity(*this), Mine.Loft);
			Mine.bAway = true;
			Mine.InHand = 0;
			Mine.Seen |= FSpaceFightActs::Threw;
		}
	}
	if (Mine.ThrowFor > 1.5)
	{
		Mine.ThrowFor = -1.;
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
		const double Reach = FMath::Max(0., Near.Left-.25)*RunCm*.8;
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
		if (U >= 1.) { Over.bOn = false; Mine.Body.Over = 0.; FloorAt = Over.To; }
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
	Mine.Prone = FMath::FInterpConstantTo(Mine.Prone, Mine.bProne ? 1. : 0., Dt, Mine.bProne ? .95 : Mine.RunFor > 0. ? 1.9 : bPriorProneUp ? .85 : .70);
}

/** True when something has the whole of them this frame, and the fight has to wait. */
bool ASpaceNpc::TickFightActs(const double Took, AActor* Target)
{
	if (!FightActsOn() || Berth) { return false; }
	const double Dt = FMath::Min(Took, .05);
	FNpcCombatRuntimeState& State = GetNpcCombatState(this);
	FSpaceFightActs& Mine = State.Acts;
	FSpaceCoverMind& Mind = State.Cover;
	const bool bWildSide = RawRole == TEXT("raider") || bLeavesWhenBroken || SideCache == static_cast<int32>(ESpaceFaction::Kites);
	TickSwap(Dt);
	TickProne(Dt, Target);
	KnowFighter(State, AppearanceSeed+static_cast<uint32>(PersonId), !bWildSide && (RawRole == TEXT("guard") || bCrew || Skill >= 2), bWildSide);
	if (TickFloored(Dt)) { return true; }
	if (TickVault(Dt)) { return true; }
	if (TickDodge(Dt)) { return true; }
	// (The moment it is lost is when they are hit. Asked a second later, they were dead.)
	if (Target && ShouldYield(Target)) { LeaveCover(); Mine.ReelFor = 0.; GiveUpArms(); return true; }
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
	Mine.bReels = false;
	if (GunBite > 0. && TickStrike(Dt, Target)) { return true; }
	if (GunBite > 0. && TickHelp(Dt, Target)) { return true; }
	if (Target) { TickThrow(Dt, Target); }
	return false;
}

/** So near that a rifle is no use as one. Two people stood with the barrels in each other's faces and went on aiming. Whether they strike out or give ground
 * goes by their nerve; it lands when the hand has come as far as it goes, if the other is still there. */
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
	if (Far > 128.) { return false; }
	const ASpaceNpc* Npc = Cast<ASpaceNpc>(Target);
	const TCHAR* Not = !bReady ? TEXT("not loaded yet") : Mine.StrikeNext > 0. ? TEXT("just did, or thought better of it") : (Facing | Gap.GetSafeNormal()) < .7 ? TEXT("not facing them yet")
		: Npc && (Npc->Acts().bFloored || Npc->IsOutOfIt() || Npc->HasGivenUp()) ? TEXT("they are down, or have given up") : Npc && Npc->Acts().StrikeFor >= 0. && !Npc->Acts().bStruck ? TEXT("they are being struck at themself")
		: !bGunShown || Crouch > .3 ? TEXT("on a knee, or nothing in hand") : Mind.Steps.Playing() && !Mind.Steps.Stopping() ? TEXT("in the middle of a step") : nullptr;
	if (Not) { SpaceFightWhy::Note(TEXT("strike out"), Not, Far); return false; }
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
	if (Chance() > .4+.5*Mind.Nerve+(Mine.bWild ? .15 : 0.)) { Mine.StrikeNext = .8+.6*Chance(); Mind.PlanIn = 0.; SpaceFightWhy::Note(TEXT("strike out"), TEXT("would sooner give ground (nerve)"), Mind.Nerve); return false; }
	Mind.Steps.Look(StepsAs(), Dt);
	if (!Mind.Steps.Strikes(StepsAs())) { return false; }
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
	Mine.GivenUpFor = 0.;
	Mine.Turning = 0.;
	Mine.YieldTo = Foe.IsValid() ? Foe->GetActorLocation() : FVector::ZeroVector;
	// (Hit on the way to a friend, they knelt there for the rest of the fight as the one who was seeing to them: nobody else came.)
	static const bool bPriorLetGo = FParse::Param(FCommandLine::Get(), TEXT("PriorYieldRoom"));
	if (!bPriorLetGo) { LetGoOfMate(); SpaceCoverSquad::MoveDone(this); Mine.KneelIn = 1.5; }
	GunBite = 0.;
	Surrender();
}

/** On their knees with their hands behind their head until whoever beat them has gone, or a good while. */
void ASpaceNpc::TickGivenUp(const double Dt)
{
	FSpaceFightActs& Mine = Acts();
	Mine.GivenUpFor += Dt;
	Mood = EMood::Calm;
	Crouch = 0.;
	// (Where they stand, and at once; they turn to those they give up to while the hands go up.)
	const FVector Toward = Mine.YieldTo.IsZero() ? Facing : FVector::VectorPlaneProject(Mine.YieldTo-FloorAt, Up).GetSafeNormal(UE_SMALL_NUMBER, Facing);
	const bool bTurned = Mine.YieldTo.IsZero() || SpaceFightTurn::Faces(Facing, Toward, Up, Mine.Turning, Dt);
	if (bTurned || Mine.GivenUpFor > 1.6) { Mine.YieldTo = FVector::ZeroVector; }
	// A step clear of the wall and of whoever lies there first. (They knelt with an elbow in the one and a knee in the other.)
	FVector Aside = FVector::ZeroVector;
	if (Mine.KneelIn > 0.)
	{
		Mine.KneelIn -= Dt;
		Aside = OffWalls(62.);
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
		if (Mate(420., 1500.) && Mine.Leg[0]+Mine.Leg[1] < 1. && Chance() < .7) { Some.Add(ECalm::Join); }
		for (int32 I = Some.Num()-1; I > 0; --I) { Some.Swap(I, FMath::Min(I, static_cast<int32>(Chance()*(I+1)))); }
		if (!Mine.bPutUp) { Mine.Calming.Add(ECalm::Half); }
		Mine.Calming.Append(Some);
		if (!Mine.bPutUp) { Mine.Calming.Add(ECalm::Away); }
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
		case ECalm::Join: Mine.CalmLong = 7.; Mine.LowTo = .92; Mine.Friend = Mate(420., 1500.); Mine.Pace = 0.; if (Mine.Friend.IsValid()) { GoTo(Mine.Friend->FloorAt); } else { Mine.CalmLong = 0.; } break;
		default: Mine.CalmLong = 1.5+.8*Chance(); Mine.LowTo = .92; break;
		}
	}
	Mine.CalmFor += Dt;
	const ECalm Now = Mine.Calming[Mine.CalmAt];
	double Speed = 0.;
	Look = Mine.CalmLook;
	if (Now == ECalm::Away) { Look = Facing; Mine.bPutUp |= Mine.CalmFor > .35; }
	if (Now == ECalm::Call && Mine.Friend.IsValid() && Mine.CalmFor > .5 && Mine.CalmFor-Dt <= .5) { Mine.Show(SpaceFightBody::EHand::Signal, Mine.CalmLook, 1.2); }
	if (Now == ECalm::Join)
	{
		const ASpaceNpc* Other = Mine.Friend.Get();
		const FVector Gap = Other ? FVector::VectorPlaneProject(Other->FloorAt-FloorAt, Up) : FVector::ZeroVector;
		const double Left = Gap.Size()-190.;
		Mine.Pace = FMath::FInterpConstantTo(Mine.Pace, FMath::Min(128., FMath::Sqrt(2.*160.*FMath::Max(Left, 0.))), Dt, 160.);
		if (!Other || Left < 8.) { Mine.CalmFor = FMath::Max(Mine.CalmFor, Mine.CalmLong); }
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
			const FVector At = Mid+Side1*(Mine.FallenSide*74.);
			const bool bFloor = FloorUnder(At, Floor) && FMath::Abs((Floor-Them.FloorAt) | Up) < 40.;
			if (bFloor || Try == 1) { Best = bFloor ? Floor : At; }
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
			if (!Fallen) { SpaceFightWhy::Note(TEXT("check a body"), TEXT("none of the others lay within 27 m")); }
			if (Fallen && Mine.Leg[0]+Mine.Leg[1] < .8 && SpaceFightSquad::AskLook(this, Side(), Now))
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
		ASpaceNpc* Them = Mine.Prisoner.Get();
		if (!Them || !Them->HasGivenUp() || Them->IsDead() || Mine.AfterFor > 45.) { Mine.Prisoner = nullptr; Mine.bLooked = true; SearchFacing = Facing; To(EAfter::Ease); break; }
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
		if (!bPriorCalm) { Speed = TickCalming(Dt, Look); }
		if (bPriorCalm ? Mine.AfterFor > 3.8 : Speed < 0. || Mine.AfterFor > 26.) { Speed = 0.; Mine.After = EAfter::None; Mine.bLooked = false; Mine.Fallen = nullptr; Mood = EMood::Calm; MoodFor = 0.; Errand = EErrand::None; Way.Reset(); }
		break;
	}
	// (And so do those who stand over somebody: one had the arm 20 cm in a wall for as long as they stood there.)
	static const bool bPriorGuardRoom = FParse::Param(FCommandLine::Get(), TEXT("PriorGuardRoom"));
	if (Speed <= 0. && (Mine.After == EAfter::Watch || (!bPriorGuardRoom && Mine.After == EAfter::Guard) || (Mine.After == EAfter::Ease && !Mine.bPutUp))) { Speed = PaceBack(Dt); }
	Crouch = FMath::FInterpConstantTo(Crouch, bBentToWork ? 1. : 0., Dt, 2.4);
	State.bBoundingToCover = State.bUseJogSprintDb = false;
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
	FNpcCombatRuntimeState* Found = const_cast<FNpcCombatRuntimeState*>(FindNpcCombatState(this));
	if (!Found) { return; }
	FSpaceFightActs& Mine = Found->Acts;
	const FSpaceCoverMind& Mind = Found->Cover;
	using namespace SpaceFightBody;
	const bool bAny = FightActsOn() && bIsMetaHumanBody && !Berth && (Mood != EMood::Calm || Mine.Pain > .02 || Mine.Body.HandWeight > 0. || Mine.Body.Low > 0.);
	FPose& Now = Mine.Body;
	PoseEveryFrame(bAny && (Mine.bFloored || (Mood != EMood::Calm && FSpaceDailyLife::SeenCm(*this) < 6000.)));
	if (!bAny) { Pose.Fight.bOn = false; return; }
	Mine.Jar = FMath::Max(0., Mine.Jar-Dt*.75);
	Mine.Pain = FMath::Max(0., Mine.Pain-Dt*(Mood == EMood::Calm ? .02 : .012));
	for (double& Leg : Mine.Leg) { Leg = FMath::Max(0., Leg-Dt*.006); }
	Mine.Spent = FMath::Clamp(Mine.Spent+Dt*(Speed > 330. ? .13 : Speed > 180. ? .03 : -.10), 0., 1.);
	Now.bOn = true;
	Now.LiveFrame = GFrameCounter;
	Now.Shots = static_cast<int32>(Found->RecoilPulseId);
	Now.Kick = GunReach < 9000. ? .75 : 1.;
	Now.Limp[0] = Mine.Leg[0];
	Now.Limp[1] = Mine.Leg[1];
	if (FMath::Max(Mine.Leg[0], Mine.Leg[1]) > .15 && Speed > 40.) { Mine.Seen |= FSpaceFightActs::Limped; }
	Now.Spent = FMath::FInterpTo(Now.Spent, FMath::Clamp(Mine.Spent+.3*Mine.Pain, 0., 1.), Dt, 2.);
	Now.Shaken = FMath::FInterpTo(Now.Shaken, Mind.Frame == GFrameCounter ? Mind.Stress*(1.15-Mind.Nerve) : 0., Dt, 3.);

	// --- the free hand: a sign while there is one to give, a collar, or a wound that hurts, in that order ---
	const bool bFree = ReloadFor <= 0. && HealFor <= 0. && !Mine.Throwing() && !bBentToWork && Mind.Out < .15 && Mind.Blind < .05 && BurstLeft <= 0;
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
	if (bDrags) { Now.HandCm = CollarOf(*Mine.Mate)+Up*7.; Now.HandWay = -Up; }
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
	const double LowTo = bSwaps ? (Mine.SwapFor < SwapAt+.04 ? 1. : 0.) : bDrags ? 1. : bOver ? .75 : bEase ? Mine.LowTo : 0.;
	Now.Low = FMath::FInterpConstantTo(Now.Low, LowTo, Dt, bSwaps ? 2.9 : bOver ? 4.5 : LowTo > Now.Low ? 1.1 : 2.6);
	{
		// (They come up out of it into the crouch behind whatever it was.)
		const bool bDash = Mind.Phase == FSpaceCoverMind::EPhase::Dash && Mind.Frame == GFrameCounter;
		if (!bDash || Mind.Legs.IsEmpty()) { Mine.bSliding = false; }
		Now.Slide = FMath::FInterpConstantTo(Now.Slide, Mine.bSliding ? 1. : 0., Dt, Mine.bSliding ? 5.5 : 2.6);
		// (Somebody already down keeps the way they have and only comes round slowly. Taken over from frame to frame, a step aside for somebody threw the whole back over and back again.)
		static const bool bPriorWay = FParse::Param(FCommandLine::Get(), TEXT("PriorSlideWay"));
		if (Mine.bSliding && !MoveDir.IsNearlyZero())
		{
			const FVector To = FVector::VectorPlaneProject(MoveDir, Up).GetSafeNormal(UE_SMALL_NUMBER, Facing);
			if (bPriorWay || Now.Slide < .06 || Now.SlideWay.IsNearlyZero()) { Now.SlideWay = MoveDir; }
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
	if (RiseFor >= SpaceDowned::RiseSec-UE_KINDA_SMALL_NUMBER) { PickRise(false); }
	RiseFor -= Dt*(Acts().bFilmed ? SpaceDowned::RiseSec/Acts().FilmedSecs : 1.25); // (nobody dawdles in the middle of a fight)
	PoseEveryFrame(true); // (as for those thrown down: at the end of it one was drawn a metre under the ground for a frame)
	const double T = 1.-FMath::Max(RiseFor, 0.)/SpaceDowned::RiseSec;
	if (Acts().bFilmed) { WearRise(SpaceFightLie::At(Acts().Lies, LaidScale, 0.), T, false); }
	else { WearGround(SpaceFightLie::Rise(Acts().Lies, T, LaidScale), 1., 1.-FMath::SmoothStep(.35, .9, T)); }
	if (RiseFor <= 0.)
	{
		StandRisen();
		bLaidDown = false;
		Acts().bWounded = Acts().bLies = false;
		Acts().Lies = {};
		// (On their feet with the weapon in hand, there is none lying about.)
		if (AActor* Lay = Acts().Weapon.Get(); Lay && GunBite > 0.) { Lay->Destroy(); }
		ShapeBehindCover(false);
		if (USpaceAnimInstance* Pose = Cast<USpaceAnimInstance>(Body->GetAnimInstance())) { Pose->Ride.bOn = false; }
		SetActorLocationAndRotation(FloorAt+Up*(90.*FMath::Max(GetActorScale3D().Z, .5)), FRotationMatrix::MakeFromZX(Up, Facing).ToQuat());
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
	return (Its.Help == FSpaceFightActs::EHelp::Tend && Its.HelpAt > 0.) || Its.After == FSpaceFightActs::EAfter::Kneel || (Its.GivenUpFor > 0. && Its.KneelIn <= 0.);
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
	const double T = Mine.bWounded ? 1. : FMath::Clamp((Mine.bRising ? 1.-Mine.FlooredFor/(Mine.bFilmed ? Mine.FilmedSecs : UpAgainSec) : Mine.FlooredFor/FlooredSec)+DeadFor/.5, 0., 1.);
	WearGround(Mine.bWounded ? SpaceFightLie::Fall(Mine.Lies, 1., LaidScale, 0.) : SpaceFightDown::Thrown(T, LaidScale, 0.), 1., 1.);
	return true;
}

/** Shot down, with somebody of theirs about who might do something for them: down, and not dead. */
bool ASpaceNpc::FallsWounded(const double Damage)
{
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
