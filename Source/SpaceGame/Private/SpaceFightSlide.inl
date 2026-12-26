// Down onto one thigh the last two metres to something low, one leg out ahead and the other folded under (SpaceFightBody.h, Slide).
// It goes on over the finished pose, so the weapon stays in both hands across the chest as it was.

void FightSlide(FCompactPose& Pose, const FFight& Now)
{
	const double W = FMath::SmoothStep(0., 1., Now.Slide);
	const FCompactPoseBoneIndex Hips = FindCompactBone(Pose, TEXT("pelvis"));
	if (W < .002 || !Hips.IsValid()) { return; }
	static const FName Thighs[2] = {FName(TEXT("thigh_l")), FName(TEXT("thigh_r"))}, Shins[2] = {FName(TEXT("calf_l")), FName(TEXT("calf_r"))}, Feet[2] = {FName(TEXT("foot_l")), FName(TEXT("foot_r"))};
	FTransform Foot[2];
	FVector Knee[2], Leg[2];
	for (int32 L = 0; L < 2; ++L)
	{
		const FCompactPoseBoneIndex A = FindCompactBone(Pose, Feet[L]), K = FindCompactBone(Pose, Shins[L]), T = FindCompactBone(Pose, Thighs[L]);
		if (!A.IsValid() || !K.IsValid() || !T.IsValid()) { return; }
		Foot[L] = GetBoneCompTransform(Pose, A);
		Knee[L] = GetBoneCompTransform(Pose, K).GetLocation()-GetBoneCompTransform(Pose, T).GetLocation();
		Leg[L] = Foot[L].GetLocation()-GetBoneCompTransform(Pose, T).GetLocation();
	}
	const FVector Way = Now.SlideWay.GetSafeNormal2D(1.e-4, FVector(0., 1., 0.)), Left = Way^FVector::UpVector;
	// (Laid over the run as it came, the hips went with it: as the run beneath changed from ahead to sideways they whipped ten degrees a frame to and fro on the ground.
	// They lie the way they slide now, and the back takes up what is left between them and the chest, which stays with the weapon.)
	static const bool bPriorSwing = FParse::Param(FCommandLine::Get(), TEXT("PriorSlideSwing"));
	static const FName Spine[] = {FName(TEXT("spine_01")), FName(TEXT("spine_02")), FName(TEXT("spine_03")), FName(TEXT("spine_04")), FName(TEXT("spine_05"))};
	const FCompactPoseBoneIndex Top = FindCompactBone(Pose, Spine[4]);
	const bool bLies = !bPriorSwing && Top.IsValid();
	if (bLies)
	{
		const auto RestOf = [&Pose](FCompactPoseBoneIndex Each) { FQuat Out = FQuat::Identity; for (; Each.IsValid(); Each = Pose.GetParentBoneIndex(Each)) { Out = Pose.GetBoneContainer().GetRefPoseTransform(Each).GetRotation()*Out; } return Out; };
		const FTransform At = GetBoneCompTransform(Pose, Hips);
		const FQuat Chest = GetBoneCompTransform(Pose, Top).GetRotation();
		const FVector Move = FVector(0., 0., (27.-At.GetLocation().Z)*W)-Way*(5.*W);
		const FCompactPoseBoneIndex Above = Pose.GetParentBoneIndex(Hips);
		Pose[Hips].AddToTranslation(Above.IsValid() ? GetBoneCompTransform(Pose, Above).InverseTransformVector(Move) : Move);
		const FQuat Round = FQuat(FVector::UpVector, FMath::Atan2(-Way.X, Way.Y)), HipsRest = RestOf(Hips), ChestRest = RestOf(Top);
		const FQuat Lies = FQuat::MakeFromRotationVector(Left*.58-Way*.20)*Round*HipsRest;
		SetBoneCompRotation(Pose, Hips, FQuat::Slerp(At.GetRotation(), Lies, W).GetNormalized());
		// The chest: as it came, leaned back with the hips, and never further round from them than a back turns.
		FQuat Swing, Turn;
		(Chest*(Round*ChestRest).Inverse()).ToSwingTwist(FVector::UpVector, Swing, Turn);
		const double Off = FMath::UnwindRadians(Turn.GetTwistAngle(FVector::UpVector));
		const FQuat Goes = FQuat::MakeFromRotationVector(Left*.38)*Swing*FQuat(FVector::UpVector, FMath::Clamp(Off, -.85, .85))*Round*ChestRest;
		const FQuat Wants = FQuat::Slerp(Chest, Goes, W).GetNormalized();
		for (int32 I = 0; I < 5; ++I)
		{
			const FQuat Remains = Wants*GetBoneCompTransform(Pose, Top).GetRotation().Inverse();
			ApplyCompSpaceDeltaRotation(Pose, Spine[I], FQuat::Slerp(FQuat::Identity, Remains, 1./(5-I)));
		}
		ApplyCompSpaceDeltaRotation(Pose, TEXT("neck_01"), FQuat::MakeFromRotationVector(Left*(-.16*W)));
		ApplyCompSpaceDeltaRotation(Pose, TEXT("head"), FQuat::MakeFromRotationVector(Left*(-.16*W)));
	}
	// Down first, and the back goes over behind the hips; over onto the right thigh a little.
	else
	{
		const FVector At = GetBoneCompTransform(Pose, Hips).GetLocation();
		const FVector Move = FVector(0., 0., (27.-At.Z)*W)-Way*(5.*W);
		const FCompactPoseBoneIndex Above = Pose.GetParentBoneIndex(Hips);
		Pose[Hips].AddToTranslation(Above.IsValid() ? GetBoneCompTransform(Pose, Above).InverseTransformVector(Move) : Move);
		ApplyCompSpaceDeltaRotation(Pose, TEXT("pelvis"), FQuat::MakeFromRotationVector((Left*.58-Way*.20)*W));
		static const FName Back[] = {FName(TEXT("spine_01")), FName(TEXT("spine_02")), FName(TEXT("spine_03")), FName(TEXT("spine_04"))};
		for (const FName Bone : Back) { ApplyCompSpaceDeltaRotation(Pose, Bone, FQuat::MakeFromRotationVector((Left*-.045+Way*.045)*W)); }
		// The eyes stay level and ahead.
		ApplyCompSpaceDeltaRotation(Pose, TEXT("neck_01"), FQuat::MakeFromRotationVector(Left*(-.16*W)));
		ApplyCompSpaceDeltaRotation(Pose, TEXT("head"), FQuat::MakeFromRotationVector(Left*(-.16*W)));
	}
	// Sideways on, the hips go round to the way they slide, or one thigh lies across the other. The back gives that back: the weapon stays where it points.
	static const bool bPriorTurn = FParse::Param(FCommandLine::Get(), TEXT("PriorSlideHips"));
	if (const double Round = FMath::Clamp(FMath::Atan2(-Way.X, Way.Y), -.95, .95)*W; !bLies && !bPriorTurn && FMath::Abs(Round) > .02)
	{
		ApplyCompSpaceDeltaRotation(Pose, TEXT("pelvis"), FQuat(FVector::UpVector, Round));
		for (const TCHAR* Bone : {TEXT("spine_01"), TEXT("spine_02"), TEXT("spine_03"), TEXT("spine_04")}) { ApplyCompSpaceDeltaRotation(Pose, Bone, FQuat(FVector::UpVector, -.25*Round)); }
	}
	const FVector Seat = GetBoneCompTransform(Pose, Hips).GetLocation();
	// The leading heel stops short of what they are sliding up to: the knee comes up instead.
	const double Out = FMath::Clamp(Now.SlideRoom-20., 24., 71.);
	const FVector Goal[2] = {Seat*FVector(1., 1., 0.)+Way*Out+Left*9.+FVector(0., 0., 12.5), Seat*FVector(1., 1., 0.)+Way*2.+Left*5.+FVector(0., 0., 9.5)};
	FVector Pole[2] = {(FVector::UpVector+Way*.25+Left*.12).GetSafeNormal(), (Way*.78-Left*.62-FVector::UpVector*.10).GetSafeNormal()};
	for (int32 L = 0; L < 2; ++L)
	{
		const FCompactPoseBoneIndex Hip = FindCompactBone(Pose, Thighs[L]), Ankle = FindCompactBone(Pose, Feet[L]);
		const FVector Ends = FMath::Lerp(Foot[L].GetLocation(), Goal[L], W), Line = (Ends-GetBoneCompTransform(Pose, Hip).GetLocation()).GetSafeNormal();
		// (Folded that tightly the knee swings below the hip and the heel: it was 15 cm in the ground all the way. Up to where it lies on it.)
		static const bool bPriorKnee = FParse::Param(FCommandLine::Get(), TEXT("PriorSlideKnee"));
		if (L == 1 && !bPriorKnee)
		{
			const FVector From = GetBoneCompTransform(Pose, Hip).GetLocation(), Over = FVector::VectorPlaneProject(FVector::UpVector, Line);
			const double A = Knee[L].Size(), B = (Leg[L]-Knee[L]).Size(), D = FMath::Clamp(FVector::Dist(Ends, From), 6., A+B-1.);
			const double X = (A*A-B*B+D*D)/(2.*D), Far = FMath::Sqrt(FMath::Max(1., A*A-X*X)), Need = (7.5-From.Z-Line.Z*X)/Far, Rises = Over.Size();
			const FVector Bends = FVector::VectorPlaneProject(Pole[L], Line).GetSafeNormal();
			if (Rises > .2 && Bends.Z < Need)
			{
				const FVector High = Over/Rises, Flat = (Bends-High*(Bends | High)).GetSafeNormal();
				const double Lifts = FMath::Clamp(Need/Rises, -1., 1.);
				Pole[L] = Flat*FMath::Sqrt(FMath::Max(0., 1.-Lifts*Lifts))+High*Lifts;
			}
		}
		const FVector Was = BendAlong(FVector::ZeroVector, Knee[L], Leg[L], Line, FVector(0., 1., 0.));
		SolveTwoBoneLimbIK(Pose, Thighs[L], Shins[L], Feet[L], Ends, FMath::Lerp(Was, Pole[L], W).GetSafeNormal(1.e-4, Pole[L]), 1.f);
		FQuat Rest = FQuat::Identity;
		for (auto Each = Ankle; Each.IsValid(); Each = Pose.GetParentBoneIndex(Each)) { Rest = Pose.GetBoneContainer().GetRefPoseTransform(Each).GetRotation()*Rest; }
		if (L == 0)
		{
			// On the edge of the heel, toes up.
			const FQuat Sole = FQuat(Left, .62)*FQuat::FindBetweenNormals(FVector(0., 1., 0.), Way)*Rest;
			SetBoneCompRotation(Pose, Ankle, FQuat::Slerp(Foot[L].GetRotation(), Sole, W).GetNormalized());
		}
		else
		{
			// The folded one lies along the ground on its outer edge, stretched.
			const FVector Shin = (GetBoneCompTransform(Pose, Ankle).GetLocation()-GetBoneCompTransform(Pose, FindCompactBone(Pose, Shins[L])).GetLocation()).GetSafeNormal();
			const FVector Toe = (Shin*.75+Left*.35-FVector::UpVector*.05).GetSafeNormal(), Top = FVector::VectorPlaneProject(-Left*.8+FVector::UpVector*.2, Toe).GetSafeNormal();
			const FQuat Lies = FRotationMatrix::MakeFromYZ(Toe, Top).ToQuat()*Rest;
			SetBoneCompRotation(Pose, Ankle, FQuat::Slerp(Foot[L].GetRotation(), Lies, W).GetNormalized());
		}
	}
}
