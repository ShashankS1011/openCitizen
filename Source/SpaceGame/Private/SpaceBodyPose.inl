// The last word on a body (SpaceBodyRig.h): read once every other solve has had its say, given back as the finished pose.

struct FBodyLast
{
	SpaceBody::FPose Before, After;
	FString NewWas; // (for the tape)
	uint32 Who = 0, Self = 0; // (Self: the same whenever they are met again; 0 for the player, who stands as the clips have it)
	FString Garment;

	static SpaceBody::FX Of(const FTransform& X) { const FQuat Q = X.GetRotation(); const FVector P = X.GetTranslation(); return {{Q.X, Q.Y, Q.Z, Q.W}, {P.X, P.Y, P.Z}}; }

	/** False when this skeleton is not one of the detailed ones. */
	static bool Read(const FCompactPose& Pose, SpaceBody::FPose& Out)
	{
		for (int32 I = 0; I < SpaceBody::Count; ++I)
		{
			const FCompactPoseBoneIndex Bone = Joint(Pose, I);
			if (Bone.IsValid()) { Out.B[I] = Of(GetBoneCompTransform(Pose, Bone)); }
			else if (I <= SpaceBody::Head || (I-SpaceBody::SideL)%SpaceBody::PerSide <= SpaceBody::Hand) { return false; }
			else { Out.B[I] = Out.B[SpaceBody::Above(I)]; }
		}
		return true;
	}

	static FCompactPoseBoneIndex Joint(const FCompactPose& Pose, const int32 I)
	{
		static const TArray<FName> Names = [] { TArray<FName> All; for (int32 B = 0; B < SpaceBody::Count; ++B) { All.Add(FName(SpaceBody::BoneName(B))); } return All; }();
		return FindCompactBone(Pose, Names[I]);
	}

	/** What the proxy knows about this frame besides the parameters it hands to every solve. */
	struct FNow
	{
		float Dt = 0.f, Aim = 0.f, Support = 0.f, Kneel = 0.f, Seated = 0.f, Ahead = 0.f, Fidget = 0.f; // Fidget: how much a captured one has the body
		float Floor[2] = {0.f, 0.f}; // down on a knee: how much each hand is at the work on the ground
		bool bDead = false, bAir = false, bOther = false, bGivesUp = false;
		bool bCarriesOn = false, bCut = false; // motions are joined here; another one began in this frame
		const UAnimSequence* Clip = nullptr;
		const UAnimSequence* Upper = nullptr;
		FName Garment;
	};

