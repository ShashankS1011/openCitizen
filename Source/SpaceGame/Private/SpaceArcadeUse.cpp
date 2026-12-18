#include "SpaceArcades.h"

#include "Engine/World.h"
#include "SpaceCharacter.h"
#include "SpaceGameMode.h"
#include "SpaceItems.h"
#include "SpaceMechAudio.h"

namespace ArcadeUse
{
	static FVector Tray(int32 Side) { return {11.18*Side,-5.022,1.066}; }
	static const FVector Dial(-10.799,-.988,5.787);
	static const FVector Model(9.541,6.292,9.585);
	static bool Looking(const ASpaceSite& Site,const ASpaceCharacter& By,FVector Target,double Range,double Dot)
	{
		const auto From=By.InteractionHeadCm();
		const auto Aim=By.InteractionAim().GetSafeNormal();
		const auto Delta=Target-From;
		const double L=Delta.Size();
		if (L<8. || L>Range || Aim.Dot(Delta)<L*Dot) { return false; }
		FCollisionQueryParams Check(SCENE_QUERY_STAT(ArcadeSight),true,&By);
		const auto Stop=From+Delta*(1.-FMath::Min(.19,10./L));
		return !Site.GetWorld()->LineTraceTestByChannel(From,Stop,ECC_Visibility,Check);
	}
}

ASpaceSite* FSpaceArcades::Focus(const ASpaceCharacter& By,FString& Label)
{
	const auto* Game=By.GetWorld() ? By.GetWorld()->GetAuthGameMode<ASpaceGameMode>() : nullptr;
	auto* Site=Game ? Game->City.Get() : nullptr;
	const auto* Hall=IsValid(Site) ? Site->Arcades() : nullptr;
	if (!Hall) { return nullptr; }
	auto TargetName=Hall->Prompt(*Site,By);
	if (TargetName.IsEmpty()) { return nullptr; }
	Label=MoveTemp(TargetName);
	return Site;
}

bool FSpaceArcades::AtLocker(const ASpaceSite& Site,const ASpaceCharacter& By) const
{
	const FVector Reader(436.,1726.895,37.278);
	const auto Here=SiteM(Site,By.InteractionHeadCm());
	if (Here.Y>1726.59 || (Reader-Here).SizeSquared()>2.17*2.17 || Site.IsHidden()
		|| !Site.GetWorld() || By.IsAboard() || By.IsDown() || By.IsRiding() || By.IsSeatedInShip()
		|| By.IsInSmartObjectSlot() || By.IsCarrying()) { return false; }
	const auto* Game=Site.GetWorld()->GetAuthGameMode<ASpaceGameMode>();
	return Game && Game->IsPlayerCharacter(&By) && Game->City==&Site &&
		ArcadeUse::Looking(Site,By,Site.ToWorld(Reader),217.,.929);
}

int32 FSpaceArcades::PressAt(const ASpaceSite& Site,const ASpaceCharacter& By,const FBranch* At) const
{
	if (!At || By.IsCarrying() || By.IsInSmartObjectSlot()) { return INDEX_NONE; }
	const auto P=At->FromSite(SiteM(Site,By.InteractionHeadCm()));
	const int32 Side=P.X<.0 ? -1 : 1;
	if (P.Z<4.861 || P.Z>6.924 || P.X*Side>12.911 || !Loaded(EPart::Parcel,At->Plot,Side)) { return INDEX_NONE; }
	const FVector Plate(12.936*Side,1.143,5.963);
	const FVector Delta=P-Plate;
	if (Delta.SizeSquared()>2.17*2.17) { return INDEX_NONE; }
	// The picture and the screw press share the same caption. Looking
	// at either, including from very close, chooses the same display.
	const FVector Aim=Site.GetActorTransform().InverseTransformVectorNoScale(By.InteractionAim());
	const auto View=FVector(Aim.X,-Aim.Y,Aim.Z).RotateAngleAxis(-At->Yaw,FVector::UpVector);
	if (Side*View.X<.252) { return INDEX_NONE; }
	const FVector Point=Delta-View*(Delta.X/View.X);
	const FVector Target=Plate+FVector(.0,FMath::Clamp(Point.Y,-.629,.629),FMath::Clamp(Point.Z,-.507,.489));
	return ArcadeUse::Looking(Site,By,Site.ToWorld(At->InSite(Target)),218.,.954) ? At->Shop(Side) : INDEX_NONE;
}

