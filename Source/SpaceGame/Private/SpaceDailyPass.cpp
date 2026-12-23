// Going by other people (SpacePassBy.h): on every way that is walked or run, but in a fight. (-PriorPassBy: only pushed aside at the last step.)
#include "SpaceDailyLife.h"

#include "Camera/PlayerCameraManager.h"
#include "CollisionQueryParams.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "PlanetActor.h"
#include "SpaceCharacter.h"
#include "SpaceDailyStreet.h"
#include "SpaceSite.h"

double FSpaceDailyLife::SeenCm(const ASpaceNpc& Who)
{
	// (The lens can stand by them while the player is a street away. They were stepped twelve times a second then, a hand's breadth at a time,
	// broke into a run and stopped at every step, and nobody made room for anybody.)
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorPassBy"));
	const APlayerController* Player = !bPrior && Who.GetWorld() ? Who.GetWorld()->GetFirstPlayerController() : nullptr;
	return Player && Player->PlayerCameraManager ? FMath::Min(Who.NearCm, FVector::Dist(Player->PlayerCameraManager->GetCameraLocation(), Who.GetActorLocation())) : Who.NearCm;
}

bool FSpaceDailyLife::PassBy(ASpaceNpc& Who, FVector& Dir, double& Speed, const double Dt)
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorPassBy"));
	if (bPrior || !Who.Daily || !Who.GetWorld() || Dt <= 0.) { return false; }
	FSpaceDailyLife& Life = *Who.Daily;
	if (Who.Mood == ASpaceNpc::EMood::Fight || Speed < 20. || Dir.IsNearlyZero() || SeenCm(Who) > 6500.) { Life.Passing = {}; Life.PassFrame = 0; Life.StillFor = 0.; return false; }
	if (Life.PassFrame && GFrameCounter-Life.PassFrame > 20) { Life.Passing = {}; Life.StillFor = 0.; }
	Life.PassFrame = GFrameCounter;
	if (Life.GetOn(Who, Dir, Dt)) { return false; }
	const FVector Up = Who.Up, Right = Up^Dir;
	const FVector End = Who.Way.IsEmpty() ? Who.FloorAt+Dir*1.e5 : Who.Way.Last();
	TArray<SpacePassBy::FNear, TInlineAllocator<12>> Near;
	const FVector* InTheWay = nullptr; FVector InTheWayAt;
	for (const FSpaceDailyLife* Other : All())
	{
		const ASpaceNpc* Npc = Other->Self.Get();
		if (!Npc || Npc == &Who || Npc->GetWorld() != Who.GetWorld() || Npc->bAway || !Npc->IsUpright() || Npc->Sitting > .05) { continue; }
		const FVector Gap = Npc->FloorAt-Who.FloorAt;
		if (Gap.SizeSquared() > 430.*430. || FMath::Abs(Gap.Dot(Up)) > 120.) { continue; }
		// (Not round whoever they are going to, or are out with.)
		if (Who.ChatWith.Get() == Npc || Npc->ChatWith.Get() == &Who || Who.StreetPeer.Get() == Npc || FVector::DistSquared(End, Npc->FloorAt) < 105.*105. || FSpaceDailyStreet::Together(Who, *Npc)) { continue; }
		if (Near.Num() < 12) { Near.Add({Npc->GetUniqueID(), Gap.Dot(Dir), Gap.Dot(Right), Npc->StreetVelocity.Dot(Dir), Npc->StreetVelocity.Dot(Right)}); }
		if (Who.Way.Num() > 1 && FVector::DistSquared(Who.Way[0], Npc->FloorAt) < 90.*90.) { InTheWay = &Npc->FloorAt; }
	}
	// The player as well, and with more room: somebody who comes by a hand's breadth from the eye fills the whole picture.
	// (Nobody went round the player at all: they walked up to them and were pushed aside at the last step.)
	static const bool bPriorPlayer = FParse::Param(FCommandLine::Get(), TEXT("PriorPlayerRoom"));
	if (const APlayerController* Player = bPriorPlayer ? nullptr : Who.GetWorld()->GetFirstPlayerController())
	{
		const APawn* Them = Player->GetPawn();
		const auto Round = [&](const FVector& At, const FVector& Goes, const uint32 Id)
		{
			const FVector Gap = At-Who.FloorAt;
			if (Gap.SizeSquared() > 430.*430. || FMath::Abs(Gap.Dot(Up)) > 120. || FVector::DistSquared(End, At) < 190.*190. || Near.Num() >= 12) { return; }
			Near.Add({Id, Gap.Dot(Dir), Gap.Dot(Right), Goes.Dot(Dir), Goes.Dot(Right), 46.});
			if (Who.Way.Num() > 1 && FVector::DistSquared(Who.Way[0], At) < 120.*120.) { InTheWayAt = At; InTheWay = &InTheWayAt; }
		};
		if (Them && Them->IsA<ASpaceCharacter>()) { Round(Them->GetActorLocation()-Up*90., Them->GetVelocity(), 1u); }
		// (And round an eye that is somewhere else than its body: a film's camera, a still's.)
		if (Player->PlayerCameraManager && (bNobodyThere || Player->GetViewTarget() != Them))
		{
			const FVector Lens = Player->PlayerCameraManager->GetCameraLocation()-Up*160.;
			if (!Them || FVector::DistSquared(Lens, Them->GetActorLocation()-Up*90.) > 120.*120.) { Round(Lens, FVector::ZeroVector, 2u); }
		}
	}
	static const bool bPriorKnot = FParse::Param(FCommandLine::Get(), TEXT("PriorKnot"));
	Life.Apart_ = FMath::FInterpConstantTo(Life.Apart_, bPriorKnot || Life.Errand ? 1. : SpacePassBy::Follows(Who.GetUniqueID(), Speed, Near.GetData(), Near.Num()), Dt, .5);
	if (Near.IsEmpty() && !Life.Passing.Busy()) { Speed *= Life.Apart_; return false; }
	FCollisionQueryParams Query(SCENE_QUERY_STAT(DailyPassBy), false, &Who);
	const FQuat Upright = FQuat::FindBetweenNormals(FVector::UpVector, Up);
	const auto Sweep = [&](const FVector& From, const FVector& To, FHitResult& Hit)
	{
		// (Scenery only: the people are seen to above.)
		FCollisionResponseParams Scenery; Scenery.CollisionResponse.SetResponse(ECC_Pawn, ECR_Ignore);
		return Who.GetWorld()->SweepSingleByChannel(Hit, From+Up*98., To+Up*98., Upright, ECC_Visibility, FCollisionShape::MakeCapsule(20.f, 62.f), Query, Scenery);
	};
	// Somebody stands on a corner of their way: it is cut, if the next one can be reached from here.
	if (InTheWay && FVector::DistSquared(Who.Way[0], Who.FloorAt) < 190.*190.)
	{
		FHitResult Hit;
		if (!Sweep(Who.FloorAt, Who.Way[1], Hit)) { Who.Way.RemoveAt(0); }
	}
	Life.Passing.Step(Dt, Speed, Near.GetData(), Near.Num(), [&](const double Side)
	{
		double Free = 210.;
		for (const double On : {0., 110.})
		{
			FHitResult Hit;
			const FVector From = Who.FloorAt+Dir*On;
			if (Sweep(From, From+Right*(Side*210.), Hit)) { Free = FMath::Min(Free, Hit.bStartPenetrating ? 0. : FMath::Max(0., Hit.Distance-4.)); }
		}
		for (double Off = 50.; Off <= Free; Off += 50.)
		{
			// (Nobody goes round somebody over the edge of a quay.)
			FVector Floor;
			const FVector At = Who.FloorAt+Dir*60.+Right*(Side*Off);
			if (!Who.FloorUnder(At, Floor) || FMath::Abs((Floor-At).Dot(Up)) > 32.) { Free = Off-50.; break; }
		}
		return Free;
	});
	Dir = Dir.RotateAngleAxis(FMath::RadiansToDegrees(Life.Passing.Slant), Up);
	Speed *= FMath::Min(Life.Passing.Slow, Life.Apart_);
	return Life.Passing.Busy();
}

