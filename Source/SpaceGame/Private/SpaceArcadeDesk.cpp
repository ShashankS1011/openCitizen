#include "SpaceArcades.h"

#include "Engine/World.h"
#include "SpaceArcadeSpeech.h"
#include "SpaceCharacter.h"
#include "SpaceGameMode.h"
#include "SpaceItems.h"
#include "SpaceMenu.h"

namespace ArcadeDesk
{
	struct FGoods { const TCHAR* Shop; const TCHAR* Id; const TCHAR* First; const TCHAR* Returning; };
	using namespace SpaceArcadeSpeech;
	static constexpr FGoods Lines[]={
		{TEXT("TEMPO"),TEXT("scanner"),Tempo,TempoAgain},
		{TEXT("SELVEDGE"),TEXT("jacket"),Selvedge,SelvedgeAgain},
		{TEXT("CLEMENT"),TEXT("ration"),Clement,ClementAgain},
		{TEXT("ORCHID"),TEXT("medkit"),Orchid,OrchidAgain},
		{TEXT("LUCENT"),TEXT("shard"),Lucent,LucentAgain},
		{TEXT("TRUNDLE"),TEXT("spares"),Trundle,TrundleAgain}};
	static_assert(UE_ARRAY_COUNT(Lines)==FSpaceArcadeCard::Shops);
	static const TCHAR* Route(const FSpaceArcadeCard& Card)
	{
		using EStep=FSpaceArcadeCard::EStep;
		switch (Card.Step())
		{
		case EStep::Issued: return Gauge;
		case EStep::Calibrated: return Train;
		case EStep::Signed: return Directions;
		case EStep::Member: return Again;
		default: return Request;
		}
	}
	static bool Pilot(const FSpaceArcades::FDesk& Desk)
	{
		return Desk.Plot==FSpaceArcadeCard::Uptown && Desk.Shop==Arcade::Tempo;
	}
}

FSpaceArcades::FDesk FSpaceArcades::Clerk(const ASpaceNpc& Person,bool bAtDesk) const
{
	const auto* Site=Person.BelongsTo();
	if (!Site || Site->Arcades()!=this) { return {}; }
	const auto Job=Person.WorkPost();
	if (bAtDesk && (!Person.CanConverse() || FVector::DistSquared(Job,Person.FloorPoint())>92.*92.)) { return {}; }
	const auto Pos=SiteM(*Site,Job);
	const auto* At=Near(Pos);
	if (!At) { return {}; }
	const auto P=At->FromSite(Pos);
	const int32 Side=P.X>.0 ? 1 : -1;
	if (FVector::DistSquared(P,FVector(12.086*Side,-3.338,.0))>.286*.286) { return {}; }
	return {At->Plot,Side,At->Shop(Side)};
}

bool FSpaceArcades::FreightClerk(const ASpaceNpc& Person,bool bAtDesk) const
{
	const auto* Site=Person.BelongsTo();
	if (!Site || Site->Arcades()!=this) { return false; }
	const auto Job=Person.WorkPost();
	if ((SiteM(*Site,Job)-FVector(430.473,1727.84,35.8898)).SizeSquared()>.27*.27) { return false; }
	return !bAtDesk || (Person.CanConverse() && FVector::DistSquared(Job,Person.FloorPoint())<92.*92.);
}

ASpaceNpc* FSpaceArcades::Attendant(const ASpaceSite& Site,int32 Plot,int32 Side) const
{
	for (ASpaceNpc* Person : Site.GetStreamedInteriorNpcs())
	{
		if (!IsValid(Person)) { continue; }
		const auto Job=Clerk(*Person);
		if (Job.Plot==Plot && Job.Side==Side && Job.Valid()) { return Person; }
	}
	return nullptr;
}

bool FSpaceArcades::Customer(const ASpaceSite& Site,const ASpaceCharacter& By,const FDesk& Desk) const
{
	const auto* At=Present(Site,By);
	if (!At || !Desk.Valid() || At->Plot!=Desk.Plot || At->Shop(Desk.Side)!=Desk.Shop || By.IsCarrying()
		|| By.IsInSmartObjectSlot() || !Loaded(EPart::Parcel,Desk.Plot,Desk.Side)) { return false; }
	const auto P=At->FromSite(SiteM(Site,By.InteractionHeadCm()));
	return P.Z>.41 && P.Z<2.761 && P.X*Desk.Side>8.294 && P.X*Desk.Side<10.963 && FMath::Abs(P.Y+3.338)<2.31;
}

