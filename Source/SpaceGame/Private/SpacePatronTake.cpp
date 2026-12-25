#include "SpacePatronTake.h"

#include "SpaceCarryTake.h"
#include "SpaceCarryYard.h"
#include "SpaceWardStreets.h"

#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/OverlapResult.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "HAL/FileManager.h"
#include "Misc/FileHelper.h"
#include "SpaceAnimInstance.h"
#include "SpaceDailyLife.h"
#include "SpaceDailyPose.h"
#include "SpaceDailyRain.h"
#include "SpaceDailyStreet.h"
#include "SpaceQuarterPatrons.h"
#include "SpaceQuarterWalks.h"
#include "SpaceSite.h"
#include "Components/SceneCaptureComponent2D.h"
#include "Engine/SceneCapture2D.h"
#include "Engine/TextureRenderTarget2D.h"
#include "TextureResource.h"
#include "UnrealClient.h"

/** Something overhead near enough to keep the light off. */
static bool Covered(const ASpaceSite& City, const FVector& Feet)
{
	const FVector Up = City.GetActorUpVector();
	FHitResult Met;
	return City.GetWorld()->LineTraceSingleByChannel(Met, Feet+Up*190., Feet+Up*620., ECC_Visibility, FCollisionQueryParams(TEXT("PatronSky"), true));
}

/** How far it is to the first thing drawn towards a point, cm. A ray goes straight through shop goods and fittings: they have nothing solid to them. */
static double DrawnDepth(UWorld& World, const FVector& Eye, const FVector& Point)
{
	static TWeakObjectPtr<ASceneCapture2D> Lens;
	static TWeakObjectPtr<UTextureRenderTarget2D> Film;
	if (!Lens.IsValid() || Lens->GetWorld() != &World)
	{
		FActorSpawnParameters Spawn;
		Spawn.ObjectFlags |= RF_Transient;
		ASceneCapture2D* New = World.SpawnActor<ASceneCapture2D>(Spawn);
		if (!New) { return -1.; }
		UTextureRenderTarget2D* Target = NewObject<UTextureRenderTarget2D>(New);
		Target->RenderTargetFormat = RTF_RGBA32f;
		Target->InitAutoFormat(32, 32);
		Target->UpdateResourceImmediate(true);
		USceneCaptureComponent2D* Eyepiece = New->GetCaptureComponent2D();
		Eyepiece->bCaptureEveryFrame = false; Eyepiece->bCaptureOnMovement = false;
		Eyepiece->CaptureSource = ESceneCaptureSource::SCS_SceneDepth;
		Eyepiece->TextureTarget = Target;
		Eyepiece->FOVAngle = 2.f;
		Eyepiece->ShowFlags.SetLighting(false); Eyepiece->ShowFlags.SetPostProcessing(false); Eyepiece->ShowFlags.SetAtmosphere(false); Eyepiece->ShowFlags.SetFog(false); Eyepiece->ShowFlags.SetTranslucency(false);
		Lens = New; Film = Target;
	}
	if (!Film.IsValid()) { return -1.; }
	Lens->SetActorLocationAndRotation(Eye, (Point-Eye).Rotation());
	Lens->GetCaptureComponent2D()->CaptureScene();
	TArray<FLinearColor> Pixels;
	FTextureRenderTargetResource* Resource = Film->GameThread_GetRenderTargetResource();
	if (!Resource || !Resource->ReadLinearColorPixels(Pixels) || Pixels.Num() != 32*32) { return -1.; }
	TArray<float> Depths;
	for (int32 Y = 12; Y < 20; ++Y) for (int32 X = 12; X < 20; ++X) { Depths.Add(Pixels[Y*32+X].R); }
	Depths.Sort();
	return Depths[Depths.Num()/2];
}

void FSpacePatronTake::Look(const ACameraActor& Camera, const double Time)
{
	if (Time < NextLook) { return; }
	NextLook = Time+.5;
	if (Subject.IsValid()) { Model = Subject.Get(); }
	else if (!Model.IsValid())
	{
		double Least = 500.*500.;
		for (TActorIterator<ASpaceNpc> It(Camera.GetWorld()); It; ++It)
		{
			if (!It->HasAppearance() || !It->IsArrivedAtSmartSlot()) { continue; }
			if (const double Gap = FVector::DistSquared(It->FloorPoint(), Middle); Gap < Least) { Least = Gap; Model = *It; }
		}
	}
	++Looks;
	const ASpaceNpc* Who = Model.Get();
	const USkeletalMeshComponent* Body = Who ? Who->BodyMesh() : nullptr;
	if (!Body || !Who->HasAppearance() || Body->GetBoneIndex(TEXT("head")) == INDEX_NONE) { return; }
	const FTransform View = Camera.GetActorTransform();
	const double Wide = FMath::Tan(FMath::DegreesToRadians(.5*Camera.GetCameraComponent()->FieldOfView));
	const auto Seen = [&](const TCHAR* Bone, const double Slack)
	{
		const FVector At = Body->GetSocketLocation(Bone), In = View.InverseTransformPositionNoScale(At);
		return In.X > 40. && FMath::Abs(In.Y) < In.X*Wide*.97 && FMath::Abs(In.Z) < In.X*Wide*.97*9./16. && FSpaceChaseShot::Open(*Camera.GetWorld(), View.GetLocation(), At, Who, Slack);
	};
	// (-DepthLook: also by what is drawn. Off until it has had a run of its own.)
	static const bool bDepth = FParse::Param(FCommandLine::Get(), TEXT("DepthLook"));
	if (bDepth)
	{
		const FVector At = Body->GetSocketLocation(TEXT("head")), Eye = View.GetLocation();
		const double Drawn = DrawnDepth(*Camera.GetWorld(), Eye, At), Whole = FVector::Dist(Eye, At);
		if (Drawn > 1.) { ++DrawnLooks; DrawnHeads += Drawn > Whole-32.; }
		if (Looks%8 == 1) { UE_LOG(LogTemp, Display, TEXT("[patrons] drawn depth to a head %.0f of %.0f cm"), Drawn, Whole); }
	}
	Heads += Seen(TEXT("head"), 22.);
	Hands += Seen(TEXT("hand_l"), 12.) || Seen(TEXT("hand_r"), 12.);
}

