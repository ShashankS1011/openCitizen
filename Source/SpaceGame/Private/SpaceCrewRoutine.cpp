// What the ship's company do with a quiet watch: rounds of her machinery between spells at their stations.

#include "SpaceCrewRoutine.h"
#include "SpaceAnimInstance.h"
#include "SpaceEconomy.h"
#include "SpaceNavigatorChair.h"
#include "SpaceDayTrip.h"
#include "SpaceShip.h"
#include "SpaceSite.h"
#include "SpaceWyvernCabin.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

namespace
{
	using EDuty = ASpaceNpc::FDuty::EKind;

	/** How much a hand of this trade has to do with a machine; 0 for none of their business. */
	double Interest(const int32 Trade, const ESpaceBay Bay)
	{
		if (Trade == static_cast<int32>(FSpaceCrew::ERole::Engineer))
		{
			return Bay == ESpaceBay::CargoRack ? .3 : Bay == ESpaceBay::Turret ? .5 : 1.;
		}
		if (Trade == static_cast<int32>(FSpaceCrew::ERole::Quartermaster))
		{
			return Bay == ESpaceBay::CargoRack ? 1.6 : Bay == ESpaceBay::FuelTank || Bay == ESpaceBay::Utility ? 1. : .15;
		}
		if (Trade == static_cast<int32>(FSpaceCrew::ERole::Gunner)) { return Bay == ESpaceBay::Turret ? 1.6 : Bay == ESpaceBay::PowerPlant ? .6 : .2; }
		return .5;
	}

	/** Whether someone can stand at this machine and work the controls on the front of it. */
	bool Workable(const FSpaceShipClass& Kind, const FSpaceBay& Bay)
	{
		const double Height = Bay.PanelM.Z - Bay.StandM.Z, Reach = FVector::Dist2D(Bay.PanelM, Bay.StandM);
		return Bay.IsFitted() && Height >= .95 && Height <= 1.8 && Reach >= .35 && Reach <= .85 && Kind.RoomOf(Bay.StandM) >= 0;
	}

	ASpaceNpc::FDuty AtMachine(const FSpaceBay& Bay, const FString& Words, const double Pace)
	{
		ASpaceNpc::FDuty Duty;
		Duty.Kind = EDuty::Chore;
		Duty.AtM = Bay.StandM;
		Duty.FaceM = (Bay.PanelM - Bay.StandM).GetSafeNormal2D(UE_SMALL_NUMBER, FVector::RightVector);
		Duty.HandM = Bay.PanelM;
		Duty.Words = Words;
		Duty.Pace = Pace;
		return Duty;
	}
}

bool FSpaceCrewWatch::RealSeat(const FSpaceShipClass& Kind, const FVector& SeatM)
{
	if (FVector::Dist2D(Kind.SeatM, SeatM) < .9) { return true; }
	for (const FSpacePostSpec& Post : Kind.Posts)
	{
		if (Post.bSeat && FVector::Dist2D(Post.SeatM, SeatM) < .9) { return true; }
	}
	// (A gunner's seat hangs under their own mount.)
	return Kind.Turrets.ContainsByPredicate([&](const FSpaceTurretSpec& Each) { return FVector::Dist2D(Each.MountM, SeatM) < 1.6; });
}

