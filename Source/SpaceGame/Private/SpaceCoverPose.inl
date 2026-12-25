// Behind something solid (SpaceCoverBody.h): leaning against it, down behind it, and out or up to shoot. The clip underneath is
// an ordinary one of somebody standing on target. The trunk, the line of the weapon and the legs are taken over from it, and the
// whole body is then moved until it touches the wall, or until the barrel is past the edge: measured, not estimated.

using FCover = SpaceCoverBody::FPose;

/** The place and the lines of it as the body sees them. */
FCover CoverInBody(const FCover& World, const FTransform& Frame)
{
	FCover Out = World;
	const auto At = [&](FVector& V) { V = Frame.InverseTransformPosition(V); };
	const auto Way = [&](FVector& V) { V = Frame.InverseTransformVectorNoScale(V); };
	At(Out.WallCm); At(Out.EdgeCm);
	Way(Out.Normal); Way(Out.Along); Way(Out.Up); Way(Out.Aim); Way(Out.Gaze);
	for (auto& Foot : Out.Feet) { At(Foot.AtCm); Way(Foot.Toe); }
	static const bool bPriorReach = FParse::Param(FCommandLine::Get(), TEXT("PriorBlindReach"));
	if (Out.bLow && Out.Blind > .001 && !bPriorReach)
	{
		// Over the top without looking, a barrel goes no further aside than two arms can take it. (The last solve folded them back into the wall for it.)
		const double Aside = FMath::Atan2(Out.Aim.X, Out.Aim.Y), Kept = FMath::Clamp(Aside, -.5, .6);
		Out.Aim = FQuat(FVector::UpVector, (Aside-Kept)*FMath::SmoothStep(0., .5, Out.Blind)).RotateVector(Out.Aim);
	}
	return Out;
}

/** The body goes to the edge first with the weapon held in, and only then does the barrel come down; going back in, the other way about. */
double CoverMoved(const FCover& C) { return FMath::SmoothStep(0., .62, C.Out); }
double CoverRaised(const FCover& C) { return FMath::Max(FMath::SmoothStep(C.bOver ? .44 : .70, C.bOver ? .94 : 1., FMath::Clamp(C.Out, 0., 1.)), FMath::SmoothStep(C.bLow ? .5 : .66, 1., C.Blind)); }

FVector PistolRests(const bool bLow) { const auto Way = SpaceFightHold::PistolWay(bLow); return FVector(Way.X, Way.Y, Way.Z); }

/** Which way the weapon points: up by the shoulder behind a tall wall, across the chest behind a low one, and where it is meant to once out. */
FVector CoverAim(const FCover& C, const bool bLong)
{
	// (The body faces +Y with its right hand at -X.)
	static const bool bPriorPistol = FParse::Param(FCommandLine::Get(), TEXT("PriorCoverPistol"));
	// (And up beside the head, not in front of it: seen from ahead there was a rifle and no face.)
	static const bool bPriorBeside = FParse::Param(FCommandLine::Get(), TEXT("PriorPinnedLow"));
	// (A pistol lies level across the chest behind something low: upright it would stand right before their face.)
	FVector Ready = C.bLow
		? ((bLong ? FVector(.80, .16, .50) : bPriorPistol ? FVector(.86, .22, -.16) : PistolRests(true))+C.Normal*(bLong || bPriorPistol ? .16 : 0.)).GetSafeNormal()
		// Held in close, the stock down by the ribs: well forward of upright, with the muzzle past the ear and not before the face.
		: ((bLong || bPriorPistol ? FVector(bPriorBeside ? -.05 : -.24, .46, .86) : PistolRests(false))+C.Normal*.10).GetSafeNormal();
	// (Everybody waited with the rifle on end before their face, every time.)
	if (!C.bLow && bLong && C.Down > .001) { Ready = FQuat::Slerp(FQuat::Identity, FQuat::FindBetweenNormals(Ready, FVector(.34, .60, -.72).GetSafeNormal()), C.Down).RotateVector(Ready).GetSafeNormal(); }
	if (C.bLow && C.bWall && bLong && SpaceCoverBody::LowAside())
	{
		// They kneel along the wall with a shoulder to it, and the rifle lies along it too, a little down: across them and then turned off the wall it stood on end before their face.
		const FVector Goes = C.Along*(C.Along.Y < 0. ? -1. : 1.);
		Ready = (Goes-FVector::UpVector*.16+C.Normal*.12).GetSafeNormal();
		// (From over the wall straight to along it the barrel went through it, a third of a metre deep, each time they ducked back. Up first, and down along it once they are low.)
		static const bool bPriorUpBy = FParse::Param(FCommandLine::Get(), TEXT("PriorUpByWall"));
		if (const double Lifts = FMath::Max(FMath::SmoothStep(.06, .40, C.Out), FMath::SmoothStep(.1, .5, C.Blind)); !bPriorUpBy && Lifts > 0.)
		{
			// (No steeper than it takes to clear the top: on end it stood right before their face, both hands and all, at every second look out.)
			static const bool bPriorSteep = FParse::Param(FCommandLine::Get(), TEXT("PriorLessSteep"));
			const FVector High = (bPriorSteep ? Goes*.45+FVector::UpVector*.86+C.Normal*.22 : Goes*.76+FVector::UpVector*.60+C.Normal*.26).GetSafeNormal();
			Ready = FQuat::Slerp(FQuat::Identity, FQuat::FindBetweenNormals(Ready, High), Lifts).RotateVector(Ready).GetSafeNormal();
		}
	}
	// However they are turned, never at the wall: along it, and a little away.
	if (C.bWall && (bLong || bPriorPistol || !C.bLow)) { Ready = (Ready+C.Normal*FMath::Max(0., .14-(Ready | C.Normal))).GetSafeNormal(); }
	const double Shown = CoverRaised(C);
	return FQuat::Slerp(FQuat::Identity, FQuat::FindBetweenNormals(Ready, C.Aim), Shown).RotateVector(Ready);
}

void CoverLean(FCompactPose& Pose, const FVector& Toward, const double Radians)
{
	static const FName Back[] = {FName(TEXT("spine_01")), FName(TEXT("spine_02")), FName(TEXT("spine_03")), FName(TEXT("spine_04"))};
	static const double Shares[] = {.26, .30, .26, .18};
	const FVector Axis = (FVector::UpVector^Toward.GetSafeNormal2D()).GetSafeNormal();
	if (Axis.IsNearlyZero() || FMath::Abs(Radians) < 1.e-4) { return; }
	for (int32 I = 0; I < 4; ++I) { ApplyCompSpaceDeltaRotation(Pose, Back[I], FQuat(Axis, Radians*Shares[I])); }
}

/** How far below the shoulder's line the weapon waits. */
double CoverLower(const FCover& C, const bool bLong) { return C.bLow ? (bLong ? 13. : 27.) : bLong ? FMath::Lerp(33., 15., C.Down) : 21.; }

/** Where the clip has the feet, noted before a fight lowers the hips. They hang from the hips: mixed in from where those had taken them, both
 * boots were 10 to 20 cm in the ground for as long as somebody went down on a knee or got up from it. */
struct FClipFeet
{
	FTransform Foot[2], Ball[2];
	bool bHas = false;

	void Note(FCompactPose& Pose)
	{
		static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorClipFeet"));
		static const FName Names[2][2] = {{FName(TEXT("foot_l")), FName(TEXT("ball_l"))}, {FName(TEXT("foot_r")), FName(TEXT("ball_r"))}};
		bHas = false;
		if (bPrior) { return; }
		for (int32 L = 0; L < 2; ++L)
		{
			const FCompactPoseBoneIndex A = FindCompactBone(Pose, Names[L][0]), B = FindCompactBone(Pose, Names[L][1]);
			if (!A.IsValid() || !B.IsValid()) { return; }
			Foot[L] = GetBoneCompTransform(Pose, A);
			Ball[L] = GetBoneCompTransform(Pose, B);
		}
		bHas = true;
	}
};

/** The hips over the feet. The clip underneath stands side on, its hips up to 53 degrees round, and the boots are put down for somebody who
 * faces ahead: the knees were wrung outward between the two, and a foot pointed the other way from its own shin. The chest stays where it is. */
void CoverHips(FCompactPose& Pose, const FCover& C)
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorHipsSquare"));
	const FCompactPoseBoneIndex L = FindCompactBone(Pose, TEXT("thigh_l")), R = FindCompactBone(Pose, TEXT("thigh_r"));
	const FVector Toes = (C.Feet[0].Toe.GetSafeNormal2D()+C.Feet[1].Toe.GetSafeNormal2D())*.5;
	if (bPrior || !L.IsValid() || !R.IsValid() || Toes.Size() < .35) { return; }
	// (And never further round than hips go from where the whole of them faces, wherever the boots were left.)
	static const bool bPriorToes = FParse::Param(FCommandLine::Get(), TEXT("PriorKneelToes"));
	const double Ahead = FMath::Atan2(Toes.X, Toes.Y), Held = bPriorToes ? Ahead : FMath::Clamp(Ahead, -1., 1.);
	const FVector Way(FMath::Sin(Held), FMath::Cos(Held), 0.), Front = (FVector::UpVector^(GetBoneCompTransform(Pose, L).GetLocation()-GetBoneCompTransform(Pose, R).GetLocation())).GetSafeNormal2D();
	const double Off = FMath::Atan2((Way^Front).Z, Way | Front), Over = (Off-FMath::Clamp(Off, -.32, .32))*C.Weight*FMath::SmoothStep(.35, .7, Toes.Size());
	if (FMath::Abs(Over) < .01) { return; }
	ApplyCompSpaceDeltaRotation(Pose, TEXT("pelvis"), FQuat(FVector::UpVector, -Over));
	static const FName Back[] = {FName(TEXT("spine_01")), FName(TEXT("spine_02")), FName(TEXT("spine_03"))};
	for (int32 I = 0; I < 3; ++I) { ApplyCompSpaceDeltaRotation(Pose, Back[I], FQuat(FVector::UpVector, Over/3.)); }
}