bool FSpaceDailyLife::Squeezes(const ASpaceNpc& Who) { return Who.Daily && (Who.Daily->StillFor > 1.6 || GoesUpClose(Who)); }

bool FSpaceDailyLife::GoesUpClose(const ASpaceNpc& Who)
{
	// (Everybody stops half a metre short of whatever is before them. A waiter's place is a foot from the table: they stood behind the guests with
	// the tray for half a minute, went round to the other side and stood there, and took it all away again.)
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorCloseUp"));
	return !bPrior && Who.Daily && Who.Daily->bDuty && Who.Mood == ASpaceNpc::EMood::Calm && Who.Way.Num() <= 1
		&& FVector::DistSquared(Who.FloorAt, Who.ErrandAt) < 110.*110.;
}

bool FSpaceDailyLife::FeelsForFloor(const ASpaceNpc& Who, const double Now) const
{
	// (Everybody who stood about asked for it anew every frame, six looks at the ground each time: a third of what a town's people cost.)
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorStandFloor"));
	if (bPrior || Now >= LevelTill || FVector::DistSquared(Who.FloorAt, LevelAt) > 1.) { return true; }
	// One look instead of six: is it still the same ground, as far down? (Land that loads finer, a lift, a ramp coming open: at once.)
	FHitResult Hit;
	const bool bHit = Under(Who, Hit);
	const UPrimitiveComponent* On = bHit ? Hit.GetComponent() : nullptr;
	return On != LevelOn.Get() || (On && FMath::Abs(Hit.Distance-LevelOff) > .3);
}

