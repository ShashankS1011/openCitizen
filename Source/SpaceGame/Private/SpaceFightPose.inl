// A body's answer to a fight (SpaceFightBody.h). It goes on after the weapon has been brought to bear and before the other hand takes hold
// of it, so that being hit, or the kick of a shot, is seen in the weapon as well, and the grip and the feet still end up where they belong.

using FFight = SpaceFightBody::FPose;

FFight FightInBody(const FFight& World, const FTransform& Frame)
{
	FFight Out = World;
	Out.Way = Frame.InverseTransformVectorNoScale(World.Way).GetSafeNormal();
	Out.HandWay = Frame.InverseTransformVectorNoScale(World.HandWay).GetSafeNormal();
	Out.SlideWay = Frame.InverseTransformVectorNoScale(World.SlideWay).GetSafeNormal();
	Out.OverWay = Frame.InverseTransformVectorNoScale(World.OverWay).GetSafeNormal();
	Out.HandCm = Frame.InverseTransformPosition(World.HandCm);
	if (!World.OtherCm.IsZero()) { Out.OtherCm = Frame.InverseTransformPosition(World.OtherCm); }
	return Out;
}

/** How a bone is turned from the way it hangs in the standing figure: X is then its left, Y ahead, Z up. */
FQuat FightTurnOf(const FCompactPose& Pose, const FCompactPoseBoneIndex Bone)
{
	FQuat Rest = FQuat::Identity;
	for (auto Each = Bone; Each.IsValid(); Each = Pose.GetParentBoneIndex(Each)) { Rest = Pose.GetBoneContainer().GetRefPoseTransform(Each).GetRotation()*Rest; }
	return (GetBoneCompTransform(Pose, Bone).GetRotation()*Rest.Inverse()).GetNormalized();
}

/** Off their feet, and on them again: from exactly how and where they were in the world, over a quarter of a second. */
struct FLaidJoin
{
	TArray<FQuat> Last, Gap;
	FVector At = FVector::ZeroVector, Off = FVector::ZeroVector;
	FQuat Turn = FQuat::Identity, Turned = FQuat::Identity;
	bool bHas = false, bFromGround = false;
	int32 Was = 0; // 0 on their feet, 1 on the ground as filmed, 2 going over something, 3 on the ground as worked out
	float Age = 10.f;

	void Apply(FCompactPose& Pose, const FTransform& BodyToWorld, const int32 Now, const float Dt, const FVector* Put = nullptr)
	{
		static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorLaidJoin"));
		constexpr float Length = .26f;
		const FCompactPoseBoneIndex Root = FindCompactBone(Pose, TEXT("pelvis"));
		const int32 N = Pose.GetNumBones();
		if (bPrior || !Root.IsValid()) { return; }
		const FTransform Hips = GetBoneCompTransform(Pose, Root);
		// (Laid on the ground, the body is put where its hips were last seen to be, and those are half way between the two poses: they are
		// told where they belong instead.)
		FVector Here = Put ? *Put : BodyToWorld.TransformPosition(Hips.GetLocation());
		FQuat Facing = (BodyToWorld.GetRotation()*Hips.GetRotation()).GetNormalized();
		if (Now != Was)
		{
			// (Whoever dies where they lay has their standing place up to a body's length from their hips: refused for that, they stood there for one frame.)
			static const bool bPriorDead = FParse::Param(FCommandLine::Get(), TEXT("PriorLieDead")), bTrace = FParse::Param(FCommandLine::Get(), TEXT("CoverTrace"));
			const double Most = (Was == 1 || Was == 3) && !bPriorDead ? 190. : 90.;
			const bool bJoins = bHas && Last.Num() == N && Dt < .22f && FVector::Dist(Here, At) < Most;
			if (bTrace && !bJoins && bHas) { UE_LOG(LogTemp, Display, TEXT("[join] from %d to %d refused: %d bones and %d before, %.3f s, the hips %.0f cm off"), Was, Now, N, Last.Num(), Dt, FVector::Dist(Here, At)); }
			bFromGround = bJoins && Was != 0 && Now == 0;
			Was = Now;
			if (bJoins)
			{
				Age = 0.f;
				Off = At-Here;
				Turned = (Turn*Facing.Inverse()).GetNormalized();
				Turned.EnforceShortestArcWith(FQuat::Identity);
				Gap.SetNumUninitialized(N, EAllowShrinking::No);
				for (int32 I = 0; I < N; ++I) { Gap[I] = (Last[I]*Pose[FCompactPoseBoneIndex(I)].GetRotation().Inverse()).GetNormalized(); Gap[I].EnforceShortestArcWith(FQuat::Identity); }
			}
		}
		else { Age += FMath::Max(Dt, 0.f); }
		// (Another level of detail has other bones: what was kept says nothing about those, and with more of them it was read past its end.)
		if (Age < Length && Gap.Num() != N) { Age = Length; }
		if (Age < Length || Put)
		{
			const double Then = Age < Length ? 1.-FMath::SmoothStep(0., 1., static_cast<double>(FMath::Min((Age+.016f)/Length, 1.f))) : 0.;
			for (int32 I = 0; I < N; ++I)
			{
				if (I <= Root.GetInt() || Then <= 0.) { continue; }
				FTransform& Bone = Pose[FCompactPoseBoneIndex(I)];
				Bone.SetRotation((FQuat::Slerp(FQuat::Identity, Gap[I], Then)*Bone.GetRotation()).GetNormalized());
			}
			Here += Off*Then;
			if (Then > 0.) { Facing = (FQuat::Slerp(FQuat::Identity, Turned, Then)*Facing).GetNormalized(); }
			SetBoneCompRotation(Pose, Root, (BodyToWorld.GetRotation().Inverse()*Facing).GetNormalized());
			const FVector Move = BodyToWorld.InverseTransformPosition(Here)-GetBoneCompTransform(Pose, Root).GetLocation();
			const FCompactPoseBoneIndex Above = Pose.GetParentBoneIndex(Root);
			Pose[Root].AddToTranslation(Above.IsValid() ? GetBoneCompTransform(Pose, Above).InverseTransformVector(Move) : Move);
		}
		Last.SetNumUninitialized(N, EAllowShrinking::No);
		for (int32 I = 0; I < N; ++I) { Last[I] = Pose[FCompactPoseBoneIndex(I)].GetRotation(); }
		At = Here; Turn = Facing; bHas = true;
	}

	/** How much of what is put right in the end they get: none as they leave the ground, where nobody puts anything right, all of it a third of a second on. */
	float Righted() const { return bFromGround ? FMath::SmoothStep(0.f, 1.f, Age/.34f) : 1.f; }

	/** Physics had them: from how that left them. */
	void From(const FCompactPose& Pose, const TArray<FTransform>& Local, const FTransform& Hips)
	{
		const int32 N = Pose.GetNumBones();
		Last.SetNumUninitialized(N, EAllowShrinking::No);
		for (int32 I = 0; I < N; ++I)
		{
			const int32 Mesh = Pose.GetBoneContainer().MakeMeshPoseIndex(FCompactPoseBoneIndex(I)).GetInt();
			Last[I] = Local.IsValidIndex(Mesh) ? Local[Mesh].GetRotation() : Pose[FCompactPoseBoneIndex(I)].GetRotation();
		}
		At = Hips.GetLocation(); Turn = Hips.GetRotation(); bHas = true;
		Was = -1; // (whatever comes next is something else)
	}

