FQuat SeatFootReference(const FCompactPose& Pose,FCompactPoseBoneIndex Index)
{
	FQuat Result=FQuat::Identity;
	while (Index.IsValid())
	{
		Result=Pose.GetRefPose(Index).GetRotation()*Result;
		Index=Pose.GetParentBoneIndex(Index);
	}
	return Result.GetNormalized();
}

// The reference sitting solver places both feet directly in front of the
// chair. During an approach that would swivel both knees and ankles at once.
// Preserve the authored pole and sole through the turn, then ease into rest.
void FitBenchLeg(FCompactPose& Pose,FName Thigh,FName Shin,FName Foot,FName Toe,
	const FVector& PelvisShift,double Rest,FVector& Goal,FVector& Pole,FQuat& Rotation,const SpaceBench::FSole* Sole=nullptr)
{
	const auto HipIndex = FindCompactBone(Pose,Thigh);
	const auto KneeIndex = FindCompactBone(Pose,Shin);
	const auto BootIndex = FindCompactBone(Pose,Foot);
	const auto ToeIndex = FindCompactBone(Pose,Toe);
	if (!HipIndex.IsValid() || !KneeIndex.IsValid() || !BootIndex.IsValid()) { return; }
	const FVector Hip = GetBoneCompTransform(Pose,HipIndex).GetLocation();
	const FVector Knee = GetBoneCompTransform(Pose,KneeIndex).GetLocation();
	const FTransform Boot = GetBoneCompTransform(Pose,BootIndex);
	const FVector Ankle = Boot.GetLocation();
	const FVector Axis = (Ankle-Hip).GetSafeNormal();
	const FVector Bend = FVector::VectorPlaneProject(Knee-Hip,Axis);
	if (Sole && ToeIndex.IsValid() && Pose.GetParentBoneIndex(ToeIndex)==BootIndex)
	{
		if (Sole->Yaw!=0.)
		{
			// Turning on a stool: the boot stays as it was set down, and the knee follows half way.
			Rotation=FQuat(FVector::UpVector,FMath::DegreesToRadians(Sole->Yaw))*Rotation;
			Pole=FQuat(FVector::UpVector,FMath::DegreesToRadians(Sole->Yaw*.55)).RotateVector(Pole);
		}
		const FVector ToBall=Pose[ToeIndex].GetLocation();
		const double Length=ToBall.Size();
		const FVector Flat=Rotation.RotateVector(ToBall);
		const FVector Natural=FQuat::Slerp(Boot.GetRotation(),Rotation,Rest).RotateVector(ToBall);
		if (Length>8. && Length<23. && Flat.Size2D()>6. && Natural.Size2D()>1.)
		{
			// Keep the actor's turn on each forefoot. Remove sideways
			// roll before finding the minimum lift of the trailing heel.
			const FVector Along=Natural.GetSafeNormal2D();
			const FVector Ball(-Sole->Side,Sole->Fwd,Sole->Height);
			const FVector Span=Hip-Ball;
			const double Reach=.992*(FVector::Dist(Hip,Knee)+FVector::Dist(Knee,Ankle));
			const double Pitch=SpaceBench::Roll(-Span.Dot(Along),Span.Z,Span.SizeSquared(),Length,Reach,
				FMath::Atan2(-Natural.Z,Natural.Size2D()));
			const FQuat Level=FQuat::FindBetweenNormals(Flat.GetSafeNormal2D(),Along)*Rotation;
			Rotation=(FQuat(Along^FVector::UpVector,Pitch-FMath::Atan2(-Flat.Z,Flat.Size2D()))*Level).GetNormalized();
			Goal=Ball-Rotation.RotateVector(ToBall);
			// The child toes stay level as the heel pivots. Without
			// this counter-rotation the end of the boot cuts the floor.
			Pose[ToeIndex].SetRotation((Rotation.Inverse()*Level*Pose.GetRefPose(ToeIndex).GetRotation()).GetNormalized());
			// A straightening knee can lose its projected direction.
			// Fall back to the reference knee pole through that limit.
			const FVector Direction=Bend.GetSafeNormal();
			const double Confidence=SpaceBench::Ease(1.8,9.8,Bend.Size())
				*SpaceBench::Ease(-.19,.48,Direction.Dot(Pole))*(1.-Rest);
			Pole=FMath::Lerp(Pole,Direction,Confidence).GetSafeNormal();
			return;
		}
	}
	if (Bend.SizeSquared()>4.) { Pole = FMath::Lerp(Bend.GetSafeNormal(),Pole,Rest).GetSafeNormal(); }
	Rotation = FQuat::Slerp(Boot.GetRotation(),Rotation,Rest).GetNormalized();
	Goal = FMath::Lerp(Ankle-PelvisShift,Goal,Rest);
	Goal.Z = FMath::Max(7.85,Goal.Z);
	if (ToeIndex.IsValid())
	{
		const FVector Offset = GetBoneCompTransform(Pose,ToeIndex).GetLocation()-Ankle;
		const double ToBall = Rotation.RotateVector(Boot.GetRotation().UnrotateVector(Offset)).Z;
		Goal.Z = FMath::Max(Goal.Z,2.44-ToBall);
	}
}

// Apply after the locomotion-to-seat pose blend, which otherwise pulls
// both boots along with the root during the first 200 ms of the walk-in.
void ApplyBenchContacts(FCompactPose& Pose,const FSmartObjectPoseParams& Params)
{
	const auto Leg = [&](FName Thigh,FName Shin,FName Foot,FName Toe,double Side,const SpaceBench::FSole& Plant)
	{
		const auto BootIndex=FindCompactBone(Pose,Foot);
		if (!BootIndex.IsValid()) { return; }
		FQuat Rotation=SeatFootReference(Pose,BootIndex);
		FVector Goal(14.*Side,40.,8.6),Pole(.10*Side,.98,.14);
		FitBenchLeg(Pose,Thigh,Shin,Foot,Toe,FVector::ZeroVector,Params.BenchFootRest,Goal,Pole,Rotation,&Plant);
		SolveTwoBoneLimbIK(Pose,Thigh,Shin,Foot,Goal,Pole,1.f);
		SetBoneCompRotation(Pose,BootIndex,Rotation);
	};
	static const FName L1(TEXT("thigh_l")),L2(TEXT("calf_l")),L3(TEXT("foot_l")),L4(TEXT("ball_l"));
	static const FName R1(TEXT("thigh_r")),R2(TEXT("calf_r")),R3(TEXT("foot_r")),R4(TEXT("ball_r"));
	Leg(L1,L2,L3,L4,1.,Params.BenchFeet.Left);
	Leg(R1,R2,R3,R4,-1.,Params.BenchFeet.Right);
}
