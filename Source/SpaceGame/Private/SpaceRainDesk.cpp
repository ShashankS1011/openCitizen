#include "SpaceRainHouse.h"

#include "Engine/World.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "SpaceCharacter.h"
#include "SpaceGameMode.h"
#include "SpaceMechAudio.h"
#include "SpaceMenu.h"
#include "SpaceRainSpeech.h"
#include "SpaceShip.h"

namespace RainTicket
{
	static const TCHAR* Title(int32 Outlet)
	{
		switch (Outlet)
		{
		case 0: return TEXT("Indigo");
		case 1: return TEXT("Kiln");
		default: return TEXT("Garden");
		}
	}

	static FString Mark(const Rain::Order& Order)
	{
		return FString::Printf(TEXT("%s   /   %d measures"),Title(Order.Outlet),Order.Measures);
	}

	static const TCHAR* Destination(int32 Outlet)
	{
		switch (Outlet)
		{
		case 0: return TEXT("the weaver by the loom on the middle floor");
		case 1: return TEXT("the potter by the scales next to the lower stairs");
		default: return TEXT("the server at Wind Tea on the roof");
		}
	}

	static const TCHAR* Route(const Rain::Meter& Job)
	{
		using namespace SpaceRainSpeech;
		switch (Job.Step)
		{
		case Rain::EStep::Issued: return Job.Selected() ? Draw : Switch;
		case Rain::EStep::Drawing: return Draw;
		case Rain::EStep::Measured: return Seal;
		case Rain::EStep::Sealed: return Job.Ticket.Outlet==0 ? ToDye : Job.Ticket.Outlet==1 ? ToKiln : ToGarden;
		case Rain::EStep::Delivered: return Done;
		default: return Start;
		}
	}
}

FString FSpaceRainHouse::TicketText() const
{
	return RainTicket::Mark(Meter.Ticket);
}

FString FSpaceRainHouse::Activity() const
{
	using Rain::EStep;
	switch (Meter.Step)
	{
	case EStep::Issued: return Meter.Selected() ? TEXT("LOWER WELLS") : TEXT("BELL ROOM");
	case EStep::Drawing: return TEXT("WATER TAP");
	case EStep::Measured: return TEXT("SEAL PRESS");
	case EStep::Sealed: return Meter.Ticket.Outlet==0 ? TEXT("DYE LOFT") : Meter.Ticket.Outlet==1 ? TEXT("SCALES") : TEXT("WIND TEA");
	case EStep::Delivered: return TEXT("TEA ON THE HOUSE");
	default: return TEXT("RAIN HOUSE");
	}
}

FString FSpaceRainHouse::Hint() const
{
	using Rain::EStep;
	switch (Meter.Step)
	{
	case EStep::Issued:
		return Meter.Selected()
			? FString::Printf(TEXT("Go downstairs and close the %s tap at %d."),RainTicket::Title(Meter.Ticket.Outlet),Meter.Ticket.Measures)
			: FString::Printf(TEXT("Cross the bridge and turn the pointer to %s."),RainTicket::Title(Meter.Ticket.Outlet));
	case EStep::Drawing: return FString::Printf(TEXT("Close the tap when the water reaches %d."),Meter.Ticket.Measures);
	case EStep::Measured: return TEXT("Use the seal press in the cool room past the stairs.");
	case EStep::Sealed: return FString::Printf(TEXT("Give the seal to %s."),RainTicket::Destination(Meter.Ticket.Outlet));
	case EStep::Delivered: return TEXT("Collect your free tea under the linen canopy on the roof.");
	default: return TEXT("Take an order from the upper market, opposite the desk.");
	}
}

FString FSpaceRainHouse::Greeting(const ASpaceNpc& Person) const
{
	using namespace SpaceRainSpeech;
	using Rain::EPost;
	const auto Role=Worker(Person);
	const bool bPaid=Meter.Step==Rain::EStep::Delivered;
	switch (Role)
	{
	case EPost::Clerk:
		if (bPaid) { return Done; }
		if (Meter.Active()) { return Book; }
		if (Meter.Cooldown(Person.GetWorld()->GetAudioTimeSeconds())>0.) { return Again; }
		return Welcome;
	case EPost::Weaver: return bReadAlbum ? Album : Loom;
	case EPost::Potter: return bPaid && Meter.Ticket.Outlet==1 ? Tally : Wheel;
	case EPost::Server: return bPaid ? Done : Roof;
	default: return {};
	}
}

