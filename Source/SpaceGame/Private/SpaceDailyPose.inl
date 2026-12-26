// Everyday actions on the skeleton (SpaceDaily.h, SpaceDailySolve.h). Solved last, over whatever the clips
// and the other layers have done: the back first, then the arms, so the hands are where the things are.

struct FDailyIn
{
	bool bOn = false, bWork = false, bWalking = false, bSeated = false;
	double GroundTop = -1.; // see FSpaceDailyPose
	SpaceDaily::FShown Shown;
	SpaceCarry::FWant Carry;
	SpaceDaily::FAxes Work;
	SpaceDaily::FVec Places[3];
	SpaceDaily::FGrip Gun = SpaceDaily::GripOf(SpaceDaily::EItem::Gun);
	double SeatHeightCm = 0.;
	float Weight = 0.f;     // eased, for the layers that have to make way
	bool bGun = false;
	bool bKnown = false;    // somebody with everyday ways at all
	float Tall = 0.f;       // how far they stand on straight legs rather than on the clip's soft knees
};

// The plan has +X to the right of the person; the component has it to the left.
SpaceDaily::FVec DailyOf(const FVector& V) { return {-V.X, V.Y, V.Z}; }
FVector DailyTo(const SpaceDaily::FVec& V) { return FVector(-V.X, V.Y, V.Z); }

/** How far a bone is turned from the way it stands in the skeleton's own rest. */
FQuat DailyTurn(const FCompactPose& Pose, const FCompactPoseBoneIndex Bone)
{
	const FBoneContainer& Bones = Pose.GetBoneContainer();
	FQuat Rest = FQuat::Identity;
	for (FCompactPoseBoneIndex Joint = Bone; Joint.IsValid(); Joint = Pose.GetParentBoneIndex(Joint)) { Rest = Bones.GetRefPoseTransform(Joint).GetRotation()*Rest; }
	return (GetBoneCompTransform(Pose, Bone).GetRotation()*Rest.Inverse()).GetNormalized();
}

SpaceDaily::FAxes DailyFrame(const FQuat& Turn, const FVector& At)
{
	SpaceDaily::FAxes Out;
	Out.O = DailyOf(At);
	Out.X = DailyOf(Turn.RotateVector(-FVector::ForwardVector)); Out.Y = DailyOf(Turn.RotateVector(FVector::RightVector)); Out.Z = DailyOf(Turn.RotateVector(FVector::UpVector));
	return Out;
}

