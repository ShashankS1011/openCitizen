// Behind a weapon on target the weight is forward: hips back over the heels, shoulders ahead of the hips.
// The aiming clips stand up straight, or lean away from the shot. Component space, feet left where they are.

/** How far the trunk leans towards what they aim at, in radians: from the hips to the base of the neck. */
double TrunkLean(const FCompactPose& Pose, const FVector& Ahead)
{
	const auto Hips = FindCompactBone(Pose,TEXT("pelvis")), Neck = FindCompactBone(Pose,TEXT("neck_01"));
	if (!Hips.IsValid() || !Neck.IsValid()) { return 0.; }
	const FVector Trunk = GetBoneCompTransform(Pose,Neck).GetLocation() - GetBoneCompTransform(Pose,Hips).GetLocation();
	return FMath::Atan2(Trunk.Dot(Ahead), FMath::Max(Trunk.Z,1.));
}

/** Lean by this much more, from the hips up; the arms and the eyes are solved after it. */
void BraceForward(FCompactPose& Pose, const FVector& Ahead, const double Lean)
{
	if (FMath::Abs(Lean) < .002) { return; }
	const auto Hips = FindCompactBone(Pose,TEXT("pelvis"));
	const FCompactPoseBoneIndex Feet[2] = {FindCompactBone(Pose,TEXT("foot_l")),FindCompactBone(Pose,TEXT("foot_r"))};
	if (!Hips.IsValid() || !Feet[0].IsValid() || !Feet[1].IsValid()) { return; }
	const FTransform Planted[2] = {GetBoneCompTransform(Pose,Feet[0]),GetBoneCompTransform(Pose,Feet[1])};
	const FVector Axis = FVector::UpVector.Cross(Ahead).GetSafeNormal();
	const FVector Shift = -Ahead*(21.*Lean) - FVector::UpVector*(6.5*FMath::Abs(Lean));
	const auto Above = Pose.GetParentBoneIndex(Hips);
	Pose[Hips].AddToTranslation(Above.IsValid() ? GetBoneCompTransform(Pose,Above).InverseTransformVector(Shift) : Shift);
	static const FName Back[5] = {TEXT("pelvis"),TEXT("spine_01"),TEXT("spine_02"),TEXT("spine_03"),TEXT("spine_04")};
	const double Share[5] = {.30,.14,.20,.21,.15};
	for (int32 Bone = 0; Bone < 5; ++Bone) { ApplyCompSpaceDeltaRotation(Pose,Back[Bone],FQuat(Axis,Lean*Share[Bone])); }
	static const FName Legs[2][3] = {{TEXT("thigh_l"),TEXT("calf_l"),TEXT("foot_l")},{TEXT("thigh_r"),TEXT("calf_r"),TEXT("foot_r")}};
	for (int32 Leg = 0; Leg < 2; ++Leg)
	{
		const auto Knee = FindCompactBone(Pose,Legs[Leg][1]);
		const auto Hip = FindCompactBone(Pose,Legs[Leg][0]);
		if (!Knee.IsValid() || !Hip.IsValid()) { continue; }
		// The knee keeps the way it already points.
		const FVector Top = GetBoneCompTransform(Pose,Hip).GetLocation(), Mid = GetBoneCompTransform(Pose,Knee).GetLocation();
		const FVector Down = (Planted[Leg].GetLocation()-Top).GetSafeNormal();
		FVector Pole = FVector::VectorPlaneProject(Mid-Top,Down);
		if (Pole.SizeSquared() < 1.) { Pole = FVector(Leg ? -.12 : .12,.98,.1); }
		SolveTwoBoneLimbIK(Pose,Legs[Leg][0],Legs[Leg][1],Legs[Leg][2],Planted[Leg].GetLocation(),Pole.GetSafeNormal(),1.f);
		SetBoneCompRotation(Pose,Feet[Leg],Planted[Leg].GetRotation());
	}
}