/** The back: against the wall, bent small behind something low, and over the outer foot when leaning out. */
/** Raised is how far the legs under them held the hips up the frame before: the back bends for that as well. */
void CoverTrunk(FCompactPose& Pose, const FCover& C, const double Raised = 0.)
{
	const FCompactPoseBoneIndex Hips = FindCompactBone(Pose, TEXT("pelvis"));
	if (!Hips.IsValid()) { return; }
	CoverHips(Pose, C);
	const double W = C.Weight, Out = CoverMoved(C);
	double Drop = 0.;
	if (C.bLow)
	{
		const double Now = GetBoneCompTransform(Pose, Hips).GetLocation().Z;
		// Small by the knees first: sat back on the heel, and the back bent only by what is then still too tall, mostly from the hips.
		static const bool bPriorKnees = FParse::Param(FCommandLine::Get(), TEXT("PriorKneeRule"));
		const double Behind = FMath::Clamp(C.TopCm-80., bPriorKnees ? 30. : 34., 48.)-2.*C.Duck;
		const FCompactPoseBoneIndex Crown = FindCompactBone(Pose, TEXT("head"));
		const double Tall = Crown.IsValid() ? FMath::Max(60., GetBoneCompTransform(Pose, Crown).GetLocation().Z+20.-Now) : 80.;
		const double Fold = FMath::Clamp(FMath::Acos(FMath::Clamp((C.TopCm-2.-4.*C.Duck-Behind-(bPriorKnees ? 0. : Raised))/Tall, bPriorKnees ? .72 : .67, 1.)), .10, bPriorKnees ? .76 : .84);
		// Coming up, the barrel decides the height; from the side they stay on the knee.
		Drop = Now-FMath::Lerp(Behind, C.bOver ? 46. : 54., Out);
		const double Bow = FMath::Lerp(Fold, .13+C.Bow, Out);
		ApplyCompSpaceDeltaRotation(Pose, TEXT("pelvis"), FQuat(FVector::ForwardVector, -.55*Bow*W));
		CoverLean(Pose, FVector(0., 1., 0.), .45*Bow*W);
		if (!C.bOver) { CoverLean(Pose, C.Along, .30*Out*W); }
	}
	else
	{
		Drop = FMath::Lerp(4.+5.*C.Duck, 7., Out);
		CoverLean(Pose, -C.Normal, .11*(1.-Out)*W);
		CoverLean(Pose, FVector(0., 1., 0.), (.05*(1.-Out)+(.13+.6*C.Bow)*Out+.12*C.Duck)*W);
		CoverLean(Pose, C.Along, (C.Side > 0. ? .20 : .27)*Out*W);
	}
	Pose[Hips].AddToTranslation(Pose.GetParentBoneIndex(Hips).IsValid()
		? GetBoneCompTransform(Pose, Pose.GetParentBoneIndex(Hips)).InverseTransformVector(FVector(0., 0., -Drop*W)) : FVector(0., 0., -Drop*W));
	// What is still over the wall after all that comes down by the back and the neck. (Reckoned from the length of the back alone they were nine centimetres
	// short of it, for two seconds at a time, and that is how one gets shot in the head.)
	static const bool bPriorHead = FParse::Param(FCommandLine::Get(), TEXT("PriorHeadUnder"));
	if (const FCompactPoseBoneIndex Skull = FindCompactBone(Pose, TEXT("head")); C.bLow && !bPriorHead && Skull.IsValid())
	{
		double Bent = 0.;
		for (int32 I = 0; I < 3 && Bent < .30; ++I)
		{
			const FVector High = GetBoneCompTransform(Pose, Skull).GetLocation(), Low = GetBoneCompTransform(Pose, Hips).GetLocation();
			const double Over = (High.Z+20.-(C.TopCm-5.))*(1.-Out)*W;
			if (Over < .5) { break; }
			const double More = FMath::Min(Over/FMath::Max(28., High.Y-Low.Y), .30-Bent);
			Bent += More;
			CoverLean(Pose, FVector(0., 1., 0.), More);
		}
	}
}

/** How far the weapon is moved from where the shoulder has it: lowered while they wait; over the top or round the end to shoot blind. */
FVector CoverLift(const FCompactPose& Pose, const FSmartObjectPoseParams& Params)
{
	const FCover& C = Params.Cover;
	const FCompactPoseBoneIndex Hand = FindCompactBone(Pose, TEXT("hand_r")), Joint = FindCompactBone(Pose, TEXT("upperarm_r"));
	if (!Hand.IsValid() || !Joint.IsValid()) { return FVector::ZeroVector; }
	const double Shown = CoverRaised(C), Blind = FMath::SmoothStep(.05, .6, C.Blind);
	// (A pistol is held out at arm's length to aim: it comes back to the chest.)
	const bool bLong = Params.bWeaponShouldered;
	static const bool bPriorPistol = FParse::Param(FCommandLine::Get(), TEXT("PriorCoverPistol"));
	FVector Out = (C.bLow ? (bLong ? FVector(-1., 4., 0.) : FVector(-4., -17., 0.)) : bLong ? FVector(-3., 1., 0.) : FVector(-5., -9., 0.))*(1.-Shown)-FVector(0., 0., CoverLower(C, bLong)*(1.-Shown));
	if (!bLong && !bPriorPistol) { Out = FVector::ZeroVector; } // (it has a place of its own: CoverPistol)
	if (Params.ReloadAt >= 0.)
	{
		// Up into the light to see the well, a tug as the old one comes out and a jolt as the new one goes home.
		const SpaceReload::FBeats Beats = SpaceReload::Beats(!Params.bWeaponShouldered);
		const auto Knock = [&](double At) { const double T = (Params.ReloadAt-At)*22.; return T > 0. ? T*FMath::Exp(1.-T) : 0.; };
		Out += FVector(0., 2., 6.)*FMath::SmoothStep(.02, .16, Params.ReloadAt)*(1.-FMath::SmoothStep(.84, 1., Params.ReloadAt));
		Out += FVector(0., 0., -1.6)*Knock(Beats.Out)+FVector(0., .4, 2.4)*Knock(Beats.Seat);
	}
	if (Blind > .001)
	{
		const FVector Butt = (Params.WeaponInHandR*GetBoneCompTransform(Pose, Hand)).TransformPosition(Params.ButtCm);
		const FVector Shoulder = GetBoneCompTransform(Pose, Joint).GetLocation();
		FVector Want;
		if (C.bLow)
		{
			// (Out over the top, not up over the head: the stock hangs over the near edge, and the face stays free under it.)
			static const bool bPriorOver = FParse::Param(FCommandLine::Get(), TEXT("PriorBlindOver"));
			Want = Shoulder+(-C.Normal)*FMath::Max(0., (Shoulder-C.WallCm | C.Normal)+(bPriorOver ? -26. : -6.));
			Want.Z = C.TopCm+C.WallCm.Z+(bPriorOver ? 13. : 10.);
			static const bool bPriorShort = FParse::Param(FCommandLine::Get(), TEXT("PriorBlindPistol"));
			if (!bLong && !bPriorShort)
			{
				// (A pistol has no length to hang over the edge: sent as far out as a rifle, the hands fell short of it and both forearms lay in the top of
				// the wall. The hands stop over the near edge, and no further out than arms go at that height.)
				Want.Z += 6.;
				const double High = FMath::Min(50., FMath::Abs(Want.Z-Shoulder.Z)), Flat = FMath::Sqrt(54.*54.-High*High);
				const double Off = FMath::Clamp(((Shoulder-C.WallCm) | C.Normal)-12., 0., Flat);
				Want.X = Shoulder.X-C.Normal.X*Off; Want.Y = Shoulder.Y-C.Normal.Y*Off;
			}
			static const bool bPriorReach = FParse::Param(FCommandLine::Get(), TEXT("PriorBlindReach"));
			if (!bPriorReach)
			{
				// Beside the bowed head and out over the near edge, just clear of the top. Straight up over it the arm lay across the face: the last solve
				// took it out of there, half a metre down into the wall with the barrel to the sky, in every blind shot of a pistol there was.
				const double Deep = FMath::Max(0., (Shoulder-C.WallCm) | C.Normal);
				const FVector Grip = GetBoneCompTransform(Pose, Hand).GetLocation()-Butt;
				Want = Shoulder-C.Normal*(Deep+(bLong ? 2. : 4.))-FVector(bLong ? 11. : 9., 0., 0.);
				Want.Z = C.TopCm+C.WallCm.Z+(bLong ? 6. : 7.);
				// (Where the arm is too short for both, the height is kept and not the reach.)
				const FVector Goes = Want+Grip-Shoulder;
				const double High = FMath::Min(48., FMath::Abs(Goes.Z)), Flat = FMath::Sqrt(54.*54.-High*High), Far = Goes.Size2D();
				if (Far > Flat) { Want -= FVector(Goes.X, Goes.Y, 0.)*(1.-Flat/Far); }
			}
		}
		else
		{
			Want = C.EdgeCm+C.Along*11.+C.Normal*22.;
			Want.Z = Shoulder.Z-6.;
		}
		Out += (Want-Butt).GetClampedToMaxSize(70.)*Blind;
	}
	return Out*C.Weight;
}

/** A pistol while they wait: before the chest, in both hands, the elbows down. Aimed at arm's length and then turned across them like a rifle,
 * it took the whole of the right arm through the ribs and out on the other side. */