	/** What was drawn in the end. Later solves may have moved it since, and whoever falls falls from there. */
	void Drawn(const FCompactPose& Pose, const FTransform& BodyToWorld)
	{
		const FCompactPoseBoneIndex Root = FindCompactBone(Pose, TEXT("pelvis"));
		if (!bHas || !Root.IsValid() || Last.Num() != Pose.GetNumBones()) { return; }
		for (int32 I = 0; I < Last.Num(); ++I) { Last[I] = Pose[FCompactPoseBoneIndex(I)].GetRotation(); }
		const FTransform Hips = GetBoneCompTransform(Pose, Root);
		At = BodyToWorld.TransformPosition(Hips.GetLocation());
		Turn = (BodyToWorld.GetRotation()*Hips.GetRotation()).GetNormalized();
	}
};

/** Flat on the ground a weapon still in the hand lies there with it: the hand gives way until the barrel is nearly level. (They lay on their back with the rifle
 * straight up in the air, like somebody presenting arms.) */
void LaidGunDown(FCompactPose& Pose, const FTransform& BodyToWorld, const FSpaceRidePose& Laid, const FVector& BarrelInHand)
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorLaidGun"));
	const FCompactPoseBoneIndex Hand = FindCompactBone(Pose, TEXT("hand_r")), Root = FindCompactBone(Pose, TEXT("pelvis"));
	if (bPrior || !Laid.bGun || BarrelInHand.IsNearlyZero() || Laid.FloorUp.IsNearlyZero() || !Hand.IsValid() || !Root.IsValid()) { return; }
	const FVector High = BodyToWorld.InverseTransformVectorNoScale(Laid.FloorUp).GetSafeNormal();
	const double HipsUp = (BodyToWorld.TransformPosition(GetBoneCompTransform(Pose, Root).GetLocation())-Laid.FloorCm) | Laid.FloorUp;
	const double Low = 1.-FMath::SmoothStep(26., 46., HipsUp);
	const FTransform Is = GetBoneCompTransform(Pose, Hand);
	const FVector Barrel = Is.TransformVectorNoScale(BarrelInHand).GetSafeNormal(), Level = FVector::VectorPlaneProject(Barrel, High);
	const double Rises = FMath::Asin(FMath::Clamp(Barrel | High, -1., 1.)), Over = Rises > -.12 ? Rises-.2 : Laid.bStill ? -.12-Rises : 0.;
	// (Straight up it could fall either way, and which would change with a breath: toward the feet, then, as an arm lets it go.)
	const FVector Down = FVector::VectorPlaneProject(GetBoneCompTransform(Pose, FindCompactBone(Pose, TEXT("foot_r"))).GetLocation()-Is.GetLocation(), High).GetSafeNormal();
	const FVector Goes = (Level+Down*.35).GetSafeNormal();
	if (Low <= 0. || Over <= 0. || Goes.IsNearlyZero()) { return; }
	// (And up out of the ground, when the arm has come down with it.)
	const FVector Due = (Goes*FMath::Cos(.2)+High*(Rises > 0. ? FMath::Sin(.2) : 0.)).GetSafeNormal();
	FVector Axis; double Angle = 0.;
	FQuat::FindBetweenNormals(Barrel, Due).ToAxisAndAngle(Axis, Angle);
	Angle = FMath::Min(Angle, 1.25)*Low*FMath::SmoothStep(0., .35, Over);
	SetBoneCompRotation(Pose, Hand, (FQuat(Axis, Angle)*Is.GetRotation()).GetNormalized());
}

/** Down on their side one leg lies on the other and not in it (SpaceFightLegs.h). */
bool LegsBeside(FCompactPose& Pose, const FTransform& BodyToWorld, const FSpaceRidePose& Laid, SpaceBody::FLegsOff& Legs, const double Dt)
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorLegsOff"));
	if (bPrior || Laid.FloorUp.IsNearlyZero()) { return false; }
	static const FName Names[2][4] = {{FName(TEXT("thigh_l")), FName(TEXT("calf_l")), FName(TEXT("foot_l")), FName(TEXT("ball_l"))}, {FName(TEXT("thigh_r")), FName(TEXT("calf_r")), FName(TEXT("foot_r")), FName(TEXT("ball_r"))}};
	SpaceBody::FPose P;
	for (int32 S = 0; S < 2; ++S) for (int32 J = 0; J < 4; ++J)
	{
		const FCompactPoseBoneIndex Bone = FindCompactBone(Pose, Names[S][J]);
		if (!Bone.IsValid()) { return false; }
		const FTransform X = GetBoneCompTransform(Pose, Bone); const FQuat Q = X.GetRotation(); const FVector T = X.GetLocation();
		P.B[SpaceBody::Of(SpaceBody::Thigh+J, S)] = {{Q.X, Q.Y, Q.Z, Q.W}, {T.X, T.Y, T.Z}};
	}
	const FVector Up = BodyToWorld.InverseTransformVectorNoScale(Laid.FloorUp).GetSafeNormal();
	if (!Legs.Solve(P, {Up.X, Up.Y, Up.Z}, Up | BodyToWorld.InverseTransformPosition(Laid.FloorCm), Dt)) { return false; }
	for (int32 S = 0; S < 2; ++S) for (int32 J = 0; J < 3; ++J)
	{
		const SpaceBody::FQ& Q = P.B[SpaceBody::Of(SpaceBody::Thigh+J, S)].R;
		SetBoneCompRotation(Pose, FindCompactBone(Pose, Names[S][J]), FQuat(Q.X, Q.Y, Q.Z, Q.W));
	}
	Pose.NormalizeRotations();
	return true;
}

/** On the way from a run to the ground the legs are half one thing and half the other, and for a frame or two that went a hand's length into it. */
void FreeHandOnFloor(FCompactPose& Pose)
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorFreeHandFloor"));
	const FCompactPoseBoneIndex Upper = FindCompactBone(Pose, TEXT("upperarm_l")), Lower = FindCompactBone(Pose, TEXT("lowerarm_l")), End = FindCompactBone(Pose, TEXT("hand_l"));
	if (bPrior || !Upper.IsValid() || !Lower.IsValid() || !End.IsValid()) { return; }
	// (Lying down with a fresh pack, or hit there, the hand that came away from the weapon hung 17 cm down through the ground.)
	const FTransform Hand = GetBoneCompTransform(Pose, End);
	const FVector A = GetBoneCompTransform(Pose, Upper).GetLocation(), B = GetBoneCompTransform(Pose, Lower).GetLocation(), C = Hand.GetLocation();
	if (C.Z > 4.) { return; }
	const FVector Along = (C-A).GetSafeNormal(), Bent = (B-A)-Along*((B-A) | Along);
	SolveTwoBoneLimbIK(Pose, FName(TEXT("upperarm_l")), FName(TEXT("lowerarm_l")), FName(TEXT("hand_l")), FVector(C.X, C.Y, 4.), (Bent.GetSafeNormal()+FVector(.5, 0., .5)).GetSafeNormal(), 1.f);
	SetBoneCompRotation(Pose, End, Hand.GetRotation());
}