bool FSpacePatronTake::Begin(const int32 Id, const ASpaceSite& City)
{
	using EUse = FSpaceQuarterActivity::EUse;
	*this = {};
	// (The waiter's film is about the waiter: it does not rain on it.)
	SpaceDailyRain::bHoldDry = Id == 783;
	// (And the player, who stands where the lens is, is nobody: people stopped before them and looked into the camera.)
	FSpaceDailyLife::bNobodyThere = !FParse::Param(FCommandLine::Get(), TEXT("LensIsSomebody"));
	bAtPeople = Id == 765 || Id == 766; bServed = Id == 766; bAtTables = Id == 764 || Id == 767;
	if (!City.PassageWalks()) { return false; }
	const auto& Places = City.PassageWalks()->Activity.Places();
	double Best = 0.;
	for (const auto& Place : Places)
	{
		if (Place.Slots.IsEmpty()) { continue; }
		if (Id == 827)
		{
			// Where the most carts are.
			if (Place.Kind != TEXT("haul")) { continue; }
			double Count = 1.;
			for (const auto& Other : Places) { Count += Other.Kind == TEXT("haul") && !Other.Slots.IsEmpty() && FVector::DistSquared(Other.Slots[0].Point, Place.Slots[0].Point) < 45.*45.; }
			if (Count > Best) { Best = Count; MiddleM = Place.Slots[0].Point; }
			continue;
		}
		if (IsStool(Id))
		{
			const auto& Seat = Place.Slots[0];
			if (Place.Kind != (Id == 770 ? TEXT("supper") : TEXT("coffee")) || Seat.Use != EUse::Seat || Place.Day <= Best) { continue; }
			Best = Place.Day;
			MiddleM = Seat.Point;
			BackM = (Seat.Approach-Seat.Point).GetSafeNormal2D();
			continue;
		}
		if (Id == 783)
		{
			// Where a counter has a cafe's tables by it.
			const auto* Bar = Place.Slots.FindByPredicate([](const auto& Slot) { return Slot.Use == EUse::Customer; });
			if (!Bar || !City.Patrons() || (Place.Kind != TEXT("counter") && Place.Kind != TEXT("tea"))) { continue; }
			// (Two tables at least, and the shorter the walk the more of the round is seen.)
			if (City.Patrons()->CafeTables(Bar->Point) < 2) { continue; }
			const double Walk = City.Patrons()->ServingWay(*City.PassageWalks(), Bar->Approach);
			const double Rank = 60.-Walk+(Place.Kind == TEXT("tea") ? 25. : 0.);
			if (Walk < 0. || Rank <= Best) { continue; }
			Best = Rank; MiddleM = Bar->Point+Bar->Facing*-2.5;
			continue;
		}
		const FVector Centre = Place.Slots[0].Point;
		double Score = 0.;
		FVector Sum = FVector::ZeroVector;
		int32 Count = 0;
		for (const auto& Other : Places)
		{
			if (Other.Slots.IsEmpty() || FVector::DistSquared(Other.Slots[0].Point, Centre) > 900.) { continue; }
			for (const auto& Slot : Other.Slots)
			{
				if (FVector::DistSquared(Slot.Point, Centre) > 81.) { continue; }
				const bool bSeat = Slot.Use == EUse::Seat, bStaff = Slot.Use == EUse::Staff;
				Score += Other.Day*(Id == 765 ? (bSeat ? .2 : 1.) : Id == 766 ? (bStaff ? 6. : .3) : (bSeat ? 1.5 : .3));
				Sum += Slot.Point;
				++Count;
			}
		}
		// (Inside a shop its goods and machines hide people, and no sight test meets them. A stall in the open, where there is one.)
		if (Id == 765 && Place.Kind != TEXT("counter") && Place.Slots.ContainsByPredicate([](const auto& Slot) { return Slot.Use == EUse::Customer; })) { Score += 40.; }
		if (Count <= 0 || Score <= Best) { continue; }
		if (Id == 764 || Id == 767 || IsFollowed(Id)) { Best = Score; MiddleM = Sum/Count; continue; }
		// At a counter, one customer and whoever serves them, from the customers' side of it.
		const auto* Served = Place.Slots.FindByPredicate([](const auto& Slot) { return Slot.Use == EUse::Customer; });
		const auto* Server = Place.Slots.FindByPredicate([](const auto& Slot) { return Slot.Use == EUse::Staff; });
		if (!Served || (Id == 766 && !Server)) { continue; }
		Best = Score;
		MiddleM = Server ? (Served->Point+Server->Point)*.5 : Served->Point;
		BackM = Served->Facing*-1.;
	}
	if (Id == 784 && FSpaceCarryTake::Day())
	{
		// The day's walk begins where the city is busiest, not at its largest cafe.
		const FSpaceWardStreets* Ward = FSpaceWardStreets::Get();
		for (int32 Wait = 0; !Ward && Wait < 100; ++Wait) { FPlatformProcess::Sleep(.02f); Ward = FSpaceWardStreets::Get(); }
		double Most = 0.;
		for (int32 I = 0; Ward && I < Ward->Pieces.Num(); ++I)
		{
			const auto& Mine = Ward->Pieces[I];
			if (Mine.PerMetre < .3f || Mine.PointsM.Num() < 2) { continue; }
			const FVector At(Mine.PointsM[Mine.PointsM.Num()/2]);
			TArray<int32> Near; Ward->Near(At, 45., Near);
			double Many = 0.;
			for (const int32 N : Near)
			{
				const auto& Piece = Ward->Pieces[N];
				for (int32 K = 1; K < Piece.PointsM.Num(); ++K) { const FVector A(Piece.PointsM[K-1]), B(Piece.PointsM[K]); if (FVector::DistSquared((A+B)*.5, At) < 45.*45.) { Many += FVector::Dist(A, B)*Piece.PerMetre; } }
			}
			if (Many > Most) { Most = Many; MiddleM = At; Best = 1.; }
		}
		UE_LOG(LogTemp, Display, TEXT("[patrons] #784 begins at %.0f, %.0f: %.0f people belong there at noon"), MiddleM.X, MiddleM.Y, Most);
	}
	if (Best <= 0.) { return false; }
	const FVector Up = City.GetActorUpVector();
	FSpaceCarryYards::bAtOnce = Id == 827;
	Middle = City.ToWorld(MiddleM)+Up*85.;
	Lens = Middle+City.GetActorForwardVector()*700.+Up*95.;
	Stand = Lens-Up*180.;
	Aim(City);
	if (Id == 784 && FSpaceCarryTake::Day()) { Stand = City.ToWorld(MiddleM); }
	return true;
}

