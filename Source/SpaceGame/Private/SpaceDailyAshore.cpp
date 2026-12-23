// Off a ship that is about to go: somebody has taken her helm, and whoever does not belong to her walks down the ramp and clear of her. (-PriorAshore: they stay.)
#include "SpaceDailyLife.h"

#include "Camera/PlayerCameraManager.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "SpaceCarryLife.h"
#include "SpaceShip.h"
#include "SpaceSite.h"

bool FSpaceDailyLife::Going(const ASpaceShip& Ship)
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorAshore"));
	return !bPrior && Ship.IsLanded() && (Ship.HasPilot() || bHelmTaken);
}

void FSpaceDailyLife::Ashore(ASpaceNpc& Who, const double Dt)
{
	const ASpaceShip* Ship = Cast<ASpaceShip>(Deck.Get());
	if (LeavesFor > 0.)
	{
		// (On their way, or standing clear of her for a while.)
		LeavesFor -= Dt;
		if (!Ship || !(Going(*Ship) || bOffAnyway) || LeavesFor > 0.) { return; }
	}
	// (Whoever has ridden along leaves at once, whether she is about to go again or not.)
	if (!Ship || !(Going(*Ship) || bOffAnyway)) { NoticedFor = 0.; if (!Ship) { bOffAnyway = false; } return; }
	// Shut in, there is no way down any more.
	if (!Ship->IsRampOpen() && !Ship->IsRampGoingOpen()) { return; }
	if (Who.Mood != ASpaceNpc::EMood::Calm || Who.bInDialogue || !Who.Site || !Who.GetWorld()) { return; }
	NoticedFor += Dt;
	// Each takes note in their own time; what is in the arms goes to its place first, if that does not take long.
	const double Slow = .5+.35*static_cast<double>(Who.GetUniqueID()%5);
	if (NoticedFor < Slow) { Heed = Heed == 0. ? .5 : Heed; return; }
	const bool bBusy = Errand && Errand->Busy();
	if (bBusy && NoticedFor < 9.) { return; }

	const FVector Up = Ship->GetActorUpVector(), Foot = Ship->RampFootM(), Here = Ship->ToShipM(Who.FloorAt);
	TArray<FVector> Route;
	if (Here.X > Foot.X+1.) { Route.Add(Ship->FromShipM(FVector(Here.X-.6, Foot.Y+FMath::Clamp(Here.Y-Foot.Y, -.45, .45), Here.Z))); }
	FVector Floor;
	if (!Who.FloorUnder(Ship->FromShipM(Foot-FVector(.6, 0., 0.)), Floor)) { Floor = Ship->FromShipM(Foot-FVector(.6, 0., 0.)); }
	Route.Add(Floor);
	const FVector Down = Floor;
	bool bFound = false;
	const double Side = Here.Y < Foot.Y ? -1. : 1.;
	FCollisionQueryParams Query(FName(TEXT("Ashore")), false, &Who);
	for (const double Out : {9., 6.5, 12.})
	{
		for (const double Way : {Side, -Side, 0.})
		{
			FVector Clear;
			const FVector To = Ship->FromShipM(Foot+FVector(-4.5-Who.Chance()*2., Way*(Out+Who.Chance()*2.), 0.));
			if (bFound || !Who.FloorUnder(To, Clear) || FMath::Abs((Clear-Down).Dot(Up)) > 60.) { continue; }
			if (Who.GetWorld()->LineTraceTestByChannel(Down+Up*70., Clear+Up*70., ECC_Visibility, Query)) { continue; }
			Route.Add(Clear); bFound = true;
		}
	}
	if (!bFound) { LeavesFor = 3.; return; }
	if (bBusy) { Errand->Drop(Who); }
	Enough(0.);
	static double Spoken = -100.;
	static int32 Line = 0;
	const double Now = Who.GetWorld()->GetTimeSeconds();
	if (Now < Spoken) { Spoken = -100.; }
	if (Now-Spoken > 12. && !bOffAnyway)
	{
		static const TCHAR* Lines[] = {TEXT("She's warming up. Everybody off."), TEXT("That's the engines. Come on, down we go."), TEXT("Mind the ramp, they're leaving."), TEXT("Right, off she goes. Out of the way.")};
		Who.Say(Lines[Line++%UE_ARRAY_COUNT(Lines)], 1500.);
		Spoken = Now;
	}
	const FVector Goal = Route.Last();
	Who.Begin(ASpaceNpc::EErrand::Browse, Goal, 9.+Who.Chance()*8., INDEX_NONE, &Route);
	// (From where it is safe they watch her go.)
	Who.ErrandFace = FVector::VectorPlaneProject(Ship->GetActorLocation()-Goal, Who.Up).GetSafeNormal();
	LeavesFor = 25.; NoticedFor = 0.;
	UE_LOG(LogTemp, Display, TEXT("[daily] %s goes off %s before she leaves"), *Who.GetName(), *Ship->GetName());
}

const ASpaceShip* FSpaceDailyLife::DeckOf(const ASpaceNpc& Who)
{
	const FSpaceDailyLife* Life = Of(Who);
	return Life && Life->bRides ? Life->Rides.Get() : Who.ShipAboard();
}