void CoverPistol(FCompactPose& Pose, const FSmartObjectPoseParams& Params, const double Weight)
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorCoverPistol"));
	const FCover& C = Params.Cover;
	const double W = FMath::SmoothStep(0., .65, 1.-CoverRaised(C))*(1.-FMath::SmoothStep(.05, .5, C.Blind))*FMath::Clamp(Weight*C.Weight, 0., 1.);
	const FCompactPoseBoneIndex L = FindCompactBone(Pose, TEXT("upperarm_l")), R = FindCompactBone(Pose, TEXT("upperarm_r")), H = FindCompactBone(Pose, TEXT("hand_r"));
	if (bPrior || Params.bWeaponShouldered || W < .001 || !L.IsValid() || !R.IsValid() || !H.IsValid()) { return; }
	const FTransform Hand = GetBoneCompTransform(Pose, H);
	const auto V = [](const FVector& P) { return SpaceBody::FV{P.X, P.Y, P.Z}; };
	const FQuat Q = Hand.GetRotation();
	const auto Rest = SpaceFightHold::PistolRest(V(GetBoneCompTransform(Pose, L).GetLocation()), V(GetBoneCompTransform(Pose, R).GetLocation()), {{Q.X, Q.Y, Q.Z, Q.W}, V(Hand.GetLocation())},
		V((Params.WeaponInHandR*Hand).GetUnitAxis(EAxis::X)), C.bLow);
	const FQuat Turned(Rest.Hand.R.X, Rest.Hand.R.Y, Rest.Hand.R.Z, Rest.Hand.R.W);
	SolveTwoBoneLimbIK(Pose, FName(TEXT("upperarm_r")), FName(TEXT("lowerarm_r")), FName(TEXT("hand_r")), FMath::Lerp(Hand.GetLocation(), FVector(Rest.Hand.T.X, Rest.Hand.T.Y, Rest.Hand.T.Z), W),
		FVector(Rest.Pole.X, Rest.Pole.Y, Rest.Pole.Z), static_cast<float>(W));
	SetBoneCompRotation(Pose, H, FQuat::Slerp(Q, Turned, W).GetNormalized());
}

/** On the move with it lowered. */
void RunPistol(FCompactPose& Pose, const FSmartObjectPoseParams& Params, const double W)
{
	const FCompactPoseBoneIndex L = FindCompactBone(Pose, TEXT("upperarm_l")), R = FindCompactBone(Pose, TEXT("upperarm_r")), H = FindCompactBone(Pose, TEXT("hand_r"));
	if (W < .001 || !L.IsValid() || !R.IsValid() || !H.IsValid()) { return; }
	const FTransform Hand = GetBoneCompTransform(Pose, H);
	const auto V = [](const FVector& P) { return SpaceBody::FV{P.X, P.Y, P.Z}; };
	const FQuat Q = Hand.GetRotation();
	const auto Rest = SpaceFightHold::PistolRun(V(GetBoneCompTransform(Pose, L).GetLocation()), V(GetBoneCompTransform(Pose, R).GetLocation()), {{Q.X, Q.Y, Q.Z, Q.W}, V(Hand.GetLocation())}, V((Params.WeaponInHandR*Hand).GetUnitAxis(EAxis::X)));
	SolveTwoBoneLimbIK(Pose, FName(TEXT("upperarm_r")), FName(TEXT("lowerarm_r")), FName(TEXT("hand_r")), FMath::Lerp(Hand.GetLocation(), FVector(Rest.Hand.T.X, Rest.Hand.T.Y, Rest.Hand.T.Z), W),
		FVector(Rest.Pole.X, Rest.Pole.Y, Rest.Pole.Z), static_cast<float>(W));
	SetBoneCompRotation(Pose, H, FQuat::Slerp(Q, FQuat(Rest.Hand.R.X, Rest.Hand.R.Y, Rest.Hand.R.Z, Rest.Hand.R.W), W).GetNormalized());
}

/** The hand that is not reaching round the end is kept in against the chest, and the elbow of the one that is, off the wall. */
/** Whether a pistol is let off over something low without looking: with one hand. The other one followed it there, and that arm lay across the face. */
bool OneHandOver(const FCover& C, const bool bLong)
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorOneHandOver"));
	return C.bLow && !bLong && !bPrior;
}

void CoverTuck(FCompactPose& Pose, const FCover& C, const bool bLong, const double Held = 0.)
{
	static const bool bPriorOver = FParse::Param(FCommandLine::Get(), TEXT("PriorBlindOver"));
	if (C.bLow && C.Blind > .05 && !bPriorOver)
	{
		// The elbow of the arm that holds it out goes to the side and down: raised, it lay across the eyes.
		const FCompactPoseBoneIndex Holding = FindCompactBone(Pose, TEXT("hand_r"));
		if (!Holding.IsValid()) { return; }
		const FTransform Holds = GetBoneCompTransform(Pose, Holding);
		SolveTwoBoneLimbIK(Pose, FName(TEXT("upperarm_r")), FName(TEXT("lowerarm_r")), FName(TEXT("hand_r")), Holds.GetLocation(), FVector(-.80, -.10, -.55), static_cast<float>(FMath::SmoothStep(.05, .45, C.Blind)*C.Weight));
		SetBoneCompRotation(Pose, Holding, Holds.GetRotation());
		const FCompactPoseBoneIndex Middle = FindCompactBone(Pose, TEXT("spine_03"));
		if (OneHandOver(C, bLong) && Middle.IsValid())
		{
			SolveTwoBoneLimbIK(Pose, FName(TEXT("upperarm_l")), FName(TEXT("lowerarm_l")), FName(TEXT("hand_l")), GetBoneCompTransform(Pose, Middle).GetLocation()+FVector(5., 22., -10.), FVector(.45, -.2, -1.).GetSafeNormal(), static_cast<float>(FMath::SmoothStep(.05, .45, C.Blind)*C.Weight));
		}
		return;
	}
	const double W = C.bLow ? 0. : FMath::SmoothStep(.05, .45, C.Blind)*C.Weight, WL = W*(1.-FMath::Clamp(Held, 0., 1.)); // (Held: on a wound already)
	const FCompactPoseBoneIndex Chest = FindCompactBone(Pose, TEXT("spine_03"));
	if (W < .001 || !Chest.IsValid()) { return; }
	SolveTwoBoneLimbIK(Pose, FName(TEXT("upperarm_l")), FName(TEXT("lowerarm_l")), FName(TEXT("hand_l")), GetBoneCompTransform(Pose, Chest).GetLocation()+FVector(1., 21., -9.), FVector(.25, -.25, -1.).GetSafeNormal(), static_cast<float>(WL));
	if (const FCompactPoseBoneIndex Free = FindCompactBone(Pose, TEXT("hand_l")); Free.IsValid() && !SpaceCoverBody::PriorBlindRifle())
	{
		// (Flat on the chest, and not a loose fist in the air before it: fingers along +X, the palm to -Y.)
		const FQuat Flat = FRotationMatrix::MakeFromXY(FVector(-.90, -.10, .40), FVector(-.10, 1., .02)).ToQuat();
		SetBoneCompRotation(Pose, Free, FQuat::Slerp(GetBoneCompTransform(Pose, Free).GetRotation(), Flat, WL).GetNormalized());
	}
	const FCompactPoseBoneIndex Hand = FindCompactBone(Pose, TEXT("hand_r"));
	if (!Hand.IsValid()) { return; }
	const FTransform Holds = GetBoneCompTransform(Pose, Hand);
	SolveTwoBoneLimbIK(Pose, FName(TEXT("upperarm_r")), FName(TEXT("lowerarm_r")), FName(TEXT("hand_r")), Holds.GetLocation(), (C.Normal+FVector(0., -.15, -.45)).GetSafeNormal(), static_cast<float>(W));
	SetBoneCompRotation(Pose, Hand, Holds.GetRotation());
}

/** How far the weapon would have to go to be clear of the face. A head ducked behind a wall went into the rifle held up beside it: a third of
 * the way to the middle of the skull, for a sixth of the time they waited there. */
FVector FaceGap(FCompactPose& Pose, const FSmartObjectPoseParams& Params)
{
	const FCompactPoseBoneIndex Head = FindCompactBone(Pose, TEXT("head")), Neck = FindCompactBone(Pose, TEXT("neck_02")), Hand = FindCompactBone(Pose, TEXT("hand_r"));
	if (!Head.IsValid() || !Neck.IsValid() || !Hand.IsValid()) { return FVector::ZeroVector; }
	const FVector Root = GetBoneCompTransform(Pose, Head).GetLocation();
	const FVector Middle = Root+(Root-GetBoneCompTransform(Pose, Neck).GetLocation()).GetSafeNormal(1.e-4, FVector::UpVector)*9.;
	const FTransform Weapon = Params.WeaponInHandR*GetBoneCompTransform(Pose, Hand);
	FVector Near = FVector::ZeroVector;
	double Least = 1.e9;
	// (From just ahead of the stock on: that itself belongs beside the cheek.)
	for (double X = Params.bWeaponShouldered ? -5. : -2.; X <= (Params.bWeaponShouldered ? 62. : 18.); X += 2.)
	{
		const FVector At = Weapon.TransformPosition(FVector(X, 0., 7.));
		const double Far = FVector::Dist(At, Middle);
		if (Far < Least) { Least = Far; Near = At; }
	}
	const double Short = 14.-Least;
	if (Short <= 0.) { return FVector::ZeroVector; }
	// Away from the face, and rather down and to their right, where the arm has room.
	return ((Near-Middle).GetSafeNormal()+FVector(-.45, .10, -.35)).GetSafeNormal()*FMath::Min(Short*1.25, 12.);
}