bool FSpacePatronTake::Aim(const ASpaceSite& City)
{
	const auto& Places = City.PassageWalks()->Activity.Places();
	const FVector Up = City.GetActorUpVector(), Was = Lens;
	const FVector Fwd = City.GetActorForwardVector(), Side = FVector::CrossProduct(Up, Fwd);
	FCollisionQueryParams Query(TEXT("PatronShot"), true);
	double Clearest = -1.e9;
	TArray<const ASpaceNpc*> There;
	for (TActorIterator<ASpaceNpc> It(City.GetWorld()); It; ++It)
	{
		if (It->HasAppearance() && It->IsArrivedAtSmartSlot() && FVector::DistSquared(It->FloorPoint(), Middle) < 1100.*1100.) { There.Add(*It); }
	}
	if (!BackM.IsNearlyZero() && SatAt < 0. && !There.IsEmpty() && bAtPeople)
	{
		// (A counter nobody has come to shows nothing. The one with somebody at it.)
		const ASpaceNpc* Best = nullptr; double Least = 1.e12;
		for (const ASpaceNpc* Who : There)
		{
			if (Who->GetActiveSmartClaim().bHasSeatHip) { continue; }
			const bool bIndoors = !bServed && Covered(City, Who->FloorPoint()-Who->GetActorForwardVector()*150.);
			if (const double Gap = FVector::Dist(Who->FloorPoint(), Middle)+(bIndoors ? 900. : 0.); Gap < Least) { Least = Gap; Best = Who; }
		}
		if (Best)
		{
			const bool bStaff = (Best->GetActiveSmartClaim().SlotKindMask&ESpaceSmartSlotKind::StandVendorCounter) != 0;
			const FTransform Local = City.GetActorTransform();
			const auto Metres = [&](const FVector& At) { return City.SiteMetersFromLocalCm(Local.InverseTransformPositionNoScale(At), true); };
			Middle = Best->FloorPoint()+Up*85.+Best->GetActorForwardVector()*40.;
			MiddleM = Metres(Best->FloorPoint());
			BackM = (Metres(Best->FloorPoint()+Best->GetActorForwardVector()*(bStaff ? 100. : -100.))-MiddleM).GetSafeNormal();
		}
	}
	if (BackM.IsNearlyZero() && !There.IsEmpty() && bAtTables)
	{
		// The fullest table there is, near enough to see what their hands do.
		double Most = 0.; FVector Sum = FVector::ZeroVector;
		for (const ASpaceNpc* Who : There)
		{
			if (!Who->GetActiveSmartClaim().bHasSeatHip) { continue; }
			int32 Count = 0; FVector All = FVector::ZeroVector;
			for (const ASpaceNpc* Other : There) { if (Other->GetActiveSmartClaim().bHasSeatHip && FVector::DistSquared(Other->FloorPoint(), Who->FloorPoint()) < 420.*420.) { ++Count; All += Other->FloorPoint(); } }
			// (Under a parasol in the rain they are all but black.)
			const double Rank = Count-FVector::Dist(Who->FloorPoint(), Middle)*.0004-(Covered(City, Who->FloorPoint()) ? 1.7 : 0.);
			if (Rank > Most) { Most = Rank; Sum = All/Count; }
		}
		if (Most > 0.)
		{
			Middle = Sum+Up*85.;
			MiddleM = City.SiteMetersFromLocalCm(City.GetActorTransform().InverseTransformPositionNoScale(Sum), true);
		}
	}
	const bool bCounter = !BackM.IsNearlyZero();
	const FVector Back = bCounter ? (City.ToWorld(MiddleM+BackM)-City.ToWorld(MiddleM)).GetSafeNormal() : FVector::ZeroVector;
	// (A stool take, too, is seen from the side its person comes from.)
	// (Indoors there is not always room behind the customer: then nearer, and from any side with a clear view.)
	for (const bool bTight : {false, true}) for (const double Reach : {bCounter ? (bTight ? 190. : 300.) : (bTight ? 560. : 390.), bCounter ? (bTight ? 250. : 400.) : (bTight ? 760. : 480.)})
	{
		if (bTight && Clearest > -1.e8) { break; }
		for (int32 Step = 0; Step < 32; ++Step)
		{
			const double Angle = Step*UE_DOUBLE_TWO_PI/32.;
			const FVector Eye = Middle+(Fwd*FMath::Cos(Angle)+Side*FMath::Sin(Angle))*Reach+Up*95.;
			if (bCounter)
			{
				// Over a shoulder, not at a back; and not from where somebody is to stand.
				const double Behind = FVector::VectorPlaneProject(Eye-Middle, Up).GetSafeNormal().Dot(Back);
				if (bTight ? Behind > .97 : Behind < (bAtPeople ? .1 : .4) || Behind > .93) { continue; }
				const FVector EyeM = City.SiteMetersFromLocalCm(City.GetActorTransform().InverseTransformPositionNoScale(Eye-Up*180.), true);
				if (Places.ContainsByPredicate([&](const auto& Place) { return Place.Slots.ContainsByPredicate([&](const auto& Slot) { return FVector::DistSquared2D(Slot.Point, EyeM) < (bTight ? .7*.7 : 1.7*1.7); }); })) { continue; }
			}
			FHitResult Met;
			// There must be a floor to stand on near where the city says it is, and room for a head.
			if (!City.GetWorld()->LineTraceSingleByChannel(Met, Eye, Eye-Up*320., ECC_Visibility, Query)
				|| FVector::DotProduct(Eye-Met.ImpactPoint, Up) < 120.) { continue; }
			const FVector Under = Met.ImpactPoint;
			if (City.GetWorld()->OverlapBlockingTestByChannel(Eye, FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(35.f), Query)) { continue; }
			// (Inside a wall nothing touches the lens either.)
			if (!FSpaceChaseShot::Open(*City.GetWorld(), Eye, Middle+Up*35., nullptr, 60.)) { continue; }
			double Score = Reach > (bCounter ? 350. : 430.) ? .5 : 0.;
			for (const auto& Place : Places)
			{
				for (const auto& Slot : Place.Slots)
				{
					if (FVector::DistSquared(Slot.Point, MiddleM) > 64.) { continue; }
					const FVector Seen = City.ToWorld(Slot.Point)+Up*105.;
					if (FSpaceChaseShot::Open(*City.GetWorld(), Eye, Seen, nullptr, 30.)) { Score += FVector::DistSquared(Slot.Point, MiddleM) < 1.7 ? 3. : 1.; }
				}
			}
			// Whoever is there already counts for more than a place somebody might take.
			for (const ASpaceNpc* Who : There)
			{
				if (FSpaceChaseShot::Open(*City.GetWorld(), Eye, Who->FloorPoint()+Up*118., Who, 40.)) { Score += 3.; }
				if (bAtTables)
				{
					// Nobody half in the picture, and no back of a head right before the lens. (The picture is 54 degrees wide.)
					const FVector To = FVector::VectorPlaneProject(Who->FloorPoint()-Eye, Up);
					const double Off = FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(To.GetSafeNormal().Dot(FVector::VectorPlaneProject(Middle-Eye, Up).GetSafeNormal()), -1., 1.)));
					const double Half = FMath::RadiansToDegrees(FMath::Atan(38./FMath::Max(To.Size(), 60.)));
					if (Off-Half < 27. && Off+Half > 27.) { Score -= 4.; }
					else if (Off < 27. && To.Size() < 230.) { Score -= 5.; }
				}
				// Of those it is about, the hands too.
				if (const USkeletalMeshComponent* Body = Who->BodyMesh(); Body && FVector::DistSquared(Who->FloorPoint()+Up*85., Middle) < 170.*170.)
				{
					for (const TCHAR* Hand : {TEXT("hand_l"), TEXT("hand_r")}) { if (FSpaceChaseShot::Open(*City.GetWorld(), Eye, Body->GetSocketLocation(Hand), Who, 14.)) { Score += 2.; } }
				}
			}
			if (bAtPeople && !bServed && Covered(City, Under)) { Score -= 9.; }
			if (bTight && Score < (bAtPeople && !bServed ? -7. : 2.)) { continue; }
			if (Score > Clearest) { Clearest = Score; Lens = Eye; Stand = Under; }
		}
	}
	return !Was.Equals(Lens, 5.);
}

void FSpacePatronTake::Follow(const ASpaceSite& City, const double Time)
{
	const ASpaceNpc* Who = Subject.Get();
	const USkeletalMeshComponent* Body = Who ? Who->BodyMesh() : nullptr;
	if (!Body || Body->GetBoneIndex(TEXT("pelvis")) == INDEX_NONE) { return; }
	const bool bThere = Who->HasActiveSmartClaim() && Who->IsArrivedAtSmartSlot();
	if (Who->HasActiveSmartClaim()) { Seat = Who->GetActiveSmartClaim().SeatHipWorldCm; Face = Who->GetActiveSmartClaim().FacingWorld; }
	if (Face.IsNearlyZero()) { return; }
	const FVector Up = City.GetActorUpVector(), Right = Up^Face;
	const auto In = [&](const FVector& At) { const FVector D = At-Seat; return FVector(D.Dot(Face), D.Dot(Right), D.Dot(Up)); };
	const FVector Hip = In(Body->GetSocketLocation(TEXT("pelvis"))), L = In(Body->GetSocketLocation(TEXT("ball_l"))), R = In(Body->GetSocketLocation(TEXT("ball_r")));
	const FVector Ahead = Who->GetActorForwardVector();
	const double Yaw = FMath::RadiansToDegrees(FMath::Atan2(Ahead.Dot(Right), Ahead.Dot(Face)));
	if (bThere && FMath::Abs(Yaw) < 1. && Hip.Size2D() < 25.)
	{
		if (SatAt < 0.) { SatAt = Time; }
		SeatGap = FMath::Max(SeatGap, Hip.Size2D());
	}
	if (SatAt >= 0. && LeftAt < 0. && Hip.Size2D() > 120.) { LeftAt = Time; }
	// (And how often they are moved at all: a person who stood still in the middle of a movement had their clock stopped.)
	const FSpaceDailyLife* Life = FSpaceDailyLife::Of(*Who);
	Track += FString::Printf(TEXT("%.3f,%d,%.1f,%.1f,%.1f,%.1f,%.1f,%.1f,%.1f,%.1f,%.1f,%.1f,%.3f,%.3f,%d,%d,%.2f,%d,%d,%.3f\n"), Time, bThere, Hip.X, Hip.Y, Hip.Z, Yaw, L.X, L.Y, L.Z, R.X, R.Y, R.Z,
		Who->GetActorTickInterval(), Body->GetComponentTickInterval(), Body->bEnableUpdateRateOptimizations, static_cast<int32>(Body->VisibilityBasedAnimTickOption), Body->GetWorld()->GetTimeSeconds()-Body->GetLastRenderTimeOnScreen(),
		Life ? static_cast<int32>(Life->Act()) : -1, Life ? Life->Plan().StepIndex() : -1, Life ? Life->Plan().Now().Body.Stoop : 0.);
}