bool FSpaceCrewWatch::Settle(const ASpaceShip& Ship, const ASpaceNpc& Who, const TArray<ASpaceNpc*>& Standing, FRound& Round) const
{
	const FSpaceShipClass& Kind = Ship.Class();
	const auto Free = [&](const FVector& AtM)
	{
		for (const ASpaceNpc* Other : Standing)
		{
			const FRound* Theirs = Other != &Who ? Rounds.Find(Other->Name()) : nullptr;
			if (Theirs && Theirs->bSettled && FVector::Dist2D(Theirs->Home.AtM, AtM) < .85) { return false; }
		}
		return true;
	};
	// A standing post of their own trade: a bench to work at.
	for (const FSpacePostSpec& Post : Kind.Posts)
	{
		if (Post.bSeat || Post.Role != TEXT("engineer") || Who.CrewTradeOf() != static_cast<int32>(FSpaceCrew::ERole::Engineer) || !Free(Post.AtM)) { continue; }
		Round.Home = ASpaceNpc::FDuty();
		Round.Home.Kind = EDuty::Chore;
		Round.Home.AtM = Post.AtM;
		Round.Home.FaceM = Post.Faces;
		Round.Home.bKneel = true;
		Round.Home.Tool = TEXT("prop_wrench_tool");
		Round.Home.Words = TEXT("down on a knee, on a repair");
		if (Ship.CabinEquipment())
		{
			// The Wyvern's folds out of the wall: they work on it, not at the door of it.
			Round.Home.bKneel = false;
			Round.Home.Words = TEXT("at the bench, on a repair");
			Round.Home.AtM = Ship.CabinEquipment()->BenchStandM();
			Round.Home.FaceM = FVector::RightVector;
			Round.Home.HandM = FSpaceWyvernCabin::BenchWorkM();
		}
		return true;
	}
	// Else the machine nearest their trade that nobody else has.
	const FSpaceBay* Best = nullptr;
	double Worth = 0.;
	for (const FSpaceBay& Bay : Ship.Machinery().Bays())
	{
		const double Mine = Workable(Kind, Bay) && Free(Bay.StandM) ? Interest(Who.CrewTradeOf(), Bay.Kind) : 0.;
		if (Mine > Worth) { Worth = Mine; Best = &Bay; }
	}
	if (!Best) { return false; }
	Round.Home = AtMachine(*Best, FString::Printf(TEXT("minding the %s"), *Best->Name.ToLower()), 2.6);
	if (Who.CrewTradeOf() == static_cast<int32>(FSpaceCrew::ERole::Quartermaster))
	{
		Round.Home.bTally = true;
		Round.Home.Words = FString::Printf(TEXT("counting the %s against the manifest"), *Best->Name.ToLower());
		// Back a step from it, to see all of it.
		const FVector Back = Round.Home.AtM - Round.Home.FaceM*.28;
		if (Kind.RoomOf(Back) == Kind.RoomOf(Round.Home.AtM)) { Round.Home.AtM = Back; }
	}
	return true;
}

