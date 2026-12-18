#include "SpaceWyvernFitter.h"

#include "CollisionQueryParams.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "SpaceFootway.h"
#include "SpaceGameMode.h"
#include "SpaceMechAudio.h"
#include "SpaceShip.h"
#include "SpaceSite.h"

namespace
{
	using FPad = ASpaceShip::FPad;
	using FPosition = planet::Vec3d;
	using FStation = wyvern::preflight::Station;
	using FStage = wyvern::preflight::Step;

	constexpr const TCHAR* MeetFitter = TEXT("I'll meet you at the port hatch, just aft of the cockpit.");
	constexpr const TCHAR* NeedPanel = TEXT("Open the panel. Let me see both lamps.");
	constexpr const TCHAR* ReadingLamps = TEXT("Hold it there. The cooler takes a second to answer.");
	constexpr const TCHAR* PassedCheck = TEXT("Both lamps are green. Close her up and you're good.");
	constexpr const TCHAR* FailedCheck = TEXT("We've got a bad reading. Take a look at the service panel.");
	constexpr const TCHAR* MissedVisit = TEXT("I can't get to your berth from here.");
	constexpr const TCHAR* StandClear = TEXT("You're set. Let me get clear.");

	bool FitterByTrade(const ASpaceNpc& Worker)
	{
		return Worker.Trade() == TEXT("mechanic") || Worker.Trade() == TEXT("engineer");
	}

	// The pad carrying this hull, never the neighbouring arrival berth.
	const FPad* CurrentStand(const ASpaceShip& Craft, const ASpaceSite* AtPort, bool bOnFinal = false)
	{
		if (!IsValid(AtPort)) { return nullptr; }
		const FVector Feet = Craft.GetActorLocation()-Craft.GetActorUpVector()*(Craft.StandM()*100.);
		double DistanceSq = 810.*810.;
		const FPad* Found = nullptr;
		for (const FPad& Pad : AtPort->Pads())
		{
			const FVector Delta = Feet - Pad.CentreCm;
			const double Vertical = FVector::DotProduct(Delta, Pad.Up);
			const double Alignment = FVector::DotProduct(Craft.GetActorUpVector(), Pad.Up);
			const double GapSq = Delta.SizeSquared() - (bOnFinal ? Vertical*Vertical : 0.);
			if (GapSq > DistanceSq) { continue; }
			if (bOnFinal)
			{
				const FVector Speed = Craft.Velocity()*.01;
				const double Climb = FVector::DotProduct(Speed,Pad.Up);
				if (!wyvern::preflight::OnFinal(Vertical*.01, Climb, Speed.SizeSquared()-Climb*Climb, Alignment)) { continue; }
			}
			else if (Alignment < .998 || FMath::Abs(Vertical) > 48.) { continue; }
			Found = &Pad;
			DistanceSq = GapSq;
		}
		return Found;
	}

	FPosition DeckLocal(const ASpaceShip& Craft, const FVector& AtCm)
	{
		const FVector P = Craft.ToShipM(AtCm);
		return { P.X,P.Y,0. };
	}

	FVector PanelTarget(const ASpaceShip& Craft, FStation At)
	{
		const auto P = wyvern::preflight::LookAt(At);
		return Craft.FromShipM(FVector(P.x,P.y,P.z));
	}

	FVector OnDeck(const ASpaceShip& Craft, const FPad& Pad, const FPosition& P)
	{
		const FVector Place = Craft.FromShipM(FVector(P.x,P.y,0.));
		return Place-Pad.Up*(FVector::DotProduct(Place-Pad.CentreCm,Pad.Up)-1.);
	}

	bool AtDeckLevel(const FPad& Pad, const FVector& Place)
	{
		return FMath::Abs(FVector::DotProduct(Place-Pad.CentreCm,Pad.Up)) < 38.;
	}

