// Included inside the animation implementation after its component-space IK helpers.
// Resolve mesh sockets on the game thread. Pose evaluation touches only immutable data.
void CacheServiceGrip(FSmartObjectPoseParams& Params, const USkeletalMeshComponent* Body)
{
	const FName Id = Params.HeldPropId;
	if (Id.IsNone() || Params.bShipErgonomicActive || Params.bTraversalActive) { return; }
	static const FName Coffee(TEXT("prop_coffee_cup")), Tea(TEXT("prop_tea_cup")), Spice(TEXT("prop_spice_tea_cup"));
	static const FName Tin(TEXT("prop_tin_mug")), Glass(TEXT("prop_cocktail_glass"));
	static const FName Pad(TEXT("prop_datapad")), Board(TEXT("prop_clipboard")), Scanner(TEXT("prop_scanner"));
	static const FName Bowl(TEXT("prop_noodle_bowl")), Towel(TEXT("prop_serving_cloth"));
	if (Id == Coffee || Id == Tea || Id == Spice || Id == Tin || Id == Glass)
	{
		Params.CarryKind = EServiceCarry::Cup;
		// Sample the actual cast member's lip centre in skull space before
		// animation work leaves the game thread. The current head pose can
		// then move without a frame of lag from using a world-space target.
		const auto* Face = SpaceMetaHuman::FindFaceComponent(Body->GetOwner());
		static const FName Top(TEXT("FACIAL_C_LipUpper")), Bottom(TEXT("FACIAL_C_LipLower")), Cranium(TEXT("head"));
		if (Face && Face->DoesSocketExist(Top) && Face->DoesSocketExist(Bottom) && Face->DoesSocketExist(Cranium))
		{
			const FTransform Base = Face->GetSocketTransform(Cranium, RTS_Component);
			const FVector Lip = (Face->GetSocketTransform(Top, RTS_Component).GetLocation() +
				Face->GetSocketTransform(Bottom, RTS_Component).GetLocation()) * .5;
			const FVector Offset = Base.InverseTransformPositionNoScale(Lip);
			if (!Offset.ContainsNaN() && Offset.SizeSquared() > 36. && Offset.SizeSquared() < 324.)
			{
				Params.LipInHead = Offset;
			}
		}
		// Contact at the near edge, not the centre of the glass.
		Params.RimCm = Id == Glass ? FVector(0.,-3.91,18.7)
			: Id == Tin ? FVector(0.,-4.39,12.1)
			: Id == Tea ? FVector(0.,-4.11,10.8)
			: Id == Spice ? FVector(0.,-3.91,11.8) : FVector(0.,-3.23,13.05);
	}
	else if (Id == Pad || Id == Board || Id == Scanner)
	{
		Params.CarryKind = EServiceCarry::Reader;
	}
	else if (Id == Bowl || Id == Towel)
	{
		Params.CarryKind = EServiceCarry::Tray;
	}
	else { return; }

	FSpaceHeldPropMountSpec Mount;
	if (!SpaceMetaHuman::FindHeldPropMountSpec(Id, Mount))
	{
		Params.CarryKind = EServiceCarry::None;
		return;
	}
	FName Socket;
	FTransform InHand = SpaceMetaHuman::ResolveHeldPropAttachment(Body, Mount, Socket);
	if (Socket != FName(TEXT("hand_r")))
	{
		InHand = InHand * Body->GetSocketTransform(Socket, RTS_ParentBoneSpace);
	}
	InHand.SetScale3D(FVector::OneVector);
	Params.ItemInWrist = InHand;
	Params.GripInWrist = (InHand.GetRotation() * Mount.RelativeRotationDeg.Quaternion().Inverse()).GetNormalized();
}

