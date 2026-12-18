// Compare the fieldware's actual mesh locations to the fingertips and
// stone. The service clock alone cannot detect a wrong wrist transform.
struct FCounterMeasurements
{
	int32 Count = 0;
	int32 LeftTouches = 0;
	int32 RightTouches = 0;
	int32 Hidden = 0;
	double NearestCm = 1.e5;
	double ClosestLinenCm = 1.e5;
	double EdgeCm = 1.e5;
	double PickupGap = -1.;
	bool bGliding = false;
	bool bStarted = false;
	bool bAtEdge = false;
	bool bReceived = false;

	void Observe(ASpaceCharacter& Walker, const ASpaceNpc& Server, const FString& Directory)
	{
		const SpaceCounterService::FPose& Motion = Server.CounterPose();
		const auto* Mug = Server.CounterItem(Motion.Choice);
		const auto* Linen = Server.CounterItem(SpaceCounterService::Count);
		const auto* Body = Server.BodyMesh();
		if (!Motion.Active || !Mug || !Body || !Linen) { return; }
		++Count;
		const auto Finger = [Body](bool Right)
		{
			const FVector End = Body->GetSocketLocation(FName(Right ? TEXT("index_03_r") : TEXT("index_03_l")));
			const FVector Bend = Body->GetSocketLocation(FName(Right ? TEXT("index_02_r") : TEXT("index_02_l")));
			return End + (End-Bend).GetSafeNormal()*2.15;
		};
		const auto& Slot = Server.GetActiveSmartClaim();
		const FVector Up = Server.GetActorUpVector();
		const FVector Front = Slot.FacingWorld.GetSafeNormal();
		const FVector Side = Up.Cross(Front);
		const FVector Cloth = Linen->GetComponentLocation() + Front*4.73 + Up*2.38;
		const double Left = FVector::Dist(Finger(false),Cloth);
		ClosestLinenCm = FMath::Min(ClosestLinenCm,Left);
		if (Left < 2.5) { ++LeftTouches; }
		const FVector Base = Mug->GetComponentLocation();
		const FVector End = Slot.HandIKTargetWorldCm + Side*14.4 + Front*66.5;
		const auto* PlayerMug = Walker.HandItem();
		const auto Photo = [&Directory](const TCHAR* Filename, bool& Done)
		{
			if (Done || FScreenshotRequest::IsScreenshotRequested()) { return; }
			FScreenshotRequest::RequestScreenshot(Directory / Filename,false,false);
			Done = true;
		};
		const double Time = Motion.Pass;
		if (Time > .52 && Time <= 1.08)
		{
			const double Error = FVector::Dist(Finger(true),Base-Front*4.68+Up*5.69);
			NearestCm = FMath::Min(NearestCm,Error);
			if (Error < 2.5) { ++RightTouches; }
			if (Time > .72) { Photo(TEXT("order_push.png"),bStarted); }
		}
		if (Time > 1.16 && Time < 1.61) { Photo(TEXT("order_slide.png"),bGliding); }
		if (Time > 1.81 && Time < 2.04 && Mug->IsVisible())
		{
			EdgeCm = FMath::Min(EdgeCm,FVector::Dist(Base,End));
		}
		// Leave the short contact window free of synchronous PNG reads.
		if (Time > 1.50 && Time < 1.68) { Photo(TEXT("order_counter.png"),bAtEdge); }
		if (Time >= SpaceCounterService::PickupAt && Time < 2.30 && PlayerMug && PlayerMug->IsVisible())
		{
			const double Gap = FVector::Dist(PlayerMug->GetComponentLocation(),End);
			PickupGap = PickupGap < 0. ? Gap : FMath::Min(PickupGap,Gap);
		}
		if (Time > 2.37 && PlayerMug && PlayerMug->IsVisible() && !Mug->IsVisible())
		{
			Photo(TEXT("order_received.png"),bReceived);
		}
		if (Time < 1.94 && (!Mug->IsVisible() || (PlayerMug && PlayerMug->IsVisible()))) { ++Hidden; }
	}

	bool Finish(int32 Stage) const
	{
		const bool bPass = LeftTouches && RightTouches && EdgeCm < 1. && PickupGap >= 0. && PickupGap < 8. && bReceived && Hidden == 0;
		UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] COUNTER #%d pass=%d frames=%d contacts=%d/%d left=%.2f right=%.2f edge=%.2f pickup=%.2f received=%d double_or_hidden=%d"),
			Stage,bPass,Count,LeftTouches,RightTouches,ClosestLinenCm,NearestCm,EdgeCm,PickupGap,bReceived,Hidden);
		return bPass;
	}
};