	bool WalkApron(const ASpaceShip& Craft, ASpaceNpc& Worker, const ASpaceSite& Site,
		const FPad& Pad, const FPosition& To, TArray<FVector>& Out,
		TFunctionRef<bool(const FVector&,FVector&)> FindGround)
	{
		const auto* World = Craft.GetWorld();
		const auto From = DeckLocal(Craft,Worker.Feet());
		if (!World || !AtDeckLevel(Pad,Worker.Feet()) || planet::length(To-From)>72.) { return false; }
		const FVector Up = Pad.Up;
		const FQuat Stand = FRotationMatrix::MakeFromZ(Up).ToQuat();
		FCollisionQueryParams Query(SCENE_QUERY_STAT(WyvernFitterWalk),false,&Worker);
		for (AActor* Member : Site.Folk()) { if (Member) { Query.AddIgnoredActor(Member); } }
		if (const auto* PC = World->GetFirstPlayerController()) { Query.AddIgnoredActor(PC->GetPawn()); }
		FString Obstruction;
		const bool bTrace = FParse::Param(FCommandLine::Get(),TEXT("RaiderFitterTest"));
		int32 FloorProbes = 0;
		const auto Ground = [&](const FVector& P, FVector& Height)
		{
			++FloorProbes;
			FHitResult Floor;
			if (World->LineTraceSingleByChannel(Floor,P+Up*40.,P-Up*44.,ECC_Visibility,Query))
			{
				Height = Floor.ImpactPoint;
				if (FVector::DotProduct(Floor.ImpactNormal,Up) >= .72) { return true; }
			}
			// The physical floor between slabs may be procedural terrain
			// without an apron collision mesh. Ask the resident for the
			// same foot support that Advance() will evaluate on arrival.
			else if (FindGround(P,Height) && FMath::Abs((Height-P).Dot(Up))<44.) { return true; }
			if (bTrace && Obstruction.IsEmpty())
			{
				Obstruction = FString::Printf(TEXT("footing %s at %s"),*GetNameSafe(Floor.GetComponent()),*Craft.ToShipM(P).ToString());
			}
			return false;
		};
		const auto Sweep = [&](const FPosition& A, const FPosition& B)
		{
			if (!wyvern::preflight::ClearLine(A,B)) { return .0; }
			const double Length = planet::length(B-A);
			if (Length<.01) { return Length; }
			FVector Foot, Goal;
			if (!Ground(OnDeck(Craft,Pad,A), Foot) || !Ground(OnDeck(Craft,Pad,B), Goal)) { return .0; }
			const FVector Ahead = (Goal-Foot).GetSafeNormal();
			FHitResult Hit;
			// Allow for the resident's step lookahead and the rounded turn
			// before a waypoint. A person already beside a prop needs the
			// ordinary walking radius for the first step away from it.
			const FVector Start = Foot+Up*92.;
			const FVector Finish = Goal+Up*92.+Ahead*27.;
			const auto Blocked = [&](float Radius)
			{
				return World->SweepSingleByChannel(Hit,Start,Finish,Stand,ECC_Visibility,
					FCollisionShape::MakeCapsule(Radius,60.f),Query);
			};
			double Reach=Length;
			if (Blocked(42.f) && (!Hit.bStartPenetrating || Blocked(24.f)))
			{
				if (bTrace && Obstruction.IsEmpty())
				{
					Obstruction = FString::Printf(TEXT("%s at %s"),*GetNameSafe(Hit.GetComponent()),*Craft.ToShipM(Hit.ImpactPoint).ToString());
				}
				Reach=FMath::Clamp(Hit.Distance*.01-.30,.0,FMath::Max(.0,Length-.01));
			}
			const int32 Steps=FMath::CeilToInt32(Reach/.92);
			for (int32 I=1; I<=Steps; ++I)
			{
				const FVector P=Foot+Ahead*(Reach*100.*I/Steps);
				FVector Support;
				if (!Ground(P,Support))
				{
					return Reach*(I-1)/Steps;
				}
			}
			return Reach;
		};
		const auto Route=wyvern::preflight::CrossApron(From,To,Sweep);
		TArray<FVector> Candidate;
		if (Route.Count)
		{
			for (int I=0; I<Route.Count; ++I)
			{
				FVector Floor;
				if (!Ground(OnDeck(Craft,Pad,Route.Via[I]),Floor)) { return false; }
				Candidate.Add(Floor);
			}
		}
		else
		{
			// A row of bollards or a fenced yard may require several turns
			// away from the goal. Search the same bounded strip as a guide,
			// but use the NPC visibility capsule and its forward step probe.
			using FStep = SpaceFootway::FPoint;
			const double Run = planet::length(To-From);
			if (Run<.60) { return false; }
			const auto Along = (To-From)*(1./Run);
			const FPosition Across{-Along.y,Along.x,0.};
			const auto At = [&](const FStep& P) { return From+Along*(P.X*.01)+Across*(P.Y*.01); };
			const auto Clear = [&](const FStep& A, const FStep& B)
			{
				const auto End = At(B);
				const auto Start = At(A);
				return Sweep(Start,End)>=planet::length(End-Start);
			};
			const auto Probe = [&](const FStep& Here, FStep& Next) { return Clear(Here,Next); };
			for (const auto& Step : SpaceFootway::Find(Run*100.,0.,Probe,Clear,178,465))
			{
				FVector Floor;
				if (!Ground(OnDeck(Craft,Pad,At(Step)),Floor)) { return false; }
				Candidate.Add(Floor);
			}
		}
		if (bTrace)
		{
			UE_LOG(LogTemp,Display,TEXT("[Wyvern] Fitter approach %s %d turns, %d foot probes, first obstruction %s"),
				Route.Count ? TEXT("direct") : TEXT("footway"),Candidate.Num(),FloorProbes,*Obstruction);
		}
		if (Candidate.IsEmpty()) { return false; }
		Out=MoveTemp(Candidate);
		return true;
	}