void ApplyServiceGrip(FCompactPose& Pose, const FSmartObjectPoseParams& Params)
{
	if (Params.CarryKind == EServiceCarry::None) { return; }
	static const FName HeadName(TEXT("head")), WristName(TEXT("hand_r")), ArmName(TEXT("upperarm_r"));
	static const FName ElbowName(TEXT("lowerarm_r")), ChestName(TEXT("spine_05"));
	const FCompactPoseBoneIndex Skull = FindCompactBone(Pose, HeadName);
	const FCompactPoseBoneIndex Hand = FindCompactBone(Pose, WristName);
	const FCompactPoseBoneIndex Chest = FindCompactBone(Pose, ChestName);
	if (!Skull.IsValid() || !Hand.IsValid() || !Chest.IsValid()) { return; }

	// Chest height varies by more than half a metre between a seat and a
	// stride. Preserve the pelvis solve, including bar stools and deep chairs.
	if (Params.ReceiveAlpha > .001f && !Params.bHasSeatHipTarget)
	{
		// Incline from the waist before extending the arm. The sole solve
		// stays independent and the elbow retains flexion over the stone.
		const FVector ToCup = Params.PickupLocal - GetBoneCompTransform(Pose,Chest).GetLocation();
		const FVector Bend = FVector::UpVector.Cross(ToCup).GetSafeNormal();
		if (!Bend.IsZero())
		{
			const double Radians = Params.ReceiveAlpha * FMath::Clamp((ToCup.Size2D()-21.)*.008,.06,.274);
			ApplyCompSpaceDeltaRotation(Pose,TEXT("spine_01"),FQuat(Bend,Radians*.55));
			ApplyCompSpaceDeltaRotation(Pose,TEXT("spine_03"),FQuat(Bend,Radians*.45));
		}
	}
	const FVector Sternum = GetBoneCompTransform(Pose, Chest).GetLocation();
	const bool bSeated = Params.bHasSeatHipTarget || Params.Overlay == ESpaceLocomotionOverlay::SeatedBarDrink;
	const double Breath = FMath::Sin(Params.IdlePhaseSec * 2.23) * .62;
	const double Step = FMath::Sin(Params.StridePhase * UE_TWO_PI)
		* FMath::Clamp(Params.GroundSpeedCm / 160., 0., 1.);
	FVector Wrist;
	FQuat Grip = FQuat::Identity;
	if (Params.CarryKind == EServiceCarry::Cup)
	{
		const SpaceRefreshment::FPose& Motion = Params.CupMotion;
		const double Lift = Motion.Lift;
		const double Tilt = Motion.Tilt;
		if (Lift > 0.)
		{
			const FQuat Nod(FVector::ForwardVector, FMath::DegreesToRadians(-4.8 * Lift + 9.6 * Tilt - 3.5 * Motion.Swallow));
			ApplyCompSpaceDeltaRotation(Pose, HeadName, Nod);
		}
		const FBoneContainer& Bones = Pose.GetBoneContainer();
		const int32 HeadIndex = Bones.MakeMeshPoseIndex(Skull).GetInt();
		const FTransform Rest = FAnimationRuntime::GetComponentSpaceTransformRefPose(Bones.GetReferenceSkeleton(), HeadIndex);
		const FTransform Head = GetBoneCompTransform(Pose, Skull);
		const FQuat Face = (Head.GetRotation() * Rest.GetRotation().Inverse()).GetNormalized();
		const FVector Mouth = Params.LipInHead.IsZero()
			? Head.GetLocation() + Face.RotateVector(FVector(0., 10.3, -1.0))
			: Head.TransformPositionNoScale(Params.LipInHead) + Face.RotateVector(FVector(0., .36, -.12));
		const double Turn = FMath::Clamp(FMath::Atan2(-Face.GetAxisY().X, Face.GetAxisY().Y), -.50, .50);
		Grip = FQuat(FVector::UpVector, FMath::Lerp(.28, Turn, Lift)) *
			FQuat(FVector::ForwardVector, FMath::DegreesToRadians(1.4 * Step + 29. * Tilt));
		const FVector Rim = Params.ItemInWrist.TransformPositionNoScale(Params.RimCm);
		const FVector Parked = Sternum + FVector(-17.5 + .97 * Step, bSeated ? 35.5 : 30.6, (bSeated ? -13.0 : -17.5) + Breath);
		const FVector Target = FMath::Lerp(Parked, Mouth, Lift) + FVector(0., 15.8, 7.4) * FMath::Sin(UE_DOUBLE_PI * Lift);
		Wrist = Target - (Grip * Params.GripInWrist.Inverse()).RotateVector(Rim);
		if (Params.ReceiveAlpha > .001f)
		{
			// During pickup use the actual base of the ordered vessel.
			// Lift before withdrawing, keeping its rim above the top.
			const double Alpha = Params.ReceiveAlpha;
			const FQuat TakeGrip = (Grip * Params.GripInWrist.Inverse()).GetNormalized();
			const FVector TakeAt = Params.PickupLocal - TakeGrip.RotateVector(Params.ItemInWrist.GetLocation());
			Wrist = FMath::Lerp(Wrist, TakeAt, Alpha) + FVector::UpVector*(10.4*FMath::Sin(UE_DOUBLE_PI*Alpha));
		}
	}
	else
	{
		const bool bReader = Params.CarryKind == EServiceCarry::Reader;
		Grip = FQuat(FVector::UpVector, .16) * FQuat(FVector::ForwardVector, bReader ? .52 : .018);
		Wrist = Sternum + FVector(-11.8, bReader ? 27. : 30., (bReader ? -17.5 : -23.5) + Breath);
		if (Params.bHasRightHandLocal && Params.HandIKAlpha > .05f)
		{
			Wrist = FMath::Lerp(Wrist, Params.RightHandLocalCm, .55 * Params.HandIKAlpha);
		}
	}

	const FVector Pole(-.96, -.26, -1.07);
	SolveTwoBoneLimbIK(Pose, ArmName, ElbowName, WristName, Wrist, Pole, 1.f);
	SetBoneCompRotation(Pose, Hand, (Grip * Params.GripInWrist.Inverse()).GetNormalized());
}