void FSpaceCrewWatch::Plan(const ASpaceShip& Ship, const TArray<ASpaceNpc*>& Standing, const ASpaceNpc* Helmsman,
	TMap<ASpaceNpc*, ASpaceNpc::FDuty>& Given, const bool bQuiet)
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorCrewRoutine"));
	if (bPrior || !bQuiet)
	{
		Rounds.Reset();
		Talk.End(40.);
		return;
	}
	const double Now = Ship.GetWorld()->GetTimeSeconds();
	for (auto It = Rounds.CreateIterator(); It; ++It)
	{
		if (!Standing.ContainsByPredicate([&](const ASpaceNpc* Each) { return Each->Name() == It.Key(); })) { It.RemoveCurrent(); }
	}
	const FSpaceShipClass& Kind = Ship.Class();
	const TArray<FSpaceBay>& Bays = Ship.Machinery().Bays();
	for (int32 Index = 0; Index < Standing.Num(); ++Index)
	{
		ASpaceNpc* Each = Standing[Index];
		const ASpaceNpc::FDuty* Set = Given.Find(Each);
		// (At the helm, at their meal, asleep, or following the captain: they stay with that.)
		if ((Set && Set->Kind != EDuty::Post) || Each == Helmsman || Each->Order() != ASpaceNpc::EOrder::Post)
		{
			Rounds.Remove(Each->Name());
			continue;
		}
		FRound* Round = Rounds.Find(Each->Name());
		if (!Round)
		{
			Round = &Rounds.Add(Each->Name());
			Round->Next = Now + 6. + 11.*Index;
		}
		// Their watch is kept somewhere that is really there: a seat she has, else her bench or one of her machines.
		if (Set && !Set->SeatM.IsZero()) { Round->bSettled = false; }
		else if (!Round->bSettled) { Round->bSettled = Settle(Ship, *Each, Standing, *Round); }
		if (Round->bOut && Now >= Round->Until)
		{
			Round->bOut = false;
			Round->Next = Now + 28. + 40.*FMath::FRand();
		}
		if (!Round->bOut && Now >= Round->Next)
		{
			// One machine they have not just seen to, with nobody else at it.
			double Best = 0.;
			int32 Pick = INDEX_NONE;
			for (int32 Which = 0; Which < Bays.Num(); ++Which)
			{
				const FSpaceBay& Bay = Bays[Which];
				if (Which == Round->Bay || !Workable(Kind, Bay)) { continue; }
				if (Round->bSettled && FVector::Dist2D(Round->Home.AtM, Bay.StandM) < .5) { continue; }
				bool bTaken = false;
				for (const ASpaceNpc* Other : Standing)
				{
					const FRound* Theirs = Other != Each ? Rounds.Find(Other->Name()) : nullptr;
					bTaken |= Other != Each && FVector::Dist2D(Theirs && Theirs->bOut ? Theirs->Duty.AtM : Other->ShipPoint(), Bay.StandM) < .85;
				}
				const double Worth = bTaken ? 0. : Interest(Each->CrewTradeOf(), Bay.Kind)*(.35 + FMath::FRand());
				if (Worth > Best) { Best = Worth; Pick = Which; }
			}
			if (Pick == INDEX_NONE) { Round->Next = Now + 9.; continue; }
			const FSpaceBay& Bay = Bays[Pick];
			Round->bOut = true;
			Round->Bay = Pick;
			Round->Duty = AtMachine(Bay, FString::Printf(TEXT("checking the %s"), *Bay.Name.ToLower()), 1.);
			Round->Until = Now + FVector::Dist2D(Each->ShipPoint(), Bay.StandM)/1.1 + 11. + 8.*FMath::FRand();
		}
		if (Round->bSettled && !Round->Home.Tool.IsNone() && Ship.CabinEquipment()) { Round->Home.AtM = Ship.CabinEquipment()->BenchStandM(); }
		if (Round->bOut) { Given.Add(Each, Round->Duty); }
		else if (Round->bSettled) { Given.Add(Each, Round->Home); }
	}
	static const bool bNoTalk = FParse::Param(FCommandLine::Get(), TEXT("NoCrewTalk"));
	if (!bNoTalk) { Talk.Plan(Ship, Standing, Given, true); }
}

