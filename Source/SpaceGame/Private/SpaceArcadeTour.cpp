#include "SpaceArcadeTake.h"

#include "Components/StaticMeshComponent.h"
#include "SpaceArcadeAddresses.h"
#include "SpaceArcades.h"
#include "SpaceGameMode.h"
#include "SpaceTernHouse.h"

namespace ArcadeTour
{
	static FVector P(ArcadeRoute::Point At) { return {At.X,At.Y,At.Z}; }
}

bool FSpaceArcadeTake::Begin(ASpaceGameMode& Game,int32 Scenario,ASpaceSite& Site,FVector& Feet,FVector& Heading,FString& Note)
{
	*this=FSpaceArcadeTake();
	using ArcadeWalk::Branches;
	static const TCHAR* const Walks[]={
		TEXT("Starling arrivals to Spice Pier by the Lantern Express"),
		TEXT("Walk the old pier, take the ferry to Crown Quay"),
		TEXT("From the water to the Crown Quay guest ledger"),
		TEXT("Crown Quay to the Uptown clock by the Arcade Express"),
		TEXT("Ask Tempo to wrap a scanner, then give it back"),
		TEXT("Collect a flight jacket and ask the tailor about the bridge"),
		TEXT("Leave Tempo before paying and return to the counter"),
		TEXT("Print Every Flight and try a fitting room chair"),
		TEXT("From street to bridge, run the Ridge Line in both directions"),
		TEXT("Try the Atlas regulator, reset it, then print Tide Table"),
		TEXT("House time, run the regulator and the train, return the slip to Tern House"),
		TEXT("Dispatch a bag to Tern House, collect it, return to Tempo and board the express"),
		TEXT("Neon, the crystal cutter, repair shop and letterpress tour"),
		TEXT("Central, a visit to the apothecary, grocer and their presses"),
		TEXT("Atlas, from the boulevard to the provisions counter and bakery"),
		TEXT("Summit, the side steps to Orchid and the tailoring loft")};
	static_assert(UE_ARRAY_COUNT(Branches)==UE_ARRAY_COUNT(Walks));
	Id=Scenario;
	if (!IsScenario(Id) || !Site.Arcades() || !Site.TernHouse())
	{
		Note=TEXT("Meridian NEXT requires the arcades, their collision packages and Tern House");
		return false;
	}
	Plot=Branches[Id-256];
	Desk=(Id==258 || Id==259) ? 50646 : FSpaceArcadeCard::Hotel;
	if (!Site.Arcades()->Find(Plot) || !Site.TernHouse()->Find(Desk)) { Note=TEXT("Unknown arcade or hotel"); return false; }
	if (Id==256)
	{
		LiftIndex=Site.Elevators().IndexOfByPredicate([](const auto& E){return E.ShaftId==TEXT("Lantern Express");});
		if (!Site.Elevators().IsValidIndex(LiftIndex) || !Site.Elevators()[LiftIndex].CabMesh
			|| !Site.Elevators()[LiftIndex].CabMesh->GetStaticMesh() || Site.Elevators()[LiftIndex].Stops.Num()!=3)
		{
			Note=TEXT("Missing Lantern Express"); return false;
		}
	}
	const auto& Card=Game.ArcadeCard();
	if (Id==266 && Card.Step()!=FSpaceArcadeCard::EStep::None)
	{
		Note=TEXT("House time requires a visitor without a previous time check"); return false;
	}
	Stay=Game.Guest().Revision();
	Collected=Card.Album();
	Initial=Game.Books().Credits();
	bMember=Card.IsMember();
	if (Id==267)
	{
		PackBefore=Game.Pack().Count(TEXT("spares"));
		const auto* Bag=Game.LeftLuggage(Desk);
		BagBefore=Bag ? Bag->Count(TEXT("spares")) : 0;
		if (bMember && PackBefore<1)
		{
			Note=TEXT("Stamp test requires a spare parts package"); return false;
		}
	}
	bCrew=!ASpaceNpc::AreNpcsDisabled();
	Up=Site.GetActorUpVector();
	Town=&Site;
	Plan();
	if (Route.Num()<2) { return false; }
	Note=Walks[Id-256];
	Feet=Last=Route[0].Floor;
	Heading=FVector::VectorPlaneProject(Route[0].Look-Feet,Up).GetSafeNormal();
	Site.UpdateCityInteriorStreaming(Feet);
	return true;
}

void FSpaceArcadeTake::Plan()
{
	using ArcadeTour::P;
	const auto* City=Town.Get();
	const auto* B=City->Arcades()->Find(Plot);
	const auto* Hotel=City->TernHouse()->Find(Desk);
	auto Frame=[](FVector P0,double Yaw)->ArcadeWalk::Frame { return {{P0.X,P0.Y,P0.Z},Yaw}; };
	ArcadeWalk::Plan(Id,bCrew,bMember,Frame(B->Origin,B->Yaw),Frame(Hotel->Anchor,Hotel->Yaw),
		[&](ArcadeRoute::Point A,ArcadeRoute::Point Aim,double Time,const char* Tag,EAct Task,int Side)
		{
			const FVector Foot=City->ToWorld(P(A));
			if (!Route.IsEmpty())
			{
				if (Route.Last().Act==EAct::Transfer) { Landing=Foot; }
				else { Expected+=FVector::VectorPlaneProject(Foot-Route.Last().Floor,Up).Size(); }
			}
			Route.Add({Foot,City->ToWorld(P(Aim)),Time,UTF8_TO_TCHAR(Tag),Task,Side});
		});
}