void LimbsOnFloor(FCompactPose& Pose, const FTransform& BodyToWorld, const FSpaceRidePose& Laid)
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorLimbFloor"));
	if (bPrior || Laid.FloorUp.IsNearlyZero()) { return; }
	const FVector High = BodyToWorld.InverseTransformVectorNoScale(Laid.FloorUp).GetSafeNormal();
	const double Size = FMath::Max(.1, BodyToWorld.GetScale3D().Z);
	struct FLimb { const TCHAR* Upper; const TCHAR* Lower; const TCHAR* End; const TCHAR* Tip; double Thick; };
	static const FLimb Limbs[] = {{TEXT("thigh_l"), TEXT("calf_l"), TEXT("foot_l"), TEXT("ball_l"), 2.}, {TEXT("thigh_r"), TEXT("calf_r"), TEXT("foot_r"), TEXT("ball_r"), 2.},
		{TEXT("upperarm_l"), TEXT("lowerarm_l"), TEXT("hand_l"), TEXT("hand_l"), 3.}, {TEXT("upperarm_r"), TEXT("lowerarm_r"), TEXT("hand_r"), TEXT("hand_r"), 3.}};
	for (const FLimb& Each : Limbs)
	{
		const FCompactPoseBoneIndex Upper = FindCompactBone(Pose, Each.Upper), Lower = FindCompactBone(Pose, Each.Lower), End = FindCompactBone(Pose, Each.End), Tip = FindCompactBone(Pose, Each.Tip);
		if (!Upper.IsValid() || !Lower.IsValid() || !End.IsValid() || !Tip.IsValid()) { continue; }
		const auto Above = [&](const FCompactPoseBoneIndex Bone) { return (BodyToWorld.TransformPosition(GetBoneCompTransform(Pose, Bone).GetLocation())-Laid.FloorCm) | Laid.FloorUp; };
		const double Lift = Each.Thick-FMath::Min(Above(Tip), Above(End));
		if (Lift <= 0.) { continue; }
		const FVector A = GetBoneCompTransform(Pose, Upper).GetLocation(), B = GetBoneCompTransform(Pose, Lower).GetLocation(), C = GetBoneCompTransform(Pose, End).GetLocation();
		// (It bends the way it is bent, and upward.)
		const FVector Along = (C-A).GetSafeNormal(), Bent = (B-A)-Along*((B-A) | Along);
		SolveTwoBoneLimbIK(Pose, Each.Upper, Each.Lower, Each.End, C+High*(FMath::Min(Lift, 40.)/Size), (Bent.GetSafeNormal()+High*.35).GetSafeNormal(), 1.f);
	}
}

/** Every joint as the clip has it, the back and the hands with it, and the hips turned as they were filmed. Where the hips are is said elsewhere (LaidJoin). */
void WearFall(FPoseContext& Output, const FSpaceRidePose& Laid, const FTransform& BodyToWorld)
{
	const FCompactPoseBoneIndex Root = FindCompactBone(Output.Pose, TEXT("pelvis"));
	if (!Root.IsValid()) { return; }
	FCompactPose Own; FBlendedCurve Curve; UE::Anim::FStackAttributeContainer Attributes;
	Own.SetBoneContainer(&Output.Pose.GetBoneContainer());
	Curve.InitFrom(Output.Curve);
	FAnimationPoseData Data(Own, Curve, Attributes);
	Laid.Clip->GetAnimationPose(Data, FAnimExtractContext(static_cast<double>(Laid.ClipAt), false));
	const double W = FMath::Clamp(static_cast<double>(Laid.ClipWeight), 0., 1.);
	const FQuat Was = GetBoneCompTransform(Output.Pose, Root).GetRotation(), Now = (BodyToWorld.GetRotation().Inverse()*Laid.ClipHips).GetNormalized();
	for (const FCompactPoseBoneIndex Bone : Output.Pose.ForEachBoneIndex())
	{
		if (Bone.GetInt() <= Root.GetInt()) { continue; }
		Output.Pose[Bone].SetRotation(FQuat::Slerp(Output.Pose[Bone].GetRotation(), Own[Bone].GetRotation(), W).GetNormalized());
	}
	SetBoneCompRotation(Output.Pose, Root, FQuat::Slerp(Was, Now, W).GetNormalized());
}

struct FFightGive
{
	SpaceFightBody::FSway Chest, Head, Hips, Arm, Gun, GunAt;
	double Buckle[2] = {0., 0.}, BuckleSpeed[2] = {0., 0.};
	double Load = 0., Pace = 0.;
	double Climb = 0.; // what a burst has lifted the muzzle by, over and above each single kick, rad
	int32 Hits = -1, Shots = -1, Blows = -1;
	double KickAt = -9.; // the last round, by Clock
	FVector WasVelocity = FVector::ZeroVector;
	double Clock = 0.;

	void Rest() { *this = FFightGive(); }
	bool Still() const
	{
		return Chest.Off.IsNearlyZero(.002) && Head.Off.IsNearlyZero(.002) && Hips.Off.IsNearlyZero(.05) && Arm.Off.IsNearlyZero(.002) && Gun.Off.IsNearlyZero(.001)
			&& GunAt.Off.IsNearlyZero(.03) && Buckle[0] < .05 && Buckle[1] < .05;
	}
};

/** One round, as so many pushes. */
void FightStrike(FFightGive& Kept, const FFight& Now)
{
	using SpaceFightBody::EPart;
	const FVector Flat = Now.Way.GetSafeNormal2D(1.e-4, FVector(0., -1., 0.));
	const FVector Over = FVector::UpVector^Flat; // a turn about this tips them the way the shot was going
	// (At their first size nobody five metres off could have said that they had been hit.)
	static const bool bPriorSize = FParse::Param(FCommandLine::Get(), TEXT("PriorHitSize"));
	const double H = bPriorSize ? FMath::Clamp(Now.Hard, .12, 1.25) : FMath::Clamp(Now.Hard*1.6, .35, 1.6);
	// (Struck to one side of the middle, a body turns.)
	const auto Twist = [&](const double AtX) { return FVector::UpVector*(AtX*Flat.Y); };
	switch (Now.Part)
	{
	case EPart::Head:
		Kept.Head.Speed += Over*(15.*H)+FVector::UpVector*(3.*H*(Flat.X > 0. ? 1. : -1.));
		Kept.Chest.Speed += Over*(4.*H);
		Kept.Hips.Speed += Flat*(45.*H)-FVector::UpVector*(40.*H);
		break;
	case EPart::Chest:
		Kept.Chest.Speed += Over*(8.5*H)+Twist(4.*H*((Now.Hits & 1) ? 1. : -1.));
		Kept.Head.Speed -= Over*(5.5*H); // the head is left behind for a moment
		Kept.Hips.Speed += Flat*(80.*H)-FVector::UpVector*(35.*H);
		break;
	case EPart::Belly:
		// Folds over it, whichever side it came from.
		Kept.Chest.Speed += FVector(-1., 0., 0.)*(6.5*H)+Over*(2.*H);
		Kept.Head.Speed += FVector(-1., 0., 0.)*(3.*H);
		Kept.Hips.Speed += Flat*(110.*H)-FVector::UpVector*(80.*H);
		break;
	case EPart::ArmL:
	case EPart::ArmR:
	{
		const double Side = Now.Part == EPart::ArmL ? 1. : -1.;
		Kept.Chest.Speed += Twist(9.*Side*H)+Over*(3.*H);
		Kept.Head.Speed -= Twist(4.*Side*H);
		if (Side < 0.) { Kept.Arm.Speed += Twist(-9.*H); Kept.Gun.Speed += Over*(7.*H)-FVector(1., 0., 0.)*(3.*H); Kept.GunAt.Speed += Flat*(120.*H)-FVector::UpVector*(90.*H); }
		else { Kept.Gun.Speed += Twist(5.*H); }
		Kept.Hips.Speed += Flat*(35.*H);
		break;
	}
	case EPart::LegL:
	case EPart::LegR:
	{
		const int32 L = Now.Part == EPart::LegL ? 0 : 1;
		Kept.BuckleSpeed[L] += 230.*H;
		Kept.Hips.Speed += FVector(L == 0 ? 1. : -1., 0., 0.)*(40.*H)+Flat*(35.*H);
		Kept.Chest.Speed += FVector(-1., 0., 0.)*(3.5*H)+FVector(0., L == 0 ? 1. : -1., 0.)*(2.8*H); // tips over that side
		Kept.Gun.Speed -= FVector(1., 0., 0.)*(3.*H);
		break;
	}
	}
}

