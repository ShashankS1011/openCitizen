// Flat on the ground with the weapon out ahead: what is left to somebody shot at from a distance with nothing to get behind
// (SpaceFightBody.h, Prone). Down onto a knee, forward over it, and the legs out behind; and the same way back up.

/** The hips and the back, before the weapon is brought to bear: from up on the elbows. */
void FightProneTrunk(FCompactPose& Pose, const FFight& Now)
{
	const FCompactPoseBoneIndex Hips = FindCompactBone(Pose, TEXT("pelvis"));
	const double P = FMath::Clamp(Now.Prone, 0., 1.), W = FMath::SmoothStep(0., .18, P);
	if (W < .002 || !Hips.IsValid()) { return; }
	const FOverKey Seat[] = {{0., -1., 0., 91.}, {.35, -7., 0., 53.}, {.70, -4., 0., 27.}, {1., -9., 0., 15.5}};
	const FOverKey Tips[] = {{0., 0., 0., 0.}, {.35, .34, .10, 0.}, {.70, .98, .28, 0.}, {1., 1.36, .52, 0.}}; // forward from the hips, and back up again along the spine
	const FVector Place = OverTrack(Seat, UE_ARRAY_COUNT(Seat), P), Tip = OverTrack(Tips, UE_ARRAY_COUNT(Tips), P);
	const FVector At = GetBoneCompTransform(Pose, Hips).GetLocation(), Move = (FVector(0., Place.X, Place.Z)-At)*W;
	const FCompactPoseBoneIndex Above = Pose.GetParentBoneIndex(Hips);
	Pose[Hips].AddToTranslation(Above.IsValid() ? GetBoneCompTransform(Pose, Above).InverseTransformVector(Move) : Move);
	const FVector Left(1., 0., 0.);
	ApplyCompSpaceDeltaRotation(Pose, TEXT("pelvis"), FQuat(Left, -Tip.X*W));
	static const FName Back[] = {FName(TEXT("spine_01")), FName(TEXT("spine_02")), FName(TEXT("spine_03")), FName(TEXT("spine_04"))};
	for (const FName Bone : Back) { ApplyCompSpaceDeltaRotation(Pose, Bone, FQuat(Left, .25*Tip.Y*W)); }
	const double Eyes = FMath::Max(0., Tip.X-Tip.Y)*.40*W;
	ApplyCompSpaceDeltaRotation(Pose, TEXT("neck_01"), FQuat(Left, Eyes));
	ApplyCompSpaceDeltaRotation(Pose, TEXT("head"), FQuat(Left, Eyes));
}

/** The free hand on the ground beside the breast, to push the chest up with. */
void FightProneHand(FCompactPose& Pose, const FFight& Now)
{
	const double W = FMath::SmoothStep(0., 1., Now.ProneUp);
	const FCompactPoseBoneIndex Shoulder = FindCompactBone(Pose, TEXT("upperarm_l")), Hand = FindCompactBone(Pose, TEXT("hand_l"));
	if (W < .002 || !Shoulder.IsValid() || !Hand.IsValid()) { return; }
	const FVector At = GetBoneCompTransform(Pose, Shoulder).GetLocation();
	const FQuat Was = GetBoneCompTransform(Pose, Hand).GetRotation();
	SolveTwoBoneLimbIK(Pose, FName(TEXT("upperarm_l")), FName(TEXT("lowerarm_l")), FName(TEXT("hand_l")), FVector(At.X+9., At.Y+7., 7.), FVector(.75, -.60, .1).GetSafeNormal(), static_cast<float>(W));
	// The palm flat on it, the fingers ahead and a little out.
	const FCompactPoseBoneIndex Middle = FindCompactBone(Pose, TEXT("middle_01_l")), Index = FindCompactBone(Pose, TEXT("index_01_l")), Little = FindCompactBone(Pose, TEXT("pinky_01_l"));
	if (!Middle.IsValid() || !Index.IsValid() || !Little.IsValid()) { return; }
	const FTransform Now1 = GetBoneCompTransform(Pose, Hand);
	const FVector Fingers = (GetBoneCompTransform(Pose, Middle).GetLocation()-Now1.GetLocation()).GetSafeNormal();
	const FVector Thumbward = FVector::VectorPlaneProject(GetBoneCompTransform(Pose, Index).GetLocation()-GetBoneCompTransform(Pose, Little).GetLocation(), Fingers).GetSafeNormal();
	const FVector Ahead = FVector(.30, .95, 0.).GetSafeNormal(), Inward = FVector(-.95, .30, 0.).GetSafeNormal();
	const FQuat From = FRotationMatrix::MakeFromXY(Fingers, Thumbward).ToQuat(), To = FRotationMatrix::MakeFromXY(Ahead, Inward).ToQuat();
	SetBoneCompRotation(Pose, Hand, FQuat::Slerp(Was, (To*From.Inverse()*Now1.GetRotation()).GetNormalized(), W).GetNormalized());
}