/** What the body carries over from one frame to the next behind something. */
struct FCoverCarry
{
	FVector Shift = FVector::ZeroVector; // where it was moved to, to touch the wall or clear it
	double Knees[2] = {0., 0.};          // how far each knee is swung aside, radians
	SpaceFightHold::FKneeAt Points[2];   // and which way each points
	double Room = 0.;                    // how far the hips are held up for the legs under them, cm
	double Elbows[2] = {0., 0.};         // and each elbow
	FVector Barrel = FVector::ZeroVector; // how far the weapon is swung about its stock to be out of the wall, as a rotation vector
	double Was = 0., Down = 0.;          // how far out they were the frame before, and how much they are on their way back in
};

/** What the fight carries over from frame to frame, in the world and not in the body, whatever state or place it goes from and to. The
 * hips gather speed and lose it. The chest, the head and the hand that holds the weapon go on as they were moving when something under
 * them jumps, and what is between them and the new pose fades out in about a third of a second. The other hand and the feet are solved
 * after it, so grips and footing stay exact. */
struct FFightCarry
{
	/** One thing that may jump: a place, or a turn as a rotation vector. */
	struct FPart
	{
		FVector Off = FVector::ZeroVector, Speed = FVector::ZeroVector, RawStep = FVector::ZeroVector, ShownStep = FVector::ZeroVector;

		int32 Since = 100; // frames since it last jumped
		/** Its own way on. Jump upon jump, it comes to rest and does not sail away. */
		FVector On() const { return ShownStep*(Since > 3 ? 1. : .5); }
		/** Step: how it moved by itself. Gap(to): what lies between it as it comes in and how it would have gone on. */
		void Go(const FVector& Step, const FVector& Gap, const double Limit, const double Most, const double Dt)
		{
			++Since;
			if ((Step-RawStep).Size() > Limit) { Off = Gap.GetClampedToMaxSize(Most); RawStep = FMath::Lerp(RawStep, Step, .3); Since = 0; }
			else { RawStep = Step; }
			constexpr double Stiff = 15.;
			for (int32 I = 0; I < 4; ++I) { Speed += (Off*-Stiff*Stiff-Speed*2.*Stiff)*Dt*.25; Off += Speed*Dt*.25; }
			if (Off.SizeSquared() < 1.e-7 && Speed.SizeSquared() < 1.e-5) { Off = Speed = FVector::ZeroVector; }
		}
	};
	FPart Chest, Head, Hand, Palm;
	FQuat RawTurn[3], Turn[3];                                    // chest, head, weapon (or the empty hand): as they came in and as they were shown
	bool bArmed = false;
	FVector RawPalm = FVector::ZeroVector, ShownPalm = FVector::ZeroVector; // the hand from the chest
	FVector At = FVector::ZeroVector, Goal = FVector::ZeroVector, Speed = FVector::ZeroVector;
	bool bHas = false, bHips = false;
	double Past = 0.; // for how long the fight has had no say in them, s

	static FVector Between(const FQuat& From, const FQuat& To)
	{
		FQuat Gap = To*From.Inverse();
		Gap.EnforceShortestArcWith(FQuat::Identity);
		return Gap.GetNormalized().ToRotationVector();
	}

	/** How far behind where they are asked to be the hips are this frame, in the body's own axes. */
	FVector Hips(const FVector& WantedCm, const FTransform& BodyToWorld, const FVector& Away, const double Dt)
	{
		const FVector Now = BodyToWorld.TransformPosition(WantedCm);
		if (!bHips || Dt <= 0. || Dt > .22 || (Now-Goal).Size() > 160.) { At = Goal = Now; Speed = FVector::ZeroVector; bHips = true; return FVector::ZeroVector; }
		const FVector Pace = ((Now-Goal)/Dt).GetClampedToMaxSize(650.), Out = BodyToWorld.TransformVectorNoScale(Away), Up = BodyToWorld.GetUnitAxis(EAxis::Z);
		constexpr double Stiff = 20.;
		for (int32 Part = 1; Part <= 4; ++Part)
		{
			const FVector Gap = FMath::Lerp(Goal, Now, Part*.25)-At;
			// (Harder pressed where being late would show, as a shoulder in the wall or a foot that does not reach the ground.)
			const double Most = (Gap | Out) > 3. || (Gap | Up) < -7. ? 6000. : 3600.;
			Speed += (Gap*Stiff*Stiff+(Pace-Speed)*2.*Stiff).GetClampedToMaxSize(Most)*Dt*.25;
			At += Speed*Dt*.25;
		}
		Goal = Now;
		return BodyToWorld.InverseTransformVectorNoScale(At-Now);
	}
};

/** An elbow that would be in the wall swings about the line from its shoulder to its hand until it is out of it, as little as will do. The hand
 * stays where it holds, so nothing else has to know. (Getting up over a wall, a whole forearm was in the concrete for a moment.) */
void CoverElbows(FCompactPose& Pose, const FCover& C, double (&Kept)[2], const bool bFresh, const double Dt)
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorCoverElbows"));
	if (bPrior || !C.bWall) { return; }
	static const FName Arms[2][3] = {{FName(TEXT("upperarm_l")), FName(TEXT("lowerarm_l")), FName(TEXT("hand_l"))}, {FName(TEXT("upperarm_r")), FName(TEXT("lowerarm_r")), FName(TEXT("hand_r"))}};
	const FCompactPoseBoneIndex Trunk = FindCompactBone(Pose, TEXT("spine_03"));
	if (!Trunk.IsValid()) { return; }
	const FVector Chest = GetBoneCompTransform(Pose, Trunk).GetLocation();
	const auto Inside = [&](const FVector& P, const double Thick)
	{
		// The nearest way out: back, over the top, or round the end.
		double Least = Thick-((P-C.WallCm) | C.Normal);
		if (C.bLow) { Least = FMath::Min(Least, C.TopCm+C.WallCm.Z+Thick-P.Z); }
		if (C.bRound()) { Least = FMath::Min(Least, Thick-((P-C.EdgeCm) | C.Along)); }
		return FMath::Max(0., Least);
	};
	for (int32 S = 0; S < 2; ++S)
	{
		const FCompactPoseBoneIndex A = FindCompactBone(Pose, Arms[S][0]), B = FindCompactBone(Pose, Arms[S][1]), H = FindCompactBone(Pose, Arms[S][2]);
		if (!A.IsValid() || !B.IsValid() || !H.IsValid()) { continue; }
		const FVector Root = GetBoneCompTransform(Pose, A).GetLocation(), Elbow = GetBoneCompTransform(Pose, B).GetLocation();
		const FTransform Hand = GetBoneCompTransform(Pose, H);
		const FVector Line = (Hand.GetLocation()-Root).GetSafeNormal();
		double Best = 0., Least = 1.e9;
		for (int32 I = -14; I <= 14; ++I)
		{
			const double Turn = I*.14;
			const FVector At = Root+FQuat(Line, Turn).RotateVector(Elbow-Root), Half = (At+Hand.GetLocation())*.5;
			// (Not into the ribs, and not up beside the ear, to be out of the wall.)
			const double Cost = 3.*Inside(At, 5.)+2.*Inside(Half, 4.)+1.6*FMath::Abs(Turn)+1.5*FMath::Max(0., 17.-FVector::Dist2D(At, Chest))+.5*FMath::Max(0., At.Z-Root.Z-4.);
			if (Cost < Least) { Least = Cost; Best = Turn; }
		}
		Kept[S] = bFresh ? Best : FMath::FInterpTo(Kept[S], Best, Dt, 13.);
		// (Forearms were still in the wall for a third of a second at a time, and which way out this had believed in nobody could tell.)
		static const bool bTrace = FParse::Param(FCommandLine::Get(), TEXT("CoverTrace"));
		if (bTrace)
		{
			const FVector At = Root+FQuat(Line, Kept[S]*C.Weight).RotateVector(Elbow-Root);
			for (int32 I = 0; I < 2; ++I)
			{
				const FVector P = I ? (At+Hand.GetLocation())*.5 : At;
				const double Deep = 4.-((P-C.WallCm) | C.Normal), Low = C.TopCm+C.WallCm.Z+4.-P.Z;
				if (Deep <= 6. || (C.bLow && Low <= 6.)) { continue; }
				UE_LOG(LogTemp, Display, TEXT("[elbow] frame %llu arm %d %s: %.0f cm into the wall, %.0f under its top, %.0f short of its end, turned %.2f of %.2f, weight %.2f, out %.2f blind %.2f"), static_cast<uint64>(GFrameCounter), S, I ? TEXT("half way") : TEXT("elbow"),
					Deep, C.bLow ? Low : -1., 4.-((P-C.EdgeCm) | C.Along), Kept[S], Best, C.Weight, C.Out, C.Blind);
			}
		}
		if (FMath::Abs(Kept[S]*C.Weight) < .01) { continue; }
		const FVector Pole = FVector::VectorPlaneProject(FQuat(Line, Kept[S]*C.Weight).RotateVector(Elbow-Root), Line).GetSafeNormal();
		if (Pole.IsZero()) { continue; }
		SolveTwoBoneLimbIK(Pose, Arms[S][0], Arms[S][1], Arms[S][2], Hand.GetLocation(), Pole, 1.f);
		SetBoneCompRotation(Pose, H, Hand.GetRotation());
	}
}

/** An arm that does something as it was filmed, and was filmed with nothing in front of it. The nearer it comes to the wall the higher it goes, until it is over
 * the top, or round the end of something tall. (Thrown from low behind a block, the whole forearm went through it and the hand came out at its end.) */
