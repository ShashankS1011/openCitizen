// One synchronized game of rock, paper, scissors. Work in the mesh
// component frame so this also follows the local horizon on a moon.
void ApplyRoundHand(FCompactPose& Pose,const FSmartObjectPoseParams& Params)
{
	const auto& Action=Params.RoundHand;
	const double Blend=Action.Weight();
	if (Blend<.001) { return; }
	// Mirror both skeleton names and the physical hinge axis. Mirroring
	// only the wrist point curls the left fingertips away from the palm.
	static const FName Upper[]={TEXT("upperarm_r"),TEXT("upperarm_l")};
	static const FName Lower[]={TEXT("lowerarm_r"),TEXT("lowerarm_l")};
	static const FName Wrists[]={TEXT("hand_r"),TEXT("hand_l")};
	static const FName Digits[2][5][3]={
		{
			{TEXT("index_01_r"),TEXT("index_02_r"),TEXT("index_03_r")},
			{TEXT("middle_01_r"),TEXT("middle_02_r"),TEXT("middle_03_r")},
			{TEXT("ring_01_r"),TEXT("ring_02_r"),TEXT("ring_03_r")},
			{TEXT("pinky_01_r"),TEXT("pinky_02_r"),TEXT("pinky_03_r")},
			{TEXT("thumb_01_r"),TEXT("thumb_02_r"),TEXT("thumb_03_r")}
		},
		{
			{TEXT("index_01_l"),TEXT("index_02_l"),TEXT("index_03_l")},
			{TEXT("middle_01_l"),TEXT("middle_02_l"),TEXT("middle_03_l")},
			{TEXT("ring_01_l"),TEXT("ring_02_l"),TEXT("ring_03_l")},
			{TEXT("pinky_01_l"),TEXT("pinky_02_l"),TEXT("pinky_03_l")},
			{TEXT("thumb_01_l"),TEXT("thumb_02_l"),TEXT("thumb_03_l")}
		}
	};
	const int32 Side=Action.Left?1:0;
	const double Handed=Action.Left?-1.:1.;
	const FName Arm=Upper[Side],Elbow=Lower[Side],Wrist=Wrists[Side];
	const auto& Joints=Digits[Side];
	const auto Shoulder=FindCompactBone(Pose,Arm),Mid=FindCompactBone(Pose,Elbow),Hand=FindCompactBone(Pose,Wrist);
	const auto Index=FindCompactBone(Pose,Joints[0][0]),Centre=FindCompactBone(Pose,Joints[1][0]),
		Little=FindCompactBone(Pose,Joints[3][0]);
	if (!Shoulder.IsValid() || !Mid.IsValid() || !Hand.IsValid() || !Index.IsValid() ||
		!Centre.IsValid() || !Little.IsValid()) { return; }
	const auto P=[&Pose](FCompactPoseBoneIndex I){ return GetBoneCompTransform(Pose,I).GetLocation(); };
	const FVector Up(0.,0.,1.);
	const FVector Line=FVector::VectorPlaneProject(Params.ToPartner,Up);
	const double Distance=Line.Size();
	const double Length=(P(Mid)-P(Shoulder)).Size()+(P(Hand)-P(Mid)).Size();
	if (Distance<20. || Length<30. || Length>94.) { return; }
	const FVector Forward=Line/Distance;
	const FVector Out=(Up^Forward)*Handed;
	const double H=Action.Height(),Open=Action.Reveal();
	const bool First=Action.Pilot;
	const double Extend=(First?.704:.541)-H*.112+Open*(First?.071:.104);
	const double Reach=FMath::Clamp(FMath::Min(Extend,(Distance*.47-6.)/Length),.28,.836);
	const double In=Action.Inset();
	// At eye level the pilot sees the back of their glove on one side
	// and the resident's palm on the other. The fingers separate only on
	// the last downbeat. Stop short of the other player's fingertips.
	const double Lift=Action.WristLevel();
	const FVector Aim=P(Shoulder)+(Forward*Reach+Up*Lift-Out*In)*Length;
	SolveTwoBoneLimbIK(Pose,Arm,Elbow,Wrist,Aim,Out*.49-Up-Forward*.23,static_cast<float>(Blend));
	const auto Palm=GetBoneCompTransform(Pose,Hand);
	const FVector Along=P(Centre)-Palm.GetLocation();
	const FVector Width=P(Little)-P(Index);
	if ((Along^Width).IsNearlyZero()) { return; }
	const FQuat Basis=FRotationMatrix::MakeFromXY(Along,Width).ToQuat();
	const bool Fist=Action.Sign==SpaceHandGame::ESign::Rock;
	const double Hinge=Open*(Fist?.17:.74);
	const FVector Point=(Forward*(.736-Hinge*.563)+Up*(.432+Hinge*.637)-Out*(.142+.07*H)).GetSafeNormal();
	const FVector Edge=Out+Up*(.177-.107*Hinge);
	const FQuat Target=FRotationMatrix::MakeFromXY(Point,Edge).ToQuat();
	const FQuat Rotation=(Target*Basis.Inverse()*Palm.GetRotation()).GetNormalized();
	SetBoneCompRotation(Pose,Hand,FQuat::Slerp(Palm.GetRotation(),Rotation,Blend).GetNormalized());

	const FVector Spread=Target.GetAxisY(),Inward=Target.GetAxisZ()*(-Handed);
	const bool Victory=Action.Sign==SpaceHandGame::ESign::Scissors;
	for (int32 I=0;I<5;++I)
	{
		const FName* Joint=Joints[I];
		const auto A=FindCompactBone(Pose,Joint[0]),B=FindCompactBone(Pose,Joint[1]),C=FindCompactBone(Pose,Joint[2]);
		if (!A.IsValid() || !B.IsValid() || !C.IsValid()) { continue; }
		const bool Thumb=I==4;
		const double Show=Fist || (Victory && I>=2) ? 0. : Open;
		const double Splay=Victory ? (I==0?-.291:.204) : .092*(I-1.33);
		const double CurlA=FMath::Lerp(1.13+.048*I,.031+.012*I,Show);
		const double CurlB=FMath::Lerp(2.69+.063*I,.096+.025*I,Show);
		const auto Direction=[&](double Pitch)
		{
			return (Point*FMath::Cos(Pitch)+Inward*FMath::Sin(Pitch)+Spread*(Splay*Show)).GetSafeNormal();
		};
		const auto Turn=[&](FCompactPoseBoneIndex U,FCompactPoseBoneIndex V,FName Bone,const FVector& To)
		{
			const FVector From=(P(V)-P(U)).GetSafeNormal();
			if (From.IsNearlyZero()) { return; }
			const auto Delta=FQuat::FindBetweenNormals(From,To);
			ApplyCompSpaceDeltaRotation(Pose,Bone,FQuat::Slerp(FQuat::Identity,Delta,Blend));
		};
		if (Thumb)
		{
			const FVector Base=FMath::Lerp(Point*.67+Inward*.73-Spread*.15,Point*.54-Spread*.78+Inward*.23,Show);
			const FVector Tip=FMath::Lerp(Point*.19+Inward*.42+Spread*.88,Point*.751-Spread*.551+Inward*.199,Show);
			Turn(A,B,Joint[0],Base.GetSafeNormal());
			Turn(B,C,Joint[1],Tip.GetSafeNormal());
		}
		else
		{
			Turn(A,B,Joint[0],Direction(CurlA));
			Turn(B,C,Joint[1],Direction(CurlB));
		}
		Pose[C].SetRotation(FQuat::Slerp(Pose[C].GetRotation(),Pose.GetRefPose(C).GetRotation(),Blend));
		const double Curl=Thumb?-.19:.963;
		ApplyCompSpaceDeltaRotation(Pose,Joint[2],FQuat(Spread,Handed*Blend*FMath::Lerp(Curl,.055,Show)));
	}
}