void FightProneLegs(FCompactPose& Pose, const FFight& Now, const FClipFeet* Clip)
{
	const double P = FMath::Clamp(Now.Prone, 0., 1.), W = FMath::SmoothStep(0., .18, P);
	if (W < .002) { return; }
	const FVector Up = FVector::UpVector, Ahead(0., 1., 0.);
	const FOverKey Right[] = {{0., -8., 11., 9.5}, {.35, -46., 11., 13.}, {.70, -76., 15., 11.}, {1., -93., 21., 8.}};
	const FOverKey Other[] = {{0., 12., -11., 9.5}, {.38, 15., -11., 9.5}, {.72, -52., -19., 13.}, {1., -88., -25., 8.}};
	// (The left foot goes back round the side. Straight back it passed right under a hip a hand's breadth above it, and the knee swung about and bent the wrong way.)
	static const bool bPriorRound = FParse::Param(FCommandLine::Get(), TEXT("PriorProneRound"));
	const FOverKey Swung[] = {{0., 12., -11., 9.5}, {.34, 13., -13., 9.5}, {.52, -14., -42., 13.}, {.72, -54., -34., 12.}, {1., -88., -25., 8.}};
	static const FName Thighs[2] = {FName(TEXT("thigh_l")), FName(TEXT("thigh_r"))}, Shins[2] = {FName(TEXT("calf_l")), FName(TEXT("calf_r"))}, Feet[2] = {FName(TEXT("foot_l")), FName(TEXT("foot_r"))};
	for (int32 I = 0; I < 2; ++I)
	{
		const FCompactPoseBoneIndex Hip = FindCompactBone(Pose, Thighs[I]), Knee = FindCompactBone(Pose, Shins[I]), Ankle = FindCompactBone(Pose, Feet[I]);
		if (!Hip.IsValid() || !Knee.IsValid() || !Ankle.IsValid()) { return; }
		const FTransform Was = Clip && Clip->bHas ? Clip->Foot[I] : GetBoneCompTransform(Pose, Ankle);
		const FVector Joint = GetBoneCompTransform(Pose, Hip).GetLocation(), Bend = GetBoneCompTransform(Pose, Knee).GetLocation()-Joint;
		const FVector Key = I == 0 && !bPriorRound ? OverTrack(Swung, 5, P) : OverTrack(I == 1 ? Right : Other, 4, P);
		const FVector Ends = FMath::Lerp(Was.GetLocation(), FVector(-Key.Y, Key.X, Key.Z), W), Line = (Ends-Joint).GetSafeNormal();
		const FVector Out((I == 0 ? 1. : -1.), 0., 0.);
		// The knee goes ahead while they kneel, and out to the side of them once they lie.
		const double Lies = FMath::SmoothStep(.55, .95, P), Opens = I == 0 && !bPriorRound ? FMath::Max(Lies, FMath::SmoothStep(.34, .56, P)) : Lies;
		const FVector Pole = FVector::VectorPlaneProject(FMath::Lerp(Ahead+Out*.12, Out+Up*.12, Opens), Line).GetSafeNormal(1.e-4, Out);
		const FVector Bent = BendAlong(Joint, Joint+Bend, GetBoneCompTransform(Pose, Ankle).GetLocation(), Line, Pole);
		SolveTwoBoneLimbIK(Pose, Thighs[I], Shins[I], Feet[I], Ends, FMath::Lerp(Bent, Pole, W).GetSafeNormal(1.e-4, Pole), 1.f);
		FQuat Rest = FQuat::Identity;
		for (auto Each = Ankle; Each.IsValid(); Each = Pose.GetParentBoneIndex(Each)) { Rest = Pose.GetBoneContainer().GetRefPoseTransform(Each).GetRotation()*Rest; }
		// Flat, then up on the toes under the knee, then lying on its inner edge with the toes out.
		const double Tucks = I == 1 ? FMath::SmoothStep(.10, .35, P) : FMath::SmoothStep(.42, .70, P);
		const FVector Tucked = (Ahead*.45-Up*.9).GetSafeNormal(), Laid = (-Ahead*.62+Out*.76-Up*.05).GetSafeNormal();
		const FVector Toe = FMath::Lerp(FMath::Lerp(Ahead, Tucked, Tucks), Laid, Lies).GetSafeNormal(1.e-4, Laid);
		const FVector Top = FVector::VectorPlaneProject(FMath::Lerp(FMath::Lerp(Up, Ahead, Tucks), (-Up*.75-Ahead*.3), Lies), Toe).GetSafeNormal(1.e-4, Up);
		SetBoneCompRotation(Pose, Ankle, FQuat::Slerp(Was.GetRotation(), FRotationMatrix::MakeFromYZ(Toe, Top).ToQuat()*Rest, W).GetNormalized());
	}
}