void CoverHandsOut(FCompactPose& Pose, const FCover& C, const bool bLeftAlone, double (&Kept)[2], const bool bFresh, const double Dt)
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorThrowWall"));
	if (bPrior || !C.bWall || C.Weight < .01) { return; }
	static const FName Arms[2][4] = {{FName(TEXT("upperarm_l")), FName(TEXT("lowerarm_l")), FName(TEXT("hand_l")), FName(TEXT("middle_01_l"))}, {FName(TEXT("upperarm_r")), FName(TEXT("lowerarm_r")), FName(TEXT("hand_r")), FName(TEXT("middle_01_r"))}};
	for (int32 S = 0; S < (bLeftAlone ? 1 : 2); ++S)
	{
		const FCompactPoseBoneIndex A = FindCompactBone(Pose, Arms[S][0]), E = FindCompactBone(Pose, Arms[S][1]), H = FindCompactBone(Pose, Arms[S][2]), M = FindCompactBone(Pose, Arms[S][3]);
		if (!A.IsValid() || !E.IsValid() || !H.IsValid()) { continue; }
		const FTransform Hand = GetBoneCompTransform(Pose, H);
		const FVector P = Hand.GetLocation(), Q = M.IsValid() ? P+(GetBoneCompTransform(Pose, M).GetLocation()-P)*1.7 : P;
		const double Before = FMath::Min((P-C.WallCm) | C.Normal, (Q-C.WallCm) | C.Normal), Near = 1.-FMath::SmoothStep(9., 36., Before);
		const double Off = C.bLow ? C.TopCm+C.WallCm.Z+8.-FMath::Min(P.Z, Q.Z) : 7.-FMath::Min((P-C.EdgeCm) | C.Along, (Q-C.EdgeCm) | C.Along);
		if (Near <= 0. || Off <= 0.) { continue; }
		const FVector Root = GetBoneCompTransform(Pose, A).GetLocation();
		FVector Goal = P+(C.bLow ? FVector::UpVector : C.Along)*(Off*Near*C.Weight);
		// (Further than the arm is long there is no other side to get to: it stays on this one.)
		const double Long = FVector::Dist(Root, GetBoneCompTransform(Pose, E).GetLocation())+FVector::Dist(GetBoneCompTransform(Pose, E).GetLocation(), P);
		if (FVector::Dist(Goal, Root) > Long*.97)
		{
			Goal = Root+(Goal-Root).GetSafeNormal()*(Long*.97);
			const double Still = C.bLow ? C.TopCm+C.WallCm.Z+4.-Goal.Z : 3.-((Goal-C.EdgeCm) | C.Along);
			if (Still > 0.) { Goal += C.Normal*FMath::Max(0., 9.-((Goal-C.WallCm) | C.Normal))*FMath::SmoothStep(0., 5., Still)*C.Weight; }
		}
		const FVector Line = (Goal-Root).GetSafeNormal();
		const FVector Pole = FVector::VectorPlaneProject(GetBoneCompTransform(Pose, E).GetLocation()-Root, Line).GetSafeNormal();
		if (Pole.IsZero()) { continue; }
		SolveTwoBoneLimbIK(Pose, Arms[S][0], Arms[S][1], Arms[S][2], Goal, Pole, 1.f);
		SetBoneCompRotation(Pose, H, Hand.GetRotation());
	}
	CoverElbows(Pose, C, Kept, bFresh, Dt);
}

/** Whatever they do with it: a barrel that would be in the wall is swung out of it about its stock, the nearest way there is, and both hands go with
 * it. (Following somebody who ran behind the corner, the muzzle was eight centimetres in the edge for a quarter of a second.) */
void CoverBarrel(FCompactPose& Pose, const FSmartObjectPoseParams& Params, FVector& Kept, const bool bFresh, const double Dt)
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorBarrelOut"));
	const FCover& C = Params.Cover;
	const FCompactPoseBoneIndex Holds = FindCompactBone(Pose, TEXT("hand_r")), Other = FindCompactBone(Pose, TEXT("hand_l"));
	if (bPrior || !C.bWall || !Params.bWeaponInHandR || !Holds.IsValid() || !Other.IsValid()) { Kept = FVector::ZeroVector; return; }
	const FTransform Weapon = Params.WeaponInHandR*GetBoneCompTransform(Pose, Holds);
	const FVector Butt = Weapon.TransformPosition(Params.ButtCm), Muzzle = Weapon.TransformPosition(FVector(C.MuzzleCm, 0., Params.ButtCm.Z)), Dir = (Muzzle-Butt).GetSafeNormal();
	const double Long = FVector::Dist(Muzzle, Butt);
	FVector Want = FVector::ZeroVector;
	if (Long > 10. && C.Blind < .05)
	{
		const FVector Ways[3] = {C.Normal, FVector::UpVector, C.Along};
		const bool bHas[3] = {true, C.bLow, C.bRound()};
		double Turns[3] = {0., 0., 0.};
		for (const double Share : {1., .8, .6})
		{
			const FVector At = Butt+Dir*(Long*Share);
			const double In[3] = {3.-((At-C.WallCm) | C.Normal), C.TopCm+C.WallCm.Z+3.-At.Z, 3.-((At-C.EdgeCm) | C.Along)};
			// (Out one way is out.)
			if (In[0] <= 0. || (bHas[1] && In[1] <= 0.) || (bHas[2] && In[2] <= 0.)) { continue; }
			for (int32 K = 0; K < 3; ++K) { if (bHas[K]) { Turns[K] = FMath::Max(Turns[K], In[K]/(Long*Share*FMath::Max(.3, FVector::VectorPlaneProject(Ways[K], Dir).Size()))); } }
		}
		int32 Least = 0;
		for (int32 K = 1; K < 3; ++K) { if (bHas[K] && Turns[K] < Turns[Least]) { Least = K; } }
		if (Turns[Least] > 0.) { Want = (Dir^Ways[Least]).GetSafeNormal()*FMath::Min(Turns[Least], .45); }
	}
	Kept = bFresh ? Want : FMath::VInterpTo(Kept, Want, Dt, Want.SizeSquared() > Kept.SizeSquared() ? 26. : 9.);
	const FVector Swing = Kept*C.Weight;
	const double Angle = Swing.Size();
	if (Angle < .004) { return; }
	const FQuat Turn(Swing/Angle, Angle);
	static const FName Arms[2][3] = {{FName(TEXT("upperarm_l")), FName(TEXT("lowerarm_l")), FName(TEXT("hand_l"))}, {FName(TEXT("upperarm_r")), FName(TEXT("lowerarm_r")), FName(TEXT("hand_r"))}};
	// (The other hand only if it is on the weapon.)
	const FVector Free = GetBoneCompTransform(Pose, Other).GetLocation();
	const bool bBoth = FMath::PointDistToSegment(Free, Butt, Muzzle) < 15.;
	for (int32 S = bBoth ? 0 : 1; S < 2; ++S)
	{
		const FCompactPoseBoneIndex A = FindCompactBone(Pose, Arms[S][0]), E = FindCompactBone(Pose, Arms[S][1]), H = S ? Holds : Other;
		if (!A.IsValid() || !E.IsValid()) { continue; }
		const FTransform Hand = GetBoneCompTransform(Pose, H);
		const FVector Root = GetBoneCompTransform(Pose, A).GetLocation(), Goal = Butt+Turn.RotateVector(Hand.GetLocation()-Butt);
		const FVector Pole = FVector::VectorPlaneProject(GetBoneCompTransform(Pose, E).GetLocation()-Root, (Goal-Root).GetSafeNormal()).GetSafeNormal();
		if (Pole.IsZero()) { continue; }
		SolveTwoBoneLimbIK(Pose, Arms[S][0], Arms[S][1], Arms[S][2], Goal, Pole, 1.f);
		SetBoneCompRotation(Pose, H, (Turn*Hand.GetRotation()).GetNormalized());
	}
}

