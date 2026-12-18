// Evaluated after the stride and floor passes. This adds a squat only for
// a ground pickup. The ankle transforms are preserved under the hips.
void ApplyCourierGrip(FCompactPose& Pose,const USpaceAnimInstance::FKitAnimation& Kit)
{
	if (!Kit.Active) { return; }
	const auto& Box=Kit.CaseFrame;
	const double Size=FMath::Abs(Box.GetScale3D().Z);
	const FVector Forward=Box.GetRotation().GetForwardVector();
	const FVector Right=Box.GetRotation().GetRightVector();
	const FVector Up=Box.GetRotation().GetUpVector();
	const double Bend=Kit.Bend;
	const auto Bone=[&](const TCHAR* Name) { return FindCompactBone(Pose,FName(Name)); };

	const auto Hip=Bone(TEXT("pelvis"));
	const auto LFoot=Bone(TEXT("foot_l")), RFoot=Bone(TEXT("foot_r"));
	if (Bend>.001 && Hip.IsValid() && LFoot.IsValid() && RFoot.IsValid())
	{
		const FTransform Left=GetBoneCompTransform(Pose,LFoot);
		const FTransform RightBoot=GetBoneCompTransform(Pose,RFoot);
		const FCompactPoseBoneIndex Parent=Pose.GetParentBoneIndex(Hip);
		const FVector Dip=FVector(0.,-9.6,-46.8)*Bend;
		Pose[Hip].AddToTranslation(Parent.IsValid() ? GetBoneCompTransform(Pose,Parent).InverseTransformVector(Dip) : Dip);
		const auto Flex=[&](const TCHAR* Name,double Degrees)
		{
			ApplyCompSpaceDeltaRotation(Pose,FName(Name),FQuat(FVector::ForwardVector,FMath::DegreesToRadians(Degrees*Bend)));
		};
		// Start at the hips. A slight neck counterrotation keeps the gaze
		// on the two rails while the chest tips above the load.
		Flex(TEXT("pelvis"),-19.);
		Flex(TEXT("spine_01"),-12.);
		Flex(TEXT("spine_02"),-10.);
		Flex(TEXT("spine_03"),-6.);
		Flex(TEXT("spine_04"),-3.);
		Flex(TEXT("neck_01"),18.);
		Flex(TEXT("head"),13.);
		SolveTwoBoneLimbIK(Pose,TEXT("thigh_l"),TEXT("calf_l"),TEXT("foot_l"),Left.GetLocation(),
			FVector(.38,1.,.12),1.f);
		SolveTwoBoneLimbIK(Pose,TEXT("thigh_r"),TEXT("calf_r"),TEXT("foot_r"),RightBoot.GetLocation(),
			FVector(-.38,1.,.12),1.f);
		SetBoneCompRotation(Pose,LFoot,Left.GetRotation());
		SetBoneCompRotation(Pose,RFoot,RightBoot.GetRotation());
	}
	if (Kit.Reach<.001f) { return; }
	const auto At=[&](FCompactPoseBoneIndex Joint) { return GetBoneCompTransform(Pose,Joint).GetLocation(); };
	const auto ArmLength=[&](bool bRight)
	{
		const auto A=Bone(bRight ? TEXT("upperarm_r") : TEXT("upperarm_l"));
		const auto B=Bone(bRight ? TEXT("lowerarm_r") : TEXT("lowerarm_l"));
		const auto C=Bone(bRight ? TEXT("hand_r") : TEXT("hand_l"));
		if (!A.IsValid() || !B.IsValid() || !C.IsValid()) { return 0.; }
		return (FVector::Distance(At(A),At(B))+FVector::Distance(At(B),At(C)))*.992;
	};
	const auto ShoulderL=Bone(TEXT("upperarm_l")), ShoulderR=Bone(TEXT("upperarm_r"));
	double High=0.;
	if (Bend<.01 && ShoulderL.IsValid() && ShoulderR.IsValid() && Size>.01)
	{
		const FVector AcrossShoulders=(At(ShoulderL)+At(ShoulderR))*.5;
		const double Lift=(Box.GetLocation()-AcrossShoulders).Dot(Up)/Size;
		High=wyvern::courier::Ease(-20.,5.,Lift);
		if (High>.001)
		{
			double Need=0.;
			for (const bool bRight : {false,true})
			{
				const double Length=ArmLength(bRight);
				if (Length<=0.) { continue; }
				const auto Shoulder=bRight ? ShoulderR : ShoulderL;
				const FVector Palm=Box.TransformPosition(FVector(-3.6,bRight ? 30.8 : -30.8,16.7));
				Need=FMath::Max(Need,(FVector::Distance(Palm,At(Shoulder))-Length)/Size);
			}
			const double Lean=wyvern::courier::HingeRad(Need)*High*Kit.Reach;
			const auto Tip=[&](const TCHAR* Name,double Fraction)
			{
				ApplyCompSpaceDeltaRotation(Pose,FName(Name),FQuat(Right,Lean*Fraction));
			};
			Tip(TEXT("spine_01"),.55);
			Tip(TEXT("spine_02"),.27);
			Tip(TEXT("spine_03"),.18);
			Tip(TEXT("neck_01"),-.53);
			Tip(TEXT("head"),-.29);
		}
	}
	for (const bool bRight : {false,true})
	{
		const double Sign=bRight ? 1. : -1.;
		const FVector Out=Right*Sign;
		const FVector Centre=Box.TransformPosition(FVector(0.,Sign*wyvern::courier::RailY,wyvern::courier::RailZ));
		const TCHAR* Name=bRight ? TEXT("hand_r") : TEXT("hand_l");
		const auto Wrist=Bone(Name);
		const auto Index=Bone(bRight ? TEXT("index_01_r") : TEXT("index_01_l"));
		const auto Middle=Bone(bRight ? TEXT("middle_01_r") : TEXT("middle_01_l"));
		const auto Little=Bone(bRight ? TEXT("pinky_01_r") : TEXT("pinky_01_l"));
		if (!Wrist.IsValid() || !Index.IsValid() || !Middle.IsValid() || !Little.IsValid()) { continue; }
		const double Palm=FVector::Distance(At(Wrist),At(Middle));
		const FVector Along=(Forward*(.156+.34*High)-Out*(.186+.10*High)-Up).GetSafeNormal();
		const FVector Knuckle=Centre+(Out*2.94+Up*.91)*Size;
		const FVector Open=(Out*4.6+Up*3.3)*Size*(1.-Kit.Grip);
		const FVector Goal=Knuckle-Along*Palm+Open;
		if (High>.001)
		{
			const auto Collar=Bone(bRight ? TEXT("clavicle_r") : TEXT("clavicle_l"));
			const auto Shoulder=bRight ? ShoulderR : ShoulderL;
			const double Length=ArmLength(bRight);
			if (Collar.IsValid() && Shoulder.IsValid() && Length>0.)
			{
				const FVector A=At(Collar);
				const FVector B=At(Shoulder);
				const double Need=(FVector::Distance(B,Goal)-Length)/Size;
				const double Reach=wyvern::courier::ShoulderRad(Need)*High*Kit.Reach;
				const FQuat Toward=FQuat::FindBetweenNormals((B-A).GetSafeNormal(),(Goal-A).GetSafeNormal());
				const double Fraction=FMath::Min(1.,Reach/FMath::Max(.001,Toward.GetAngle()));
				const FQuat Delta=FQuat::Slerp(FQuat::Identity,Toward,Fraction);
				SetBoneCompRotation(Pose,Collar,(Delta*GetBoneCompTransform(Pose,Collar).GetRotation()).GetNormalized());
			}
		}
		const FVector Pole=Out*.73-Forward*.34-Up;
		SolveTwoBoneLimbIK(Pose,bRight ? TEXT("upperarm_r") : TEXT("upperarm_l"),
			bRight ? TEXT("lowerarm_r") : TEXT("lowerarm_l"),Name,Goal,Pole,Kit.Reach);
		const FVector CurrentAlong=At(Middle)-At(Wrist);
		const FVector Across=(At(Little)-At(Index))*Sign;
		if (FVector::CrossProduct(CurrentAlong,Across).IsNearlyZero()) { continue; }
		const FQuat Current=FRotationMatrix::MakeFromXY(CurrentAlong,Across).ToQuat();
		const FQuat Want=FRotationMatrix::MakeFromXY(Along,-Forward*Sign).ToQuat();
		const FQuat Before=GetBoneCompTransform(Pose,Wrist).GetRotation();
		const FQuat Grip=(Want*Current.Inverse()*Before).GetNormalized();
		SetBoneCompRotation(Pose,Wrist,FQuat::Slerp(Before,Grip,Kit.Reach).GetNormalized());
		if (Kit.Grip<=.001f) { continue; }

		// Wrap each digit under the actual cylindrical rail. Aim at a
		// sequence of points on a larger concentric circle, keeping each
		// finger's longitudinal offset, bone lengths and axial twist.
		const auto AimJoint=[&](FCompactPoseBoneIndex Joint,FVector Segment,FVector Toward)
		{
			const FVector Direction=(Toward-At(Joint)).GetSafeNormal();
			if (Direction.IsNearlyZero() || !Segment.Normalize()) { return; }
			const FQuat Old=GetBoneCompTransform(Pose,Joint).GetRotation();
			const FQuat New=(FQuat::FindBetweenNormals(Segment,Direction)*Old).GetNormalized();
			SetBoneCompRotation(Pose,Joint,FQuat::Slerp(Old,New,Kit.Grip).GetNormalized());
		};
		const auto Finger=[&](FCompactPoseBoneIndex Base,FCompactPoseBoneIndex Mid,FCompactPoseBoneIndex Tip,bool bThumb)
		{
			if (!Base.IsValid() || !Mid.IsValid() || !Tip.IsValid()) { return; }
			const double Axial=(At(Base)-Centre).Dot(Forward);
			const FVector Root=Centre+Forward*(bThumb ? 4.5*Size : Axial);
			AimJoint(Base,At(Mid)-At(Base),Root+(bThumb ? Out*1.74+Up*4.1 : Out*2.55-Up*1.96)*Size);
			AimJoint(Mid,At(Tip)-At(Mid),Root+(bThumb ? -Out*1.40+Up*3.04 : Out*.08-Up*2.87)*Size);
			const FVector End=Root+(bThumb ? -Out*2.87+Up*.36 : -Out*2.24-Up*1.13)*Size;
			AimJoint(Tip,At(Tip)-At(Mid),End);
		};
		const auto Key=[&](const TCHAR* L,const TCHAR* R) { return Bone(bRight ? R : L); };
		Finger(Index,Key(TEXT("index_02_l"),TEXT("index_02_r")),Key(TEXT("index_03_l"),TEXT("index_03_r")),false);
		Finger(Middle,Key(TEXT("middle_02_l"),TEXT("middle_02_r")),Key(TEXT("middle_03_l"),TEXT("middle_03_r")),false);
		Finger(Key(TEXT("ring_01_l"),TEXT("ring_01_r")),Key(TEXT("ring_02_l"),TEXT("ring_02_r")),
			Key(TEXT("ring_03_l"),TEXT("ring_03_r")),false);
		Finger(Little,Key(TEXT("pinky_02_l"),TEXT("pinky_02_r")),Key(TEXT("pinky_03_l"),TEXT("pinky_03_r")),false);
		Finger(Key(TEXT("thumb_01_l"),TEXT("thumb_01_r")),Key(TEXT("thumb_02_l"),TEXT("thumb_02_r")),
			Key(TEXT("thumb_03_l"),TEXT("thumb_03_r")),true);
	}
}