	bool FitsStand(const ASpaceShip& Craft, const FPad& Pad, const wyvern::preflight::Walk& Route)
	{
		if (!Route.Count) { return false; }
		for (int I=0; I<Route.Count; ++I)
		{
			const FVector Offset = OnDeck(Craft,Pad,Route.Via[I])-Pad.CentreCm;
			const double Extent = Pad.SizeM*50.-33.;
			if (FMath::Abs(FVector::DotProduct(Offset,Pad.Nose))>Extent
				|| FMath::Abs(FVector::DotProduct(Offset,FVector::CrossProduct(Pad.Up,Pad.Nose)))>Extent)
			{
				return false;
			}
		}
		return true;
	}

	const TCHAR* FitterWords(const FStage Phase, const bool bPass)
	{
		switch (Phase)
		{
		case FStage::EnRoute: return MeetFitter;
		case FStage::Ready: return NeedPanel;
		case FStage::Reading: return ReadingLamps;
		case FStage::Report: return bPass ? PassedCheck : FailedCheck;
		default: return StandClear;
		}
	}
}

bool FSpaceWyvernFitter::Parked(const ASpaceShip& Craft)
{
	return Craft.bWyvernRefit && Craft.HasServiceHatch() && Craft.IsLanded() && !Craft.HasPilot()
		&& !Craft.IsHidden() && !Craft.IsWrecked() && !Craft.bShell;
}

bool FSpaceWyvernFitter::Available(const ASpaceShip& Craft, const ASpaceNpc& Worker)
{
	return Parked(Craft) && Worker.CanConverse() && !Worker.bCrew && !Worker.bAway && !Worker.IsSeated()
		&& !Worker.bDismissed && Worker.Site && !Worker.HasActiveSmartClaim()
		&& Worker.Errand != ASpaceNpc::EErrand::Leave && Worker.Errand != ASpaceNpc::EErrand::Away
		&& FVector::DistSquared(Craft.GetActorLocation(),Worker.Feet()) <= FMath::Square(17400.)
		&& CurrentStand(Craft, Worker.Site);
}

bool FSpaceWyvernFitter::AtStation(const ASpaceShip& Craft, const ASpaceNpc& Worker, const EStation Station, const bool bArrived)
{
	if (Worker.Errand != ASpaceNpc::EErrand::Inspect) { return false; }
	const auto Spot = wyvern::preflight::Place(Station);
	if (planet::length(DeckLocal(Craft,Worker.ErrandAt)-Spot) > .52) { return false; }
	return !bArrived || (Worker.bThere && FVector::DistSquared(Worker.Feet(), Worker.ErrandAt)<82.*82.);
}

