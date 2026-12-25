// Down on one knee at a job, or huddled behind something (SpaceGroundPose.h). Solved over the standing
// idle once everything else has been, so the feet stay on the floor and the hands where the work is.

/** Hips and feet where the plan has them, and the back bent over whatever they are at. */
void ApplyGroundLegs(FCompactPose& Pose, const bool bKneel, const float Progress, const SpaceBenchWork::FBody& Body)
{
	static const FName Legs[2][4] = {{TEXT("thigh_l"), TEXT("calf_l"), TEXT("foot_l"), TEXT("ball_l")}, {TEXT("thigh_r"), TEXT("calf_r"), TEXT("foot_r"), TEXT("ball_r")}};
	const FCompactPoseBoneIndex Hips = FindCompactBone(Pose, TEXT("pelvis"));
	FCompactPoseBoneIndex Bones[2][4] = {{FCompactPoseBoneIndex(INDEX_NONE), FCompactPoseBoneIndex(INDEX_NONE), FCompactPoseBoneIndex(INDEX_NONE), FCompactPoseBoneIndex(INDEX_NONE)},
		{FCompactPoseBoneIndex(INDEX_NONE), FCompactPoseBoneIndex(INDEX_NONE), FCompactPoseBoneIndex(INDEX_NONE), FCompactPoseBoneIndex(INDEX_NONE)}};
	if (Progress <= .001f || !Hips.IsValid()) { return; }
	SpaceGroundPose::FBody Stands;
	FQuat Soles[2], Toes[2];
	const auto Plain = [](const FVector& V) { return SpaceGroundPose::FVec{V.X, V.Y, V.Z}; };
	for (int32 Leg = 0; Leg < 2; ++Leg)
	{
		for (int32 Joint = 0; Joint < 4; ++Joint)
		{
			Bones[Leg][Joint] = FindCompactBone(Pose, Legs[Leg][Joint]);
			if (!Bones[Leg][Joint].IsValid()) { return; }
		}
		Soles[Leg] = GetBoneCompTransform(Pose, Bones[Leg][2]).GetRotation();
		Toes[Leg] = GetBoneCompTransform(Pose, Bones[Leg][3]).GetRotation();
		Stands.Ankle[Leg] = Plain(GetBoneCompTransform(Pose, Bones[Leg][2]).GetLocation());
		Stands.Ball[Leg] = Plain(GetBoneCompTransform(Pose, Bones[Leg][3]).GetLocation());
	}
	const double Down = SpaceGroundPose::Ease(Progress);
	// The pelvis tips first; the hip joints are then read where that leaves them.
	const double Tip = bKneel ? .24+.30*Body.Lean : .42;
	ApplyCompSpaceDeltaRotation(Pose, TEXT("pelvis"), FQuat(FVector::ForwardVector, -Tip*Down)*FQuat(FVector::UpVector, .3*Body.Turn*Down));
	for (int32 Leg = 0; Leg < 2; ++Leg)
	{
		const FVector Hip = GetBoneCompTransform(Pose, Bones[Leg][0]).GetLocation(), Knee = GetBoneCompTransform(Pose, Bones[Leg][1]).GetLocation();
		Stands.Hip[Leg] = Plain(Hip);
		if (Leg == 0)
		{
			Stands.Thigh = FVector::Dist(Hip, Knee);
			Stands.Calf = FVector::Dist(Knee, GetBoneCompTransform(Pose, Bones[Leg][2]).GetLocation());
		}
	}
	static const bool bPriorSplay = FParse::Param(FCommandLine::Get(), TEXT("PriorKneelSplay"));
	const SpaceGroundPose::FTarget Plan = bKneel ? SpaceGroundPose::Kneel(Stands, Progress, bPriorSplay ? 0. : 1.) : SpaceGroundPose::Huddle(Stands, Progress);
	const FVector Shift(Plan.HipShift.X, Plan.HipShift.Y, Plan.HipShift.Z);
	const FCompactPoseBoneIndex Above = Pose.GetParentBoneIndex(Hips);
	Pose[Hips].AddToTranslation(Above.IsValid() ? GetBoneCompTransform(Pose, Above).InverseTransformVector(Shift) : Shift);
	for (int32 Leg = 0; Leg < 2; ++Leg)
	{
		const SpaceGroundPose::FLeg& Want = Plan.Leg[Leg];
		SolveTwoBoneLimbIK(Pose, Legs[Leg][0], Legs[Leg][1], Legs[Leg][2], FVector(Want.Ankle.X, Want.Ankle.Y, Want.Ankle.Z), FVector(Want.Pole.X, Want.Pole.Y, Want.Pole.Z), 1.f);
		SetBoneCompRotation(Pose, Bones[Leg][2], FQuat(FVector::ForwardVector, -Want.Pitch)*Soles[Leg]);
		SetBoneCompRotation(Pose, Bones[Leg][3], Toes[Leg]); // (the toes stay flat on the floor)
	}
	const double Bow = (bKneel ? .60+Body.Lean : .62)*Down;
	const TCHAR* Back[] = {TEXT("spine_01"), TEXT("spine_02"), TEXT("spine_03"), TEXT("spine_04")};
	const float Shares[] = {.24f, .30f, .28f, .18f};
	ApplyDistributedLookAt(Pose, static_cast<float>(.7*Body.Turn*Down), static_cast<float>(-Bow), Back, Shares, 4);
	if (bKneel)
	{
		const TCHAR* Neck[] = {TEXT("neck_01"), TEXT("neck_02"), TEXT("head")};
		const float Ease[] = {.34f, .30f, .36f};
		ApplyDistributedLookAt(Pose, static_cast<float>(Body.Glance*Down), static_cast<float>((.10-.35*Body.Lean-Body.Nod)*Down), Neck, Ease, 3);
	}
}