bool FSpaceDailyLife::Under(const ASpaceNpc& Who, FHitResult& Hit)
{
	FCollisionQueryParams Query(FName(TEXT("StandsOn")), false, &Who);
	FCollisionResponseParams Things; Things.CollisionResponse.SetResponse(ECC_Pawn, ECR_Ignore);
	return Who.GetWorld()->LineTraceSingleByChannel(Hit, Who.FloorAt+Who.Up*60., Who.FloorAt-Who.Up*60., ECC_Visibility, Query, Things);
}

void FSpaceDailyLife::FloorIsLevel(const ASpaceNpc& Who, const double Now)
{
	// (Not all of them in the same frame.)
	LevelAt = Who.FloorAt; LevelTill = Now+.45+.02*(Who.GetUniqueID()%11);
	FHitResult Hit;
	const bool bHit = Under(Who, Hit);
	LevelOn = bHit ? Hit.GetComponent() : nullptr; LevelOff = bHit ? Hit.Distance : 0.;
	// (On something that can move they feel for it all the time.)
	if (LevelOn.IsValid() && LevelOn->Mobility == EComponentMobility::Movable && LevelOn->GetOwner() != Who.Site.Get() && !LevelOn->GetOwner()->IsA<APlanetActor>()) { LevelTill = -1.; }
}

bool FSpaceDailyLife::LetsPast(const ASpaceNpc& Who, const double Dt)
{
	// (Two who had been looking at a stall set off into three walking by, and all five went down the arcade in one knot.)
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorLetsPast"));
	if (bPrior || Who.Mood != ASpaceNpc::EMood::Calm || Who.bCrew || bDuty || bInCompany || Errand || Who.ShipAboard() || Who.OnFlightDeck() || Who.Way.IsEmpty() || SeenCm(Who) > 4000.) { return false; }
	if (Who.StreetVelocity.SizeSquared() > 25.*25.) { LetFor = 0.; return false; }
	if (LetFor > 5.) { return false; }
	const FVector Up = Who.Up;
	FVector Dir = FVector::VectorPlaneProject(Who.Way[0]-Who.FloorAt, Up);
	if (Dir.Size() < 60. && Who.Way.Num() > 1) { Dir = FVector::VectorPlaneProject(Who.Way[1]-Who.FloorAt, Up); }
	if (Dir.Size() < 150.) { return false; }
	Dir.Normalize();
	for (const FSpaceDailyLife* Other : All())
	{
		const ASpaceNpc* Npc = Other->Self.Get();
		if (!Npc || Npc == &Who || Npc->GetWorld() != Who.GetWorld() || Npc->bAway || !Npc->IsUpright() || Npc->Sitting > .05 || Npc->StreetVelocity.SizeSquared() < 45.*45.) { continue; }
		const FVector Gap = Npc->FloorAt-Who.FloorAt;
		if (Gap.SizeSquared() > 330.*330. || FMath::Abs(Gap.Dot(Up)) > 120. || FSpaceDailyStreet::Together(Who, *Npc)) { continue; }
		// Where they are in half a second and in a second and a half: near the first steps?
		for (const double In : {.5, 1.5})
		{
			const FVector Then = Gap+Npc->StreetVelocity*In;
			const double X = Then.Dot(Dir), Y = Then.Dot(Up^Dir);
			if (X > -70. && X < 190. && FMath::Abs(Y) < 105.) { LetFor += Dt; return true; }
		}
	}
	return false;
}

