// Lifting and carrying on the skeleton (SpaceCarry.h). The trunk, the hips and the feet first, then the load where that
// leaves it, then the hands on the load. The load itself is moved to the very place once the pose is done
// (USpaceAnimInstance::NativePostEvaluateAnimation), so it never lags behind the hands.

struct FCarryKept
{
	SpaceDaily::FVec At, Goes;  // the load as it swings after the body, and how fast it does
	bool bSwings = false, bLoad = false;
	FTransform Load = FTransform::Identity; // in the body's own space
	double Bent = 0.;
	double Strides = 0.; // on their way with it
	double Captured = 0.; // how much of the body under it is a clip of somebody with such a load (USpaceAnimInstance, each frame)
	double ArmsTheirs = 0.; // and of the arms, which keep it when they stop and set off
};

void MoveCarryTrunk(FCompactPose& Pose, const SpaceCarry::FBodyNow& Body, const SpaceCarry::FWant& Want, const bool bWalking, const double Much)
{
	static const FName Legs[2][3] = {{TEXT("thigh_l"), TEXT("calf_l"), TEXT("foot_l")}, {TEXT("thigh_r"), TEXT("calf_r"), TEXT("foot_r")}};
	const FCompactPoseBoneIndex Hips = FindCompactBone(Pose, TEXT("pelvis")), Feet[2] = {FindCompactBone(Pose, Legs[0][2]), FindCompactBone(Pose, Legs[1][2])};
	if (!Hips.IsValid() || !Feet[0].IsValid() || !Feet[1].IsValid()) { return; }
	FTransform Planted[2] = {GetBoneCompTransform(Pose, Feet[0]), GetBoneCompTransform(Pose, Feet[1])};
	const double Weight = SpaceDaily::Ease(Want.Weight)*Much;
	const FVector Shift(-3.1*Body.Side, -Body.Back, -.7*FMath::Abs(Body.Side)-Body.Drop);
	const FCompactPoseBoneIndex Above = Pose.GetParentBoneIndex(Hips);
	Pose[Hips].AddToTranslation(Above.IsValid() ? GetBoneCompTransform(Pose, Above).InverseTransformVector(Shift) : Shift);
	// A straight back bends at the hips. Leaning away from a load is the back's own doing.
	const double Hinge = Body.Lean > 0. ? .72 : .30;
	ApplyCompSpaceDeltaRotation(Pose, TEXT("pelvis"), FQuat(FVector::ForwardVector, -Hinge*Body.Lean)*FQuat(FVector::RightVector, -.030*Body.Side)*FQuat(FVector::UpVector, .25*Body.Turn));
	const double Wide = FMath::Min(Body.Drop*.013, .55);
	for (int32 Leg = 0; Leg < 2; ++Leg)
	{
		const double Out = Leg ? 1. : -1.;
		Planted[Leg].AddToTranslation(DailyTo(Want.Foot[Leg])*(Weight*(bWalking ? .5 : 1.)));
		const FQuat Splay(FVector::UpVector, Out*Want.Splay*Weight*(bWalking ? .4 : 1.));
		SolveTwoBoneLimbIK(Pose, Legs[Leg][0], Legs[Leg][1], Legs[Leg][2], Planted[Leg].GetLocation(), FVector(-Out*(.12+Wide), .98, .10), 1.f);
		SetBoneCompRotation(Pose, Feet[Leg], Splay*Planted[Leg].GetRotation());
	}
	const TCHAR* Back[] = {TEXT("spine_01"), TEXT("spine_02"), TEXT("spine_03"), TEXT("spine_04")};
	const float Shares[] = {.30f, .30f, .24f, .16f};
	ApplyDistributedLookAt(Pose, static_cast<float>(.75*Body.Turn), static_cast<float>(-(1.-Hinge)*Body.Lean), Back, Shares, 4, static_cast<float>(.045*Body.Side));
	const TCHAR* Neck[] = {TEXT("neck_01"), TEXT("neck_02"), TEXT("head")};
	const float Ease[] = {.34f, .30f, .36f};
	ApplyDistributedLookAt(Pose, static_cast<float>(Body.Look), static_cast<float>(-Body.Nod), Neck, Ease, 3, static_cast<float>(-Body.Tilt));
}