bool FSpaceDailyLife::Ride(ASpaceNpc& Who, const double Dt)
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorAshore"));
	const UWorld* World = Who.GetWorld();
	if (bPrior || !World) { return false; }
	if (!bRides)
	{
		ASpaceShip* Ship = const_cast<ASpaceShip*>(Cast<ASpaceShip>(Deck.Get()));
		if (!Ship || Who.Mood != ASpaceNpc::EMood::Calm) { DeckM = FVector::ZeroVector; return false; }
		const FVector Now = Ship->ToShipM(Who.FloorAt);
		if (Ship->IsLanded() && (DeckM.IsZero() || FVector::Dist(Now, DeckM) < 2.)) { DeckM = Now; return false; }
		// She has gone, and they were in her: where they stood before that is where they stand now.
		if (DeckM.IsZero() || !Ship->IsInCabin(Ship->FromShipM(DeckM+FVector(0., 0., .2)))) { DeckM = FVector::ZeroVector; return false; }
		if (Errand) { Errand->Drop(Who); Errand.Reset(); }
		Enough(0.);
		Who.ChatWith = nullptr; Who.Way.Reset(); Who.VisitRest.Reset();
		Who.Errand = ASpaceNpc::EErrand::None; Who.bThere = false; Who.bBentToWork = false;
		if (Who.Site) { Who.Site->People.RemoveSingle(&Who); Who.Site = nullptr; }
		Who.AddTickPrerequisiteActor(Ship);
		Rides = Ship; bRides = true; bRests = false; Falls = Ground = 0.; Deck = nullptr; LeavesFor = 0.;
		// To the nearest wall with room before it: something to lean on while she moves.
		const FVector Up = Ship->GetActorUpVector(), Floor = Ship->FromShipM(DeckM);
		double Near = 420.;
		WallM = DeckM; WallFace = Ship->GetActorQuat().UnrotateVector(Who.Facing).GetSafeNormal2D();
		FCollisionQueryParams Query(FName(TEXT("RideWall")), true, &Who);
		for (int32 I = 0; I < 8; ++I)
		{
			const FVector Way = FVector::ForwardVector.RotateAngleAxis(45.*I, FVector::UpVector), Out = Ship->GetActorQuat().RotateVector(Way);
			double Least = 1.e6, Most = 0.;
			for (const double High : {60., 105., 140.})
			{
				FHitResult Hit;
				const double Far = World->LineTraceSingleByChannel(Hit, Floor+Up*High, Floor+Up*High+Out*420., ECC_Visibility, Query) ? Hit.Distance : 1.e6;
				Least = FMath::Min(Least, Far); Most = FMath::Max(Most, Far);
			}
			if (Least < 30. || Most-Least > 9. || Least >= Near) { continue; }
			Near = Least; WallM = DeckM+Way*((Least-25.)*.01); WallFace = -Way;
		}
		UE_LOG(LogTemp, Display, TEXT("[daily] %s is still in %s as she leaves: rides along, a wall %.0f cm off"), *Who.GetName(), *Ship->GetName(), Near);
	}
	ASpaceShip* Ship = Rides.Get();
	const auto Off = [&]()
	{
		if (Ship) { Who.RemoveTickPrerequisiteActor(Ship); }
		if (bRests) { RestAt(EWhere::None, {}, 0.); }
		Enough(0.);
		bRides = bRests = false; Rides = nullptr; DeckM = FVector::ZeroVector;
	};
	// (She is lost, and they with her.)
	if (!Ship) { Off(); Who.Destroy(); return true; }

	const FVector Up = Ship->GetActorUpVector();
	Who.Up = Up;
	double Speed = 0.;
	FVector Look = Ship->GetActorQuat().RotateVector(WallFace);
	if (!bRests)
	{
		const FVector To = WallM-DeckM;
		const double Left = To.Size2D();
		if (Left > .02)
		{
			// (Backwards for the last step: the wall is to be behind them.)
			Speed = Left > .45 ? 95. : 45.;
			DeckM += To*FMath::Min(1., Speed*.01*Dt/Left);
			if (Left > .45) { Look = Ship->GetActorQuat().RotateVector(To.GetSafeNormal2D()); }
		}
		else if ((Who.Facing | Look) > .97)
		{
			bRests = true;
			RestAt(Who.GetUniqueID()%3 == 0 ? EWhere::Heels : EWhere::Wall, {}, 0.);
		}
	}
	Who.FloorAt = Ship->FromShipM(DeckM);
	Who.HomeFacing = Look; Who.PostCm = Who.FloorAt;
	if (const APlayerController* Player = World->GetFirstPlayerController(); Player && Player->PlayerCameraManager) { Who.NearCm = FVector::Dist(Player->PlayerCameraManager->GetCameraLocation(), Who.FloorAt); }

	// Down at a port, and the ramp open: they are somebody of that place from now on, and walk off like anybody else.
	if (Ship->IsLanded() && Ship->IsRampOpen())
	{
		ASpaceSite* Port = nullptr;
		for (TActorIterator<ASpaceSite> It(World); It && !Port; ++It)
		{
			if (!It->IsHidden() && It->Pads().ContainsByPredicate([&](const auto& Pad) { return FVector::Dist(Pad.CentreCm, Ship->GetActorLocation()) < Pad.SizeM*50.+900.; })) { Port = *It; }
		}
		if (Port)
		{
			Off();
			Port->People.Add(&Who);
			Who.Settle(Port, -1, true);
			Deck = Ship; DeckM = Ship->ToShipM(Who.FloorAt); bOffAnyway = true;
			UE_LOG(LogTemp, Display, TEXT("[daily] %s gets off %s at %s"), *Who.GetName(), *Ship->GetName(), *Port->SiteName());
			return false;
		}
	}
	Who.Present(Dt, Speed, Look, Look, false);
	return true;
}