bool FSpaceDailyLife::GetOn(ASpaceNpc& Who, const FVector& Dir, const double Dt)
{
	if (FVector::DistSquared(Who.FloorAt, StillAt) > 35.*35.) { StillAt = Who.FloorAt; StillFor = 0.; StillAsked = 0; return false; }
	StillFor += Dt;
	if (StillFor < 1. || StillAsked > 2) { return false; }
	ASpaceNpc* By = nullptr;
	double Best = 105.;
	for (const FSpaceDailyLife* Other : All())
	{
		ASpaceNpc* Npc = const_cast<ASpaceNpc*>(Other->Self.Get()); // (one of them may be asked to step aside)
		if (!Npc || Npc == &Who || Npc->GetWorld() != Who.GetWorld() || FMath::Abs((Npc->FloorAt-Who.FloorAt).Dot(Who.Up)) > 120. || !StaysPut(*Npc)) { continue; }
		const FVector Gap = FVector::VectorPlaneProject(Npc->FloorAt-Who.FloorAt, Who.Up);
		if (Gap.Size() < Best && Gap.Dot(Dir) > .1*Gap.Size()) { Best = Gap.Size(); By = Npc; }
	}
	if (StillAsked == 0)
	{
		StillAsked = 1;
		if (!By || By->bHasSmartClaim) { return false; } // (whoever has a place there keeps it)
		const FVector Side = Who.Up^Dir;
		const double Off = (By->FloorAt-Who.FloorAt).Dot(Side), Way = Off < 0. ? -1. : 1.;
		const bool bGave = FSpaceDailyStreet::StepOver(*By, By->FloorAt+Side*(Way*(88.-FMath::Abs(Off)))) || FSpaceDailyStreet::StepOver(*By, By->FloorAt-Side*(Way*(88.+FMath::Abs(Off))));
		UE_LOG(LogTemp, Display, TEXT("[pass] %s gets no further: %s %s"), *Who.GetName(), *By->GetName(), bGave ? TEXT("steps aside") : TEXT("has no room to"));
	}
	else if (StillFor > 5.)
	{
		// (Nothing helped: they think better of it, and look for something else to do.)
		StillAsked = 3;
		UE_LOG(LogTemp, Display, TEXT("[pass] %s got no further for 5 s%s: turned back"), *Who.GetName(), By ? *FString::Printf(TEXT(" (%s stands there)"), *By->GetName()) : TEXT(""));
		if (By) { Who.Way.Reset(); StillFor = 0.; return true; }
	}
	return false;
}

bool FSpaceDailyLife::StaysPut(const ASpaceNpc& Who)
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorShove"));
	if (!bPrior && Who.KneelsThere()) { return true; }
	// (Aboard a ship the passages are narrow and nobody there finds a way round by this file: each gives half, as before.)
	if (bPrior || Who.Mood != ASpaceNpc::EMood::Calm || Who.ShipAboard() || Who.OnFlightDeck() || Who.StreetVelocity.SizeSquared() > 100.) { return false; }
	// (Who stands talking in the street still has the rest of their way before them.)
	if (Who.Daily && Who.Daily->bInCompany) { return true; }
	return Who.Way.IsEmpty() && ((Who.bHasSmartClaim && Who.bArrivedAtSmartSlot) || (Who.Daily && Who.Daily->bWork));
}

bool FSpaceDailyLife::GoesRound(const ASpaceNpc& Who) { return Who.Daily && Who.Daily->PassFrame && GFrameCounter-Who.Daily->PassFrame <= 1; }