	SpaceBody::FInput InputOf(const FSmartObjectPoseParams& Params, const FDailyIn& Daily, const FNow& Now) const
	{
		SpaceBody::FInput In;
		In.Dt = Now.Dt; In.Speed = Params.GroundSpeedCm;
		if (Daily.bOn) { SpaceBody::HandsOfAct(In, Daily.Shown, Daily.Weight); In.Act = Daily.Weight; }
		In.bWalking = Daily.bWalking || Params.GroundSpeedCm > 18.f;
		In.Armed = Params.bWeaponInHandR ? 1.f : 0.f; In.Aim = Now.Aim; In.Cover = Params.Cover.Weight; In.Reload = static_cast<float>(Params.ReloadAt);
		In.Seated = Now.Seated; In.Kneel = Now.Kneel; In.Effort = Params.GroundSpeedCm > 300.f ? 1.f : 0.f;
		In.bAir = Now.bAir; In.bDead = Now.bDead; In.bOther = Now.bOther; In.bOwnEyes = Params.bOwnEyes;
		if (Params.bWeaponInHandR)
		{
			In.Link = FMath::Max(In.Link, Now.Support);
			In.Hold[1] = FMath::Max(In.Hold[1], Now.Aim);
			const FQuat Q = Params.WeaponInHandR.GetRotation(); const FVector P = Params.WeaponInHandR.GetTranslation();
			const float G[7] = {float(Q.X), float(Q.Y), float(Q.Z), float(Q.W), float(P.X), float(P.Y), float(P.Z)};
			FMemory::Memcpy(In.Gun, G, sizeof(G)); In.Butt = float(Params.ButtCm.X);
		}
		if (In.Reload >= 0.f) { In.Hold[0] = In.Hold[1] = 1.f; }
		if (Params.ArmsOnBody > 0.f) { for (float& On : In.OnBody) { On = FMath::Max(On, Params.ArmsOnBody*(1.f-Daily.Weight)); } }
		if (Now.bGivesUp) { In.OnBody[0] = In.OnBody[1] = 1.f; } // (hands clasped behind the head)
		// Everything older that puts a palm somewhere on purpose.
		if (Params.bHasLeftHandLocal) { In.Hold[0] = FMath::Max(In.Hold[0], Params.HandIKAlpha*Params.FacesWork); }
		if (Params.bHasRightHandLocal) { In.Hold[1] = FMath::Max(In.Hold[1], Params.HandIKAlpha*Params.FacesWork); }
		// (The fore-end is such a place too, but there the support weight says whether the hand is still on it: this target stays set after it lets go.)
		if (Params.bHasLeftHandIKTarget && !Params.bWeaponInHandR) { In.Hold[0] = FMath::Max(In.Hold[0], Params.LeftHandIKAlpha); }
		if (Params.Panel.Touch.Weight > .001) { const int32 Side = Params.Panel.Touch.Right ? 1 : 0; In.Hold[Side] = FMath::Max(In.Hold[Side], static_cast<float>(Params.Panel.Touch.Weight)); }
		if (const float Busy = static_cast<float>(Params.Fight.HandWeight); Busy > .001f)
		{
			// (combat) The left hand has let go of the weapon for a wound, a sign, a throw or a collar.
			In.Hold[0] = FMath::Max(In.Hold[0], Busy); In.Link *= 1.f-Busy;
			if (Params.Fight.Hand == SpaceFightBody::EHand::Wound)
			{
				// (A palm on their own body may give a hand's breadth for the arm to stay outside of it.)
				In.OnBody[0] = FMath::Max(In.OnBody[0], Busy);
				static const bool bPriorWound = FParse::Param(FCommandLine::Get(), TEXT("PriorWoundHand"));
				if (!bPriorWound && Params.ReloadAt < 0.) { In.Hold[0] = FMath::Min(In.Hold[0], FMath::Lerp(In.Hold[0], .35f, Busy)); }
			}
		}
		if (Daily.Carry.On())
		{
			// (life) A load in both hands is laid on them after the pose: they stay where they are, only the elbows may turn.
			for (int32 Side = 0; Side < 2; ++Side) { In.Hold[Side] = FMath::Max(In.Hold[Side], Daily.Carry.bHas ? 1.f : static_cast<float>(FMath::Clamp(FMath::Max(Daily.Carry.Take[0], Daily.Carry.Take[1])*2., 0., 1.))); }
			In.Link = 0.f; In.Act = FMath::Max(In.Act, static_cast<float>(Daily.Carry.Weight));
		}
		for (int32 Side = 0; Side < 2; ++Side) { In.Hold[Side] = FMath::Max(In.Hold[Side], Now.Floor[Side]); }
		if (Params.CarryKind != EServiceCarry::None) { In.Hold[1] = FMath::Max(In.Hold[1], .6f); }
		if (Params.bCarryFromChest) { In.Hold[0] = In.Hold[1] = In.Link = 1.f; }
		if (Params.ScannerGrip > .001f || Params.FieldKit.Active || Params.Checkout.Active || Params.Table.Active) { In.Hold[0] = In.Hold[1] = 1.f; }
		else if (Params.Work.On()) { for (float& Each : In.Hold) { Each = FMath::Max(Each, Params.FacesWork); } }
		return In;
	}

	SpaceBody::FHold Hold;
	SpaceBody::FShape Shape;
	FName ShapeName = TEXT("?");

	SpaceBody::FWeight Weight;
	SpaceBody::FFeet Feet;
	SpaceBody::FCarryOn Carry;
	SpaceBody::FRest Rest; SpaceBody::FLegs Legs; SpaceBody::FDescend Stairs; SpaceBody::FLevel Level; SpaceBody::FKept Kept; SpaceBody::FHinge Hinge; SpaceBody::FPace Pace; SpaceBody::FKneeHand Knee; SpaceBody::FNeck Neck; SpaceBody::FRound Round; SpaceBody::FBearing Bearing; SpaceBody::FSwivel Swivel; SpaceBody::FHeft Heft; SpaceBody::FReach Reach; SpaceBody::FManner Manner; SpaceBody::FFootprints Stance; SpaceBody::FSeat Seat; bool bLooked = false;
	FVector Home = FVector::ZeroVector;
	SpaceBody::FWrist Wrist;
	double WristTurned = 0.; float WristLimit = 0.f; // (how far the reload's limit on the left wrist has come in)