/** Turns the weapon about its butt and moves it, the arm following. */
void FightSwing(FCompactPose& Pose, const FSmartObjectPoseParams& Params, const FQuat& Turn, const FVector& Move)
{
	const FCompactPoseBoneIndex Hand = FindCompactBone(Pose, TEXT("hand_r")), Joint = FindCompactBone(Pose, TEXT("upperarm_r")), Elbow = FindCompactBone(Pose, TEXT("lowerarm_r"));
	if (!Hand.IsValid() || !Joint.IsValid() || !Elbow.IsValid()) { return; }
	const FTransform Now = GetBoneCompTransform(Pose, Hand);
	const FVector Pivot = Params.bWeaponShouldered ? (Params.WeaponInHandR*Now).TransformPosition(Params.ButtCm) : GetBoneCompTransform(Pose, Elbow).GetLocation();
	const FVector Goes = Pivot+Turn.RotateVector(Now.GetLocation()-Pivot)+Move, From = GetBoneCompTransform(Pose, Joint).GetLocation();
	const FVector Pole = FVector::VectorPlaneProject(GetBoneCompTransform(Pose, Elbow).GetLocation()-From, (Goes-From).GetSafeNormal()).GetSafeNormal(1.e-4, FVector(-.4, -.3, -.85).GetSafeNormal());
	SolveTwoBoneLimbIK(Pose, FName(TEXT("upperarm_r")), FName(TEXT("lowerarm_r")), FName(TEXT("hand_r")), Goes, Pole, 1.f);
	SetBoneCompRotation(Pose, Hand, (Turn*Now.GetRotation()).GetNormalized());
}