bool FSpaceWyvernFitter::Dispatch(const ASpaceShip& Craft, ASpaceNpc& Worker, const EStation Station, const bool bBooked)
{
	const double StartSec = bBooked ? FPlatformTime::Seconds() : 0.;
	if (!Available(Craft,Worker)) { return false; }
	const FPad* Pad = CurrentStand(Craft,Worker.Site);
	if (!Pad) { return false; }
	const FPosition Here = DeckLocal(Craft,Worker.Feet());
	const double Radius = planet::length(Here);
	const bool bClose = Radius<16.8 && AtDeckLevel(*Pad,Worker.Feet());
	const FPosition Edge = bClose ? Here : Radius>1. ? Here*(15.38/Radius) : FPosition{15.38,0.,0.};
	auto Path = wyvern::preflight::Route(Edge,Station);
	if (!FitsStand(Craft,*Pad,Path))
	{
		if (bBooked) { UE_LOG(LogTemp,Display,TEXT("[Wyvern] Fitter %s has no clear line around the landing gear"),*Worker.Name()); }
		return false;
	}
	const FVector Destination = OnDeck(Craft,*Pad,wyvern::preflight::Place(Station));
	const double Stay = bBooked ? 164. : 23.;
	// Validate a call-out before taking a resident away from their counter.
	// Their nearest graph node can be disconnected while a physical
	// crossing of the apron is open and reachable on foot.
	TArray<FVector> Verified;
	TArray<FVector>& Steps = bBooked ? Verified : Worker.Way;
	if (!bBooked)
	{
		Worker.Begin(ASpaceNpc::EErrand::Inspect, OnDeck(Craft,*Pad,Edge), Stay);
		if (Worker.Errand!=ASpaceNpc::EErrand::Inspect) { return false; }
	}
	const auto Ground = [&Worker](const FVector& Point, FVector& Foot) { return Worker.FloorUnder(Point,Foot); };
	if (bClose)
	{
		Steps.Reset();
	}
	else if (!bBooked || !WalkApron(Craft,Worker,*Worker.Site,*Pad,Edge,Steps,Ground))
	{
		if (bBooked)
		{
			Steps = Worker.Site->Directions(Worker.Feet(),OnDeck(Craft,*Pad,Edge),&Worker,nullptr);
			if (Steps.IsEmpty())
			{
				UE_LOG(LogTemp,Display,TEXT("[Wyvern] Fitter %s blocked from %s at %.2fm above apron, cost %.2fms"),
					*Worker.Name(),*Craft.ToShipM(Worker.Feet()).ToString(),.01*Pad->Up.Dot(Worker.Feet()-Pad->CentreCm),
					(FPlatformTime::Seconds()-StartSec)*1000.);
				return false;
			}
		}
		// Some sites put a graph node at the centre of the painted pad.
		// Join our clear path before that node rather than walking into
		// the ship first. Keep the rest of the site's stairs and lanes.
		for (int32 I=0; I<Steps.Num(); ++I)
		{
			const FVector& Road = Steps[I];
			if (!AtDeckLevel(*Pad,Road)) { continue; }
			const FPosition Node = DeckLocal(Craft,Road);
			if (planet::length(Node)>17.) { continue; }
			const FVector Before = I ? Steps[I-1] : Worker.Feet();
			if (!AtDeckLevel(*Pad,Before)) { continue; }
			const auto From = DeckLocal(Craft,Before);
			if (planet::length(From)>27. && wyvern::preflight::ClearLine(From,Node)) { continue; }
			const auto Shorter = wyvern::preflight::Route(From,Station);
			if (FitsStand(Craft,*Pad,Shorter))
			{
				Path = Shorter;
				Steps.SetNum(I);
				break;
			}
		}
	}
	for (int I=0; I<Path.Count; ++I)
	{
		Steps.Add(OnDeck(Craft,*Pad,Path.Via[I]));
	}
	if (bBooked)
	{
		Worker.Begin(ASpaceNpc::EErrand::Inspect,Destination,Stay,-1,&Verified);
		if (Worker.Errand!=ASpaceNpc::EErrand::Inspect || !Worker.ErrandAt.Equals(Destination,.01)) { return false; }
	}
	Worker.ErrandAt = Destination;
	Worker.StuckFor = 0.;
	if (bBooked)
	{
		UE_LOG(LogTemp,Display,TEXT("[Wyvern] Fitter %s starts %.1fm from the ship, %d waypoints to %d, route %.2fms"),
			*Worker.Name(),Radius,Worker.Way.Num(),static_cast<int32>(Station),(FPlatformTime::Seconds()-StartSec)*1000.);
	}
	Worker.ErrandFace = PanelTarget(Craft,Station)-Destination;
	Worker.bThere = FVector::DistSquared(Worker.Feet(),Destination)<40.*40.;
	if (Worker.bThere) { Worker.Way.Reset(); }
	Worker.InspectClock=240.;
	return true;
}