bool ReadDailyBones(const FCompactPose& Pose, const FDailyIn& In, SpaceDaily::FBones& Out)
{
	static const FName Arms[2][3] = {{TEXT("upperarm_l"), TEXT("lowerarm_l"), TEXT("hand_l")}, {TEXT("upperarm_r"), TEXT("lowerarm_r"), TEXT("hand_r")}};
	const FCompactPoseBoneIndex Head = FindCompactBone(Pose, TEXT("head")), Chest = FindCompactBone(Pose, TEXT("spine_04")), Hips = FindCompactBone(Pose, TEXT("pelvis"));
	if (!Head.IsValid() || !Chest.IsValid() || !Hips.IsValid()) { return false; }
	FVector Shoulders[2];
	for (int32 Side = 0; Side < 2; ++Side)
	{
		FCompactPoseBoneIndex Joint[3] = {FCompactPoseBoneIndex(INDEX_NONE), FCompactPoseBoneIndex(INDEX_NONE), FCompactPoseBoneIndex(INDEX_NONE)};
		FTransform At[3];
		for (int32 I = 0; I < 3; ++I)
		{
			Joint[I] = FindCompactBone(Pose, Arms[Side][I]);
			if (!Joint[I].IsValid()) { return false; }
			At[I] = GetBoneCompTransform(Pose, Joint[I]);
		}
		Shoulders[Side] = At[0].GetLocation();
		Out.Shoulder[Side] = DailyOf(At[0].GetLocation()); Out.Elbow[Side] = DailyOf(At[1].GetLocation()); Out.Wrist[Side] = DailyOf(At[2].GetLocation());
		const double Way = Side ? 1. : -1.;
		const FQuat Hand = At[2].GetRotation();
		Out.Hand[Side] = SpaceDaily::TurnOf(DailyOf(Hand.RotateVector(FVector(-Way,0.,0.))), DailyOf(Hand.RotateVector(FVector(0.,Way,0.))), Side == 1);
		if (Side)
		{
			Out.Upper = FVector::Dist(At[0].GetLocation(), At[1].GetLocation());
			Out.Fore = FVector::Dist(At[1].GetLocation(), At[2].GetLocation());
		}
	}
	Out.Chest = DailyFrame(DailyTurn(Pose, Chest), .5*(Shoulders[0]+Shoulders[1]));
	const FTransform Skull = GetBoneCompTransform(Pose, Head);
	const FQuat Look = DailyTurn(Pose, Head);
	Out.Mouth = DailyFrame(Look, Skull.GetLocation()+Look.RotateVector(FVector(0.,10.3,-1.)));
	Out.Hip = DailyFrame(DailyTurn(Pose, Hips), GetBoneCompTransform(Pose, Hips).GetLocation());
	Out.Gun = In.Gun;
	if (In.bWork) { Out.Work = In.Work; }
	else
	{
		// Down on a knee with nothing measured: a hand above the floor, ahead of the knee that is on it.
		const FCompactPoseBoneIndex Knee = FindCompactBone(Pose, TEXT("calf_r"));
		const FVector At = Knee.IsValid() ? GetBoneCompTransform(Pose, Knee).GetLocation() : FVector(0.,5.,7.);
		Out.Work = {};
		// (The soles are at the body's own zero.) Tools go to the top of what lies there, never quite into it.
		Out.Work.O = {0., At.Y+32., In.GroundTop < 0. ? At.Z+6. : In.GroundTop+1.5};
	}
	for (int32 I = 0; I < 3; ++I) { Out.Place[I] = Out.Work.At(In.Places[I]); }
	return true;
}

/** How far the hips can come up before the straighter leg is all but straight. The idles stand on soft knees,
 * which under a turn or a lean of the trunk looked like somebody about to sit down. */
double RoomToRise(const FCompactPose& Pose)
{
	static const FName Legs[2][3] = {{TEXT("thigh_l"), TEXT("calf_l"), TEXT("foot_l")}, {TEXT("thigh_r"), TEXT("calf_r"), TEXT("foot_r")}};
	double Least = 9.;
	for (int32 Leg = 0; Leg < 2; ++Leg)
	{
		FVector At[3];
		for (int32 Joint = 0; Joint < 3; ++Joint)
		{
			const FCompactPoseBoneIndex Bone = FindCompactBone(Pose, Legs[Leg][Joint]);
			if (!Bone.IsValid()) { return 0.; }
			At[Joint] = GetBoneCompTransform(Pose, Bone).GetLocation();
		}
		const double Long = .993*(FVector::Dist(At[0], At[1])+FVector::Dist(At[1], At[2])), Off = FVector::DistSquared2D(At[0], At[2]);
		Least = FMath::Min(Least, FMath::Sqrt(FMath::Max(0., Long*Long-Off))-(At[0].Z-At[2].Z));
	}
	return FMath::Max(0., Least);
}

