// Keeping their feet on a ship under way (SpaceSeaLegs.h). Solved over whatever they are doing: the feet stay on
// the deck, and hands that are at a job stay at it.

/** Free to come up; at a job that stays where it is; or round something that goes with the body. */
enum class ESeaHands : uint8 { Free, AtWork, Holding };

void ApplySeaLegs(FCompactPose& Pose, const SpaceSeaLegs::FPose& Sea, const float Standing, const ESeaHands Hands)
{
	if (!Sea.Any()) { return; }
	const FCompactPoseBoneIndex Hips = FindCompactBone(Pose, TEXT("pelvis"));
	if (!Hips.IsValid()) { return; }
	static const FName Legs[2][3] = {{TEXT("thigh_l"), TEXT("calf_l"), TEXT("foot_l")}, {TEXT("thigh_r"), TEXT("calf_r"), TEXT("foot_r")}};
	static const FName Arms[2][3] = {{TEXT("upperarm_l"), TEXT("lowerarm_l"), TEXT("hand_l")}, {TEXT("upperarm_r"), TEXT("lowerarm_r"), TEXT("hand_r")}};
	FTransform Foot[2], Hand[2];
	FVector Elbow[2];
	for (int32 Side = 0; Side < 2; ++Side)
	{
		const FCompactPoseBoneIndex Sole = FindCompactBone(Pose, Legs[Side][2]), Palm = FindCompactBone(Pose, Arms[Side][2]);
		const FCompactPoseBoneIndex Shoulder = FindCompactBone(Pose, Arms[Side][0]), Joint = FindCompactBone(Pose, Arms[Side][1]);
		if (!Sole.IsValid() || !Palm.IsValid() || !Shoulder.IsValid() || !Joint.IsValid()) { return; }
		Foot[Side] = GetBoneCompTransform(Pose, Sole);
		Hand[Side] = GetBoneCompTransform(Pose, Palm);
		const FVector Top = GetBoneCompTransform(Pose, Shoulder).GetLocation();
		Elbow[Side] = FVector::VectorPlaneProject(GetBoneCompTransform(Pose, Joint).GetLocation()-Top, (Hand[Side].GetLocation()-Top).GetSafeNormal()).GetSafeNormal();
	}
	if (Standing > .01f)
	{
		const FVector Shift = FVector(Sea.ShiftX, Sea.ShiftY, -Sea.Drop)*Standing;
		const FCompactPoseBoneIndex Above = Pose.GetParentBoneIndex(Hips);
		Pose[Hips].AddToTranslation(Above.IsValid() ? GetBoneCompTransform(Pose, Above).InverseTransformVector(Shift) : Shift);
		for (int32 Side = 0; Side < 2; ++Side)
		{
			const double Out = Side ? -1. : 1.;
			const FVector To = Foot[Side].GetLocation()+FVector(Out*Sea.Width*Standing, 0., 0.);
			SolveTwoBoneLimbIK(Pose, Legs[Side][0], Legs[Side][1], Legs[Side][2], To, FVector(Out*.12, 1., .05).GetSafeNormal(), 1.f);
			SetBoneCompRotation(Pose, FindCompactBone(Pose, Legs[Side][2]), Foot[Side].GetRotation());
		}
	}
	const double Back = FMath::Lerp(.45, 1., static_cast<double>(Standing));
	const FQuat Lean = FQuat(FVector::RightVector, Sea.LeanX*Back)*FQuat(FVector::ForwardVector, -Sea.LeanY*Back);
	const auto Bend = [&Pose](const TCHAR* Bone, const FQuat& Whole, const double Share)
	{
		ApplyCompSpaceDeltaRotation(Pose, Bone, FQuat::Slerp(FQuat::Identity, Whole, Share).GetNormalized());
	};
	Bend(TEXT("spine_01"), Lean, .30); Bend(TEXT("spine_02"), Lean, .30); Bend(TEXT("spine_03"), Lean, .25); Bend(TEXT("spine_04"), Lean, .15);
	// The head keeps level, nearly.
	const FQuat Level = Lean.Inverse();
	Bend(TEXT("neck_01"), Level, .28); Bend(TEXT("neck_02"), Level, .22); Bend(TEXT("head"), Level, .28);
	for (int32 Side = 0; Side < 2; ++Side)
	{
		if (Hands == ESeaHands::Holding) { continue; }
		if (Hands == ESeaHands::AtWork)
		{
			SolveTwoBoneLimbIK(Pose, Arms[Side][0], Arms[Side][1], Arms[Side][2], Hand[Side].GetLocation(), Elbow[Side].IsNearlyZero() ? FVector(Side ? -.5 : .5, -.6, -.6).GetSafeNormal() : Elbow[Side], 1.f);
			SetBoneCompRotation(Pose, FindCompactBone(Pose, Arms[Side][2]), Hand[Side].GetRotation());
			continue;
		}
		const double Up = (Side ? Sea.ArmR : Sea.ArmL)*Standing, Out = Side ? 1. : -1.;
		if (Up < .01) { continue; }
		ApplyCompSpaceDeltaRotation(Pose, Arms[Side][0], FQuat(FVector::RightVector, Out*.72*Up)*FQuat(FVector::ForwardVector, .20*Up));
		ApplyCompSpaceDeltaRotation(Pose, Arms[Side][1], FQuat(FVector::ForwardVector, .30*Up));
	}
}