bool FSpaceWyvernFitter::KeepClear(const ASpaceShip* Craft, ASpaceNpc& Worker)
{
	using namespace wyvern::preflight;
	using Errand = ASpaceNpc::EErrand;
	if (!Craft || !Craft->bWyvernRefit || Craft->bShell || Craft->IsHidden() ||
		!Worker.Site || Worker.bCrew || Worker.bAway || Worker.bDismissed || Worker.InDialogue() ||
		FVector::DistSquared(Craft->GetActorLocation(),Worker.Feet())>2700.*2700.)
	{
		return false;
	}
	const bool Hot = Craft->HasPilot() && !Craft->IsWrecked();
	const bool Approaching = !Craft->IsLanded();
	if (Approaching && (!Hot || !Craft->IsGearGoingDown())) { return false; }
	const FPad* Pad = CurrentStand(*Craft,Worker.Site,Approaching);
	if (!Pad || !AtDeckLevel(*Pad,Worker.Feet())) { return false; }

	const auto Here = DeckLocal(*Craft,Worker.Feet());
	const bool Under = !ClearLine(Here,Here,Hot);
	if (!Hot && !Under && Worker.Errand==Errand::Inspect) { return false; }
	const bool Walking = !Worker.bThere && !Worker.Way.IsEmpty();
	if (!Under && !Walking) { return false; }
	if (Walking)
	{
		if (!AtDeckLevel(*Pad,Worker.Way[0])) { return false; }
		const auto Target = DeckLocal(*Craft,Worker.Way[0]);
		if (!Under && ClearLine(Here,Target,Hot)) { return false; }
		// Already on an outward leg. Keep the escape target stable instead
		// of switching sides at the centre line as the animation turns.
		if (Under && ClearLine(Target,Target,Hot) && planet::length(Target-Here)<15. &&
			planet::dot(Target-Here,Here)>=-.01 &&
			(!ClearLine(Here,Here) || ClearLine(Here,Target))) { return Hot; }
	}

	// Keep the original job and the rest of the route. Only bridge the
	// covered section of this level. Paths on a deck above or below the
	// berth and the stairs leading there belong to the site pathfinder.
	int32 Resume = 0;
	while (Walking && Resume<Worker.Way.Num())
	{
		if (!AtDeckLevel(*Pad,Worker.Way[Resume])) { return false; }
		const auto Target = DeckLocal(*Craft,Worker.Way[Resume]);
		if (ClearLine(Target,Target,Hot)) { break; }
		++Resume;
	}
	const bool HasNext = Walking && Resume<Worker.Way.Num();
	const auto Aim = DeckLocal(*Craft,HasNext ? Worker.Way[Resume] : Worker.PostCm);
	const auto Start = Under ? Exit(Here,Aim,Hot) : Here;
	TArray<FVector, TInlineAllocator<8>> Local;
	if (Under) { Local.Add(OnDeck(*Craft,*Pad,Start)); }
	if (HasNext)
	{
		const auto Path = Passage(Start,Aim,Hot);
		if (!Path.Count) { return false; }
		// The final node is already in the resident's site route.
		for (int I=0; I+1<Path.Count; ++I) { Local.Add(OnDeck(*Craft,*Pad,Path.Via[I])); }
		Worker.Way.RemoveAt(0,Resume);
	}
	else
	{
		// A stationary fitter or someone heading to the painted pad centre
		// stands aside until their schedule supplies a fresh destination.
		// Never complete a claimed service interaction at a substitute point.
		if (Worker.HasActiveSmartClaim() || Worker.UsedSpot>=0 || Worker.Errand==Errand::Leave) { return false; }
		if (!Under) { Local.Add(Worker.Feet()); }
		Worker.Way.Reset();
		Worker.bThere=false;
		Worker.bBentToWork=false;
		Worker.Errand=Errand::Stroll;
		Worker.ErrandFor=Hot ? 7.4 : 3.6;
		Worker.ErrandAt=Local.Last();
		Worker.ErrandFace=Craft->GetActorLocation()-Worker.ErrandAt;
	}
	for (int32 I=Local.Num()-1; I>=0; --I) { Worker.Way.Insert(Local[I],0); }
	Worker.StuckFor=0.;
	return Under && Hot;
}

