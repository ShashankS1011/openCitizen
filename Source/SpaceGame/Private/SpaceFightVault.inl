// Over something low without stopping: a hand flat on the top of it, the hips over beside the hand, both legs drawn up and through on the
// other side, and down running (SpaceFightBody.h, Over). The clips for this were squeezed into two thirds of a second and carried up a
// second time by the way they were moved, a metre over the wall. This is worked out from the wall itself, so it fits whatever they go over.

struct FOverKey { double At, Along, Right, High; };

/** A point carried through its keys without stopping at them. */
FVector OverTrack(const FOverKey* Keys, const int32 N, const double At)
{
	int32 I = 0;
	while (I < N-2 && At > Keys[I+1].At) { ++I; }
	const auto P = [&](const int32 K) { return FVector(Keys[K].Along, Keys[K].Right, Keys[K].High); };
	const auto Slope = [&](const int32 K)
	{
		if (K == 0 || K == N-1) { return FVector::ZeroVector; }
		const FVector A = (P(K)-P(K-1))/FMath::Max(.01, Keys[K].At-Keys[K-1].At), B = (P(K+1)-P(K))/FMath::Max(.01, Keys[K+1].At-Keys[K].At);
		// (Where it turns back it stands still for an instant, so that nothing goes past its key and into the wall.)
		FVector Out;
		for (int32 X = 0; X < 3; ++X) { Out[X] = A[X]*B[X] <= 0. ? 0. : 2.*A[X]*B[X]/(A[X]+B[X]); }
		return Out;
	};
	const double Span = FMath::Max(.01, Keys[I+1].At-Keys[I].At);
	return FMath::CubicInterp(P(I), Slope(I)*Span, P(I+1), Slope(I+1)*Span, FMath::Clamp((At-Keys[I].At)/Span, 0., 1.));
}

/** The second leg used to go round outside the first, with its shin through the other thigh, and the hips were too low over anything tall to fold
 * either. Now they ride higher, the first leg is gone sooner, and the second is drawn up behind the hips and only comes through once those are over.
 * (Worked out outside the game for walls of 60 to 110 cm, by how far thighs and shins of a grown person are inside one another.) */