/** Moves the finished body until it lies against the wall, or the barrel is clear of the edge, and stands it on its own feet. */
void CoverSettle(FCompactPose& Pose, const FSmartObjectPoseParams& Params, FCoverCarry& Kept, FFightCarry& Carry, const FClipFeet& Clip, const bool bFresh, const float Dt)
{
	FVector& Shift = Kept.Shift;
	double (&Knees)[2] = Kept.Knees;
	const FCover& C = Params.Cover;
	static const FName Legs[2][4] = {{FName(TEXT("thigh_l")), FName(TEXT("calf_l")), FName(TEXT("foot_l")), FName(TEXT("ball_l"))},
		{FName(TEXT("thigh_r")), FName(TEXT("calf_r")), FName(TEXT("foot_r")), FName(TEXT("ball_r"))}};
	const FCompactPoseBoneIndex Hips = FindCompactBone(Pose, TEXT("pelvis"));
	if (!Hips.IsValid()) { return; }
	const double W = C.Weight, Out = CoverMoved(C), Blind = FMath::SmoothStep(0., 1., C.Blind), Floor = C.WallCm.Z;
	const auto Joint = [&](const TCHAR* Name) { const auto I = FindCompactBone(Pose, FName(Name)); return I.IsValid() ? GetBoneCompTransform(Pose, I) : FTransform::Identity; };
	// Everything that could meet the wall, with how thick it is there.
	struct FPart { FVector At; double Thick; bool bArms; const TCHAR* Name; };
	TArray<FPart, TInlineAllocator<16>> Parts;
	for (const TCHAR* Name : {TEXT("upperarm_l"), TEXT("upperarm_r")}) { Parts.Add({Joint(Name).GetLocation(), 9.5, false, Name}); }
	for (const TCHAR* Name : {TEXT("lowerarm_l"), TEXT("lowerarm_r")}) { Parts.Add({Joint(Name).GetLocation(), 6.+(C.bLow ? 0. : 3.*FMath::Min(1., Out*3.)), true, Name}); } // (round the end of something tall the forearm swings past the corner: some room for that)
	for (const TCHAR* Name : {TEXT("hand_l"), TEXT("hand_r")}) { Parts.Add({Joint(Name).GetLocation(), 5., true, Name}); }
	const FVector Skull = Joint(TEXT("head")).TransformPosition(FVector::ZeroVector)+FVector(0., 2., 8.);
	// The face well clear of what is in front of it while they wait behind something low.
	Parts.Add({Skull, 11.5+(C.bLow ? 23.*(1.-FMath::Max(Out, .65*Blind)) : 0.), false, TEXT("head")});
	Parts.Add({Joint(TEXT("spine_03")).GetLocation(), 13., false, TEXT("chest")});
	Parts.Add({Joint(TEXT("pelvis")).GetLocation(), 15., false, TEXT("hips")});
	int32 Guns = 1000; // where those of the weapon begin
	FVector Butt = FVector::ZeroVector, Muzzle = FVector::ZeroVector;
	if (Params.bWeaponInHandR)
	{
		const FTransform Weapon = Params.WeaponInHandR*Joint(TEXT("hand_r"));
		Butt = Weapon.TransformPosition(Params.ButtCm);
		Muzzle = Weapon.TransformPosition(FVector(C.MuzzleCm, 0., Params.ButtCm.Z));
		Guns = Parts.Num();
		Parts.Add({Butt, 4., true, TEXT("butt")});
		Parts.Add({(Butt+Muzzle)*.5, 4., true, TEXT("barrel")});
		Parts.Add({Muzzle, 3., true, TEXT("muzzle")});
	}
	FVector Want = FVector::ZeroVector;
	// On the way down they draw back first and duck then. The other way about, the forearm under the barrel came down through the top of the wall.
	static const bool bPriorBack = FParse::Param(FCommandLine::Get(), TEXT("PriorDrawBack"));
	Kept.Down = bFresh || bPriorBack ? 0. : FMath::FInterpTo(Kept.Down, C.bLow && C.bOver && C.Out < Kept.Was-1.e-4 ? 1. : C.Out > Kept.Was+1.e-4 || C.Out <= 0. ? 0. : Kept.Down, static_cast<double>(Dt), 22.);
	Kept.Was = C.Out;
	const double Early = Kept.Down*FMath::SmoothStep(.05, .45, 1.-Out);
	const TCHAR* Pushed = TEXT("-");
	// Twice: how far they go along it or up decides which parts still have wall in front of them.
	for (int32 Pass = 0; Pass < 2; ++Pass)
	{
		const FVector Carry = Want-C.Normal*(Want | C.Normal);
		Want = FVector::ZeroVector;
		double Need = -40., Past = 0.;
		for (const FPart& Part : Parts)
		{
			const FVector There = Part.At+Carry;
			const double Beside = (There-C.EdgeCm) | C.Along, Over = There.Z-Floor-C.TopCm-34.*Early;
			// What is past the end, or over the top, has no wall in front of it.
			double Free = C.bRound() ? FMath::SmoothStep(-1., 7., Beside)*70. : 0.;
			// (Shooting over it the shoulders lie about level with the top: they may rest there, and are not thrown back as they dip.)
			if (C.bLow) { const double Rest = C.bOver ? 26.*Out : 0.; Free = FMath::Max(Free, FMath::SmoothStep(-1.-Rest, 7.-.7*Rest, Over)*70.); }
			// (Coming up over it, the weapon is lifted clear, further down. Pushed back from it instead, they could never rise.)
			if (Part.bArms) { Free = FMath::Max(Free, FMath::Max(Blind, C.bOver || &Part-Parts.GetData() >= Guns ? FMath::Lerp(FMath::SmoothStep(.02, .3, Out), FMath::SmoothStep(.6, .95, Out), Kept.Down) : 0.)*70.); }
			const double Short = Part.Thick+.8-((Part.At-C.WallCm) | C.Normal)-Free;
			if (Short > Need) { Need = Short; Pushed = Part.Name; }
			if (C.bRound() && !(Part.bArms && Blind > .05)) { Past = FMath::Max(Past, ((Part.At-C.EdgeCm) | C.Along)+Part.Thick+3.); }
		}
		const double Touch = FMath::Clamp(Need, C.bLow ? -9.-10.*Blind : -15., C.bLow ? 40. : 28.);
		if (C.bWall) { Want += C.Normal*FMath::Lerp(Touch, FMath::Max(Touch, 0.), Out); }
		Want -= C.Along*FMath::Min(Past, 24.)*(1.-Out)*(1.-.7*Blind);
		if (Params.bWeaponInHandR && Out > .001)
		{
			// Where the line of fire will pass the plane of the face once the barrel is down, and again as deep as such things usually are.
			// (Going by the barrel as it is now, still held up, they would rise too far and sink again.)
			const FVector Line = C.Aim.GetSafeNormal();
			FVector Level = Butt+FVector(0., 0., CoverLower(C, Params.bWeaponShouldered)*(1.-CoverRaised(C)));
			// (With the barrel still up the butt hangs well below the shoulder and the forearms below that. Going by those they shot up by twenty centimetres more
			// than it took and sank again, in a third of a second: three in four of all the bobs there were. It will lie where the shoulder is.)
			static const bool bPriorStraight = FParse::Param(FCommandLine::Get(), TEXT("PriorStraightUp"));
			const double Laid = bPriorStraight || !C.bOver ? 1. : CoverRaised(C);
			if (Laid < 1.) { Level.Z = FMath::Lerp(Joint(TEXT("upperarm_r")).GetLocation().Z+1., Level.Z, Laid); }
			const double Into = -(Line | C.Normal);
			// (Faded in: nearly along the wall, that point is far off, and switching it on in one frame throws the whole body.)
			const double First = FMath::Max(0., (Level-C.WallCm) | C.Normal)/FMath::Max(Into, .15)*FMath::SmoothStep(.08, .22, Into);
			const FVector At[2] = {Level+Line*First, Level+Line*(First+38.)};
			if (C.bOver)
			{
				const double High = FMath::Min(At[0].Z, At[1].Z)-Floor;
				double Lack = C.TopCm+8.5-High;
				// (And the forearms with it: the barrel lay clear over the edge while the arm under it was 14 cm down in the top of the wall.)
				static const bool bPriorOverArm = FParse::Param(FCommandLine::Get(), TEXT("PriorOverArm"));
				if (!bPriorOverArm && C.bWall)
				{
					double Arm = -100.;
					for (int32 S = 0; S < 2; ++S)
					{
						const FVector Elbow = Joint(S ? TEXT("lowerarm_r") : TEXT("lowerarm_l")).GetLocation(), Wrist = Joint(S ? TEXT("hand_r") : TEXT("hand_l")).GetLocation();
						for (const double Share : {0., .35, .7})
						{
							const FVector At = FMath::Lerp(Elbow, Wrist, Share)+C.Normal*(Want | C.Normal);
							const double Into1 = FMath::SmoothStep(0., 7., 5.-((At-C.WallCm) | C.Normal));
							Arm = FMath::Max(Arm, FMath::Lerp(-100., C.TopCm+4.5-(At.Z-Floor+CoverLower(C, Params.bWeaponShouldered)*(1.-CoverRaised(C))), Into1));
						}
					}
					// (And with a barrel that points up at somebody, high over the top as it is: the arm under it still lay eleven centimetres in the stone, for as long as they fired.)
					static const bool bPriorRest = FParse::Param(FCommandLine::Get(), TEXT("PriorArmRests"));
					Lack = FMath::Lerp(Lack, FMath::Max(Lack, FMath::Min(Arm, bPriorRest ? Lack+14. : FMath::Max(Lack+14., 12.))), Laid);
				}
				Want.Z += FMath::Clamp(Lack, -30., 70.)*Out;
			}
			else
			{
				// (The muzzle as it is now too, while it is still coming down beside the end.)
				const double Before = FMath::SmoothStep(-4., 14., (Muzzle-C.WallCm) | C.Normal)*70.;
				const double Clear = FMath::Min3((At[0]-C.EdgeCm) | C.Along, (At[1]-C.EdgeCm) | C.Along, ((Muzzle-C.EdgeCm) | C.Along)+2.+Before);
				// (All the way there by the time the barrel starts down, and until it is up again.)
				Want += C.Along*FMath::Clamp(8.5-Clear, -16., 44.)*FMath::Max(Out, CoverMoved(C));
			}
		}
		if (C.bLow && C.bWall)
		{
			const double Crown = Skull.Z+12.-Floor;
			Want.Z += FMath::Min(0., C.TopCm-2.-3.*C.Duck-Crown)*(1.-Out);
			if (Guns < 1000 && Blind > .01)
			{
				// Held over it at arm's length, the weapon has to clear the top; what the arms do not reach, the body gives, as far as the head stays down.
				const double Lowest = FMath::Min3(Butt.Z, Muzzle.Z, (Butt.Z+Muzzle.Z)*.5)-Floor;
				Want.Z += FMath::Clamp(FMath::Min(C.TopCm+7.-Lowest-Want.Z, C.TopCm-4.-Crown-Want.Z), 0., 26.)*Blind;
			}
		}
	}
	// Out of the wall at once, into it gently.
	static const bool bTrace = FParse::Param(FCommandLine::Get(), TEXT("CoverTrace"));
	if (bTrace && !bFresh && (Want-Shift).Size() > 9.)
	{
		const FVector Leap = Want-Shift;
		UE_LOG(LogTemp, Display, TEXT("[cover pose] frame %llu leap off %.1f along %.1f up %.1f by %s need %.1f out %.2f blind %.2f over %d low %d top %.0f"), GFrameCounter, Leap | C.Normal, Leap | C.Along, Leap.Z, Pushed, Want | C.Normal, C.Out, C.Blind, C.bOver, C.bLow, C.TopCm);
	}
	// (However far it has to go, at a pace a body can manage.)
	static const bool bPriorSpring = FParse::Param(FCommandLine::Get(), TEXT("PriorFightCarry"));
	const FVector Before = Shift;
	Shift = bFresh || (C.bWall && !bPriorSpring) ? Want : FMath::VInterpTo(Shift, Want, Dt, C.bWall && ((Want-Shift) | C.Normal) > 0. ? 42.f : 20.f);
	if (!bFresh && (!C.bWall || bPriorSpring)) { Shift = Before+(Shift-Before).GetClampedToMaxSize((C.Out > .05 && !C.bOver ? 320. : 210.)*Dt); }
	const auto Move = [&](const FVector& By)
	{
		const FCompactPoseBoneIndex Above = Pose.GetParentBoneIndex(Hips);
		Pose[Hips].AddToTranslation(Above.IsValid() ? GetBoneCompTransform(Pose, Above).InverseTransformVector(By) : By);
	};
	Move(Shift*W);
	CoverBarrel(Pose, Params, Kept.Barrel, bFresh, Dt);
	CoverElbows(Pose, C, Kept.Elbows, bFresh, Dt);

	FCompactPoseBoneIndex Bones[2][4] = {{FCompactPoseBoneIndex(INDEX_NONE), FCompactPoseBoneIndex(INDEX_NONE), FCompactPoseBoneIndex(INDEX_NONE), FCompactPoseBoneIndex(INDEX_NONE)},
		{FCompactPoseBoneIndex(INDEX_NONE), FCompactPoseBoneIndex(INDEX_NONE), FCompactPoseBoneIndex(INDEX_NONE), FCompactPoseBoneIndex(INDEX_NONE)}};
	static const bool bLift = FParse::Param(FCommandLine::Get(), TEXT("PriorKneeRule"));
	FVector Ankles[2];
	FQuat Soles[2], Toes[2];
	double Upper[2], Lower[2];
	for (int32 L = 0; L < 2; ++L)
	{
		FTransform Rest[2] = {FTransform::Identity, FTransform::Identity};
		for (int32 J = 0; J < 4; ++J)
		{
			Bones[L][J] = FindCompactBone(Pose, Legs[L][J]);
			if (!Bones[L][J].IsValid()) { return; }
			if (J < 2) { continue; }
			for (auto Each = Bones[L][J]; Each.IsValid(); Each = Pose.GetParentBoneIndex(Each)) { Rest[J-2] = Rest[J-2]*Pose.GetBoneContainer().GetRefPoseTransform(Each); }
		}
		const FTransform Hangs = GetBoneCompTransform(Pose, Bones[L][2]), Foot = Clip.bHas ? Clip.Foot[L] : Hangs, Ball = Clip.bHas ? Clip.Ball[L] : GetBoneCompTransform(Pose, Bones[L][3]);
		const FVector Knee = GetBoneCompTransform(Pose, Bones[L][1]).GetLocation();
		Upper[L] = FVector::Dist(GetBoneCompTransform(Pose, Bones[L][0]).GetLocation(), Knee);
		Lower[L] = FVector::Dist(Knee, Hangs.GetLocation());
		const auto& Mark = C.Feet[L];
		// (Down on a knee a foot is shuffled along, not picked up: under a hip that low there is no room for it, and the hips went up with it.)
		const double Step = C.bLow && !bLift ? FMath::Lerp(.45, 1., CoverMoved(C)) : 1.;
		const FVector Toe = Mark.Toe.GetSafeNormal2D();
		const FVector Off = Rest[1].GetLocation()-Rest[0].GetLocation();
		const FQuat Turn = FQuat::FindBetweenNormals(Off.GetSafeNormal2D(), Toe);
		const FQuat Tip((Toe^-FVector::UpVector).GetSafeNormal(), Mark.Heel);
		const FVector Pad = Mark.AtCm+Toe*Off.Size2D()+FVector::UpVector*Rest[1].GetLocation().Z;
		Ankles[L] = FMath::Lerp(Foot.GetLocation(), Pad-Tip.RotateVector(Turn.RotateVector(Off))+FVector::UpVector*(Mark.Lift*Step), W);
		Soles[L] = FQuat::Slerp(Foot.GetRotation(), Tip*Turn*Rest[0].GetRotation(), W);
		Toes[L] = FQuat::Slerp(Ball.GetRotation(), FQuat::Slerp(Turn, Tip*Turn, FMath::Clamp(Mark.Lift/6., 0., 1.))*Rest[1].GetRotation(), W);
		if (Clip.bHas)
		{
			// (Halfway between flat and up on the toes the toes come out lower than at either end.)
			const double Low = FMath::Min(Ball.GetLocation().Z, Pad.Z+Mark.Lift*Step), Toe0 = Ankles[L].Z+Soles[L].RotateVector(Foot.InverseTransformPosition(Ball.GetLocation())).Z;
			Ankles[L].Z += FMath::Clamp(Low-Toe0, 0., 14.);
		}
	}
	static const bool bPriorKnees = FParse::Param(FCommandLine::Get(), TEXT("PriorKneeRule"));
	// Down until both legs reach the floor.
	// (Upright at a tall wall, only so far for feet that are merely too far off: seen from a distance, where people are moved every few frames only, the feet
	// stayed behind a side step and the hips went down to the knees and up again, 45 cm in a quarter of a second.)
	static const bool bPriorPull = FParse::Param(FCommandLine::Get(), TEXT("PriorLegsPull"));
	double Fell = 0.;
	for (int32 Pass = 0; Pass < 4; ++Pass)
	{
		double Short = 0., Under = 0.;
		for (int32 L = 0; L < 2; ++L)
		{
			const FVector To = Ankles[L]-GetBoneCompTransform(Pose, Bones[L][0]).GetLocation();
			const double Reach = (Upper[L]+Lower[L])*.985, Flat = FMath::Min(To.Size2D(), Reach*.98);
			Short = FMath::Max(Short, -To.Z-FMath::Sqrt(Reach*Reach-Flat*Flat));
			Under = FMath::Max(Under, -To.Z-Reach);
		}
		if (!C.bLow && !bPriorPull) { Short = FMath::Min(Short, FMath::Max(Under+.5, 12.-Fell)); }
		if (Short < .05) { break; }
		Fell += Short;
		Move(FVector(0., 0., -Short));
	}
	if (!C.bLow && !bPriorPull)
	{
		for (int32 L = 0; L < 2; ++L)
		{
			const FVector To = Ankles[L]-GetBoneCompTransform(Pose, Bones[L][0]).GetLocation();
			const double Reach = (Upper[L]+Lower[L])*.985, Deep = FMath::Min(FMath::Abs(To.Z), Reach), Flat = FMath::Sqrt(FMath::Max(0., Reach*Reach-Deep*Deep)), Is = To.Size2D();
			if (Is > Flat+.5) { Ankles[L] -= FVector(To.X, To.Y, 0.)*(1.-Flat/Is); }
		}
	}
	// Whatever asked for it, the body is not thrown from one frame to the next. (Before the legs are solved, so that the feet stay where they are.)
	if (!bPriorSpring) { Move(Carry.Hips(GetBoneCompTransform(Pose, Hips).GetLocation(), Params.BodyToWorld, C.bWall ? C.Normal : FVector::ZeroVector, Dt)); }
	{
		// Sat back on the heels is as low as it goes. A head still too high or a foot too far off is no reason to sit in the floor.
		static const bool bPriorSeat = FParse::Param(FCommandLine::Get(), TEXT("PriorHipFloor"));
		const double Under = 26.-(GetBoneCompTransform(Pose, Hips).GetLocation().Z-Floor);
		if (!bPriorSeat && Under > 0.) { Move(FVector(0., 0., Under*W)); }
		if (!bPriorKnees)
		{
			// Heel against the seat is as far as a leg folds: the hips stay that much above it.
			double Lift = 0.;
			for (int32 L = 0; L < 2; ++L)
			{
				const FVector H = GetBoneCompTransform(Pose, Bones[L][0]).GetLocation();
				Lift = FMath::Max(Lift, SpaceFightHold::RoomUnder({H.X, H.Y, H.Z}, {Ankles[L].X, Ankles[L].Y, Ankles[L].Z}));
				// (And on a kerb or a slab the foot is no higher than the seat: with an ankle above the hip the knee had only up and back to go, into the ribs.)
				static const bool bPriorHigh = FParse::Param(FCommandLine::Get(), TEXT("PriorHighFoot"));
				if (!bPriorHigh) { Lift = FMath::Max(Lift, (Ankles[L].Z+10.-H.Z)*FMath::SmoothStep(4., 10., C.Feet[L].AtCm.Z-Floor)); }
			}
			Kept.Room = bFresh ? Lift : FMath::FInterpTo(Kept.Room, Lift, static_cast<double>(Dt), 14.);
			if (Kept.Room > .05) { Move(FVector(0., 0., Kept.Room*W)); }
		}
	}
	static const bool bPriorCross = FParse::Param(FCommandLine::Get(), TEXT("PriorKneesCross"));
	const FVector Trunk[2] = {Joint(TEXT("spine_02")).GetLocation(), Joint(TEXT("spine_04")).GetLocation()};
	FVector Other[2] = {FVector::ZeroVector, FVector::ZeroVector}; // the knee and the ankle of the leg that is done
	for (int32 L = 0; L < 2; ++L)
	{
		const FVector Hip = GetBoneCompTransform(Pose, Bones[L][0]).GetLocation(), Line = Ankles[L]-Hip;
		const double Far = FMath::Clamp(Line.Size(), 6., Upper[L]+Lower[L]-.5);
		const FVector Way = Line.GetSafeNormal();
		const FVector Ahead = FVector::VectorPlaneProject(FMath::Lerp(FVector(0., 1., 0.), C.Feet[L].Toe.GetSafeNormal2D(), .55), Way).GetSafeNormal(1.e-4, FVector(0., 1., 0.));
		// A knee that would go through the floor or into the wall swings aside, as little as will do, and outwards rather than in.
		const double Near = (Upper[L]*Upper[L]+Far*Far-Lower[L]*Lower[L])/(2.*Far), Bend = FMath::Sqrt(FMath::Max(0., Upper[L]*Upper[L]-Near*Near));
		if (!bPriorKnees)
		{
			const auto V = [](const FVector& P) { return SpaceBody::FV{P.X, P.Y, P.Z}; };
			SpaceFightHold::FKneeIn In;
			In.Hip = V(Hip); In.Ankle = V(Ankles[L]); In.Toe = V(C.Feet[L].Toe.GetSafeNormal2D(1.e-4, FVector(0., 1., 0.))); In.Upper = Upper[L]; In.Lower = Lower[L];
			In.Side = L; In.bLow = C.bLow; In.Belly = V(Trunk[0]); In.Chest = V(Trunk[1]); In.bTrunk = C.bLow;
			if (bFresh) { Kept.Points[L] = {}; }
			const auto Points = SpaceFightHold::KneePole(In, Kept.Points[L], Dt, [&](const SpaceBody::FV& P)
			{
				// Off the floor, out of the wall, and out of the other leg and not across it.
				const FVector Knee(P.X, P.Y, P.Z);
				double Cost = 7.*FMath::Max(0., 7.5-(Knee.Z-Floor));
				if (C.bWall && !((C.bRound() && ((Knee-C.EdgeCm) | C.Along) > 3.) || Knee.Z-Floor > C.TopCm+3.)) { Cost += 7.*FMath::Max(0., 7.5-((Knee-C.WallCm) | C.Normal)); }
				if (L == 1) { Cost += 6.*FMath::Max(0., 13.-FMath::PointDistToSegment(Knee, Other[0], Other[1]))+4.*FMath::Max(0., 15.-(Other[0].X-Knee.X)); }
				return Cost;
			});
			// (From the bend it had, as they go down to it.)
			const FVector Had = BendAlong(Hip, GetBoneCompTransform(Pose, Bones[L][1]).GetLocation(), GetBoneCompTransform(Pose, Bones[L][2]).GetLocation(), Way, Ahead);
			SolveTwoBoneLimbIK(Pose, Legs[L][0], Legs[L][1], Legs[L][2], Ankles[L], FMath::Lerp(Had, FVector(Points.X, Points.Y, Points.Z), W).GetSafeNormal(1.e-4, Ahead), 1.f);
			SetBoneCompRotation(Pose, Bones[L][2], Soles[L]);
			SetBoneCompRotation(Pose, Bones[L][3], Toes[L]);
			Other[0] = GetBoneCompTransform(Pose, Bones[L][1]).GetLocation();
			Other[1] = GetBoneCompTransform(Pose, Bones[L][2]).GetLocation();
			continue;
		}
		double Best = 0., Least = 1.e9;
		for (double Turn = -1.7; Turn <= 1.7; Turn += .04)
		{
			const FVector Side = FQuat(Way, Turn).RotateVector(Ahead), Knee = Hip+Way*Near+Side*Bend;
			double Cost = 7.*FMath::Max(0., 7.5-(Knee.Z-Floor))+7.*FMath::Abs(Turn)+((Side.X > 0.) == (L == 0) ? 0. : 3.*FMath::Abs(Side.X));
			if (C.bWall)
			{
				const bool bPast = (C.bRound() && ((Knee-C.EdgeCm) | C.Along) > 3.) || Knee.Z-Floor > C.TopCm+3.;
				if (!bPast) { Cost += 7.*FMath::Max(0., 7.5-((Knee-C.WallCm) | C.Normal)); }
			}
			// (And not into the other leg.)
			if (L == 1) { Cost += 6.*FMath::Max(0., 13.-FMath::PointDistToSegment(Knee, Other[0], Other[1])); }
			// (Nor across it: both thighs were in one another as they went down. The right knee stays to the right of the left one.)
			if (L == 1 && !bPriorCross) { Cost += 4.*FMath::Max(0., 15.-(Other[0].X-Knee.X)); }
			if (Cost < Least) { Least = Cost; Best = Turn; }
		}
		Knees[L] = bFresh ? Best : FMath::FInterpTo(Knees[L], Best, static_cast<double>(Dt), 16.);
		const FVector Pole = FQuat(Way, Knees[L]*W).RotateVector(Ahead);
		SolveTwoBoneLimbIK(Pose, Legs[L][0], Legs[L][1], Legs[L][2], Ankles[L], Pole, 1.f);
		SetBoneCompRotation(Pose, Bones[L][2], Soles[L]);
		SetBoneCompRotation(Pose, Bones[L][3], Toes[L]);
		Other[0] = GetBoneCompTransform(Pose, Bones[L][1]).GetLocation();
		Other[1] = GetBoneCompTransform(Pose, Bones[L][2]).GetLocation();
	}
}