void FSpaceRainHouse::Options(ASpaceGameMode& Game,FSpaceMenuPage& Page,ASpaceNpc& Person)
{
	using Rain::EPost;
	using Rain::EStep;
	using namespace SpaceRainSpeech;
	const auto Role=Worker(Person);
	const ASpaceSite* Site=Person.BelongsTo();
	const auto* Walker=Game.PlayerCharacter();
	if (Role==EPost::Other || !Site || !Walker || !Present(*Site,*Walker)
		|| (Meter.Active() && !SamePilot(*Site,*Walker))) { return; }
	const double T=Site->GetWorld()->GetAudioTimeSeconds();
	const Rain::Order Offer=Quote(*Site);
	const int32 Version=Revision;
	const TWeakObjectPtr<ASpaceNpc> Host(&Person);
	auto Choice=[&](const TCHAR* Title,const FString& Badge,ETask What,const FString& Detail)
	{
		auto& Row=Page.Add(Title,FString(),Badge);
		Row.Hint=Detail;
		// Re-resolve the place and its active overlay after the menu
		// reopens. An earlier conversation never owns a raw work pointer.
		Row.Act=[&Game,Host,Version,What,Offer]()
		{
			auto* Speaker=Host.Get();
			const ASpaceSite* Here=Speaker ? Speaker->BelongsTo() : nullptr;
			if (!Here || !Here->RainHouse() || Game.Dialogue.Speaker.Get()!=Speaker) { return; }
			Here->RainHouse()->Reply(Game,What,Offer,Version);
		};
	};
	if (Role==EPost::Clerk && Meter.Ready(T))
	{
		Choice(TEXT("I can draw the next measure."),TEXT("WATER SLIP"),ETask::Accept,
			RainTicket::Mark(Offer)+TEXT("   /   Tea on the house"));
	}
	if (Meter.Step==EStep::Sealed && Role==Offer.Recipient())
	{
		Choice(TEXT("Here's the seal for your water."),TEXT("DELIVER"),ETask::Post,TicketText());
	}
	if (Role==EPost::Server && Meter.Step==EStep::Delivered)
	{
		Choice(TEXT("A cup for the water run, please."),TEXT("FREE TEA"),ETask::Drink,
			Walker->Drink().CanReceive() ? TEXT("Kharis spice tea") : TEXT("Finish your drink first"));
	}
	if (Meter.Active() && !(Meter.Step==EStep::Delivered && Role==EPost::Server))
	{
		Choice(TEXT("Where do I take this slip?"),Activity(),ETask::Help,TicketText()+TEXT("   /   ")+Hint());
		if (Role==EPost::Clerk && Meter.Step!=EStep::Delivered)
		{
			Choice(TEXT("Put my slip back on the hook."),TEXT("RETURN"),ETask::Cancel,
				TEXT("Release this order. No charge."));
		}
	}
	else if (!Meter.Active() && Role!=EPost::Clerk)
	{
		Choice(TEXT("Where do I get a water slip?"),TEXT("EXCHANGE"),ETask::Help,Hint());
	}
	const TCHAR* Question=Role==EPost::Clerk ? TEXT("What's in those wooden tubs?")
		: Role==EPost::Weaver ? TEXT("Who drew the boat in your book?")
		: Role==EPost::Potter ? TEXT("Why is the seal kept downstairs?")
		: TEXT("How do people find this place?");
	Choice(Question,TEXT("LOCAL"),ETask::Ask,TEXT("Life at the Rain House"));
}

Rain::EEvent FSpaceRainHouse::Act(ASpaceGameMode& Game,const ASpaceSite& Site,ETask What,
	Rain::EPost Role,ASpaceNpc* Speaker,Rain::Order Offer,double T)
{
	using namespace Rain;
	ASpaceCharacter* By=Game.PlayerCharacter();
	if (!By || !Present(Site,*By) || (Meter.Active() && !SamePilot(Site,*By))) { return EEvent::None; }
	if (Speaker && (Speaker->BelongsTo()!=&Site || Worker(*Speaker)!=Role
		|| FVector::DistSquared(By->GetActorLocation(),Speaker->GetActorLocation())>FMath::Square(342.))) { return EEvent::None; }
	switch (What)
	{
	case ETask::Accept:
		if (Role==EPost::Clerk && Meter.Issue(T,Offer)==EEvent::Issue)
		{
			Bearer=By;
			Ship=Game.PlayerShip();
			bHadShip=Ship.IsValid();
			return EEvent::Issue;
		}
		break;
	case ETask::Cancel:
		if (Role==EPost::Clerk && Meter.Active() && Meter.Step!=EStep::Delivered)
		{
			Bearer.Reset();
			Ship.Reset();
			bHadShip=false;
			return Meter.Cancel();
		}
		break;
	case ETask::Post:
		return Meter.Deliver(T,Role);
	case ETask::Drink:
		if (Role==EPost::Server && Meter.Step==EStep::Delivered && T>=Meter.LastT
			&& By->Drink().CanReceive() && !By->IsCarrying() && By->AcceptDrink(SpaceRefreshment::EDrink::Spice,Speaker))
		{
			const auto Paid=Meter.Collect(T,true,Game.Books().Day());
			Bearer.Reset();
			Ship.Reset();
			bHadShip=false;
			return Paid;
		}
		break;
	default: break;
	}
	return EEvent::None;
}

