#include "SpaceDailyStreet.h"
#include "SpaceBodySteps.h"

#include "Camera/PlayerCameraManager.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "SpaceCharacter.h"
#include "SpaceDailyLife.h"
#include "SpaceSite.h"

using SpaceDaily::EAct;

TOptional<FSpaceDailyStreet::FWatcher> FSpaceDailyStreet::Watcher;

namespace
{
	/** The player's place and way; or a film's eye, where that is somewhere else than the body. */
	struct FComer { FVector At = FVector::ZeroVector, Goes = FVector::ZeroVector; uint64 Frame = 0; TWeakObjectPtr<UWorld> World; };
	const FComer& Comer(UWorld* World, const APawn* Player, const double Dt)
	{
		static FComer C;
		if (C.Frame == GFrameCounter && C.World.Get() == World) { return C; }
		const APlayerController* Eyes = World->GetFirstPlayerController();
		const bool bLens = Eyes && Eyes->PlayerCameraManager && (FSpaceDailyLife::bNobodyThere || !Player || Eyes->GetViewTarget() != Player);
		const FVector Now = bLens ? Eyes->PlayerCameraManager->GetCameraLocation() : Player ? Player->GetActorLocation() : C.At;
		const bool bOn = C.World.Get() == World && GFrameCounter-C.Frame <= 2 && FVector::DistSquared(Now, C.At) < 80.*80.;
		C.Goes = bOn ? FMath::Lerp(C.Goes, (Now-C.At)/FMath::Max(Dt, .004), .25) : FVector::ZeroVector;
		C.At = Now; C.Frame = GFrameCounter; C.World = World;
		return C;
	}
}

