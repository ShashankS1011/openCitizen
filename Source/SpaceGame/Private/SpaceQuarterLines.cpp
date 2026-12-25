#include "SpaceQuarterPatrons.h"

#include "Engine/World.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "SpaceDailyLife.h"
#include "SpaceDailyRain.h"
#include "SpaceSite.h"
#include "SpaceSmartObjectRegistry.h"
#include "SpaceTownsfolk.h"

// People who wait their turn at a counter: two or three, one behind the other. Whoever is served makes way after a while, the first goes up,
// and the others follow one after the other. Those who come by join at the end. (-PriorLines: one at most, where the plan has a place for it.)
namespace SpaceQuarterLines
{
	using EUse = FSpaceQuarterActivity::EUse;
	constexpr int32 Most = 2, Long = 3;
	constexpr double FirstCm = 112., EachCm = 98., SeenCm = 4200., LeftCm = 7000.;

	static const FCollisionResponseParams& Scenery()
	{
		static const FCollisionResponseParams Things = [] { FCollisionResponseParams Each; Each.CollisionResponse.SetResponse(ECC_Pawn, ECR_Ignore); return Each; }();
		return Things;
	}

	static bool Clear(const UWorld& World, const FVector& From, const FVector& To, const FVector& Up)
	{
		FCollisionQueryParams Query(FName(TEXT("PatronLine")), false);
		return FVector::DistSquared(From, To) < 1. || !World.SweepTestByChannel(From+Up*98., To+Up*98., FQuat::FindBetweenNormals(FVector::UpVector, Up), ECC_Visibility, FCollisionShape::MakeCapsule(24.f, 66.f), Query, Scenery());
	}

	static bool Hidden(const UWorld& World, const FVector& Eye, const FVector& Ahead, const FVector& At, const FVector& Up)
	{
		if (FVector::DistSquared(Eye, At) < 700.*700.) { return false; }
		if ((At-Eye).GetSafeNormal().Dot(Ahead) < .2) { return FVector::DistSquared(Eye, At) > 1500.*1500.; }
		FCollisionQueryParams Sight(FName(TEXT("LineSight")), false);
		return World.LineTraceTestByChannel(Eye, At+Up*165., ECC_Visibility, Sight, Scenery()) && World.LineTraceTestByChannel(Eye, At+Up*60., ECC_Visibility, Sight, Scenery());
	}
}

const ASpaceNpc* FSpaceQuarterPatrons::Within(const ASpaceSite& Site, const FVector& At, const double Cm, const ASpaceNpc* But)
{
	for (const auto& Actor : Site.People) { const ASpaceNpc* Who = Cast<ASpaceNpc>(Actor.Get()); if (IsValid(Who) && Who != But && !Who->IsAway() && FVector::DistSquared(Who->FloorAt, At) < Cm*Cm) { return Who; } }
	return nullptr;
}

bool FSpaceQuarterPatrons::Waits(const ASpaceNpc* Who)
{
	return IsValid(Who) && Who->Site && Who->Mood == ASpaceNpc::EMood::Calm && !Who->IsOutOfIt() && !Who->IsAway() && !Who->bCrew && !Who->bDismissed && !Who->bHasSmartClaim && Who->Errand == ASpaceNpc::EErrand::Browse;
}

void FSpaceQuarterPatrons::StepUp(ASpaceNpc& Who, const FVector& Spot, const FVector& Towards)
{
	TArray<FVector> There{Spot};
	Who.VisitRest.Reset();
	Who.Begin(ASpaceNpc::EErrand::Browse, Spot, 900., INDEX_NONE, &There);
	// (Roughly towards the one before them, not in file.)
	if (Who.Daily && Who.GetWorld()) { Who.Daily->InLineTill = Who.GetWorld()->GetTimeSeconds()+1.5; }
	Who.ErrandFace = FVector::VectorPlaneProject(Towards-Spot, Who.Up).GetSafeNormal().RotateAngleAxis(-19.+38.*Who.Chance(), Who.Up);
}