	/** Run last: feet that would jump step instead (SpaceBodyFeet.h), weight (SpaceBodyEase.h), then arms that ended up inside the body come out of it (SpaceBodyHold.h). */
	/** (combat) Nothing of what it carried over holds any more: they have been on the ground meanwhile, where this does not run. */
	void Anew() { Weight.bFresh = Feet.bFresh = Rest.bFresh = Legs.bFresh = Stairs.bFresh = Level.bFresh = Hold.bFresh = Hinge.bFresh = Pace.bFresh = Wrist.bFresh = Knee.bFresh = Neck.bFresh = Round.bFresh = Bearing.bFresh = Swivel.bFresh = Heft.bFresh = Reach.bFresh = Manner.bFresh = Stance.bFresh = Seat.bFresh = Carry.bFresh = true; Kept = {}; }

	void Apply(FCompactPose& Pose, const FSmartObjectPoseParams& Params, const FDailyIn& Daily, const FNow& Now)
	{
		static const bool bPriorHold = FParse::Param(FCommandLine::Get(), TEXT("PriorBodyHold")), bPriorWeight = FParse::Param(FCommandLine::Get(), TEXT("PriorBodyWeight")), bPriorFeet = FParse::Param(FCommandLine::Get(), TEXT("PriorBodyFeet")), bPriorRest = FParse::Param(FCommandLine::Get(), TEXT("PriorBodyRest")), bPriorLegs = FParse::Param(FCommandLine::Get(), TEXT("PriorBodyLegs"));
		const bool bTape = SpaceBodyTape::On();
		// (For the tape alone: looks that do not get onto it, and whatever began anew, as limbs leapt there and nothing on the tape said why.)
		const auto Lost = [&](const TCHAR* Why) { if (bTape) { UE_LOG(LogTemp, Display, TEXT("[lost] frame %llu person %u told %.3f: %s"), static_cast<uint64>(GFrameCounter), Who, Now.Dt, Why); } };
		if (bTape && !bLooked) { Lost(TEXT("first look of a new body")); }
		if (bTape && bLooked)
		{
			FString New; const auto Is = [&](const bool bNew, const TCHAR* Name) { if (bNew) { New += Name; New += TEXT(' '); } };
			Is(Pace.bFresh, TEXT("pace")); Is(Hold.bFresh, TEXT("hold")); Is(Weight.bFresh, TEXT("weight")); Is(Rest.bFresh, TEXT("rest")); Is(Feet.bFresh, TEXT("feet")); Is(Legs.bFresh, TEXT("legs")); Is(Level.bFresh, TEXT("level"));
			Is(Round.bFresh, TEXT("round")); Is(Swivel.bFresh, TEXT("swivel")); Is(Heft.bFresh, TEXT("heft")); Is(Reach.bFresh, TEXT("reach")); Is(Now.bCarriesOn && Carry.bFresh, TEXT("carry")); Is(ShapeName != Now.Garment, TEXT("garment"));
			if (New != NewWas && !New.IsEmpty()) { Lost(*(TEXT("anew: ")+New)); }
			NewWas = New;
		}
		if (bTape && bLooked && Now.Dt <= 0.f) { Lost(TEXT("no time went by")); }
		if (bTape && !Read(Pose, Before)) { Lost(TEXT("a joint is missing")); }
		if ((bPriorHold && bPriorWeight && bPriorFeet && bPriorRest && bPriorLegs && !bTape && !Now.bCarriesOn) || !Read(Pose, Before)) { return; }
		// (The first look at somebody comes before any time has gone by and may not be a pose of theirs yet: nothing is carried on from it.)
		static const bool bPriorFirst = FParse::Param(FCommandLine::Get(), TEXT("PriorFirstLook"));
		if (!bPriorFirst && !bLooked && Now.Dt <= 0.f) { return; }
		bLooked = true;
		After = Before;
		SpaceBody::FInput In = InputOf(Params, Daily, Now);
		const FVector Stands = Params.BodyToWorld.GetTranslation();
		if (!bTape && FVector::DistSquared(Stands, Home) > FMath::Square(50000.)) { Home = Stands; Weight.bFresh = Feet.bFresh = Rest.bFresh = Legs.bFresh = Carry.bFresh = Level.bFresh = Hinge.bFresh = Round.bFresh = true; }
		const FVector At = Stands-(bTape ? SpaceBodyTape::Origin(Stands) : Home);
		const FQuat Faces = Params.BodyToWorld.GetRotation();
		In.World[0] = float(At.X); In.World[1] = float(At.Y); In.World[2] = float(At.Z);
		In.WorldTurn[0] = float(Faces.X); In.WorldTurn[1] = float(Faces.Y); In.WorldTurn[2] = float(Faces.Z); In.WorldTurn[3] = float(Faces.W);
		static const bool bPriorPlant = FParse::Param(FCommandLine::Get(), TEXT("PriorFootPlant"));
		if (bPriorPlant) { Carry.bPlants = false; Carry.Whole.Still = 9.; }
		static const bool bPriorSetOff = FParse::Param(FCommandLine::Get(), TEXT("PriorSetOff")); static const bool bSetOff = FParse::Param(FCommandLine::Get(), TEXT("SetOff")); Carry.Plant.bSetsOff = bSetOff && !bPriorSetOff; // (asked for, until the leaps of the fights are understood)
		if (Now.bCarriesOn) { Carry.bTold = Now.bCut; Carry.Solve(After, In); Feet.bTold = bPriorPlant && Carry.bBegan; }
		else { Carry.bFresh = true; Feet.bTold = false; }
		// (Everybody carries themselves in their own way: SpaceBodyBearing.h.)
		static const bool bPriorBearing = FParse::Param(FCommandLine::Get(), TEXT("PriorBearing"));
		if (!bPriorBearing && Self) { Bearing.For(Self); Bearing.Solve(After, In); }
		// (And what hangs from a hand weighs something: SpaceBodyHeft.h.)
		static const bool bPriorHeft = FParse::Param(FCommandLine::Get(), TEXT("PriorHeft"));
		if (!bPriorHeft) { Heft.Solve(After, In); }
		// (Hands held out to something far off bring the body with them: SpaceBodyReach.h.)
		static const bool bPriorReach = FParse::Param(FCommandLine::Get(), TEXT("PriorReach"));
		if (!bPriorReach) { Reach.Solve(After, In); }
		SpaceBody::FPose Joined = After; // (hands that hold something: from here)
		// (A hand on its way to a job holds nothing yet, and on the way down to one knee it goes by the knee: SpaceBodyKnee.h.)
		static const bool bPriorKnee = FParse::Param(FCommandLine::Get(), TEXT("PriorKneeHand"));
		const SpaceBody::FInput Told = In;
		if (!bPriorKnee && Now.bCarriesOn) { SpaceBody::OnTheWay(In, Joined, Before); }
		// (Over a step the hips take the time a knee takes: SpaceBodyLevel.h.)
		static const bool bPriorLevel = FParse::Param(FCommandLine::Get(), TEXT("PriorStepHips"));
		if (!bPriorLevel) { Level.Solve(After, In); }
		static const bool bPriorRound = FParse::Param(FCommandLine::Get(), TEXT("PriorHipsRound"));
		if (!bPriorRound) { Round.Solve(After, In); }
		if (!bPriorFeet) { Feet.Solve(After, In); }
		// (And walks and swings their arms in a way of their own: SpaceBodyManner.h.)
		static const bool bPriorManner = FParse::Param(FCommandLine::Get(), TEXT("PriorBodyManner"));
		if (!bPriorManner) { Manner.For(Self ? Self : Who); Manner.Solve(After, In); }
		// (And stands on feet of their own: SpaceBodyStance.h.)
		static const bool bPriorStance = FParse::Param(FCommandLine::Get(), TEXT("PriorBodyStance"));
		if (!bPriorStance && !bPriorRest) { Stance.Own = Own(Self ? Self : Who); Stance.Load = Rest.Load; Stance.bHeld = Now.Fidget > .02f; Stance.Solve(After, In); }
		// (Nor sits like the next one: SpaceBodySeat.h.)
		static const bool bPriorSeatLegs = FParse::Param(FCommandLine::Get(), TEXT("PriorSeatLegs"));
		if (!bPriorSeatLegs) { Seat.Own = Own(Self ? Self : Who); Seat.Solve(After, In); }
		static const bool bPriorTallStand = FParse::Param(FCommandLine::Get(), TEXT("PriorTallStand"));
		if (!bPriorRest) { Rest.Own = Own(Self ? Self : Who); Rest.bPriorTall = bPriorTallStand; Rest.Yields = Now.Fidget; Rest.Solve(After, In); }
		if (!bPriorWeight) { Weight.Own = Own(Self ? Self : Who); Weight.Ahead = Now.Ahead; Weight.Solve(After, In); }
		if (static const bool bPriorStairs = FParse::Param(FCommandLine::Get(), TEXT("PriorStairReach")); !bPriorStairs)
		{
			const SpaceGround::FProfile* Under = Params.Ground && Params.Ground->Surface.Valid ? &Params.Ground->Surface : nullptr;
			Stairs.Solve(After, In, Under && Under->Stairs(), [Under](double Y) { return Under ? Under->Height(0., Y) : 0.; });
		}
		// (A foot left standing turns on its ball before the leg is wrung: SpaceBodySwivel.h.)
		static const bool bPriorSwivel = FParse::Param(FCommandLine::Get(), TEXT("PriorSwivel"));
		if (!bPriorSwivel) { Swivel.Solve(After, In); }
		if (!bPriorLegs) { Legs.Solve(After, In); }
		{
			// (combat) A weapon at the shoulder goes with the shoulder. With the hips held back as somebody got up, the hands stayed
			// where the whole of the rise would have had them, and the rifle hung in the air above their head.
			static const bool bPriorRides = FParse::Param(FCommandLine::Get(), TEXT("PriorAimRides"));
			const SpaceBody::FV Late = (After.B[SpaceBody::Pelvis].T-Joined.B[SpaceBody::Pelvis].T)*double(FMath::Max(In.Aim, Params.bWeaponInHandR ? In.Cover : 0.f));
			if (!bPriorRides && In.Armed > .5f) { for (int32 S = 0; S < 2; ++S) { SpaceBody::FV& T = Joined.B[SpaceBody::Of(SpaceBody::Hand, S)].T; T = T+Late; } }
		}
		SpaceBody::KeepHands(After, Joined, In, Kept);
		if (!bPriorKnee) { Knee.Solve(After, Before, In); }
		if (!bPriorHold)
		{
			if (ShapeName != Now.Garment) { ShapeName = Now.Garment; Shape = SpaceBody::ShapeOf(TCHAR_TO_ANSI(*Now.Garment.ToString())); Hold.bFresh = true; }
			static const bool bPriorRound = FParse::Param(FCommandLine::Get(), TEXT("PriorComeRound"));
			Hold.bComesRound = !bPriorRound; Hold.bEases = SpaceDaily::bSoftReach;
			static const bool bPriorBears = FParse::Param(FCommandLine::Get(), TEXT("PriorBears"));
			Hold.bBears = !bPriorBears;
			Hold.Solve(After, Shape, In);
		}
		// (Nothing moves by this: only how arms and legs are rolled about themselves.)
		static const bool bPriorHinge = FParse::Param(FCommandLine::Get(), TEXT("PriorHinge"));
		static const bool bPriorWrung = FParse::Param(FCommandLine::Get(), TEXT("PriorWrung")); Hinge.bSameWay = !bPriorWrung;
		if (!bPriorHinge) { Hinge.Solve(After, In); }
		// (Nor a head past the shoulder, whatever all wants it turned: SpaceBodyNeck.h.)
		static const bool bPriorNeck = FParse::Param(FCommandLine::Get(), TEXT("PriorNeckTurn"));
		if (!bPriorNeck && !In.bOther) { Neck.Solve(After, In); }
		// (Nor the left hand further about its forearm than a wrist goes, while a magazine is changed: SpaceBodyWrist.h. It comes and goes over a moment.)
		static const bool bPriorWristPace = FParse::Param(FCommandLine::Get(), TEXT("PriorWristPace")), bPriorAnyWrist = FParse::Param(FCommandLine::Get(), TEXT("PriorReloadWrist"));
		if (!bPriorWristPace && !bPriorAnyWrist)
		{
			WristLimit = FMath::Clamp(WristLimit+(Params.ReloadAt >= 0. ? 5.f : -5.f)*Now.Dt, 0.f, 1.f);
			const FQuat Straight = Pose.GetRefPose(Joint(Pose, SpaceBody::Of(SpaceBody::Hand, 0))).GetRotation();
			Wrist.Solve(After, 0, {Straight.X, Straight.Y, Straight.Z, Straight.W}, SpaceBody::Ease(WristLimit));
		}
		// (And no joint faster than a joint: SpaceBodyPace.h. Through their own eyes the weapon has to be where it is pointed.)
		static const bool bPriorPace = FParse::Param(FCommandLine::Get(), TEXT("PriorPace"));
		if (!bPriorPace && !In.bOwnEyes) { Pace.Solve(After, In); } else { Pace.bFresh = true; }
		In = Told; // (the tape has it as it came)
		// Parents first; the fingers go with the hands.
		bool bChanged = false;
		if (const SpaceBody::FV Hips = After.B[0].T-Before.B[0].T; Hips.Size() > 1.e-4)
		{
			const FCompactPoseBoneIndex Bone = Joint(Pose, 0), Above = Pose.GetParentBoneIndex(Bone);
			const FVector Move(Hips.X, Hips.Y, Hips.Z);
			Pose[Bone].AddToTranslation(Above.IsValid() ? GetBoneCompTransform(Pose, Above).InverseTransformVector(Move) : Move);
			bChanged = true;
		}
		const bool bFingers = Now.bCarriesOn && Carry.Whole.Blends();
		for (int32 I = SpaceBody::Pelvis; I < SpaceBody::Count; ++I)
		{
			if (const int32 B = I >= SpaceBody::SideL ? (I-SpaceBody::SideL)%SpaceBody::PerSide : 0; B > SpaceBody::Hand && B < SpaceBody::Thigh && (!bFingers || !Joint(Pose, I).IsValid())) { continue; }
			const SpaceBody::FQ& Q = After.B[I].R; const SpaceBody::FQ& Was = Before.B[I].R;
			if (!bChanged && FMath::Abs(Q.X*Was.X+Q.Y*Was.Y+Q.Z*Was.Z+Q.W*Was.W) > 1.-1.e-10) { continue; }
			SetBoneCompRotation(Pose, Joint(Pose, I), FQuat(Q.X, Q.Y, Q.Z, Q.W));
			bChanged = true;
		}
		// (That limit comes and goes over a moment: from one frame to the next the hand was wrung round by a third of a turn as the magazine change began.)
		static const bool bPriorWristEase = FParse::Param(FCommandLine::Get(), TEXT("PriorWristEase"));
		const float WristWas = WristLimit;
		if (bPriorWristPace) { WristLimit = bPriorWristEase ? (Params.ReloadAt >= 0. ? 1.f : 0.f) : FMath::Clamp(WristLimit+(Params.ReloadAt >= 0. ? 5.f : -5.f)*Now.Dt, 0.f, 1.f); }
		if (static const bool bPriorWrist = FParse::Param(FCommandLine::Get(), TEXT("PriorReloadWrist")); bPriorWristPace && !bPriorWrist && WristLimit > 0.f && bChanged)
		{
			// The elbow has come away from the belly by now, and with it the forearm has turned under the hand: no further than a wrist goes.
			static const FName Forearm(TEXT("lowerarm_l")), Free(TEXT("hand_l"));
			if (WristWas == 0.f && !bPriorWristEase) { WristTurned = 0.; EaseWristTurn(Pose, Forearm, Free, 180., &WristTurned, 9.); } // (starts from how it is)
			EaseWristTurn(Pose, Forearm, Free, 94.+86.*(1.-FMath::SmoothStep(0.f, 1.f, WristLimit)), bPriorWristEase ? nullptr : &WristTurned, 14.*Now.Dt);
		}
		if (bChanged) { Pose.NormalizeRotations(); }
		if (bChanged && bTape) { Read(Pose, After); } // (what the skeleton shows now, not what was meant)
		if (bTape && Now.Dt > 0.f)
		{
			const FString Act = Daily.bOn ? FString(ANSI_TO_TCHAR(SpaceDaily::ActOf(Daily.Shown.Act).Words)) : FString(TEXT("-"));
			SpaceBodyTape::Put(Who, Now.Garment.ToString(), FString::Printf(TEXT("%s|%d|%s|%s|%s|%s"), *Act, static_cast<int32>(Params.Overlay), *GetNameSafe(Now.Clip), *GetNameSafe(Now.Upper),
				*Params.HeldPropId.ToString(), Params.Cover.Weight > .01f ? (Params.Cover.bLow ? TEXT("low cover") : TEXT("tall cover")) : TEXT("")), In, Before, After);
		}
	}

	/** -1 to 1, somebody's own for good. */
	static double Own(const uint32 Who) { return ((Who*2654435761u)>>16)/32767.5-1.; }
};