/** Being hit, the kick of a shot, a bad leg, a chest that heaves: all of it on top of the pose as it stands. The feet stay where they were. */
void FightGive(FCompactPose& Pose, FFightGive& Kept, const FFight& Now, const FSmartObjectPoseParams& Params, const double Dt)
{
	if (Dt <= 0.) { return; }
	Kept.Clock += Dt;
	if (Kept.Hits < 0) { Kept.Hits = Now.Hits; Kept.Shots = Now.Shots; }
	const bool bArmed = Params.bWeaponInHandR;
	if (Now.Hits != Kept.Hits) { Kept.Hits = Now.Hits; FightStrike(Kept, Now); }
	if (Kept.Blows < 0) { Kept.Blows = Now.Blows; }
	if (Now.Blows != Kept.Blows)
	{
		// A blow: the head is thrown round and back, the shoulders after it, and what they hold is knocked out of its line, down and to the side it came to.
		Kept.Blows = Now.Blows;
		const FVector Flat = Now.BlowWay.GetSafeNormal2D(1.e-4, FVector(0., -1., 0.)), Over = FVector::UpVector^Flat;
		const double S = Now.Blows & 1 ? 1. : -1.;
		Kept.Head.Speed += Over*12.+FVector::UpVector*(8.*S);
		Kept.Chest.Speed += Over*7.5+FVector::UpVector*(6.5*S);
		Kept.Hips.Speed += Flat*130.-FVector::UpVector*60.;
		Kept.Arm.Speed += FVector::UpVector*(5.*S);
		Kept.Gun.Speed += FVector::UpVector*(9.5*S)-FVector(1., 0., 0.)*7.;
		Kept.GunAt.Speed += FVector(-S*130., 0., -150.)+Flat*110.;
	}
	const FVector Aim = Params.AimComp.GetSafeNormal(1.e-4, FVector(0., 1., 0.));
	if (Now.Shots != Kept.Shots)
	{
		const int32 New = FMath::Clamp(Now.Shots-Kept.Shots, 1, 3);
		Kept.Shots = Now.Shots;
		// Back into the shoulder; the shoulder and the back give a little, the muzzle climbs, and never twice by the same amount.
		const double K = Now.Kick*New, Odd = FMath::Frac(FMath::Sin(Now.Shots*12.9898)*43758.5453)-.5;
		const FVector Side = (Aim^FVector::UpVector).GetSafeNormal(1.e-4, FVector(-1., 0., 0.));
		// (All of that was a centimetre and a degree: on the film a flash stood before the muzzle and nothing moved. A long one goes three centimetres back and
		// three degrees up within a twentieth of a second and is back after a fifth; a pistol mostly up. In a burst they do not get all of it back in time.)
		static const bool bPriorRecoil = FParse::Param(FCommandLine::Get(), TEXT("PriorRecoil"));
		const bool bLong = Params.bWeaponShouldered;
		// (It did arrive, all of it: three centimetres at the hand, less than one at the shoulder and the head. From ten metres off that is a pixel. The shoulder is
		// pushed back three now, the trunk goes with it, and the muzzle comes up by five degrees. The first round is the one that moves them: braced against the
		// rest of a burst they give less than half of that, or the head shook all through a long one.)
		static const bool bPriorJolt = FParse::Param(FCommandLine::Get(), TEXT("PriorJolt"));
		const double More = bPriorRecoil || bPriorJolt ? 1. : 1.6, Set = bPriorJolt || Kept.Clock-Kept.KickAt > .42 ? 1. : .45, Deep = bPriorRecoil || bPriorJolt ? 1. : (bLong ? 2. : 1.6)*Set, Dip = bPriorRecoil || bPriorJolt ? 1. : 1.4*Set;
		Kept.KickAt = Kept.Clock;
		const double Back = (bPriorRecoil ? 88. : bLong ? 185. : 105.)*More, Rise = (bPriorRecoil ? .85 : bLong ? 2.05 : 2.9)*More, Trunk = (bPriorRecoil ? 1. : bLong ? 2.3 : 1.5)*Deep, Nod = (bPriorRecoil ? .22 : bLong ? .85 : .5)*Dip;
		Kept.GunAt.Speed += -Aim*(Back*K)+FVector::UpVector*(16.*K);
		Kept.Gun.Speed += Side*((Rise+(bPriorRecoil ? .5 : .8)*Odd)*K)+FVector::UpVector*((bPriorRecoil ? .9 : 1.3)*Odd*K);
		Kept.Chest.Speed += (FVector::UpVector^-Aim.GetSafeNormal2D())*(.42*Trunk*K)+FVector::UpVector*(-.38*Trunk*K);
		Kept.Head.Speed += (FVector::UpVector^-Aim.GetSafeNormal2D())*(Nod*K);
		Kept.Hips.Speed -= Aim.GetSafeNormal2D()*((bPriorRecoil ? 3.2 : 7.)*Deep*K);
		if (!bPriorRecoil)
		{
			if (bLong) { Kept.Arm.Speed += FVector::UpVector*(-1.1*Deep*K); } // (the shoulder itself)
			Kept.Climb = FMath::Min(Kept.Climb+.013*More*K, bPriorJolt ? .06 : .09);
		}
	}
	Kept.Climb *= FMath::Exp(-Dt/.32);
	const double Speed = Params.GroundSpeedCm;
	{
		// Setting off and pulling up: the weapon is late, dips, and comes back onto the mark.
		const FVector Goes = Params.TravelComp;
		const FVector Change = ((Goes-Kept.WasVelocity)/Dt).GetClampedToMaxSize(1400.);
		Kept.WasVelocity = Goes;
		if (bArmed && Kept.Clock > .2) { Kept.Gun.Speed += ((Aim^FVector::UpVector).GetSafeNormal()*-(Change | Aim)+FVector::UpVector*(Change.X*.6))*(.00028*Dt*60.); }
	}
	Kept.Chest.Step(11.5, .50, Dt);
	Kept.Head.Step(15., .42, Dt);
	Kept.Hips.Step(9.5, .66, Dt);
	Kept.Arm.Step(14., .5, Dt);
	Kept.Gun.Step(19., .52, Dt);
	Kept.GunAt.Step(27., .62, Dt);
	Kept.Chest.Off = Kept.Chest.Off.GetClampedToMaxSize(.62);
	Kept.Head.Off = Kept.Head.Off.GetClampedToMaxSize(.70);
	Kept.Hips.Off = Kept.Hips.Off.GetClampedToMaxSize(17.);
	for (int32 L = 0; L < 2; ++L)
	{
		// (A knee goes quickly and is got back slowly. It does not go the other way.)
		const int32 N = FMath::Clamp(FMath::CeilToInt32(Dt*30.), 1, 12); // (seen from far off they are worked out only every few frames)
		for (int32 I = 0; I < N; ++I)
		{
			const double Stiff = Kept.BuckleSpeed[L] > 0. ? 9. : 5.5;
			Kept.BuckleSpeed[L] += (-Stiff*Stiff*Kept.Buckle[L]-2.*Stiff*Kept.BuckleSpeed[L])*Dt/N;
			Kept.Buckle[L] = FMath::Clamp(Kept.Buckle[L]+Kept.BuckleSpeed[L]*Dt/N, 0., 24.);
		}
	}

	static const FName Feet[2] = {FName(TEXT("foot_l")), FName(TEXT("foot_r"))}, Shins[2] = {FName(TEXT("calf_l")), FName(TEXT("calf_r"))}, Thighs[2] = {FName(TEXT("thigh_l")), FName(TEXT("thigh_r"))};
	const FCompactPoseBoneIndex Hips = FindCompactBone(Pose, TEXT("pelvis"));
	if (!Hips.IsValid()) { return; }
	FTransform Foot[2];
	FVector Knee[2];
	for (int32 L = 0; L < 2; ++L)
	{
		const FCompactPoseBoneIndex A = FindCompactBone(Pose, Feet[L]), K = FindCompactBone(Pose, Shins[L]);
		if (!A.IsValid() || !K.IsValid()) { return; }
		Foot[L] = GetBoneCompTransform(Pose, A);
		Knee[L] = GetBoneCompTransform(Pose, K).GetLocation();
	}

	// A bad leg. While the weight is on it they hurry off it, drop, and tip over that side; standing, they stand on the other.
	FVector Shift = Kept.Hips.Off;
	FVector Tip = FVector::ZeroVector;
	const double Lame = FMath::Max(Now.Limp[0], Now.Limp[1])*(1.-Params.Cover.Weight);
	const int32 Bad = Now.Limp[1] > Now.Limp[0] ? 1 : 0;
	const double Side = Bad == 0 ? 1. : -1.;
	{
		const double Gap = Foot[1-Bad].GetLocation().Z-Foot[Bad].GetLocation().Z; // the good foot in the air: all of it on the bad one
		const double On = Speed > 25. ? FMath::SmoothStep(-2., 7., Gap) : 0.;
		Kept.Load = FMath::FInterpTo(Kept.Load, On*Lame, Dt, 15.);
		Kept.Pace = FMath::FInterpTo(Kept.Pace, Speed > 25. ? Lame : 0., Dt, 5.);
		const double Stood = Lame-Kept.Pace;
		Shift += FVector(-Side*3.8*FMath::Max(0., Stood)+Side*2.2*Kept.Load, 0., -5.2*Kept.Load-1.6*Kept.Pace-1.*FMath::Max(0., Stood));
		Tip += FVector(-1., 0., 0.)*(.105*Kept.Pace+.075*Kept.Load)+FVector(0., Side, 0.)*(.12*Kept.Load-.045*Kept.Pace)-FVector(0., Side, 0.)*(.05*FMath::Max(0., Stood));
	}
	Shift.Z -= .75*FMath::Max(Kept.Buckle[0], Kept.Buckle[1])+.30*Shift.Size2D();
	Tip += FVector(-1., 0., 0.)*(.012*FMath::Max(Kept.Buckle[0], Kept.Buckle[1]));
	// Out of breath the whole of the back works, and the weapon with it.
	const double Rate = FMath::Lerp(1.7, 3.6, Now.Spent), Wave = FMath::Sin(Kept.Clock*Rate);
	Tip += FVector(1., 0., 0.)*(.030*Now.Spent*Wave);

	if (Now.HandWeight > 0. && Now.Hand == SpaceFightBody::EHand::Throw)
	{
		// Back with the arm, and round after it with the whole of the trunk.
		const double T = Now.HandFor, W2 = FMath::SmoothStep(0., 1., Now.HandWeight);
		const double Wind = FMath::SmoothStep(.25, .72, T)*(1.-FMath::SmoothStep(.76, 1.0, T)), Through = FMath::SmoothStep(.78, 1.04, T)*(1.-FMath::SmoothStep(1.12, 1.5, T));
		// (The throwing shoulder goes back first and then comes through. With the sign the other way it led, and the arm was wrung behind the head.)
		static const bool bPriorSide = FParse::Param(FCommandLine::Get(), TEXT("PriorThrowSide"));
		Tip += W2*(FVector(0., 0., bPriorSide ? 1. : -1.)*(.52*Wind-.42*Through)+FVector(1., 0., 0.)*(.16*Wind-.20*Through));
		Shift += W2*FVector(2.5*Wind, -6.*Wind+8.*Through, -2.*Wind-3.*Through);
	}
	else if (Now.HandWeight > 0. && Now.Hand == SpaceFightBody::EHand::Press)
	{
		// Bent to somebody on the ground, as low as the hand has to go.
		const FCompactPoseBoneIndex Joint = FindCompactBone(Pose, TEXT("upperarm_l"));
		const double Want = Joint.IsValid() ? FMath::Clamp((GetBoneCompTransform(Pose, Joint).GetLocation().Z-Now.HandCm.Z-46.)/52., 0., 1.) : 0.;
		const double W2 = FMath::SmoothStep(0., 1., Now.HandWeight)*Want;
		Tip += FVector(-1., 0., 0.)*(.92*W2);
		Shift += FVector(0., -12.*W2, -21.*W2);
	}

	const bool bMoves = !Kept.Still() || !Shift.IsNearlyZero(.05) || !Tip.IsNearlyZero(.001);
	if (bMoves)
	{
		const FCompactPoseBoneIndex Above = Pose.GetParentBoneIndex(Hips);
		Pose[Hips].AddToTranslation(Above.IsValid() ? GetBoneCompTransform(Pose, Above).InverseTransformVector(Shift) : Shift);
		static const FName Back[] = {FName(TEXT("spine_01")), FName(TEXT("spine_02")), FName(TEXT("spine_03")), FName(TEXT("spine_04"))};
		static const double Shares[] = {.20, .27, .28, .25};
		const FVector Bend = Kept.Chest.Off+Tip;
		for (int32 I = 0; I < 4; ++I) { ApplyCompSpaceDeltaRotation(Pose, Back[I], FQuat::MakeFromRotationVector(Bend*Shares[I])); }
		// The eyes stay on the fight: the neck takes back most of what the back does by itself, and has its own part in a hit.
		const FVector Nod = Kept.Head.Off-Tip*.7;
		ApplyCompSpaceDeltaRotation(Pose, TEXT("neck_01"), FQuat::MakeFromRotationVector(Nod*.45));
		ApplyCompSpaceDeltaRotation(Pose, TEXT("head"), FQuat::MakeFromRotationVector(Nod*.55));
		if (!Kept.Arm.Off.IsNearlyZero(.002)) { ApplyCompSpaceDeltaRotation(Pose, TEXT("clavicle_r"), FQuat::MakeFromRotationVector((Kept.Arm.Off*.6).GetClampedToMaxSize(.35))); }
	}
	if (bArmed)
	{
		// Nobody holds a barrel still: it rides on the breath, and shakes in frightened hands.
		const double T = Kept.Clock, Wide = .0022+.011*Now.Spent, Fear = .0045*Now.Shaken;
		const FVector Side2 = (Aim^FVector::UpVector).GetSafeNormal(1.e-4, FVector(-1., 0., 0.));
		const FVector Live = Side2*(Wide*Wave+Fear*(FMath::Sin(T*41.)+.6*FMath::Sin(T*67.+1.)))
			+FVector::UpVector*(Wide*.7*FMath::Sin(T*Rate*.53+.7)+Fear*(FMath::Sin(T*37.+2.)+.5*FMath::Sin(T*59.)));
		FightSwing(Pose, Params, FQuat::MakeFromRotationVector((Kept.Gun.Off+Side2*Kept.Climb+Live).GetClampedToMaxSize(.75)), Kept.GunAt.Off.GetClampedToMaxSize(9.)
			+(Params.bWeaponShouldered ? FVector(1., 2., -14.) : FVector(-3., -16., -20.))*Now.Low);
	}
	if (bMoves && Params.Cover.Weight < .99)
	{
		for (int32 L = 0; L < 2; ++L)
		{
			const FVector Hip = GetBoneCompTransform(Pose, FindCompactBone(Pose, Thighs[L])).GetLocation();
			const FVector Pole = FVector::VectorPlaneProject(Knee[L]+Shift-Hip, (Foot[L].GetLocation()-Hip).GetSafeNormal());
			SolveTwoBoneLimbIK(Pose, Thighs[L], Shins[L], Feet[L], Foot[L].GetLocation(),
				(Pole.GetSafeNormal(1.e-4, FVector(0., 1., 0.))+FVector(0., .35, 0.)).GetSafeNormal(), 1.f);
			SetBoneCompRotation(Pose, FindCompactBone(Pose, Feet[L]), Foot[L].GetRotation());
		}
	}
}