void FSpaceRainHouse::Reply(ASpaceGameMode& Game,ETask What,Rain::Order Offer,int32 Version)
{
	using namespace Rain;
	using namespace SpaceRainSpeech;
	auto* Person=Game.Dialogue.Speaker.Get();
	const auto* Site=Person ? Person->BelongsTo() : nullptr;
	const EPost Role=Person ? Worker(*Person) : EPost::Other;
	if (!Person || !Site || !Game.Walker || Role==EPost::Other || Version!=Revision
		|| !Present(*Site,*Game.Walker) || (Meter.Active() && !SamePilot(*Site,*Game.Walker)))
	{
		if (Person) { Game.Respond(Stale); }
		return;
	}
	if (What==ETask::Help)
	{
		Game.Announce(Hint());
		if (Meter.Active()) { Game.Dialogue.About=TicketText(); }
		Game.Respond(RainTicket::Route(Meter),true,true);
		return;
	}
	if (What==ETask::Ask)
	{
		const TCHAR* Answer=Role==EPost::Clerk ? Pans : Role==EPost::Weaver ? Album : Role==EPost::Potter ? Tally : NextTea;
		Game.Respond(Answer,true,true);
		return;
	}
	const double T=Site->GetWorld()->GetAudioTimeSeconds();
	const EEvent Result=Act(Game,*Site,What,Role,Person,Offer,T);
	if (Result==EEvent::None)
	{
		Game.Respond(What==ETask::Drink ? HoldTea : Stale);
		return;
	}
	OnEvent(Game,*Site,Result,T);
	const TCHAR* Answer=Stale;
	switch (Result)
	{
	case EEvent::Issue: Answer=Offer.Outlet==0 ? AcceptDye : Offer.Outlet==1 ? AcceptKiln : AcceptGarden; break;
	case EEvent::Hand: Answer=Role==EPost::Weaver ? ThankDye : Role==EPost::Potter ? ThankKiln : ThankGarden; break;
	case EEvent::Tea: Answer=PaidTea; break;
	case EEvent::Return: Answer=Leave; break;
	default: break;
	}
	Game.Dialogue.About=Meter.Active() ? TicketText() : Result==EEvent::Tea ? Game.Walker->DrinkName() : FString();
	Game.Respond(Answer,true,Result!=EEvent::Tea);
}

void FSpaceRainHouse::OnEvent(ASpaceGameMode& Game,const ASpaceSite& Site,Rain::EEvent Event,double T)
{
	using Rain::EEvent;
	if (Event==EEvent::None) { return; }
	const auto* Visitor=Game.PlayerCharacter();
	const FVector SoundAt=Visitor ? Visitor->InteractionHeadCm()+Visitor->InteractionAim()*127. : World(Site,Post(Rain::EPost::Clerk));
	ESpaceMechSound Chime=ESpaceMechSound::ElevatorLatch;
	float Pitch=1.326f,Volume=.187f;
	FString Line;
	switch (Event)
	{
	case EEvent::Issue:
		Line=TicketText()+TEXT("   /   ")+Hint();
		break;
	case EEvent::Click:
		Pitch=.917f+Meter.Dial*.162f;
		Line=FString::Printf(TEXT("Water clock   /   %s   /   %s"),RainTicket::Title(Meter.Dial),*Hint());
		break;
	case EEvent::Mismatch:
		Line=Meter.Selected() ? TEXT("Wrong tap. ")+Hint() : Hint();
		Pitch=.663f;
		break;
	case EEvent::Start: Line=Hint(); Pitch=.769f; break;
	case EEvent::Short: Line=TEXT("Short measure. The water drains back. Try again."); Pitch=.677f; break;
	case EEvent::Spill: Line=TEXT("Over the mark. Let the glass drain and try again."); Pitch=.623f; break;
	case EEvent::Level: Line=TEXT("Good measure. ")+Hint(); Chime=ESpaceMechSound::ElevatorChimeUp; break;
	case EEvent::Seal: Line=TEXT("Sealed. ")+Hint(); Chime=ESpaceMechSound::ShipGearLock; Pitch=1.64f; Volume=.22f; break;
	case EEvent::Hand: Line=Hint(); Chime=ESpaceMechSound::ElevatorChimeUp; Pitch=1.44f; break;
	case EEvent::Tea: Line=TEXT("Wind Tea   /   Kharis spice tea on the house"); Pitch=1.617f; break;
	case EEvent::Return: Line=TEXT("Order returned to the bell desk."); break;
	default: break;
	}
	if (Event!=EEvent::Mismatch) { ++Revision; }
	LastReminder=T;
	Game.Announce(Line);
	static const bool bMute=FParse::Param(FCommandLine::Get(),TEXT("NoRainAudio"));
	if (!bMute) { SpaceMechAudio::PlayOneShot(Site.GetWorld(),Chime,SoundAt,Volume,Pitch); }
	UE_LOG(LogTemp,Display,TEXT("[rain] event=%d step=%d dial=%d shift=%d measures=%d level=%.3f misses=%d served=%d"),
		int32(Event),int32(Meter.Step),Meter.Dial,Meter.Ticket.Outlet,Meter.Ticket.Measures,Meter.Level,Meter.Errors,Meter.Served);
}