void ASpaceNpc::TickChore(USpaceAnimInstance& Pose, const double Dt)
{
	const double Short = FVector::Dist2D(AtM, Doing_.AtM);
	// (Stores can be counted from beside whoever is in the way. Nothing else can.)
	const bool bAt = Doing_.Kind == EDuty::Chore && Route.IsEmpty() && Berth && (Short < .45 || (Doing_.bTally && bWayBlocked && Short < 1.9));
	// A worktop with a tool in hand, rather than a panel of controls.
	const bool bBench = bAt && !Doing_.Tool.IsNone() && !Doing_.bKneel && !Doing_.HandM.IsZero();
	const FSpaceWyvernCabin* Cabin = Berth ? Berth->CabinEquipment() : nullptr;
	const bool bTopDown = !Cabin || Cabin->DeskFraction() > .97;
	bool bSteppedUp = false;
	if (bBench)
	{
		// Up to the edge of it, once it is down.
		const double Gap = FVector::Dist2D(AtM, Doing_.AtM);
		if (Gap > .02) { AtM += (Doing_.AtM - AtM).GetSafeNormal2D()*FMath::Min(Gap, .42*Dt); }
		FaceM = Doing_.FaceM;
		bSteppedUp = bTopDown && Gap < .06;
		if (Gap > .05) { Pose.GroundVelocity = FVector2D(.42*FVector::DotProduct((Doing_.AtM - AtM).GetSafeNormal2D(), Doing_.FaceM), 0.); }
	}
	else if (bAt && Short > .03 && Short < .45 && StepUpFor < 1.4)
	{
		// The last half pace, to stand where the work is.
		StepUpFor += Dt;
		const FVector Way = (Doing_.AtM - AtM).GetSafeNormal2D();
		AtM += Way*FMath::Min(Short, .42*Dt);
		Pose.GroundVelocity = FVector2D(.42*FVector::DotProduct(Way, FaceM.GetSafeNormal2D()), 0.);
	}
	if (!Route.IsEmpty()) { StepUpFor = 0.; }
	BenchHands = FMath::FInterpConstantTo(BenchHands, bSteppedUp ? 1.f : 0.f, static_cast<float>(Dt), 1.7f);
	if (Doing_.Kind == EDuty::Chore)
	{
		// The station they have left is no longer holding their arms or their hips.
		Pose.Bridge.bInSmartObjectSlot = false;
		Pose.Bridge.ActiveSlotKind = NAME_None;
		Pose.Bridge.bHasSeatHipTarget = false;
		Pose.Bridge.HandIKAlpha = 0.f;
		Pose.Bridge.bHasLookAtTarget = bAt && !Doing_.HandM.IsZero();
		if (Pose.Bridge.bHasLookAtTarget) { Pose.Bridge.LookAtWorldCm = Berth->FromShipM(Doing_.HandM); }
		if (Pose.IsShipErgonomicPoseActive()) { Pose.SetShipErgonomicPose(FSpaceShipErgonomicPoseTarget()); }
		if (bBench && BenchHands > 0.f)
		{
			const FVector Middle = Berth->FromShipM(Doing_.HandM);
			const FVector Across = FVector::CrossProduct(Up, Berth->GetActorQuat().RotateVector(Doing_.FaceM)).GetSafeNormal();
			Pose.Bridge.bInSmartObjectSlot = true;
			Pose.Bridge.ActiveSlotKind = SpaceNpcSlotIds::StandWorkbenchRepair();
			Pose.Bridge.LeftHandIKWorldCm = Middle - Across*15.;
			Pose.Bridge.RightHandIKWorldCm = Middle + Across*15.;
			Pose.Bridge.HandIKAlpha = BenchHands;
		}
	}
	Pose.bAttending = bAt;
	if (Doing_.Kind != EDuty::Chore) { Pose.Tablet = {}; }
	Pose.bKneelToJob = bAt && Doing_.bKneel && bIsMetaHumanBody && Short < .08 && !bInDialogue && !StreetPeer.IsValid() && !IsOutOfIt();
	if (Pose.bKneelToJob) { Pose.Bridge.bHasLookAtTarget = false; } // (their eyes are on it already)
	if (Pose.IsAtWork() || !bAt) { Pose.ClearWork(); }
	// The tool comes to hand as they settle to it, and is put by before they walk off.
	// (The quartermaster's tablet goes everywhere with them, in the hand they do not work with.)
	static const FName TabletId(TEXT("prop_datapad_left"));
	static const bool bNoTablet = FParse::Param(FCommandLine::Get(), TEXT("PriorTally"));
	const bool bTablet = !bNoTablet && bIsMetaHumanBody && Doing_.Kind == EDuty::Chore && Doing_.Tool.IsNone() && !Doing_.bKneel
		&& CrewTrade == static_cast<int32>(FSpaceCrew::ERole::Quartermaster) && !IsOutOfIt();
	const bool bTally = bTablet && bAt && Doing_.bTally;
	const FName Tool = bTablet ? TabletId : bAt && (!bBench || bTopDown) ? Doing_.Tool : NAME_None;
	if (Tool != ChoreTool)
	{
		ChoreTool = Tool;
		SyncHeldPropVisual(Tool);
	}
	if (Doing_.Kind == EDuty::Chore) { Pose.Bridge.HeldPropId = Tool; }

	Pose.Tablet.bHeld = bTablet;
	if (bTally)
	{
		// Down the list for a while, a line or two ticked off, then up at the shelves to see that it is there.
		TallyFor -= Dt;
		if (TallyFor <= 0.)
		{
			bTallyAway = !bTallyAway;
			TallyFor = bTallyAway ? 1.7 + 1.9*FMath::FRand() : 4.2 + 4.6*FMath::FRand();
			TallyAt = FVector2D(110.*(FMath::FRand()-.5), 95.*(FMath::FRand()-.42));
		}
	}
	else { bTallyAway = false; TallyFor = 3.; }
	Pose.Tablet.bReading = bTally && !StreetPeer.IsValid() && !bInDialogue;
	Pose.Tablet.bAway = bTallyAway;
	if (Pose.Tablet.bReading)
	{
		const FVector In = Berth->GetActorQuat().RotateVector(Doing_.FaceM).GetSafeNormal();
		const FVector Across = FVector::CrossProduct(Up, In).GetSafeNormal();
		Pose.Bridge.bHasLookAtTarget = true;
		Pose.Bridge.LookAtWorldCm = bTallyAway ? Berth->FromShipM(Doing_.HandM) + Across*TallyAt.X + Up*TallyAt.Y
			: FloorAt + In*36. - Across*4. + Up*(114.*GetActorScale3D().Z);
	}

	// Look it over, then a few controls in turn with a moment to read the answer after each.
	const bool bWasActive = ChoreStroke.Active();
	if (bAt && !bBench && !Doing_.HandM.IsZero() && !(bTally && bTallyAway))
	{
		ChoreWait -= Dt*(bTally ? 1.9 : 1.);
		if (ChoreWait <= 0. && !bWasActive)
		{
			const bool bRight = bTablet || FMath::FRand() < .8f;
			ChoreStroke.Begin(bRight, .5 + .5*(FMath::FRand()-.5), .5 + .5*(FMath::FRand()-.5));
			ChoreWait = FMath::FRand() < .4f ? 1.05 : (2.2 + 2.6*FMath::FRand())*Doing_.Pace;
		}
		const FVector In = Berth->GetActorQuat().RotateVector(Doing_.FaceM).GetSafeNormal();
		const FVector Across = FVector::CrossProduct(Up, In).GetSafeNormal();
		const auto Touch = ChoreStroke.Sample();
		// A hand's breadth of controls about the middle of the panel.
		const FVector Point = Berth->FromShipM(Doing_.HandM) + Across*(Touch.U-.5)*16. - Up*(Touch.V-.5)*12.;
		ChoreGlass = FTransform(FRotationMatrix::MakeFromXZ(In, Up).ToQuat(), Point);
	}
	else
	{
		ChoreWait = 1.6;
		ChoreStroke.Withdraw();
	}
	ChoreStroke.Tick(Dt);
	Pose.Panel.Touch = ChoreStroke.Active() ? ChoreStroke.Sample() : SpacePanelTouch::FSample();
	Pose.Panel.Glass = ChoreGlass;
}

