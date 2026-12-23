// The second half of SpaceBenchWorkPose.inl: the hands, solved last.

/** Each palm to its place, the arm bent after it, and the fingers closed as far as the job wants. */
void ApplyWorkHands(FCompactPose& Pose, const SpaceBenchWork::FPose& Work, const FVector& LeftCm, const FVector& RightCm, const float Alpha, const bool bTool)
{
	const FVector Middle = .5*(LeftCm + RightCm);
	const FVector Across = FVector::VectorPlaneProject(RightCm - LeftCm, FVector::UpVector).GetSafeNormal();
	const FVector Front = Across.Cross(FVector::UpVector).GetSafeNormal();
	if (Across.IsNearlyZero() || Front.Y < .42) { return; }
	// Keep the working area within comfortable reach, whatever the slot was measured for.
	FVector Origin = Middle;
	Origin += Front*(FMath::Clamp(FVector::DotProduct(Middle, Front), 27., 47.) - FVector::DotProduct(Middle, Front));
	static const FName Arms[2][3] = {{TEXT("upperarm_l"), TEXT("lowerarm_l"), TEXT("hand_l")}, {TEXT("upperarm_r"), TEXT("lowerarm_r"), TEXT("hand_r")}};
	static const FName Knuckles[2][3] = {{TEXT("index_01_l"), TEXT("middle_01_l"), TEXT("pinky_01_l")}, {TEXT("index_01_r"), TEXT("middle_01_r"), TEXT("pinky_01_r")}};
	for (int32 Side = 0; Side < 2; ++Side)
	{
		const SpaceBenchWork::FHand& Want = Side ? Work.Right : Work.Left;
		const double Sign = Side ? 1. : -1.;
		const float Weight = static_cast<float>(FMath::SmoothStep(0., 1., Want.On)*FMath::Clamp(Alpha, 0.f, 1.f));
		const FCompactPoseBoneIndex Hand = FindCompactBone(Pose, Arms[Side][2]);
		const FCompactPoseBoneIndex Index = FindCompactBone(Pose, Knuckles[Side][0]), Long = FindCompactBone(Pose, Knuckles[Side][1]), Little = FindCompactBone(Pose, Knuckles[Side][2]);
		if (Weight <= .001f || !Hand.IsValid() || !Index.IsValid() || !Long.IsValid() || !Little.IsValid()) { continue; }
		const auto Position = [&Pose](const FCompactPoseBoneIndex Bone) { return GetBoneCompTransform(Pose, Bone).GetLocation(); };
		const FTransform Wrist = GetBoneCompTransform(Pose, Hand);
		const FVector Along = Position(Long) - Wrist.GetLocation(), Width = (Position(Little) - Position(Index))*Sign;
		if (Along.Cross(Width).IsNearlyZero()) { continue; }
		// Fingers forward and a little inward; rolled so the thumb comes up as the hand closes on something.
		const FVector Heading = (Front - Across*(Sign*(.20+.22*Want.Roll)) - FVector::UpVector*Want.Droop).GetSafeNormal();
		const FVector Flat = Across*FMath::Cos(Want.Roll) - FVector::UpVector*(Sign*FMath::Sin(Want.Roll));
		const FQuat Now = FRotationMatrix::MakeFromXY(Along, Width).ToQuat();
		const FQuat Goal = FRotationMatrix::MakeFromXY(Heading, Flat).ToQuat();
		const FQuat Turned = (Goal*Now.Inverse()*Wrist.GetRotation()).GetNormalized();
		const FVector Palm = Origin + Across*Want.X + Front*Want.Y + FVector::UpVector*Want.Z;
		const FVector Target = Palm - Heading*(.82*Along.Size());
		SolveTwoBoneLimbIK(Pose, Arms[Side][0], Arms[Side][1], Arms[Side][2], Target, FVector(-.62*Sign, -.58, -.72), Weight);
		SetBoneCompRotation(Pose, Hand, FQuat::Slerp(Wrist.GetRotation(), Turned, Weight).GetNormalized());
		if (Side == 1 && bTool) { continue; } // (a tool has its own grip)
		// Flat on the surface, through resting fingers, to closed round a part.
		const float Close = static_cast<float>(Want.Close);
		FHandFingerCurlSpec Curl;
		const float Base[3] = {5.f, 7.f, 5.f}, Shut[3] = {52.f, 62.f, 34.f}, Thumb[3] = {16.f, 20.f, 18.f};
		for (int32 Joint = 0; Joint < 3; ++Joint)
		{
			Curl.ThumbDeg[Joint] = Thumb[Joint]*(.25f+Close);
			Curl.IndexDeg[Joint] = FMath::Lerp(Base[Joint], Shut[Joint]*.86f, Close);
			Curl.MiddleDeg[Joint] = FMath::Lerp(Base[Joint]*1.1f, Shut[Joint], Close);
			Curl.RingDeg[Joint] = FMath::Lerp(Base[Joint]*1.3f, Shut[Joint]*1.05f, Close);
			Curl.PinkyDeg[Joint] = FMath::Lerp(Base[Joint]*1.6f, Shut[Joint]*1.08f, Close);
		}
		ApplyOneHandFingerCurl(Pose, Side == 1, Curl, Weight);
	}
}

void ApplyBenchHands(FCompactPose& Pose, const FSmartObjectPoseParams& Params)
{
	// (Pushed half a metre off their place, or turned to somebody, they let go: the far arm went through the chest.)
	ApplyWorkHands(Pose, Params.Work, Params.LeftHandLocalCm, Params.RightHandLocalCm, Params.HandIKAlpha*Params.FacesWork, !Params.HeldPropId.IsNone());
}