bool FSpaceDailyStreet::GiveRoom(ASpaceNpc& Who, const APawn* Player, const double Dt, double& Speed, FVector& Look)
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorLetBy"));
	if (bPrior || !Who.Daily || !Who.GetWorld() || Dt <= 0.) { return false; }
	FSpaceDailyLife& Life = *Who.Daily;
	const FComer& Them = Comer(Who.GetWorld(), Player, Dt);
	const FVector Up = Who.Up, All = Them.At-Who.FloorAt, Gap = FVector::VectorPlaneProject(All, Up);
	const double Far = Gap.Size();
	Life.RoomWait -= Dt;
	const bool bAsked = Life.bRoomAsked && Life.RoomLeft > 0. && Who.Mood == ASpaceNpc::EMood::Calm && Who.Sitting <= .05 && !Who.IsOutOfIt();
	if (Life.RoomLeft > 0. && Who.Mood == ASpaceNpc::EMood::Calm && Who.Sitting <= .05 && !Who.IsOutOfIt())
	{
		const FVector Was = Who.FloorAt;
		if (const FSpaceBodySteps::EAside Goes = FSpaceBodySteps::Captured(Who, Life.RoomWay*Life.RoomLeft, FVector::ZeroVector, Speed, Dt); Goes != FSpaceBodySteps::EAside::None)
		{
			if (Goes == FSpaceBodySteps::EAside::There) { Life.RoomLeft = 0.; }
			Look = Who.Facing;
			return true;
		}
		if (const FSpaceBodySteps::EAside Goes = FSpaceBodySteps::Over(Who, Life.RoomWay*Life.RoomLeft, Speed, Dt); Goes != FSpaceBodySteps::EAside::None)
		{
			Life.RoomLeft = FMath::Max(Life.RoomLeft-FVector::VectorPlaneProject(Who.FloorAt-Was, Up).Size(), .01);
			if (Goes == FSpaceBodySteps::EAside::There) { Life.RoomLeft = 0.; }
			Look = Who.Facing; // (they turned right round to go eighty centimetres, and back again after it)
			return true;
		}
	}
	if (!bAsked) { Life.bRoomAsked = false; }
	if (!bAsked && (Far > 220. || FMath::Abs(All.Dot(Up)-90.) > 130.)) { Life.RoomClose = 0.; Life.RoomLeft = 0.; return false; }
	if (Life.RoomLeft > 0.)
	{
		// (On their feet, begun and ended as a step is.)
		const FVector Was = Who.FloorAt;
		FVector Floor;
		const double Pace = FMath::Clamp(40.+3.*Life.RoomLeft, 40., 105.);
		if (Who.FloorUnder(Who.FloorAt+Life.RoomWay*38., Floor) && FMath::Abs((Floor-Who.FloorAt).Dot(Up)) < 18. && Who.Advance(Life.RoomWay, Pace, Dt))
		{
			const double Went = FVector::VectorPlaneProject(Who.FloorAt-Was, Up).Size();
			Speed = Went/FMath::Max(Dt, .001); Who.MoveDir = Life.RoomWay; Life.RoomLeft -= FMath::Max(Went, 8.*Dt);
			return true;
		}
		Life.RoomLeft = 0.;
		return false;
	}
	if (Who.Mood != ASpaceNpc::EMood::Calm || Who.bInDialogue || Who.bFighter || Who.bCrew || Who.ShipAboard() || Who.OnFlightDeck() || Who.Sitting > .05 || Who.IsOutOfIt()
		|| Who.StreetVelocity.SizeSquared() > 100. || Life.AtWork() || Life.bResting || Life.Errand || Who.bHasSmartClaim || Life.RoomWait > 0.) { Life.RoomClose = 0.; return false; }
	const FVector Goes = FVector::VectorPlaneProject(Them.Goes, Up);
	const double Pace = Goes.Size();
	const FVector Way = Pace > 50. ? Goes/Pace : Gap.GetSafeNormal(UE_SMALL_NUMBER, Who.Facing)*-1.;
	const FVector Side = Up^Way;
	const double Off = -Gap.Dot(Side), Ahead = -Gap.Dot(Way); // from the one who comes: how far beside their way, how far ahead
	Life.RoomClose = Far < 72. ? Life.RoomClose+Dt : 0.;
	const bool bInTheWay = Pace > 50. && Ahead > 0. && Ahead < 60.+.9*Pace && FMath::Abs(Off) < 52.;
	if (!bInTheWay && Life.RoomClose < .9) { return false; }
	const double To = Off < 0. ? -1. : 1.;
	const double Reach = bInTheWay ? 88.-FMath::Abs(Off) : 45.;
	const FVector Ways[] = {bInTheWay ? FVector(Side*To) : FVector(Way), bInTheWay ? FVector(Side*-To) : FVector(Side*To), bInTheWay ? FVector((Way+Side*To).GetSafeNormal()) : FVector(Side*-To)};
	Life.RoomWait = 3.;
	for (int32 I = 0; I < 3; ++I)
	{
		const double Long = bInTheWay && I == 1 ? 88.+FMath::Abs(Off) : Reach;
		// (Who stands with others keeps their place among them: that place moves.)
		if (Life.Company() ? StepOver(Who, Who.FloorAt+Ways[I]*Long) : Clear(Who, Who.FloorAt, Who.FloorAt+Ways[I]*(Long+18.)))
		{
			if (!Life.Company()) { Life.RoomWay = Ways[I]; Life.RoomLeft = Long; }
			UE_LOG(LogTemp, Display, TEXT("[room] %s %s: %.0f cm off, %.0f beside the way"), *Who.GetName(), bInTheWay ? TEXT("steps aside") : TEXT("steps back"), Far, Off);
			break;
		}
	}
	return false;
}

bool FSpaceDailyLife::MeetsEye(const ASpaceNpc& Who, const double Now)
{
	// (A waiter with both hands at the counter smiled into the player's face for fifteen seconds.)
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorStares"));
	if (bPrior || Who.bInDialogue) { return true; }
	if (Now >= EyeFrom)
	{
		EyeTill = Now+(AtWork() ? 1.1+.9*Chance() : 1.7+1.5*Chance());
		EyeFrom = EyeTill+(AtWork() ? 9.+9.*Chance() : 6.+8.*Chance());
	}
	return Now < EyeTill;
}

