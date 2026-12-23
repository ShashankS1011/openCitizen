// Applied after the foot pass, so a small pelvis correction doesn't
// drag a planted finger up and down the displayed key.
void ApplyPanelPress(FCompactPose& Pose, const USpaceAnimInstance::FPanelAnimation& Panel)
{
	const auto& Cue = Panel.Touch;
	const auto& Glass = Panel.Glass;
	const bool Right = Cue.Right;
	const double S = Right ? 1. : -1.;
	const float Weight = static_cast<float>(Cue.Weight);
	if (Weight < .001f) { return; }
	const FName Upper(Right ? TEXT("upperarm_r") : TEXT("upperarm_l"));
	const FName Lower(Right ? TEXT("lowerarm_r") : TEXT("lowerarm_l"));
	const FName Wrist(Right ? TEXT("hand_r") : TEXT("hand_l"));
	const FName Collar(Right ? TEXT("clavicle_r") : TEXT("clavicle_l"));
	const auto Arm = FindCompactBone(Pose,Upper);
	const auto Elbow = FindCompactBone(Pose,Lower);
	const auto Hand = FindCompactBone(Pose,Wrist);
	const auto Shoulder = FindCompactBone(Pose,Collar);
	const auto Index = FindCompactBone(Pose,Right ? TEXT("index_01_r") : TEXT("index_01_l"));
	const auto Bend = FindCompactBone(Pose,Right ? TEXT("index_02_r") : TEXT("index_02_l"));
	const auto Tip = FindCompactBone(Pose,Right ? TEXT("index_03_r") : TEXT("index_03_l"));
	const auto Middle = FindCompactBone(Pose,Right ? TEXT("middle_01_r") : TEXT("middle_01_l"));
	const auto Little = FindCompactBone(Pose,Right ? TEXT("pinky_01_r") : TEXT("pinky_01_l"));
	if (!Arm.IsValid() || !Elbow.IsValid() || !Hand.IsValid() || !Index.IsValid() || !Middle.IsValid()
		|| !Little.IsValid() || !Tip.IsValid() || !Bend.IsValid()) { return; }
	const auto Point = [&Pose](FCompactPoseBoneIndex Bone) { return GetBoneCompTransform(Pose,Bone).GetLocation(); };
	if (Shoulder.IsValid())
	{
		// The collarbone takes up a little slack as the forearm extends.
		const FVector Span = Point(Arm) - Point(Shoulder);
		const FVector Follow = Glass.TransformVectorNoScale(FVector(1.8,0.,.67))*Cue.Reach;
		if (Span.SizeSquared()>25.)
		{
			const FQuat Forward = FQuat::FindBetweenNormals(Span.GetSafeNormal(),(Span+Follow).GetSafeNormal());
			ApplyCompSpaceDeltaRotation(Pose, Collar, FQuat::Slerp(FQuat::Identity, Forward, Weight));
		}
	}
	const FTransform Base = GetBoneCompTransform(Pose,Hand);
	const FVector Along = Point(Middle) - Base.GetLocation();
	const FVector Across = (Point(Little) - Point(Index))*S;
	if (Along.Cross(Across).IsNearlyZero()) { return; }
	const double Scale = FMath::Clamp(Along.Size()/8.64, .88, 1.14);
	const FVector Delta = -Glass.InverseTransformPositionNoScale(Point(Arm));
	const SpacePanelTouch::FArm Layout{{Delta.X,Delta.Y,Delta.Z},
		FVector::Distance(Point(Arm),Point(Elbow))+FVector::Distance(Point(Elbow),Point(Hand)),Scale};
	const auto Plan = SpacePanelTouch::Fit(Layout,Cue);
	const float Soft = static_cast<float>(1.-Cue.Reach);
	const FHandFingerCurlSpec Tap = {
		{19.f,31.f,15.f}, {-5.f+14.f*Soft,-4.f+24.f*Soft,10.f*Soft}, {36.f,47.f,18.f},
		{41.f,51.f,23.f}, {49.f,56.f,28.f}
	};
	ApplyOneHandFingerCurl(Pose,Right,Tap,Weight);

	// Reconstruct the offset from this evaluated hand, including the
	// index pad beyond the last joint. Only the wrist is an IK effector.
	const FQuat Basis = FRotationMatrix::MakeFromXY(Along,Across).ToQuat();
	const FQuat Reach = FRotator(FMath::RadiansToDegrees(Plan.Pitch),FMath::RadiansToDegrees(Plan.Yaw),0.).Quaternion();
	const FQuat Palm = FRotationMatrix::MakeFromXY(FVector(1.,-.035*S,.54),FVector(0.,.70,-.71*S)).ToQuat();
	const FQuat Turn = (Glass.GetRotation()*Reach*Palm*Basis.Inverse()).GetNormalized();
	const FVector Pad = Point(Tip)+(Point(Tip)-Point(Bend)).GetSafeNormal()*(2.60*Scale);
	const auto Approach = Cue.Approach(Layout);
	const FVector Touch = Glass.TransformPositionNoScale(FVector(Approach.X-Plan.Skin,Approach.Y,Approach.Z));
	const FVector Target = Touch - Turn.RotateVector(Pad-Base.GetLocation());
	// The nearer the key, the sharper the elbow bends, and it bends down past the ribs. Out to the side it came up
	// level with the shoulder. Only a long reach swings it outward.
	const double Stretch = FMath::Clamp(FVector::Distance(Target,Point(Arm))/FMath::Max(Layout.Length,1.),0.,1.);
	const double Out = FMath::Lerp(.26,.59,FMath::SmoothStep(.62,.95,Stretch));
	SolveTwoBoneLimbIK(Pose,Upper,Lower,Wrist,Target,FVector(-Out*S,-.19,-1.),Weight);
	const FQuat Now = GetBoneCompTransform(Pose,Hand).GetRotation();
	const FQuat Final = (Turn*Base.GetRotation()).GetNormalized();
	SetBoneCompRotation(Pose,Hand,FQuat::Slerp(Now,Final,Weight).GetNormalized());
}
