// Somebody shot down where they stand, filmed from one place. Part of SpaceCrewTake.cpp.

void FSpaceCrewTake::StepFall(const int32 Id, ASpaceNpc& Who, ACameraActor& Camera, const FString& ShotDir, const double Time, const double Duration)
{
	USkeletalMeshComponent* Body = Who.BodyMesh();
	if (!Body) { return; }
	const auto At = [Body](const TCHAR* Bone) { return Body->GetSocketLocation(Bone); };
	if (!bShot)
	{
		FallUp = Who.GetActorUpVector();
		FallFloor = FVector::DotProduct(Who.FloorPoint(), FallUp);
		FallHips = At(TEXT("pelvis"));
		const FVector Fwd = Who.GetActorForwardVector(), Side = FVector::CrossProduct(FallUp, Fwd);
		if (FallEye.IsZero())
		{
			// From wherever nothing stands between, bystanders included: at head, hips and floor, and room for them to fall in.
			double Best = -1.e9;
			FCollisionQueryParams Query(TEXT("FallShot"), true, &Who);
			FCollisionObjectQueryParams Anything(FCollisionObjectQueryParams::AllObjects);
			for (int32 Step = 0; Step < 24; ++Step)
			{
				const double Angle = Step*UE_DOUBLE_TWO_PI/24.;
				const FVector Eye = FallHips + (Fwd*FMath::Cos(Angle) + Side*FMath::Sin(Angle))*(Id == 760 ? 330. : 400.) + FallUp*(Id == 760 ? 215. : 135.); // over the tables, some of which stop no ray
				double Score = .4*FMath::Cos(Angle) + .3*FMath::Abs(FMath::Sin(Angle));
				for (const FVector& Seen : {FallHips, FallHips + FallUp*60., FallHips - FallUp*70., FallHips + Fwd*70. - FallUp*60., FallHips - Fwd*70. - FallUp*60.})
				{
					FHitResult Met;
					if (Who.GetWorld()->LineTraceSingleByObjectType(Met, Eye, Seen, Anything, Query)) { Score -= 1.; }
				}
				if (Score > Best) { Best = Score; FallEye = Eye; }
			}
		}
	}
	FallHips = FMath::Lerp(FallHips, At(TEXT("pelvis")), .08);
	const FVector Look = FallHips - FallUp*18.;
	Camera.SetActorLocationAndRotation(FallEye, FRotationMatrix::MakeFromXZ(Look - FallEye, FallUp).Rotator());
	Camera.GetCameraComponent()->SetFieldOfView(44.f);
	if (Time > .8 && !bShot)
	{
		bShot = true;
		const FVector Fwd = Who.GetActorForwardVector();
		Who.TakeHit(1000., At(TEXT("spine_04")) + (Id == 761 ? -Fwd : Fwd)*30., nullptr);
	}
	Still(Id, ShotDir, Time, Duration/16.);
	if (!bShot) { return; }
	if (Csv.IsEmpty()) { Csv = TEXT("time,pelvis,head,lowest,lowest_bone,fastest\n"); }
	static const TCHAR* Bones[] = {TEXT("pelvis"), TEXT("head"), TEXT("spine_04"), TEXT("hand_l"), TEXT("hand_r"), TEXT("lowerarm_l"), TEXT("lowerarm_r"),
		TEXT("calf_l"), TEXT("calf_r"), TEXT("foot_l"), TEXT("foot_r"), TEXT("ball_l"), TEXT("ball_r")};
	// (The longer of the last two steps of the world: a frame spent writing a picture is made up in the one after.)
	const double Step = Who.GetWorld()->GetDeltaSeconds(), Dt = FMath::Max(Step, LastStep);
	LastStep = Step;
	double Lowest = 1.e9, Fastest = 0.;
	const TCHAR* Which = TEXT("");
	for (const TCHAR* Bone : Bones)
	{
		const FVector Now = At(Bone);
		const double Height = FVector::DotProduct(Now, FallUp) - FallFloor;
		if (Height < Lowest) { Lowest = Height; Which = Bone; }
		if (const FVector* Was = Last.Find(Bone); Was && Dt > .004) { Fastest = FMath::Max(Fastest, FVector::Dist(*Was, Now)/Dt); }
		Last.Add(Bone, Now);
	}
	LastTime = Time;
	Jump = FMath::Max(Jump, Fastest);
	LowFoot = FMath::Min(LowFoot, Lowest);
	HighHand = FVector::DotProduct(At(TEXT("pelvis")), FallUp) - FallFloor;
	Csv += FString::Printf(TEXT("%.3f,%.1f,%.1f,%.1f,%s,%.0f\n"), Time, HighHand, FVector::DotProduct(At(TEXT("head")), FallUp) - FallFloor, Lowest, Which, Fastest);
}