bool FSpaceWyvernFitter::LookOver(const ASpaceShip* Craft, ASpaceNpc& Worker)
{
	if (!Craft || !Parked(*Craft)) { return false; }
	EStation Station = EStation::PortPanel;
	if (FitterByTrade(Worker))
	{
		if (Craft->GroundCheck.IsValid()) { return false; }
	}
	else
	{
		if (!Craft->IsRampOpen()) { return false; }
		Station = DeckLocal(*Craft,Worker.Feet()).y < 0. ? EStation::HoldLeft : EStation::HoldRight;
	}
	// Never stack two workers on one footprint.
	if (!Worker.Site) { return false; }
	for (AActor* Person : Worker.Site->Folk())
	{
		const auto* Other = Cast<ASpaceNpc>(Person);
		if (Other && Other!=&Worker && AtStation(*Craft,*Other,Station,false)) { return false; }
	}
	return Dispatch(*Craft,Worker,Station,false);
}

bool FSpaceWyvernFitter::Watch(const ASpaceShip& Craft, ASpaceNpc& Worker, FVector& Direction)
{
	if (!Craft.bWyvernRefit) { return false; }
	for (const EStation Stand : {EStation::PortPanel,EStation::HoldLeft,EStation::HoldRight})
	{
		if (!AtStation(Craft,Worker,Stand,false)) { continue; }
		Direction = PanelTarget(Craft,Stand)-Worker.GetActorLocation();
		const auto* Visit = Active(Craft);
		if (Visit && Visit->Resident()==&Worker) { return true; }
		if (Worker.ErrandFor<.25) { Release(Craft,Worker); }
		return Stand==EStation::PortPanel;
	}
	return false;
}

void FSpaceWyvernFitter::Release(const ASpaceShip& Craft, ASpaceNpc& Worker)
{
	if (!Worker.Site || Worker.Errand!=ASpaceNpc::EErrand::Inspect) { return; }
	Worker.ErrandFor=.1;
	Worker.bThere=true;
	Worker.Way.Reset();
	const FPad* Pad = CurrentStand(Craft,Worker.Site);
	if (!Pad || !AtDeckLevel(*Pad,Worker.Feet())) { return; }
	// Lead the resident away from the machinery before regular work
	// resumes. Do not assume that the cockpit faces the terminal.
	for (const EStation Stand : {EStation::PortPanel,EStation::HoldLeft,EStation::HoldRight})
	{
		if (!AtStation(Craft,Worker,Stand,true)) { continue; }
		const FPosition Here = DeckLocal(Craft,Worker.Feet());
		const FPosition Home = DeckLocal(Craft,Worker.PostCm);
		const double Radius = planet::length(Home);
		const FPosition Edge = Radius>.5 ? Home*(14.94/Radius) : FPosition{14.94,0.,0.};
		const auto Path = wyvern::preflight::Route(Edge,Stand);
		if (!FitsStand(Craft,*Pad,Path)) { break; }
		const FPosition Start = Path.Count>1 ? Path.Via[Path.Count-2] : Edge;
		if (!wyvern::preflight::ClearLine(Here,Start)) { break; }
		for (int I=Path.Count-2; I>=0; --I) { Worker.Way.Add(OnDeck(Craft,*Pad,Path.Via[I])); }
		Worker.Way.Add(OnDeck(Craft,*Pad,Edge));
		Worker.ErrandAt=Worker.Way.Last();
		Worker.Errand=ASpaceNpc::EErrand::Stroll;
		Worker.bThere=false;
		break;
	}
}

const FSpaceWyvernFitter* FSpaceWyvernFitter::Active(const ASpaceShip& Craft)
{
	return Craft.GroundCheck.Get();
}

ASpaceNpc* FSpaceWyvernFitter::Resident() const { return Hand.Get(); }

bool FSpaceWyvernFitter::CanAsk(const ASpaceShip* Craft, const ASpaceNpc& Speaker)
{
	if (!Craft || !FitterByTrade(Speaker)) { return false; }
	const auto* Request = Active(*Craft);
	return Request ? Request->Resident()==&Speaker : Available(*Craft,Speaker);
}

FString FSpaceWyvernFitter::Question(const ASpaceShip& Craft)
{
	const auto* Current = Active(Craft);
	if (!Current) { return TEXT("Could you check my Wyvern before I leave?"); }
	switch (Current->Step())
	{
	case EStep::EnRoute: return TEXT("Where are we meeting?");
	case EStep::Ready: return TEXT("What do you need me to do?");
	case EStep::Reading: return TEXT("How does it look?");
	default: return TEXT("Did she pass?");
	}
}