bool FSpacePatronTake::StepCart(ASpaceSite& City, ACameraActor& Camera, const double Time)
{
	const FVector Up = City.GetActorUpVector();
	FTransform Where;
	TArray<ASpaceNpc*> People;
	const FSpaceCarryYards* Yards = City.Carrying();
	const bool bAny = Yards && Yards->Nearest(City.ToWorld(MiddleM), Where, People) && !People.IsEmpty();
	if (bAny && Time > 0.) { if (CartFrom < 0) { CartFrom = Yards->Moved(); } CartMoved = Yards->Moved()-CartFrom; CartPeople = FMath::Max(CartPeople, People.Num()); }
	bool bMoved = false;
	if (bAny && !bFramed)
	{
		// From wherever both the cart's edge and the person are clearest.
		double Most = -1.;
		for (int32 I = 0; I < 24; ++I)
		{
			const FVector Out = Where.GetUnitAxis(EAxis::X).RotateAngleAxis(I*15., Up), Eye = Where.GetLocation()+Out*430.+Up*158.;
			FHitResult Met;
			FCollisionQueryParams Query(TEXT("PatronShot"), true);
			if (City.GetWorld()->OverlapBlockingTestByChannel(Eye, FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(35.f), Query)) { continue; }
			double Clear = 0.;
			for (const FVector& At : {FVector(0., 0., 60.), FVector(0., 0., 140.), FVector(0., 170., 60.), FVector(0., -170., 60.), FVector(20., 0., 95.)}) { Clear += !City.GetWorld()->LineTraceSingleByChannel(Met, Eye, Where.TransformPosition(At), ECC_Visibility, Query); }
			// (Rather from the side than from behind them.)
			Clear += .8*FMath::Abs(Out.Dot(Where.GetUnitAxis(EAxis::Y)));
			if (Clear > Most) { Most = Clear; Lens = Eye; }
		}
		if (Most > 0.) { bFramed = bMoved = true; Middle = Where.GetLocation()+Up*80.; Stand = Lens-Up*158.; }
	}
	if (bAny && bFramed) { Middle = FMath::Lerp(Middle, FMath::Lerp(Where.GetLocation(), People[0]->FloorPoint(), .55)+Up*80., .03); }
	Camera.SetActorLocationAndRotation(Lens, FRotationMatrix::MakeFromXZ(Middle-Lens, Up).ToQuat());
	Camera.GetCameraComponent()->SetFieldOfView(62.f);
	return bMoved;
}