Arcade::EUse FSpaceArcades::Target(const ASpaceSite& Site,const ASpaceCharacter& By) const
{
	using Arcade::EUse;
	using namespace ArcadeUse;
	if (AtLocker(Site,By)) { return EUse::Luggage; }
	if (By.IsCarrying() || By.IsInSmartObjectSlot() || Displays.Num()<=2) { return EUse::None; }
	const auto* At=Present(Site,By);
	if (!At) { return EUse::None; }
	const auto* Game=Site.GetWorld()->GetAuthGameMode<ASpaceGameMode>();
	const auto& Card=Game->ArcadeCard();
	const auto Here=At->FromSite(SiteM(Site,By.InteractionHeadCm()));
	auto Aim=[&](FVector P,double Range,double Dot)
	{
		return Looking(Site,By,Site.ToWorld(At->InSite(P)),Range,Dot);
	};
	if (Here.Z<3.)
	{
		const auto& Offer=Order.Ticket();
		if (!Order.Current(Card) || !Order.At(At->Plot,Offer.Side) || !Current(Site,By)
			|| Here.X*Offer.Side>10.983 || !Loaded(EPart::Parcel,At->Plot,Offer.Side)) { return EUse::None; }
		return Aim(Tray(Offer.Side),181.,.925) ? EUse::Parcel : EUse::None;
	}
	if (Here.Z<7.)
	{
		if (FMath::Abs(Here.X)>10.64 && FMath::Abs(Here.Y-1.143)<2.2 && PressAt(Site,By,At)!=INDEX_NONE)
		{
			return EUse::Press;
		}
		if (At->Left!=Arcade::Tempo || Here.Y>-1.975 || !Loaded(EPart::Pointer,At->Plot)
			|| !Aim(Dial,252.,.933)) { return EUse::None; }
		if (At->Plot==FSpaceArcadeCard::Uptown && Card.Step()==FSpaceArcadeCard::EStep::None)
		{
			// An apprentice may take the job directly at the studio while
			// the watchmaker is away. This never creates a sale.
			return EUse::Slip;
		}
		return Machine.At(Card,At->Plot) && Machine.Running() ? EUse::Stop : EUse::Start;
	}
	if (Here.Z<8.87 || Here.Y>5.933 || !Loaded(EPart::Car,At->Plot)) { return EUse::None; }
	bool bPanel=Aim(Model,238.,.907);
	if (!bPanel && FMath::Abs(Here.X-Model.X)<2.35 && Here.Y>3.66)
	{
		const double X=FMath::Clamp(Here.X,Model.X-1.493,Model.X+1.493);
		bPanel=Aim({X,Model.Y,Model.Z},214.,.931);
	}
	if (!bPanel) { return EUse::None; }
	if (!Machine.At(Card,At->Plot) || !Machine.Moving()) { return EUse::Dispatch; }
	const double Now=Site.GetWorld()->GetAudioTimeSeconds();
	return Machine.Arrived(Now) && !Machine.Returning ? EUse::Receipt : EUse::Waiting;
}

FString FSpaceArcades::Prompt(const ASpaceSite& Site,const ASpaceCharacter& By) const
{
	using Arcade::EUse;
	const auto Task=Target(Site,By);
	if (Task==EUse::None) { return {}; }
	const auto& Card=Site.GetWorld()->GetAuthGameMode<ASpaceGameMode>()->ArcadeCard();
	const double Time=Site.GetWorld()->GetAudioTimeSeconds();
	switch (Task)
	{
	case EUse::Press: return TEXT("Open the Makers' Book");
	case EUse::Luggage:
		return Card.IsMember() ? TEXT("Store or collect Tern House luggage") : TEXT("Check Tern House luggage");
	case EUse::Slip: return TEXT("Take a time slip for Tern House");
	case EUse::Start: return TEXT("Wind the regulator");
	case EUse::Stop: return Machine.InBand(Time) ? TEXT("Set now") : TEXT("Stop between the blue marks");
	case EUse::Dispatch: return TEXT("Send the Ridge Line car to Tern House");
	case EUse::Waiting: return FString::Printf(TEXT("%s in %.1f s"),Machine.Returning ? TEXT("Crown Quay") : TEXT("Tern House"),
		FMath::Max(.0,Machine.Sent+Arcade::FMechanism::Trip-Time));
	case EUse::Receipt:
		return Machine.Address==FSpaceArcadeCard::Uptown && Card.Step()==FSpaceArcadeCard::EStep::Calibrated
			? TEXT("Collect the stamped time slip") : TEXT("Return the model car");
	case EUse::Parcel:
		return FString::Printf(TEXT("Collect %s    %d cr"),*SpaceItems::Type(Order.Ticket().Type).Name,Order.Ticket().Price);
	default: return {};
	}
}

