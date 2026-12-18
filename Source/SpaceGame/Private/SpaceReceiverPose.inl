// Receiver-local centimetres. The frame is sampled once on the game thread
// so the two wrists stay on the same moving handles through turns and steps.
void ApplyReceiverGrip(FCompactPose& Pose, const FSmartObjectPoseParams& Params)
{
	const auto& Device = Params.ScannerInMesh;
	const float Weight = Params.ScannerGrip;
	for (const bool Right : {false,true})
	{
		const double S = Right ? 1. : -1.;
		const FName ArmName(Right ? TEXT("upperarm_r") : TEXT("upperarm_l"));
		const FName ElbowName(Right ? TEXT("lowerarm_r") : TEXT("lowerarm_l"));
		const FName HandName(Right ? TEXT("hand_r") : TEXT("hand_l"));
		const auto Arm = FindCompactBone(Pose,ArmName);
		const auto Hand = FindCompactBone(Pose,HandName);
		const auto Centre = FindCompactBone(Pose,Right ? TEXT("middle_01_r") : TEXT("middle_01_l"));
		const auto Index = FindCompactBone(Pose,Right ? TEXT("index_01_r") : TEXT("index_01_l"));
		const auto Little = FindCompactBone(Pose,Right ? TEXT("pinky_01_r") : TEXT("pinky_01_l"));
		if (!Arm.IsValid() || !Hand.IsValid() || !Centre.IsValid() || !Little.IsValid() || !Index.IsValid()) { continue; }
		const auto Position = [&Pose](FCompactPoseBoneIndex Bone) { return GetBoneCompTransform(Pose,Bone).GetLocation(); };

		// Offsets from the two 15.25 cm grip centres were fitted against
		// the reference hand surface. Adjust the palm depth on other cuts.
		const double Scale = FMath::Clamp(FVector::Dist(Position(Centre),Position(Hand))/8.604,.88,1.13);
		const FVector GripAt(S*15.25,0.,-1.40);
		const FVector Start = GripAt + FVector(6.142*S,1.683,4.894)*Scale;
		const FVector Wrist = Device.TransformPositionNoScale(Start);
		// The solver takes a bend direction, not a point. Including the
		// shoulder's height here used to flip both elbows up to eye level.
		const FVector Pole(-S*.54,-.26,-1.);
		SolveTwoBoneLimbIK(Pose,ArmName,ElbowName,HandName,Wrist,Pole,Weight);
		const FTransform Base = GetBoneCompTransform(Pose,Hand);
		const FVector Along = Position(Centre) - Base.GetLocation();
		const FVector Across = (Position(Little)-Position(Index))*S;
		if (Along.Cross(Across).IsNearlyZero()) { continue; }
		const FQuat Current = FRotationMatrix::MakeFromXY(Along,Across).ToQuat();
		const FQuat Target = Device.GetRotation()*FRotationMatrix::MakeFromXY(
			FVector(-.413*S,-.321,-1.),FVector(-.058,S,0.)).ToQuat();
		const FQuat Fitted = (Target*Current.Inverse()*Base.GetRotation()).GetNormalized();
		SetBoneCompRotation(Pose, Hand,FQuat::Slerp(Base.GetRotation(),Fitted,Weight));
		const float Press = Right ? Params.ScannerPress : 0.f;
		FHandFingerCurlSpec Hold = {
			{14.87f,53.84f-3.6f*Press,37.29f-2.3f*Press}, {19.77f,83.04f,5.f},
			{46.72f,57.59f,28.03f}, {47.06f,49.52f,32.47f}, {27.72f,54.48f,6.86f}
		};
		if (Right && Params.bOperateScanner)
		{
			const auto Thumb = SpaceReceiverMotion::Thumb(Press, Params.ScannerDial);
			Hold.ThumbDeg[0] = static_cast<float>(Thumb.Base);
			Hold.ThumbDeg[1] = static_cast<float>(Thumb.Middle);
			Hold.ThumbDeg[2] = static_cast<float>(Thumb.End);
			ApplyOneHandFingerCurl(Pose,Right,Hold,Weight);
			// Oppose the right thumb without moving the other four fingers
			// off the handle, even as the whole unit banks on a step.
			const FQuat Roll(FVector::RightVector, FMath::DegreesToRadians(Thumb.Across*Weight));
			const FQuat Sweep(FVector::UpVector, FMath::DegreesToRadians(Thumb.Around*Weight));
			const FQuat Frame = Device.GetRotation();
			static const FName BaseJoint(TEXT("thumb_01_r"));
			ApplyCompSpaceDeltaRotation(Pose, BaseJoint, Frame * Roll * Sweep * Frame.Inverse());
		}
		else { ApplyOneHandFingerCurl(Pose,Right,Hold,Weight); }
	}
}
