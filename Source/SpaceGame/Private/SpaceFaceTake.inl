// One face close up at night under a hard lamp, with one suspect for the dark sockets switched off at a time.
namespace
{
	struct FFaceTrial { const TCHAR* Name; const TCHAR* Switch; const TCHAR* Off; const TCHAR* On; };
	const FFaceTrial FaceTrials[] = {
		{TEXT("as it is"), nullptr, nullptr, nullptr},
		{TEXT("no contact shadows"), TEXT("r.ContactShadows"), TEXT("0"), TEXT("1")},
		{TEXT("lashes cast nothing"), nullptr, nullptr, nullptr},
		{TEXT("no lashes"), nullptr, nullptr, nullptr},
		{TEXT("no eye shell"), nullptr, nullptr, nullptr},
		{TEXT("lamp casts nothing"), nullptr, nullptr, nullptr},
		{TEXT("no scattering in the skin"), TEXT("r.SSS.Scale"), TEXT("0"), TEXT("1")},
		{TEXT("no hair at all"), nullptr, nullptr, nullptr},
	};
	// (-HairTrials: hair is dark over a dark scalp and pale over anything bright. Which light does it?)
	const FFaceTrial HairTrials[] = {
		{TEXT("as it is"), nullptr, nullptr, nullptr},
		{TEXT("no first highlight"), TEXT("r.HairStrands.Components.R"), TEXT("0"), TEXT("1")},
		{TEXT("no light through strands"), TEXT("r.HairStrands.Components.TT"), TEXT("0"), TEXT("1")},
		{TEXT("no second highlight"), TEXT("r.HairStrands.Components.TRT"), TEXT("0"), TEXT("1")},
		{TEXT("no global scattering"), TEXT("r.HairStrands.Components.GlobalScattering"), TEXT("0"), TEXT("1")},
		{TEXT("lamp off"), nullptr, nullptr, nullptr},
		{TEXT("no sky light on hair"), TEXT("r.HairStrands.SkyLighting"), TEXT("0"), TEXT("1")},
		{TEXT("no many-light sampling"), TEXT("r.MegaLights.HairStrands"), TEXT("0"), TEXT("1")},
	};
	// (-HairTrials=2: the first round blamed the first highlight and cleared the lamp and the strands' own sky light.)
	const FFaceTrial HairRoutes[] = {
		{TEXT("as it is"), nullptr, nullptr, nullptr},
		{TEXT("no bounced light"), TEXT("r.Lumen.DiffuseIndirect.Allow"), TEXT("0"), TEXT("1")},
		{TEXT("no sun or moon"), TEXT("ShowFlag.DirectionalLights"), TEXT("0"), TEXT("2")},
		{TEXT("no strips"), TEXT("ShowFlag.RectLights"), TEXT("0"), TEXT("2")},
		{TEXT("no points"), TEXT("ShowFlag.PointLights"), TEXT("0"), TEXT("2")},
		{TEXT("no spots"), TEXT("ShowFlag.SpotLights"), TEXT("0"), TEXT("2")},
		{TEXT("no strands"), TEXT("r.HairStrands.Strands"), TEXT("0"), TEXT("1")},
		{TEXT("no cards"), TEXT("r.HairStrands.Cards"), TEXT("0"), TEXT("1")},
	};
	// (-HairTrials=3: no light on its own does it, so it is the strands' own answer to light. These are the numbers the
	// hair materials really have; "Specular", which the game used to turn down, is in none of them.)
	const FFaceTrial HairDials[] = {
		{TEXT("as it is"), nullptr, nullptr, nullptr},
		{TEXT("RIntensity"), nullptr, nullptr, nullptr},
		{TEXT("Intensity"), nullptr, nullptr, nullptr},
		{TEXT("Spec0 Spec1"), nullptr, nullptr, nullptr},
		{TEXT("SpecEdge SpecFront"), nullptr, nullptr, nullptr},
		{TEXT("TRTIntensity Desat"), nullptr, nullptr, nullptr},
		{TEXT("MelaninVariationFine MelaninVariationRough WhiteMelaninVariation"), nullptr, nullptr, nullptr},
		{TEXT("RIntensity Intensity Spec0 Spec1 SpecEdge SpecFront"), nullptr, nullptr, nullptr},
	};
	void TurnHairDials(AActor& Who, const FString& Names, const bool bBack)
	{
		static TMap<TPair<FObjectKey, FName>, float> Before;
		TArray<FString> Dials; Names.ParseIntoArrayWS(Dials);
		TInlineComponentArray<UPrimitiveComponent*> Parts(&Who);
		int32 Turned = 0;
		for (UPrimitiveComponent* Part : Parts)
		{
			if (!Part->GetClass()->GetName().Contains(TEXT("Groom"))) { continue; }
			for (int32 Slot = 0; Slot < Part->GetNumMaterials(); ++Slot)
			{
				auto* Mat = Cast<UMaterialInstanceDynamic>(Part->GetMaterial(Slot));
				if (!Mat) { continue; }
				for (const FString& Dial : Dials)
				{
					const FName Name(*Dial);
					float Value = 0.f;
					if (!Mat->GetScalarParameterValue(FMaterialParameterInfo(Name), Value)) { continue; }
					const TPair<FObjectKey, FName> Key(Mat, Name);
					if (!bBack) { Before.Add(Key, Value); Mat->SetScalarParameterValue(Name, 0.f); ++Turned; }
					else if (const float* Was = Before.Find(Key)) { Mat->SetScalarParameterValue(Name, *Was); }
				}
			}
		}
		if (!bBack) { UE_LOG(LogTemp, Display, TEXT("[faces] turned %d dials to nothing: %s"), Turned, *Names); }
	}
	static_assert(UE_ARRAY_COUNT(HairDials) == UE_ARRAY_COUNT(FaceTrials) && UE_ARRAY_COUNT(HairTrials) == UE_ARRAY_COUNT(FaceTrials) && UE_ARRAY_COUNT(HairRoutes) == UE_ARRAY_COUNT(FaceTrials));
}