bool FSpacePatronTake::Step(const int32 Id, ASpaceSite& City, ACameraActor& Camera, const FString& ShotDir, const double Time, const double Duration)
{
	if (Id == 827) { return StepCart(City, Camera, Time); }
	const FVector Up = City.GetActorUpVector();
	// (Once it goes along with somebody it is not put back.)
	if (!IsFollowed(Id) || !Subject.IsValid()) { Camera.SetActorLocationAndRotation(Lens, FRotationMatrix::MakeFromXZ(Middle-Lens, Up).Rotator()); }
	if (!IsFollowed(Id) || !Subject.IsValid()) { Camera.GetCameraComponent()->SetFieldOfView(IsStool(Id) || IsFollowed(Id) ? 62.f : 54.f); }
	if (Id == 783 && City.Patrons())
	{
		// (It is fetched before the film begins, waits at the counter till then, and is seen from the first second.)
		int32 Gone = 0;
		City.Patrons()->Call(true);
		Refusals = City.Patrons()->Refusals();
		if (Time <= 0.)
		{
			City.Patrons()->HoldRounds(City);
			if (!bFramed && City.Patrons()->Waiter(Gone) && FrameRound(City)) { return true; }
		}
		else if (!bStarted) { bStarted = true; City.Patrons()->StartRounds(); }
	}
	if (Time <= 0.) { return ++Waited%45 == 0 && Waited <= 135 && Aim(City); }
	if (Time >= (Stills+.5)*Duration/10.)
	{
		IFileManager::Get().MakeDirectory(*ShotDir, true);
		FScreenshotRequest::RequestScreenshot(ShotDir/FString::Printf(TEXT("patrons_%d_%02d.png"), Id, Stills++), false, false);
	}
	// (Gone from the table is out of the picture, and rightly.)
	if (LeftAt < 0.) { Look(Camera, Time); }
	if (IsFollowed(Id)) { Chase(Id, City, Camera, Time, LastTime < 0. ? 1./30. : Time-LastTime); LastTime = Time;
		// (The player keeps up: people are drawn in full only near them.)
		FHitResult Met;
		const FVector Eye = Camera.GetActorLocation();
		if (Subject.IsValid() && Time > MovedAt+1.5 && FVector::DistSquared(Eye, Stand) > 450.*450.
			&& City.GetWorld()->LineTraceSingleByChannel(Met, Eye, Eye-Up*320., ECC_Visibility, FCollisionQueryParams(TEXT("PatronShot"), true)))
		{
			MovedAt = Time; Stand = Met.ImpactPoint; Lens = Eye; Middle = Subject->FloorPoint()+Up*85.;
			return true;
		}
		return false;
	}
	if (IsStool(Id))
	{
		if (!Subject.IsValid() && Track.IsEmpty() && City.Patrons() && Time < 9. && Time >= NextTry)
		{
			// (A seat somebody else has their eye on is not given up: then the next one at that table, and again a little later.)
			NextTry = Time+.7;
			TArray<FVector, TInlineAllocator<8>> Seats = {MiddleM};
			for (const auto& Place : City.PassageWalks()->Activity.Places())
			{
				for (const auto& Slot : Place.Slots) { if (Slot.Use == FSpaceQuarterActivity::EUse::Seat && FVector::DistSquared(Slot.Point, MiddleM) < 6.3 && Seats.Num() < 8) { Seats.AddUnique(Slot.Point); } }
			}
			for (const FVector& Seat : Seats) { if (Subject = City.Patrons()->Bring(City, Seat, FSpaceDailyLife::CupToSeat() ? 40. : 20.); Subject.IsValid()) { break; } }
		}
		if (Subject.IsValid() && Track.IsEmpty())
		{
			Track = TEXT("time,there,hip_ahead,hip_right,hip_up,body_yaw,left_ahead,left_right,left_up,right_ahead,right_right,right_up,tick_s,body_tick_s,rate_opt,tick_option,drawn_ago_s,act,step,stoop\n");
		}
		Follow(City, Time);
	}
	if (Id == 767 && !Track.IsEmpty()) { Follow(City, Time); }
	if (Id == 767 && Track.IsEmpty() && City.Patrons())
	{
		// Somebody to come in while it runs: to a free seat near the middle, in the open if there is one, and that is what is looked at.
		double Least = 1.e6; FVector SeatM = FVector::ZeroVector, Out = FVector::ZeroVector;
		for (const auto& Place : City.PassageWalks()->Activity.Places())
		{
			for (const auto& Slot : Place.Slots)
			{
				const double Away = FVector::Dist(Slot.Point, MiddleM);
				if (Slot.Use != FSpaceQuarterActivity::EUse::Seat || Away > 9. || (Place.Kind != TEXT("supper") && Place.Kind != TEXT("coffee"))) { continue; }
				const double Gap = Away+(Covered(City, City.ToWorld(Slot.Point)) ? 5. : 0.);
				if (Gap >= Least) { continue; }
				bool bFree = true;
				for (TActorIterator<ASpaceNpc> It(City.GetWorld()); It && bFree; ++It) { bFree = FVector::DistSquared(It->FloorPoint(), City.ToWorld(Slot.Point)) > 110.*110.; }
				if (bFree) { Least = Gap; SeatM = Slot.Point; Out = Slot.Approach-Slot.Point; }
			}
		}
		if (Least < 1.e5) { Subject = City.Patrons()->Bring(City, SeatM, 12.); }
		Track = TEXT("time,there,hip_ahead,hip_right,hip_up,body_yaw,left_ahead,left_right,left_up,right_ahead,right_right,right_up,tick_s,body_tick_s,rate_opt,tick_option,drawn_ago_s,act,step,stoop\n");
		if (Subject.IsValid())
		{
			bAtTables = false;
			MiddleM = SeatM; BackM = Out.GetSafeNormal2D();
			Middle = City.ToWorld(MiddleM)+Up*85.;
			Aim(City);
			Camera.SetActorLocationAndRotation(Lens, FRotationMatrix::MakeFromXZ(Middle-Lens, Up).Rotator());
			return true;
		}
		UE_LOG(LogTemp, Warning, TEXT("[patrons] #767 nobody could be sent in"));
	}
	if (Time < NextRow) { return false; }
	NextRow = Time+.5;
	if (Csv.IsEmpty()) { Csv = TEXT("time,id,name,place,seated,arrived,hip_over_seat_cm,hip_off_seat_cm,lowest_foot_cm,off_entry_cm,doing,simple_body,hips_over_ground_cm,east_cm,north_cm,role,looks\n"); }
	int32 Seated = 0, Serving = 0;
	const int32 People = City.Patrons() ? City.Patrons()->PeopleNear(City, Middle, 1400., Seated, Serving) : 0;
	MostPeople = FMath::Max(MostPeople, People);
	MostSeated = FMath::Max(MostSeated, Seated);
	MostServing = FMath::Max(MostServing, Serving);
	const bool bFirst = First.IsEmpty() && Came.IsEmpty();
	const FVector East = City.GetActorForwardVector(), North = FVector::CrossProduct(Up, East);
	// Everybody in the picture, whoever put them there.
	for (TActorIterator<ASpaceNpc> It(City.GetWorld()); It; ++It)
	{
		const ASpaceNpc* Who = *It;
		if (!IsValid(Who) || !Who->HasAppearance() || FVector::DistSquared(Who->FloorPoint(), Middle) > 1400.*1400.) { continue; }
		const auto& Claim = Who->GetActiveSmartClaim();
		const USkeletalMeshComponent* Body = Who->BodyMesh();
		const bool bClaim = Who->HasActiveSmartClaim(), bThere = bClaim && Who->IsArrivedAtSmartSlot();
		const uint32 Mark = Who->GetUniqueID();
		double Ground = 0.;
		if (bThere && bFirst) { First.Add(Mark); }
		if (bThere && !First.Contains(Mark) && !Came.Contains(Mark)) { Came.Add(Mark); ++Arrivals; }
		double Over = 0., Off = 0., Foot = 0.;
		if (Body && Body->GetBoneIndex(TEXT("pelvis")) != INDEX_NONE)
		{
			const FVector Hips = Body->GetSocketLocation(TEXT("pelvis"));
			Ground = (Hips-Who->FloorPoint()).Dot(Up);
			const FVector Gap = !bClaim ? FVector::ZeroVector : Hips-(Claim.bHasSeatHip ? Claim.SeatHipWorldCm : Claim.EntryStandWorldCm);
			Over = Gap.Dot(Up);
			Off = (Gap-Up*Over).Size();
			const FVector Under = bClaim ? Claim.EntryStandWorldCm : Who->FloorPoint();
			Foot = FMath::Min((Body->GetSocketLocation(TEXT("ball_l"))-Under).Dot(Up), (Body->GetSocketLocation(TEXT("ball_r"))-Under).Dot(Up));
			// Up from the seat, and in it again a moment later: that is a jump, whatever it is called.
			if (bThere && Claim.bHasSeatHip && Off > 45.) { Rose.Add(Mark, Time); }
			else if (const double* When = Rose.Find(Mark); When && bThere && Claim.bHasSeatHip && Off < 25. && First.Contains(Mark))
			{
				if (Time-*When < 6.) { ++Bounced; }
				Rose.Remove(Mark);
			}
			// (Judged once they have settled: a quarter of a minute covers the walk in and the sitting down.)
			if (bThere && First.Contains(Mark) && (!Claim.bHasSeatHip || Who->IsSettledInSeat()))
			{
				if (Claim.bHasSeatHip) { WorstSeat = FMath::Max(WorstSeat, FMath::Max(FMath::Abs(Over-9.)-9., Off-14.)); }
				WorstFoot = FMath::Max(WorstFoot, FMath::Abs(Foot-2.));
			}
		}
		Csv += FString::Printf(TEXT("%.2f,%u,%s,%s,%d,%d,%.1f,%.1f,%.1f,%.1f,%s,%d,%.1f,%.0f,%.0f,%s,%u\n"), Time, Mark, *Who->Name(), bClaim ? *Claim.SlotName : TEXT("-"), bClaim && Claim.bHasSeatHip, bThere,
			Over, Off, Foot, bClaim ? FVector::Dist(Who->FloorPoint(), Claim.EntryStandWorldCm) : 0., *Who->Doing().Replace(TEXT(","), TEXT(";")), Who->HasDistantBody(), Ground,
			(Who->FloorPoint()-Middle).Dot(East), (Who->FloorPoint()-Middle).Dot(North), *Who->Trade(), Who->GaitSeed());
	}
	return false;
}