void FSpaceQuarterPatrons::UpdateLines(ASpaceSite& Site, const FVector& Eye, const FVector& Ahead, const bool bArrived)
{
	using namespace SpaceQuarterLines;
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorLines")) || FParse::Param(FCommandLine::Get(), TEXT("PriorPatronCap"));
	if (bPrior) { return; }
	const UWorld& World = *Site.GetWorld();
	const FVector Up = Site.GetActorUpVector();
	const double Now = World.GetTimeSeconds(), Hour = Site.GetSiteTimeOfDayHours();
	const bool bOpen = Hour > 7. && Hour < 21. && !SpaceDailyRain::Falls();

	// (Not where a waiter fetches what they carry: they would have to push through.)
	const auto Waited = [&](const int32 Place)
	{
		return Rounds.ContainsByPredicate([&](const FRound& Each) { return Each.Place == Place || FVector::DistSquared(Site.ToWorld(Each.CounterM), Site.ToWorld(Stops[StopsOf[Place][0]].EntryM)) < 450.*450.; });
	};
	for (int32 L = Lines.Num()-1; L >= 0; --L)
	{
		FLine& Line = Lines[L];
		const FStop& Stop = Stops[Line.Stop];
		Line.In.RemoveAll([](const FWaiter& Each) { return !Waits(Each.Who.Get()); });
		if (!bOpen || Waited(Stop.Place) || FVector::DistSquared(Line.CounterCm, Eye) > LeftCm*LeftCm || (Line.In.IsEmpty() && Now > Line.FillAt+40.))
		{
			// (They give it up one after the other.)
			for (FWaiter& Each : Line.In) { Each.Who->ErrandFor = .5+5.*Each.Who->Chance(); }
			for (const int32 I : StopsOf[Stop.Place]) { if (Stops[I].Use == EUse::Queue) { Shut.Remove(Stops[I].Slot); } }
			Lines.RemoveAtSwap(L);
			continue;
		}
		for (const FWaiter& Each : Line.In) { if (Each.Who->Daily) { Each.Who->Daily->InLineTill = Now+1.5; } }
		// Whoever is being served is done before long, if others wait.
		ASpaceNpc* Front = nullptr;
		for (const auto& Actor : Site.People) { ASpaceNpc* Who = Cast<ASpaceNpc>(Actor.Get()); if (IsValid(Who) && Who->bHasSmartClaim && Who->ActiveSmartClaim.SlotId == Stop.Slot) { Front = Who; break; } }
		ASpaceNpc* Next = Line.In.IsEmpty() ? nullptr : Line.In[0].Who.Get();
		const bool bReady = Next && Next->bThere && FVector::DistSquared(Next->FloorAt, Line.Spot(0)) < 60.*60.;
		if (Front && bReady && Front->bArrivedAtSmartSlot && Line.Told != Front)
		{
			Line.Told = Front;
			Front->SmartDwellLeft = FMath::Min(Front->SmartDwellLeft, 9.+17.*Front->Chance());
		}
		if (!Front && bReady && !Within(Site, Line.CounterCm, 95., Next))
		{
			if (Line.FreeAt <= 0.) { Line.FreeAt = Now+.4+.9*Next->Chance(); }
			FSpaceSmartObjectClaim Claim;
			if (Now >= Line.FreeAt && Site.SmartObjects().ClaimSlotById(Stop.Slot, Next->SmartClaimantId, Claim, false))
			{
				FVector Floor;
				if (Next->FloorUnder(Claim.EntryStandWorldCm, Floor) && FMath::Abs((Floor-Claim.EntryStandWorldCm).Dot(Up)) < 30.) { Claim.EntryStandWorldCm = Floor; }
				// From there on along the walks, to anywhere.
				TArray<FVector> Route{Claim.EntryStandWorldCm}, Rest;
				if (const TOptional<FVector> Goal = SomeWhere(Site, Line.CounterCm, 20., 70., static_cast<int32>(Now*31.))) { Rest = RouteTo(Site, Line.CounterCm, *Goal); }
				if (!Rest.IsEmpty() && FVector::DistSquared(Rest[0], Line.CounterCm) > 240.*240.) { Rest.Reset(); }
				UE_LOG(LogTemp, Display, TEXT("[line] %s goes up to the counter, %d behind them"), *Next->GetName(), Line.In.Num()-1);
				Send(*Next, Stop, MoveTemp(Claim), MoveTemp(Route), MoveTemp(Rest), 16.+18.*Next->Chance());
				Line.In.RemoveAt(0);
				Line.FreeAt = 0.; Line.FillAt = FMath::Max(Line.FillAt, Now+3.);
			}
		}
		else if (Front) { Line.FreeAt = 0.; }
		// The others close up, each a moment after the one before.
		for (int32 K = 0; K < Line.In.Num(); ++K)
		{
			FWaiter& Each = Line.In[K];
			ASpaceNpc& Who = *Each.Who;
			const FVector Spot = Line.Spot(K);
			if (FVector::DistSquared(Who.ErrandAt, Spot) < 25.*25. || (Who.Daily && Who.Daily->Company())) { Each.MoveAt = 0.; continue; }
			if (Each.MoveAt <= 0.) { Each.MoveAt = Now+.5+.6*K+.6*Who.Chance(); }
			if (Now < Each.MoveAt) { continue; }
			Each.MoveAt = 0.;
			StepUp(Who, Spot, K ? Line.Spot(K-1) : Line.CounterCm);
		}
		// Another at the end of it: somebody who comes by, or somebody who was there before anybody looked.
		if (Line.In.Num() >= Line.Want || Now < Line.FillAt) { continue; }
		const FVector Tail = Line.Spot(Line.In.Num()), Towards = Line.In.Num() ? Line.Spot(Line.In.Num()-1) : Line.CounterCm;
		if (Within(Site, Tail, 80., nullptr)) { Line.FillAt = Now+1.; continue; }
		if (bArrived || Hidden(World, Eye, Ahead, Tail, Up))
		{
			static const TCHAR* Roles[] = {TEXT("citizen"), TEXT("traveller"), TEXT("worker"), TEXT("citizen"), TEXT("merchant"), TEXT("mechanic"), TEXT("citizen"), TEXT("traveller")};
			ASpaceNpc* Person = Site.GetWorld()->SpawnActor<ASpaceNpc>();
			if (!Person) { continue; }
			const uint32 Looks = HashCombine(GetTypeHash(Stop.Slot*7+Line.In.Num()), GetTypeHash(static_cast<int32>(Now*10.)))|1u;
			const TCHAR* As = Roles[Looks/2u%UE_ARRAY_COUNT(Roles)];
			Person->Stand(As, Site.Townsfolk ? Site.Townsfolk->OtherLooks(Site, As, Tail) : Looks, Tail, FVector::VectorPlaneProject(Towards-Tail, Up).GetSafeNormal(), Up, -1, true);
			Person->Settle(&Site, -1, true);
			Person->bOnWalks = true;
			Site.People.Add(Person); Here.Add(Person);
			StepUp(*Person, Tail, Towards);
			Line.In.Add({Person});
			Line.FillAt = bArrived ? 0. : Now+1.5;
			continue;
		}
		ASpaceNpc* Joins = nullptr;
		double Best = 1100.*1100.;
		for (const auto& Actor : Site.People)
		{
			ASpaceNpc* Who = Cast<ASpaceNpc>(Actor.Get());
			if (!Waits(Who) || !Who->bOnWalks || Who->bThere || !Who->Daily || Who->Daily->Company() || Who->Daily->Laden() || Who->Daily->Errand || Who->ChatWith.IsValid() || Who->InFocus() || Who->InStreetTalk() || Who->OnNeighbourWalk() || Who->StreetVelocity.SizeSquared() < 50.*50.) { continue; }
			const FVector To = Tail-Who->FloorAt;
			const double Off = To.SizeSquared();
			// (On their way past it, and not back the way they have come.)
			if (Off > Best || Off < 200.*200. || To.GetSafeNormal().Dot(Who->Facing) < .35 || !Clear(World, Who->FloorAt, Tail, Up)) { continue; }
			Best = Off; Joins = Who;
		}
		if (Joins)
		{
			StepUp(*Joins, Tail, Towards);
			Line.In.Add({Joins});
			Line.FillAt = Now+5.+9.*Joins->Chance();
			UE_LOG(LogTemp, Display, TEXT("[line] %s joins, number %d"), *Joins->GetName(), Line.In.Num());
		}
	}

	if (!bOpen || Lines.Num() >= Most || (!bArrived && Now < LineAt)) { return; }
	LineAt = Now+2.;
	struct FBest { double Mark = -1.e9; FLine Line; } Best;
	TArray<int32> Places;
	Plan->Nearby(ASpaceSite::SiteMetersFromLocalCm(Site.GetActorTransform().InverseTransformPositionNoScale(Eye), Site.bIsModularV2), SeenCm*.01, Places);
	for (const int32 P : Places)
	{
		if (!StopsOf.IsValidIndex(P) || StopsOf[P].IsEmpty() || Waited(P)) { continue; }
		bool bStaffed = false, bTaken = false;
		for (const int32 I : StopsOf[P]) { bStaffed |= Stops[I].Use == EUse::Staff && !Free(Site, Stops[I]); bTaken |= Stops[I].Use == EUse::Queue && !Free(Site, Stops[I]); }
		if (bTaken) { continue; }
		for (const int32 I : StopsOf[P])
		{
			FSpaceSmartObjectClaim Info;
			if (Stops[I].Use != EUse::Customer || Lines.ContainsByPredicate([I](const FLine& Each) { return Each.Stop == I; }) || !Site.SmartObjects().GetSlotInfo(Stops[I].Slot, Info) || Info.ClaimHandle == INDEX_NONE) { continue; }
			const FVector At = Info.EntryStandWorldCm;
			if (Lines.ContainsByPredicate([&](const FLine& Each) { return FVector::DistSquared(Each.CounterCm, At) < 1500.*1500.; })) { continue; }
			const double Off = FVector::Dist(At, Eye);
			const double Mark = (bStaffed ? 10. : 0.)+8.*(At-Eye).GetSafeNormal().Dot(Ahead)-FMath::Abs(Off-1400.)*.004;
			if (Off < 500. || Mark < Best.Mark) { continue; }
			// Straight back from the counter if that is free, else along the front of it.
			FLine Line; Line.Stop = I; Line.CounterCm = At;
			for (const double Turn : {0., 24., -24., 48., -48., 72., -72.})
			{
				const FVector Dir = FVector::VectorPlaneProject(-Info.FacingWorld, Up).GetSafeNormal().RotateAngleAxis(Turn, Up);
				TArray<FVector> Spots;
				FVector Last = At;
				double Back = 0.;
				for (int32 K = 0; K < Long; ++K)
				{
					// (Nobody stands in file: some closer, some further back, a hand's breadth to this side or that.)
					FRandomStream Own(Stops[I].Slot*13+K*7+1);
					Back += K ? EachCm+Own.FRandRange(-12.f, 26.f) : FirstCm+Own.FRandRange(-4.f, 18.f);
					const FVector Spot = At+Dir*Back+(Up^Dir)*Own.FRandRange(-17.f, 17.f);
					FVector Floor;
					if (!Site.ValidateAndSnapSpawnFloor(Spot, Floor, false, true) || FMath::Abs((Floor-Last).Dot(Up)) > 9. || !Clear(World, Last, Floor, Up) || Within(Site, Floor, 75., nullptr)) { break; }
					// (Not in anybody's way to another counter.)
					if (Stops.ContainsByPredicate([&](const FStop& Each) { return Each.Place != P && !Plan->Ours(Each.Place) && FVector::DistSquared(Site.ToWorld(Each.EntryM), Floor) < 85.*85.; })) { break; }
					Spots.Add(Floor); Last = Floor;
				}
				if (Spots.Num() > Line.Spots.Num()) { Line.Spots = Spots; }
				if (Line.Spots.Num() == Long) { break; }
			}
			if (Line.Spots.Num() < 2) { continue; }
			Best.Mark = Mark; Best.Line = MoveTemp(Line);
		}
	}
	if (Best.Line.Spots.IsEmpty()) { return; }
	FLine& Made = Lines.Add_GetRef(MoveTemp(Best.Line));
	Made.Want = Made.Spots.Num(); Made.FillAt = 0.;
	for (const int32 I : StopsOf[Stops[Made.Stop].Place]) { if (Stops[I].Use == EUse::Queue) { Shut.Add(Stops[I].Slot, 1.e12); } }
	UE_LOG(LogTemp, Display, TEXT("[line] a line of %d may form at %s, %.0f m off"), Made.Want, *Plan->Places()[Stops[Made.Stop].Place].Id, .01*FVector::Dist(Made.CounterCm, Eye));
}