FString FSpaceArcades::Greeting(const ASpaceNpc& Person) const
{
	if (!Person.GetWorld()) { return {}; }
	const auto* Game=Person.GetWorld()->GetAuthGameMode<ASpaceGameMode>();
	if (!Game) { return {}; }
	const auto& Card=Game->ArcadeCard();
	if (FreightClerk(Person))
	{
		return Card.IsMember() ? SpaceArcadeSpeech::Stamped : SpaceArcadeSpeech::Sorting;
	}
	const auto Desk=Clerk(Person);
	if (!Desk.Valid()) { return {}; }
	if (Order.At(Desk.Plot,Desk.Side) && Order.Current(Card)) { return SpaceArcadeSpeech::Waiting; }
	if (ArcadeDesk::Pilot(Desk) && (Card.Active() || !Card.Bought(Desk.Shop))) { return ArcadeDesk::Route(Card); }
	const auto& Shop=ArcadeDesk::Lines[Desk.Shop];
	return Card.Bought(Desk.Shop) ? Shop.Returning : Shop.First;
}

Arcade::FOffer FSpaceArcades::Quote(const ASpaceGameMode& Game,const FDesk& Desk) const
{
	if (!Desk.Valid()) { return {}; }
	const int32 Type=SpaceItems::Find(ArcadeDesk::Lines[Desk.Shop].Id);
	if (Type<0) { return {}; }
	// A fixed retail price prevents stacking the guest rate with a
	// faction discount and reselling the same parcel for a profit.
	const int32 Retail=(SpaceItems::Type(Type).Price*11+9)/10;
	return {Desk.Plot,Desk.Side,Desk.Shop,Type,Game.ArcadeCard().Price(Retail,Game.Guest().Host()!=0)};
}

void FSpaceArcades::Options(ASpaceGameMode& Game,FSpaceMenuPage& Page,ASpaceNpc& Person)
{
	const auto* Site=Person.BelongsTo();
	const auto Desk=Clerk(Person);
	const auto* By=Game.PlayerCharacter();
	if (Site && By && FreightClerk(Person))
	{
		const unsigned Ticket=Game.ArcadeCard().Revision();
		const bool bMember=Game.ArcadeCard().IsMember();
		const TWeakObjectPtr<ASpaceNpc> Worker(&Person);
		auto Ask=[&](const TCHAR* Label,const TCHAR* Tag,const TCHAR* Line)
		{
			auto& Row=Page.Add(Label,FString(),Tag);
			Row.Act=[&Game,Worker,Ticket,Line]()
			{
				const auto* ClerkAt=Worker.Get();
				const auto* Local=ClerkAt ? ClerkAt->BelongsTo() : nullptr;
				if (!Local || !Local->Arcades() || !Local->Arcades()->FreightClerk(*ClerkAt)
					|| Game.Dialogue.Speaker.Get()!=ClerkAt || Ticket!=Game.ArcadeCard().Revision()) { return; }
				Game.Dialogue.About=TEXT("UPTOWN    /    EAST SORTING OFFICE");
				Game.Respond(Line);
			};
		};
		Ask(bMember ? TEXT("What if I check out first?") : TEXT("How do I send a bag?"),
			TEXT("LUGGAGE"),bMember ? SpaceArcadeSpeech::Bag : SpaceArcadeSpeech::Ticket);
		Ask(TEXT("Where do I collect it?"),TEXT("TERN HOUSE"),SpaceArcadeSpeech::Bell);
		return;
	}
	if (!Site || !By || !Desk.Valid() || !Customer(*Site,*By,Desk)) { return; }
	const auto Offer=Quote(Game,Desk);
	if (!Offer.Valid()) { return; }
	const auto* Here=Find(Desk.Plot);
	const auto& Card=Game.ArcadeCard();
	const auto& Shop=ArcadeDesk::Lines[Desk.Shop];
	const unsigned Version=Card.Revision();
	const unsigned Sale=Order.Revision();
	const TWeakObjectPtr<ASpaceNpc> ClerkRef(&Person);
	auto Choice=[&](const FString& Label,const FString& Tag,ETask Task,const FString& Detail)
	{
		auto& Row=Page.Add(Label,FString(),Tag);
		Row.Hint=Detail;
		Row.Act=[&Game,ClerkRef,Offer,Version,Sale,Task]()
		{
			const auto* Host=ClerkRef.Get();
			const auto* SiteNow=Host ? Host->BelongsTo() : nullptr;
			if (!SiteNow || !SiteNow->Arcades() || Game.Dialogue.Speaker.Get()!=Host) { return; }
			SiteNow->Arcades()->Reply(Game,Task,Offer,Version,Sale);
		};
	};
	if (Order.At(Desk.Plot,Desk.Side))
	{
		Choice(TEXT("Put my parcel back, please."),TEXT("CANCEL"),ETask::Cancel,TEXT("Nothing has been charged."));
	}
	else if (!Order.Pending())
	{
		const auto& Item=SpaceItems::Type(Offer.Type);
		const int32 Discount=Card.Discount(Game.Guest().Host()!=0);
		const FString Label=FString::Printf(TEXT("Wrap one for me.    %s"),*Item.Name);
		const FString Tag=FString::Printf(TEXT("%d cr"),Offer.Price);
		FString Hint=FString::Printf(TEXT("%s    %s    %.1f kg    Pay on collection"),*Here->Title,Shop.Shop,Item.MassKg);
		if (Discount) { Hint+=FString::Printf(TEXT("    %d%% off"),Discount); }
		Choice(Label,Tag,ETask::Buy,Hint);
	}
	if (ArcadeDesk::Pilot(Desk))
	{
		if (!Card.Active() && !Card.IsMember())
		{
			Choice(TEXT("I'll do the time check."),TEXT("HOUSE TIME"),ETask::Start,
				TEXT("Run the clock and the model train. Take the slip to Tern House for 15% off here."));
		}
		else if (Card.Active())
		{
			Choice(TEXT("Where do I go from here?"),TEXT("HOUSE TIME"),ETask::Directions,TEXT("Review the next stop."));
			Choice(TEXT("Find another runner for me."),TEXT("GIVE UP"),ETask::End,TEXT("Return this unfinished time check."));
		}
	}
	else if (Desk.Plot!=FSpaceArcadeCard::Uptown && !Card.IsMember())
	{
		Choice(TEXT("Is anyone hiring a runner?"),TEXT("UPTOWN"),ETask::Elsewhere,TEXT("From the high line to Tempo."));
	}
	else
	{
		Choice(TEXT("What's upstairs?"),TEXT("SKY BRIDGE"),ETask::Model,TEXT("The restored Ridge Line."));
	}
	if (Card.IsMember())
	{
		Choice(TEXT("Does the Tern stamp still count?"),TEXT("MEMBER"),ETask::Stamp,TEXT("Every district honors the same stamp."));
	}
}

