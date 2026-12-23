// A weapon goes no further round than the shoulders that hold it. Part of SpaceAnimInstance.cpp's pose proxy, before AimWeapon is called.
// The line of aim follows whoever they are after at once, and the body turns after it: with that somebody behind them, the rifle and the
// whole of the holding arm went straight through the chest.

struct FAimKeep
{
	FVector World = FVector::ZeroVector; // where the barrel was sent last, in the world
	double Twist = 0.;                   // how far the back is turned for it, radians, to the left
	int32 Side = 0;                      // which way round it is held when they are nearly behind
	bool bHas = false;
};

/** Turns the back towards the mark, keeps the aim within what the arms can do from there, takes the muzzle out of the way when that is not
 * enough, and lets it swing no faster than somebody can swing it. */
void KeepAim(FCompactPose& Pose, FSmartObjectPoseParams& Params, FAimKeep& Kept, const double Dt)
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorFightAim"));
	const FCompactPoseBoneIndex LeftIdx = FindCompactBone(Pose, TEXT("upperarm_l")), RightIdx = FindCompactBone(Pose, TEXT("upperarm_r"));
	const FVector Mark = Params.AimComp.GetSafeNormal();
	if (bPrior || !LeftIdx.IsValid() || !RightIdx.IsValid() || Mark.IsZero()) { Kept.bHas = false; Kept.Twist = 0.; return; }
	constexpr double Pi2 = 2.*UE_DOUBLE_PI;
	FVector Left, Front;
	const auto Look = [&]()
	{
		Left = (GetBoneCompTransform(Pose, LeftIdx).GetLocation()-GetBoneCompTransform(Pose, RightIdx).GetLocation()).GetSafeNormal2D(1.e-4, FVector(1., 0., 0.));
		Front = (FVector::UpVector^Left).GetSafeNormal();
	};
	// (By what the arms can do, measured on recorded fights: a rifle at the shoulder goes 75 degrees round to the left before the holding arm is in the
	// ribs, a pistol held out goes 35. From there on it is the back that turns, and then the feet.)
	static const bool bPriorReach = FParse::Param(FCommandLine::Get(), TEXT("PriorPistolReach"));
	const bool bShort = !Params.bWeaponShouldered && !bPriorReach;
	const double EasyLeft = bShort ? 24. : 58., EasyRight = bShort ? 34. : 18., FarLeft = bShort ? 38. : 78., FarRight = bShort ? 52. : 38.;
	const auto Round = [&](const FVector& Way) { return FMath::Atan2(Way | Left, Way | Front); };
	Look();
	// (Reaching round an end or over the top with the arms alone, they may point where they like.)
	// (Once. The body turns for that as well now, and no arm goes through a chest for it.)
	static const bool bPriorBlindTurn = FParse::Param(FCommandLine::Get(), TEXT("PriorBlindTurn"));
	const double Free = bPriorBlindTurn ? FMath::SmoothStep(.05, .5, Params.Cover.Blind)*Params.Cover.Weight : 0., Rad = UE_DOUBLE_PI/180.;
	const double Flat = FMath::SmoothStep(.25, .5, Mark.Size2D());
	double Off = Round(Mark);
	if (Kept.Side > 0 && Off < -115.*Rad) { Off += Pi2; }
	else if (Kept.Side < 0 && Off > 115.*Rad) { Off -= Pi2; }
	Kept.Side = FMath::Abs(Off) > 60.*Rad ? (Off > 0. ? 1 : -1) : 0;
	{
		// (With the back to a wall there is nowhere for the shoulders to turn to.)
		const double Able = Flat*(1.-Free)*(1.-.8*Params.Cover.Weight*(1.-Params.Cover.Out));
		const double Want = FMath::Clamp(Off > EasyLeft*Rad ? Off-EasyLeft*Rad : Off < -EasyRight*Rad ? Off+EasyRight*Rad : 0., -42.*Rad, 42.*Rad)*Able;
		Kept.Twist = Kept.bHas ? FMath::FInterpConstantTo(Kept.Twist, FMath::Lerp(Kept.Twist, Want, FMath::Min(1., Dt*9.)), Dt, 4.2) : Want;
	}
	if (FMath::Abs(Kept.Twist) > .002)
	{
		const FVector Axis = (Front^Left).GetSafeNormal();
		static const TCHAR* Back[] = {TEXT("spine_01"), TEXT("spine_02"), TEXT("spine_03"), TEXT("spine_04")};
		static const double Shares[] = {.20, .28, .30, .22};
		for (int32 I = 0; I < 4; ++I) { ApplyCompSpaceDeltaRotation(Pose, Back[I], FQuat(Axis, Kept.Twist*Shares[I])); }
		Off -= Kept.Twist;
		Look();
	}
	const double MostLeft = FMath::Lerp(FarLeft, 180., Free)*Rad, MostRight = -FMath::Lerp(FarRight, 180., Free)*Rad;
	const auto Within = [&](const FVector& Way, const double At, const double Slack)
	{
		const double To = FMath::Clamp(At, MostRight-Slack, MostLeft+Slack);
		return To == At ? Way : (Front*FMath::Cos(To)+Left*FMath::Sin(To))*Way.Size2D()+FVector::UpVector*Way.Z;
	};
	FVector Aim = Mark;
	if (Flat > 0.)
	{
		const double Over = FMath::Max3(0., Off-MostLeft, MostRight-Off);
		Aim = Within(Mark, Off, 0.);
		// Too far round to be brought to bear: down past the leg, or up behind something low, until the body has come round.
		const double Aside = FMath::SmoothStep(14.*Rad, 60.*Rad, Over)*Flat;
		if (Aside > 0.)
		{
			const FVector Clear = Aim.GetSafeNormal2D()*.62+FVector::UpVector*(Params.Cover.bLow && Params.Cover.Weight > .4 ? .78 : -.78);
			Aim = FMath::Lerp(Aim, Clear, Aside).GetSafeNormal(1.e-4, Clear);
		}
	}
	const FQuat Frame = Params.BodyToWorld.GetRotation();
	if (Kept.bHas && Dt > 0.)
	{
		const FVector Was = Frame.UnrotateVector(Kept.World);
		const double Gap = FMath::Acos(FMath::Clamp(Was | Aim, -1., 1.)), Most = 285.*Rad*Dt;
		if (Gap > Most)
		{
			Aim = FQuat::Slerp(FQuat::Identity, FQuat::FindBetweenNormals(Was, Aim), Most/Gap).RotateVector(Was).GetSafeNormal();
			// (Whatever the hurry, not through themselves.)
			if (Aim.Size2D() > .3) { Aim = Within(Aim, Round(Aim), 8.*Rad); }
		}
	}
	Kept.World = Frame.RotateVector(Aim);
	Kept.bHas = true;
	Params.AimComp = Aim;
}
