// Evaluated after look-at and foot planting. The keys are stationary in
// the room, so the torso may move independently while the finger is down.
void ApplyCheckoutPose(FCompactPose& Pose, const FSmartObjectPoseParams& Params)
{
	static const FName Digits[2][4][3] = {
		{ { TEXT("index_01_l"), TEXT("index_02_l"), TEXT("index_03_l") },
		  { TEXT("middle_01_l"), TEXT("middle_02_l"), TEXT("middle_03_l") },
		  { TEXT("ring_01_l"), TEXT("ring_02_l"), TEXT("ring_03_l") },
		  { TEXT("pinky_01_l"), TEXT("pinky_02_l"), TEXT("pinky_03_l") } },
		{ { TEXT("index_01_r"), TEXT("index_02_r"), TEXT("index_03_r") },
		  { TEXT("middle_01_r"), TEXT("middle_02_r"), TEXT("middle_03_r") },
		  { TEXT("ring_01_r"), TEXT("ring_02_r"), TEXT("ring_03_r") },
		  { TEXT("pinky_01_r"), TEXT("pinky_02_r"), TEXT("pinky_03_r") } }
	};
	const bool bServing = Params.Table.Active;
	const FVector Across = bServing ? FVector::UpVector.Cross(Params.BarFront).GetSafeNormal()
		: (Params.RightHandLocalCm - Params.LeftHandLocalCm).GetSafeNormal();
	const FVector Front = Across.Cross(FVector::UpVector).GetSafeNormal();
	if (Across.IsNearlyZero() || Front.Y < .42) { return; }
	for (int32 Side = 0; Side < 2; ++Side)
	{
		const bool bRight = Side == 1;
		const double Sign = bRight ? 1. : -1.;
		const SpaceCheckout::FStroke& Action = bRight ? Params.Checkout.Right : Params.Checkout.Left;
		const FVector Key = bRight ? Params.RightHandLocalCm : Params.LeftHandLocalCm;
		const FName ArmName(bRight ? TEXT("upperarm_r") : TEXT("upperarm_l"));
		const FName ElbowName(bRight ? TEXT("lowerarm_r") : TEXT("lowerarm_l"));
		const FName HandName(bRight ? TEXT("hand_r") : TEXT("hand_l"));
		const auto Hand = FindCompactBone(Pose, HandName);
		const auto Shoulder = FindCompactBone(Pose, ArmName);
		const auto Index = FindCompactBone(Pose, Digits[Side][0][0]);
		const auto Middle = FindCompactBone(Pose, Digits[Side][1][0]);
		const auto Little = FindCompactBone(Pose, Digits[Side][3][0]);
		const auto PIP = FindCompactBone(Pose, Digits[Side][0][1]);
		const auto DIP = FindCompactBone(Pose, Digits[Side][0][2]);
		if (!Hand.IsValid() || !Shoulder.IsValid() || !Middle.IsValid() || !Little.IsValid() ||
			!Index.IsValid() || !PIP.IsValid() || !DIP.IsValid()) { continue; }
		const auto Position = [&Pose](FCompactPoseBoneIndex Bone) { return GetBoneCompTransform(Pose, Bone).GetLocation(); };
		if (FVector::DistSquared(Position(Shoulder), Key) > 89.*89.) { continue; }

		const auto Wrist = GetBoneCompTransform(Pose, Hand);
		const FVector AlongPalm = Position(Middle) - Wrist.GetLocation();
		const FVector Width = (Position(Little) - Position(Index)) * Sign;
		if (AlongPalm.Cross(Width).IsNearlyZero()) { continue; }
		const double Down=bServing ? 0. : Action.Settle;
		const double Lift=bServing ? 0. : Action.Gesture;
		const double Sweep = bServing ? (bRight ? .117 : .064 + Params.Table.Turn) :
			FMath::Lerp(.18,(bRight ? .066 : .163)+Lift*.27,Down);
		const FVector Heading = (Front - Across * (Sweep * Sign)).GetSafeNormal();
		const double Slope = bServing ? (bRight ? .325 : .092) :
			FMath::Lerp(.27+.078*Action.Press,.152-Lift*.281,Down);
		const FQuat Current = FRotationMatrix::MakeFromXY(AlongPalm, Width).ToQuat();
		const FQuat Desired = FRotationMatrix::MakeFromXY(Heading - FVector::UpVector * Slope,
			Across + FVector::UpVector * ((bServing ? .047 : FMath::Lerp(.14,.027+Lift*.45,Down)) * Sign)).ToQuat();
		const float Weight = Params.HandIKAlpha;
		const FQuat CurlBase = (Desired * Current.Inverse() * Wrist.GetRotation()).GetNormalized();
		const FQuat Fitted = FQuat::Slerp(Wrist.GetRotation(), CurlBase, Weight).GetNormalized();
		SetBoneCompRotation(Pose, Hand, Fitted);

		// Build the pose from the bone directions on this particular cast
		// member. The three curled fingers stay behind the pad of the index.
		for (int32 Digit = 0; Digit < 4; ++Digit)
		{
			const auto& Names = Digits[Side][Digit];
			const auto A = FindCompactBone(Pose, Names[0]);
			const auto B = FindCompactBone(Pose, Names[1]);
			const auto C = FindCompactBone(Pose, Names[2]);
			if (!A.IsValid() || !B.IsValid() || !C.IsValid()) { continue; }
			const auto Flex = [&](FCompactPoseBoneIndex Start, FCompactPoseBoneIndex End, FName Name, double Down)
			{
				const FVector Along = (Position(End) - Position(Start)).GetSafeNormal();
				const FVector Set = (Heading * FMath::Cos(Down) - FVector::UpVector * FMath::Sin(Down)
					+ Across * ((Digit - 1) * Sign * .052)).GetSafeNormal();
				if (!Along.IsNearlyZero())
				{
					ApplyCompSpaceDeltaRotation(Pose, Name, FQuat::Slerp(FQuat::Identity,
						FQuat::FindBetweenNormals(Along, Set), Weight));
				}
			};
			const bool bIndex = Digit == 0;
			if (bServing)
			{
				// The left palm bears on folded linen. The two leading
				// fingers on the right press the sleeve of the vessel.
				const double Curl = Digit < 2 ? 0. : (Digit-1)*.17;
				Flex(A, B, Names[0], bRight ? .37 + Curl : .092 + .022*Digit);
				Flex(B, C, Names[1], bRight ? .68 + Curl : .047 + .015*Digit);
			}
			else
			{
				Flex(A, B, Names[0], FMath::Lerp(bIndex ? .70+.15*Action.Press : .30+.055*Digit,
					.156+.014*Digit+Lift*(.031+.065*Digit),Down));
				Flex(B, C, Names[1], FMath::Lerp(bIndex ? .96+.19*Action.Press : 1.06+.17*Digit,
					.105+.023*Digit+Lift*(.068+.138*Digit),Down));
			}
			Pose[C].SetRotation(FQuat::Slerp(Pose[C].GetRotation(), Pose.GetRefPose(C).GetRotation(), Weight));
			const FQuat Bend(Across, (bServing ? (bRight ? .17 : .029) : FMath::Lerp(bIndex ? .12 : .48,.055+.18*Lift,Down)) * Weight);
			ApplyCompSpaceDeltaRotation(Pose, Names[2], Bend);
		}

		const FVector Tip = Position(DIP) + (Position(DIP) - Position(PIP)).GetSafeNormal() * 2.15;
		const auto Point=SpaceCheckout::Target(Action);
		const FVector Contact = bServing ? Key + (bRight ? FVector::ZeroVector
			: Front*4.73 + FVector::UpVector*.89)
			: Key + FVector::UpVector*Point.AboveKey + Across*(Sign*Point.Side) + Front*Point.Depth;
		const FVector Target = Contact - (Tip - Position(Hand));
		const FVector Pole = Across * (.77 * Sign) - Front * .52 - FVector::UpVector * .81;
		SolveTwoBoneLimbIK(Pose, ArmName, ElbowName, HandName, Target, Pole, Weight);
		SetBoneCompRotation(Pose, Hand, Fitted);
	}
}

