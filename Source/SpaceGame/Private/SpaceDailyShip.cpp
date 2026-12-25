#include "SpaceDailyStreet.h"

#include "Engine/World.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "SpaceCarryLife.h"
#include "SpaceDailyLife.h"
#include "SpaceHullWay.h"
#include "SpaceShip.h"
#include "SpaceSite.h"

// People of a port and the ship that stands there. Their ways and places are laid out without her: with a big one across the walk
// those with loads stood banked up against her, and when a smaller one took her berth her nose came down where they were.
namespace
{
	struct FHull { SpaceHullWay::Shape Near, Way; }; // too close to her, and the line one walks along her by

	const FHull& HullOf(const ASpaceShip& Ship)
	{
		static TMap<FString, FHull> Known;
		if (const FHull* Has = Known.Find(Ship.Class().Id)) { return *Has; }
		SpaceHullWay::Shape All;
		for (const FVector2D& Each : Ship.Class().Outline) { All.push_back({Each.X, Each.Y}); All.push_back({Each.X, -Each.Y}); }
		if (All.size() < 6)
		{
			const FVector Mid = Ship.Class().HullMiddleM, Half = Ship.Class().HullHalfM;
			for (const double X : {-1., 1.}) for (const double Y : {-1., 1.}) { All.push_back({Mid.X+X*Half.X, Mid.Y+Y*Half.Y}); }
		}
		All = SpaceHullWay::Around(All);
		return Known.Add(Ship.Class().Id, {SpaceHullWay::Grown(All, .5), SpaceHullWay::Grown(All, .85)});
	}