/** (In the body's own axes: which way they face is taken care of where they turn, and a fast turn is not a jump of the chest.)
 * The trunk, the head and the holding hand, before the other hand takes hold: see FFightCarry. */
void CarryOver(FCompactPose& Pose, FFightCarry& Kept, const FSmartObjectPoseParams& Params, const double Dt)
{
	const bool bArmed = Params.bWeaponInHandR;
	const FCompactPoseBoneIndex ChestIdx = FindCompactBone(Pose, TEXT("spine_04")), HeadIdx = FindCompactBone(Pose, TEXT("head")), HandIdx = FindCompactBone(Pose, TEXT("hand_r")), ElbowIdx = FindCompactBone(Pose, TEXT("lowerarm_r")), JointIdx = FindCompactBone(Pose, TEXT("upperarm_r"));
	if (!ChestIdx.IsValid() || !HeadIdx.IsValid() || !HandIdx.IsValid() || !ElbowIdx.IsValid() || !JointIdx.IsValid()) { return; }
	const FTransform Chest = GetBoneCompTransform(Pose, ChestIdx), Head = GetBoneCompTransform(Pose, HeadIdx), Hand = GetBoneCompTransform(Pose, HandIdx);
	// (The weapon, not the hand: how it lies in the hand may change from one hold to the next, and then the hand has to turn at once.)
	const FTransform InHand = bArmed ? Params.WeaponInHandR : FTransform::Identity, Held = InHand*Hand;
	const FQuat Raw[3] = {Chest.GetRotation(), Head.GetRotation(), Held.GetRotation()};
	const FVector Palm = Held.GetLocation()-Chest.GetLocation();
	if (bArmed != Kept.bArmed) { Kept.bHas = false; Kept.bArmed = bArmed; }
	FFightCarry::FPart* Parts[3] = {&Kept.Chest, &Kept.Head, &Kept.Hand};
	const bool bCarry = Kept.bHas && Dt > 0. && Dt < .22;
	const double Scale = FMath::Clamp(Dt*30., .5, 6.);
	// (Degrees, and centimetres. More than anybody changes their pace by in a thirtieth of a second.)
	static const double Limits[3] = {4., 5.5, 8.};
	FQuat Shown[3];
	for (int32 I = 0; I < 3; ++I)
	{
		FFightCarry::FPart& Part = *Parts[I];
		if (!bCarry) { Part = {}; Kept.Turn[I] = Raw[I]; }
		else
		{
			const FQuat Due = FQuat::MakeFromRotationVector(Part.On())*Kept.Turn[I];
			Part.Go(FFightCarry::Between(Kept.RawTurn[I], Raw[I]), FFightCarry::Between(Raw[I], Due), FMath::DegreesToRadians(Limits[I])*Scale, 1.3, Dt);
		}
		Shown[I] = (FQuat::MakeFromRotationVector(Part.Off)*Raw[I]).GetNormalized();
		Part.ShownStep = FFightCarry::Between(Kept.Turn[I], Shown[I]);
		Kept.Turn[I] = Shown[I];
		Kept.RawTurn[I] = Raw[I];
	}
	if (!bCarry) { Kept.Palm = {}; Kept.ShownPalm = Palm; }
	else { Kept.Palm.Go(Palm-Kept.RawPalm, Kept.ShownPalm+Kept.Palm.On()-Palm, 2.8*Scale, 45., Dt); }
	const FVector Reach = Palm+Kept.Palm.Off;
	Kept.Palm.ShownStep = Reach-Kept.ShownPalm;
	Kept.ShownPalm = Reach;
	Kept.RawPalm = Palm;
	Kept.bHas = true;
	if (Kept.Chest.Off.IsNearlyZero(1.e-3) && Kept.Head.Off.IsNearlyZero(1.e-3) && Kept.Hand.Off.IsNearlyZero(1.e-3) && Kept.Palm.Off.IsNearlyZero(.02)) { return; }
	const FVector Bend = Kept.Chest.Off/3.;
	for (const TCHAR* Name : {TEXT("spine_02"), TEXT("spine_03"), TEXT("spine_04")}) { ApplyCompSpaceDeltaRotation(Pose, Name, FQuat::MakeFromRotationVector(Bend)); }
	SetBoneCompRotation(Pose, HeadIdx, Shown[1]);
	if (!bArmed) { return; }
	const FVector Joint = GetBoneCompTransform(Pose, JointIdx).GetLocation(), Elbow = GetBoneCompTransform(Pose, ElbowIdx).GetLocation();
	const FTransform Goes = InHand.Inverse()*FTransform(Shown[2], GetBoneCompTransform(Pose, ChestIdx).GetLocation()+Reach);
	const FVector Wrist = Goes.GetLocation();
	const FVector Pole = FVector::VectorPlaneProject(Elbow-Joint, (Wrist-Joint).GetSafeNormal()).GetSafeNormal(1.e-4, FVector(-.4, -.3, -.85).GetSafeNormal());
	SolveTwoBoneLimbIK(Pose, FName(TEXT("upperarm_r")), FName(TEXT("lowerarm_r")), FName(TEXT("hand_r")), Wrist, Pole, 1.f);
	SetBoneCompRotation(Pose, HandIdx, Goes.GetRotation());
}