void FSpacePatronTake::Chase(const int32 Id, ASpaceSite& City, ACameraActor& Camera, const double Time, const double Dt)
{
	if (Csv.IsEmpty()) { Csv = TEXT("time,id,act,step,speed,short_l,short_r,there,looking,talking,together,clip,doing,close_by\n"); }
	const ASpaceNpc* Who = Subject.Get();
	int32 Looking = 0, Talking = 0, Together = 0;
	FSpaceDailyStreet::Count(Looking, Talking, Together);
	MostLooking = FMath::Max(MostLooking, Looking); MostTalking = FMath::Max(MostTalking, Talking); MostTogether = FMath::Max(MostTogether, Together);
	if (Id == 783)
	{
		int32 Gone = 0;
		if (City.Patrons()) { if (ASpaceNpc* Waiter = City.Patrons()->Waiter(Gone)) { Subject = Waiter; Who = Waiter; Laps = Gone; Shown.AddUnique(Waiter); Measure(City, *Waiter, Time); } }
	}
	else if (!Who || Time-ShownAt > (Shown.Num() == 1 ? 11. : 8.5) || !Who->HasVisibleAppearance(.5f))
	{
		// Somebody out walking first, for long enough to see how they go. Then whoever is at a stall or a window, or has stopped to talk, and so on in turn.
		const bool bWalker = Shown.Num()%3 == 0;
		double Best = 1.e9;
		const ASpaceNpc* Next = nullptr;
		for (TActorIterator<ASpaceNpc> It(City.GetWorld()); It; ++It)
		{
			const FSpaceDailyLife* Life = FSpaceDailyLife::Of(**It);
			if (!It->HasAppearance() || !Life || It->IsOutOfIt() || !It->HasVisibleAppearance(.5f) || Shown.Contains(*It) || It->IsArrivedAtSmartSlot()) { continue; }
			const bool bGoes = It->StreetVelocityCm() > 40.;
			const double Rank = FVector::Dist(It->FloorPoint(), Middle)-(Life->Act() != SpaceDaily::EAct::None ? 700. : 0.)+(bWalker == bGoes ? 0. : 2600.)-(!bWalker && Life->Company() ? 1500. : 0.);
			if (Rank < Best && Rank < 6500.) { Best = Rank; Next = *It; }
		}
		if (Next) { Subject = const_cast<ASpaceNpc*>(Next); Who = Next; Shown.Add(Next); ShownAt = Time; }
	}
	if (!Who) { return; }
	Shot.bFromAhead = true;
	// (Alongside them all the way: from one place, passers-by and a wall had most of the picture.)
	if (Id == 783 && bFramed && Laps < 2 && FParse::Param(FCommandLine::Get(), TEXT("PriorWaiterView"))) { Camera.SetActorLocationAndRotation(Lens, FRotationMatrix::MakeFromXZ(Middle-Lens, City.GetActorUpVector()).ToQuat()); Camera.GetCameraComponent()->SetFieldOfView(62.f); }
	else
	{
		FVector From, To, Board;
		const bool bPlan = Id == 783 && City.Patrons() && City.Patrons()->RoundPlan(City, From, To, Board);
		const double Off = bPlan ? FVector::Dist(Who->FloorPoint(), To) : 1.e6;
		// (Cut to it a moment before they get there.)
		if (bPlan && TableLap != Laps && Off < 260.) { TableLap = Laps; bAtTable = FrameTable(City, *Who, To, Board); TableShots += bAtTable; if (bAtTable) { Cut(City); } }
		// (Somebody stepped before the lens, and a whole serving went on behind a straw hat: then from another side.)
		if (bAtTable && bPlan)
		{
			const FVector Chest = Who->FloorPoint()+City.GetActorUpVector()*125.-TableEye;
			bool bHid = !FSpaceChaseShot::Open(*City.GetWorld(), TableEye, TableEye+Chest, Who);
			for (TActorIterator<ASpaceNpc> It(City.GetWorld()); It && !bHid; ++It)
			{
				if (*It == Who || !It->BodyMesh() || FVector::DistSquared(It->FloorPoint(), TableEye) > 500.*500.) { continue; }
				const FVector Head = It->BodyMesh()->GetSocketLocation(TEXT("head"))-TableEye, Goes = Chest.GetSafeNormal();
				const double On = Head.Dot(Goes);
				bHid = On > 0. && On < Chest.Size()-45. && (FVector::VectorPlaneProject(Head-Goes*On, City.GetActorUpVector()).Size() < 24.) && (Head-Goes*On).Dot(City.GetActorUpVector()) > -20.;
			}
			TableHid = bHid ? TableHid+Dt : FMath::Max(0., TableHid-Dt);
			if (TableHid > .6) { TableHid = -3.; const FVector Was = TableEye; if (FrameTable(City, *Who, To, Board) && FVector::DistSquared(Was, TableEye) > 80.*80.) { Cut(City); } }
		}
		if (bAtTable && Off > 300.) { bAtTable = false; Shot = {}; Shot.bFromAhead = true; }
		Shot.bStays = Id == 783;
		if (bAtTable)
		{
			Camera.SetActorLocationAndRotation(TableEye, FRotationMatrix::MakeFromXZ(TableAim-TableEye, City.GetActorUpVector()).ToQuat());
			Camera.GetCameraComponent()->SetFieldOfView(56.f);
		}
		else { Shot.Step(Camera, *Who, Dt); }
	}
	if (const FSpaceDailyLife* Life = FSpaceDailyLife::Of(*Who))
	{
		if (Life->Act() != SpaceDaily::EAct::None) { Acts.Add(static_cast<uint8>(Life->Act())); }
		// (Who stands next to them, and what for: people who stop for no reason show here.)
		FString Beside;
		for (TActorIterator<ASpaceNpc> It(City.GetWorld()); It; ++It)
		{
			const FSpaceDailyLife* Other = FSpaceDailyLife::Of(**It);
			if (*It == Who || !Other || !It->HasAppearance() || FVector::DistSquared(It->FloorPoint(), Who->FloorPoint()) > 260.*260.) { continue; }
			Beside += FString::Printf(TEXT("%u %s act %d v %.0f / "), It->GetUniqueID(), *It->Doing().Replace(TEXT(","), TEXT(";")), static_cast<int32>(Other->Act()), It->StreetVelocityCm());
		}
		const USpaceAnimInstance* Moves = Cast<USpaceAnimInstance>(Who->BodyMesh()->GetAnimInstance());
		Csv += FString::Printf(TEXT("%.3f,%u,%d,%d,%.0f,%.1f,%.1f,%d,%d,%d,%d,%s,%s,%s\n"), Time, Who->GetUniqueID(), static_cast<int32>(Life->Act()), Life->Plan().StepIndex(), Who->StreetVelocityCm(),
			Life->Shown().Short[0], Life->Shown().Short[1], Who->IsArrivedAtSmartSlot(), Looking, Talking, Together,
			Moves ? *Moves->BpMotionMatchedClipName.ToString() : TEXT("-"), *Who->Doing().Replace(TEXT(","), TEXT(";")), *Beside);
	}
}

void FSpacePatronTake::Cut(const ASpaceSite& City)
{
	if (const APlayerController* Player = City.GetWorld()->GetFirstPlayerController(); Player && Player->PlayerCameraManager) { Player->PlayerCameraManager->SetGameCameraCutThisFrame(); }
}