bool FSpaceDailyStreet::AskRoom(ASpaceNpc& Who, const ASpaceNpc& By, const FVector& Way, const TConstArrayView<FVector> Only)
{
	if (!Who.Daily || Who.Mood != ASpaceNpc::EMood::Calm || Who.bInDialogue || Who.bCrew || Who.ShipAboard() || Who.OnFlightDeck() || Who.Sitting > .05 || Who.IsOutOfIt()) { return false; }
	FSpaceDailyLife& Life = *Who.Daily;
	if (Who.StreetVelocity.SizeSquared() > 100. || Life.AtWork() || Life.bResting || Life.Errand || Who.bHasSmartClaim || Life.RoomWait > 0. || Life.RoomLeft > 0.) { return false; }
	const FVector Side = Who.Up^Way;
	const double Off = (Who.FloorAt-By.FloorAt).Dot(Side), To = Off < 0. ? -1. : 1.;
	// (Away from the way first, then across it, then on ahead and out of it.)
	const FVector Steps[] = {Side*(To*(88.-FMath::Min(FMath::Abs(Off), 60.))), Side*(-To*(88.+FMath::Abs(Off))), (Way+Side*To)*66., (Way-Side*To)*66.};
	Life.RoomWait = 3.;
	for (const FVector& Step : Only.IsEmpty() ? MakeArrayView(Steps) : Only)
	{
		FVector Floor;
		const FVector At = Who.FloorAt+Step;
		if (!Life.Company() && (!Who.FloorUnder(At, Floor) || FMath::Abs((Floor-At).Dot(Who.Up)) > 26.)) { continue; }
		if (Life.Company() ? StepOver(Who, At) : Clear(Who, Who.FloorAt, At+Step.GetSafeNormal()*18.))
		{
			if (!Life.Company()) { Life.RoomWay = Step.GetSafeNormal(); Life.RoomLeft = Step.Size(); Life.bRoomAsked = true; }
			UE_LOG(LogTemp, Display, TEXT("[room] %s lets %s by: %.0f cm off, %.0f beside the way"), *Who.GetName(), *By.GetName(), FVector::Dist(Who.FloorAt, By.FloorAt), Off);
			return true;
		}
	}
	return false;
}

