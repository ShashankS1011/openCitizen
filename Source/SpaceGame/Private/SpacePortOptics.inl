// Reference-space fit. This runs once per resident when the detailed
// head streams in, including when a proxy is promoted during a walk.
namespace SpacePortOptics
{
	static FString Select(const FString& Role, int32 Seed, bool bCrowd)
	{
		static const bool bBare = FParse::Param(FCommandLine::Get(), TEXT("NoResidentOptics"));
		if (!bCrowd || bBare) { return {}; }
		// The assembled principals have a neutral shared reference pose.
		// The crowd has individual skull dimensions in its face skeleton.
		const uint32 Key = MixAppearanceHash(static_cast<uint32>(Seed) ^ 0x4C454E53u);
		const bool bLedger = Role.Contains(TEXT("merchant")) || Role == TEXT("trader")
			|| Role.Contains(TEXT("clerk")) || Role == TEXT("surveyor");
		const bool bCasual = Role == TEXT("traveller") || Role == TEXT("patron") || Role == TEXT("citizen")
			|| Role == TEXT("colonist") || Role.Contains(TEXT("aide")) || Role == TEXT("bartender");
		static const bool bFitTest = FParse::Param(FCommandLine::Get(), TEXT("AllResidentOptics"));
		if (!bFitTest && Key % 100u >= (bLedger ? 60u : bCasual ? 18u : 0u)) { return {}; }
		return (Key & 0x10000u) != 0u ? TEXT("/Game/Art/Fieldware/Optics/SM_filigree")
			: TEXT("/Game/Art/Fieldware/Optics/SM_ledger");
	}

	static void Fit(AActor* Owner, USkeletalMeshComponent* Face, const FString& Package, TArray<USceneComponent*>& Parts)
	{
		if (!Face || !Face->GetSkeletalMeshAsset() || Package.IsEmpty()) { return; }
		const FReferenceSkeleton& Ref = Face->GetSkeletalMeshAsset()->GetRefSkeleton();
		const auto Rest = [&Ref](FName Key, FTransform& At)
		{
			int32 Idx = Ref.FindBoneIndex(Key);
			if (Idx == INDEX_NONE) { return false; }
			At = FTransform::Identity;
			for (; Idx != INDEX_NONE; Idx = Ref.GetParentIndex(Idx))
			{
				At = At * Ref.GetRefBonePose()[Idx];
			}
			return !At.ContainsNaN();
		};
		FTransform Left, Right, EarL, EarR, Bridge, Skull;
		if (!Rest(TEXT("FACIAL_L_Eye"), Left) || !Rest(TEXT("FACIAL_R_Eye"), Right)
			|| !Rest(TEXT("FACIAL_L_Ear"), EarL) || !Rest(TEXT("FACIAL_R_Ear"), EarR)
			|| !Rest(TEXT("FACIAL_C_NoseBridge"), Bridge) || !Rest(TEXT("head"), Skull)) { return; }
		const FVector Eye = .5 * (Left.GetLocation() + Right.GetLocation());
		const FVector Ear = .5 * (EarL.GetLocation() + EarR.GetLocation());
		const double EyesCm = FVector::Dist(Left.GetLocation(),Right.GetLocation());
		const double WidthCm = FVector::Dist(EarL.GetLocation(),EarR.GetLocation());
		const FVector Origin(Eye.X, Bridge.GetLocation().Y + .45, Eye.Z - .09);
		const FVector Scale(.76 * WidthCm / 15.2 + .24 * EyesCm / 6.45,
			(Origin.Y - Ear.Y) / 11.2, EyesCm / 6.45);
		if (Scale.GetMin()<.70 || Scale.GetMax()>1.34 || Origin.Y <= Eye.Y || Origin.Y > Eye.Y + 4.6) { return; }
		auto* Frame = LoadAssetSafe<UStaticMesh>(Package);
		if (!Frame) { return; }
		auto* Spectacles = NewObject<UStaticMeshComponent>(Owner);
		Spectacles->SetupAttachment(Face, TEXT("head"));
		Spectacles->SetMobility(EComponentMobility::Movable);
		Spectacles->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Spectacles->SetGenerateOverlapEvents(false);
		Spectacles->SetCanEverAffectNavigation(false);
		Spectacles->SetStaticMesh(Frame);
		Spectacles->SetCullDistance(1690.f);
		Spectacles->ComponentTags.Add(HeadPartTag);
		Spectacles->ComponentTags.Add(TEXT("PortOptics"));
		Spectacles->SetRelativeTransform(FTransform(FQuat::Identity,Origin,Scale).GetRelativeTransform(Skull));
		if (Face->LightingChannels.bChannel1) { Spectacles->SetLightingChannels(true, true, false); }
		Spectacles->RegisterComponent();
		Parts.Add(Spectacles);
		UE_LOG(LogSpaceMetaHuman, Display, TEXT("[Optics] %s %s spacing=%.2f bridge=%.2f span=%.2f cm"),
			*Face->GetSkeletalMeshAsset()->GetName(), *Frame->GetName(), EyesCm, Origin.Y-Eye.Y, WidthCm);
	}
}