void ApplyCarry(FCompactPose& Pose, const FDailyIn& In, FCarryKept& Kept, const float Dt, float (&OutShort)[2], float (&OutBent)[2])
{
	using namespace SpaceDaily;
	const SpaceCarry::FWant& Want = In.Carry;
	OutShort[0] = OutShort[1] = OutBent[0] = OutBent[1] = 0.f;
	Kept.bLoad = false;
	if (In.Tall > .01f)
	{
		const double Rise = RoomToRise(Pose)*In.Tall*(1.-Kept.Captured);
		if (Rise > .05) { MoveDailyTrunk(Pose, {}, true, Rise); }
	}
	FBones Bones;
	if (!ReadDailyBones(Pose, In, Bones)) { return; }
	SpaceCarry::FStand Stand;
	const FVec Mid = (Bones.Shoulder[0]+Bones.Shoulder[1])*.5;
	Stand.Hip = Bones.Hip.O; Stand.Neck = Mid-Bones.Hip.O; Stand.Neck.X = 0.;
	Stand.Half = .5*(Bones.Shoulder[1]-Bones.Shoulder[0]).Size(); Stand.Arm = Bones.Upper+Bones.Fore;
	const FVec At = In.Work.O;
	const double Yaw = FMath::Atan2(In.Work.X.Y, In.Work.X.X);
	static const bool bPriorCarryLegs = FParse::Param(FCommandLine::Get(), TEXT("PriorCarryLegs"));
	Kept.Strides = bPriorCarryLegs ? 0. : FMath::FInterpTo(Kept.Strides, In.bWalking ? 1. : 0., static_cast<double>(Dt), 5.);
	SpaceCarry::FBodyNow Body = SpaceCarry::BodyFor(Stand, Want, At, Yaw, In.bWalking, Kept.Strides);
	const double Captured = FMath::Clamp(Kept.Captured, 0., 1.), Sum = 1.-Captured;
	if (Captured > 0.) { for (double* V : {&Body.Lean, &Body.Drop, &Body.Back, &Body.Turn, &Body.Side, &Body.Nod, &Body.Look, &Body.Tilt}) { *V *= Sum; }
		// (Theirs stood higher or lower: the legs and the back share the rest of the way.)
		Body.Drop += Captured*Want.Lower*.6*Want.Knees; Body.Lean += Captured*Want.Lower*.4/40.*Want.Bow;
	}
	MoveCarryTrunk(Pose, Body, Want, In.bWalking, Sum);
	if (!ReadDailyBones(Pose, In, Bones)) { return; }
	FVec Held; // between the palms as the clip has them
	if (Kept.ArmsTheirs > 0.) { const FSolver Clip(FShown{}, Bones); Held = (Clip.Arm(0).Palm+Clip.Arm(1).Palm)*.5; }
	// (With half of somebody's arms still swinging, there is nothing between them to go by.)
	const double Own = Ease((FMath::Clamp(Kept.ArmsTheirs, 0., 1.)-.55)/.45);
	const auto Place = [&]
	{
		FVec Knee[2];
		static const FName Shins[2] = {TEXT("calf_l"), TEXT("calf_r")};
		for (int32 Leg = 0; Leg < 2; ++Leg) { const FCompactPoseBoneIndex Bone = FindCompactBone(Pose, Shins[Leg]); Knee[Leg] = Bone.IsValid() ? DailyOf(GetBoneCompTransform(Pose, Bone).GetLocation()) : FVec{Leg ? 12. : -12.,8.,50.}; }
		return SpaceCarry::LoadFor(Stand, Want, At, Yaw, Bones, Knee, Body.Lean, Held, Own);
	};
	SpaceCarry::FLoadNow Load = Place();
	// Weight comes after: it dips when they step and swings on when they stop.
	const double Free = Want.bHas && Want.Load != SpaceCarry::ELoad::Pallet && Want.Load != SpaceCarry::ELoad::Trunk && Want.Load != SpaceCarry::ELoad::Tow ? Ease((Want.Up-.72)/.28) : 0.;
	if (Free > 0. && Dt > 0.f)
	{
		if (!Kept.bSwings || (Load.At.O-Kept.At).Size() > 12.) { Kept.At = Load.At.O; Kept.Goes = {}; Kept.bSwings = true; }
		const double Steps = FMath::Clamp(FMath::CeilToInt32(Dt/.009f), 1, 12), H = Dt/Steps, Rate = 19., Damp = .56;
		for (int32 I = 0; I < Steps; ++I)
		{
			Kept.Goes = Kept.Goes+((Load.At.O-Kept.At)*(Rate*Rate)-Kept.Goes*(2.*Damp*Rate))*H;
			Kept.At = Kept.At+Kept.Goes*H;
		}
		FVec Late = Kept.At-Load.At.O;
		const double Far = Late.Size();
		if (Far > 3.2) { Late = Late*(3.2/Far); }
		// (Up against the belly it cannot swing in any further.)
		Late.Y = FMath::Max(Late.Y, -.6);
		Load.At.O = Load.At.O+Late*(Free*Sum);
	}
	else { Kept.bSwings = false; }
	const FShown Hands = SpaceCarry::HandsFor(Want, Load.Bent);
	Bones.Work = Load.At;
	for (int32 Pass = 0; Pass < 2 && !Want.bHas; ++Pass)
	{
		const FSolver Try(Hands, Bones);
		const double Short = FMath::Max(Try.Arm(0).Short*Try.Arm(0).Share, Try.Arm(1).Short*Try.Arm(1).Share)*FMath::Max(Want.Bow, .2);
		if (Short < .3) { break; }
		FTrunk More;
		More.Lean = BendFor(Short); More.Nod = -.4*More.Lean;
		MoveDailyTrunk(Pose, More, true);
		if (!ReadDailyBones(Pose, In, Bones)) { return; }
		Bones.Work = Load.At;
	}
	const FSolver Solved(Hands, Bones);
	SetDailyArms(Pose, Solved, Bones, OutShort, OutBent);
	Kept.Load = FTransform(FRotationMatrix::MakeFromXZ(DailyTo(Load.At.Y), DailyTo(Load.At.Z)).ToQuat(), DailyTo(Load.At.O));
	Kept.Bent = Load.Bent; Kept.bLoad = Want.bHas;
	Pose.NormalizeRotations();
}
