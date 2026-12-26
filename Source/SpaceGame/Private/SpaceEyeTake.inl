// Eyes from 60 cm: in the sun, in the shade and by the lamps of a cabin, near cast and crowd, with one suspect at a time
// switched off for the reflections that are missing on the ball, and a mirror ball that shows what a ray off it finds.
namespace
{
	enum class EEyeTrial : uint8 { None, NoLashes, NoShell, NoTear, NoHair, Ball, Outward, Away, Figure, Crown, Face };
	struct FEyeShot { const TCHAR* Name; int32 Who; bool bShade; EEyeTrial Trial; const TCHAR* Switch; };
	// (Row of the skins' stage: 0-3 fair to dark on the pad, 4-7 the same in the cabin.)
	const FEyeShot EyeShots[] = {
		{TEXT("sun"), 0, false, EEyeTrial::None, nullptr},
		{TEXT("shade"), 0, true, EEyeTrial::None, nullptr},
		{TEXT("lamp"), 5, true, EEyeTrial::None, nullptr},
		// (Against the sun: a hard line crossed the hair where the skull ends behind it.)
		{TEXT("crown"), 0, false, EEyeTrial::Crown, nullptr},
		// Whole faces from the same place, as one sees them in a talk: pores, brows, lashes. The third is one of those who had no pores.
		{TEXT("face_sun"), 2, false, EEyeTrial::Face, nullptr},
		{TEXT("face_shade"), 2, true, EEyeTrial::Face, nullptr},
		{TEXT("face_crowd"), 1, false, EEyeTrial::Face, nullptr},
		{TEXT("face_dark"), 3, false, EEyeTrial::Face, nullptr}};
	FString EyeSwitchWas;

	void ShowFaceParts(AActor& Who, const TCHAR* Part, const bool bShow)
	{
		TInlineComponentArray<USkeletalMeshComponent*> Meshes(&Who);
		int32 Turned = 0;
		for (USkeletalMeshComponent* Mesh : Meshes)
		{
			const TArray<FName> Slots = Mesh->GetMaterialSlotNames();
			for (int32 Slot = 0; Slot < Slots.Num(); ++Slot)
			{
				if (!(Slots[Slot].ToString()+TEXT(" ")+GetNameSafe(Mesh->GetMaterial(Slot))).Contains(Part)) { continue; }
				for (int32 Lod = 0; Lod < Mesh->GetNumLODs(); ++Lod) { Mesh->ShowMaterialSection(Slot, INDEX_NONE, bShow, Lod); }
				++Turned;
			}
		}
		if (!bShow) { UE_LOG(LogTemp, Display, TEXT("[eyes] %d slots of %s off"), Turned, Part); }
	}

	void TryEyes(const FEyeShot& Shot, AActor* Who, const bool bOn)
	{
		if (Shot.Switch)
		{
			IConsoleVariable* Var = IConsoleManager::Get().FindConsoleVariable(Shot.Switch);
			if (!Var) { UE_LOG(LogTemp, Warning, TEXT("[eyes] no switch %s"), Shot.Switch); }
			else if (bOn) { EyeSwitchWas = Var->GetString(); Var->Set(TEXT("0"), ECVF_SetByConsole); }
			else { Var->Set(*EyeSwitchWas, ECVF_SetByConsole); }
		}
		if (!Who) { return; }
		if (Shot.Trial == EEyeTrial::NoLashes) { ShowFaceParts(*Who, TEXT("lash"), !bOn); }
		if (Shot.Trial == EEyeTrial::NoShell) { ShowFaceParts(*Who, TEXT("eyeshell"), !bOn); }
		if (Shot.Trial == EEyeTrial::NoTear) { ShowFaceParts(*Who, TEXT("lacrimal"), !bOn); ShowFaceParts(*Who, TEXT("eyeEdge"), !bOn); }
		if (Shot.Trial == EEyeTrial::NoHair)
		{
			TInlineComponentArray<UPrimitiveComponent*> Parts(Who);
			for (UPrimitiveComponent* Part : Parts) { if (Part->GetClass()->GetName().Contains(TEXT("Groom"))) { Part->SetVisibility(!bOn); } }
		}
	}

	FVector EyesOf(const ASpaceNpc& Who, const FVector& Up)
	{
		// (Bones that have not been posed yet lie in the middle of the planet. The camera went there once, and nobody was dressed again that far away.)
		const FVector Standing = Who.FloorPoint()+Up*160.;
		const auto Near = [&Standing](const FVector& At) { return FVector::DistSquared(At, Standing) < 200.*200.; };
		TInlineComponentArray<const USkeletalMeshComponent*> Meshes(&Who);
		for (const USkeletalMeshComponent* Mesh : Meshes)
		{
			if (Mesh->GetBoneIndex(TEXT("FACIAL_L_Eye")) == INDEX_NONE || Mesh->GetBoneIndex(TEXT("FACIAL_R_Eye")) == INDEX_NONE) { continue; }
			const FVector Between = (Mesh->GetBoneLocation(TEXT("FACIAL_L_Eye"))+Mesh->GetBoneLocation(TEXT("FACIAL_R_Eye")))*.5;
			if (Near(Between)) { return Between; }
		}
		const USkeletalMeshComponent* Body = Who.FindComponentByClass<USkeletalMeshComponent>();
		return Body && Body->GetBoneIndex(TEXT("head")) != INDEX_NONE && Near(Body->GetBoneLocation(TEXT("head"))) ? Body->GetBoneLocation(TEXT("head"))+Up*2.5 : Standing;
	}
}

