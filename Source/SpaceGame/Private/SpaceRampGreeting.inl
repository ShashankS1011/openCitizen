// Acknowledging the host across the pad. Solve the arm in the mesh's
// local frame (+Y forward). Form the palm axes from the live knuckles so
// this works on the different MetaHuman bind poses and arm lengths.
void ApplyRampGreeting(FCompactPose& Pose, const float Remaining)
{
	const auto Beat = SpaceDayTrip::FWave::At(Remaining);
	if (Beat.Blend < .001) { return; }
	static const FName Arm(TEXT("upperarm_r")), Elbow(TEXT("lowerarm_r")), Wrist(TEXT("hand_r"));
	static const FName Finger[][3] = {
		{TEXT("index_01_r"),TEXT("index_02_r"),TEXT("index_03_r")},
		{TEXT("middle_01_r"),TEXT("middle_02_r"),TEXT("middle_03_r")},
		{TEXT("ring_01_r"),TEXT("ring_02_r"),TEXT("ring_03_r")},
		{TEXT("pinky_01_r"),TEXT("pinky_02_r"),TEXT("pinky_03_r")},
		{TEXT("thumb_01_r"),TEXT("thumb_02_r"),TEXT("thumb_03_r")}
	};
	const auto Shoulder = FindCompactBone(Pose,Arm), Mid = FindCompactBone(Pose,Elbow), Hand = FindCompactBone(Pose,Wrist);
	if (!Shoulder.IsValid() || !Mid.IsValid() || !Hand.IsValid()) { return; }
	const auto P = [&Pose](FCompactPoseBoneIndex I) { return GetBoneCompTransform(Pose,I).GetLocation(); };
	const FVector Across(-1.,0.,0.);
	const FVector Front(0.,1.,0.);
	const FVector Up(0.,0.,1.);
	const double Span = (P(Mid)-P(Shoulder)).Size() + (P(Hand)-P(Mid)).Size();
	if (Span < 30. || Span > 94.) { return; }
	const FVector Aim = P(Shoulder) + Span*((.345+.096*Beat.Arc)*Across +
		(.388-.05*Beat.Extension)*Front + (.34-.032*Beat.Dip)*Up);
	const FVector Pole = Across*.76-Front*.22-Up*.97;
	SolveTwoBoneLimbIK(Pose,Arm,Elbow,Wrist,Aim,Pole,static_cast<float>(Beat.Blend));
	const auto Index = FindCompactBone(Pose,Finger[0][0]);
	const auto Centre = FindCompactBone(Pose,Finger[1][0]);
	const auto Little = FindCompactBone(Pose,Finger[3][0]);
	if (!Index.IsValid() || !Centre.IsValid() || !Little.IsValid()) { return; }
	const FVector Along = P(Centre)-P(Hand);
	const FVector Width = P(Little)-P(Index);
	if (Along.Cross(Width).IsNearlyZero()) { return; }
	const FVector Heading = (Up*FMath::Cos(Beat.Wrist)+Across*FMath::Sin(Beat.Wrist)+Front*.17).GetSafeNormal();
	const FQuat Basis = FRotationMatrix::MakeFromXY(Along,Width).ToQuat();
	const FQuat Desired = FRotationMatrix::MakeFromXY(Heading,Across+Front*.083).ToQuat();
	const FQuat Actual = GetBoneCompTransform(Pose,Hand).GetRotation();
	const FQuat Raised = (Desired*Basis.Inverse()*Actual).GetNormalized();
	SetBoneCompRotation(Pose,Hand,FQuat::Slerp(Actual,Raised,Beat.Extension).GetNormalized());

	const FVector Spread = Desired.RotateVector(FVector::RightVector);
	for (int32 I = 0; I < 5; ++I)
	{
		const auto& Names = Finger[I];
		const auto A = FindCompactBone(Pose,Names[0]);
		const auto B = FindCompactBone(Pose,Names[1]);
		const auto C = FindCompactBone(Pose,Names[2]);
		if (!A.IsValid() || !B.IsValid() || !C.IsValid()) { continue; }
		const bool Thumb = I==4;
		const double Splay = Thumb ? -.84 : (I-1.4)*.091;
		const double Bend = Thumb ? .19 : .026+.021*I;
		const auto Reach = [&](FCompactPoseBoneIndex Low,FCompactPoseBoneIndex High,FName Joint,double Curl)
		{
			const FVector Now = (P(High)-P(Low)).GetSafeNormal();
			const FVector Point = (Heading+Spread*Splay+Front*Curl).GetSafeNormal();
			if (Now.IsNearlyZero()) { return; }
			const auto Delta = FQuat::FindBetweenNormals(Now,Point);
			ApplyCompSpaceDeltaRotation(Pose,Joint,FQuat::Slerp(FQuat::Identity,Delta,Beat.Extension));
		};
		Reach(A,B,Names[0],Bend);
		Reach(B,C,Names[1],Bend*2.);
		Pose[C].SetRotation(FQuat::Slerp(Pose[C].GetRotation(), Pose.GetRefPose(C).GetRotation(),Beat.Extension));
	}
}