bool FSpaceDailyStreet::Notice(ASpaceNpc& Who, const APawn* Player, const double Dt, const bool bMayMove, double& Speed, FVector& Look)
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorNotice")) || FParse::Param(FCommandLine::Get(), TEXT("PriorDaily"));
	if (bPrior || !Player || !Who.Daily || FSpaceDailyLife::bNobodyThere || Who.NearCm > 1600. || Who.Mood != ASpaceNpc::EMood::Calm || Who.IsOutOfIt() || Who.bInDialogue) { return false; }
	FSpaceDailyLife& Life = *Who.Daily;
	const ASpaceCharacter* Walker = Cast<ASpaceCharacter>(Player);
	const FVector Up = Who.Up, Eye = Watcher ? Watcher->At : Player->GetPawnViewLocation(), Gap = (Watcher ? Watcher->At : Player->GetActorLocation())-Who.GetActorLocation();
	const FVector Toward = FVector::VectorPlaneProject(Gap, Up).GetSafeNormal(UE_SMALL_NUMBER, Who.Facing), Aim = Watcher ? Watcher->Aim : Player->GetViewRotation().Vector();
	const double Far = Gap.Size();
	const int32 Weapon = Watcher ? Watcher->Weapon : !Walker || Walker->Held() == ESpaceItem::Hands ? 0 : Walker->IsAiming() ? 2 : 1;
	const double Bearing = FMath::Atan2(Toward.Dot(Up^Who.Facing), Toward.Dot(Who.Facing));
	Life.NodWait -= Dt; Life.WaryWait -= Dt;
	if (Life.Nods() && FMath::Abs(Bearing) < 1.2) { Life.Heed = FMath::Clamp(Bearing, -.9, .9); }

	// --- a weapon pointed at them. (The watch have words of their own for it, and their own weapons.)
	const bool bCovered = Weapon == 2 && !Who.bFighter && !Who.bCrew && Far < 1300.
		&& Aim.Dot((Who.GetActorLocation()+Up*20.-Eye).GetSafeNormal()) > FMath::Cos(FMath::Atan2(75., FMath::Max(Far, 60.)));
	// (It takes a moment to see it; and once it is down again a while until anybody believes it.)
	Life.Shy = bCovered ? FMath::Min(1., Life.Shy+Dt/(.25+.35*((Who.AppearanceSeed>>3)%10)*.1)) : Life.Shy;
	Life.Calm = bCovered ? 0. : Life.Calm+Dt;
	if (Life.Shy >= 1. && Life.Calm < 2.2)
	{
		const EAct Doing = Life.Act();
		if (Doing != EAct::BackOff && Doing != EAct::BackOffOne)
		{
			if (Life.FreeHands()) { Life.Once((Who.AppearanceSeed>>5)&1 ? EAct::BackOff : EAct::BackOffOne, 60.); }
			else { Life.Enough(0.); }
			if (Life.Backed <= 0.) { UE_LOG(LogTemp, Display, TEXT("[notice] %s is covered from %.0f cm"), *Who.GetName(), Far); }
		}
		// (Whatever they were at with others, or leaning on, is over: they are not going back to that spot.)
		if (Life.Company()) { for (const TSharedPtr<FGroup>& Group : TArray<TSharedPtr<FGroup>>(Groups())) { if (Group->Members.ContainsByPredicate([&](const FMember& M) { return M.Who == &Who && !M.bGone; })) { Part(*Group); } } }
		if (!bMayMove) { return false; }
		Look = Toward; Speed = 0.;
		// Backwards, away from it, never quite in a line; until there is room between them, or a wall behind.
		if (bCovered && Life.Backed < 330. && Far < 900.)
		{
			const FVector Side = Up^Toward;
			const FVector Way = (-Toward+Side*(((Who.AppearanceSeed>>7)&1) ? .28 : -.28)).GetSafeNormal();
			const double Pace = 62.*FMath::SmoothStep(0., 30., Life.Backed+6.)*(1.-.6*FMath::SmoothStep(240., 330., Life.Backed));
			const FVector Was = Who.FloorAt;
			FVector Behind;
			if (Who.FloorUnder(Who.FloorAt+Way*45., Behind) && FMath::Abs((Behind-Who.FloorAt).Dot(Up)) < 18. && Who.Advance(Way, Pace, Dt))
			{
				Speed = FVector::VectorPlaneProject(Who.FloorAt-Was, Up).Size()/FMath::Max(Dt, .001);
				Who.MoveDir = Way; Life.Backed += Speed*Dt;
			}
			else { Life.Backed = 330.; }
		}
		return true;
	}
	if (Life.Shy > 0. && Life.Calm >= 2.2)
	{
		Life.Shy = 0.; Life.Backed = 0.;
		if (Life.Act() == EAct::BackOff || Life.Act() == EAct::BackOffOne) { Life.Enough(0.); }
		Life.NodWait = 30.;
	}

	// --- one that is only carried in the hand: it is watched till it is past, by whoever it comes near. Those on their way stop for it,
	// and give ground if it is close; the rest go on with what they are at, with an eye on it.
	if (Weapon > 0 && !Who.bFighter && !Who.bCrew && Life.WaryWait <= 0. && Far < 650. && Toward.Dot(Who.Facing) > .1)
	{
		Life.Wary = 2.8+3.2*Life.Chance(); Life.WaryWait = 40.+40.*Life.Chance(); Life.Backed = 0.;
		UE_LOG(LogTemp, Display, TEXT("[notice] %s eyes a weapon at %.0f cm"), *Who.GetName(), Far);
	}
	if (Life.Wary > 0.)
	{
		Life.Wary = Weapon > 0 ? Life.Wary-Dt : FMath::Min(Life.Wary-Dt, .6);
		if (FMath::Abs(Bearing) < 1.9) { Life.Heed = FMath::Clamp(Bearing, -.9, .9); }
		if (Life.Wary <= 0.) { Life.Backed = 0.; }
		if (bMayMove && !Life.Company())
		{
			Look = Toward; Speed = 0.;
			if (Far < 240. && Life.Backed < 70.)
			{
				FVector Behind;
				const FVector Was = Who.FloorAt;
				if (Who.FloorUnder(Who.FloorAt-Toward*45., Behind) && FMath::Abs((Behind-Who.FloorAt).Dot(Up)) < 18. && Who.Advance(-Toward, 46., Dt))
				{
					Speed = FVector::VectorPlaneProject(Who.FloorAt-Was, Up).Size()/FMath::Max(Dt, .001);
					Who.MoveDir = -Toward; Life.Backed += Speed*Dt;
				}
				else { Life.Backed = 70.; }
			}
			return true;
		}
	}

	// --- somebody they meet: a glance, and a nod for it, from those who are the kind.
	if (Life.NodWait <= 0. && Far < 420. && Far > 120. && Toward.Dot(Who.Facing) > .55 && Aim.Dot(-Toward) > .5)
	{
		const uint32 Kind = HashCombineFast(Who.AppearanceSeed, 0x33c1d5u)%100u;
		Life.NodWait = 45.+50.*Life.Chance();
		if (Kind < 55 && Weapon == 0)
		{
			const bool bHand = Kind < 16 && Life.FreeHands();
			if (bHand) { Life.Once(EAct::NodHand, 1.6); }
			else if (Life.Hands().Idle()) { Life.Once(EAct::NodTo, 1.2); }
			else { Life.Nod(); }
			UE_LOG(LogTemp, Display, TEXT("[notice] %s nods%s at %.0f cm"), *Who.GetName(), bHand ? TEXT(" with a hand") : TEXT(""), Far);
		}
	}
	return false;
}