/** Both hands over a job a little above the floor, ahead of the knee that is down. */
void ApplyGroundHands(FCompactPose& Pose, const SpaceBenchWork::FPose& Work, const float Progress, const bool bTool)
{
	const float Alpha = static_cast<float>(SpaceGroundPose::Ease((Progress-.52)/.46));
	const FCompactPoseBoneIndex Knee = FindCompactBone(Pose, TEXT("calf_r"));
	// The hands lead. They hung by the hips until the thighs were up, and then the way to the work was through the thigh, with the elbow in the ribs.
	static const bool bPriorLead = FParse::Param(FCommandLine::Get(), TEXT("PriorKneelHands"));
	if (const double Lead = bPriorLead || !Work.On() ? 0. : SpaceGroundPose::Ease((Progress-.04)/.34); Lead > .001)
	{
		static const FName Arms[2][3] = {{FName(TEXT("upperarm_l")), FName(TEXT("lowerarm_l")), FName(TEXT("hand_l"))}, {FName(TEXT("upperarm_r")), FName(TEXT("lowerarm_r")), FName(TEXT("hand_r"))}};
		for (int32 I = 0; I < 2; ++I)
		{
			const FCompactPoseBoneIndex Joint = FindCompactBone(Pose, Arms[I][0]), Hand = FindCompactBone(Pose, Arms[I][2]);
			if (!Joint.IsValid() || !Hand.IsValid()) { continue; }
			const double Out = I ? -1. : 1.;
			const FTransform Was = GetBoneCompTransform(Pose, Hand);
			const FVector Goal = GetBoneCompTransform(Pose, Joint).GetLocation()+FVector(-3.*Out, 25., -36.);
			SolveTwoBoneLimbIK(Pose, Arms[I][0], Arms[I][1], Arms[I][2], FMath::Lerp(Was.GetLocation(), Goal, Lead), FVector(.50*Out, -.35, -.79), static_cast<float>(FMath::Min(1., Lead*4.)));
		}
	}
	if (Alpha <= .001f || !Knee.IsValid() || !Work.On()) { return; }
	const FVector At = GetBoneCompTransform(Pose, Knee).GetLocation();
	const FVector Middle(-1., At.Y+37., At.Z+17.);
	ApplyWorkHands(Pose, Work, Middle+FVector(12.,0.,0.), Middle-FVector(12.,0.,0.), Alpha, bTool);
}