void FSpaceLookTake::StepEyes(ACameraActor& Camera, const FString& ShotDir, const double Time, const double Duration)
{
	constexpr int32 Count = UE_ARRAY_COUNT(EyeShots);
	const double Span = (Duration-Begun)/Count;
	for (const auto& Who : Row) { if (Who.IsValid()) { Who->HoldForTake(false, true); } }
	// Two rounds were lost to stones, so the first picture waits until lens and sun both have a free way to the face. Else everybody moves on.
	if (!bPlaced && Time > 0.)
	{
		if (Time < NextTry) { return; }
		NextTry = Time+.4;
		const ASpaceNpc* First = Row.IsEmpty() ? nullptr : Row[0].Get();
		FCollisionQueryParams Params(NAME_None, true);
		for (const auto& Each : Row) { if (Each.IsValid()) { Params.AddIgnoredActor(Each.Get()); } }
		const UWorld* World = Camera.GetWorld();
		FHitResult Lens, Sun;
		const FVector Eyes = First ? EyesOf(*First, Up) : Middle;
		const bool bLens = World->LineTraceSingleByChannel(Lens, Eyes+Ahead*150., Eyes, ECC_Visibility, Params), bSun = World->LineTraceSingleByChannel(Sun, Eyes+ToSun*30000., Eyes, ECC_Visibility, Params);
		const bool bStands = First && FMath::Abs((Eyes-Middle)|Up) < 260.;
		if (!First || (!bLens && !bSun && bStands) || Moves >= 24)
		{
			bPlaced = true; Begun = Time;
			UE_LOG(LogTemp, Display, TEXT("[eyes] stand free after %d moves: lens %s, sun %s, eyes %.0f cm over the pad"), Moves, bLens ? TEXT("BLOCKED") : TEXT("free"), bSun ? TEXT("BLOCKED") : TEXT("free"), (Eyes-Middle)|Up);
		}
		else
		{
			UE_LOG(LogTemp, Display, TEXT("[eyes] move on: lens %s, sun %s"), bLens ? *GetNameSafe(Lens.GetActor()) : TEXT("free"), bSun ? *GetNameSafe(Sun.GetActor()) : TEXT("free"));
			const FVector Step = Side*(Moves%2 ? -1. : 1.)*180.*(1+Moves);
			Middle += Step; ++Moves;
			for (int32 Index = 0; Index < FMath::Min(Row.Num(), 4); ++Index)
			{
				ASpaceNpc* Who = Row[Index].Get();
				if (!Who) { continue; }
				const FVector Spot = Who->FloorPoint()+Step;
				FHitResult Hit;
				Who->Place(World->LineTraceSingleByChannel(Hit, Spot+Up*160., Spot-Up*260., ECC_WorldStatic, Params) ? FVector(Hit.ImpactPoint) : Spot, Ahead);
			}
			if (AStaticMeshActor* Board = Guests.IsEmpty() ? nullptr : Guests.Last().Get()) { Board->AddActorWorldOffset(Step); }
			return;
		}
	}
	const double Since = FMath::Max(Time-Begun, 0.);
	const auto Person = [&](const int32 Which) -> ASpaceNpc* { return Row.IsValidIndex(Which) ? Row[Which].Get() : nullptr; };
	const int32 Want = Time <= 0. ? 0 : Stills >= Count ? Count : FMath::Clamp(static_cast<int32>(Since/Span), 0, Count-1);
	if (Want != Trial)
	{
		if (Trial >= 0 && Trial < Count) { TryEyes(EyeShots[Trial], Person(EyeShots[Trial].Who), false); }
		if (Want < Count) { TryEyes(EyeShots[Want], Person(EyeShots[Want].Who), true); }
		Trial = Want;
	}
	const FEyeShot& Shot = EyeShots[FMath::Min(Want, Count-1)];
	// (The board against the sun came last.)
	if (AStaticMeshActor* Board = Guests.IsEmpty() ? nullptr : Guests.Last().Get()) { Board->GetStaticMeshComponent()->SetCastHiddenShadow(Shot.bShade && Shot.Who < 4); }
	if (!Mirror.IsValid())
	{
		if (AStaticMeshActor* Made = Camera.GetWorld()->SpawnActor<AStaticMeshActor>())
		{
			Made->SetMobility(EComponentMobility::Movable);
			UStaticMeshComponent* Ball = Made->GetStaticMeshComponent();
			Ball->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere")));
			if (UMaterialInterface* Base = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Planet/M_Prop.M_Prop")))
			{
				UMaterialInstanceDynamic* Silver = UMaterialInstanceDynamic::Create(Base, Ball);
				Silver->SetVectorParameterValue(TEXT("Color"), FLinearColor(.9f, .9f, .9f));
				Silver->SetVectorParameterValue(TEXT("Glow"), FLinearColor::Black);
				Silver->SetScalarParameterValue(TEXT("Metallic"), 1.f);
				Silver->SetScalarParameterValue(TEXT("Roughness"), .02f);
				Ball->SetMaterial(0, Silver);
			}
			Ball->SetCastShadow(false);
			Made->SetActorEnableCollision(false);
			Made->SetActorScale3D(FVector(.06));
			Mirror = Made;
		}
	}
	const ASpaceNpc* Who = Person(Shot.Who);
	const bool bBall = Shot.Trial == EEyeTrial::Ball, bOutward = Shot.Trial == EEyeTrial::Outward, bFigure = Shot.Trial == EEyeTrial::Figure, bAway = bFigure || Shot.Trial == EEyeTrial::Away;
	for (int32 Index = 0; Index < Doubles.Num(); ++Index) { if (Doubles[Index].IsValid()) { Doubles[Index]->SetActorHiddenInGame(!bFigure || Index != Shot.Who); } }
	for (int32 Index = 0; Index < Row.Num(); ++Index) { if (Row[Index].IsValid()) { Row[Index]->SetActorHiddenInGame(bFigure && Index == Shot.Who); } }
	if (Mirror.IsValid()) { Mirror->SetActorHiddenInGame(!bBall); }
	if (Who)
	{
		const FVector Eyes = EyesOf(*Who, Up), Out = Who->GetActorForwardVector(), Across = Up^Out;
		if (Mirror.IsValid()) { Mirror->SetActorLocation(Eyes+Across*11.+Out*6.); }
		const FVector Lens = bOutward ? Eyes+Out*12. : Eyes+Out*(bAway ? 1500. : 60.)+Up*(bAway ? 10. : 1.), Look = bOutward ? Lens+Out*100. : Eyes+Across*(bBall ? 4. : 0.)-Up*(Shot.Trial == EEyeTrial::Face ? 2.5 : 0.);
		Camera.SetActorLocationAndRotation(Lens, FRotationMatrix::MakeFromXZ(Look-Lens, Up).Rotator());
		if (Shot.Trial == EEyeTrial::Crown)
		{
			// From the side the sun does not reach, level with the brow.
			FVector Sun = Out;
			for (TObjectIterator<UDirectionalLightComponent> It; It; ++It) { if (It->GetWorld() == Camera.GetWorld() && It->IsVisible()) { Sun = It->GetComponentTransform().GetUnitAxis(EAxis::X); break; } }
			const FVector Away = FVector::VectorPlaneProject(Sun, Up).GetSafeNormal(), Crown = Eyes+Up*6.;
			Camera.SetActorLocationAndRotation(Crown+Away*85., FRotationMatrix::MakeFromXZ(-Away, Up).Rotator());
		}
		Camera.GetCameraComponent()->SetFieldOfView(Shot.Trial == EEyeTrial::Crown ? 27.f : Shot.Trial == EEyeTrial::Face ? 38.f : bAway ? 1.6f : bOutward ? 100.f : bBall ? 26.f : 14.f);
	}
	if (bPlaced && Stills < Count && Since >= (Stills+.85)*Span)
	{
		IFileManager::Get().MakeDirectory(*ShotDir, true);
		// (Once a whole round showed the inside of a rock.)
		FHitResult Hit;
		if (Who && Shot.Trial != EEyeTrial::Outward)
		{
			FCollisionQueryParams Params(NAME_None, true);
			for (const auto& Each : Row) { if (Each.IsValid()) { Params.AddIgnoredActor(Each.Get()); } }
			const FVector Eyes = EyesOf(*Who, Up);
			if (Camera.GetWorld()->LineTraceSingleByChannel(Hit, Camera.GetActorLocation(), Eyes, ECC_Visibility, Params)) { UE_LOG(LogTemp, Warning, TEXT("[eyes] %s: %s stands before the face"), EyeShots[Stills].Name, *GetNameSafe(Hit.GetActor())); }
			UE_LOG(LogTemp, Display, TEXT("[eyes] %s: eyes %.0f cm above the pad"), EyeShots[Stills].Name, FVector::DotProduct(Eyes-Middle, Up));
			// (One close face had no brows and no stubble, with the hair in place: what does it wear at that moment?)
			TInlineComponentArray<UGroomComponent*> Grooms(Who);
			for (const UGroomComponent* Groom : Grooms) { UE_LOG(LogTemp, Display, TEXT("[eyes]   %s %s %s level %d"), *GetNameSafe(Groom->GroomAsset), Groom->IsVisible() ? TEXT("shown") : TEXT("HIDDEN"), Groom->bUseCards ? TEXT("cards") : TEXT("single hairs"), Groom->GetForcedLOD()); }
		}
		FScreenshotRequest::RequestScreenshot(ShotDir/FString::Printf(TEXT("look_902_%02d_%s.png"), Stills, EyeShots[Stills].Name), false, false);
		++Stills;
	}
}
