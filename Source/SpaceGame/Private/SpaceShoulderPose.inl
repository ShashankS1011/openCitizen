bool JacketFollowsBody(const SpaceShoulders::FRig& Rig, const FSmartObjectPoseParams& Params)
{
	return Params.bCarryFromChest || (Rig.Active && !Params.bShipErgonomicActive && !Params.bTraversalActive && !Params.bDivisionCoverActive
		&& !Params.bHasArmedMocapBase && !Params.bHasMeleeMocapBase
		&& Params.EffectiveStance==ESpaceStance::Unarmed && !Params.CombatEval.bCombatOrCarryActive);
}

// An open hand can relax only while both arms are free. Authored social
// gestures and fidgets progressively take control even before the first
// spoken syllable. Objects and seated poses keep their own grip solves.
double FreeSwingWeight(const FSmartObjectPoseParams& P, double Overlay)
{
	if (!SpaceShoulders::NaturalSwing() || P.bInSmartObject || P.bInAir || P.bPassengerMount
		|| P.bHasSeatHipTarget || P.bHasSeatedMocapBase || P.bHasCrouchMocapBase || P.bCarryFromChest
		|| P.bIsSpeaking || P.GreetingSecondsLeft>0.f || P.RoundHand.Active || P.Checkout.Active || P.Table.Active
		|| P.CarryKind!=EServiceCarry::None || !P.HeldPropId.IsNone() || P.LeftHandIKAlpha>.001f || P.HandIKAlpha>.001f
		|| P.bOperateScanner || P.ScannerGrip>.001f || P.Panel.Touch.Weight>.001
		|| (P.Overlay!=ESpaceLocomotionOverlay::RelaxedWalk && P.Overlay!=ESpaceLocomotionOverlay::BriskWalk
			&& P.Overlay!=ESpaceLocomotionOverlay::Jog)) { return 0.; }
	return 1.-SpaceShoulders::Ease(.001,.54,Overlay);
}

void SetRelaxedDigits(FCompactPose& Pose, double Drive, double Weight)
{
	if (Weight<.001) { return; }
	static const FName Digits[][3] = {
		{TEXT("index_01_l"),TEXT("index_02_l"),TEXT("index_03_l")},
		{TEXT("middle_01_l"),TEXT("middle_02_l"),TEXT("middle_03_l")},
		{TEXT("ring_01_l"),TEXT("ring_02_l"),TEXT("ring_03_l")},
		{TEXT("pinky_01_l"),TEXT("pinky_02_l"),TEXT("pinky_03_l")},
		{TEXT("thumb_01_l"),TEXT("thumb_02_l"),TEXT("thumb_03_l")},
		{TEXT("index_01_r"),TEXT("index_02_r"),TEXT("index_03_r")},
		{TEXT("middle_01_r"),TEXT("middle_02_r"),TEXT("middle_03_r")},
		{TEXT("ring_01_r"),TEXT("ring_02_r"),TEXT("ring_03_r")},
		{TEXT("pinky_01_r"),TEXT("pinky_02_r"),TEXT("pinky_03_r")},
		{TEXT("thumb_01_r"),TEXT("thumb_02_r"),TEXT("thumb_03_r")}
	};
	for (int32 Digit=0; Digit<10; ++Digit)
	{
		for (int32 Joint=0; Joint<3; ++Joint)
		{
			const auto Bone=FindCompactBone(Pose,Digits[Digit][Joint]);
			if (!Bone.IsValid()) { break; }
			const FQuat Current=Pose[Bone].GetRotation();
			const FVector Along=Current.GetAxisX();
			const double Flex=-FMath::RadiansToDegrees(FMath::Atan2(Along.Y,Along.X));
			const double Spread=-FMath::RadiansToDegrees(FMath::Asin(Along.Z));
			const auto Goal=SpaceShoulders::FDigit::Relaxed(Digit%5,Joint,Flex,Spread,Drive);
			const double Bend=FMath::DegreesToRadians(FMath::Lerp(Flex,Goal.Flex,Weight));
			const double Fan=FMath::DegreesToRadians(FMath::Lerp(Spread,Goal.Spread,Weight));
			const FVector Aim(FMath::Cos(Bend)*FMath::Cos(Fan),-FMath::Sin(Bend)*FMath::Cos(Fan),-FMath::Sin(Fan));
			// Preserve the filmed twist rather than replacing the whole joint.
			Pose[Bone].SetRotation((FQuat::FindBetweenNormals(Along,Aim)*Current).GetNormalized());
		}
	}
}

