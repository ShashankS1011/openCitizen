// Measure actual skinned fingertip positions on the counter. Rely on
// the prop's world frame, including its physical scale and yaw, instead
// of trusting the animation's requested hand targets.
struct FCheckoutMeasurements
{
	TWeakObjectPtr<ASpaceNpc> Operator;
	int32 Attempts = 0;
	int32 Samples = 0;
	int32 Hits[2] = {};
	double BestCm[2] = {999., 999.};
	double DeepestCm = 0.;
	double WorstCm = 0.;
	bool bSaved = false;

	void Sample(UWorld& Scene, const FVector& Eye, int32 Stage, const FString& Directory)
	{
		ASpaceNpc* Person = Operator.Get();
		if (!Person || Person->IsHidden() || !Person->GetActiveSmartClaim().IsValid())
		{
			if (++Attempts % 5 != 1) { return; }
			double Range = 805.*805.;
			Person = nullptr;
			for (TActorIterator<ASpaceNpc> It(&Scene); It; ++It)
			{
				if (It->IsHidden() || !It->HasAppearance() || It->HasDistantBody()) { continue; }
				const auto& Slot = It->GetActiveSmartClaim();
				const double D = FVector::DistSquared(It->GetActorLocation(), Eye);
				if (D >= Range || !Slot.IsValid() || Slot.SlotKindMask != ESpaceSmartSlotKind::StandVendorCounter ||
					Slot.PartId != TEXT("arch_checkout_pos_counter")) { continue; }
				Person = *It;
				Range = D;
			}
			Operator = Person;
			if (!Person) { return; }
		}
		const auto* Skeleton = Person->BodyMesh();
		const auto* Driver = Skeleton ? Cast<USpaceAnimInstance>(Skeleton->GetAnimInstance()) : nullptr;
		if (!Driver || !Driver->Bridge.Checkout.Active || Driver->Bridge.HandIKAlpha < .95f) { return; }
		++Samples;
		const auto& Data = Driver->Bridge.Checkout;
		const auto& Claim = Person->GetActiveSmartClaim();
		const FVector Up = Person->GetActorUpVector();
		const FVector Front = Claim.FacingWorld.GetSafeNormal();
		const FVector Panel = Claim.HandIKTargetWorldCm + Up * 6. + Front * .2;
		for (int32 Side = 0; Side < 2; ++Side)
		{
			const FName Bend(Side ? TEXT("index_02_r") : TEXT("index_02_l"));
			const FName Distal(Side ? TEXT("index_03_r") : TEXT("index_03_l"));
			if (!Skeleton->DoesSocketExist(Bend) || !Skeleton->DoesSocketExist(Distal)) { continue; }
			const FVector Last = Skeleton->GetSocketLocation(Distal);
			const FVector Tip = Last + (Last - Skeleton->GetSocketLocation(Bend)).GetSafeNormal() * 2.15;
			const FVector Key = Panel + Up.Cross(Front).GetSafeNormal() * (Side ? 11. : -11.);
			const double Gap = (Tip - Key).Size();
			DeepestCm = FMath::Min(DeepestCm, (Tip - Key).Dot(Up));
			if ((Side ? Data.Right : Data.Left).Press < .96) { continue; }
			BestCm[Side] = FMath::Min(BestCm[Side], Gap);
			WorstCm = FMath::Max(WorstCm, Gap);
			if (Gap <= 1.) { ++Hits[Side]; }
			if (!bSaved && Stage == 134 && !FScreenshotRequest::IsScreenshotRequested())
			{
				FScreenshotRequest::RequestScreenshot(Directory / TEXT("till_134_contact.png"), false, false);
				bSaved = true;
			}
		}
	}

	bool Finish(int32 Stage) const
	{
		const bool bPass = Hits[0] > 0 && Hits[1] > 0 && DeepestCm > -1.3;
		UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] KEYS #%d pass=%d frames=%d contacts=%d/%d best=%.2f/%.2fcm worst=%.2fcm low=%.2fcm"),
			Stage, bPass ? 1 : 0, Samples, Hits[0], Hits[1], BestCm[0], BestCm[1], WorstCm, DeepestCm);
		return bPass;
	}
};