bool FSpacePatronTake::FrameTable(const ASpaceSite& City, const ASpaceNpc& Who, const FVector& To, const FVector& Board)
{
	const UWorld& World = *City.GetWorld();
	const FVector Up = City.GetActorUpVector(), In = FVector::VectorPlaneProject(Board-To, Up).GetSafeNormal();
	TArray<const ASpaceNpc*> Guests;
	for (TActorIterator<ASpaceNpc> It(City.GetWorld()); It; ++It) { if (*It != &Who && It->IsSeated() && It->BodyMesh() && FVector::DistSquared(It->FloorPoint(), Board) < 230.*230.) { Guests.Add(*It); } }
	const FVector Floor = Board-Up*FVector::DotProduct(Board-To, Up);
	TableAim = .55*Floor+.45*To+Up*110.;
	double Most = -1.; int32 Faces = 0;
	// (Into the light, waiter and guests were black figures before a white street.)
	FVector Sun = FVector::ZeroVector;
	if (TActorIterator<ADirectionalLight> It(City.GetWorld()); It) { Sun = FVector::VectorPlaneProject(It->GetActorForwardVector(), Up).GetSafeNormal(); }
	for (int32 I = 0; I < 24; ++I) for (const double Reach : {185., 235., 290., 350., 420.}) for (const double High : {125., 165., 205.})
	{
		const FVector Out = In.RotateAngleAxis(I*15., Up), Eye = Floor+Out*Reach+Up*High;
		if (World.OverlapBlockingTestByChannel(Eye, FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(28.f), FCollisionQueryParams(TEXT("PatronShot"), true))) { continue; }
		double Score = (FSpaceChaseShot::Open(World, Eye, Board+Up*8., &Who) ? 3. : 0.)+(FSpaceChaseShot::Open(World, Eye, To+Up*158., &Who) ? 2.5 : 0.)+(FSpaceChaseShot::Open(World, Eye, To+Up*112., &Who) ? 1.5 : 0.);
		// (The waiter faces the board: from the guests' side of it, over their shoulders if need be, and far enough off for the waiter's head to be in the picture.)
		Score += 6.5*In.Dot(Out)-1.6*Out.Dot(Sun)-(Reach < 200. ? 2. : Reach < 300. ? .8 : 0.)-(High > 180. ? .5 : 0.);
		int32 Seen = 0;
		for (const ASpaceNpc* Guest : Guests)
		{
			const FVector Head = Guest->BodyMesh()->GetSocketLocation(TEXT("head"));
			if (!FSpaceChaseShot::Open(World, Eye, Head, Guest)) { continue; }
			const double Facing = FVector::VectorPlaneProject(Eye-Head, Up).GetSafeNormal().Dot(Guest->GetActorForwardVector());
			Score += 1.+1.6*Facing; Seen += Facing > .2;
		}
		// (Somebody's head just before the lens, whether they belong to this table or the next.)
		const FVector Look = (TableAim-Eye).GetSafeNormal();
		for (TActorIterator<ASpaceNpc> It(City.GetWorld()); It; ++It)
		{
			if (*It == &Who || !It->BodyMesh() || FVector::DistSquared(It->FloorPoint(), Eye) > 330.*330.) { continue; }
			const FVector To_ = It->BodyMesh()->GetSocketLocation(TEXT("head"))-Eye;
			const double Off = To_.Dot(Look), Wide = FVector::VectorPlaneProject(To_, Look).Size();
			if (Off > -20. && Off < 210. && Wide < 30.+Off*.75) { Score -= 5.; }
			// (Two stood talking beside the table and had a third of the picture.)
			else if (!It->IsSeated() && Off > 0. && Off < Reach && Wide < 30.+Off*.62) { Score -= 2.5; }
		}
		if (Score > Most && !FSpaceChaseShot::Amid(World, Eye)) { Most = Score; TableEye = Eye; Faces = Seen; }
	}
	GuestsSeen = FMath::Max(GuestsSeen, Faces);
	UE_LOG(LogTemp, Display, TEXT("[patrons] #783 at the table: %d guests, %d faces to the lens, score %.1f"), Guests.Num(), Faces, Most);
	return Most > 3.;
}

bool FSpacePatronTake::FrameRound(const ASpaceSite& City)
{
	FVector From, To, Board;
	if (!City.Patrons()->RoundPlan(City, From, To, Board)) { return false; }
	const FVector Up = City.GetActorUpVector(), Along = FVector::VectorPlaneProject(To-From, Up);
	bFramed = true;
	// (Too far apart for one picture: then alongside them all the way.)
	if (Along.Size() > 1100.) { UE_LOG(LogTemp, Display, TEXT("[patrons] #783 counter and table %.1f m apart: followed"), Along.Size()*.01); bFramed = false; return false; }
	const FVector Centre = (From+To)*.5+Up*95., Way = Along.GetSafeNormal();
	const double Off = FMath::Max(380., (Along.Size()+190.)/1.1);
	// Where a waiter may walk, to any table they serve from this counter: the lens stood in the doorway of the second trip, and they behind it. -PriorRoundEye
	static const bool bPriorEye = FParse::Param(FCommandLine::Get(), TEXT("PriorRoundEye"));
	TArray<TArray<FVector>> Trips;
	if (!bPriorEye)
	{
		for (const auto& Place : City.PassageWalks()->Activity.Places())
		{
			for (const auto& Slot : Place.Slots)
			{
				if (Slot.Use != FSpaceQuarterActivity::EUse::Seat || Trips.Num() > 24) { continue; }
				const FVector Seat = City.ToWorld(Slot.Point);
				if (FVector::DistSquared(Seat, From) < 1500.*1500.) { Trips.Add(City.Patrons()->RouteTo(City, From, Seat)); Trips.Last().Insert(From, 0); Trips.Last().Add(Seat); }
				break;
			}
		}
		Trips.Add({From, To});
	}
	const auto InTheirWay = [&](const FVector& Eye)
	{
		const FVector Low = Eye-Up*(Eye-From).Dot(Up);
		for (const TArray<FVector>& Trip : Trips) { for (int32 I = 1; I < Trip.Num(); ++I) { if (FMath::PointDistToSegment(Low, Trip[I-1], Trip[I]) < 170.) { return true; } } }
		return false;
	};
	double Most = -1.;
	for (const double Turn : {90., -90., 70., -70., 110., -110., 50., -50., 130., -130., 25., -25., 155., -155.}) for (const double High : {60., 110., 170.}) for (const double Further : {0., 160., 320.})
	{
		const FVector Eye = Centre+Way.RotateAngleAxis(Turn, Up)*(Off+Further)+Up*High;
		if (City.GetWorld()->OverlapBlockingTestByChannel(Eye, FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(30.f), FCollisionQueryParams(TEXT("PatronShot"), true))) { continue; }
		if (InTheirWay(Eye)) { continue; }
		double Score = (High > 150. ? 0. : .4)-Further*.004;
		for (const double Share : {0., .25, .5, .75, 1.}) for (const double Level : {150., 105., 45.})
		{
			if (FSpaceChaseShot::Open(*City.GetWorld(), Eye, FMath::Lerp(From, To, Share)+Up*Level, nullptr, 25.)) { Score += Level > 100. ? 1.2 : .5; }
		}
		if (FSpaceChaseShot::Open(*City.GetWorld(), Eye, Board+Up*8., nullptr, 25.)) { Score += 2.; }
		if (Score > Most) { Most = Score; Lens = Eye; }
	}
	if (Most < 0.) { bFramed = false; return false; }
	Middle = Centre-Up*10.;
	FHitResult Met;
	Stand = City.GetWorld()->LineTraceSingleByChannel(Met, Lens, Lens-Up*360., ECC_Visibility, FCollisionQueryParams(TEXT("PatronShot"), true)) ? Met.ImpactPoint : Lens-Up*180.;
	UE_LOG(LogTemp, Display, TEXT("[patrons] #783 counter and table %.1f m apart, seen from %.1f m, %.1f of 16.9 clear, off %d ways to tables"), Along.Size()*.01, .01*FVector::Dist(Lens, Centre), Most, Trips.Num());
	return true;
}