// One pass on the common pose source. The outfit, exposed hands, head
// and shadow all inherit the same result. Keep both the previous frame's
// corrections and this frame's fitted pose out of the transition history.
void FitJacket(FCompactPose& Pose, const SpaceShoulders::FRig& Rig, const FSmartObjectPoseParams& Params,
	double GestureWeight=0., double OverlayWeight=0.)
{
	if (!JacketFollowsBody(Rig,Params) || Params.FieldKit.Active) { return; }

	static const FName HipsName(TEXT("pelvis")), ChestName(TEXT("spine_05"));
	static const FName Collars[] = {TEXT("clavicle_l"),TEXT("clavicle_r")};
	static const FName Arms[] = {TEXT("upperarm_l"),TEXT("upperarm_r")};
	static const FName Elbows[] = {TEXT("lowerarm_l"),TEXT("lowerarm_r")};
	static const FName Wrists[] = {TEXT("hand_l"),TEXT("hand_r")};
	const auto Hips = FindCompactBone(Pose,HipsName);
	const auto Chest = FindCompactBone(Pose,ChestName);
	if (!Hips.IsValid() || !Chest.IsValid()) { return; }

	const FTransform Pelvis = GetBoneCompTransform(Pose,Hips);
	const FVector Centre = Pelvis.GetLocation();
	const FTransform Thorax = GetBoneCompTransform(Pose,Chest);
	FTransform Rest = Pose.GetRefPose(Chest);
	for (auto Parent = Pose.GetParentBoneIndex(Chest); Parent.IsValid(); Parent = Pose.GetParentBoneIndex(Parent))
	{
		Rest = Rest*Pose.GetRefPose(Parent);
	}
	const FVector Up = (Thorax.GetLocation()-Centre).GetSafeNormal();
	const FVector Lateral = Thorax.TransformVectorNoScale(Rest.InverseTransformVectorNoScale(FVector::ForwardVector));
	const FVector Left = FVector::VectorPlaneProject(Lateral,Up).GetSafeNormal();
	const FVector Front = Up.Cross(Left);
	if (Front.IsNearlyZero()) { return; }

	// Collect both arms before changing either one. Using a solved left arm
	// as the reference for the right creates a different arc on each side.
	struct FLimb
	{
		FCompactPoseBoneIndex Collar, Arm, Elbow, Wrist;
		FTransform Root, A, B, C;
		SpaceShoulders::FArm Raw, Fitted;
		double Blend = 0.;
	};
	FLimb Limbs[2];
	const bool bSeat = Params.bHasSeatHipTarget || Params.bHasSeatedMocapBase;
	for (int32 I=0; I<2; ++I)
	{
		const auto Collar = FindCompactBone(Pose,Collars[I]);
		const auto Arm = FindCompactBone(Pose,Arms[I]);
		const auto Elbow = FindCompactBone(Pose,Elbows[I]);
		const auto Wrist = FindCompactBone(Pose,Wrists[I]);
		if (!Collar.IsValid() || !Arm.IsValid() || !Elbow.IsValid() || !Wrist.IsValid()
			|| Pose.GetParentBoneIndex(Collar)!=Chest || Pose.GetParentBoneIndex(Arm)!=Collar
			|| Pose.GetParentBoneIndex(Elbow)!=Arm || Pose.GetParentBoneIndex(Wrist)!=Elbow)
		{
			continue;
		}

		const bool bLeft = I==0;
		// A hand-carried object follows the wrist. Only lock a planted
		// hand, the two linked hands of a shared grip, or a served item.
		double Hold = Params.LeftHandIKAlpha;
		if (bLeft ? Params.bHasLeftHandLocal : Params.bHasRightHandLocal)
		{
			Hold = FMath::Max(Hold,static_cast<double>(Params.HandIKAlpha));
		}
		if (Params.RoundHand.Active && Params.RoundHand.Left==bLeft)
		{
			Hold = FMath::Max(Hold,static_cast<double>(Params.RoundHand.Weight()));
		}
		if (bSeat || Params.Checkout.Active || Params.Table.Active || (!bLeft && Params.CarryKind!=EServiceCarry::None))
		{
			Hold=1.;
		}
		// The panel, scanner and field kit solve their own reach after this
		// pass. Give the active chain back progressively for the key press.
		const double Contact = Params.Panel.Touch.Right!=bLeft ? Params.Panel.Touch.Weight : 0.;
		const double Blend = 1.-FMath::Clamp(FMath::Max(Contact,static_cast<double>(Params.ScannerGrip)),0.,1.);
		if (Blend<.001) { continue; }

		const FVector Out = bLeft ? Left : -Left;
		const auto Local = [&](const FTransform& Bone)
		{
			const FVector P = Bone.GetLocation()-Centre;
			return SpaceShoulders::FPoint{P.Dot(Out),P.Dot(Front),P.Dot(Up)};
		};

		const FTransform Root = Pose[Collar]*Thorax;
		const FTransform A = Pose[Arm]*Root;
		const FTransform B = Pose[Elbow]*A;
		const FTransform C = Pose[Wrist]*B;
		const SpaceShoulders::FArm Raw{Local(A),Local(B),Local(C)};
		Hold = FMath::Max(Hold,SpaceShoulders::Accent(Rig.Cut,Raw,GestureWeight));
		// Do not add the same retarget twice. In a skeleton-retargeted
		// clip this difference is zero. Some source clips use the much
		// shorter pilot clavicle translation even on a broad body.
		const FTransform RefArm = Pose.GetRefPose(Arm);
		const FTransform Bind = RefArm*Pose.GetRefPose(Collar)*Rest;
		const double Lost = RefArm.GetTranslation().Size()-Pose[Arm].GetTranslation().Size();
		const double HalfBind=FMath::Abs(Bind.GetLocation().X);
		const double Slack=SpaceShoulders::NaturalSwing() ? SpaceShoulders::Lining(Rig.Cut,HalfBind) : 0.;
		const auto Fitted = SpaceShoulders::Fit(Rig.Cut,Raw,HalfBind,Lost,Params.bCarryFromChest ? 0. : Hold,Slack);
		Limbs[I]={Collar,Arm,Elbow,Wrist,Root,A,B,C,Raw,Fitted,Blend};
	}

	const bool bPair=Limbs[0].Blend>.999 && Limbs[1].Blend>.999;
	const double Free=bPair ? FreeSwingWeight(Params,OverlayWeight) : 0.;
	const double Drive=Free>0. ? SpaceShoulders::Effort(Limbs[0].Fitted,Limbs[1].Fitted) : 0.;
	static const FName Pad(TEXT("prop_datapad"));
	// The service grip only occupies the right hand. A clipboard or a
	// scanner also uses the Reader grip, so check the actual item.
	const bool bReader=Params.CarryKind==EServiceCarry::Reader && Params.HeldPropId==Pad;
	const bool bBench=SpaceShoulders::NaturalSwing() && bSeat && Params.bInSmartObject && !Params.bPassengerMount
		&& (Params.ActiveSlotKind==SpaceNpcSlotIds::SitPlazaBench() || Params.ActiveSlotKind==SpaceNpcSlotIds::SitTransitBench())
		&& (Params.CarryKind==EServiceCarry::None || bReader) && !Params.Checkout.Active && !Params.Table.Active
		&& Params.ScannerGrip<.001f && Params.Panel.Touch.Weight<.001;
	static const FName Legs[]={TEXT("thigh_l"),TEXT("thigh_r")};
	FTransform CaseFrame;
	if (Params.bCarryFromChest && bPair)
	{
		// Work in the chest frame after the look-at and body turn. This
		// keeps the load in front of the ribs through an in-place pivot.
		const double GripZ=.25*(Limbs[0].Raw.Shoulder.Up+Limbs[1].Raw.Shoulder.Up);
		const FVector Base=Centre+Front*(Rig.Cut.Front+Rig.Load.Depth+3.)
			-Left*Rig.Load.Side+Up*(GripZ-Rig.Load.Height);
		CaseFrame=FTransform(FRotationMatrix::MakeFromXY(-Front,Left).ToQuat(),Base);
	}
	for (int32 I=0; I<2; ++I)
	{
		const auto& [Collar,Arm,Elbow,Wrist,Root,A,B,C,Raw,Fitted,Blend]=Limbs[I];
		if (Blend<.001) { continue; }
		const bool bLeft=I==0;
		const FVector Out=bLeft ? Left : -Left;
		const auto Vector = [&](SpaceShoulders::FPoint P) { return Out*P.Out+Front*P.Front+Up*P.Up; };
		const auto Project = [&](const FVector& P) { return SpaceShoulders::FPoint{P.Dot(Out),P.Dot(Front),P.Dot(Up)}; };
		auto Fit=Fitted;
		FQuat Hand=C.GetRotation();
		if (Params.bCarryFromChest && bPair)
		{
			const FTransform Grip=Rig.Load.Wrist[I]*CaseFrame;
			Fit=SpaceShoulders::Carry(Rig.Cut,Fitted,Project(Grip.GetLocation()-Centre));
			Hand=Grip.GetRotation();
		}
		else if (bBench && (Params.HeldPropId.IsNone() || (bLeft && Params.HeldPropId==Pad))
			&& !(bLeft ? Params.bHasLeftHandLocal || Params.bHasLeftHandIKTarget : Params.bHasRightHandLocal))
		{
			// The reader holds the tablet in the right hand. The free
			// hand leaves the lap as the throwing pose takes its weight.
			static const FName Shins[]={TEXT("calf_l"),TEXT("calf_r")};
			const auto Thigh=FindCompactBone(Pose,Legs[I]);
			const auto Shin=FindCompactBone(Pose,Shins[I]);
			if (Thigh.IsValid() && Shin.IsValid())
			{
				const double Action=Params.RoundHand.Active && Params.RoundHand.Left==bLeft ? Params.RoundHand.Weight() : 0.;
				// The count already lifts the arm. Delay the inward sweep
				// until the wrist clears the tablet, including on release.
				const double Lifted=Action*Action;
				const double Release=bReader ? Lifted*Lifted : Action;
				const double LapWeight=(1.-Release)*SpaceShoulders::Ease(.45,.92,Params.BenchFootRest);
				Fit=SpaceShoulders::OnLap(Rig.Cut,Fitted,
					Project(GetBoneCompTransform(Pose,Thigh).GetLocation()-Centre),
					Project(GetBoneCompTransform(Pose,Shin).GetLocation()-Centre),LapWeight,bReader);
			}
		}
		else if (Free>0.)
		{
			SpaceShoulders::FPanel Panel;
			const auto& Seam=bLeft ? Rig.Cut.Left : Rig.Cut.Right;
			if (Seam.X!=0.)
			{
				const auto Thigh=FindCompactBone(Pose,Legs[I]);
				if (Thigh.IsValid() && Pose.GetParentBoneIndex(Thigh)==Hips)
				{
					const FTransform Leg=Pose[Thigh]*Pelvis;
					Panel.Centre=Project(Leg.TransformPosition(FVector(Seam.X,Seam.Y,Seam.Z))-Centre);
					Panel.Axis=Project(Leg.GetRotation().GetAxisX());
				}
			}
			Fit=SpaceShoulders::Swing(Rig.Cut,Fitted,Limbs[1-I].Fitted,Drive,Free,Panel);
		}
		if (SpaceShoulders::NaturalSwing() && !Params.bCarryFromChest)
		{
			const bool bSign=Params.RoundHand.Active && !Params.RoundHand.Pilot && Params.RoundHand.Left==bLeft;
			const double Wave=Params.HeldPropId.IsNone() && !Params.bInSmartObject ? GestureWeight : 0.;
			const double Active=FMath::Max(Wave,bSign ? Params.RoundHand.Weight() : 0.);
			Fit=SpaceShoulders::AroundRibs(Rig.Cut,Fit,SpaceShoulders::Ease(.08,.45,Active));
			if (bSign && Params.HeldPropId.IsNone() && !Params.bInSmartObject)
			{
				const double Count=Params.RoundHand.Weight()*(1.-Params.RoundHand.Reveal());
				Fit=SpaceShoulders::AboveCollar(Rig.Cut,Fit,Count);
			}
		}
		const FVector OldArm = (B.GetLocation()-A.GetLocation()).GetSafeNormal();
		const FVector OldFore = (C.GetLocation()-B.GetLocation()).GetSafeNormal();
		const FVector NewArm = Vector(Fit.Elbow-Fit.Shoulder).GetSafeNormal();
		const FVector NewFore = Vector(Fit.Wrist-Fit.Elbow).GetSafeNormal();
		if (OldArm.IsNearlyZero() || OldFore.IsNearlyZero() || NewArm.IsNearlyZero() || NewFore.IsNearlyZero())
		{
			continue;
		}
		const FVector Delta = Vector(Fit.Shoulder-Raw.Shoulder)*Blend;
		Pose[Collar].AddToTranslation(Thorax.InverseTransformVector(Delta*.34));
		Pose[Arm].AddToTranslation(Root.InverseTransformVector(Delta*.66));
		const FVector AxisA = FMath::Lerp(OldArm,NewArm,Blend).GetSafeNormal(UE_SMALL_NUMBER,OldArm);
		const FVector AxisB = FMath::Lerp(OldFore,NewFore,Blend).GetSafeNormal(UE_SMALL_NUMBER,OldFore);
		const FVector OldPlane = OldArm.Cross(OldFore);
		const FVector NewPlane = AxisA.Cross(AxisB);
		const double Bend = FMath::Min(OldPlane.Size(),NewPlane.Size());
		const auto Aim = [&](const FVector& Line, const FVector& Target, const FQuat& Source, double Limit)
		{
			const FQuat Swing = FQuat::FindBetweenNormals(Line,Target);
			const FVector N = Swing.RotateVector(OldPlane.GetSafeNormal());
			const FVector M = NewPlane.GetSafeNormal();
			const double Roll = SpaceShoulders::Roll(Bend,N.Dot(M),Target.Dot(N.Cross(M)),Limit);
			return (FQuat(Target,Roll)*Swing*Source).GetNormalized();
		};
		const FQuat Upper = Aim(OldArm,AxisA,A.GetRotation(),.495);
		const FQuat Lower = Aim(OldFore,AxisB,B.GetRotation(),.22);
		Pose[Arm].SetRotation((Root.GetRotation().Inverse()*Upper).GetNormalized());
		Pose[Elbow].SetRotation((Upper.Inverse()*Lower).GetNormalized());
		if (Free>0.)
		{
			// Follow the forearm, keeping a small amount of filmed wrist
			// deviation and allowing gravity to lower the relaxed knuckles.
			const FVector Along=Hand.GetAxisX()*(bLeft ? 1. : -1.);
			const FVector AimHand=(AxisB*.83-Out*.035-Up*(.135*(1.-Drive))).GetSafeNormal();
			const double Share=.8*Free*SpaceShoulders::Ease(-.76,-.28,Along.Dot(AimHand));
			const FVector To=FMath::Lerp(Along,AimHand,Share).GetSafeNormal(UE_SMALL_NUMBER,Along);
			Hand=(FQuat::FindBetweenNormals(Along,To)*Hand).GetNormalized();
		}
		Pose[Wrist].SetRotation((Lower.Inverse()*Hand).GetNormalized());
	}
	SetRelaxedDigits(Pose,Drive,Free*Params.FreeHandWeight);
}