/** A long weapon up close before the chest, the muzzle past the left ear: nothing of it stands out to a side. */
void FightUp(FCompactPose& Pose, const FFight& Now, const FSmartObjectPoseParams& Params)
{
	const double W = FMath::SmoothStep(0., 1., Now.Up);
	const FCompactPoseBoneIndex Hand = FindCompactBone(Pose, TEXT("hand_r")), Chest = FindCompactBone(Pose, TEXT("spine_04"));
	if (W < .002 || !Params.bWeaponInHandR || !Params.bWeaponShouldered || !Hand.IsValid() || !Chest.IsValid()) { return; }
	const FTransform Was = GetBoneCompTransform(Pose, Hand);
	const FQuat Turn = FQuat::Slerp(FQuat::Identity, FQuat::FindBetweenNormals((Params.WeaponInHandR*Was).GetUnitAxis(EAxis::X), FVector(.42, .14, .90).GetSafeNormal()), W);
	const FVector Wrist = FMath::Lerp(Was.GetLocation(), GetBoneCompTransform(Pose, Chest).GetLocation()+FVector(-9., 25., -17.), W);
	SolveTwoBoneLimbIK(Pose, FName(TEXT("upperarm_r")), FName(TEXT("lowerarm_r")), FName(TEXT("hand_r")), Wrist, FVector(-.55, -.25, -.80).GetSafeNormal(), static_cast<float>(FMath::Min(1., W*3.)));
	SetBoneCompRotation(Pose, Hand, (Turn*Was.GetRotation()).GetNormalized());
}