/** The back and the head, and on two planted feet the hips. */
void MoveDailyTrunk(FCompactPose& Pose, const SpaceDaily::FTrunk& Body, const bool bPlanted, const double Rise = 0.)
{
	const FCompactPoseBoneIndex Hips = FindCompactBone(Pose, TEXT("pelvis"));
	const FCompactPoseBoneIndex Feet[2] = {FindCompactBone(Pose, TEXT("foot_l")), FindCompactBone(Pose, TEXT("foot_r"))};
	const bool bLegs = bPlanted && Hips.IsValid() && Feet[0].IsValid() && Feet[1].IsValid();
	if (bLegs)
	{
		const FTransform Planted[2] = {GetBoneCompTransform(Pose, Feet[0]), GetBoneCompTransform(Pose, Feet[1])};
		const FVector Shift(-3.1*Body.Side, -13.*Body.Lean-Body.Back, -.7*FMath::Abs(Body.Side)-5.*Body.Lean*Body.Lean-Body.Drop+Rise);
		const FCompactPoseBoneIndex Above = Pose.GetParentBoneIndex(Hips);
		Pose[Hips].AddToTranslation(Above.IsValid() ? GetBoneCompTransform(Pose, Above).InverseTransformVector(Shift) : Shift);
		ApplyCompSpaceDeltaRotation(Pose, TEXT("pelvis"), FQuat(FVector::ForwardVector, -.30*Body.Lean)*FQuat(FVector::RightVector, -.030*Body.Side)*FQuat(FVector::UpVector, .25*Body.Turn));
		static const FName Legs[2][3] = {{TEXT("thigh_l"), TEXT("calf_l"), TEXT("foot_l")}, {TEXT("thigh_r"), TEXT("calf_r"), TEXT("foot_r")}};
		const double Wide = FMath::Min(Body.Drop*.012, .38);
		for (int32 Leg = 0; Leg < 2; ++Leg)
		{
			// (The sole up behind them on the wall: it hangs from the knee, toes down the wall a little.)
			const double Up = Leg ? Body.Foot : 0., Lift = FMath::Sin(UE_DOUBLE_PI*Up);
			const FVector Goal = Planted[Leg].GetLocation()+FVector(3.*Up, -20.*Up+9.*Lift, 34.*Up);
			SolveTwoBoneLimbIK(Pose, Legs[Leg][0], Legs[Leg][1], Legs[Leg][2], Goal, FVector((Leg ? -1. : 1.)*(.12+Wide), .98, .10), 1.f);
			SetBoneCompRotation(Pose, Feet[Leg], FQuat(FVector::ForwardVector, -1.15*Up)*Planted[Leg].GetRotation());
		}
	}
	const TCHAR* Back[] = {TEXT("spine_01"), TEXT("spine_02"), TEXT("spine_03"), TEXT("spine_04")};
	const float Shares[] = {.24f, .30f, .28f, .18f};
	ApplyDistributedLookAt(Pose, static_cast<float>((bLegs ? .75 : 1.)*Body.Turn), static_cast<float>(-(bLegs ? .70 : 1.)*Body.Lean), Back, Shares, 4, static_cast<float>(.040*Body.Side));
	const TCHAR* Neck[] = {TEXT("neck_01"), TEXT("neck_02"), TEXT("head")};
	const float Ease[] = {.34f, .30f, .36f};
	ApplyDistributedLookAt(Pose, static_cast<float>(Body.Look), static_cast<float>(-Body.Nod), Neck, Ease, 3, static_cast<float>(-Body.Tilt));
}

/** A plain body in a seat has only been lowered into it: its knees bend and its feet go to the floor. */
void SitDailyLegs(FCompactPose& Pose, const double SeatHeightCm)
{
	static const FName Legs[2][3] = {{TEXT("thigh_l"), TEXT("calf_l"), TEXT("foot_l")}, {TEXT("thigh_r"), TEXT("calf_r"), TEXT("foot_r")}};
	const double Floor = 90.-SeatHeightCm;
	for (int32 Leg = 0; Leg < 2; ++Leg)
	{
		const FCompactPoseBoneIndex Foot = FindCompactBone(Pose, Legs[Leg][2]);
		if (!Foot.IsValid()) { return; }
		const FQuat Sole = GetBoneCompTransform(Pose, Foot).GetRotation();
		const double Side = Leg ? -1. : 1.;
		SolveTwoBoneLimbIK(Pose, Legs[Leg][0], Legs[Leg][1], Legs[Leg][2], FVector(Side*13., Leg ? 38. : 43., Floor+8.6), FVector(Side*.16, .74, .66), 1.f);
		SetBoneCompRotation(Pose, Foot, Sole);
	}
}

