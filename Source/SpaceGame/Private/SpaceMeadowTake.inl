// Two views of the same route on actual unstamped foothill pasture.
// A moving camera and an active material instance are insufficient alone.
// Require the capsule to travel and real clumps at foot height.
struct FMeadowTake
{
	FVector StartCm = FVector::ZeroVector;
	FVector Heading = FVector::ForwardVector;
	FVector Offset = FVector::ZeroVector;
	double LoadedSec = 0.;
	double Peak = 0.;
	int32 Frames = 0;

	void Walk(ASpaceCharacter& By, ACameraActor& Lens, bool bSide, double T, double Dt, double Pressure)
	{
		const FVector Up = By.GetActorUpVector();
		const FVector Here = By.GetActorLocation();
		const FVector Feet = Here - By.GetCapsuleComponent()->GetScaledCapsuleHalfHeight()*Up;
		if (!Frames)
		{
			StartCm = Here;
			Heading = FVector::VectorPlaneProject(By.LookDirection(),Up).GetSafeNormal();
		}
		++Frames;
		if (Pressure < -.04) { LoadedSec += Dt; }
		Peak = FMath::Max(Peak,-Pressure);
		ASpaceCharacter::FCommands Walk;
		Walk.bWalk = T < 2.2 || T > 4.65;
		Walk.Forward = T < 5.42 ? 1. : 0.;
		By.Script = Walk;
		if (bSide)
		{
			const FVector Side = Up.Cross(Heading).GetSafeNormal();
			// Settle once the foot stops. Leaves remain visible as they
			// recover under the boot instead of cutting at the last step.
			const FVector Goal = (124.-213.*FMath::SmoothStep(.2,4.9,T))*Heading +
				(264.-122.*FMath::SmoothStep(2.,5.3,T))*Side + Up*(123.-43.*FMath::SmoothStep(1.2,5.3,T));
			Offset = Frames == 1 ? Goal : FMath::Lerp(Offset,Goal,1.-FMath::Exp(-Dt*6.));
			const FVector Eye = Feet+Offset;
			const FVector Aim = Feet + 13.*Heading + Up*(80.-47.*FMath::SmoothStep(1.,4.88,T));
			Lens.SetActorLocationAndRotation(Eye,FRotationMatrix::MakeFromXZ(Aim-Eye,Up).ToQuat());
			Lens.GetCameraComponent()->SetFieldOfView(59.f);
		}
	}

	bool Report(ASpaceCharacter& By, APlanetActor& Terrain, FString& Note) const
	{
		By.Script = ASpaceCharacter::FCommands();
		const FVector Up = By.GetActorUpVector();
		const FVector Feet = By.GetActorLocation() - Up * By.GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
		const double Travel = (By.GetActorLocation()-StartCm).Dot(Heading);
		TInlineComponentArray<UHierarchicalInstancedStaticMeshComponent*> Cells;
		Terrain.GetComponents<UHierarchicalInstancedStaticMeshComponent>(Cells);
		int32 Near = 0;
		for (auto* Plants : Cells)
		{
			if (Plants && Plants->IsVisible() && Plants->bEvaluateWorldPositionOffset &&
				Plants->NumCustomDataFloats == 4 && Plants->Bounds.GetBox().ComputeSquaredDistanceToPoint(Feet) < 240.*240.)
			{
				Near += Plants->GetInstancesOverlappingSphere(Feet,128.f,true).Num();
			}
		}
		const double Hover = Terrain.HeightAboveGroundM(Feet)*100.;
		Note += FString::Printf(TEXT(" travel=%.1f m base=%.1f cm clumps=%d loading=%.2fs peak=%.2f frames=%d"),
			Travel*.01, Hover, Near, LoadedSec, Peak, Frames);
		const bool bControl = FParse::Param(FCommandLine::Get(),TEXT("NoGroundPressure"));
		const bool bReact = bControl ? Peak == 0. : Peak > .55 && LoadedSec > 3.6;
		return bReact && Near > 0 && Frames > 45 && Travel > 530. && FMath::Abs(Hover) < 22. &&
			By.GetCharacterMovement()->IsMovingOnGround();
	}
};