bool FSpaceArcades::Request(ASpaceSite& Site,ASpaceCharacter& By)
{
	using Arcade::EUse;
	using Arcade::EResult;
	using EStep=FSpaceArcadeCard::EStep;
	const auto Use=Target(Site,By);
	if (Use==EUse::Luggage)
	{
		auto* CurrentGame=Site.GetWorld()->GetAuthGameMode<ASpaceGameMode>();
		const auto& Pass=CurrentGame->ArcadeCard();
		constexpr int32 Desk=FSpaceArcadeCard::Hotel;
		const auto* Bag=CurrentGame->LeftLuggage(Desk);
		const auto Access=Pass.Luggage(Desk,Pass.Revision(),Bag && !Bag->IsEmpty());
		if (Access==FSpaceArcadeCard::EBag::Locked)
		{
			CurrentGame->Announce(TEXT("No bags at Uptown    Help Tempo across the street to unlock luggage storage"));
			return true;
		}
		CurrentGame->OpenGuestLuggage(Site,Desk,ASpaceGameMode::ELuggage::Office);
		return true;
	}
	const auto* At=Present(Site,By);
	if (Use==EUse::None || !At) { return false; }
	if (Use==EUse::Waiting) { return true; }
	if (Use==EUse::Press) { return OpenBook(Site,By,*At); }
	auto* Game=Site.GetWorld()->GetAuthGameMode<ASpaceGameMode>();
	auto& Card=Game->GalleryCard;
	const int32 Plot=At->Plot;
	const double Now=Site.GetWorld()->GetAudioTimeSeconds();
	const auto Before=Card.Step();
	ESpaceMechSound Chime=ESpaceMechSound::ElevatorLatch;
	float Pitch=1.48f;
	FString Message;
	auto Source=ArcadeUse::Dial;
	switch (Use)
	{
	case EUse::Slip:
		if (!Card.Accept(Plot,Card.Revision())) { return false; }
		Message=TEXT("Tern House    Wind the dial, then stop the hand between the two blue marks");
		break;
	case EUse::Start:
		Retain(Site,By);
		Machine.Start(Plot,Card,Now);
		Message=TEXT("Stop the hand between the two blue marks at the top");
		break;
	case EUse::Stop:
		if (Machine.Stop(Plot,Card,Now)==EResult::Ok)
		{
			Chime=ESpaceMechSound::ElevatorChimeUp;
			Message=Card.Step()==EStep::Calibrated && Plot==FSpaceArcadeCard::Uptown
				? TEXT("House time set    Take the back stairs to the Ridge Line model")
				: TEXT("Regulator set    The blue ticks mark true noon");
		}
		else
		{
			Message=TEXT("Outside the marks    Try the next swing");
			Pitch=.834f;
		}
		break;
	case EUse::Dispatch:
		Source=ArcadeUse::Model;
		Retain(Site,By);
		Machine.Dispatch(Plot,Card,Now);
		Chime=ESpaceMechSound::ElevatorChimeDown;
		Message=TEXT("Next stop    Tern House");
		break;
	case EUse::Receipt:
		Source=ArcadeUse::Model;
		if (Machine.Retrieve(Plot,Card,Now)!=EResult::Ok) { return false; }
		if (Before==EStep::Calibrated && Card.Step()==EStep::Signed)
		{
			Message=TEXT("Time slip stamped    Turn left at the street steps and follow the green signs to Tern House");
			Chime=ESpaceMechSound::ElevatorChimeUp;
		}
		else
		{
			Message=Plot==FSpaceArcadeCard::Uptown && (Before==EStep::None || Before==EStep::Issued)
				? TEXT("For a time slip, set the regulator in the clock studio downstairs")
				: TEXT("The Ridge Line    Crown Quay to Tern House");
		}
		break;
	case EUse::Parcel:
	{
		const auto Ticket=Order.Ticket();
		Source=ArcadeUse::Tray(Ticket.Side);
		const auto Result=Order.Take(Order.Revision(),Plot,Ticket.Side,Card,Game->Economy,Game->Pack());
		if (Result==EResult::Ok)
		{
			Message=FString::Printf(TEXT("%s in pack    Paid %d cr"),*SpaceItems::Type(Ticket.Type).Name,Ticket.Price);
			Chime=ESpaceMechSound::PowerBootChime;
		}
		else if (Result==EResult::Short) { Message=TEXT("Insufficient credit    Parcel held at the counter"); }
		else if (Result==EResult::Full) { Message=TEXT("Pack full    Make room and collect it here"); }
		else { return false; }
		break;
	}
	default: return false;
	}
	Animate(Site,Now,true);
	Game->Announce(Message);
	SpaceMechAudio::PlayOneShot(Site.GetWorld(),Chime,Site.ToWorld(At->InSite(Source)),.175f,Pitch);
	UE_LOG(LogTemp,Display,TEXT("[arcade] plot=%d use=%d time_slip=%d receipts=%d parcel=%d"),Plot,int32(Use),
		int32(Card.Step()),Card.Purchases(),Order.Pending());
	return true;
}