/** The arms and the fingers where the plan has them. */
void SetDailyArms(FCompactPose& Pose, const SpaceDaily::FSolver& Solved, const SpaceDaily::FBones& Bones, float (&OutShort)[2], float (&OutBent)[2])
{
	using namespace SpaceDaily;
	static const FName Arms[2][3] = {{TEXT("upperarm_l"), TEXT("lowerarm_l"), TEXT("hand_l")}, {TEXT("upperarm_r"), TEXT("lowerarm_r"), TEXT("hand_r")}};
	for (int32 Side = 0; Side < 2; ++Side)
	{
		const FArm& Arm = Solved.Arm(Side);
		// (The clip has the arm, and there is something in the hand: only the fingers close on it.)
		const bool bGrips = Arm.bFree && Solved.Held(Side);
		if (Arm.bFree && !bGrips) { continue; }
		if (!bGrips)
		{
		OutShort[Side] = static_cast<float>(Arm.Short*Arm.Share); OutBent[Side] = static_cast<float>(Arm.Bent);
		SolveTwoBoneLimbIK(Pose, Arms[Side][0], Arms[Side][1], Arms[Side][2], DailyTo(Arm.Wrist), DailyTo(Arm.Elbow-(Bones.Shoulder[Side]+Arm.Wrist)*.5).GetSafeNormal(), 1.f);
		const double Way = Side ? 1. : -1.;
		// The hand's own fingers are its -X and its palm looks along +Y, on the right; on the left the other way about.
		SetBoneCompRotation(Pose, FindCompactBone(Pose, Arms[Side][2]), FRotationMatrix::MakeFromXY(DailyTo(Arm.Hand.F)*-Way, DailyTo(Arm.Hand.P)*Way).ToQuat());
		}
		const float Close = static_cast<float>(Arm.Close);
		FHandFingerCurlSpec Curl;
		const float Base[3] = {5.f, 7.f, 5.f}, Shut[3] = {52.f, 62.f, 34.f}, Thumb[3] = {16.f, 20.f, 18.f};
		for (int32 Joint = 0; Joint < 3; ++Joint)
		{
			Curl.ThumbDeg[Joint] = Thumb[Joint]*(.25f+Close);
			Curl.IndexDeg[Joint] = FMath::Lerp(Base[Joint], Shut[Joint]*.86f, static_cast<float>(Arm.Index));
			Curl.MiddleDeg[Joint] = FMath::Lerp(Base[Joint]*1.1f, Shut[Joint], Close);
			Curl.RingDeg[Joint] = FMath::Lerp(Base[Joint]*1.3f, Shut[Joint]*1.05f, Close);
			Curl.PinkyDeg[Joint] = FMath::Lerp(Base[Joint]*1.6f, Shut[Joint]*1.08f, Close);
		}
		ApplyOneHandFingerCurl(Pose, Side == 1, Curl, static_cast<float>(FMath::Clamp(FMath::Max(Arm.Share, Solved.Held(Side)), 0., 1.)));
	}
}

/** Kneeling: the legs and the hips have been put down already, and the trunk bent with them. */
void ApplyDaily(FCompactPose& Pose, const FDailyIn& In, const bool bKneeling, float (&OutShort)[2], float (&OutBent)[2])
{
	using namespace SpaceDaily;
	OutShort[0] = OutShort[1] = OutBent[0] = OutBent[1] = 0.f;
	static const bool bBackFirst = BackFirst() = !FParse::Param(FCommandLine::Get(), TEXT("PriorKneesFirst"));
	(void)bBackFirst;
	if (In.SeatHeightCm > 1.) { SitDailyLegs(Pose, In.SeatHeightCm); }
	// (Last, when the lean and the turn have had their share: what the act wants bent stays bent.)
	const double Captured = Ease(In.Shown.Clip.Share); // (somebody's own knees are bent as they were)
	const auto StandUp = [&](const double Drop)
	{
		if (In.Tall < .01f || bKneeling || In.bSeated) { return; }
		const double Rise = FMath::Max(0., RoomToRise(Pose)-Drop)*In.Tall*(1.-Captured);
		if (Rise > .05) { MoveDailyTrunk(Pose, {}, true, Rise); }
	};
	if (!In.bOn || !In.Shown.On()) { StandUp(0.); return; }
	const bool bPlanted = !In.bSeated && !bKneeling && !In.bWalking;
	if (!bKneeling)
	{
		FTrunk Body = TrunkOf(In.Shown.Body, In.Shown.Weight, !bPlanted);
		if (In.bWalking) { Body.Lean *= .7; Body.Turn *= .5; Body.Look *= .8; }
		MoveDailyTrunk(Pose, Body, bPlanted);
		StandUp(Body.Drop);
	}
	FBones Bones;
	if (!ReadDailyBones(Pose, In, Bones)) { return; }
	// Hands that come short bring the back with them. (But not after a bag in the hand: whoever had shorter arms than it asks for bowed to
	// everybody for as long as they stood there with it.)
	static const bool bPriorHang = FParse::Param(FCommandLine::Get(), TEXT("PriorBagBow"));
	const auto Hangs = [&](const int32 I) { return !bPriorHang && In.Shown.Hand[I].To.In == EFrame::Hip && (In.Shown.Item[I] == EItem::Bag || In.Shown.Item[I] == EItem::Toolbox); };
	for (int32 Pass = 0; Pass < (bKneeling && In.GroundTop >= 0. ? 3 : 2); ++Pass)
	{
		const FSolver Try(In.Shown, Bones);
		const double Short = FMath::Max(Hangs(0) ? 0. : Try.Arm(0).Short*Try.Arm(0).Share, Hangs(1) ? 0. : Try.Arm(1).Short*Try.Arm(1).Share);
		if (Short < .3 || In.bWalking || Captured > .5) { break; }
		FTrunk More;
		More.Lean = BendFor(Short); More.Nod = -.4*More.Lean;
		MoveDailyTrunk(Pose, More, bPlanted);
		if (!ReadDailyBones(Pose, In, Bones)) { return; }
	}
	const FSolver Solved(In.Shown, Bones);
	SetDailyArms(Pose, Solved, Bones, OutShort, OutBent);
	Pose.NormalizeRotations();
}