bool ASpaceNpc::TakesPortSeat() const
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorCrewSeat"));
	return !bPrior && Berth && bIsMetaHumanBody && PersonId >= 0 && Berth->NavigatorEquipment() && Doing_.Kind == EDuty::Post && bPostSeat
		&& FVector::Dist2D(Doing_.SeatM, FVector(wyvern::navigator::SeatX, wyvern::navigator::SeatY, 0.)) < .6;
}

bool ASpaceNpc::TickPortSeat(const double Dt)
{
	const bool bWant = TakesPortSeat() && !bHasJob && !IsOutOfIt();
	if (!Berth || (!bWant && !bInPortSeat && Berth->NavigatorPerson() != PersonId)) { return false; }
	USpaceAnimInstance* Pose = Body ? Cast<USpaceAnimInstance>(Body->GetAnimInstance()) : nullptr;
	if (!Pose) { return false; }
	// Round to where the chair will meet them, once their way there is done.
	const FVector Aisle = Berth->ToShipM(Berth->NavigatorAisleCm());
	const double Gap = FVector::Dist2D(AtM, Aisle);
	if (bWant && !bInPortSeat && Route.IsEmpty() && Gap > .03 && Gap < 1.4)
	{
		const double Step = FMath::Min(Gap, .85*Dt);
		const FVector Way = (Aisle - AtM).GetSafeNormal2D();
		AtM += Way*Step;
		if (Gap > .12) { FaceM = Way; CrewSpeed = 85.; }
	}
	const bool bWas = bInPortSeat;
	const bool bNear = Route.IsEmpty() && Gap < 1.4;
	bInPortSeat = Berth->CrewNavigator(PersonId, Called, ActiveSmartClaim.ClaimHandle, SmartClaimantId, bWant && (bWas || bNear || Berth->NavigatorSeated(PersonId)), Gap < .06);
	FTransform Chair;
	if (bInPortSeat && Berth->NavigatorRoot(PersonId, Chair))
	{
		// The chair carries them: the take sits them down in it, turns with it, and gets them up again.
		FloorAt = Chair.GetLocation();
		AtM = Berth->ToShipM(FloorAt);
		Facing = Chair.GetRotation().GetForwardVector();
		FaceM = Berth->GetActorQuat().UnrotateVector(Facing);
		SetActorLocationAndRotation(FloorAt + Up*91.*GetActorScale3D().Z, FRotationMatrix::MakeFromZX(Up, Facing).ToQuat());
		if (ChoreTool != NAME_None) { ChoreTool = NAME_None; SyncHeldPropVisual(NAME_None); }
		Pose->ClearWork();
		Pose->Panel.Touch = SpacePanelTouch::FSample();
		Pose->GroundVelocity = FVector2D::ZeroVector;
		Pose->bInAir = false;
		Pose->Ride.bOn = false;
		Pose->Sea = {}; // (the chair takes it, not their legs)
		Pose->Stance = ESpaceStance::Unarmed;
		ShowGun(false);
		bGunShown = false;
		Berth->PoseNavigator(PersonId, *Pose);
		Pose->PilotChair.bPassenger = SpaceDayTrip::UsePassengerPose();
		Pose->Bridge.bStandingAtRest = false;
		Sitting = Pose->PilotChair.Sitting;
		return true;
	}
	if (bWas)
	{
		// On their feet in the aisle, and the chair's to park itself.
		bInPortSeat = false;
		Sitting = 0.;
		Pose->PilotChair = {};
		Pose->SeatPelvisOffsetZ = 0.f;
		Pose->SetShipErgonomicPose(FSpaceShipErgonomicPoseTarget());
		Pose->Bridge.bInSmartObjectSlot = false;
		Pose->Bridge.ActiveSlotKind = NAME_None;
		Pose->Bridge.bHasSeatHipTarget = false;
		Pose->Bridge.HandIKAlpha = 0.f;
		Pose->Bridge.bHasLookAtTarget = false;
		StationM = AtM;
	}
	return false;
}

void ASpaceNpc::LetGoPortSeat()
{
	if (!Berth || !bCrew || !Berth->NavigatorIsCrew() || Berth->NavigatorPerson() != PersonId) { return; }
	Berth->ForceReleaseNavigator(PersonId);
	bInPortSeat = false;
	if (USpaceAnimInstance* Pose = Body ? Cast<USpaceAnimInstance>(Body->GetAnimInstance()) : nullptr)
	{
		Pose->PilotChair = {};
		Pose->SeatPelvisOffsetZ = 0.f;
		Pose->SetShipErgonomicPose(FSpaceShipErgonomicPoseTarget());
	}
}

void ASpaceNpc::HoldForTake(const bool bBend, const bool bStand)
{
	// (A place at a bench has work of its own, and forbids both.)
	ReleaseActiveSmartClaim();
	// (With nothing to do they would look for another such place in the next frame.)
	// (Whoever looks something over bends down to it; a pause on a walk is just standing.)
	Errand = bStand ? EErrand::Stroll : EErrand::Inspect;
	bThere = true;
	Way.Reset();
	bBentToWork = bBend;
	WorkClock = 1.;
	Crouch = bStand ? 0. : 1.;
	ErrandFor = FMath::Max(ErrandFor, 5.);
}