bool FSpaceWyvernFitter::Send(ASpaceShip& Craft, ASpaceNpc& Worker)
{
	if (Craft.GroundCheck.IsValid() || !FitterByTrade(Worker)) { return false; }
	// A fitter already on a routine walk around this ship can stay put.
	if (AtStation(Craft,Worker,EStation::PortPanel,true))
	{
		Worker.ErrandFor=164.;
	}
	else if (!Dispatch(Craft,Worker,EStation::PortPanel,true)) { return false; }
	Craft.GroundCheck=MakeShared<FSpaceWyvernFitter>();
	Craft.GroundCheck->Hand=&Worker;
	if (AtStation(Craft,Worker,EStation::PortPanel,true))
	{
		Craft.GroundCheck->Check.Now=EStep::Ready;
	}
	return true;
}

FString FSpaceWyvernFitter::Answer(ASpaceShip& Craft, ASpaceNpc& Speaker)
{
	if (!CanAsk(&Craft,Speaker) || (!Active(Craft) && !Send(Craft,Speaker))) { return MissedVisit; }
	const auto* Visit = Active(Craft);
	return FitterWords(Visit->Step(),Visit->Passed());
}

FString FSpaceWyvernFitter::Summary() const
{
	const FString Name = Hand.IsValid() ? Hand->Name().ToUpper() : TEXT("FITTER");
	switch (Step())
	{
	case EStep::EnRoute: return Name+TEXT("   /   HEADING TO PORT HATCH");
	case EStep::Ready: return Name+TEXT("   /   OPEN PORT HATCH BELOW COCKPIT");
	case EStep::Reading: return Name+TEXT("   /   TESTING AVIONICS AND COOLER");
	case EStep::Report: return Name+(Passed() ? TEXT("   /   BOTH GREEN   /   CLOSE HATCH") : TEXT("   /   CHECK SERVICE LAMPS"));
	default: return Name+TEXT("   /   LEAVING PAD");
	}
}

FString FSpaceWyvernFitter::Key(const ASpaceShip& Craft)
{
	const auto* Current = Active(Craft);
	if (!Current) { return TEXT("CALL FITTER"); }
	switch (Current->Step())
	{
	case EStep::EnRoute: return TEXT("ON THE WAY");
	case EStep::Ready: return TEXT("AT HATCH");
	case EStep::Reading: return TEXT("TESTING");
	default: return Current->Passed() ? TEXT("PASSED") : TEXT("CHECK LAMPS");
	}
}

void FSpaceWyvernFitter::Call(ASpaceShip& Craft, ASpaceGameMode& Mode)
{
	if (const auto* Request = Active(Craft)) { Mode.Announce(Request->Summary()); return; }
	if (!Parked(Craft)) { Mode.Announce(TEXT("Park at a serviced berth first.")); return; }
	struct FCandidate { ASpaceNpc* Worker; double Cost; };
	TArray<FCandidate,TInlineAllocator<6>> Local;
	for (TActorIterator<ASpaceSite> It(Craft.GetWorld()); It; ++It)
	{
		if (!CurrentStand(Craft,*It)) { continue; }
		for (AActor* Member : It->Folk())
		{
			auto* Worker = Cast<ASpaceNpc>(Member);
			if (!Worker || !FitterByTrade(*Worker) || Worker->InDialogue() || !Available(Craft,*Worker)) { continue; }
			const double Distance = FVector::Dist(Worker->Feet(),Craft.GetActorLocation());
			const double Cost = AtStation(Craft,*Worker,EStation::PortPanel,false) ? -1. : Distance;
			Local.Add(FCandidate{Worker,Cost});
		}
	}
	Local.Sort([](const FCandidate& A,const FCandidate& B) { return A.Cost<B.Cost; });
	for (int32 I=0; I<FMath::Min(3,Local.Num()); ++I)
	{
		if (Send(Craft,*Local[I].Worker))
		{
			Mode.Announce(Craft.GroundCheck->Summary());
			return;
		}
	}
	Mode.Announce(Local.IsEmpty() ? TEXT("No local fitter is free.") : TEXT("Fitter has no clear route to your berth."));
}