/** From the game's own thread: what they are at, in the body's own space. */
void ReadDaily(FDailyIn& Out, const FSpaceDailyPose* Now, const FTransform& Body, const FTransform& WeaponInHandR, const bool bWeapon, const bool bWalking, const bool bSeated)
{
	Out.bOn = false; Out.Weight = 0.f; Out.bGun = false; Out.SeatHeightCm = 0.; Out.bKnown = Now != nullptr;
	if (!Now) { return; }
	Out.SeatHeightCm = Now->SeatHeightCm;
	Out.Shown = Now->Shown;
	Out.Carry = Now->Carry;
	Out.bOn = Now->Shown.On() || Now->Carry.On();
	Out.bWalking = bWalking; Out.bSeated = bSeated;
	Out.Weight = static_cast<float>(SpaceDaily::Ease(FMath::Max(Now->Shown.Weight, Now->Carry.Weight)));
	Out.bGun = Now->Shown.Item[1] == SpaceDaily::EItem::Gun;
	Out.bWork = Now->bWork; Out.GroundTop = Now->GroundTop;
	if (Now->bWork)
	{
		const auto Way = [&](const EAxis::Type Axis) { return DailyOf(Body.InverseTransformVectorNoScale(Now->Work.GetUnitAxis(Axis))); };
		Out.Work.O = DailyOf(Body.InverseTransformPosition(Now->Work.GetLocation()));
		Out.Work.X = Way(EAxis::Y); Out.Work.Y = Way(EAxis::X); Out.Work.Z = Way(EAxis::Z);
	}
	for (int32 I = 0; I < 3; ++I) { Out.Places[I] = Now->Places[I]; }
	if (bWeapon)
	{
		// The rifle is held as its own mount has it.
		const auto Of = [](const FVector& V) { return SpaceDaily::FVec{-V.X, V.Y, V.Z}; };
		Out.Gun.At = Of(WeaponInHandR.GetLocation()-FVector(-SpaceDaily::PalmAhead, SpaceDaily::PalmOut, 0.));
		Out.Gun.X = Of(WeaponInHandR.GetUnitAxis(EAxis::X)); Out.Gun.Z = Of(WeaponInHandR.GetUnitAxis(EAxis::Z));
	}
}

/** The hips and the legs of somebody standing: a stance that changes in one frame (at ease, then at the aim) is stepped into
 * over a third of a second. The trunk and arms have joins of their own. */
struct FStandJoin
{
	TArray<FQuat> Last, Gap, Raw;
	TArray<double> Step, RawStep;
	TArray<bool> Mine;
	FVector HipRaw = FVector::ZeroVector;
	double HipStep = 0.;
	FVector HipLast = FVector::ZeroVector, HipGap = FVector::ZeroVector;
	float Age = 10.f;