void FSpacePatronTake::Measure(const ASpaceSite& City, const ASpaceNpc& Who, const double Time)
{
	using namespace SpaceDaily;
	const FSpaceDailyLife* Life = FSpaceDailyLife::Of(Who);
	const USkeletalMeshComponent* Body = Who.BodyMesh();
	if (!Life || !Body) { return; }
	if (Tray.IsEmpty()) { Tray = TEXT("time,act,step,speed,item_l,item_r,tilt_l,tilt_r,off_l,off_r,set_out,gap,bump\n"); }
	const FVector Up = City.GetActorUpVector(), Feet = Who.FloorPoint();
	const UWorld& World = *City.GetWorld();
	double Tilt[2] = {}, Off[2] = {};
	int32 Item[2] = {};
	const auto Dish = [](const EItem One) { return One == EItem::Tray || One == EItem::Plate || One == EItem::Bowl; };
	for (int32 Side = 0; Side < 2; ++Side)
	{
		const USceneComponent* Part = Life->Thing(Side);
		const EItem Has = Life->Shown().Shown.Item[Side];
		Item[Side] = static_cast<int32>(Has);
		if (!Part) { continue; }
		Tilt[Side] = FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(Part->GetUpVector().Dot(Up), -1., 1.)));
		// (From the palm to the nearest point of it: a tray is wide.)
		const FVector Palm = Body->GetSocketLocation(Side ? TEXT("middle_01_r") : TEXT("middle_01_l"));
		const FTransform At = Part->GetComponentTransform();
		Off[Side] = FMath::Sqrt(Part->CalcBounds(FTransform::Identity).GetBox().ComputeSquaredDistanceToPoint(At.InverseTransformPosition(Palm)))*At.GetScale3D().X;
		if (Dish(Has) && Life->Act() != EAct::TrayUnder && Life->Act() != EAct::TrayBack && Life->Act() != EAct::TrayAside) { ++Carried; MostTilt = FMath::Max(MostTilt, Tilt[Side]); MostOff = FMath::Max(MostOff, Off[Side]); }
	}
	FCollisionQueryParams Query(TEXT("WaiterMeasure"), true, &Who);
	for (TActorIterator<APawn> It(City.GetWorld()); It; ++It) { if (FVector::DistSquared(It->GetActorLocation(), Feet) < 500.*500.) { Query.AddIgnoredActor(*It); } }
	double Gap = 0.; int32 Out = 0;
	for (const auto& One : Life->SetOut())
	{
		if (!Dish(One.Key)) { continue; }
		++Out;
		const FBox Box = One.Value->CalcBounds(FTransform::Identity).GetBox();
		const FVector Under = One.Value->GetComponentLocation()+Up*Box.Min.Z*One.Value->GetComponentScale().Z;
		FHitResult Hit;
		const double Here = World.LineTraceSingleByChannel(Hit, Under+Up*9., Under-Up*30., ECC_Visibility, Query) ? 9.-Hit.Distance : -30.;
		if (FMath::Abs(Here) > FMath::Abs(Gap)) { Gap = Here; }
	}
	SetDowns = FMath::Max(SetDowns, Out);
	if (FMath::Abs(Gap) > FMath::Abs(WorstGap)) { WorstGap = -Gap; }
	// From the ankles to the hip: stools, chairs and table legs, not the board they lean over.
	FString Bump;
	TArray<FOverlapResult> Met;
	if (World.OverlapMultiByChannel(Met, Feet+Up*38., FQuat::FindBetweenNormals(FVector::UpVector, Up), ECC_Pawn, FCollisionShape::MakeCapsule(13.f, 28.f), Query))
	{
		for (const FOverlapResult& One : Met) { if (One.bBlockingHit && One.GetComponent()) { Bump = One.GetComponent()->GetName(); break; } }
	}
	if (!Bump.IsEmpty()) { ++Bumps; Bumped = Bump; }
	Tray += FString::Printf(TEXT("%.3f,%d,%d,%.0f,%d,%d,%.1f,%.1f,%.1f,%.1f,%d,%.1f,%s\n"), Time, static_cast<int32>(Life->Act()), Life->Plan().StepIndex(), Who.StreetVelocityCm(),
		Item[0], Item[1], Tilt[0], Tilt[1], Off[0], Off[1], Out, Gap, *Bump);
}

bool FSpacePatronTake::Finish(const int32 Id, const FString& ShotDir, FString& Note)
{
	FFileHelper::SaveStringToFile(Csv, *(ShotDir/FString::Printf(TEXT("patrons_%d.csv"), Id)));
	FSpaceDailyLife::bNobodyThere = false;
	if (Id == 827) { FSpaceCarryYards::bAtOnce = false; Note = FString::Printf(TEXT("cart found %d, people %d, loads moved %d"), bFramed, CartPeople, CartMoved); return CartMoved > 0; }
	Note += FString::Printf(TEXT(" seen: head %d, a hand %d of %d looks%s;"), Heads, Hands, Looks, InSight() ? TEXT("") : TEXT(", NOT IN SIGHT"));
	if (DrawnLooks > 0) { Note += FString::Printf(TEXT(" by what is drawn: head %d of %d;"), DrawnHeads, DrawnLooks); }
	if (Id == 783)
	{
		FFileHelper::SaveStringToFile(Tray, *(ShotDir/TEXT("waiter_783.csv")));
		SpaceDailyRain::bHoldDry = false;
		if (Refusals.IsEmpty()) { Refusals = TEXT("never asked"); }
		Note += TEXT(" ")+Refusals;
		Note += FString::Printf(TEXT(" seen at the table %d times, %d guests' faces;"), TableShots, GuestsSeen);
		Note += FString::Printf(TEXT(" carried in %d frames, tray off level by %.1f deg at most, %.1f cm from the hand at most; %d things set down, off the board by %.1f cm at most; through a chair or table in %d frames (%s);"),
			Carried, MostTilt, MostOff, SetDowns, WorstGap, Bumps, *Bumped);
	}
	if (IsFollowed(Id))
	{
		Note += FString::Printf(TEXT(" people followed %d, different acts %d, rounds gone %d, at once at shops %d, talking %d, walking together %d"), Shown.Num(), Acts.Num(), Laps, MostLooking, MostTalking, MostTogether);
		UE_LOG(LogTemp, Display, TEXT("[patrons] #%d%s"), Id, *Note);
		return InSight() && (Id == 783 ? Laps >= 1 && SetDowns >= 1 && Bumps == 0 && MostTilt < 12. && FMath::Abs(WorstGap) < 2. : Shown.Num() >= 3 && Acts.Num() >= 4);
	}
	if (IsStool(Id))
	{
		FFileHelper::SaveStringToFile(Track, *(ShotDir/FString::Printf(TEXT("stool_%d.csv"), Id)));
		Note += FString::Printf(TEXT(" sat facing the table at %.1f s, hips within %.1f cm of the seat, away at %.1f s"), SatAt, SeatGap, LeftAt);
		UE_LOG(LogTemp, Display, TEXT("[patrons] #%d%s"), Id, *Note);
		return InSight() && SatAt > 0. && LeftAt > SatAt+3. && SeatGap < 16.;
	}
	if (Id == 767)
	{
		FFileHelper::SaveStringToFile(Track, *(ShotDir/TEXT("stool_767.csv")));
		Note += FString::Printf(TEXT(" one came in, sat at %.1f s and left at %.1f s;"), SatAt, LeftAt);
	}
	const bool bPassed = InSight() && (Id != 767 || (SatAt > 0. && LeftAt > SatAt+3.)) && MostPeople >= 3 && (Id == 765 || Id == 766 || MostSeated >= 2) && (Id != 766 || MostServing >= 1) && WorstSeat <= 0. && WorstFoot < 9. && Bounced == 0;
	Note += FString::Printf(TEXT(" at once %d, seated %d, serving %d, walked in %d, seat out by %.1f cm, foot %.1f cm, sat down again at once %d"), MostPeople, MostSeated, MostServing, Arrivals, WorstSeat, WorstFoot, Bounced);
	UE_LOG(LogTemp, Display, TEXT("[patrons] #%d passed=%d%s"), Id, bPassed, *Note);
	return bPassed;
}