int32 FSpaceWyvernFitter::Lamp(const ASpaceShip& Craft, const ESpaceBay Bay)
{
	const auto& Parts=Craft.Machinery();
	const int32 Index=Parts.BayOf(Bay);
	if (!Parts.Bays().IsValidIndex(Index) || !Parts.Bays()[Index].IsFitted()) { return 0; }
	const FSpaceBay& Unit=Parts.Bays()[Index];
	if (Unit.IsFailed() || Unit.Heat>.95f) { return 1; }
	return !Craft.IsPowerPlantOnline() || !Unit.bOn || Unit.Health<.8f || Unit.Heat>.72f ? 2 : 3;
}

bool FSpaceWyvernFitter::Good(const ASpaceShip& Craft)
{
	return Lamp(Craft,ESpaceBay::Avionics)==3 && Lamp(Craft,ESpaceBay::Cooler)==3;
}

int32 FSpaceWyvernFitter::Checking(const ASpaceShip& Craft)
{
	return Active(Craft) ? Active(Craft)->Check.TestLamp() : -1;
}

void FSpaceWyvernFitter::Cancel(ASpaceShip& Craft)
{
	if (!Craft.GroundCheck.IsValid()) { return; }
	if (ASpaceNpc* Worker = Craft.GroundCheck->Hand.Get();
		Worker && Worker->CanConverse() && AtStation(Craft,*Worker,EStation::PortPanel,false))
	{
		Release(Craft,*Worker);
	}
	Craft.GroundCheck.Reset();
}

void FSpaceWyvernFitter::Tick(ASpaceShip& Craft, const double Dt)
{
	auto* Request = Craft.GroundCheck.Get();
	if (!Request) { return; }
	auto* Worker = Request->Hand.Get();
	Request->Recheck-=Dt;
	// Recheck the pad approach if a later arrival obstructs the route.
	// Do this before the ordinary 1.6 s blocked-route abort. Never move
	// the actor directly or interfere with an alert, conversation or rest.
	if (Worker && Request->Step()==EStep::EnRoute && Worker->StuckFor>.46 && Request->Recheck<=0.
		&& Request->Retries<2 && !Worker->InDialogue() && AtStation(Craft,*Worker,EStation::PortPanel,false)
		&& planet::length(DeckLocal(Craft,Worker->Feet()))>16.8)
	{
		++Request->Retries;
		Request->Recheck=1.2;
		Dispatch(Craft,*Worker,EStation::PortPanel,true);
	}
	const bool bPresent = Worker && AtStation(Craft,*Worker,EStation::PortPanel,true);
	auto* Mode = Craft.GetWorld() ? Craft.GetWorld()->GetAuthGameMode<ASpaceGameMode>() : nullptr;
	if (!Parked(Craft) || !Worker || !Worker->CanConverse() || !AtStation(Craft,*Worker,EStation::PortPanel,false)
		|| !CurrentStand(Craft,Worker->Site) || (Worker->bThere && !bPresent))
	{
		if (Mode && Parked(Craft)) { Mode->Announce(TEXT("Fitter unavailable. Call again from engineering.")); }
		Cancel(Craft);
		return;
	}
	const EStep Before = Request->Step();
	const EStep After = Request->Check.Tick(Dt,bPresent,Craft.ServiceAlpha>.99,Good(Craft),Worker->InDialogue());
	if (After==Before) { return; }
	if (!Worker->InDialogue() && (After!=EStep::Leave || (Before==EStep::Report && Request->Passed())))
	{
		Worker->Say(FitterWords(After,Request->Passed()));
	}
	if (After==EStep::Leave) { Cancel(Craft); return; }
	if (Mode) { Mode->Announce(Request->Summary()); }
	if (After==EStep::Reading || After==EStep::Report)
	{
		const auto Sound = After==EStep::Reading ? ESpaceMechSound::ElevatorHumPulse :
			Request->Passed() ? ESpaceMechSound::ElevatorChimeUp : ESpaceMechSound::ElevatorChimeDown;
		SpaceMechAudio::PlayOneShot(Craft.GetWorld(),Sound,PanelTarget(Craft,EStation::PortPanel),.48f,1.28f);
	}
}

int32 FSpaceWyvernFitter::Waypoints(FVector& NextCm, double& BlockedSec) const
{
	const ASpaceNpc* Worker = Hand.Get();
	if (!Worker) { return 0; }
	NextCm = Worker->Way.IsEmpty() ? Worker->ErrandAt : Worker->Way[0];
	BlockedSec = Worker->StuckFor;
	return Worker->Way.Num();
}