	void Apply(FCompactPose& Pose, const bool bStanding, const float Dt)
	{
		static const FName Pelvis(TEXT("pelvis")), Trunk(TEXT("spine_01"));
		constexpr float Length = .32f;
		const FCompactPoseBoneIndex Hips = FindCompactBone(Pose, Pelvis), Back = FindCompactBone(Pose, Trunk);
		const int32 N = Pose.GetNumBones();
		if (!Hips.IsValid() || !Back.IsValid()) { return; }
		if (Last.Num() != N)
		{
			Last.SetNum(N); Gap.Init(FQuat::Identity, N); Step.Init(0., N); Mine.Init(false, N);
			for (int32 I = 0; I < N; ++I)
			{
				const FCompactPoseBoneIndex Bone(I), Above = Pose.GetParentBoneIndex(Bone);
				Mine[I] = Bone == Hips || (Bone != Back && Above.IsValid() && Mine[Above.GetInt()]);
				Last[I] = Pose[Bone].GetRotation();
			}
			Raw = Last; RawStep.Init(0., N);
			HipLast = HipRaw = Pose[Hips].GetTranslation(); HipStep = 0.; Age = 10.f;
			return;
		}
		Age += FMath::Max(Dt, 0.f);
		const auto Share = [&] { return 1.-FMath::SmoothStep(0., 1., double(FMath::Min(Age/Length, 1.f))); };
		const double Keep = Share();
		int32 Jumps = 0, RawJumps = 0;
		// What comes in is held against itself, not against what was shown. Against that, a quick bend at the knees was one jump
		// after another once the join had hold of it: it began anew each frame, and the body stood still until the bend was over.
		static const bool bPriorHold = FParse::Param(FCommandLine::Get(), TEXT("PriorJoinHold"));
		for (int32 I = 0; I < N; ++I)
		{
			if (!Mine[I]) { continue; }
			const FQuat& Comes = Pose[FCompactPoseBoneIndex(I)].GetRotation();
			const double Went = Comes.AngularDistance(Raw[I]);
			RawJumps += Went > .055 && Went > 3.*RawStep[I];
			Raw[I] = Comes; RawStep[I] = Went;
			const FQuat Shown = FQuat::Slerp(FQuat::Identity, Gap[I], Keep)*Pose[FCompactPoseBoneIndex(I)].GetRotation();
			const double Moved = Shown.AngularDistance(Last[I]);
			Jumps += Moved > .055 && Moved > 3.*Step[I];
		}
		const FVector HipComes = Pose[Hips].GetTranslation();
		const double HipWent = FVector::Dist(HipComes, HipRaw);
		const bool bRawJump = RawJumps >= 2 || (HipWent > 2.2 && HipWent > 2.5*HipStep);
		HipRaw = HipComes; HipStep = HipWent;
		const bool bJump = bPriorHold ? Jumps >= 2 || FVector::Dist(HipComes+HipGap*Keep, HipLast) > 2.2 : bRawJump;
		if (bStanding && Dt > 0.f && Dt < .12f && bJump)
		{
			for (int32 I = 0; I < N; ++I)
			{
				Gap[I] = Mine[I] ? (Last[I]*Pose[FCompactPoseBoneIndex(I)].GetRotation().Inverse()).GetNormalized() : FQuat::Identity;
				Gap[I].EnforceShortestArcWith(FQuat::Identity);
			}
			HipGap = HipLast-Pose[Hips].GetTranslation();
			Age = 0.f;
		}
		const double Now = Share();
		for (int32 I = 0; I < N; ++I)
		{
			if (!Mine[I]) { continue; }
			FTransform& Bone = Pose[FCompactPoseBoneIndex(I)];
			if (Age < Length) { Bone.SetRotation((FQuat::Slerp(FQuat::Identity, Gap[I], Now)*Bone.GetRotation()).GetNormalized()); }
			Step[I] = Bone.GetRotation().AngularDistance(Last[I]);
			Last[I] = Bone.GetRotation();
		}
		if (Age < Length) { Pose[Hips].AddToTranslation(HipGap*Now); }
		HipLast = Pose[Hips].GetTranslation();
	}
};