	bool Off() { static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorShipRoom")); return bPrior; }
	bool Stands(const ASpaceShip* Ship) { return Ship && Ship->IsLanded() && !Ship->IsHidden(); }
	/** On the ground she stands on, and not on her own decks. */
	bool OnHerGround(const ASpaceShip& Ship, const FVector& M) { return FMath::Abs(M.Z+Ship.Class().GearM) < 1.4; }
	SpaceHullWay::P Flat(const FVector& M) { return {M.X, M.Y}; }
}

bool FSpaceDailyStreet::UnderShip(const ASpaceShip* Ship, const FVector& At, const bool bAnyway)
{
	if ((Off() && !bAnyway) || !Stands(Ship)) { return false; }
	const FVector M = Ship->ToShipM(At);
	return OnHerGround(*Ship, M) && SpaceHullWay::Depth(HullOf(*Ship).Near, Flat(M)) > 0.;
}

void FSpaceDailyStreet::KeepOffShip(ASpaceNpc& Who, const ASpaceShip* Ship)
{
	// When another ship took this berth, by the world's clock.
	static TWeakObjectPtr<const ASpaceShip> Known; static FString Id; static double Changed = -1.e9;
	// (The Wyvern has a rule of her own, by her own plan: FSpaceWyvernFitter::KeepClear.)
	if (Off() || !Stands(Ship) || !Who.Site || Who.bCrew || Who.bAway || Who.bDismissed || Who.InDialogue()) { return; }
	const double Now = Who.GetWorld()->GetTimeSeconds();
	if (Known.Get() != Ship) { Known = Ship; Id = Ship->Class().Id; Changed = -1.e9; }
	else if (Id != Ship->Class().Id) { Id = Ship->Class().Id; Changed = Now; }
	// (Two on a walk went straight through under her: the one who leads goes round, and the other with them.)
	static const bool bPriorUnder = FParse::Param(FCommandLine::Get(), TEXT("PriorUnderHer"));
	if (Ship->HasWyvernRefit() || Who.Sitting > 0. || (Who.Daily && ((Who.Daily->Company() && (bPriorUnder || !Leads(Who))) || (Who.Daily->Errand && !Who.Daily->Errand->Hauling() && !Who.Daily->Errand->Over())))) { return; }
	if (FVector::DistSquared(Ship->GetActorLocation(), Who.FloorAt) > FMath::Square(Ship->Class().HullHalfM.Size2D()*100.+1500.)) { return; }
	const FVector Here = Ship->ToShipM(Who.FloorAt);
	// (Her cabin is her whole hull to some ships: whoever stands on the ground beneath the belly counted as aboard, and twenty walked through there.)
	if (!OnHerGround(*Ship, Here) || ((bPriorUnder || Here.Z+Ship->Class().GearM > .5) && Ship->IsInCabin(Who.FloorAt+Who.Up*100.))) { return; }

	const FHull& Hull = HullOf(*Ship);
	const SpaceHullWay::P At = Flat(Here);
	const double Deep = SpaceHullWay::Depth(Hull.Near, At);
	const bool bUnder = Deep > 0., bWalks = !Who.bThere && !Who.Way.IsEmpty();
	const auto OnGround = [&](const SpaceHullWay::P& M)
	{
		const FVector Point = Ship->FromShipM(FVector(M.X, M.Y, Here.Z));
		FVector Floor;
		return Who.FloorUnder(Point, Floor) ? Floor : Point;
	};
	if (bUnder && Now-Changed < 1.)
	{
		// (She has only just been put there: they had been asked off the berth before. Nobody sees it, the yard's plans are up.)
		Who.FloorAt = Who.WalkedFrom = OnGround(SpaceHullWay::Edge(Hull.Way, At));
		Who.Coast = {}; Who.StuckFor = 0.;
		return;
	}
	if (!bUnder && !bWalks) { return; }
	if (bWalks)
	{
		const FVector Next = Ship->ToShipM(Who.Way[0]);
		// (Up her ramp they may go. A next point far off, where the land lies lower, is no reason to walk under her.)
		if (!OnHerGround(*Ship, Next) && (bPriorUnder || (Next.Z+Ship->Class().GearM > 0. && SpaceHullWay::Depth(Hull.Way, Flat(Next)) > 0.))) { return; }
		if (SpaceHullWay::Depth(Hull.Near, Flat(Next)) <= 0. && (bUnder ? SpaceHullWay::Far(At, Flat(Next)) < Deep+1.6 : !SpaceHullWay::Crosses(Hull.Near, At, Flat(Next)))) { return; }
	}
	// The rest of their way from the first point that lies clear of her.
	int32 On = 0;
	while (bWalks && On < Who.Way.Num())
	{
		const FVector M = Ship->ToShipM(Who.Way[On]);
		if ((bPriorUnder && !OnHerGround(*Ship, M)) || SpaceHullWay::Depth(Hull.Near, Flat(M)) <= 0.) { break; }
		++On;
	}
	const bool bGoesOn = bWalks && On < Who.Way.Num();
	const SpaceHullWay::P Start = bUnder ? SpaceHullWay::Edge(Hull.Way, At) : At;
	// (What they were going to lies beneath her: as near to it as one gets.)
	const SpaceHullWay::P End = bGoesOn ? Flat(Ship->ToShipM(Who.Way[On])) : SpaceHullWay::Edge(Hull.Way, bWalks ? Flat(Ship->ToShipM(Who.Way.Last())) : At);
	SpaceHullWay::Shape Via;
	if (bUnder) { Via.push_back(Start); }
	if (SpaceHullWay::Crosses(Hull.Near, Start, End)) { for (const SpaceHullWay::P& Each : SpaceHullWay::Round(Hull.Way, Start, End)) { Via.push_back(Each); } }
	if (bGoesOn) { Who.Way.RemoveAt(0, On); }
	else
	{
		if (Who.bHasSmartClaim) { Who.ReleaseActiveSmartClaim(); }
		if (Who.UsedSpot >= 0) { Who.Site->LeaveSpot(Who.UsedSpot, &Who); Who.UsedSpot = -1; }
		Via.push_back(End);
		Who.Way.Reset();
		Who.bBentToWork = false;
		if (Who.Errand != ASpaceNpc::EErrand::Inspect) { Who.Errand = ASpaceNpc::EErrand::Stroll; Who.ErrandFor = 6.+5.*Who.Chance(); }
		Who.ErrandAt = OnGround(End);
		Who.ErrandFace = Ship->GetActorLocation()-Who.ErrandAt;
	}
	for (int32 I = static_cast<int32>(Via.size())-1; I >= 0; --I) { Who.Way.Insert(OnGround(Via[I]), 0); }
	Who.bThere = false; Who.StuckFor = 0.;
	static int32 Said = 0;
	if (++Said <= 120) { UE_LOG(LogTemp, Display, TEXT("[ship] %s %s the %s: %d corners, %.1f m deep"), *Who.GetName(), bUnder ? TEXT("comes out from under") : bGoesOn ? TEXT("goes round") : TEXT("stops beside"), *Ship->Class().Name, static_cast<int32>(Via.size()), Deep); }
}