/** The free hand, after the weapon has been let go of with it. */
void FightHand(FCompactPose& Pose, const FFight& Now, const SpaceCoverBody::FPose& Cover)
{
	using SpaceFightBody::EHand;
	using SpaceFightBody::EPart;
	double W = FMath::SmoothStep(0., 1., Now.HandWeight);
	if (W < .002 || Now.Hand == EHand::None) { return; }
	static const bool bPriorWound = FParse::Param(FCommandLine::Get(), TEXT("PriorWoundHand"));
	const auto Bone = [&](const TCHAR* Name) { return FindCompactBone(Pose, FName(Name)); };
	const FCompactPoseBoneIndex Hand = Bone(TEXT("hand_l")), Joint = Bone(TEXT("upperarm_l")), Chest = Bone(TEXT("spine_04")), Low = Bone(TEXT("spine_02"));
	if (!Hand.IsValid() || !Joint.IsValid() || !Chest.IsValid() || !Low.IsValid()) { return; }
	const auto At = [&](const FCompactPoseBoneIndex Index) { return GetBoneCompTransform(Pose, Index).GetLocation(); };
	const FVector Shoulder = At(Joint);
	const auto V = [](const FVector& P) { return SpaceBody::FV{P.X, P.Y, P.Z}; };
	const auto F = [](const SpaceBody::FV& P) { return FVector(P.X, P.Y, P.Z); };
	const SpaceBody::FV Hips[2] = {V(At(Bone(TEXT("thigh_l")))), V(At(Bone(TEXT("thigh_r"))))}, Knees[2] = {V(At(Bone(TEXT("calf_l")))), V(At(Bone(TEXT("calf_r"))))};
	// (Pointing or waving across themselves would take the upper arm through the chest: as far over as an arm goes, no further.)
	const auto Reachable = [&](const FVector& Way)
	{
		const FCompactPoseBoneIndex Far = Bone(TEXT("upperarm_r"));
		if (bPriorWound || !Far.IsValid() || Way.Size2D() < .1) { return Way; }
		const FVector Left = (Shoulder-At(Far)).GetSafeNormal2D(1.e-4, FVector(1., 0., 0.)), Front = (FVector::UpVector^Left).GetSafeNormal();
		const double Off = FMath::Atan2(Way | Left, Way | Front), Kept = FMath::Clamp(Off < -2.2 ? Off+2.*UE_DOUBLE_PI : Off, -.35, 1.95);
		return (Front*FMath::Cos(Kept)+Left*FMath::Sin(Kept))*Way.Size2D()+FVector::UpVector*Way.Z;
	};
	FVector Wrist, Fingers, Palm, Pole(.55, -.35, -.75);
	FHandFingerCurlSpec Curl{{10.f, 10.f, 8.f}, {16.f, 22.f, 14.f}, {18.f, 24.f, 15.f}, {20.f, 26.f, 16.f}, {22.f, 27.f, 16.f}};
	switch (Now.Hand)
	{
	case EHand::Wound:
	{
		const FQuat Trunk = FightTurnOf(Pose, Now.Wound == EPart::Chest || Now.Wound == EPart::Head ? Chest : Low);
		const FVector Left = Trunk.GetAxisX(), Ahead = Trunk.GetAxisY(), Crown = Trunk.GetAxisZ();
		// (The wrist, with the palm flat on them: the depth of the body there, and of the hand.)
		switch (Now.Wound)
		{
		case EPart::Head:
		case EPart::Chest: Wrist = At(Chest)+Ahead*17.+Left*7.-Crown*5.; Fingers = -Left*.86+Crown*.42-Ahead*.12; Palm = -Ahead; break;
		case EPart::ArmR:
		{
			const FVector A = At(Bone(TEXT("upperarm_r"))), B = At(Bone(TEXT("lowerarm_r")));
			Wrist = FMath::Lerp(A, B, .55)+Ahead*8.5+Left*6.5; Fingers = -Left*.93-Ahead*.36; Palm = -Ahead*.9-Left*.2;
			break;
		}
		case EPart::LegL:
		case EPart::LegR:
		{
			const bool bRight = Now.Wound == EPart::LegR;
			const FVector A = At(Bone(bRight ? TEXT("thigh_r") : TEXT("thigh_l"))), B = At(Bone(bRight ? TEXT("calf_r") : TEXT("calf_l")));
			const FVector Down = (B-A).GetSafeNormal(), Front = FVector::VectorPlaneProject(FVector(bRight ? .15 : .30, 1., 0.), Down).GetSafeNormal();
			Wrist = FMath::Lerp(A, B, .30)+Front*13.5+FVector(bRight ? 4. : 3., 0., 0.)-Down*4.;
			Fingers = Down*.72+FVector(-.62, 0., 0.); Palm = -Front;
			if (!bPriorWound)
			{
				SpaceBody::FV Along, Out;
				Wrist = F(SpaceFightHold::OnThigh(bRight ? 1 : 0, V(A), V(B), Along, Out));
				Fingers = F(Along)*.72+FVector(-.62, 0., 0.); Palm = -F(Out);
				// (Bent double, no arm gets to the other leg but through the belly: both hands stay on the weapon then.)
				if (bRight) { W *= 1.-SpaceFightHold::Folded(V(A), V(B)); if (W < .002) { return; } }
			}
			break;
		}
		default: Wrist = FMath::Lerp(At(Low), At(Chest), .12)+Ahead*17.5+Left*8.-Crown*2.; Fingers = -Left*.95-Crown*.18-Ahead*.12; Palm = -Ahead; break;
		}
		break;
	}
	case EHand::Signal:
	{
		// Out flat, a hand's edge at the place, with two short shakes to it.
		const FVector To = Reachable(Now.HandWay.GetSafeNormal(1.e-4, FVector(0., 1., 0.)));
		const double Chop = FMath::Sin(FMath::Clamp((Now.HandFor-.28)/.52, 0., 1.)*UE_DOUBLE_PI*4.)*FMath::Exp(-1.6*FMath::Max(0., Now.HandFor-.28));
		const FVector Out = (To+FVector(.10, 0., .10+.09*Chop)).GetSafeNormal();
		Wrist = Shoulder+Out*(46.+3.*Chop);
		Fingers = (To+FVector(0., 0., .12*Chop)).GetSafeNormal(); Palm = FVector(-1., 0., -.35);
		Pole = FVector(.6, -.1, -.8);
		Curl = {{6.f, 6.f, 4.f}, {4.f, 5.f, 4.f}, {5.f, 6.f, 4.f}, {7.f, 8.f, 5.f}, {9.f, 9.f, 6.f}};
		break;
	}
	case EHand::Beckon:
	{
		// Up beside the head and over toward where they are to go, twice.
		const double Swing = .5-.5*FMath::Cos(FMath::Clamp(Now.HandFor/.95, 0., 1.)*UE_DOUBLE_PI*4.);
		const FVector To = Reachable(Now.HandWay.GetSafeNormal2D(1.e-4, FVector(0., 1., 0.)));
		const FVector Raised = Shoulder+FVector(17., 6., 30.), Down = Shoulder+To*34.+FVector(8., 4., 12.);
		Wrist = FMath::Lerp(Raised, Down, Swing);
		Fingers = FMath::Lerp(FVector(0., .1, 1.), To+FVector(0., 0., .15), Swing); Palm = FMath::Lerp(To, FVector(0., 0., -1.), Swing);
		Pole = FVector(.85, -.1, -.45);
		Curl = {{8.f, 8.f, 5.f}, {8.f, 9.f, 6.f}, {9.f, 10.f, 7.f}, {11.f, 12.f, 8.f}, {13.f, 13.f, 9.f}};
		break;
	}
	case EHand::Throw:
	{
		// To the chest with it, back past the ear with the elbow high, over, and down across the body after it.
		const FVector To = Reachable(Now.HandWay.GetSafeNormal2D(1.e-4, FVector(0., 1., 0.))), Side = FParse::Param(FCommandLine::Get(), TEXT("PriorThrowSide")) ? FVector::UpVector^To : To^FVector::UpVector; // (their left, when they face it)
		const FVector Keys[] = {Shoulder+To*24.-Side*10.-FVector::UpVector*20., Shoulder+To*24.-Side*8.-FVector::UpVector*16., Shoulder-To*24.+Side*20.+FVector::UpVector*20.,
			Shoulder-To*20.+Side*20.+FVector::UpVector*26., Shoulder+To*46.+Side*4.+FVector::UpVector*30., Shoulder+To*46.-Side*12.-FVector::UpVector*18., Shoulder+To*30.-Side*14.-FVector::UpVector*26.};
		static const double At[] = {0., .28, .62, .78, .96, 1.14, 1.5};
		int32 I = 0;
		while (I < 5 && Now.HandFor > At[I+1]) { ++I; }
		const double S = FMath::Clamp((Now.HandFor-At[I])/(At[I+1]-At[I]), 0., 1.);
		// (Through the points without stopping at them.)
		const FVector A = Keys[FMath::Max(I-1, 0)], B2 = Keys[I], C = Keys[I+1], D = Keys[FMath::Min(I+2, 6)];
		Wrist = .5*(2.*B2+(C-A)*S+(2.*A-5.*B2+4.*C-D)*S*S+(3.*B2-A-3.*C+D)*S*S*S);
		const double Back = FMath::SmoothStep(.3, .65, Now.HandFor)*(1.-FMath::SmoothStep(.8, .96, Now.HandFor));
		Fingers = FMath::Lerp(To+FVector(0., 0., -.1), FVector::UpVector*.75-To*.55, Back);
		Palm = FMath::Lerp(-FVector::UpVector*.6-Side*.6, To*.8+FVector::UpVector*.4, Back);
		Pole = FMath::Lerp(Side*.6-FVector::UpVector*.7, Side*.85-To*.35+FVector::UpVector*.05, FMath::Max(Back, FMath::SmoothStep(.5, .7, Now.HandFor)*(1.-FMath::SmoothStep(1., 1.3, Now.HandFor))));
		const float Shut = static_cast<float>(1.-FMath::SmoothStep(.90, 1.0, Now.HandFor)*.75);
		Curl = {{26.f*Shut, 24.f*Shut, 18.f*Shut}, {40.f*Shut, 48.f*Shut, 28.f*Shut}, {44.f*Shut, 50.f*Shut, 30.f*Shut}, {46.f*Shut, 52.f*Shut, 30.f*Shut}, {48.f*Shut, 52.f*Shut, 30.f*Shut}};
		break;
	}
	default:
		Fingers = FVector::VectorPlaneProject(FVector(-.45, .75, -.2), Now.HandWay).GetSafeNormal(1.e-4, FVector(0., 1., 0.)); Palm = Now.HandWay;
		Wrist = Now.HandCm-Now.HandWay*3.5-Fingers*7.;
		if (!Now.OtherCm.IsZero())
		{
			// Round a wrist: the hand hangs from the arm and closes from outside.
			Fingers = FVector(0., .58, -.81);
			Palm = FVector(-1., 0., 0.);
			Wrist = Now.HandCm+FVector(3., 0., 0.)-Fingers*7.5;
			Pole = FVector(.75, -.55, -.3);
		}
		Curl = {{14.f, 16.f, 10.f}, {26.f, 34.f, 20.f}, {28.f, 36.f, 22.f}, {30.f, 38.f, 22.f}, {32.f, 38.f, 22.f}};
		break;
	}
	if (!bPriorWound && Now.Hand == EHand::Wound && Now.Wound != EPart::LegL && Now.Wound != EPart::LegR)
	{
		// The thighs of somebody who squats are in front of the belly: the arm lies on them, the elbow out to the side.
		const double Fold = FMath::Max(SpaceFightHold::Folded(Hips[0], Knees[0]), SpaceFightHold::Folded(Hips[1], Knees[1]));
		if (Fold > .01)
		{
			const FVector Crown = (At(Chest)-At(Low)).GetSafeNormal(1.e-4, FVector::UpVector);
			const FVector Elbow = FMath::Lerp(Shoulder, Wrist, .5)+FVector(.85, -.25, -.35).GetSafeNormal()*18.;
			Wrist = FMath::Lerp(Wrist, F(SpaceFightHold::OverThighs(V(Wrist), V(Elbow), Hips, Knees, V(Crown))), Fold);
			Pole = FMath::Lerp(Pole, FVector(.85, -.25, -.35), Fold);
		}
	}
	// Round in front of the body on the way, not through it.
	const FTransform Was = GetBoneCompTransform(Pose, Hand);
	FVector Goes = FMath::Lerp(Was.GetLocation(), Wrist, W)+FVector(.35, .9, 0.)*(9.*FMath::Sin(UE_DOUBLE_PI*W));
	static const bool bPriorOver = FParse::Param(FCommandLine::Get(), TEXT("PriorHandOverWall"));
	if (Cover.Weight > .01 && Cover.bLow && Cover.bWall && Now.Hand != EHand::Wound && !bPriorOver)
	{
		// Over the wall they are behind, or this side of it. (After a throw the arm came down through the top of it, 21 cm deep for as long as five seconds.)
		const double Into = 9.-((Goes-Cover.WallCm) | Cover.Normal), Under = Cover.WallCm.Z+Cover.TopCm+9.-Goes.Z;
		if (Into > 0. && Under > 0.)
		{
			const double Rise = FMath::SmoothStep(-7., 7., Into-Under);
			Goes += (FVector::UpVector*(Under*Rise)+Cover.Normal*(Into*(1.-Rise)))*Cover.Weight;
		}
	}
	const FCompactPoseBoneIndex Clavicle = Bone(TEXT("clavicle_l"));
	const double Reach = 52.;
	if (Clavicle.IsValid() && FVector::Dist(Shoulder, Goes) > Reach)
	{
		const FVector Root = At(Clavicle);
		FQuat Swing = FQuat::FindBetweenNormals((Shoulder-Root).GetSafeNormal(), (Goes-Root).GetSafeNormal());
		ApplyCompSpaceDeltaRotation(Pose, TEXT("clavicle_l"), FQuat::Slerp(FQuat::Identity, Swing, FMath::Min(.22, (FVector::Dist(Shoulder, Goes)-Reach)/60.)));
	}
	static const bool bPriorAside = FParse::Param(FCommandLine::Get(), TEXT("PriorElbowAside"));
	const FCompactPoseBoneIndex Middle = Bone(TEXT("lowerarm_l"));
	if (Now.Hand == EHand::Wound && Middle.IsValid() && !bPriorAside)
	{
		const double Fold = FMath::Max(SpaceFightHold::Folded(Hips[0], Knees[0]), SpaceFightHold::Folded(Hips[1], Knees[1]));
		if (Fold > .01)
		{
			const FVector Joint2 = At(Joint), Elbow = At(Middle);
			const FVector Aside = F(SpaceFightHold::ElbowAside(V(Joint2), V(Goes), V(Pole), FVector::Dist(Joint2, Elbow), FVector::Dist(Elbow, Was.GetLocation()), Hips, Knees));
			Pole = FMath::Lerp(Pole.GetSafeNormal(), Aside, Fold);
		}
	}
	SolveTwoBoneLimbIK(Pose, FName(TEXT("upperarm_l")), FName(TEXT("lowerarm_l")), FName(TEXT("hand_l")), Goes, Pole.GetSafeNormal(), 1.f);
	Fingers.Normalize();
	const FVector Flat = FVector::VectorPlaneProject(Palm, Fingers).GetSafeNormal();
	if (!Flat.IsNearlyZero())
	{
		// (The left hand has its fingers along +X and its palm to -Y.)
		const FQuat Goal = FRotationMatrix::MakeFromXY(Fingers, -Flat).ToQuat();
		SetBoneCompRotation(Pose, Hand, FQuat::Slerp(Was.GetRotation(), Goal, W).GetNormalized());
	}
	ApplyOneHandFingerCurl(Pose, false, Curl, static_cast<float>(W));
	const FCompactPoseBoneIndex Right = Bone(TEXT("hand_r")), Arm = Bone(TEXT("upperarm_r"));
	if (Now.bBoth && Now.Hand == EHand::Press && Right.IsValid() && Arm.IsValid())
	{
		// A hand's breadth beside the first one, the same way round.
		const FTransform Hung = GetBoneCompTransform(Pose, Right);
		const FVector Across = (At(Arm)-At(Joint)).GetSafeNormal2D(1.e-4, FVector(-1., 0., 0.)), Turned = Fingers-Across*(2.*(Fingers | Across));
		const bool bGrips = !Now.OtherCm.IsZero();
		const FVector There = FMath::Lerp(Hung.GetLocation(), bGrips ? Now.OtherCm+FVector(-3., 0., 0.)-Turned*7.5 : Wrist+Across*15.+(Turned-Fingers)*3.5, W)+FVector(-.35, .9, 0.)*(9.*FMath::Sin(UE_DOUBLE_PI*W));
		SolveTwoBoneLimbIK(Pose, FName(TEXT("upperarm_r")), FName(TEXT("lowerarm_r")), FName(TEXT("hand_r")), There, (bGrips ? FVector(-.75, -.55, -.3) : FVector(-.55, -.35, -.75)).GetSafeNormal(), 1.f);
		// (Its fingers lie along -X and its palm to +Y.)
		if (const FVector Face = FVector::VectorPlaneProject(bGrips ? -Palm : Palm, Turned).GetSafeNormal(); !Face.IsNearlyZero())
		{
			SetBoneCompRotation(Pose, Right, FQuat::Slerp(Hung.GetRotation(), FRotationMatrix::MakeFromXY(-Turned, Face).ToQuat(), W).GetNormalized());
		}
		ApplyOneHandFingerCurl(Pose, true, Curl, static_cast<float>(W));
	}
}
