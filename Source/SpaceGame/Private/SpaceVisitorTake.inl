// Focused player-input checks. The setup uses the same smart-object
// occupancy path as streamed shop interiors. Conversation and walking
// after placement are driven by the normal character commands.
namespace SpaceVisitors
{
	static ASpaceNpc* Partner(ASpaceSite& Site, ASpaceCharacter& By, const bool bBench,
		FVector& VisitorFloor, FVector& Facing)
	{
		const FVector PortraitPost = Site.ToWorld(FVector(-16.33, 3.36, 0.));
		const FVector Up = Site.GetActorUpVector();
		ASpaceNpc* Guest = nullptr;
		for (AActor* Actor : Site.Folk())
		{
			ASpaceNpc* Local = Cast<ASpaceNpc>(Actor);
			if (!Local || !Local->CanConverse() || Local->Person() < 0 || Local->Trade() != TEXT("traveller")) { continue; }
			const bool bAtPost = FVector::VectorPlaneProject(Local->WorkPost() - PortraitPost, Up).Size() < 15.;
			if (bBench && !bAtPost && !Guest) { Guest = Local; }
			if (!bBench && bAtPost && Local->FindTalkApproach(&By, VisitorFloor))
			{
				Facing = FVector::VectorPlaneProject(Local->FloorPoint()-VisitorFloor,Up).GetSafeNormal();
				return Local;
			}
		}
		if (!Guest || !bBench) { return nullptr; }
		const auto& Seats = Site.SmartObjects();
		const FVector Centre = Site.ToWorld(FVector(-4.53,36.42,.42));
		TArray<TPair<double,int32>> Candidates;
		Seats.VisitOpenSlots(Centre, 100.f, ESpaceSmartSlotKind::SitAny, false, [&](int32 Slot, double Sq)
		{
			FSpaceSmartObjectClaim Seat;
			if (Seats.GetSlotInfo(Slot, Seat) && Seat.bHasSeatHip)
			{
				Candidates.Emplace(Sq,Slot);
			}
		});
		Candidates.Sort([](const auto& A, const auto& B) { return A.Key < B.Key; });
		for (const auto& Entry : Candidates)
		{
			FSpaceSmartObjectClaim Seat;
			if (!Seats.GetSlotInfo(Entry.Value, Seat)) { continue; }
			FCollisionQueryParams Query(TEXT("VisitBench"),true,&By);
			Query.AddIgnoredActor(Guest);
			for (double Turn : {0.,-27.,27.})
			{
				const FVector Out = FVector::VectorPlaneProject(Seat.FacingWorld,Up).GetSafeNormal().RotateAngleAxis(Turn,Up);
				const FVector Feet = Seat.SeatHipWorldCm+Out*99.;
				FHitResult Support;
				if (!Site.GetWorld()->LineTraceSingleByChannel(Support, Feet+Up*18., Feet-Up*98., ECC_Pawn, Query)
					|| Support.ImpactNormal.Dot(Up)<.83) { continue; }
				if (Site.GetWorld()->OverlapBlockingTestByChannel(Support.ImpactPoint+Up*92., Site.GetActorQuat(),
					ECC_Pawn, FCollisionShape::MakeCapsule(34.f,88.f), Query)) { continue; }
				if (Site.GetWorld()->SweepTestByChannel(Support.ImpactPoint+Up*115., Seat.SeatHipWorldCm+Up*62.,
					FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(14.f), Query)) { continue; }
				if (!Guest->OccupySmartSlotImmediate(Entry.Value, 90.)) { break; }
				VisitorFloor = Support.ImpactPoint;
				Facing = -Out;
				return Guest;
			}
		}
		return nullptr;
	}

	static bool FittedBrow(ASpaceNpc& Person)
	{
		const auto* Face = SpaceMetaHuman::FindFaceComponent(&Person);
		if (!Face || !Face->GetSkeletalMeshAsset()) { return false; }
		TInlineComponentArray<UGroomComponent*> Grooms(&Person);
		for (const auto* Hair : Grooms)
		{
			if (!Hair || !Hair->GroomAsset || !Hair->GroomAsset->GetName().Contains(TEXT("Eyebrow"))) { continue; }
			const auto* Fit = Hair->BindingAsset.Get();
			const bool bCorrect = Fit && Fit->GetTargetSkeletalMesh()==Face->GetSkeletalMeshAsset() && Hair->IsVisible();
			UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] BROW target=%s fit=%s correct=%d"),
				*GetNameSafe(Face->GetSkeletalMeshAsset()), *GetNameSafe(Fit), bCorrect?1:0);
			return bCorrect;
		}
		return false;
	}
}