bool PriorOverKeys() { static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorOverKeys")); return bPrior; }

/** The hips and the back: before the weapon and the hand are seen to. */
void FightOverTrunk(FCompactPose& Pose, const FFight& Now)
{
	const FCompactPoseBoneIndex Hips = FindCompactBone(Pose, TEXT("pelvis"));
	const double W = FMath::SmoothStep(0., 1., Now.Over), U = Now.OverAt;
	if (W < .002 || !Hips.IsValid()) { return; }
	const FVector Way = Now.OverWay.GetSafeNormal2D(1.e-4, FVector(0., 1., 0.)), Left = Way^FVector::UpVector;
	const double Tall = FMath::SmoothStep(45., 75., Now.OverTop); // (over a kerb they only lift their feet)
	const bool bPrior = PriorOverKeys();
	const double High = FMath::Max(95., Now.OverTop+23.)+(bPrior ? 0. : 11.8);
	const FOverKey Seat[] = {{0., 0., 0., 90.}, {.12, 0., 0., bPrior ? 84. : 92.}, {.36, 0., 0., High-3.}, {.52, 0., 0., High}, {.70, 0., 0., FMath::Lerp(94., High, bPrior ? .55 : .67)}, {.88, 0., 0., 79.}, {1., 0., 0., 88.}};
	const double Up = OverTrack(Seat, UE_ARRAY_COUNT(Seat), U).Z;
	const double Mid = FMath::SmoothStep(.10, .38, U)*(1.-FMath::SmoothStep(.58, .84, U)), Land = FMath::SmoothStep(.70, .88, U)*(1.-FMath::SmoothStep(.90, 1., U));
	const FVector At = GetBoneCompTransform(Pose, Hips).GetLocation();
	const FVector Move = FVector(0., 0., (Up-At.Z)*W)+Left*(5.*Mid*Tall*W)-Way*(bPrior ? 0. : 7.8*Mid*W);
	const FCompactPoseBoneIndex Above = Pose.GetParentBoneIndex(Hips);
	Pose[Hips].AddToTranslation(Above.IsValid() ? GetBoneCompTransform(Pose, Above).InverseTransformVector(Move) : Move);
	// Over toward the hand, with the hips turned up on the side the legs go through.
	ApplyCompSpaceDeltaRotation(Pose, TEXT("pelvis"), FQuat::MakeFromRotationVector((Way*(.40*Mid*Tall)-Left*(.16*Mid+.14*Land))*W));
	static const FName Back[] = {FName(TEXT("spine_01")), FName(TEXT("spine_02")), FName(TEXT("spine_03")), FName(TEXT("spine_04"))};
	for (const FName Bone : Back) { ApplyCompSpaceDeltaRotation(Pose, Bone, FQuat::MakeFromRotationVector((Way*((bPrior ? -.02 : .05)*Mid*Tall)-Left*(.055*Mid+.05*Land))*W)); } // (down to the hand on the top)
	// The eyes stay level, on where they are going to come down.
	ApplyCompSpaceDeltaRotation(Pose, TEXT("neck_01"), FQuat::MakeFromRotationVector((Way*(-.12*Mid*Tall)+Left*(.10*Mid+.12*Land))*W));
	ApplyCompSpaceDeltaRotation(Pose, TEXT("head"), FQuat::MakeFromRotationVector((Way*(-.12*Mid*Tall)+Left*(.06*Mid+.12*Land))*W));
}

void FightOverLegs(FCompactPose& Pose, const FFight& Now, const FClipFeet* Clip)
{
	const double W = FMath::SmoothStep(0., 1., FMath::Max(Now.Over, Now.OverLegs)), U = Now.OverAt;
	if (W < .002) { return; }
	const FVector Way = Now.OverWay.GetSafeNormal2D(1.e-4, FVector(0., 1., 0.)), Left = Way^FVector::UpVector;
	const double F = Now.OverFront, B = Now.OverBack, L = Now.OverLong, T = Now.OverTop, Out = FMath::Lerp(12., 25., FMath::SmoothStep(45., 75., T)), Clear = T+16.;
	constexpr double Sole = 9.5;
	// How far along the way, how far to the right of it, and how high the ankle is. A planted foot stays where it is in the world.
	const FOverKey LeadWas[] = {{0., -14., 9., 16.}, {.13, F-36., Out*.7, FMath::Max(24., T*.60)}, {.23, F-23., Out+15., T+10.}, {.32, F+10., Out+12., Clear}, {.50, B+26., Out, Clear}, {.68, B+42., Out*.7, FMath::Max(22., T*.6)}, {.83, L+8., 10., Sole}, {.96, L+8., 10., Sole}, {1., L+10., 10., Sole+5.}};
	const FOverKey TrailWas[] = {{0., F-40., -9., Sole}, {.18, F-40., -9., Sole}, {.27, F-38., -6., Sole+9.}, {.41, F-20., Out*.8, T+4.}, {.50, F+2., Out, Clear}, {.65, B+15., Out, Clear}, {.79, B+34., Out*.4, FMath::Max(24., T*.55)}, {.95, L+38., -9., Sole+1.}, {1., L+40., -9., Sole}};
	const FOverKey LeadNow[] = {{0., -14., 9., 16.}, {.13, F-43., Out*.7, FMath::Max(24., T*.48)}, {.23, F-37., Out+20., T+2.}, {.32, F+10., Out+20., T+23.}, {.50, B+36., Out+10., T+23.}, {.68, B+42., Out*.7, FMath::Max(22., T*.6)}, {.83, L+8., 10., Sole}, {.96, L+8., 10., Sole}, {1., L+10., 10., Sole+5.}};
	const FOverKey TrailNow[] = {{0., F-40., -9., Sole}, {.18, F-40., -9., Sole}, {.27, F-38., -8., Sole+34.}, {.42, F-29., Out*.35, T-7.}, {.55, F-20.5, Out*1.03, T+15.}, {.66, B-13., Out*1.4, T+12.}, {.77, B+45., Out*.6, FMath::Max(24., T*.90)}, {.95, L+38., -9., Sole+1.}, {1., L+40., -9., Sole}};
	static_assert(UE_ARRAY_COUNT(LeadWas) == UE_ARRAY_COUNT(LeadNow) && UE_ARRAY_COUNT(TrailWas) == UE_ARRAY_COUNT(TrailNow));
	const bool bPriorKeys = PriorOverKeys();
	const FOverKey* const Lead = bPriorKeys ? LeadWas : LeadNow;
	const FOverKey* const Trail = bPriorKeys ? TrailWas : TrailNow;
	static const FName Thighs[2] = {FName(TEXT("thigh_l")), FName(TEXT("thigh_r"))}, Shins[2] = {FName(TEXT("calf_l")), FName(TEXT("calf_r"))}, Feet[2] = {FName(TEXT("foot_l")), FName(TEXT("foot_r"))};
	for (int32 I = 0; I < 2; ++I)
	{
		const FCompactPoseBoneIndex Hip = FindCompactBone(Pose, Thighs[I]), Knee = FindCompactBone(Pose, Shins[I]), Ankle = FindCompactBone(Pose, Feet[I]);
		if (!Hip.IsValid() || !Knee.IsValid() || !Ankle.IsValid()) { return; }
		const FTransform Was = Clip && Clip->bHas ? Clip->Foot[I] : GetBoneCompTransform(Pose, Ankle);
		const FVector Joint = GetBoneCompTransform(Pose, Hip).GetLocation(), Bend = GetBoneCompTransform(Pose, Knee).GetLocation()-Joint;
		const FVector Key = I == 1 ? OverTrack(Lead, UE_ARRAY_COUNT(LeadNow), U) : OverTrack(Trail, UE_ARRAY_COUNT(TrailNow), U);
		const FVector Goal = Way*(Key.X-Now.OverGone)-Left*Key.Y+FVector(0., 0., Key.Z);
		// (Given back to the walk it is picked up and carried there, not dragged.)
		const double Up1 = U >= .999 ? 4.*W*(1.-W)*FMath::Min(7., .15*FVector::Dist2D(Was.GetLocation(), Goal)) : 0.;
		const FVector Ends = FMath::Lerp(Was.GetLocation(), Goal, W)+FVector(0., 0., Up1), Line = (Ends-Joint).GetSafeNormal();
		const double Drawn = FMath::SmoothStep(.12, .30, U)*(1.-FMath::SmoothStep(.62, .82, U)); // knees up, and out to that side
		const FVector Pole = FVector::VectorPlaneProject(Way-Left*((I == 1 || bPriorKeys ? .30 : 1.10)*Drawn)+FVector::UpVector*(.9*Drawn), Line).GetSafeNormal(1.e-4, Way);
		const FVector Bent = FVector::VectorPlaneProject(Bend, Line).GetSafeNormal(1.e-4, Pole);
		SolveTwoBoneLimbIK(Pose, Thighs[I], Shins[I], Feet[I], Ends, FMath::Lerp(Bent, Pole, W).GetSafeNormal(1.e-4, Pole), 1.f);
		FQuat Rest = FQuat::Identity;
		for (auto Each = Ankle; Each.IsValid(); Each = Pose.GetParentBoneIndex(Each)) { Rest = Pose.GetBoneContainer().GetRefPoseTransform(Each).GetRotation()*Rest; }
		// Flat on the ground, and hanging a little from the shin while it is off it.
		const FVector Shin = (GetBoneCompTransform(Pose, Ankle).GetLocation()-GetBoneCompTransform(Pose, Knee).GetLocation()).GetSafeNormal();
		const FVector Hang = (FVector::VectorPlaneProject(Way+FVector::UpVector*.5, Shin).GetSafeNormal(1.e-4, Way)+Shin*.35).GetSafeNormal();
		const double Off = FMath::SmoothStep(2., 22., Key.Z-Sole);
		const FVector Toe = FMath::Lerp(Way, Hang, Off).GetSafeNormal(1.e-4, Way), Top = FVector::VectorPlaneProject(FMath::Lerp(FVector::UpVector, -Shin, Off), Toe).GetSafeNormal(1.e-4, FVector::UpVector);
		const FQuat Lies = FRotationMatrix::MakeFromYZ(Toe, Top).ToQuat()*Rest;
		SetBoneCompRotation(Pose, Ankle, FQuat::Slerp(Was.GetRotation(), Lies, W).GetNormalized());
	}
}