void FSpaceArcades::Reply(ASpaceGameMode& Game,ETask Choice,const Arcade::FOffer& Offer,unsigned Version,unsigned Sale)
{
	using namespace SpaceArcadeSpeech;
	auto* Person=Game.Dialogue.Speaker.Get();
	const auto* Site=Person ? Person->BelongsTo() : nullptr;
	const auto Desk=Person ? Clerk(*Person) : FDesk{};
	auto& Card=Game.GalleryCard;
	if (!Site || !Game.Walker || !Customer(*Site,*Game.Walker,Desk) || !Quote(Game,Desk).Matches(Offer)
		|| Card.Revision()!=Version || Sale!=Order.Revision() || (Order.Pending() && !Current(*Site,*Game.Walker)))
	{
		if (Person) { Game.Respond(Stale); }
		return;
	}
	Game.Dialogue.About=ArcadeDesk::Lines[Desk.Shop].Shop;
	const TCHAR* Line=Stale;
	switch (Choice)
	{
	case ETask::Buy:
		switch (Order.Reserve(Sale,Offer,Card,Game.Economy,Game.Pack()))
		{
		case Arcade::EResult::Ok:
			Retain(*Site,*Game.Walker);
			Animate(*Site,Site->GetWorld()->GetAudioTimeSeconds());
			Game.Dialogue.About=FString::Printf(TEXT("PICK UP    %s    %d cr"),*SpaceItems::Type(Offer.Type).Name,Offer.Price);
			Line=Hold;
			break;
		case Arcade::EResult::Short: Line=Short; break;
		case Arcade::EResult::Full: Line=Packed; break;
		default: break;
		}
		break;
	case ETask::Cancel:
		if (Order.At(Desk.Plot,Desk.Side)) { ReleaseOrder(); Line=Return; }
		break;
	case ETask::Start:
		if (ArcadeDesk::Pilot(Desk) && Card.Accept(Desk.Plot,Version))
		{
			Machine.Reset();
			bPoseDirty=true;
			Line=Gauge;
		}
		break;
	case ETask::Directions: Line=ArcadeDesk::Route(Card); break;
	case ETask::End:
		if (ArcadeDesk::Pilot(Desk) && Card.Cancel(Desk.Plot,Version))
		{
			Machine.Reset();
			bPoseDirty=true;
			Line=SpaceArcadeSpeech::Cancel;
		}
		break;
	case ETask::Elsewhere: Line=Locate; break;
	case ETask::Stamp: Line=SpaceArcadeSpeech::Offer; break;
	case ETask::Model: Line=Practice; break;
	}
	Game.Respond(Line,true,true);
}