void FSpaceCrewTake::StepFace(const int32 Id, ASpaceNpc& Who, ACameraActor& Camera, const FString& ShotDir, const double Time, const double Duration)
{
	Who.HoldForTake(false, true);
	const USkeletalMeshComponent* Body = Who.BodyMesh();
	if (!Body) { return; }
	const FVector Up = Who.GetActorUpVector(), Ahead = Who.GetActorForwardVector(), Side = Up^Ahead;
	const FVector Eyes = Body->GetSocketLocation(TEXT("head"))+Up*5.;
	// (768 a lamp high in front, 769 one high to the side: the two ways a street lamp meets a face.)
	const FVector Bulb = Eyes+Ahead*(Id == 768 ? 150. : 70.)+Side*(Id == 768 ? 25. : 150.)+Up*(Id == 768 ? 170. : 150.);
	if (!Lamp.IsValid())
	{
		USpotLightComponent* Made = NewObject<USpotLightComponent>(&Camera);
		Made->SetMobility(EComponentMobility::Movable);
		Made->SetIntensityUnits(ELightUnits::Candelas);
		Made->SetIntensity(220.f);
		Made->SetLightColor(FLinearColor(1.f, .86f, .70f));
		Made->SetAttenuationRadius(900.f);
		Made->SetInnerConeAngle(24.f);
		Made->SetOuterConeAngle(46.f);
		Made->SetSourceRadius(4.f);
		Made->RegisterComponent();
		Lamp = Made;
	}
	Lamp->SetWorldLocationAndRotation(Bulb, (Eyes-Bulb).Rotation());
	const FVector Lens = Eyes+Ahead*92.+Side*-14.;
	Camera.SetActorLocationAndRotation(Lens, FRotationMatrix::MakeFromXZ(Eyes-Lens, Up).Rotator());
	Camera.GetCameraComponent()->SetFieldOfView(29.f);
	const int32 Count = UE_ARRAY_COUNT(FaceTrials);
	const double Each = Duration/Count;
	static const int32 HairSet = [] { int32 Set = FParse::Param(FCommandLine::Get(), TEXT("HairTrials")) ? 1 : 0; FParse::Value(FCommandLine::Get(), TEXT("HairTrials="), Set); return Set; }();
	const bool bHair = HairSet > 0;
	const FFaceTrial* Trials = HairSet == 3 ? HairDials : HairSet == 2 ? HairRoutes : bHair ? HairTrials : FaceTrials;
	const int32 Now = Time <= 0. ? 0 : FMath::Clamp(static_cast<int32>(Time/Each), 0, Count-1);
	const bool bLast = Trial == Count-1 && Time >= Duration-.12;     // (what the last trial switched off must not reach the next stage)
	if (Trial < Count && (Now != Trial || bLast))
	{
		const auto Put = [&](const int32 Which, const bool bBack)
		{
			if (Which < 0) { return; }
			const FFaceTrial& T = Trials[Which];
			if (T.Switch) { if (auto* Var = IConsoleManager::Get().FindConsoleVariable(T.Switch)) { Var->Set(bBack ? T.On : T.Off, ECVF_SetByConsole); } else { UE_LOG(LogTemp, Warning, TEXT("[faces] no switch %s"), T.Switch); } }
			if (HairSet == 3) { if (Which > 0) { TurnHairDials(Who, T.Name, bBack); } return; }
			if (bHair) { if (HairSet == 1 && Which == 5) { Lamp->SetVisibility(bBack); } return; }
			TInlineComponentArray<UPrimitiveComponent*> Parts(&Who);
			for (UPrimitiveComponent* Part : Parts)
			{
				const bool bGroom = Part->GetClass()->GetName().Contains(TEXT("Groom"));
				const bool bLash = bGroom && Part->GetName().Contains(TEXT("lash"));
				if (Which == 2 && bLash) { Part->SetCastShadow(bBack); }
				if ((Which == 3 && bLash) || (Which == 7 && bGroom)) { Part->SetVisibility(bBack); }
				USkeletalMeshComponent* Mesh = Cast<USkeletalMeshComponent>(Part);
				if (Which != 4 && Which != 0) { continue; }
				if (!Mesh) { continue; }
				const TArray<FName> Slots = Mesh->GetMaterialSlotNames();
				for (int32 Slot = 0; Slot < Slots.Num(); ++Slot)
				{
					const FString Name = Slots[Slot].ToString().ToLower()+TEXT(" ")+GetNameSafe(Mesh->GetMaterial(Slot)).ToLower();
					if (Which == 0 && !bBack && Part->GetName().Contains(TEXT("Face"))) { UE_LOG(LogTemp, Display, TEXT("[faces] %s slot %d %s"), *Part->GetName(), Slot, *Name); }
					if (Which == 4 && (Name.Contains(TEXT("eyeshell")) || Name.Contains(TEXT("occlusion"))))
					{
						for (int32 Lod = 0; Lod < Mesh->GetNumLODs(); ++Lod) { Mesh->ShowMaterialSection(Slot, INDEX_NONE, bBack, Lod); }
					}
				}
				if (Which == 0 && !bBack) { UE_LOG(LogTemp, Display, TEXT("[faces] %s shows level %d of %d"), *Part->GetName(), Mesh->GetPredictedLODLevel(), Mesh->GetNumLODs()); }
			}
			if (Which == 5) { Lamp->SetCastShadows(bBack); }
		};
		Put(Trial, true);
		if (bLast) { Trial = Count; }
		else { Put(Now, false); Trial = Now; }
	}
	if (Time > 0. && Time >= (Stills+.8)*Each)
	{
		IFileManager::Get().MakeDirectory(*ShotDir, true);
		UE_LOG(LogTemp, Display, TEXT("[faces] #%d picture %d: %s, %s"), Id, Stills, Trials[Now].Name, *Who.Name());
		FScreenshotRequest::RequestScreenshot(ShotDir/FString::Printf(TEXT("face_%d_%02d.png"), Id, Stills++), false, false);
	}
}
